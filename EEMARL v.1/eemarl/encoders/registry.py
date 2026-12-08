# -*- coding: utf-8 -*-
"""Encoder cells (fold x encoder x seed): train locally under the protocol 1.2 rule,
then freeze it for RL by recording its SHA-256.

Rule (protocol 1.2, `camlds_encoder/out/budget.json`, `variants.train_variant`): train on the fold's training
windows only; validation BCE every 64 optimiser updates; keep the lowest-validation-BCE state; stop after 16
checks without an improvement larger than MIN_DELTA; safety cap 9,152 updates (Transformer) / 18,304 (GRU,
LSTM), which no protocol 1.2 encoder reached. The test windows are never read here (test logits are sealed
afterwards by `encoders/sealed.py`, only once this record exists).

A checkpoint is accepted only if, reloaded, it reproduces its recorded validation BCE (tolerance 1e-4,
`run_d1.load_encoder`). RL loads an encoder only through `load`, which also checks the recorded SHA-256.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import torch

from .. import paths

R = paths.load_camlds()
P, data, variants, port = R.P, R.data, R.variants, R.port
T = variants.T                                     # frozen train_cmd: BATCH_SIZE, VAL_EVERY, MIN_DELTA, ...
ARCHS = ("allpos", "lstm_allpos", "gru_allpos")
ENCODER_CLASS = {"allpos": "Transformer (all-position loss)", "lstm_allpos": "LSTM (all-position loss)",
                 "gru_allpos": "GRU (all-position loss)"}
PATIENCE = 16
THRESHOLD = 0.3
TRAINED_ROOT = paths.RESULTS / "encoders_trained"   # checkpoints trained here: <root>/variants/<arch>/<fold>/s<seed>/


class MissingCheckpoint(FileNotFoundError):
    pass


def record_path(arch, fold_id, seed, root=None) -> Path:
    return (root or paths.RESULTS / "encoders") / arch / fold_id / f"s{seed}" / "encoder_record.json"


def _stop_reason(updates, cap, curve, best_update):
    if updates >= cap:
        return "update cap reached"
    return "patience: 16 validation checks without an improvement above MIN_DELTA"


def _validation_metrics(model, fold, device):
    d = data.fold_data(fold)
    logits = variants.numpy_logits(model, *d["val"][:2], torch.device(device))
    m = port.Mx.evaluate(logits, d["val"][2], d["val_owners"], THRESHOLD)
    return {k: m[k] for k in ("bce", "micro_f1", "macro_f1", "exact_set_accuracy", "precision_at_1", "n")}


def adopt(arch, fold, seed, device="cpu", train_missing=False, out_root=None, train_root=None,
          max_updates=None) -> dict:
    """Write and return the encoder record of one cell. Never reads test windows or test logits."""
    if arch not in ARCHS:
        raise ValueError(arch)
    fid = fold["fold"]
    d = data.fold_data(fold)
    n_train = int(len(d["train"][0]))
    cap = R.ENCODER_BUDGET[arch]
    src_root = train_root or TRAINED_ROOT
    cell = src_root / "variants" / arch / fid / f"s{seed}"
    ck = cell / "encoder.pt"
    cap_used = int(max_updates or cap)
    identity = paths.fingerprint({"arch": arch, "fold": fid, "seed": seed, "cap": cap_used, "train": d["train"], "val": d["val"], "code": paths.execution_code_identity()})
    try:
        previous = paths.read_json(cell / "train_result.json")
    except (OSError, ValueError):
        previous = {}
    if not ck.exists() or previous.get("identity") != identity or previous.get("checkpoint_sha256") != paths.sha_file(ck):
        res, _ = variants.train_variant(arch, data.W, seed, d["train"], d["val"], cap_used,
                                        device=torch.device(device), checkpoint_dir=str(cell),
                                        patience_checks=PATIENCE, progress=False)
        paths.write_json(cell / "train_result.json", {
            "execution_code": paths.execution_code_identity(), "identity": identity, "checkpoint_sha256": paths.sha_file(ck), "curve": res.curve, "best_update": res.best_update, "best_val_bce": res.best_val_bce,
            "updates_completed": res.updates_completed, "cap_reached": res.cap_reached,
            "patience_resets": res.patience_resets, "seconds": res.seconds, "exposure": res.exposure})
    tr = paths.read_json(cell / "train_result.json")
    source = ("trained here under the protocol 1.2 rule" if max_updates is None
              else f"SMOKE ONLY: trained here with a {cap_used}-update cap (not a protocol encoder)")
    curve, best_update, updates = tr["curve"], tr["best_update"], tr["updates_completed"]
    model, info = R.load_encoder(arch, fold, seed, src_root, device)        # BCE reproduction check
    val = _validation_metrics(model, fold, device)
    committed_f1 = None
    from ..fusion import reliability as REL
    REL.calibrate(model, d["val"], device)                 # validation only
    sens = REL.sensitivity(model, d["val"], device, seed=seed, owners=d["val_owners"], donors=d["train"][:2],
                           gap=int(data.W))
    rec = {
        "arch": arch, "encoder_class": ENCODER_CLASS[arch], "fold": fid, "family": fold["family"], "seed": seed,
        "source": source, "checkpoint": Path(ck).relative_to(paths.REPO).as_posix(),
        "checkpoint_sha256": paths.sha_file(ck), "validation_bce_reproduced": info["validation_bce"],
        "validation_interval_updates": int(T.VAL_EVERY), "patience_checks": PATIENCE,
        "min_delta": float(T.MIN_DELTA), "batch_size": int(T.BATCH_SIZE), "learning_rate": float(T.LEARNING_RATE),
        "weight_decay": float(T.WEIGHT_DECAY), "window": int(data.W), "n_train_windows": n_train,
        "n_validation_windows": int(len(d["val"][0])), "update_cap": int(cap_used),
        "updates_completed": int(updates), "stopping_update": int(updates),
        "stopping_reason": _stop_reason(updates, cap_used, curve, best_update),
        "best_update": int(best_update), "best_epoch": float(best_update * T.BATCH_SIZE / n_train),
        "curve": [{"update": c["update"], "train_loss": c.get("train_loss_running"),
                   "validation_bce": c["validation_bce"],
                   "epoch": c["update"] * T.BATCH_SIZE / n_train} for c in curve],
        "validation": val, "validation_micro_f1_committed": committed_f1, "threshold": THRESHOLD,
        "test_used": False, "training_identity": identity,
        "reliability_validation": sens,
        "parameters": int(sum(p.numel() for p in model.parameters())),
    }
    paths.write_json(record_path(arch, fid, seed, out_root), rec)
    return rec


def load(arch, fold, seed, device="cpu", out_root=None):
    """(frozen encoder model, record). Refuses a checkpoint whose bytes differ from the recorded hash."""
    rp = record_path(arch, fold["fold"], seed, out_root)
    if not rp.exists():
        raise MissingCheckpoint(f"{rp}: no encoder record (run the encoder stage first)")
    rec = paths.read_json(rp)
    ck = (paths.REPO / rec["checkpoint"]).resolve()
    if not ck.is_relative_to(paths.RESULTS.resolve()):
        raise RuntimeError("encoder checkpoint is not from this standalone training output")
    tr = paths.read_json(ck.parent / "train_result.json")
    if tr.get("execution_code") != paths.execution_code_identity() or tr.get("identity") != rec.get("training_identity"):
        raise RuntimeError("encoder training identity changed; rerun the encoder stage")
    if paths.sha_file(ck) != rec["checkpoint_sha256"] or tr.get("checkpoint_sha256") != rec["checkpoint_sha256"]:
        raise RuntimeError(f"{ck}: checkpoint changed after it was frozen for RL")
    root = ck.parents[4]                                   # <root>/variants/<arch>/<fold>/s<seed>/encoder.pt
    model, _ = R.load_encoder(arch, fold, seed, root, device)
    model.eval()
    for p in model.parameters():
        p.requires_grad_(False)
    from ..fusion.reliability import calibrate
    calibrate(model, data.fold_data(fold)["val"], device)
    return model, rec


def complete(arch, fold_id, seed):
    try:
        rec = paths.read_json(record_path(arch, fold_id, seed))
        ck = (paths.REPO / rec['checkpoint']).resolve()
        if not ck.is_relative_to(TRAINED_ROOT.resolve()):
            return False
        tr = paths.read_json(ck.parent / 'train_result.json')
        return tr.get('execution_code') == paths.execution_code_identity() and ck.is_file() and paths.sha_file(ck) == rec['checkpoint_sha256'] == tr['checkpoint_sha256'] and rec.get('training_identity') == tr.get('identity')
    except (OSError, ValueError, KeyError):
        return False
