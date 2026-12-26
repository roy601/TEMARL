# -*- coding: utf-8 -*-
"""EEMARL v3 wiring (Stage 0). IMPORT THIS MODULE FIRST, then call `load(dataset)`. One dataset per process.

  camlds       multifront's three-attack world, unchanged: mf_common (three attack slots), K = 2, dead-end exposure 0.4,
               folds MF1-MF5 (mf_folds) and bundles (mf_bundles). CAM-LDS keeps its own goals (D1.0 'd1').
  casinolimit  casinolimit_transfer/ct_setup.py (frozen 2026-12-24): the same world on CasinoLimit, folds CL1-CL5. v3
               adds a trace-grounded goal (v3_goal.py) by wrapping env_cmd.make_spec in this process only: target zone,
               goal commands and P1 eligibility are set on each spec AFTER the frozen make_spec has drawn its uniforms,
               so every uniform is the frozen one. With goal 'none' nothing is wrapped (the frozen transfer world).

No file outside `EEMARL v3/` is edited, on disk or in its bytes. The frozen code's own identity (which pins its files) is
part of `code_identity`, with the bytes of every v3 file that decides a number.

Development data rule (PLAN.md section 4): v3 development reads only the TRAIN and SELECT runs of a fold. `dev_bundles`
refuses the evaluation split; the confirmation stage will have its own opening command.
"""
from __future__ import annotations

import sys
import types
from pathlib import Path

START = Path.cwd()                                   # before the frozen code changes the working folder
HERE = Path(__file__).resolve().parent               # EEMARL v3
REPO = HERE.parent
V2 = REPO / "EEMARL v2 pilot (exploratory)"
MFDIR, CTDIR = V2 / "multifront", V2 / "casinolimit_transfer"
MISSION = V2 / "casinolimit_mission_v1_2_corrected" / "mission.py"
RESULTS = HERE / "results"
VERSION = "EEMARL v3 world 0.1 (2026-12-26)"
NUMERICAL_FILES = ("v3_setup.py", "v3_goal.py", "v3_knowledge.py", "v3_rules.py", "v3_headroom.py", "v3_encoder.py")
DATASETS = ("camlds", "casinolimit")
FOLDS = {"camlds": tuple(f"MF{k}" for k in range(1, 6)), "casinolimit": tuple(f"CL{k}" for k in range(1, 6))}
DEV_FOLDS = {"camlds": ("MF1", "MF4"), "casinolimit": ("CL1", "CL4")}      # their SELECT runs are scored in development
DECISIVE_FOLDS = {"camlds": ("MF1", "MF3", "MF4"), "casinolimit": ("CL1", "CL3", "CL4")}
SCORE_OFFSET, SCORE_BUNDLES = 5000, 240              # the tuning study's fresh select bundles (ts_common.FRESH)
LEARNER_SEEDS = tuple(range(10, 20))                 # seeds of the frozen confirmation / transfer cells

_WORLD = None


def _frozen_camlds():
    for p in (str(MFDIR),):
        if p in sys.path:
            sys.path.remove(p)
        sys.path.insert(0, p)
    import mf_common as C  # noqa: E402  (three slots; v.1, simulator and concurrent_training on sys.path)
    import heuristics as H  # noqa: E402  (concurrent/, frozen 2026-12-18)
    import mf_adapter as MA  # noqa: E402
    import mf_bundles as B  # noqa: E402
    import mf_folds as MF  # noqa: E402
    cfg, _ = C.cells.config()
    return dict(C=C, H=H, MA=MA, B=B, MF=MF, E=C.E, S=C.S, AD=C.AD, EV0=C.EV0, cells=C.cells, paths=C.paths,
                cfg=cfg, crules=C.WORLD, frozen_identity=C.code_identity, CW=None)


def _frozen_casinolimit():
    if str(CTDIR) in sys.path:
        sys.path.remove(str(CTDIR))
    sys.path.insert(0, str(CTDIR))
    import ct_setup as CS  # noqa: E402  (first: wires CasinoLimit into the frozen code, checks every width)
    import heuristics as H  # noqa: E402
    import mf_adapter as MA  # noqa: E402
    MF, B = sys.modules["mf_folds"], sys.modules["mf_bundles"]
    cfg, _ = CS.cells.config()
    return dict(C=CS.MFC, H=H, MA=MA, B=B, MF=MF, E=CS.E, S=CS.S, AD=CS.AD, EV0=CS.MFC.EV0, cells=CS.cells,
                paths=CS.paths, cfg=cfg, crules=CS.MFC.WORLD, frozen_identity=CS.code_identity, CW=CS.CW)


