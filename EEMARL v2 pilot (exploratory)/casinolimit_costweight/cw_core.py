# -*- coding: utf-8 -*-
"""CasinoLimit cost-weight variant (EXPLORATORY, designed 2026-12-24 AFTER the CasinoLimit transfer test was opened).

Why: the diagnosis (casinolimit_headroom/) showed that on CasinoLimit the training reward ('proposal': engagement,
depth bonus, exposure penalty, minus response costs) points away from E1: the reward-best policies give E1 about the
best fixed response at low cost, the E1-best ones have a much lower reward. The learners did what the reward asked.

The ONE change: during training the response costs are multiplied by W (the frozen schedule's cost factor c, which
ramps from 0 to 1 over the first half of the budget, becomes W * c). Everything else is the CasinoLimit transfer,
unchanged and imported, not copied: arms and CAM-LDS-tuned configurations, encoders, folds CL1-CL5, seeds 10-19,
training budget, checkpoint selection (select E1), held-out bundles, references, metrics and the decision rule
(CRITERIA_CL.json). Evaluation always uses the real (unscaled) costs, so E1, depth and cost per engaged command mean
exactly what they mean in the transfer run.

W is fixed by casinolimit_headroom/choose_weight.py from select runs only, by a rule written before it ran; its
output is pinned here (CHOSEN_WEIGHT.json, SHA-256 below).

Labels for every number this produces: "exploratory; reward changed after the CasinoLimit test was opened; same
held-out runs as the transfer run (second look); not a confirmation".
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRANSFER = HERE.parent / "casinolimit_transfer"
if str(TRANSFER) not in sys.path:
    sys.path.insert(0, str(TRANSFER))

import ct_core as K  # noqa: E402  (the CasinoLimit wiring and the frozen transfer code)

VERSION = "casinolimit cost weight 0.1 (2026-12-24, exploratory)"
ROOT = HERE / "results"
CHOSEN = HERE / "CHOSEN_WEIGHT.json"
CODE_FILES = ("cw_core.py", "clweight.py")
LABEL = ("EXPLORATORY: training cost weight changed after the CasinoLimit transfer test was opened; same held-out runs "
         "as the transfer run (second look); not a confirmation")


def sha_lf(p) -> str:
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def chosen_weight() -> float:
    c = json.loads(CHOSEN.read_text(encoding="utf-8"))
    if not c.get("select_only"):
        raise RuntimeError("CHOSEN_WEIGHT.json was not made from select runs only")
    return float(c["chosen_W"])


W = chosen_weight()
if not 0.0 <= W <= 1.0:
    raise RuntimeError(f"cost weight {W} outside [0, 1]")


def code_sha() -> str:
    h = hashlib.sha256()
    for f in CODE_FILES + ("CHOSEN_WEIGHT.json",):
        h.update(f.encode() + b"\0" + sha_lf(HERE / f).encode() + b"\0")
    return h.hexdigest()


# ── the one change ──────────────────────────────────────────────────────────────────────────────────────────
TT = K.TT
_FROZEN_PROGRESS = getattr(TT.progress, "frozen", TT.progress)


def _weighted_progress(ticks, budget):
    return W * _FROZEN_PROGRESS(ticks, budget)


_weighted_progress.frozen = _FROZEN_PROGRESS
_weighted_progress.cost_weight = W
TT.progress = _weighted_progress          # ts_train uses this name only for the training cost factor (line 212)


def design(extra=None):
    """The variant's design: the transfer's production design + the cost weight + this code's identity. A cell made
    with another weight or other variant code has another identity ("invalid: another design")."""
    return dict({"cost_weight": W, "cost_weight_code": code_sha()}, **(extra or {}))
