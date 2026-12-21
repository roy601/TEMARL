# -*- coding: utf-8 -*-
"""Shared setup of the multi-front pilot (EEMARL v2, exploratory).

The frozen two-attack code in `../concurrent_training` is generic in the number of streams except for one
constant, `common.N_SLOTS`. This module sets it to 3 BEFORE the modules that read it at import (adapter, actor,
evaluate) are loaded, and refuses to run if one of them was already loaded with another value. No file of
`concurrent_training`, `concurrent` or EEMARL v.1 is edited; their bytes are part of `code_identity`.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
V2 = HERE.parent
CT = V2 / "concurrent_training"
for p in (str(CT), str(HERE)):
    if p in sys.path:
        sys.path.remove(p)
    sys.path.insert(0, p)

import common as C  # noqa: E402  (v.1 + simulator on sys.path; working folder becomes EEMARL v.1)

N_SLOTS = 3                                          # recorded attacks replayed at the same time
for _name in ("adapter", "actor", "evaluate"):
    if _name in sys.modules and getattr(sys.modules[_name], "N_SLOTS") != N_SLOTS:
        raise RuntimeError(f"{_name} is already loaded for {sys.modules[_name].N_SLOTS} streams: the multi-front "
                           "pilot needs its own process")
C.N_SLOTS = N_SLOTS

import actor as AC  # noqa: E402
import adapter as AD  # noqa: E402
import evaluate as EV0  # noqa: E402

if not AC.N_SLOTS == AD.N_SLOTS == EV0.N_SLOTS == N_SLOTS:
    raise RuntimeError("the shared concurrent modules were not loaded for three streams")

E, S, M = C.E, C.S, C.M
cells, paths, trainer = C.cells, C.paths, C.trainer
A, NA, H_DIM = E.N_AGENTS, E.N_ACTIONS, C.H_DIM
VERSION = "multi-front pilot 0.1 (2026-12-21)"

# The world. K = 2 and dead-end exposure 0.4 are EEMARL v.1's own values, fixed before this pilot.
PRIMARY_SETTING = "K2_dead0.4"
WORLD = S.SETTINGS[PRIMARY_SETTING]
MAX_OFFSET = 20
GOAL_LOSS_PENALTY = 5.0                              # training reward only; same value as the earlier pilots

NUMERICAL_FILES = ("mf_common.py", "mf_folds.py", "mf_bundles.py", "mf_adapter.py", "mf_actor.py", "mf_rollout.py",
                   "mf_train.py", "mf_evaluate.py", "mf_cell.py")


def _disk_identity():
    return paths.fingerprint({"files": {n: paths.sha_lf(HERE / n) for n in NUMERICAL_FILES},
                              "protocol": paths.sha_lf(HERE / "PROTOCOL.json"),
                              "shared": C.code_identity(), "n_slots": N_SLOTS, "version": VERSION})


_LOADED = None


def code_identity():
    """Bytes of every file that decides a number. Refuses to continue if one changed while the process ran."""
    global _LOADED
    now = _disk_identity()
    if _LOADED is None:
        _LOADED = now
    if now != _LOADED:
        raise RuntimeError("Multi-front code or protocol changed while this process was running. Restart it.")
    return _LOADED
