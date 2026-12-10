# -*- coding: utf-8 -*-
"""Adapted Yu et al. 2022 (Security and Communication Networks, doi 10.1155/2022/6012232): attention seq2seq
intrusion prediction, rebuilt for EEMARL's next-step prediction task. Register: prediction_yu/REGISTER.md.

Kept from the paper:
  - encoder-decoder (seq2seq) with an LSTM, GRU or simple-RNN unit (Sec. 3.1, Eq. 1); LSTM is the paper's best and
    the primary variant (Table 4); GRU and RNN are reported descriptively (Table 5);
  - 64 hidden units (Sec. 4.1: "We set the number of hidden units to 64");
  - attention over the encoder states with the previous decoder state as the query (Eq. 2), attention hidden state
    tanh(Wc [c; s]) (Eq. 3), dense softmax output (Eq. 4);
  - decoder fed a start flag (Sec. 4.1, output length 1: the next step), initial decoder state = the encoder's.
Changed for EEMARL's task (declared):
  - a step is a SET of ATT&CK techniques (up to 13), not one token: its embedding is the sum of its techniques'
    embeddings; the softmax is trained by cross-entropy against the target set's uniform distribution; the
    predicted set is the arg-max technique (the paper's decoding) plus every technique at or above a threshold
    selected on validation micro-F1 from DECISION_GRID (ties to the smallest);
  - window 16 past steps, left-padded and masked (EEMARL's task; the paper used 5-7 input steps);
  - 81 parent techniques, the same folds, training/validation windows and seeds 0-9 as EEMARL.
Filled from EEMARL (the paper does not report them): AdamW 5e-4, weight decay 0.01, batch 32 (ordinary sampler),
gradient clip 1.0, validation every 64 updates, patience 16 checks, MIN_DELTA 1e-4, cap 18,304 updates (the
recurrent cap), dropout 0.1 on the step embeddings, embedding size 64 (= hidden units), additive attention score.

Blinding: training and threshold selection use training and validation windows only. The test probabilities are
computed once from the test INPUT windows and written sealed (SHA-256 in the record), never read here.
"""
from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

from common import core
from common.core import paths

NAME = "yu2022_seq2seq"
VERSION = "1.0"
CODE_FILES = ("prediction_yu/yu.py",)
HERE = Path(__file__).resolve().parent
FREEZE = HERE / "FREEZE_YU.json"
RESULTS = core.RESULTS / "yu2022"
UNITS = ("LSTM", "GRU", "RNN")
PRIMARY_UNIT = "LSTM"
SEEDS = tuple(range(10))
DECISION_GRID = (0.02, 0.05, 0.1, 0.2, 0.3, 0.5)     # 0.5 = arg-max only (softmax: at most one label >= 0.5)
HP = {"hidden_units": 64, "embedding": 64, "dropout": 0.1, "attention_score": "additive (Bahdanau)",
      "output_length": 1, "window": 16, "update_cap": 18_304, "patience_checks": 16}


def _registry():
    from eemarl.encoders import registry
    return registry


def T():
    return _registry().T                               # frozen train_cmd constants


def Mx():
    return _registry().port.Mx                         # metrics_cmd


# ------------------------------------------------------------------------------------------------- model
class Seq2SeqAttention(nn.Module):
    """Yu et al. Eqs. 1-4 with output length 1. forward -> log-probabilities over the 81 techniques."""

    def __init__(self, unit: str, n_labels: int = 81, emb: int = 64, hidden: int = 64, dropout: float = 0.1):
        super().__init__()
        if unit not in UNITS:
            raise ValueError(unit)
        self.unit, self.hidden = unit, hidden
        self.embed = nn.Linear(n_labels, emb, bias=False)          # sum of the step's technique embeddings
        cell = {"LSTM": nn.LSTMCell, "GRU": nn.GRUCell, "RNN": nn.RNNCell}[unit]
        self.enc, self.dec = cell(emb, hidden), cell(emb, hidden)
        self.start = nn.Parameter(torch.randn(emb) * 0.1)          # the decoder's start flag
        self.drop = nn.Dropout(dropout)
        self.w_enc = nn.Linear(hidden, hidden, bias=False)          # additive score: v' tanh(W1 h_j + W2 s)
        self.w_dec = nn.Linear(hidden, hidden, bias=False)
        self.v = nn.Linear(hidden, 1, bias=False)
        self.w_c = nn.Linear(2 * hidden, hidden, bias=False)        # Eq. 3
        self.out = nn.Linear(hidden, n_labels)                      # Eq. 4 (softmax)

    def encode(self, x, mask):
        e = self.drop(self.embed(x))
        live = mask > 0.5
        b = x.shape[0]
        h = e.new_zeros(b, self.hidden)
        c = e.new_zeros(b, self.hidden)
        states = []
        for t in range(x.shape[1]):
            lt = live[:, t][:, None]
            if self.unit == "LSTM":
                hn, cn = self.enc(e[:, t], (h, c))
                h, c = torch.where(lt, hn, h), torch.where(lt, cn, c)
            else:
                h = torch.where(lt, self.enc(e[:, t], h), h)
            states.append(h)
        return torch.stack(states, 1), (h, c)

    def forward(self, x, mask):
        hs, (h, c) = self.encode(x, mask)
        live = mask > 0.5
        score = self.v(torch.tanh(self.w_enc(hs) + self.w_dec(h)[:, None])).squeeze(-1)    # Eq. 2, query s_0
        alpha = torch.softmax(score.masked_fill(~live, float("-inf")), dim=1)
        ctx = (alpha[..., None] * hs).sum(1)
        go = self.start.expand(x.shape[0], -1)
        s = self.dec(go, (h, c))[0] if self.unit == "LSTM" else self.dec(go, h)
        att = torch.tanh(self.w_c(torch.cat([ctx, s], dim=1)))                              # Eq. 3
        return torch.log_softmax(self.out(att), dim=1)                                      # Eq. 4

    def loss(self, x, mask, y):
        target = y / y.sum(dim=1, keepdim=True).clamp_min(1.0)
        return -(target * self.forward(x, mask)).sum(dim=1).mean()


