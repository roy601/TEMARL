# -*- coding: utf-8 -*-
"""Step 2: a goal-stage probe on the frozen history encoder, and its gate.

The probe reads the history row h that the actor already gets for a stream (the encoder's embedding of the
commands seen so far) and gives the probability that the stream's NEXT command is a goal command that counts (it
runs in its target zone). It is fitted on the fold's TRAINING runs only; the gate is measured on its SELECT runs.
The fold's evaluation runs never reach this file.

Gate (PROTOCOL.json, written before any probe was fitted):
  G1  pooled AUC (goal vs non-goal, every command index) at least 0.05 above a time-only logistic on the index;
  G2  time-matched first-goal AUC >= 0.70: each run's FIRST goal command against every non-goal command whose
      index is within 2 of it, in the select runs of the fold.
"""
from __future__ import annotations

from p1_common import H_DIM, M, RESULTS, cells, goal_flags, paths, spec_of  # first: sys.path

import numpy as np  # noqa: E402
import torch  # noqa: E402

import mf_encoders as X  # noqa: E402
import mf_folds as MF  # noqa: E402
from eemarl.envs.env import decision_history  # noqa: E402

L2 = 1e-2
ITERS = 200
GATE = {"auc_over_time": 0.05, "first_goal_auc": 0.70, "window": 2}
PROBES = RESULTS / "probes"


def split_runs(fold_id, split):
    if split not in ("train", "select"):
        raise ValueError("the probe uses training and select runs only")
    runs = MF.all_runs()
    return [runs[r] for r in sorted(r for ids in MF.parts(MF.fold_index(fold_id))[split].values() for r in ids)]


def run_rows(bank, spec):
    """Rows of one recording: history row before each command, goal flag of the command, command index."""
    tb = bank.table(spec)
    return (np.stack([decision_history(tb, t) for t in range(spec.horizon)]).astype(np.float64),
            goal_flags(spec), np.arange(spec.horizon))


def rows_of(bank, runs, cfg):
    out = [run_rows(bank, spec_of(r, cfg)) for r in runs]
    return [o[0] for o in out], [o[1] for o in out], [o[2] for o in out]


def fit_logistic(x, y, l2=L2, iters=ITERS):
    """Class-balanced L2 logistic regression on standardised inputs (deterministic LBFGS, float64).
    -> (w, b) on the ORIGINAL input scale: p = sigmoid(x @ w + b)."""
    x, y = np.asarray(x, np.float64), np.asarray(y, np.float64)
    if not 0 < y.sum() < len(y):
        raise ValueError("the training rows need goal and non-goal commands")
    mu, sd = x.mean(0), x.std(0) + 1e-6
    z = torch.as_tensor((x - mu) / sd)
    t = torch.as_tensor(y)
    pos = float(y.mean())
    wt = torch.where(t > 0, torch.tensor(0.5 / pos, dtype=torch.float64), torch.tensor(0.5 / (1 - pos), dtype=torch.float64))
    w = torch.zeros(z.shape[1], dtype=torch.float64, requires_grad=True)
    b = torch.zeros(1, dtype=torch.float64, requires_grad=True)
    opt = torch.optim.LBFGS([w, b], max_iter=iters, line_search_fn="strong_wolfe", tolerance_grad=1e-10,
                            tolerance_change=1e-12, history_size=20)

    def closure():
        opt.zero_grad()
        loss = (wt * torch.nn.functional.binary_cross_entropy_with_logits(z @ w + b, t, reduction="none")).mean() \
            + l2 * (w * w).sum()
        loss.backward()
        return loss
    opt.step(closure)
    W = w.detach().numpy() / sd
    return W, float(b.detach().numpy()[0] - (mu * W).sum())


def predict(x, w, b):
    return 1.0 / (1.0 + np.exp(-(np.asarray(x, np.float64) @ np.asarray(w, np.float64) + b)))


