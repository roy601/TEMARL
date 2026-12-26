# -*- coding: utf-8 -*-
"""EEMARL v3, Stage 2: encoder v3, a decision-aware predictor of the next command (PLAN.md section 6.3).

Question. Can a learned encoder predict the next command well enough that a decision rule using its predictions beats
the count lookup of Stage 1 by a margin that matters? The encoder is judged as a DECISION RULE: level 'predicted' of
v3_rules, scored by v3_headroom on the Stage 1 bundles. F1 is reported, not used for selection.

Model: a GRU over the attacker's past commands (causal: the state after command j reads commands 0 .. j only).
  Input per command: its techniques (multi-hot), the zone it executed in (one-hot), whether the zone changed, and its
  index / 64.
  Heads after command j (each predicts command j + 1):
    score  the six response scores of the next command, by squared error, so the head estimates
           E[score(next, a) | past], the quantity the decision rule needs. Copy gate: g x score(command j) +
           (1 - g) x learned, so the model can fall back to 'repeat the last command' where it knows nothing
    tech   the next command's techniques (binary cross-entropy), with the same kind of copy gate
    moved  the next command executes in another zone (auxiliary)
    goal   the next command is a goal command in its target zone (the goal hazard; CasinoLimit: goal rule privesc).
           Labels may use hindsight, inputs never do
  Novelty fallback (0.2): if the technique set of the last command never occurs in the training runs, the predictor
  answers 'repeat the last command' (its scores and techniques). Reason (development runs, held-out scenarios of
  CAM-LDS, encoder 0.1): on such commands the encoder's best-response accuracy is 0.46-0.48 against 0.66-0.68 for
  repeat_previous. The training runs' technique sets are stored with the weights (known_sets)

Data rule. Each development fold's encoder is trained on that fold's encoder training runs only
(MF.encoder_fold(fold)["train_runs"], the runs the frozen encoders were trained on). The fold's SELECT runs are only
predicted and scored. Evaluation runs are never read.

Training (fixed hyperparameters, not tuned on select runs). Every INNER_EVERY-th training run (sorted by id) is an
inner validation run. Training stops on the inner validation squared error of the score head, with patience PATIENCE
epochs (cap MAX_EPOCHS). The model is then refit on ALL training runs for the chosen number of epochs. SEEDS seeds;
the predictor averages their outputs. Full-batch Adam. 0.2: cap 400 -> 2000 and patience 40 -> 100, because under
0.1 the inner-validation best epoch was at the cap for every CAM-LDS seed (351-399 of 400), while on CasinoLimit two
seeds stopped at epochs 30-36 and others ran to the cap (a plateau shorter than the patience is not a minimum).

Information assumption, the same as for the frozen learners' history rows (v.1 decision_history): every executed
command of an attacker is logged with its techniques and its zone (perfect labeller). The decision rules run the
predictor LIVE on the simulator's command records (info['streams']: techniques, executed zone), so a redirected
command is seen in the zone where it executed (Predictor, Live).

Held-out scenarios (--loso, CAM-LDS). For each scenario of the fold's training runs: an encoder trained on the other
training runs predicts that scenario's training and select runs. CasinoLimit has a single scenario (one CTF; the runs
are players), so the check does not apply there.

  python v3_encoder.py --dataset camlds --loso
  python v3_encoder.py --dataset casinolimit          (goal privesc: the study owner's choice of 2026-12-26)
  python v3_encoder.py --dataset camlds --smoke       (one seed, 30 epochs, results/encoder_smoke/)

Output: results/encoder/<dataset>/<fold>/weights.npz (the ensemble, float32) and ENCODER.json, ENCODER.md (the
select-run metrics against repeat_previous and the count lookups, the held-out-scenario check, training records).
"""
from __future__ import annotations

import argparse
import hashlib
import os
import time
from pathlib import Path

import numpy as np

import v3_setup as V  # noqa: E402  first

VERSION = "EEMARL v3 encoder 0.2 (2026-12-26)"
GOAL = {"camlds": None, "casinolimit": "privesc"}
SEEDS = (0, 1, 2)
HIDDEN = 64
DROPOUT = 0.2
LR = 3e-3
WEIGHT_DECAY = 1e-4
MAX_EPOCHS = 2000
PATIENCE = 100
INNER_EVERY = 5
LOSS_W = {"score": 1.0, "tech": 0.5, "moved": 0.2, "goal": 0.2}
STEP_NORM = 64.0
THRESHOLD = 0.3                                     # technique threshold of the frozen encoders (registry.THRESHOLD)
CANDIDATE = 0.05                                    # techniques with q >= 0.05 count for calibration
ALPHA = 1.0                                         # back-off weight of the count lookups (as v3_rules.ALPHA)
EPS = 1e-6
HEADS = ("score", "tech", "moved", "goal")


