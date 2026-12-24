"""Anticipation predictors: P(the session reaches a machine it has not used yet within the next H commands),
from the session's PAST commands only. Trained per fold on its training attackers, early-stopped on its
validation attackers. Two models:
  bag  logistic regression on order-free summaries (tactic counts of the last 16 commands, last command's tactics,
       current machine, machines visited, commands since the last new machine, position)
  seq  a small Transformer over the last 16 commands (techniques + machine + new-machine flag) + the same summaries
Writes scores/<model>_<fold>.json = {run: [score at index 0 .. L-1]} for the fold's validation and test attackers
(index i = after i executed commands; index 0 -> 0.0), and scores/REPORT.json (validation AUC / AP / BCE).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

from common import FOLDS, corpus, fold_runs
from mission import MACHINES, PAYOFF, TACTIC, arrival_within

HERE = Path(__file__).resolve().parent
OUT = HERE / 'scores'
H, W = 5, 16
TACT = sorted(set(TACTIC.values()))
TECH = sorted(PAYOFF)
G_DIM = 2 * len(TACT) + len(MACHINES) + 3
S_DIM = len(TECH) + len(MACHINES) + 1


def sample(cmds, i):
    """Features available after i executed commands (i >= 1)."""
    g = np.zeros(G_DIM, np.float32)
    past = cmds[max(0, i - W):i]
    for c in past:
        for tac in {TACTIC[t] for t in c['labels']}:
            g[TACT.index(tac)] += 1.0 / W
    for tac in {TACTIC[t] for t in cmds[i - 1]['labels']}:
        g[len(TACT) + TACT.index(tac)] = 1.0
    g[2 * len(TACT) + MACHINES.index(cmds[i - 1]['machine'])] = 1.0
    machines = [c['machine'] for c in cmds[:i]]
    first_new = [k for k in range(i) if machines[k] not in machines[:k]]
    g[-3] = len(set(machines)) / 4.0
    g[-2] = min(i - first_new[-1], 50) / 50.0
    g[-1] = min(i, 500) / 500.0
    s = np.zeros((W, S_DIM), np.float32)
    m = np.zeros(W, bool)
    for k, c in enumerate(past):
        row = W - len(past) + k
        idx = i - len(past) + k
        for t in c['labels']:
            s[row, TECH.index(t)] = 1.0
        s[row, len(TECH) + MACHINES.index(c['machine'])] = 1.0
        s[row, -1] = float(c['machine'] not in machines[:idx])
        m[row] = True
    return g, s, m


def dataset(ids):
    runs, _ = corpus()
    G, S, M, Y, key = [], [], [], [], []
    for r in ids:
        cmds = runs[r]['commands']
        machines = [c['machine'] for c in cmds]
        for i in range(1, len(cmds)):
            g, s, m = sample(cmds, i)
            G.append(g); S.append(s); M.append(m); Y.append(float(arrival_within(machines, i, H))); key.append((r, i))
    return (torch.as_tensor(np.stack(G)), torch.as_tensor(np.stack(S)), torch.as_tensor(np.stack(M)),
            torch.as_tensor(np.array(Y, np.float32)), key)


class Bag(nn.Module):
    def __init__(self):
        super().__init__()
        self.lin = nn.Linear(G_DIM, 1)

    def forward(self, g, s, m):
        return self.lin(g).squeeze(-1)


class Seq(nn.Module):
    def __init__(self, d=64):
        super().__init__()
        self.inp = nn.Linear(S_DIM, d)
        self.pos = nn.Parameter(torch.zeros(W, d))
        layer = nn.TransformerEncoderLayer(d, 4, 128, dropout=0.1, batch_first=True)
        self.enc = nn.TransformerEncoder(layer, 2)
        self.head = nn.Sequential(nn.Linear(d + G_DIM, 32), nn.ReLU(), nn.Linear(32, 1))

    def forward(self, g, s, m):
        x = self.enc(self.inp(s) + self.pos, src_key_padding_mask=~m)
        w = m.float().unsqueeze(-1)
        pooled = (x * w).sum(1) / w.sum(1).clamp(min=1.0)
        return self.head(torch.cat([pooled, g], -1)).squeeze(-1)


def auc(y, p):
    y, p = np.asarray(y), np.asarray(p)
    order = np.argsort(p, kind='mergesort')
    ranks = np.empty(len(p))
    ranks[order] = np.arange(1, len(p) + 1)
    # average ranks for ties
    for v in np.unique(p):
        idx = p == v
        ranks[idx] = ranks[idx].mean()
    pos = y == 1
    n1, n0 = pos.sum(), (~pos).sum()
    return float((ranks[pos].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)) if n1 and n0 else None


def ap(y, p):
    order = np.argsort(-np.asarray(p), kind='mergesort')
    y = np.asarray(y)[order]
    hits = np.cumsum(y)
    prec = hits / np.arange(1, len(y) + 1)
    return float((prec * y).sum() / max(y.sum(), 1))


def train(kind, fold, seed=0):
    torch.manual_seed(seed + FOLDS.index(fold))
    tr, va = dataset(fold_runs(fold, 'train')), dataset(fold_runs(fold, 'val'))
    model = Bag() if kind == 'bag' else Seq()
    opt = torch.optim.Adam(model.parameters(), lr=1e-2 if kind == 'bag' else 1e-3, weight_decay=1e-4)
    lossf = nn.BCEWithLogitsLoss()
    best, best_state, bad = math.inf, None, 0
    g = torch.Generator().manual_seed(seed)
    for epoch in range(60):
        model.train()
        for mb in torch.randperm(len(tr[3]), generator=g).split(256):
            loss = lossf(model(tr[0][mb], tr[1][mb], tr[2][mb]), tr[3][mb])
            opt.zero_grad()
            loss.backward()
            opt.step()
        model.eval()
        with torch.no_grad():
            vl = float(lossf(model(*va[:3]), va[3]))
        if vl < best - 1e-4:
            best, best_state, bad = vl, {k: v.clone() for k, v in model.state_dict().items()}, 0
        else:
            bad += 1
            if bad >= 6:
                break
    model.load_state_dict(best_state)
    model.eval()
    with torch.no_grad():
        pv = torch.sigmoid(model(*va[:3])).numpy()
    rep = dict(val_bce=best, val_auc=auc(va[3].numpy(), pv), val_ap=ap(va[3].numpy(), pv),
               base_rate=float(va[3].mean()), epochs=epoch + 1, n_train=len(tr[3]), n_val=len(va[3]))
    return model, rep


def score_table(model, ids):
    runs, _ = corpus()
    out = {}
    with torch.no_grad():
        for r in ids:
            cmds = runs[r]['commands']
            feats = [sample(cmds, i) for i in range(1, len(cmds))]
            g = torch.as_tensor(np.stack([f[0] for f in feats]))
            s = torch.as_tensor(np.stack([f[1] for f in feats]))
            m = torch.as_tensor(np.stack([f[2] for f in feats]))
            out[r] = [0.0] + [round(float(x), 6) for x in torch.sigmoid(model(g, s, m))]
    return out


def main():
    torch.set_num_threads(4)
    OUT.mkdir(exist_ok=True)
    report = {}
    for kind in ('bag', 'seq'):
        for fold in FOLDS:
            model, rep = train(kind, fold)
            report[f'{kind}_{fold}'] = rep
            table = score_table(model, fold_runs(fold, 'val') + fold_runs(fold, 'test'))
            (OUT / f'{kind}_{fold}.json').write_text(json.dumps(table), encoding='utf-8')
            print(kind, fold, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in rep.items()}, flush=True)
    (OUT / 'REPORT.json').write_text(json.dumps(report, indent=1), encoding='utf-8')


if __name__ == '__main__':
    sys.exit(main())
