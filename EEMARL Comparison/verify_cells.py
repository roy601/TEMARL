# -*- coding: utf-8 -*-
"""Artifact check for finished cells (added 2026-12-12, after review). `core.cell_complete` counts a cell from its
identity and the sealed test file only; this checks EVERY file a cell record lists, against its recorded hash.

Deception baselines: result.json identity (core.cell_complete) + every entry of result.json["hashes"] (traces,
saved parameters). Adapted Yu: record.json identity + sealed probabilities (yu.cell_complete) + model.pt against
"checkpoint_sha256" where the checkpoint is present (it is local only, never committed: absent is reported, not a
failure; on the training PC it must be present and equal).

Only file hashes are computed: no sealed test file is opened or summarised. Not part of any frozen identity
(common/core.py is untouched), so adding it changes no freeze.
"""
from __future__ import annotations

from pathlib import Path

from common import core
from common.core import paths


def artifact_path(dest: Path, key: str) -> Path:
    """The file behind one result.json["hashes"] key, as core.run_cell names it."""
    if key.startswith("trace_"):
        return dest / "traces" / f"{key[len('trace_'):]}.npz"
    if key.endswith("_npy"):
        return dest / f"{key[:-len('_npy')]}.npy"
    raise ValueError(f"unknown artifact key {key!r}")


def check_cell(method, fold, seed, out=None, env_steps=core.ENV_STEPS, repeats=core.REPEATS) -> tuple[list, int]:
    """(problems, files checked) for one deception-baseline cell (budget and repeats: production by default)."""
    dest = core.cell_dir(method, fold["fold"], seed, out)
    p = dest / "result.json"
    if not p.exists():
        return ["result.json missing"], 0
    try:
        rec = paths.read_json(p)
    except (OSError, ValueError) as e:
        return [f"result.json unreadable: {e}"], 0
    problems = []
    if not core.cell_complete(method, fold, seed, out, env_steps=env_steps, repeats=repeats):
        problems.append("identity or sealed test hash does not match (core.cell_complete)")
    n = 1
    for key, want in sorted(rec.get("hashes", {}).items()):
        f = artifact_path(dest, key)
        n += 1
        if not f.is_file():
            problems.append(f"missing {f.relative_to(dest).as_posix()}")
        elif paths.sha_file(f) != want:
            problems.append(f"changed {f.relative_to(dest).as_posix()}")
    if not rec.get("hashes"):
        problems.append("result.json lists no artifacts")
    return problems, n


def check_method(method, folds, seeds, out=None, **budget) -> dict:
    bad, files = {}, 0
    for f in folds:
        for s in seeds:
            probs, n = check_cell(method, f, s, out, **budget)
            files += n
            if probs:
                bad[f"{f['fold']}/s{s}"] = probs
    return {"method": method.NAME, "cells": len(folds) * len(seeds), "files_checked": files, "bad": bad}


def check_yu_cell(unit, fold, seed, out=None) -> tuple[list, str]:
    """(problems, checkpoint state: 'equal' | 'absent' | 'changed') for one adapted-Yu cell."""
    from prediction_yu import yu
    d = yu.cell_dir(unit, fold["fold"], seed, out)
    if not (d / "record.json").exists():
        return ["record.json missing"], "absent"
    problems = []
    if not yu.cell_complete(unit, fold, seed, out):
        problems.append("identity or sealed probabilities do not match (yu.cell_complete)")
    rec = paths.read_json(d / "record.json")
    ck = d / "model.pt"
    if not ck.is_file():
        return problems, "absent"
    if paths.sha_file(ck) != rec.get("checkpoint_sha256"):
        problems.append("changed model.pt")
        return problems, "changed"
    return problems, "equal"


def check_yu(folds, seeds, units=None, out=None, require_checkpoints=False) -> dict:
    from prediction_yu import yu
    bad, ck = {}, {"equal": 0, "absent": 0, "changed": 0}
    units = units or yu.UNITS
    for u in units:
        for f in folds:
            for s in seeds:
                probs, state = check_yu_cell(u, f, s, out)
                ck[state] += 1
                if state == "absent" and require_checkpoints:
                    probs = probs + ["model.pt absent (required here)"]
                if probs:
                    bad[f"{u}/{f['fold']}/s{s}"] = probs
    return {"method": yu.NAME, "cells": len(units) * len(folds) * len(seeds), "checkpoints": ck, "bad": bad}
