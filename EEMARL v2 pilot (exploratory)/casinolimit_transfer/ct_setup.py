# -*- coding: utf-8 -*-
"""CasinoLimit transfer of the tuning study's confirmation design (EEMARL v2, exploratory). IMPORT THIS MODULE FIRST.

The arms, the frozen configurations (strict_IPPO C00, MAPPO_CF_silent C10, IPPO_CF_strict C10), the world (three
attacks at once, K = 2, dead-end exposure 0.4, cost ramp, goal-loss penalty), the actor, the critics, the trainer, the
budget, the checkpoint rule, the encoder recipe and the evaluation code are the CAM-LDS study's, unchanged. Only the
data are CasinoLimit's. This module wires that up in one process, in this order, and edits no file on disk:

 1. casinolimit_d1/cl_world.py (CL-D1.0, frozen 2026-11-22) registers D1.0's frozen env_cmd, mappo_cmd and
    baselines_cmd with CasinoLimit's inputs: 66 techniques, the machines start, bastion, meet and intranet as the four
    defended zones (one honeypot each), no goal command and no target zone. It checks those files against SPEC_D1.json.
 2. RUNTIME stands in for D1.0's `run_d1` module, which EEMARL v.1 reads through `paths.load_camlds()`: CasinoLimit
    runs, folds and windows (casinolimit_encoder: cl_data, cl_port), the frozen encoder variants with 66 labels, the
    primary EnvConfig and the protocol 1.2 encoder budget. It is registered before any v.1 module asks for CAM-LDS.
 3. cells.MAX_STEPS = 512, the tick normaliser of the step features. v.1 and D1.0 set it to at least the longest run
    (CAM-LDS: 64 for 42 commands); CasinoLimit's longest run has 482 commands and CL-D1.0 froze 512. With the strict
    actor inputs only the central critic reads these features. Set like cl_port sets NT in the frozen encoder modules.
 4. multifront's mf_common (three attack slots), then ct_folds registered as `mf_folds` and ct_bundles as `mf_bundles`:
    every frozen module that imports those names gets the CasinoLimit folds and bundles.
 5. The frozen tuning-study modules. ts_strict and ts_rollout stop on CAM-LDS input widths (106 local, 304 local critic,
    633 central critic). They are run from their frozen bytes (SHA-256 pinned) with exactly the substitutions in PORTS:
    the same layout formulas give 90, 288 and 565 with 66 techniques and 5 positions. Nothing else differs.
 6. Checks that every frozen module took these inputs (`check()`).
"""
from __future__ import annotations

import hashlib
import importlib.util
import inspect
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent                        # EEMARL v2 pilot (exploratory)/casinolimit_transfer
V2 = HERE.parent
REPO = V2.parent
V1 = REPO / "EEMARL v.1"
MFDIR, TSDIR = V2 / "multifront", V2 / "tuning_study"
CFDIR = TSDIR / "confirmation"
CLD1 = REPO / "casinolimit_d1"
VERSION = "casinolimit transfer 0.1 (2026-12-24)"
MAX_STEPS = 512
LONGEST_RUN = 482
PRIMARY_REWARD = "proposal"                                   # run_d1.PRIMARY_REWARD (D1.0 decision D6)
ENCODER_BUDGET = {"allpos": 9152, "baseline": 9152, "gru_allpos": 18304, "lstm_allpos": 18304}  # run_d1, protocol 1.2
VAL_SEED, TEST_SEED = 100000, 200000                          # run_d1's; not used by this study
NUMERICAL_FILES = ("ct_setup.py", "ct_folds.py", "ct_bundles.py", "ct_core.py")
FROZEN_MF_BUNDLES = "fd8cc7f680bd2fbb3a2b4b5fa3de9b99e4252946b224d9abb783cded26dd2194"
PORTS = {                                                     # file: (frozen LF SHA-256, [(old, new)])
    "ts_strict.py": ("33116651dd0ccc7d6ce8f519a569f2ee8b26c0490ada45119ed62921119c952a", [
        ("if len(ZEROED) != 12 or KEPT != tuple(range(AD.L_AGENT, AD.L_ENGAGED + 1)) or LOCAL_CRITIC_DIM != 304:",
         "if len(ZEROED) != 11 or KEPT != tuple(range(AD.L_AGENT, AD.L_ENGAGED + 1)) or LOCAL_CRITIC_DIM != 288:")]),
    "ts_rollout.py": ("3fcdfa584d6b1a65ba944c272b28be48bf9b1f3fdced39490a242fbbe8462ef5", [
        ("if CENTRAL_CRITIC_DIM != 633:", "if CENTRAL_CRITIC_DIM != 565:")]),
}
WIDTHS = {"local": 90, "zeroed": 11, "local_critic": 288, "central_critic": 565, "slot": 82, "global": 277}
_FIRST = ("env_cmd", "mappo_cmd", "baselines_cmd", "eemarl", "common", "adapter", "mf_common", "mf_folds",
          "mf_bundles", "mf_train", "ts_common", "ts_strict", "ts_rollout", "ts_train", "ts_cell", "cf_core", "cl_world")