def auc(pos, neg):
    """P(score of a positive > score of a negative), ties count one half."""
    pos, neg = np.asarray(pos, np.float64), np.asarray(neg, np.float64)
    if not len(pos) or not len(neg):
        return None
    allv = np.concatenate([pos, neg])
    order = np.argsort(allv, kind="mergesort")
    ranks = np.empty(len(allv))
    s = allv[order]
    i = 0
    while i < len(s):                                # average ranks of ties
        j = i
        while j + 1 < len(s) and s[j + 1] == s[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    rp = ranks[:len(pos)].sum()
    return float((rp - len(pos) * (len(pos) + 1) / 2.0) / (len(pos) * len(neg)))


def time_features(t):
    t = np.asarray(t, np.float64) / 50.0
    return np.stack([t, t * t], 1)


def first_goal_auc(probs, flags, window=GATE["window"]):
    """Mean over runs with a goal command of: share of the matched non-goal commands (any run, index within
    `window` of the run's first goal command) that score below the first goal command (ties one half)."""
    neg = [(t, p) for pr, fl in zip(probs, flags) for t, (p, g) in enumerate(zip(pr, fl)) if not g]
    out = []
    for pr, fl in zip(probs, flags):
        idx = np.flatnonzero(fl)
        if not len(idx):
            continue
        t0 = int(idx[0])
        m = [p for t, p in neg if abs(t - t0) <= window]
        if m:
            out.append(auc([pr[t0]], m))
    return float(np.mean(out)) if out else None


def gate_of(probe_train, sel, w, b):
    """Gate numbers on the select rows. probe_train: (time weights) fitted on the training rows."""
    (xs, ys, ts), (wt, bt) = sel, probe_train
    p = [predict(x, w, b) for x in xs]
    q = [predict(time_features(t), wt, bt) for t in ts]
    yy = np.concatenate(ys)
    pp, qq = np.concatenate(p), np.concatenate(q)
    a_probe, a_time = auc(pp[yy], pp[~yy]), auc(qq[yy], qq[~yy])
    fg = first_goal_auc(p, ys)
    g1 = a_probe is not None and a_time is not None and a_probe >= a_time + GATE["auc_over_time"]
    g2 = fg is not None and fg >= GATE["first_goal_auc"]
    return {"auc_probe": a_probe, "auc_time_only": a_time, "first_goal_auc": fg, "G1": bool(g1), "G2": bool(g2),
            "passed": bool(g1 and g2), "select_runs": len(xs), "select_goal_commands": int(yy.sum()),
            "first_goal_auc_time_only": first_goal_auc(q, ys)}


def identity(fold_id, seed, encoder_sha, cfg):
    tr = split_runs(fold_id, "train")
    return paths.fingerprint({"fold": fold_id, "seed": int(seed), "encoder_checkpoint_sha256": encoder_sha,
                              "train_runs": paths.fingerprint([r["id"] for r in tr]),
                              "select_runs": paths.fingerprint([r["id"] for r in split_runs(fold_id, "select")]),
                              "l2": L2, "iters": ITERS, "gate": GATE, "window": int(cells.data.W),
                              "code": paths.sha_lf(__file__), "env_goals": cfg.goals})


def path_of(fold_id, seed, root=PROBES):
    return root / f"{fold_id}_s{int(seed)}.json"


def fit(fold_id, seed, encoder, encoder_sha, cfg):
    """Probe + gate of one (fold, encoder seed). Training rows: the fold's training runs only."""
    bank = M.HistoryBank(encoder, cells.data.W, "cpu")
    xs, ys, ts = rows_of(bank, split_runs(fold_id, "train"), cfg)
    x, y, t = np.concatenate(xs), np.concatenate(ys), np.concatenate(ts)
    w, b = fit_logistic(x, y)
    wt, bt = fit_logistic(time_features(t), y)
    g = gate_of((wt, bt), rows_of(bank, split_runs(fold_id, "select"), cfg), w, b)
    return {"fold": fold_id, "seed": int(seed), "identity": identity(fold_id, seed, encoder_sha, cfg),
            "weights": [float(v) for v in w], "bias": b, "time_only": {"weights": [float(v) for v in wt], "bias": bt},
            "train_rows": int(len(y)), "train_goal_commands": int(y.sum()),
            "train_auc_probe": auc(predict(x, w, b)[y], predict(x, w, b)[~y]), "gate": g}


def ensure(fold_id, seed, cfg, enc_home=None, root=PROBES):
    """The stored probe if it belongs to this encoder and code, else fit and store it."""
    rec = X.record(fold_id, seed, enc_home)
    if rec is None:
        raise RuntimeError(f"encoder {fold_id}/s{seed} is missing")
    want = identity(fold_id, seed, rec["checkpoint_sha256"], cfg)
    p = path_of(fold_id, seed, root)
    if p.exists():
        old = paths.read_json(p)
        if old.get("identity") == want:
            return old, False
    model, rec = X.load(fold_id, seed, "cpu", enc_home)
    out = fit(fold_id, seed, model, rec["checkpoint_sha256"], cfg)
    paths.write_json(p, out)
    return out, True


def load(fold_id, seed, cfg, enc_home=None, root=PROBES):
    """The stored probe; refuses one that belongs to another encoder or code version."""
    rec = X.record(fold_id, seed, enc_home)
    p = path_of(fold_id, seed, root)
    if rec is None or not p.exists():
        return None
    pr = paths.read_json(p)
    return pr if pr.get("identity") == identity(fold_id, seed, rec["checkpoint_sha256"], cfg) else None


def sha(probe):
    return None if probe is None else paths.fingerprint({"identity": probe["identity"], "weights": probe["weights"],
                                                         "bias": probe["bias"]})


def step2_kept(probes, need=4):
    """PROTOCOL: step 2 stays in the pilot if at least 4 of the 6 pilot encoders pass the gate."""
    if any(p is None for p in probes):
        raise RuntimeError("a pilot probe is missing")
    return sum(bool(p["gate"]["passed"]) for p in probes) >= need


def as_tensors(probe, device="cpu"):
    if len(probe["weights"]) != H_DIM:
        raise ValueError("probe width differs from the history width")
    return (torch.as_tensor(np.asarray(probe["weights"], np.float32), device=device),
            torch.tensor(float(probe["bias"]), device=device))
