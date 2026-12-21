# -*- coding: utf-8 -*-
"""Bundles of THREE distinct recorded attacks replayed together: one whose target is the DMZ, one the LAN and one
the User zone (the Admin honeypot is never a native target and acts as a supporter).

Start times. The attacks were recorded separately, so any overlap is synthetic. Started together, the recordings
rarely press several zones at once, because many open with commands from the Internet. `aligned_schedules`
therefore uses the RECORDED ZONE VISITS ONLY (no command, goal flag, score or outcome): of all start triples with
the smallest start 0 and the largest at most MAX_OFFSET, it keeps those with at least KEEP of the best possible
number of ticks in which three different zones are visited and, among these, at least KEEP of the best number of
ticks in which two are. Training draws uniformly from this list; evaluation uses an evenly spaced subset.
`staggered_schedules` (random starts 0..STAGGER_MAX, no alignment) is a sensitivity setting for evaluation only.
"""
from __future__ import annotations

import itertools
from functools import lru_cache
from typing import List

import numpy as np

import mf_folds as MF
from bundles import Bundle, keyed_spec, run_code
from mf_common import E, MAX_OFFSET, N_SLOTS

KEEP = 0.9
STAGGER_MAX = 8
TRAIN_BUNDLE_SEED = 920_000          # + cell seed: runs, slot order, starts and uniforms of training bundles
BORROW_SEED = 720_000                # + cell seed: history borrowing
SELECT_SEED = 71_000_000             # uniforms of the checkpoint-selection bundles
FINAL_SEED = 72_000_000              # uniforms of the held-out evaluation bundles
STAGGER_SEED = 73_000_000            # starts of the staggered sensitivity setting
SELECT_BUNDLES = 120                 # per check
FINAL_BUNDLES = 480                  # held-out, setting that decides
SENSITIVITY_BUNDLES = 240            # held-out, each other setting
PURPOSE = {"select": SELECT_SEED, "eval": FINAL_SEED}
_DEFENDED = tuple(E.AGENT_ZONE)


@lru_cache(maxsize=1)
def offset_grid():
    """Every start triple with minimum 0 and maximum <= MAX_OFFSET, in lexicographic order."""
    r = range(MAX_OFFSET + 1)
    return tuple(o for o in itertools.product(r, repeat=N_SLOTS) if min(o) == 0)


@lru_cache(maxsize=None)
def _overlap(zones):
    """zones: per stream the recorded zone of every command -> (ticks with >= 3 zones, ticks with >= 2) per
    start triple of the grid."""
    span = max(len(z) for z in zones) + MAX_OFFSET + 1
    seen = np.zeros((len(zones), MAX_OFFSET + 1, span, len(_DEFENDED)), bool)
    for i, z in enumerate(zones):
        for o in range(MAX_OFFSET + 1):
            for t, p in enumerate(z):
                if p in _DEFENDED:
                    seen[i, o, o + t, _DEFENDED.index(p)] = True
    g = np.asarray(offset_grid())
    n = np.logical_or.reduce([seen[i, g[:, i]] for i in range(len(zones))]).sum(-1)      # zones per tick
    return (n >= 3).sum(1), (n >= 2).sum(1)


@lru_cache(maxsize=None)
def _aligned(zones):
    three, two = _overlap(zones)
    keep = three >= KEEP * three.max()
    keep &= two >= KEEP * two[keep].max()
    return tuple(o for o, k in zip(offset_grid(), keep) if k)


def zone_codes(run) -> tuple:
    """Recorded zone index of every command of a run."""
    return tuple(E.POSITIONS.index(p) for p in run["positions"])


def aligned_schedules(runs) -> tuple:
    """Start triples for these runs, in the order of `runs`."""
    return _aligned(tuple(zone_codes(r) for r in runs))


def triples(split: str, fold_id: str):
    """Every (DMZ run, LAN run, User run) of one split of a fold."""
    g = MF.parts(MF.fold_index(fold_id))[split]
    runs = MF.all_runs()
    return [tuple(runs[r] for r in ids) for ids in itertools.product(*(g[z] for z in sorted(g)))]