def _torch():
    import torch
    torch.set_num_threads(int(os.environ.get("V3_THREADS", "6")))
    return torch


# ── shared by training, the tables and the live predictor ────────────────────────────────────────────────────────
class Scorer:
    """Response scores of a technique set (the simulator's own env.score; order-free, cached)."""

    def __init__(self, env):
        self.env, self.cache = env, {}

    def __call__(self, labels):
        k = tuple(sorted(labels))
        if k not in self.cache:
            self.cache[k] = np.array([float(self.env.score(k, a)) for a in range(6)])
        return self.cache[k]


def features(labels, zone, moved, j, NT, NP):
    """Input row of command j: techniques, executed zone, zone changed, index / 64."""
    x = np.zeros(NT + NP + 2)
    x[list(labels)] = 1.0
    x[NT + int(zone)] = 1.0
    x[NT + NP] = float(moved)
    x[NT + NP + 1] = min(j, STEP_NORM) / STEP_NORM
    return x


def multi_hot(labels, NT):
    v = np.zeros(NT)
    v[list(labels)] = 1.0
    return v


class Data:
    """Inputs and targets of the runs of the world of this process (recorded zones)."""

    def __init__(self):
        w = V.world()
        self.w, self.E = w, w.E
        self.NT, self.NP = int(w.E.NT), int(w.E.N_POS)
        self.D = self.NT + self.NP + 2
        self.runs = w.MF.all_runs()
        self.score = Scorer(w.MA.FrontAdapter(w.cfg, w.crules).env)
        self.meta = w.E.scenario_metadata(w.cfg.goals)
        self._cache = {}

    def zones(self, run):
        return [int(self.E.POS_ID[p]) for p in run["positions"]]

    def goal_flags(self, run):
        """Per command: a goal command in the target zone of a P1-eligible attack (as recorded)."""
        sp = self.E.make_spec(run, np.random.default_rng(0), self.meta)
        pos = np.asarray(sp.positions)
        return (np.asarray(sp.goal_cmd, bool) & (pos == sp.target) & bool(sp.p1)).astype(np.float32)

    def arrays(self, rid):
        """Row j: the input of command j and the targets of command j + 1 (rows 0 .. L-2 have targets)."""
        if rid in self._cache:
            return self._cache[rid]
        r = self.runs[rid]
        cmds, zs = [tuple(c) for c in r["commands"]], self.zones(r)
        L = len(cmds)
        x = np.stack([features(c, z, j > 0 and z != zs[j - 1], j, self.NT, self.NP) for j, (c, z) in enumerate(zip(cmds, zs))])
        out = {"x": x.astype(np.float32), "last_score": np.stack([self.score(c) for c in cmds]).astype(np.float32),
               "score": np.array([self.score(c) for c in cmds[1:]], np.float32).reshape(-1, 6),
               "tech": np.array([multi_hot(c, self.NT) for c in cmds[1:]], np.float32).reshape(-1, self.NT),
               "moved": np.array([float(zs[j + 1] != zs[j]) for j in range(L - 1)], np.float32),
               "goal": self.goal_flags(r)[1:].astype(np.float32), "cmds": cmds, "zones": zs,
               "scenario": r["scenario"]}
        self._cache[rid] = out
        return out


def split(fold):
    """The fold's encoder training runs, their inner split, and the select runs. Never the evaluation runs."""
    MF = V.world().MF
    train = sorted(MF.encoder_fold(fold)["train_runs"])
    p = MF.parts(MF.fold_index(fold))
    select = sorted(r for ids in p["select"].values() for r in ids)
    held = {r for ids in p["eval"].values() for r in ids}
    if set(train) & set(select) or held & (set(train) | set(select)):
        raise AssertionError(f"{fold}: overlapping split")
    return dict(inner(train), train=train, select=select, held_out_count=len(held))


def inner(train):
    train = sorted(train)
    val = train[INNER_EVERY - 1::INNER_EVERY]
    return {"inner_train": [r for r in train if r not in val], "inner_val": val}