def sha_lf(path) -> str:
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


_loaded = sorted(n for n in _FIRST if n in sys.modules)
if _loaded:
    raise RuntimeError(f"ct_setup must be imported first, in its own process (already loaded: {_loaded})")

# ── 1. the CasinoLimit world ─────────────────────────────────────────────────────────────────────────────────
sys.path.insert(0, str(CLD1))
import cl_world as CW  # noqa: E402

import numpy as np  # noqa: E402
import torch  # noqa: E402

CD, CP, ENV = CW.CD, CW.CP, CW.env
if max(len(r["commands"]) for r in CW.all_runs()) != LONGEST_RUN or MAX_STEPS < LONGEST_RUN + 20:
    raise RuntimeError("the tick normaliser must cover the longest CasinoLimit run plus the largest start offset")


# ── 2. the stand-in for run_d1 ───────────────────────────────────────────────────────────────────────────────
def _setting(name=None):
    """(EnvConfig, command order): D1.0's primary EnvConfig (reward 'proposal', recorded movement, K = 2)."""
    if name not in (None, "primary"):
        raise ValueError("the CasinoLimit transfer has the primary setting only")
    return ENV.EnvConfig(reward=PRIMARY_REWARD), "frozen"


def _checkpoint(arm, fold_id, seed, root):
    return Path(root) / "variants" / arm / fold_id / f"s{seed}" / "encoder.pt"


