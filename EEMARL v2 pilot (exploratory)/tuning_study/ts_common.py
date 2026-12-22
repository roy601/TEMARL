# -*- coding: utf-8 -*-
"""Shared setup of the tuning study (EEMARL v2, exploratory; PROTOCOL.md 1.0, frozen 2026-12-23).

multifront/ is imported READ-ONLY. No file of multifront/, concurrent/, concurrent_training/, p1_study/ or EEMARL v.1
is edited, and their bytes are part of `code_identity`. World, folds, bundles, encoder recipe, actor network, budget
and checkpoint rule are multifront's. New here: the strict local input and own-window history (ts_strict), the critic
width (ts_model) and the 12 hyperparameter configurations (configs.json).

The three frozen files must be byte-identical (line endings aside) to the versions frozen in commit 46ed0611c:
importing this module refuses to continue otherwise.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MFDIR = HERE.parent / "multifront"
if str(MFDIR) not in sys.path:
    sys.path.insert(0, str(MFDIR))

import mf_common as C  # noqa: E402  first: stream count, v.1 on sys.path, working folder becomes EEMARL v.1

for _p in (str(HERE),):                              # this folder first again (mf_common put its folders in front)
    if _p in sys.path:
        sys.path.remove(_p)
    sys.path.insert(0, _p)

paths, cells, E, S, M, AD, trainer = C.paths, C.cells, C.E, C.S, C.M, C.AD, C.trainer
A, NA, N_SLOTS, H_DIM, WORLD = C.A, C.NA, C.N_SLOTS, C.H_DIM, C.WORLD
VERSION = "tuning study 1.0 (2026-12-23)"
RESULTS = HERE / "results"                           # small JSON results, kept in git
HOME = paths.RESULTS / "tuning_study"                # encoders: inside v.1's git-ignored standalone results
TUNING_FOLDS = ("MF1", "MF4")
STAGE_SEEDS = {"A": (300, 301), "B": (302, 303, 304)}
FRESH = 5000                                         # + cell seed: uniforms of the fresh select bundles that score
SCORE_BUNDLES = 240
P1_GUARD = 0.02                                      # ranking guard: mean P1 at least C00's - 0.02
DEFAULT = "C00"
FROZEN_SHA256 = {                                    # LF line endings (paths.sha_lf), as frozen in commit 46ed0611c
    "PROTOCOL.md": "c83de7fd4208e5456c225b579643b8ac57d23f729d69f2608a9154c3edd1ee5f",
    "CRITERIA.json": "9ec0fba592c1569852d1276d35eb08eb490915aca51da51374b74ae1b9a94842",
    "configs.json": "89e38f60eaca6e5abc84ba4ea6b1dbc2ef85d9fc12029213ac2ebe6730cdec0f"}
NUMERICAL_FILES = ("ts_common.py", "ts_strict.py", "ts_model.py", "ts_rollout.py", "ts_evaluate.py", "ts_train.py",
                   "ts_cell.py", "ts_tune.py")


def frozen_shas():
    return {n: paths.sha_lf(HERE / n) for n in FROZEN_SHA256}


_now = frozen_shas()
if _now != FROZEN_SHA256:
    raise RuntimeError("PROTOCOL.md, CRITERIA.json or configs.json differ from the frozen versions (commit 46ed0611c): "
                       + ", ".join(n for n in FROZEN_SHA256 if _now[n] != FROZEN_SHA256[n]))
CRITERIA = json.loads((HERE / "CRITERIA.json").read_text(encoding="utf-8"))
CONFIGS = json.loads((HERE / "configs.json").read_text(encoding="utf-8"))["configs"]
CONFIG_NAMES = tuple(sorted(CONFIGS))                # C00 .. C11: the order also breaks ties (lower number first)
if CRITERIA["tuning"]["configs_sha256"] != FROZEN_SHA256["configs.json"] or len(CONFIG_NAMES) != 12:
    raise RuntimeError("CRITERIA.json does not pin this configs.json")


def _disk_identity():
    return paths.fingerprint({"files": {n: paths.sha_lf(HERE / n) for n in NUMERICAL_FILES}, "frozen": frozen_shas(),
                              "multifront": C.code_identity(), "version": VERSION})


_LOADED = None


def code_identity():
    """Bytes of every file that decides a number. Refuses to continue if one changed while the process ran."""
    global _LOADED
    now = _disk_identity()
    if _LOADED is None:
        _LOADED = now
    if now != _LOADED:
        raise RuntimeError("Tuning-study code or protocol changed while this process was running. Restart it.")
    return _LOADED