# ── the model (training in torch) ───────────────────────────────────────────────────────────────────────────────
def make_net(D, NT, seed):
    torch = _torch()
    nn = torch.nn

    class Net(nn.Module):
        def __init__(self):
            super().__init__()
            self.inp = nn.Linear(D, HIDDEN)
            self.gru = nn.GRU(HIDDEN, HIDDEN, batch_first=True)
            self.drop = nn.Dropout(DROPOUT)
            self.score = nn.Linear(HIDDEN, 6)
            self.score_gate = nn.Linear(HIDDEN, 1)
            self.tech = nn.Linear(HIDDEN, NT)
            self.tech_gate = nn.Linear(HIDDEN, 1)
            self.moved = nn.Linear(HIDDEN, 1)
            self.goal = nn.Linear(HIDDEN, 1)

        def forward(self, x, last_score):
            h, _ = self.gru(self.drop(torch.relu(self.inp(x))))
            h = self.drop(h)
            gs, gt = torch.sigmoid(self.score_gate(h)), torch.sigmoid(self.tech_gate(h))
            return {"score": gs * last_score + (1 - gs) * torch.sigmoid(self.score(h)),
                    "tech": gt * x[..., :NT] + (1 - gt) * torch.sigmoid(self.tech(h)),
                    "moved": self.moved(h).squeeze(-1), "goal": self.goal(h).squeeze(-1),
                    "score_gate": gs.squeeze(-1), "tech_gate": gt.squeeze(-1)}

    torch.manual_seed(int(seed))
    return Net()


def batch(data, rids):
    """Padded tensors of runs; the mask keeps rows with a next command."""
    torch = _torch()
    arrs = [data.arrays(r) for r in rids]
    B, Lmax = len(arrs), max(len(a["x"]) for a in arrs)
    t = {"x": np.zeros((B, Lmax, data.D), np.float32), "last_score": np.zeros((B, Lmax, 6), np.float32),
         "mask": np.zeros((B, Lmax), np.float32), "score": np.zeros((B, Lmax, 6), np.float32),
         "tech": np.zeros((B, Lmax, data.NT), np.float32), "moved": np.zeros((B, Lmax), np.float32),
         "goal": np.zeros((B, Lmax), np.float32)}
    for b, a in enumerate(arrs):
        L = len(a["x"])
        t["x"][b, :L], t["last_score"][b, :L], t["mask"][b, :L - 1] = a["x"], a["last_score"], 1.0
        for k in HEADS:
            t[k][b, :L - 1] = a[k]
    return {k: torch.from_numpy(v) for k, v in t.items()}


def losses(o, bt):
    torch = _torch()
    F = torch.nn.functional
    m = bt["mask"]
    n = m.sum().clamp(min=1.0)
    parts = {
        "score": (((o["score"] - bt["score"]) ** 2).mean(-1) * m).sum() / n,
        "tech": (F.binary_cross_entropy(o["tech"].clamp(EPS, 1 - EPS), bt["tech"], reduction="none").mean(-1) * m).sum() / n,
        "moved": (F.binary_cross_entropy_with_logits(o["moved"], bt["moved"], reduction="none") * m).sum() / n,
        "goal": (F.binary_cross_entropy_with_logits(o["goal"], bt["goal"], reduction="none") * m).sum() / n}
    return sum(LOSS_W[k] * v for k, v in parts.items()), {k: float(v) for k, v in parts.items()}


