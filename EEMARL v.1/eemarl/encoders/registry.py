# -*- coding: utf-8 -*-
"""Encoder cells (fold x encoder x seed): adopt the protocol 1.2 checkpoint, or train it under the same rule,
then freeze it for RL by recording its SHA-256.

Rule (protocol 1.2, `camlds_encoder/out/budget.json`, `variants.train_variant`): train on the fold's training
windows only; validation BCE every 64 optimiser updates; keep the lowest-validation-BCE state; stop after 16
checks without an improvement larger than MIN_DELTA; safety cap 9,152 updates (Transformer) / 18,304 (GRU,
LSTM), which no protocol 1.2 encoder reached. The test windows are never read here.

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


def committed_record(arch, fold_id, seed) -> dict:
    p = paths.ENCODER_OUT / "variants" / arch / fold_id / f"s{seed}" / "result.json"
    return paths.read_json(p) if p.exists() else None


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
    src_root = paths.ENCODER_OUT
    ck = P.checkpoint(arch, fid, seed, src_root)
    committed = committed_record(arch, fid, seed)
    if ck.exists():
        source = "protocol 1.2 checkpoint (adopted unchanged)"
        if committed is None:
            raise RuntimeError(f"{ck}: checkpoint without its committed protocol 1.2 record")
        curve, best_update = committed["curve"], committed["best_update"]
        updates, cap_used = committed["updates_completed"], committed["budget"]["shared_update_budget"]
    elif train_missing:
        src_root = train_root or TRAINED_ROOT
        cell = src_root / "variants" / arch / fid / f"s{seed}"
        ck = cell / "encoder.pt"
        cap_used = int(max_updates or cap)
        if not ck.exists():
            res, _ = variants.train_variant(arch, data.W, seed, d["train"], d["val"], cap_used,
                                            device=torch.device(device), checkpoint_dir=str(cell),
                                            patience_checks=PATIENCE, progress=False)
            paths.write_json(cell / "train_result.json", {
                "curve": res.curve, "best_update": res.best_update, "best_val_bce": res.best_val_bce,
                "updates_completed": res.updates_completed, "cap_reached": res.cap_reached,
                "patience_resets": res.patience_resets, "seconds": res.seconds, "exposure": res.exposure})
        tr = paths.read_json(cell / "train_result.json")
        source = ("trained here under the protocol 1.2 rule" if max_updates is None
                  else f"SMOKE ONLY: trained here with a {cap_used}-update cap (not a protocol encoder)")
        curve, best_update, updates = tr["curve"], tr["best_update"], tr["updates_completed"]
    else:
        raise MissingCheckpoint(f"{ck}: protocol 1.2 checkpoint not on this PC (it is on the GPU PC); "
                                f"run there, or pass --train-missing to train it under the same rule")
    model, info = R.load_encoder(arch, fold, seed, src_root, device)        # BCE reproduction check
    val = _validation_metrics(model, fold, device)
    committed_f1 = None
    if committed is not None and source.startswith("protocol"):
        # the acceptance test is the BCE reproduction (1e-4, inside load_encoder); micro-F1 at threshold 0.3 may
        # move by one borderline label on another device, so only a real difference (> 1e-3) is refused
        committed_f1 = committed["validation"]["micro_f1"]
        if abs(val["micro_f1"] - committed_f1) > 1e-3:
            raise RuntimeError(f"{ck}: validation micro-F1 differs from its committed record")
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
        "test_used": False,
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
    ck = paths.REPO / rec["checkpoint"]
    if paths.sha_file(ck) != rec["checkpoint_sha256"]:
        raise RuntimeError(f"{ck}: checkpoint changed after it was frozen for RL")
    root = ck.parents[4]                                   # <root>/variants/<arch>/<fold>/s<seed>/encoder.pt
    model, _ = R.load_encoder(arch, fold, seed, root, device)
    model.eval()
    for p in model.parameters():
        p.requires_grad_(False)
    return model, rec