# ------------------------------------------------------------------------------------------------- helpers
@torch.no_grad()
def probabilities(model, X, M, batch=512) -> np.ndarray:
    was = model.training
    model.eval()
    out = [torch.exp(model(torch.from_numpy(X[i:i + batch]), torch.from_numpy(M[i:i + batch]))).numpy()
           for i in range(0, len(X), batch)]
    if was:
        model.train()
    return np.concatenate(out).astype(np.float64) if out else np.zeros((0, 81))


@torch.no_grad()
def val_loss(model, X, M, Y) -> float:
    was = model.training
    model.eval()
    v = float(model.loss(torch.from_numpy(X), torch.from_numpy(M), torch.from_numpy(Y)))
    if was:
        model.train()
    return v


def decide(prob: np.ndarray, threshold: float) -> np.ndarray:
    """The arg-max technique (the paper's decoding) plus every technique with probability >= threshold."""
    d = prob >= threshold
    d[np.arange(len(prob)), prob.argmax(axis=1)] = True
    return d.astype(np.float64)


def metrics(prob, y, threshold) -> dict:
    m = Mx().threshold_metrics(decide(prob, threshold), np.asarray(y, np.float64), 0.5)
    m.update(Mx().ranking_metrics(prob, np.asarray(y, np.float64)))
    return {k: float(m[k]) for k in ("micro_f1", "exact_set_accuracy", "macro_f1", "precision_at_1",
                                     "recall_at_3", "recall_at_5")}


def select_threshold(prob, y) -> float:
    best_t, best = None, -1.0
    for t in sorted(DECISION_GRID):
        f = metrics(prob, y, t)["micro_f1"]
        if f > best + 1e-12:
            best_t, best = float(t), f
    return best_t


# ------------------------------------------------------------------------------------------------- freeze
def code_identity() -> dict:
    return {rel: paths.sha_lf(core.HERE / rel) for rel in CODE_FILES}


def freeze(approved_on: str, path=FREEZE) -> dict:
    path = Path(path)
    if path.exists():
        raise SystemExit(f"{path.name} exists: adapted Yu {VERSION} is frozen; a change needs a new version")
    rec = {"method": NAME, "version": VERSION, "approved_on": approved_on,
           "frozen_at": time.strftime("%Y-%m-%d %H:%M:%S"), "code": code_identity(), "hp": HP,
           "decision_grid": list(DECISION_GRID)}
    paths.write_json(path, rec)
    return rec


def require_freeze(path=FREEZE) -> dict:
    path = Path(path)
    if not path.exists():
        raise SystemExit("refusing: adapted Yu is not frozen (the user's decision: "
                         "`run_comparison.py yu-freeze --approved-on YYYY-MM-DD`)")
    rec = paths.read_json(path)
    if rec["code"] != code_identity():
        raise SystemExit("refusing: prediction_yu/yu.py changed since the freeze")
    return rec


# ------------------------------------------------------------------------------------------------- cells
def cell_dir(unit, fold_id, seed, out=None) -> Path:
    return (out or RESULTS) / unit / fold_id / f"s{seed}"


def identity(unit, fold, seed, cap) -> str:
    d = _registry().data.fold_data(fold)
    return paths.fingerprint({"method": NAME, "version": VERSION, "unit": unit, "fold": fold["fold"], "seed": seed,
                              "cap": cap, "code": code_identity(), "train": d["train"], "val": d["val"]})


def cell_complete(unit, fold, seed, out=None, cap=None) -> bool:
    d = cell_dir(unit, fold["fold"], seed, out)
    try:
        rec = paths.read_json(d / "record.json")
        return (rec["identity"] == identity(unit, fold, seed, cap or HP["update_cap"])
                and paths.sha_file(d / "sealed_test_probs.npy") == rec["sealed_test_sha256"])
    except (OSError, ValueError, KeyError):
        return False