def train(data, rids, seed, epochs, val_rids=None):
    """Full-batch Adam. With val_rids: early stopping on the score head -> (net, epochs used, curve)."""
    torch = _torch()
    net = make_net(data.D, data.NT, seed)
    opt = torch.optim.Adam(net.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    bt = batch(data, rids)
    bv = batch(data, val_rids) if val_rids else None
    best, best_ep, best_state, curve, wait = float("inf"), 0, None, [], 0
    for ep in range(1, int(epochs) + 1):
        net.train()
        opt.zero_grad()
        loss, parts = losses(net(bt["x"], bt["last_score"]), bt)
        loss.backward()
        opt.step()
        row = {"epoch": ep, "train": parts}
        if bv is not None:
            net.eval()
            with torch.no_grad():
                _, row["val"] = losses(net(bv["x"], bv["last_score"]), bv)
            if row["val"]["score"] < best - 1e-7:
                best, best_ep, wait = row["val"]["score"], ep, 0
                best_state = {k: v.clone() for k, v in net.state_dict().items()}
            else:
                wait += 1
        curve.append(row)
        if bv is not None and wait >= PATIENCE:
            break
    if best_state is not None:
        net.load_state_dict(best_state)
    net.eval()
    return net, (best_ep if bv is not None else int(epochs)), curve


def fit_ensemble(data, sp, seeds, max_epochs):
    """Per seed: early stopping on the inner split, then a refit on all training runs. -> (nets, records)."""
    nets, rec = [], []
    for s in seeds:
        _, best_ep, curve = train(data, sp["inner_train"], s, max_epochs, sp["inner_val"])
        net, _, refit = train(data, sp["train"], s, max(best_ep, 1))
        nets.append(net)
        rec.append({"seed": int(s), "best_epoch": int(best_ep), "epochs_run": len(curve),
                    "inner_best_val": min(curve, key=lambda c: c["val"]["score"])["val"],
                    "refit_final_train": refit[-1]["train"]})
    return nets, rec


def export(nets, known=None):
    """Stacked float32 weights of the ensemble (seed axis first), with the training runs' technique sets (known_sets,
    multi-hot rows) if given, and their fingerprint."""
    st = [{k: v.detach().cpu().numpy() for k, v in n.state_dict().items()} for n in nets]
    W = {k: np.stack([s[k] for s in st]).astype(np.float32) for k in st[0]}
    if known is not None:
        NT = W["tech.weight"].shape[1]
        W["known_sets"] = np.stack([multi_hot(k, NT) for k in sorted(known)]).astype(np.float32)
    return W, weights_sha(W)


def known_sets(data, rids):
    """The technique sets of every command of the given runs."""
    return {tuple(sorted(c)) for r in rids for c in data.runs[r]["commands"]}


def weights_sha(W):
    h = hashlib.sha256()
    for k in sorted(W):
        h.update(k.encode())
        h.update(np.ascontiguousarray(W[k], np.float32).tobytes())
    return h.hexdigest()


# ── the predictor in numpy (decision rules, tables, metrics) ─────────────────────────────────────────────────────
def _sig(z):
    return 1.0 / (1.0 + np.exp(-z))


class Predictor:
    """The trained ensemble in numpy (float64). The state after command j is a function of commands 0 .. j only.
    States are kept in a tree keyed by (parent state, techniques, executed zone), so a history is computed once. The
    tree is emptied at the start of an episode once it holds MAX_NODES states (memory); results do not depend on it.
    With known_sets, the novelty fallback applies (module docstring)."""
    MAX_NODES = 50_000

    def __init__(self, W, scorer, NT, NP, sha=None):
        self.known = None
        if "known_sets" in W:
            self.known = {tuple(int(i) for i in np.flatnonzero(row)) for row in np.asarray(W["known_sets"])}
        self.W = {k: np.asarray(v, np.float64) for k, v in W.items() if k != "known_sets"}
        self.S, self.H = self.W["inp.weight"].shape[0], self.W["inp.weight"].shape[1]
        self.scorer, self.NT, self.NP = scorer, int(NT), int(NP)
        self.sha = sha or weights_sha(W)
        if self.W["inp.weight"].shape[2] != self.NT + self.NP + 2:
            raise ValueError("weights do not fit this world's input width")
        self.generation = 0
        self.reset()

    @classmethod
    def load(cls, path, scorer, NT, NP):
        z = np.load(path)
        W = {k: z[k] for k in z.files}
        return cls(W, scorer, NT, NP, weights_sha(W))

    def reset(self):
        self.tree = {}
        self.nodes = [{"h": np.zeros((self.S, self.H)), "depth": 0, "zone": None, "labels": None, "score": None}]
        self.generation += 1

    def _lin(self, name, h):
        return np.einsum("soh,sh->so", self.W[f"{name}.weight"], h) + self.W[f"{name}.bias"]

    def step(self, h, x):
        W, H = self.W, self.H
        a = np.maximum(np.einsum("shd,d->sh", W["inp.weight"], x) + W["inp.bias"], 0.0)
        gi = np.einsum("sgh,sh->sg", W["gru.weight_ih_l0"], a) + W["gru.bias_ih_l0"]
        gh = np.einsum("sgh,sh->sg", W["gru.weight_hh_l0"], h) + W["gru.bias_hh_l0"]
        r = _sig(gi[:, :H] + gh[:, :H])
        z = _sig(gi[:, H:2 * H] + gh[:, H:2 * H])
        n = np.tanh(gi[:, 2 * H:] + r * gh[:, 2 * H:])
        return (1.0 - z) * n + z * h

    def heads(self, h, labels, full=True):
        """The ensemble's prediction for the next command after a command with techniques `labels` (state h)."""
        last_s = self.scorer(labels)
        novel = self.known is not None and tuple(sorted(labels)) not in self.known
        if novel:                                     # novelty fallback: repeat the last command
            out = {"score": [float(v) for v in last_s], "score_gate": 1.0, "novel": True}
        else:
            gs = _sig(self._lin("score_gate", h))
            out = {"score": [float(v) for v in (gs * last_s + (1.0 - gs) * _sig(self._lin("score", h))).mean(0)],
                   "score_gate": float(gs.mean()), "novel": False}
        if full:
            last_t = multi_hot(labels, self.NT)
            if novel:
                tech = last_t
            else:
                gt = _sig(self._lin("tech_gate", h))
                tech = (gt * last_t + (1.0 - gt) * _sig(self._lin("tech", h))).mean(0)
            out.update(tech=tech, moved=float(_sig(self._lin("moved", h)).mean()),
                       goal=float(_sig(self._lin("goal", h)).mean()))
        return out

    def child(self, parent, labels, zone):
        key = (int(parent), tuple(sorted(labels)), int(zone))
        nid = self.tree.get(key)
        if nid is None:
            p = self.nodes[parent]
            j = p["depth"]
            x = features(labels, zone, p["zone"] is not None and p["zone"] != int(zone), j, self.NT, self.NP)
            h = self.step(p["h"], x)
            self.nodes.append({"h": h, "depth": j + 1, "zone": int(zone), "labels": tuple(labels),
                               "score": self.heads(h, labels, full=False)["score"]})
            nid = len(self.nodes) - 1
            self.tree[key] = nid
        return nid

    def full(self, nid):
        n = self.nodes[nid]
        return self.heads(n["h"], n["labels"])

    def run(self, commands, zones):
        """Predictions (every head) after each command of a recorded history (row j predicts command j + 1)."""
        nid, out = 0, []
        for c, z in zip(commands, zones):
            nid = self.child(nid, c, z)
            out.append(self.full(nid))
        return out


class Live:
    """Per-episode state of every attack, updated from the simulator's command records only (info['streams']:
    stream key, command index, techniques, executed zone). Used by the decision rules."""

    def __init__(self, predictor):
        self.P, self.where, self.generation = predictor, {}, predictor.generation

    def begin(self):
        if len(self.P.nodes) > self.P.MAX_NODES:
            self.P.reset()
        self.where, self.generation = {}, self.P.generation

    def _check(self):
        if self.generation != self.P.generation:
            raise RuntimeError("the predictor's state tree was emptied during an episode")

    def update(self, info):
        self._check()
        for r in info["streams"]:
            parent = self.where.get(r["s"], 0)
            if self.P.nodes[parent]["depth"] != int(r["t"]):
                raise RuntimeError(f"{r['s']}: command {r['t']} logged after {self.P.nodes[parent]['depth']} commands")
            self.where[r["s"]] = self.P.child(parent, r["labels"], r["nz"])

    def prediction(self, key):
        """{'score': predicted response scores of the attack's next command} (None before its first command)."""
        self._check()
        nid = self.where.get(key, 0)
        return {"score": self.P.nodes[nid]["score"]} if nid else None


# ── baselines (same targets) ─────────────────────────────────────────────────────────────────────────────────────
class Counts:
    """First- and second-order count models of the next technique set (back-off ALPHA), fitted on given runs.
    p1 is v3_rules.Lookup's distribution."""

    def __init__(self, data, rids):
        self.d = data
        c1, c2, marg = {}, {}, {}
        for rid in rids:
            cmds = [tuple(sorted(c)) for c in data.runs[rid]["commands"]]
            for j in range(1, len(cmds)):
                b, n = cmds[j - 1], cmds[j]
                row = c1.setdefault(b, {})
                row[n] = row.get(n, 0) + 1
                marg[n] = marg.get(n, 0) + 1
                if j >= 2:
                    row2 = c2.setdefault((cmds[j - 2], b), {})
                    row2[n] = row2.get(n, 0) + 1
        self.c1, self.c2, self.marg, self.M = c1, c2, marg, sum(marg.values())

    def p1(self, last):
        row = self.c1.get(tuple(sorted(last)), {})
        n = sum(row.values())
        return {k: (row.get(k, 0) + ALPHA * m / self.M) / (n + ALPHA) for k, m in self.marg.items()}

    def p2(self, prev, last):
        base = self.p1(last)
        if prev is None:
            return base
        row = self.c2.get((tuple(sorted(prev)), tuple(sorted(last))), {})
        n = sum(row.values())
        return {k: (row.get(k, 0) + ALPHA * base[k]) / (n + ALPHA) for k in base}

    def scores(self, dist):
        return np.sum([p * self.d.score(k) for k, p in dist.items()], 0)

    def techniques(self, dist):
        q = np.zeros(self.d.NT)
        for k, p in dist.items():
            q[list(k)] += p
        return q


def choice(sc):
    """The response the frozen local want takes for one attack (heuristics._want: the best high response if it scores
    more than the best cheap one)."""
    w = V.world().H._want(list(sc))
    return w["hi"] if w["high"] else w["cheap"]


def score_metrics(P, Y):
    """Squared error; best-response accuracy and regret of argmax(prediction); rule-choice accuracy and regret."""
    P, Y = np.asarray(P, float), np.asarray(Y, float)
    idx = np.arange(len(Y))
    best, got = Y.max(1), Y[idx, P.argmax(1)]
    rule_true = Y[idx, [choice(y) for y in Y]]
    rule_pred = Y[idx, [choice(p) for p in P]]
    return {"n": int(len(Y)), "score_mse": float(((P - Y) ** 2).mean()),
            "best_response_accuracy": float((got >= best - 1e-9).mean()), "regret": float((best - got).mean()),
            "rule_choice_accuracy": float((rule_pred >= rule_true - 1e-9).mean()),
            "rule_choice_regret": float((rule_true - rule_pred).mean())}


def tech_metrics(q, y):
    """Micro-F1 at the frozen threshold 0.3 and calibration (ECE) on candidate techniques (q >= CANDIDATE)."""
    q, y = np.asarray(q, float).ravel(), np.asarray(y, float).ravel()
    pred = q >= THRESHOLD
    tp, fp, fn = float((pred & (y > 0)).sum()), float((pred & (y == 0)).sum()), float((~pred & (y > 0)).sum())
    c = q >= CANDIDATE
    qc, yc = q[c], y[c]
    bins, ece = np.minimum((qc * 10).astype(int), 9), 0.0
    for b in range(10):
        s = bins == b
        if s.any():
            ece += s.sum() / max(len(qc), 1) * abs(qc[s].mean() - yc[s].mean())
    return {"micro_f1_at_0.3": 2 * tp / max(2 * tp + fp + fn, 1.0), "ece_candidates": float(ece),
            "candidates": int(c.sum())}


def auc(q, y):
    q, y = np.asarray(q, float), np.asarray(y, float)
    pos, neg = q[y > 0], q[y == 0]
    if not len(pos) or not len(neg):
        return None
    allv = np.concatenate([pos, neg])
    order = np.argsort(allv, kind="mergesort")
    ranks = np.empty(len(allv))
    ranks[order] = np.arange(1, len(allv) + 1)
    for v in np.unique(allv):                         # average ranks of ties
        s = allv == v
        ranks[s] = ranks[s].mean()
    return float((ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def evaluate(data, predictor, counts, rids):
    """Every next command of the runs: the encoder against repeat_previous and the count lookups."""
    P, Y, Q, YT, PM, YM, PG, YG, gate, NOV = [], [], [], [], [], [], [], [], [], []
    base = {k: {"score": [], "tech": []} for k in ("repeat_previous", "lookup", "lookup2")}
    for rid in rids:
        a = data.arrays(rid)
        cmds = a["cmds"]
        pr = predictor.run(cmds, a["zones"])[:-1]
        P += [p["score"] for p in pr]
        Q += [p["tech"] for p in pr]
        PM += [p["moved"] for p in pr]
        PG += [p["goal"] for p in pr]
        gate += [p["score_gate"] for p in pr]
        NOV += [p["novel"] for p in pr]
        Y += list(a["score"])
        YT += list(a["tech"])
        YM += list(a["moved"])
        YG += list(a["goal"])
        for j in range(len(cmds) - 1):                  # command j + 1 from commands <= j
            d1 = counts.p1(cmds[j])
            d2 = counts.p2(cmds[j - 1] if j else None, cmds[j])
            base["repeat_previous"]["score"].append(data.score(cmds[j]))
            base["repeat_previous"]["tech"].append(multi_hot(cmds[j], data.NT))
            base["lookup"]["score"].append(counts.scores(d1))
            base["lookup"]["tech"].append(counts.techniques(d1))
            base["lookup2"]["score"].append(counts.scores(d2))
            base["lookup2"]["tech"].append(counts.techniques(d2))
    enc = dict(score_metrics(P, Y), **tech_metrics(Q, YT), moved_auc=auc(PM, YM), goal_auc=auc(PG, YG),
               goal_positives=int(np.sum(YG)), mean_score_gate=float(np.mean(gate)), novel_share=float(np.mean(NOV)))
    nov = np.asarray(NOV, bool)
    by = {}
    for name, sel in (("familiar", ~nov), ("novel", nov)):
        if sel.any():
            idx = np.flatnonzero(sel)
            by[name] = {"encoder": score_metrics([P[i] for i in idx], [Y[i] for i in idx])["best_response_accuracy"],
                        **{k: score_metrics([v["score"][i] for i in idx], [Y[i] for i in idx])["best_response_accuracy"]
                           for k, v in base.items()}, "n": int(sel.sum())}
    return {"encoder": enc, "by_context": by,
            "baselines": {k: dict(score_metrics(v["score"], Y), **tech_metrics(v["tech"], YT)) for k, v in base.items()}}


# ── studies ──────────────────────────────────────────────────────────────────────────────────────────────────────
def run_fold(data, fold, out_dir, seeds=SEEDS, max_epochs=MAX_EPOCHS):
    t0 = time.time()
    sp = split(fold)
    nets, rec = fit_ensemble(data, sp, seeds, max_epochs)
    W, sha = export(nets, known_sets(data, sp["train"]))
    out_dir.mkdir(parents=True, exist_ok=True)
    np.savez(out_dir / "weights.npz", **W)
    pred = Predictor(W, data.score, data.NT, data.NP, sha)
    res = evaluate(data, pred, Counts(data, sp["train"]), sp["select"])
    return dict(res, fold=fold, weights_sha256=sha, split={k: v for k, v in sp.items()}, training=rec,
                seconds=time.time() - t0)


def run_loso(data, fold, seeds=SEEDS, max_epochs=MAX_EPOCHS):
    """Held-out scenarios inside the fold's development runs (training runs to train, training + select runs of the
    held-out scenario to predict)."""
    t0 = time.time()
    sp = split(fold)
    scen = lambda r: data.runs[r]["scenario"]
    out = {}
    for s in sorted({scen(r) for r in sp["train"]}):
        tr = [r for r in sp["train"] if scen(r) != s]
        te = [r for r in sp["train"] + sp["select"] if scen(r) == s and len(data.runs[r]["commands"]) > 1]
        if not te or len(tr) < INNER_EVERY:
            continue
        nets, rec = fit_ensemble(data, dict(inner(tr), train=tr), seeds, max_epochs)
        W, sha = export(nets, known_sets(data, tr))
        res = evaluate(data, Predictor(W, data.score, data.NT, data.NP, sha), Counts(data, tr), te)
        out[s] = dict(res, trained_on=len(tr), predicted_runs=te, best_epochs=[x["best_epoch"] for x in rec])
        print(f"  {fold} held-out {s}: encoder {res['encoder']['best_response_accuracy']:.3f}, repeat_previous "
              f"{res['baselines']['repeat_previous']['best_response_accuracy']:.3f}, lookup "
              f"{res['baselines']['lookup']['best_response_accuracy']:.3f} ({res['encoder']['n']} commands)", flush=True)
    pooled = {}
    for who in ("encoder", "repeat_previous", "lookup", "lookup2"):
        rows = [(v["encoder"] if who == "encoder" else v["baselines"][who]) for v in out.values()]
        n = sum(r["n"] for r in rows)
        pooled[who] = {m: sum(r[m] * r["n"] for r in rows) / n for m in
                       ("best_response_accuracy", "regret", "rule_choice_accuracy", "rule_choice_regret", "score_mse",
                        "micro_f1_at_0.3")}
        pooled[who]["n"] = n
    return {"fold": fold, "scenarios": out, "pooled": pooled, "seconds": time.time() - t0}


def _f(v, d=3):
    return "-" if v is None else f"{v:.{d}f}"


def write_md(payload, path):
    ds, goal = payload["dataset"], payload["goal"]
    L = [f"# EEMARL v3 Stage 2: encoder v3 on {ds}" + (f" (goal {goal})" if ds == "casinolimit" else ""), "",
         "**Development data only.** Each fold's encoder is trained on that fold's training runs and predicts every "
         "next command of the fold's SELECT runs (the runs that Stage 1 scores). No evaluation run was read. The count "
         "lookups are fitted on the same training runs; repeat_previous predicts that the next command repeats the last.",
         "", "Score columns: squared error of the six predicted response scores; best-response accuracy (the response "
         "with the highest predicted score is a best response for the actual next command) and its regret; rule-choice "
         "accuracy and regret (the response the frozen local want takes under the prediction scores as well as under "
         "the truth).", "",
         "| Fold | Predictor | n | score MSE | best-response acc. | regret | rule-choice acc. | rule-choice regret | "
         "technique micro-F1 at 0.3 | ECE on candidates |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in payload["folds"]:
        for name, m in [("encoder v3", r["encoder"])] + list(r["baselines"].items()):
            L.append(f"| {r['fold']} | {name} | {m['n']} | {m['score_mse']:.4f} | {m['best_response_accuracy']:.3f} | "
                     f"{m['regret']:.4f} | {m['rule_choice_accuracy']:.3f} | {m['rule_choice_regret']:.4f} | "
                     f"{m['micro_f1_at_0.3']:.3f} | {m['ece_candidates']:.3f} |")
    L += ["", "| Fold | zone-change AUC | goal AUC (positives) | mean copy gate | novel contexts (fallback) | best epochs (seeds) | weights | seconds |",
          "|---|---|---|---|---|---|---|---|"]
    for r in payload["folds"]:
        e = r["encoder"]
        L.append(f"| {r['fold']} | {_f(e['moved_auc'])} | {_f(e['goal_auc'])} ({e['goal_positives']}) | "
                 f"{e['mean_score_gate']:.3f} | {e['novel_share']:.3f} | {', '.join(str(s['best_epoch']) for s in r['training'])} | "
                 f"`{r['weights_sha256'][:12]}` | {r['seconds']:.0f} |")
    L += ["", "Best-response accuracy by context (familiar: the last command's technique set occurs in the training runs; "
          "novel: it does not, and the encoder answers repeat_previous):", "",
          "| Fold | Context | n | encoder v3 | repeat_previous | lookup | lookup2 |", "|---|---|---|---|---|---|---|"]
    for r in payload["folds"]:
        for c, v in r["by_context"].items():
            L.append(f"| {r['fold']} | {c} | {v['n']} | {v['encoder']:.3f} | {v['repeat_previous']:.3f} | "
                     f"{v['lookup']:.3f} | {v['lookup2']:.3f} |")
    if payload.get("loso"):
        L += ["", "## Held-out scenarios (inside the development runs)", "",
              "For each scenario of the fold's training runs, an encoder trained on the other training runs predicts the "
              "training and select runs of that scenario. The count lookups are refitted without the scenario.", "",
              "| Fold | Held-out scenario | n | novel contexts | encoder best-response acc. | repeat_previous | lookup | lookup2 | "
              "encoder regret | repeat_previous regret | lookup regret |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for lo in payload["loso"]:
            for s, v in lo["scenarios"].items():
                e, b = v["encoder"], v["baselines"]
                L.append(f"| {lo['fold']} | {s} | {e['n']} | {e['novel_share']:.2f} | {e['best_response_accuracy']:.3f} | "
                         f"{b['repeat_previous']['best_response_accuracy']:.3f} | {b['lookup']['best_response_accuracy']:.3f} | "
                         f"{b['lookup2']['best_response_accuracy']:.3f} | {e['regret']:.4f} | "
                         f"{b['repeat_previous']['regret']:.4f} | {b['lookup']['regret']:.4f} |")
            p = lo["pooled"]
            L.append(f"| {lo['fold']} | **pooled** | {p['encoder']['n']} | - | **{p['encoder']['best_response_accuracy']:.3f}** | "
                     f"{p['repeat_previous']['best_response_accuracy']:.3f} | {p['lookup']['best_response_accuracy']:.3f} | "
                     f"{p['lookup2']['best_response_accuracy']:.3f} | {p['encoder']['regret']:.4f} | "
                     f"{p['repeat_previous']['regret']:.4f} | {p['lookup']['regret']:.4f} |")
    elif ds == "casinolimit":
        L += ["", "Held-out scenarios: not applicable. CasinoLimit is one CTF (one scenario); its runs are players, and "
              "the select runs are new players."]
    L += ["", f"- version: {payload['version']}; code identity `{payload['code'][:16]}`; written {payload['written']}", ""]
    Path(path).write_text("\n".join(L), encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dataset", choices=V.DATASETS, required=True)
    ap.add_argument("--folds", nargs="*", default=None, help="development folds (default: both)")
    ap.add_argument("--loso", action="store_true", help="also the held-out-scenario check (CAM-LDS)")
    ap.add_argument("--smoke", action="store_true", help="one seed, 30 epochs, into results/encoder_smoke/")
    a = ap.parse_args(argv)
    w = V.load(a.dataset, GOAL[a.dataset])
    folds = a.folds or list(w.dev_folds)
    if any(f not in w.dev_folds for f in folds):
        raise SystemExit(f"development folds only: {w.dev_folds}")
    if a.loso and a.dataset != "camlds":
        raise SystemExit("--loso: CasinoLimit has one scenario")
    seeds, epochs = (SEEDS[:1], 30) if a.smoke else (SEEDS, MAX_EPOCHS)
    root = V.RESULTS / ("encoder_smoke" if a.smoke else "encoder") / a.dataset
    data = Data()
    res, loso = [], []
    for f in folds:
        r = run_fold(data, f, root / f, seeds, epochs)
        res.append(r)
        e, b = r["encoder"], r["baselines"]
        print(f"{a.dataset} {f}: best-response accuracy encoder {e['best_response_accuracy']:.3f}, lookup "
              f"{b['lookup']['best_response_accuracy']:.3f}, lookup2 {b['lookup2']['best_response_accuracy']:.3f}, "
              f"repeat_previous {b['repeat_previous']['best_response_accuracy']:.3f}; score MSE {e['score_mse']:.4f} vs "
              f"lookup {b['lookup']['score_mse']:.4f} ({r['seconds']:.0f}s)", flush=True)
        if a.loso:
            loso.append(run_loso(data, f, seeds, epochs))
    payload = {"version": VERSION, "dataset": a.dataset, "goal": w.goal, "code": V.code_identity(), "smoke": a.smoke,
               "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "folds": res, "loso": loso,
               "hyperparameters": {"seeds": list(seeds), "hidden": HIDDEN, "dropout": DROPOUT, "lr": LR,
                                   "weight_decay": WEIGHT_DECAY, "max_epochs": epochs, "patience": PATIENCE,
                                   "inner_every": INNER_EVERY, "loss_weights": LOSS_W,
                                   "threads": int(os.environ.get("V3_THREADS", "6"))}}
    root.mkdir(parents=True, exist_ok=True)
    w.paths.write_json(root / "ENCODER.json", payload)
    write_md(payload, root / "ENCODER.md")
    print("wrote", root / "ENCODER.md")


if __name__ == "__main__":
    main()
