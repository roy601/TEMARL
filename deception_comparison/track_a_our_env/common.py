# -*- coding: utf-8 -*-
"""Shared helpers for the Track A comparators (our environment, draft protocol D1.2).

Loads a world's pinned env_cmd unchanged, evaluates a policy the way D1.0 does (one row of
episode_stats per spec) and gives the data of one fold. Nothing here builds a test spec.
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

import numpy as np
import torch

def _find_repo(start: Path) -> Path:
    """The repository root, found upward (works from the draft folders and from a frozen copy)."""
    for p in start.parents:
        if (p / "camlds_real_full_arch").is_dir() and (p / "casinolimit_d1").is_dir():
            return p
    raise RuntimeError("repository root not found")


REPO = _find_repo(Path(__file__).resolve())
E = None
WORLD = None
VAL_SEED = 100_000            # D1.0 and CL-D1.0: validation randomness 100000 + seed
REPEATS = 20                  # evaluation repeats per run (D1.0, CL-D1.0)


def load_world(name: str = "camlds"):
    """Register the world's env_cmd. CasinoLimit must run in its own process (cl_world enforces it)."""
    global E, WORLD
    if name == "camlds":
        sys.path.insert(0, str(REPO / "camlds_real_full_arch"))
        import run_d1  # noqa: F401
        import spec_d1
        spec_d1.require()                     # the pinned D1.0 environment, or refuse
    elif name == "casinolimit":
        sys.path.insert(0, str(REPO / "casinolimit_d1"))
        import cl_world  # noqa: F401  (verifies the pinned D1.0 files on import, or raises)
        import spec_cl_d1
        spec_cl_d1.require()                  # the pinned CL-D1.0 files, or refuse
    else:
        raise ValueError(name)
    E = sys.modules["env_cmd"]
    WORLD = name
    return E


def world_data(fold_index: int, seed: int, repeats: int = REPEATS):
    """(fold name, cfg, training runs, validation specs, max_steps) of the loaded world."""
    if WORLD == "camlds":
        import run_d1 as R
        fold = R.P.data.folds()[fold_index]
        cfg, _ = R.setting(None)
        va = R.specs(R.P.runs(fold, "val"), VAL_SEED + seed, repeats, cfg)
        return fold["fold"], cfg, R.P.runs(fold, "train"), va, 64
    if WORLD != "casinolimit":
        raise RuntimeError("call load_world first")
    import cl_world as C
    import run_cl
    if not np.array_equal(E.PAYOFF, C.PAYOFF):          # CL-D1.0's main table (D1.0's rule), not a sensitivity one
        raise RuntimeError("the CasinoLimit environment's payoff table is not CL-D1.0's main table")
    fold = C.folds()[fold_index]
    cfg = run_cl.setting("main")              # D1.0's primary setting (proposal reward); payoff = CL rule
    va = C.specs(C.runs(fold, "val"), VAL_SEED + seed, repeats)
    return fold["fold"], cfg, C.runs(fold, "train"), va, C.MAX_STEPS


def seed_all(s: int):
    random.seed(s)
    np.random.seed(s % 2 ** 32)
    torch.manual_seed(s)


def evaluate(policy, specs, cfg, max_steps):
    env = E.CommandEngagementEnv(cfg, max_steps)
    return [E.run_episode(env, s, policy) for s in specs]


def summary(rows):
    if not rows:
        raise ValueError("no episodes to summarise (empty specs)")
    e1 = float(np.mean([r["dwell"] for r in rows]))
    p = [r["protected"] for r in rows if r.get("p1", 0) > 0]
    return {"E1": e1, "P1": float(np.mean(p)) if p else None, "episodes": len(rows)}
