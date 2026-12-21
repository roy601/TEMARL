# -*- coding: utf-8 -*-
"""History encoders of the five multi-front folds, trained under v.1's own rule (protocol 1.2: full update cap,
validation early stopping, patience 16) on each fold's training runs, checkpoint on its select runs. The fold's
evaluation runs never reach this code (mf_folds.encoder_fold leaves them out)."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import mf_folds as MF
from eemarl.encoders import registry
from mf_common import cells, paths
from mf_train import ENCODER

HOME = paths.RESULTS / "multifront"                  # inside v.1's git-ignored standalone results


def roots(home=None):
    home = Path(home) if home else HOME
    return home / "encoders", home / "encoders_trained"


@lru_cache(maxsize=None)
def fold(fold_id):
    return MF.encoder_fold(fold_id)


def record(fold_id, seed, home=None):
    """The adopted record if it belongs to this fold, seed, data and code, else None."""
    out, trained = roots(home)
    p = registry.record_path(ENCODER, fold_id, seed, out)
    if not p.exists():
        return None
    rec = paths.read_json(p)
    d = cells.data.fold_data(fold(fold_id))
    want = paths.fingerprint({"arch": ENCODER, "fold": fold_id, "seed": seed, "cap": rec["update_cap"],
                              "train": d["train"], "val": d["val"], "code": paths.execution_code_identity()})
    ck = (paths.REPO / rec["checkpoint"]).resolve()
    ok = (rec["training_identity"] == want and ck.is_relative_to(trained.resolve()) and ck.is_file()
          and (home is not None or rec["update_cap"] == cells.R.ENCODER_BUDGET[ENCODER]))
    return rec if ok else None


def ensure(fold_id, seed, device, home=None, max_updates=None):
    """Train the encoder if it is missing. `max_updates` (smoke tests only) marks the record SMOKE ONLY."""
    rec = record(fold_id, seed, home)
    if rec is not None:
        return rec, False
    out, trained = roots(home)
    return registry.adopt(ENCODER, fold(fold_id), seed, device, train_missing=True, out_root=out, train_root=trained,
                          max_updates=max_updates), True


def load(fold_id, seed, device, home=None):
    return registry.load(ENCODER, fold(fold_id), seed, device, out_root=roots(home)[0])
