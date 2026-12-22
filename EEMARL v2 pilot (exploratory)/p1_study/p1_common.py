# -*- coding: utf-8 -*-
"""Shared setup of the P1 study (EEMARL v2, exploratory, 2026-12-22).

The multi-front pilot is imported READ-ONLY. No file of multifront/, concurrent/, concurrent_training/ or EEMARL v.1
is edited, and their bytes are part of `code_identity`. World, folds, bundles, encoder protocol, actor, budget and
hyperparameters are the multi-front ones; everything new lives in this folder.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MFDIR = HERE.parent / "multifront"
if str(MFDIR) not in sys.path:
    sys.path.insert(0, str(MFDIR))

import numpy as np  # noqa: E402
import mf_common as C  # noqa: E402  first: stream count, v.1 on sys.path, working folder becomes EEMARL v.1

for _p in (str(HERE),):                              # this folder first again (mf_common put its folders in front)
    if _p in sys.path:
        sys.path.remove(_p)
    sys.path.insert(0, _p)

paths, cells, E, S, M, AD, trainer = C.paths, C.cells, C.E, C.S, C.M, C.AD, C.trainer
A, NA, N_SLOTS, H_DIM, WORLD = C.A, C.NA, C.N_SLOTS, C.H_DIM, C.WORLD
VERSION = "P1 study 0.1 (2026-12-22)"
RESULTS = HERE / "results"                           # small JSON results, kept in git
HOME = paths.RESULTS / "p1_study"                    # inside v.1's git-ignored standalone results
DEV_SEEDS = (100, 101, 102)
PILOT_FOLDS = ("MF1", "MF4")
FRESH = 5000                                         # + cell seed: uniforms of the fresh select bundles that score
NUMERICAL_FILES = ("p1_common.py", "goal_probe.py", "p1_model.py", "p1_train.py", "p1_cell.py", "p1_diagnose.py")
MF_RESULTS = MFDIR / "results"                       # the opened multi-front study (read only)


def goal_flags(spec) -> np.ndarray:
    """Per command of a recording: a goal command that counts when it runs in its recorded zone (the target)."""
    return np.array([bool(spec.goal_cmd[t]) and int(spec.positions[t]) == spec.target for t in range(spec.horizon)],
                    bool)


_META = {}


def spec_of(run, cfg):
    """Commands, zones and goal flags of a run (the uniforms are not used by any caller)."""
    if cfg.goals not in _META:
        _META[cfg.goals] = E.scenario_metadata(cfg.goals)
    return E.make_spec(run, np.random.default_rng(0), _META[cfg.goals])


def _disk_identity():
    """Code only. PROTOCOL.json is recorded in every result (protocol_sha) but is not part of the identity: it is
    a draft that the study owner freezes later, and freezing it must not invalidate the pilot. Every number the
    protocol names is a constant in these files."""
    return paths.fingerprint({"files": {n: paths.sha_lf(HERE / n) for n in NUMERICAL_FILES},
                              "multifront": C.code_identity(), "version": VERSION})


def protocol_sha():
    return paths.sha_lf(HERE / "PROTOCOL.json")


_LOADED = None


def code_identity():
    """Bytes of every file that decides a number. Refuses to continue if one changed while the process ran."""
    global _LOADED
    now = _disk_identity()
    if _LOADED is None:
        _LOADED = now
    if now != _LOADED:
        raise RuntimeError("P1-study code or protocol changed while this process was running. Restart it.")
    return _LOADED