def _goal_labels(CW, G):
    table = CW.tactic_table()
    return frozenset(i for i, t in enumerate(CW.LABELS) if table[t]["tactic"] == G.GOAL_TACTIC)


def _wrap_make_spec(E, G, rule, labels):
    """env_cmd.make_spec of this process, followed by v3_goal (cached per run: the goal reads no draw). The frozen
    function draws the uniforms first, so they are unchanged."""
    frozen = E.make_spec
    cache = {}

    def make_spec(run, rng, meta):
        spec = frozen(run, rng, meta)
        G.check_pair(spec, run)
        if run["id"] not in cache:
            cache[run["id"]] = G.goal_flags(run["commands"], run["positions"], rule, labels)
        return G.with_goal(spec, *cache[run["id"]], E.POS_ID)

    make_spec.v3_frozen = frozen
    make_spec.v3_rule = rule
    E.make_spec = make_spec
    return frozen


def load(dataset: str, goal: str = None):
    """The world of one dataset in this process (namespace). `goal`: CasinoLimit's goal rule (v3_goal.RULES);
    CAM-LDS keeps its own goals and takes no rule."""
    global _WORLD
    import v3_goal as G
    if dataset not in DATASETS:
        raise ValueError(f"dataset must be one of {DATASETS}")
    if dataset == "camlds" and goal not in (None, "camlds"):
        raise ValueError("CAM-LDS keeps its own goal commands (D1.0 'd1'); no goal rule applies")
    rule = "camlds" if dataset == "camlds" else (goal or G.DEFAULT)
    if dataset == "casinolimit" and rule not in G.RULES:
        raise ValueError(f"unknown goal rule {rule!r}; rules: {G.RULES}")
    if _WORLD is not None:
        if (_WORLD.dataset, _WORLD.goal) != (dataset, rule):
            raise RuntimeError(f"this process already holds {_WORLD.dataset} (goal {_WORLD.goal}): one world per process")
        return _WORLD
    d = _frozen_camlds() if dataset == "camlds" else _frozen_casinolimit()
    w = types.SimpleNamespace(dataset=dataset, goal=rule, folds=FOLDS[dataset], dev_folds=DEV_FOLDS[dataset],
                              decisive_folds=DECISIVE_FOLDS[dataset], goal_labels=frozenset(), frozen_make_spec=None, **d)
    if dataset == "casinolimit":
        w.goal_labels = _goal_labels(w.CW, G)
        if rule != "none":
            w.frozen_make_spec = _wrap_make_spec(w.E, G, rule, w.goal_labels)
    if tuple(w.MF.FOLDS) != w.folds:
        raise RuntimeError(f"{dataset}: folds are {w.MF.FOLDS}")
    _WORLD = w
    code_identity()
    return w


def world():
    if _WORLD is None:
        raise RuntimeError("call v3_setup.load(dataset) first")
    return _WORLD


def dev_bundles(fold: str, cell_seed: int, n: int, starts: str = "aligned"):
    """Fixed bundles of a fold's SELECT runs (development). The evaluation split is refused here."""
    w = world()
    if fold not in w.folds:
        raise ValueError(f"unknown fold {fold}")
    return w.B.fixed_bundles("select", fold, int(cell_seed), int(n), w.cfg, starts)


def score_bundles(fold: str, seed: int):
    """The fresh select bundles on which the frozen learner cells were scored (ts_cell: seed + 5000, 240 bundles)."""
    return dev_bundles(fold, int(seed) + SCORE_OFFSET, SCORE_BUNDLES)


_DISK = None


def code_identity():
    """Bytes of every v3 file that decides a number, the goal rule and the frozen code's own identity. Refuses to
    continue if a v3 file changed while the process ran."""
    global _DISK
    w = world()
    now = w.paths.fingerprint({"version": VERSION, "dataset": w.dataset, "goal": w.goal,
                               "files": {n: w.paths.sha_lf(HERE / n) for n in NUMERICAL_FILES if (HERE / n).exists()},
                               "frozen": w.frozen_identity()})
    if _DISK is None:
        _DISK = now
    if now != _DISK:
        raise RuntimeError("EEMARL v3 code changed while this process was running. Restart it.")
    return _DISK