def _load_encoder(arm, fold, seed, root, device, cell=None, order="frozen"):
    """run_d1.load_encoder's frozen branch on CasinoLimit windows: the checkpoint must reproduce its validation BCE."""
    if arm == "NoHistory":
        return None, {"arm": "NoHistory", "checkpoint": None}
    if order != "frozen":
        raise ValueError("only the frozen command order exists for CasinoLimit")
    path = _checkpoint(arm, fold["fold"], seed, root)
    if not path.exists():
        raise FileNotFoundError(f"{path}: encoder checkpoint missing")
    ck = torch.load(path, map_location="cpu", weights_only=False)
    if ck.get("window", CD.W) != CD.W or ck.get("seed", seed) != seed:
        raise ValueError(f"{path}: window/seed mismatch")
    if "variant" in ck and ck["variant"] != arm:
        raise ValueError(f"{path}: variant mismatch")
    model = CP.V.build_variant(arm, CD.W).to(device)
    model.load_state_dict(ck["state_dict"], strict=True)
    model.eval()
    d = CD.fold_data(fold)
    va = CP.V.numpy_logits(model, *d["val"][:2], torch.device(device))
    measured = CP.Mx.bce(va, d["val"][2])
    expected = ck.get("validation_bce")
    if expected is None or abs(measured - expected) > 1e-4:
        raise ValueError(f"{path}: does not reproduce its validation BCE ({measured} vs {expected})")
    return model, {"arm": arm, "checkpoint": str(path), "checkpoint_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                   "validation_bce": float(measured)}


RUNTIME = types.ModuleType("casinolimit_runtime")
RUNTIME.__doc__ = "CasinoLimit stand-in for D1.0's run_d1 (ct_setup.py)."
RUNTIME.CASINOLIMIT = True
RUNTIME.P = types.SimpleNamespace(runs=CW.runs, ordered_folds=lambda order="frozen": CW.folds(), checkpoint=_checkpoint)
RUNTIME.data, RUNTIME.variants, RUNTIME.port, RUNTIME.env, RUNTIME.marl = CD, CP.V, CP, ENV, CW.marl
RUNTIME.setting, RUNTIME.specs, RUNTIME.load_encoder = _setting, CW.specs, _load_encoder
RUNTIME.VAL_SEED, RUNTIME.TEST_SEED, RUNTIME.ENCODER_BUDGET = VAL_SEED, TEST_SEED, dict(ENCODER_BUDGET)
RUNTIME.PRIMARY_REWARD = PRIMARY_REWARD

sys.path.insert(0, str(V1))
from eemarl import paths  # noqa: E402

if "camlds" in paths._LOADED:
    raise RuntimeError("CAM-LDS is already loaded in this process")
paths._LOADED["camlds"] = RUNTIME
from eemarl import cells  # noqa: E402

if cells.R is not RUNTIME or cells.E is not ENV:
    raise RuntimeError("EEMARL v.1 did not take the CasinoLimit runtime")

# ── 3. the tick normaliser ───────────────────────────────────────────────────────────────────────────────────
cells.MAX_STEPS = MAX_STEPS

# ── 4. multifront with the CasinoLimit folds and bundles ────────────────────────────────────────────────────
for _p in (str(CFDIR), str(TSDIR), str(MFDIR), str(HERE)):
    if _p in sys.path:
        sys.path.remove(_p)
    sys.path.insert(0, _p)
import mf_common as MFC  # noqa: E402  (puts concurrent_training and multifront in front; working folder = EEMARL v.1)
import ct_folds  # noqa: E402

sys.modules["mf_folds"] = ct_folds


def _load_as(name, path, sha):
    """Run a frozen file (its pinned bytes) as module `name`."""
    if sha_lf(path) != sha:
        raise RuntimeError(f"{path} is not the frozen version")
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


FB = _load_as("mf_bundles_frozen", MFDIR / "mf_bundles.py", FROZEN_MF_BUNDLES)   # helpers and constants only
import ct_bundles  # noqa: E402

sys.modules["mf_bundles"] = ct_bundles


# ── 5. the frozen tuning-study modules ──────────────────────────────────────────────────────────────────────
def port_source(file):
    """The frozen file's text with the declared substitutions (each must occur exactly once)."""
    sha, subs = PORTS[file]
    path = TSDIR / file
    if sha_lf(path) != sha:
        raise RuntimeError(f"{path} is not the frozen version (the 216 finished tuning cells pin its bytes)")
    src = path.read_bytes().replace(b"\r\n", b"\n").decode("utf-8")
    for old, new in subs:
        if src.count(old) != 1:
            raise RuntimeError(f"{file}: a declared substitution does not occur exactly once")
        src = src.replace(old, new)
    return src


def _port(file):
    name = file[:-3]
    mod = types.ModuleType(name)
    mod.__file__ = str(TSDIR / file)
    mod.CASINOLIMIT_PORT = PORTS[file][1]
    sys.modules[name] = mod
    exec(compile(port_source(file), str(TSDIR / file), "exec"), mod.__dict__)
    return mod


import ts_common as TS  # noqa: E402  (frozen; checks PROTOCOL.md, CRITERIA.json, configs.json)

TSTRICT = _port("ts_strict.py")
TROLL = _port("ts_rollout.py")
import cf_core as CF  # noqa: E402  (frozen confirmation helpers; imports ts_cell, ts_train, ts_evaluate, mf_cell)
import mf_cell as MC  # noqa: E402
import mf_encoders as X  # noqa: E402
import mf_train as MT  # noqa: E402
import pool as PL  # noqa: E402
import ts_cell as TC  # noqa: E402
import ts_evaluate as TEV  # noqa: E402
import ts_train as TT  # noqa: E402
from eemarl import device as DEV  # noqa: E402

AD, E, S, M = MFC.AD, MFC.E, MFC.S, MFC.M


def check():
    """Every frozen module took the CasinoLimit inputs; raises otherwise."""
    from mf_adapter import CENTRAL_CRITIC_DIM, LOCAL_CRITIC_DIM
    bad = []
    want = {"mf_folds": ct_folds, "mf_bundles": ct_bundles, "ts_strict": TSTRICT, "ts_rollout": TROLL}
    bad += [n for n, m in want.items() if sys.modules.get(n) is not m]
    for mod in (X, MC, MT, TT, TC, CF):
        if getattr(mod, "MF", ct_folds) is not ct_folds or getattr(mod, "B", ct_bundles) is not ct_bundles:
            bad.append(f"{mod.__name__} holds the CAM-LDS folds or bundles")
    if TT.VecStrict is not TROLL.VecStrict or TT.OwnHistory is not TSTRICT.OwnHistory \
            or TEV.StrictFrontAdapter is not TSTRICT.StrictFrontAdapter:
        bad.append("a tuning module holds an unported ts_strict / ts_rollout")
    if FB.MF is not ct_folds:
        bad.append("the frozen bundle helpers were loaded with other folds")
    if not (E is ENV is sys.modules["env_cmd"] and M is CW.marl is sys.modules["mappo_cmd"] and cells.R is RUNTIME):
        bad.append("environment, learner or runtime is not CasinoLimit's")
    if (E.NT, E.N_AGENTS, E.N_POS, E.AGENT_ZONE, MFC.N_SLOTS) != (66, 4, 5, [0, 1, 2, 3], 3):
        bad.append("CasinoLimit sizes")
    got = {"local": AD.LOCAL2_DIM, "zeroed": len(TSTRICT.ZEROED), "local_critic": LOCAL_CRITIC_DIM,
           "central_critic": CENTRAL_CRITIC_DIM, "slot": AD.SLOT_DIM, "global": AD.GLOBAL2_DIM}
    if got != WIDTHS or TSTRICT.LOCAL_CRITIC_DIM != LOCAL_CRITIC_DIM or TROLL.critic_dim(True) != CENTRAL_CRITIC_DIM:
        bad.append(f"input widths {got}")
    if inspect.signature(AD.Adapter.__init__).parameters["max_steps"].default != MAX_STEPS:
        bad.append("the adapter's tick normaliser is not 512")
    if not Path(CF.MAN.__file__).resolve().parent == MFDIR.resolve():
        bad.append("cf_core uses another analysis module than multifront's")
    if bad:
        raise RuntimeError("CasinoLimit wiring failed: " + "; ".join(bad))
    return True


check()


def _disk_identity():
    return paths.fingerprint({
        "version": VERSION, "files": {n: sha_lf(HERE / n) for n in NUMERICAL_FILES},
        "ports": {f: {"frozen_sha256": s, "substitutions": [list(x) for x in subs]} for f, (s, subs) in PORTS.items()},
        "mf_bundles_frozen": FROZEN_MF_BUNDLES, "cf_core": sha_lf(CFDIR / "cf_core.py"), "max_steps": MAX_STEPS,
        "casinolimit": {"cl_world": sha_lf(CLD1 / "cl_world.py"), "cl_data": sha_lf(REPO / "casinolimit_encoder/cl_data.py"),
                        "cl_split": sha_lf(REPO / "casinolimit_encoder/cl_split.py"),
                        "cl_port": sha_lf(REPO / "casinolimit_encoder/cl_port.py"), "steps": CP.STEPS_SHA256,
                        "vocab": sha_lf(CP.VOCAB_PATH)},
        "tuning": TS.code_identity()})


_LOADED = None


def code_identity():
    """Bytes of every file that decides a number here, plus the tuning study's own identity (which holds multifront's,
    the concurrent simulator's and EEMARL v.1's). Refuses to continue if one changed while the process ran."""
    global _LOADED
    now = _disk_identity()
    if _LOADED is None:
        _LOADED = now
    if now != _LOADED:
        raise RuntimeError("CasinoLimit transfer code changed while this process was running. Restart it.")
    return _LOADED


code_identity()
