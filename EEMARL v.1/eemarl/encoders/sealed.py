# -*- coding: utf-8 -*-
"""Sealed encoder TEST logits (the protocol 1.2 practice), kept out of `registry` so that encoder training and
validation-only checkpoint selection provably never touch test windows (test_leakage).

`seal` runs only after the encoder record exists (training and selection finished): the verified frozen
encoder is applied once to the fold's test INPUT windows and the logits are written unread with their SHA-256.
Test TARGETS are read only by `open-test` (report.encoder_test_results).
"""
from __future__ import annotations

import numpy as np
import torch

from .. import paths
from . import registry


def _paths(arch, fold_id, seed, out_root=None):
    d = registry.record_path(arch, fold_id, seed, out_root).parent
    return d / "sealed_test_logits.npy", d / "sealed_test_record.json"


def seal(arch, fold, seed, device="cpu", out_root=None) -> dict:
    rp = registry.record_path(arch, fold["fold"], seed, out_root)
    if not rp.exists():
        raise RuntimeError(f"{rp}: seal test logits only after training and selection are recorded")
    model, rec = registry.load(arch, fold, seed, device, out_root=out_root)
    x, m = registry.data.fold_data(fold)["test_inputs"]
    logits = np.ascontiguousarray(registry.variants.numpy_logits(model, x, m, torch.device(device)), np.float32)
    npy, js = _paths(arch, fold["fold"], seed, out_root)
    tmp = npy.with_suffix(".tmp.npy")
    np.save(tmp, logits)                                   # .npy bytes depend only on the array
    tmp.replace(npy)
    out = {"sha256": paths.sha_file(npy), "n_test_windows": int(len(logits)),
           "checkpoint_sha256": rec["checkpoint_sha256"], "read": False}
    paths.write_json(js, out)
    return out


def ok(arch, fold_id, seed, out_root=None) -> bool:
    try:
        npy, js = _paths(arch, fold_id, seed, out_root)
        s = paths.read_json(js)
        rec = paths.read_json(registry.record_path(arch, fold_id, seed, out_root))
        return npy.is_file() and paths.sha_file(npy) == s["sha256"] and s["checkpoint_sha256"] == rec["checkpoint_sha256"]
    except (OSError, ValueError, KeyError):
        return False


def logits(arch, fold_id, seed, out_root=None):
    """OPEN-TEST ONLY: the sealed logits, refused if their bytes or their checkpoint differ from the records."""
    if not ok(arch, fold_id, seed, out_root):
        raise RuntimeError(f"{arch}/{fold_id}/s{seed}: sealed encoder test logits missing or changed")
    return np.load(_paths(arch, fold_id, seed, out_root)[0])


def record(arch, fold_id, seed, out_root=None):
    p = _paths(arch, fold_id, seed, out_root)[1]
    return paths.read_json(p) if p.exists() else None
