# -*- coding: utf-8 -*-
"""Step 3b-i: the KYPO split (EEMARL v3). No randomness, no seed — mirrors casinolimit_encoder/cl_split.py.

  unit       one run = one trainee (one KYPO sandbox attempt). A run is never split across folds.
  stratify   by training (the 7 KYPO scenarios). Within each training the runs are sorted by number of
             steps (longest first, ties by name) and dealt round-robin to the folds on ONE global
             counter continuing across trainings (training sorted by name). One continuing round-robin
             keeps fold sizes balanced (differ by at most one), and because every KYPO training has at
             least K runs (the smallest, SQL injection, has 8), each training's runs span all five folds
             — so no fold can miss a training. (Plain round-robin, not snake: a snake's lap reversal at a
             training boundary could skip a fold for a small training.)
  folds      K = 5. For test fold Fi: validation = F(i+1) (F5 -> F1), training = the other three.

The roles (test / val / train) and K = 5 are CasinoLimit's; only the dealing is stratified by training,
because KYPO has seven scenarios of very uneven size.
"""
from __future__ import annotations

import collections

K = 5
FOLD_NAMES = tuple(f"K{i + 1}" for i in range(K))
APPROVED_ON = "2027-01-02"


def _run_training_length(steps):
    """run -> (training, n_steps)."""
    n = collections.Counter(s["run"] for s in steps)
    tr = {s["run"]: s["training"] for s in steps}
    return {r: (tr[r], n[r]) for r in n}


def assign(steps, k: int = K) -> dict:
    """run -> fold name. Stratified round-robin: sort within each training (longest first, ties by
    name), deal across trainings (sorted by name) on one continuing global counter."""
    info = _run_training_length(steps)
    out = {}
    i = 0
    for training in sorted({t for t, _ in info.values()}):
        runs = [r for r in info if info[r][0] == training]
        runs.sort(key=lambda r: (-info[r][1], r))
        for r in runs:
            out[r] = FOLD_NAMES[i % k]
            i += 1
    return out


def folds(steps) -> list[dict]:
    """The 5 folds: test, validation and training runs."""
    fold_of = assign(steps)
    by = collections.defaultdict(list)
    for r, f in fold_of.items():
        by[f].append(r)
    out = []
    for i, name in enumerate(FOLD_NAMES):
        val = FOLD_NAMES[(i + 1) % K]
        out.append({"fold": name, "test_runs": sorted(by[name]), "val_runs": sorted(by[val]),
                    "train_runs": sorted(r for f in FOLD_NAMES if f not in (name, val) for r in by[f])})
    return out
