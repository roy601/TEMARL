# -*- coding: utf-8 -*-
"""Step 3b-i: load the built KYPO corpus and yield CL-D1.0-shaped runs / folds (EEMARL v3).

Reads `out/steps.jsonl` (kt_build) and exposes the same shapes the frozen CasinoLimit world uses:

  sequences(steps, names)           run -> [step, ...] sorted by exec_index   (as cl_data.sequences)
  folds(steps)                      the 5 trainee folds                       (kt_split.folds)
  world_runs(steps, names, ...)     [{id, scenario, group, commands, positions, goal}, ...]
                                    exactly the dict cl_world.runs() builds, so env_cmd.make_spec reads it

`commands` are tuples of technique indices. By default the index is this corpus's own vocab order, which
equals CasinoLimit's (same 66, same sort); when wiring the real frozen world, pass its LABEL_ID so the
indices are guaranteed identical to the loaded env.

Reads only the given out directory.
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kt_split as S  # noqa: E402
import kypo_label as L  # noqa: E402

WORLD_ZONES = ("start", "bastion", "meet", "intranet")
SCENARIO = "kypo"


def vocab() -> list:
    return L.vocab()


def label_id() -> dict:
    return {t: i for i, t in enumerate(vocab())}


def load(out_dir: str) -> list:
    """The steps, in file order (already run-grouped, exec_index-ordered by kt_build)."""
    p = Path(out_dir) / "steps.jsonl"
    with p.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def sequences(steps, names):
    names = set(names)
    by = collections.defaultdict(list)
    for s in steps:
        if s["run"] in names:
            by[s["run"]].append(s)
    return {r: sorted(v, key=lambda s: s["exec_index"]) for r, v in sorted(by.items())}


def folds(steps) -> list:
    return S.folds(steps)


def world_runs(steps, names, lid: dict = None, group: str = "") -> list:
    """The runs of `names`, as env_cmd.make_spec reads them (cl_world.runs shape)."""
    lid = lid or label_id()
    seqs = sequences(steps, names)
    out = []
    for r, q in seqs.items():
        for s in q:
            if s["machine"] not in WORLD_ZONES:
                raise ValueError(f"run {r}: machine {s['machine']!r} is not a world zone {WORLD_ZONES}")
        out.append({"id": r, "scenario": SCENARIO, "group": group or "kypo",
                    "commands": tuple(tuple(sorted(lid[t] for t in s["techniques_parent"])) for s in q),
                    "positions": [s["machine"] for s in q], "goal": [False] * len(q)})
    return out


def all_world_runs(steps, lid: dict = None) -> list:
    out = {}
    for f in folds(steps):
        for split in ("train", "val", "test"):
            for r in world_runs(steps, f[f"{split}_runs"], lid, group=f["fold"]):
                out[r["id"]] = r
    return [out[k] for k in sorted(out)]