def fixed_bundles(split: str, fold_id: str, cell_seed: int, n: int, cfg, starts: str = "aligned") -> List[Bundle]:
    """The same `n` bundles for every arm of a (fold, seed). Every triple of the split gets the same number of
    bundles; the k-th bundle of a triple uses the k-th evenly spaced schedule and draw k of each run."""
    tri = triples(split, fold_id)
    if n < len(tri) or n % len(tri):
        raise ValueError(f"{n} bundles cannot be divided over {len(tri)} triples")
    per, purpose, out = n // len(tri), PURPOSE[split], []
    specs = {}
    for ti, runs in enumerate(tri):
        ids = [r["id"] for r in runs]
        sched = aligned_schedules(runs)
        rng = np.random.default_rng([STAGGER_SEED, int(cell_seed)] + [run_code(i) for i in ids])
        for k in range(per):
            if starts == "aligned":
                off = sched[int((k + 0.5) * len(sched) / per)]
            elif starts == "staggered":
                o = rng.integers(0, STAGGER_MAX + 1, N_SLOTS)
                off = tuple(int(x) for x in o - o.min())
            else:
                raise ValueError(starts)
            for r in runs:
                if (r["id"], k) not in specs:
                    specs[r["id"], k] = keyed_spec(r, purpose, cell_seed, k, cfg)
            out.append(Bundle(tuple(specs[i, k] for i in ids), tuple(off),
                              {"fold": fold_id, "split": split, "runs": ids, "offsets": list(off), "triple": ti,
                               "repeat": k, "starts": starts, "draw_seed": [int(purpose), int(cell_seed)]}))
    return out


class TrainBundles:
    """Training bundles from the fold's TRAINING runs only. `next()` -> (bundle, history tables, borrowed flags).

    Draw order: one run per target zone, slot order, aligned schedule, uniforms of the three streams. The
    borrowing generator is separate and a borrowed history table always belongs to a training run that is not in
    the bundle. Every arm with the same seed gets the same bundle sequence."""

    def __init__(self, fold_id: str, cell_seed: int, cfg, bank, borrow_share: float):
        if not 0.0 <= float(borrow_share) < 1.0:
            raise ValueError("borrow_share must be in [0, 1)")
        runs = MF.all_runs()
        self.groups = [[runs[r] for r in ids] for _, ids in sorted(MF.parts(MF.fold_index(fold_id))["train"].items())]
        self.runs = sorted((r for g in self.groups for r in g), key=lambda r: r["id"])
        self.meta = E.scenario_metadata(cfg.goals)
        self.rng = np.random.default_rng(TRAIN_BUNDLE_SEED + int(cell_seed))
        self.brng = np.random.default_rng(BORROW_SEED + int(cell_seed))
        self.bank = bank
        self.borrow_share = float(borrow_share)
        self.started = self.streams = self.borrowed = 0
        self._donor = {}

    def __getstate__(self):
        return dict(self.__dict__, bank=None)          # holds the encoder; re-attached on resume

    def _donor_table(self, run):
        if run["id"] not in self._donor:               # only the commands matter for a history table
            self._donor[run["id"]] = E.make_spec(run, np.random.default_rng(0), self.meta)
        return self.bank.table(self._donor[run["id"]])

    def next(self):
        pick = [g[int(self.rng.integers(len(g)))] for g in self.groups]
        sched = aligned_schedules(pick)
        order = self.rng.permutation(N_SLOTS)
        off = sched[int(self.rng.integers(len(sched)))]
        runs, off = [pick[i] for i in order], tuple(int(off[i]) for i in order)
        specs = tuple(E.make_spec(r, self.rng, self.meta) for r in runs)
        here, tables, borrowed = {s.run_id for s in specs}, [], []
        for sp in specs:
            tb, bor = self.bank.table(sp), False
            if self.borrow_share > 0 and self.brng.random() < self.borrow_share:
                donors = [r for r in self.runs if r["id"] not in here]
                tb, bor = self._donor_table(donors[int(self.brng.integers(len(donors)))]), True
            tables.append(tb)
            borrowed.append(bor)
        self.started += 1
        self.streams += len(specs)
        self.borrowed += sum(borrowed)
        return Bundle(specs, off, {"runs": [s.run_id for s in specs], "offsets": list(off)}), tables, borrowed
