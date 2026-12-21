# -*- coding: utf-8 -*-
"""Five run-grouped folds for bundles of three attacks with three different target zones.

Rule (outcome-free): within each target zone the usable runs are sorted by name; run i belongs to part i mod 5.
Fold k evaluates part k, selects checkpoints on part (k + 1) mod 5 and trains on the other three parts.
So every usable run is evaluated in exactly one fold and is never used to train or select in that fold.

Usable = the scenario's target is a defended zone, the run is P1-eligible and it has at least MIN_COMMANDS
commands. Scenario S4 (target: firewall, no agent) and S5 (3 commands) are not usable: they only add training
sequences to the ENCODER of every fold and are never replayed in a bundle.

What this can show: new RUNS (variants) of attack families that were seen in training. It cannot show anything
about unseen attack families: the User zone has one family (S6) and the LAN zone has one usable family (S3).
The parts called "evaluation" were already seen in earlier studies of this project, so results are exploratory.
"""
from __future__ import annotations

from functools import lru_cache

from mf_common import E, cells

N_FOLDS = 5
FOLDS = tuple(f"MF{k + 1}" for k in range(N_FOLDS))
MIN_COMMANDS = 5
GOALS = "d1"


@lru_cache(maxsize=1)
def all_runs():
    """run id -> run record (commands, positions, goal flags) of the 34 recorded attacks."""
    f = cells.folds()[0]
    names = sorted({s["run"] for s in f["_steps"]})
    return {r["id"]: r for r in cells.P.runs(dict(f, train_runs=names), "train")}


@lru_cache(maxsize=1)
def groups():
    """target zone (1 DMZ, 2 LAN, 3 User) -> sorted usable run ids."""
    meta, out = E.scenario_metadata(GOALS), {}
    for rid, r in all_runs().items():
        m = meta[r["scenario"]]
        if m["target"] in E.ZONE_AGENT and m["p1"] and any(r["goal"]) and len(r["commands"]) >= MIN_COMMANDS:
            out.setdefault(int(m["target"]), []).append(rid)
    return {z: tuple(sorted(v)) for z, v in sorted(out.items())}


def parts(k: int):
    """{'eval' | 'select' | 'train': {zone: run ids}} of fold k (0-based)."""
    if not 0 <= k < N_FOLDS:
        raise ValueError(k)
    role = lambda i: "eval" if i % N_FOLDS == k else "select" if i % N_FOLDS == (k + 1) % N_FOLDS else "train"
    out = {s: {z: [] for z in groups()} for s in ("train", "select", "eval")}
    for z, ids in groups().items():
        for i, rid in enumerate(ids):
            out[role(i)][z].append(rid)
    return out


def fold_index(fold_id: str) -> int:
    if fold_id not in FOLDS:
        raise ValueError(f"unknown fold {fold_id!r}; folds: {FOLDS}")
    return FOLDS.index(fold_id)


def encoder_fold(fold_id: str) -> dict:
    """The fold in v.1's format for the encoder registry: training runs + the two unusable runs, checkpoint
    selection on the fold's select runs. The evaluation runs are NOT in the dict (no window of them is built)."""
    p = parts(fold_index(fold_id))
    usable = {r for ids in groups().values() for r in ids}
    extra = sorted(set(all_runs()) - usable)
    train = sorted([r for ids in p["train"].values() for r in ids] + extra)
    val = sorted(r for ids in p["select"].values() for r in ids)
    held = {r for ids in p["eval"].values() for r in ids}
    if set(train) & set(val) or held & (set(train) | set(val)):
        raise AssertionError("overlapping split")
    base = cells.folds()[0]
    keep = set(train) | set(val)
    return {"condition": base["condition"], "family": "multifront_run_grouped", "fold": fold_id,
            "train_runs": train, "val_runs": val, "test_runs": [],
            "_steps": [s for s in base["_steps"] if s["run"] in keep]}


def describe():
    return {f: parts(k) for k, f in enumerate(FOLDS)}
