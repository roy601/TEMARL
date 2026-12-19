# -*- coding: utf-8 -*-
"""Shared setup for concurrent training (EEMARL v2, exploratory). Importing this puts EEMARL v.1 and the
concurrent simulator on sys.path and loads the frozen data; nothing there is edited."""
from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
V2 = HERE.parent
V1 = V2.parent / "EEMARL v.1"
SIM_DIR = V2 / "concurrent"
for p in (str(V1), str(SIM_DIR), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)
os.chdir(V1)                                   # v.1 resolves its data relative to its own folder

import sim as S  # noqa: E402  concurrent sim 0.2, used through its public interface only
from eemarl import arms, cells, paths  # noqa: E402
from eemarl.envs.env import E, decision_history  # noqa: E402
from eemarl.marl import trainer  # noqa: E402

M = trainer.M                                   # frozen mappo_cmd
VERSION = "concurrent training 0.1 (2026-12-19)"
N_SLOTS = 2                                     # streams per bundle
H_DIM = M.H_DIM
MAX_STEPS = cells.MAX_STEPS                     # 64: tick normaliser, as v.1's step feature
LOCAL_FILES = ("common.py", "bundles.py", "adapter.py", "actor.py", "train.py", "evaluate.py", "cell.py")


def _disk_code_identity():
    """Local code that changes numbers + the wrapped simulator + v.1's execution identity."""
    return paths.fingerprint({"local": {p: paths.sha_lf(HERE / p) for p in LOCAL_FILES},
                              "concurrent_sim": paths.sha_lf(SIM_DIR / "sim.py"),
                              "sim_version": S.VERSION, "v1": paths.execution_code_identity()})


_LOADED_IDENTITY = _disk_code_identity()


def code_identity():
    if _disk_code_identity() != _LOADED_IDENTITY:
        raise RuntimeError("Numerical code changed while this process was running. Restart the command.")
    return _LOADED_IDENTITY
