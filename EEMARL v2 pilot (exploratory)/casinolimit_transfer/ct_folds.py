# -*- coding: utf-8 -*-
"""Five CasinoLimit folds for bundles of three attacks. ct_setup registers this module as `mf_folds`, so every frozen
multifront / tuning-study module that reads the folds reads these (same functions, same return shapes).

Rule (outcome-free, no randomness): CL 1.0's split (casinolimit_encoder/cl_split.py, approved 2026-11-12). Attackers are
sorted by number of commands (longest first, ties by name) and dealt to F1..F5 in snake order. Fold CLk evaluates
CL 1.0's test fold Fk, selects checkpoints on its validation fold F(k+1) (F5 -> F1) and trains on the other three: the
same eval / select / train roles as multifront's parts (k, k + 1, the rest). Every attacker is evaluated in exactly one
fold and is never used to train or select in that fold.

Usable = at least MIN_COMMANDS commands (multifront's 5). CasinoLimit records no goal and no target zone, so every attack
is in one group (GROUP) and no attack is P1-eligible. The unusable attackers only add training sequences to every fold's
ENCODER (multifront's rule for S4 and S5) and are never replayed in a bundle.

What this can show: new ATTACKERS of the same CTF challenge (one scenario, one network). These attackers were analysed
before: CL 1.0 (prediction, test opened 2026-11-13) and CL-D1.0 (single-attack deception, test opened 2026-12-01) used
the same folds. EEMARL v2 itself has never been run or tuned on CasinoLimit.
"""
from __future__ import annotations

from functools import lru_cache

import cl_world as CW
from mf_common import cells  # noqa: F401  (ct_setup has installed the CasinoLimit runtime)

N_FOLDS = 5
FOLDS = tuple(f"CL{k + 1}" for k in range(N_FOLDS))
SOURCE = tuple(f"F{k + 1}" for k in range(N_FOLDS))          # CL 1.0's fold names: CLk evaluates Fk
MIN_COMMANDS = 5
GOALS = "d1"
GROUP = 0                                                  # one group: CasinoLimit has no target zones


@lru_cache(maxsize=1)
def source_folds():
    f = {x["fold"]: x for x in CW.folds()}
    if tuple(sorted(f)) != SOURCE:
        raise RuntimeError(f"CL 1.0 folds are {sorted(f)}, expected {SOURCE}")
    return f


@lru_cache(maxsize=1)
def all_runs():
    """run id -> run record (commands, machines, no goal) of the 114 CasinoLimit attackers."""
    out = {r["id"]: r for r in CW.all_runs()}
    if len(out) != 114:
        raise RuntimeError(f"{len(out)} CasinoLimit runs, expected 114")
    return out


def usable(run) -> bool:
    return len(run["commands"]) >= MIN_COMMANDS


@lru_cache(maxsize=1)
def groups():
    """{GROUP: sorted usable run ids}."""
    return {GROUP: tuple(sorted(rid for rid, r in all_runs().items() if usable(r)))}


@lru_cache(maxsize=None)
def _parts(k: int):
    f, runs = source_folds()[SOURCE[k]], all_runs()
    pick = lambda names: tuple(sorted(r for r in names if usable(runs[r])))
    out = {"train": pick(f["train_runs"]), "select": pick(f["val_runs"]), "eval": pick(f["test_runs"])}
    a, b, c = (set(out[s]) for s in ("train", "select", "eval"))
    if a & b or a & c or b & c or (a | b | c) != set(groups()[GROUP]):
        raise AssertionError("the CasinoLimit parts overlap or miss a usable run")
    return out


def parts(k: int):
    """{'eval' | 'select' | 'train': {GROUP: run ids}} of fold k (0-based)."""
    if not 0 <= k < N_FOLDS:
        raise ValueError(k)
    return {s: {GROUP: list(ids)} for s, ids in _parts(k).items()}


def fold_index(fold_id: str) -> int:
    if fold_id not in FOLDS:
        raise ValueError(f"unknown fold {fold_id!r}; folds: {FOLDS}")
    return FOLDS.index(fold_id)


def encoder_fold(fold_id: str) -> dict:
    """The fold in v.1's format for the encoder registry: training runs + every unusable run, checkpoint selection on
    the fold's select runs. The evaluation runs are NOT in the dict (no window of them is built)."""
    p = _parts(fold_index(fold_id))
    extra = sorted(set(all_runs()) - set(groups()[GROUP]))
    train, val, held = sorted(p["train"] + tuple(extra)), sorted(p["select"]), set(p["eval"])
    if set(train) & set(val) or held & (set(train) | set(val)):
        raise AssertionError("overlapping split")
    keep = set(train) | set(val)
    return {"condition": "main", "family": "casinolimit_cl10_folds", "fold": fold_id,
            "train_runs": train, "val_runs": val, "test_runs": [],
            "_steps": [s for s in CW.CD.steps_for("main") if s["run"] in keep]}


def describe():
    return {f: parts(k) for k, f in enumerate(FOLDS)}