def train(unit, fold, seed, cap=None):
    """The protocol 1.2 loop (variants.train_variant) with Yu's model and loss; validation cross-entropy decides
    the kept state and the stop. Returns (model with the best state, record fields)."""
    T_ = T()
    cap = int(cap or HP["update_cap"])
    d = _registry().data.fold_data(fold)
    Xtr, Mtr, Ytr = (np.asarray(a, np.float32) for a in d["train"])
    Xva, Mva, Yva = (np.asarray(a, np.float32) for a in d["val"][:3])
    T_.set_seed(seed)
    model = Seq2SeqAttention(unit, n_labels=Ytr.shape[1], emb=HP["embedding"], hidden=HP["hidden_units"],
                             dropout=HP["dropout"])
    opt = torch.optim.AdamW(model.parameters(), lr=T_.LEARNING_RATE, weight_decay=T_.WEIGHT_DECAY)
    stream = T_.make_sampler("ordinary", len(Xtr), T_.BATCH_SIZE, seed).epochs()
    best, best_state, best_update, since, curve, running, n = float("inf"), None, 0, 0, [], 0.0, 0
    t0, update = time.time(), 0
    for update in range(1, cap + 1):
        idx = next(stream)
        loss = model.loss(torch.from_numpy(Xtr[idx]), torch.from_numpy(Mtr[idx]), torch.from_numpy(Ytr[idx]))
        opt.zero_grad(set_to_none=True)
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), T_.GRAD_CLIP)
        opt.step()
        running, n = running + loss.item() * len(idx), n + len(idx)
        if update % T_.VAL_EVERY == 0 or update == cap:
            v = val_loss(model, Xva, Mva, Yva)
            curve.append({"update": update, "train_loss_running": running / max(1, n), "validation_ce": v})
            running, n = 0.0, 0
            if v < best:
                gain, best, best_update = best - v, v, update
                best_state = {k: t.detach().clone() for k, t in model.state_dict().items()}
                since = 0 if gain > T_.MIN_DELTA else since + 1
            else:
                since += 1
            if since >= HP["patience_checks"]:
                break
    model.load_state_dict(best_state)
    model.eval()
    return model, {"curve": curve, "best_update": best_update, "best_validation_ce": best,
                   "updates_completed": update, "cap_reached": update >= cap, "seconds": time.time() - t0}


def run_cell(unit, fold, seed, out=None, cap=None) -> dict:
    """Train, select the threshold on validation, seal the test probabilities. Writes record.json last."""
    d = _registry().data.fold_data(fold)
    model, tr = train(unit, fold, seed, cap)
    cdir = cell_dir(unit, fold["fold"], seed, out)
    cdir.mkdir(parents=True, exist_ok=True)
    ck = cdir / "model.pt"                                   # local only (.gitignore)
    torch.save({"unit": unit, "fold": fold["fold"], "seed": seed, "state_dict": model.state_dict(),
                "best_validation_ce": tr["best_validation_ce"]}, ck)
    reload = Seq2SeqAttention(unit, n_labels=d["val"][2].shape[1], emb=HP["embedding"], hidden=HP["hidden_units"],
                              dropout=HP["dropout"])
    reload.load_state_dict(torch.load(ck, map_location="cpu")["state_dict"])
    Xva, Mva, Yva = (np.asarray(a, np.float32) for a in d["val"][:3])
    if abs(val_loss(reload, Xva, Mva, Yva) - tr["best_validation_ce"]) > 1e-6:
        raise RuntimeError(f"{unit}/{fold['fold']}/s{seed}: the saved model does not reproduce its validation loss")
    pv = probabilities(reload, Xva, Mva)
    thr = select_threshold(pv, Yva)
    Xte, Mte = (np.asarray(a, np.float32) for a in d["test_inputs"])
    pt = np.ascontiguousarray(probabilities(reload, Xte, Mte), np.float32)
    npy = cdir / "sealed_test_probs.npy"
    tmp = cdir / "sealed_test_probs.tmp.npy"
    np.save(tmp, pt)
    tmp.replace(npy)
    rec = {"method": NAME, "version": VERSION, "unit": unit, "fold": fold["fold"], "family": fold["family"],
           "seed": seed, "identity": identity(unit, fold, seed, cap or HP["update_cap"]), "code": code_identity(),
           "hp": HP, "threshold": thr, "decision_grid": list(DECISION_GRID),
           "validation": metrics(pv, Yva, thr), "n_validation_windows": int(len(Yva)),
           "n_test_windows": int(len(pt)), "sealed_test_sha256": paths.sha_file(npy), "sealed_test_read": False,
           "checkpoint_sha256": paths.sha_file(ck),
           "parameters": int(sum(p.numel() for p in reload.parameters())), **tr}
    paths.write_json(cdir / "record.json", rec)
    return rec


def sealed_probs(unit, fold, seed, out=None) -> np.ndarray:
    """OPEN-TEST ONLY: the sealed test probabilities, refused if the cell is incomplete or changed."""
    if not cell_complete(unit, fold, seed, out):
        raise RuntimeError(f"adapted Yu {unit}/{fold['fold']}/s{seed}: missing or changed")
    return np.load(cell_dir(unit, fold["fold"], seed, out) / "sealed_test_probs.npy").astype(np.float64)


def record(unit, fold_id, seed, out=None) -> dict:
    return paths.read_json(cell_dir(unit, fold_id, seed, out) / "record.json")
