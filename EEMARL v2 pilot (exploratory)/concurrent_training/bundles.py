# -*- coding: utf-8 -*-
"""Bundles: two DISTINCT recorded attacks replayed together with a start schedule (INTERFACE.md section 3)."""
from __future__ import annotations

import hashlib
import itertools
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

import numpy as np

from common import E, N_SLOTS, cells

MAX_OFFSET = 8
TRAIN_BUNDLE_SEED = 910_000          # + cell seed: pairs, gaps, order and uniforms of training bundles
BORROW_SEED = 710_000                # + cell seed: history borrowing (history arms only)
SELECT_SEED = 61_000_000             # uniforms of the checkpoint-selection bundles
FINAL_SEED = 62_000_000              # uniforms of the final-evaluation bundles


@dataclass(frozen=True)
class Bundle:
    specs: Tuple
    offsets: Tuple[int, ...]
    key: dict = field(default_factory=dict)


def run_code(run_id: str) -> int:
    """Stable integer of a run ID (not Python's salted hash)."""
    return int(hashlib.sha256(run_id.encode("utf-8")).hexdigest()[:12], 16)


def keyed_spec(run: dict, purpose_seed: int, cell_seed: int, repeat: int, cfg):
    """Episode spec whose uniforms depend only on (purpose, cell seed, run, repeat): the same run and repeat get
    the same uniforms in every pair, schedule and fold."""
    rng = np.random.default_rng([int(purpose_seed), int(cell_seed), run_code(run["id"]), int(repeat)])
    return E.make_spec(run, rng, E.scenario_metadata(cfg.goals))


def schedules(max_offset: int = MAX_OFFSET) -> List[Tuple[int, int]]:
    """Symmetric start schedules: (0, 0), then (0, d) and (d, 0) for d = 1..max_offset."""
    out = [(0, 0)]
    for d in range(1, max_offset + 1):
        out += [(0, d), (d, 0)]
    return out


def validation_bundles(fold: dict, cell_seed: int, repeats: int, purpose_seed: int, cfg,
                       max_offset: int = MAX_OFFSET) -> List[Bundle]:
    """Every pair of the fold's validation runs x every schedule x repeats (pair-major, then schedule, then
    repeat). Only validation runs are read."""
    if not isinstance(repeats, int) or repeats < 1:
        raise ValueError("repeats must be a positive integer")
    runs = sorted(cells.P.runs(fold, "val"), key=lambda r: r["id"])
    if len({r["id"] for r in runs}) != len(runs) or len(runs) < 2:
        raise ValueError(f"{fold['fold']}: needs at least two distinct validation runs")
    specs = {(r["id"], k): keyed_spec(r, purpose_seed, cell_seed, k, cfg) for r in runs for k in range(repeats)}
    out = []
    for a, b in itertools.combinations(runs, 2):
        for si, off in enumerate(schedules(max_offset)):
            for k in range(repeats):
                out.append(Bundle((specs[a["id"], k], specs[b["id"], k]), tuple(off),
                                  {"fold": fold["fold"], "run_a": a["id"], "run_b": b["id"],
                                   "offset_a": off[0], "offset_b": off[1], "schedule": si, "repeat": k,
                                   "draw_seed": [int(purpose_seed), int(cell_seed)]}))
    return out


def pair_count(fold: dict) -> int:
    return len(list(itertools.combinations(cells.P.runs(fold, "val"), 2)))


class TrainBundles:
    """Training bundles from the fold's TRAINING runs only.

    `next()` -> (bundle, history tables, borrowed flags). Draw order from the bundle generator: first run,
    second run (a different run), gap, which stream starts first, then the uniforms of both streams. The
    borrowing generator is separate, so every arm with the same seed gets the same bundle sequence. A borrowed
    table belongs to a training run that is in neither stream of the bundle (no stream ever carries its
    partner's history)."""

    def __init__(self, runs: Sequence[dict], cell_seed: int, cfg, bank, borrow_share: float = 0.0,
                 max_offset: int = MAX_OFFSET):
        self.runs = list(runs)
        ids = [r["id"] for r in self.runs]
        if len(set(ids)) != len(ids) or len(ids) < 2:
            raise ValueError("training bundles need at least two distinct training runs")
        if not 0.0 <= float(borrow_share) < 1.0:
            raise ValueError("borrow_share must be in [0, 1)")
        self.cfg_goals = cfg.goals
        self.meta = E.scenario_metadata(cfg.goals)
        self.rng = np.random.default_rng(TRAIN_BUNDLE_SEED + int(cell_seed))
        self.brng = np.random.default_rng(BORROW_SEED + int(cell_seed))
        self.bank = bank
        self.borrow_share = float(borrow_share)
        self.max_offset = int(max_offset)
        self.started = 0                      # bundles
        self.streams = 0
        self.borrowed = 0                     # streams with a borrowed table
        self._donor = {}

    def __getstate__(self):
        d = dict(self.__dict__)
        d["bank"] = None                      # holds the encoder; re-attached on resume
        return d

    def _table_of_run(self, run):
        sp = self._donor.get(run["id"])
        if sp is None:                        # only the commands matter for a history table
            sp = self._donor[run["id"]] = E.make_spec(run, np.random.default_rng(0), self.meta)
        return self.bank.table(sp)

    def next(self):
        n = len(self.runs)
        i = int(self.rng.integers(n))
        j = int(self.rng.integers(n - 1))
        j += int(j >= i)
        d = int(self.rng.integers(self.max_offset + 1))
        first = int(self.rng.integers(2))
        offsets = (0, d) if first == 0 else (d, 0)
        specs = (E.make_spec(self.runs[i], self.rng, self.meta), E.make_spec(self.runs[j], self.rng, self.meta))
        tables, borrowed = [], []
        for sp in specs:
            tb, bor = self.bank.table(sp), False
            if self.borrow_share > 0 and self.brng.random() < self.borrow_share:
                donors = [r for r in self.runs if r["id"] not in (specs[0].run_id, specs[1].run_id)]
                if donors:
                    tb, bor = self._table_of_run(donors[int(self.brng.integers(len(donors)))]), True
            tables.append(tb)
            borrowed.append(bor)
        self.started += 1
        self.streams += len(specs)
        self.borrowed += sum(borrowed)
        key = {"run_a": specs[0].run_id, "run_b": specs[1].run_id, "offset_a": offsets[0], "offset_b": offsets[1]}
        return Bundle(specs, offsets, key), tables, borrowed
