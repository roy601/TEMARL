# -*- coding: utf-8 -*-
"""Bundles of THREE distinct recorded CasinoLimit attacks replayed together. ct_setup registers this module as
`mf_bundles`, so the frozen trainer, cell and confirmation code draw their bundles here.

Unchanged from multifront (the frozen mf_bundles.py is loaded and its helpers and constants are used as they are):
start schedules from the RECORDED ZONE VISITS ONLY (aligned_schedules: KEEP 0.9, MAX_OFFSET 20) and the staggered
sensitivity starts (0..8); every seed (training, borrowing, select, held-out, staggered); the bundle counts (120 to
select a checkpoint, 240 to score, 480 held-out primary, 240 per sensitivity setting); uniforms keyed by (purpose, cell
seed, run, draw), so every arm of a (fold, seed) meets the same bundles.

Different, because CasinoLimit has no target zones (multifront: one attack per target zone DMZ / LAN / User):
  fixed bundles  a balanced DEAL of three distinct usable runs of the split, the same for every arm and every cell
                 seed. Rounds of a permutation pi of the split's runs (generator DEAL_SEED, fold, split): round bundle p
                 is (pi[p], pi[p + 1], pi[p + 2]), indices mod n, so in a complete round every run is in three bundles,
                 once in each slot. Each bundle's aligned schedule is drawn from its aligned list by the same generator.
                 A request for n bundles takes the first n of the deal (the 240 of a sensitivity setting are the first
                 240 of the 480). Uniforms: draw a of a run = the number of earlier bundles of the deal that hold it.
  training       three distinct training runs drawn uniformly (the draw order is the slot order), then one of their
                 aligned schedules, then the three streams' uniforms, all from the cell's training generator;
                 borrowing as multifront (off in this study).
Nothing here reads a command, a goal flag, a score or an outcome.
"""
from __future__ import annotations

import sys
from functools import lru_cache

import numpy as np

import mf_folds as MF                                        # = ct_folds (ct_setup)
from bundles import Bundle, keyed_spec, run_code  # noqa: F401  (concurrent_training, frozen)
from mf_common import E, MAX_OFFSET, N_SLOTS  # noqa: F401

FB = sys.modules["mf_bundles_frozen"]                       # the frozen multifront file (ct_setup loaded it)
KEEP, STAGGER_MAX = FB.KEEP, FB.STAGGER_MAX
TRAIN_BUNDLE_SEED, BORROW_SEED, SELECT_SEED, FINAL_SEED, STAGGER_SEED = (
    FB.TRAIN_BUNDLE_SEED, FB.BORROW_SEED, FB.SELECT_SEED, FB.FINAL_SEED, FB.STAGGER_SEED)
SELECT_BUNDLES, FINAL_BUNDLES, SENSITIVITY_BUNDLES, PURPOSE = (
    FB.SELECT_BUNDLES, FB.FINAL_BUNDLES, FB.SENSITIVITY_BUNDLES, FB.PURPOSE)
offset_grid, zone_codes, aligned_schedules = FB.offset_grid, FB.zone_codes, FB.aligned_schedules
DEAL_SEED = 76_000_000                                       # + (fold index, split): the fixed bundles of a split
DEAL_LENGTH = FINAL_BUNDLES                                  # the longest request (held-out primary)
SPLIT_CODE = {"select": 1, "eval": 2}
CACHE_LIMIT = 4096                                           # schedule-cache entries per process before it is cleared


def _bound_caches():
    """The frozen schedule functions cache every run triple (unbounded). Training meets thousands of triples, so the
    caches are cleared when they grow past CACHE_LIMIT. The functions are pure: this changes no number."""
    if FB._overlap.cache_info().currsize > CACHE_LIMIT:
        FB._aligned.cache_clear()
        FB._overlap.cache_clear()


@lru_cache(maxsize=None)
def deal(split: str, fold_id: str):
    """DEAL_LENGTH entries (run ids, start offsets, draw index of each run) of one split of a fold."""
    if split not in SPLIT_CODE:
        raise ValueError(f"fixed bundles exist for {tuple(SPLIT_CODE)} only")
    k = MF.fold_index(fold_id)
    ids = tuple(MF.parts(k)[split][MF.GROUP])
    if len(ids) < N_SLOTS:
        raise ValueError(f"{fold_id} {split}: {len(ids)} usable runs, a bundle needs {N_SLOTS}")
    runs, n = MF.all_runs(), len(ids)
    rng = np.random.default_rng([DEAL_SEED, k, SPLIT_CODE[split]])
    out, count = [], {}
    while len(out) < DEAL_LENGTH:
        pi = rng.permutation(n)
        for p in range(n):
            if len(out) == DEAL_LENGTH:
                break
            trip = tuple(ids[int(pi[(p + j) % n])] for j in range(N_SLOTS))
            sched = aligned_schedules([runs[r] for r in trip])
            off = tuple(int(x) for x in sched[int(rng.integers(len(sched)))])
            draws = tuple(count.get(r, 0) for r in trip)
            for r in trip:
                count[r] = count.get(r, 0) + 1
            out.append((trip, off, draws))
    return tuple(out)


def triples(split: str, fold_id: str):
    """The run triples of the deal, in order (multifront's name; here the deal, not every combination)."""
    runs = MF.all_runs()
    return [tuple(runs[r] for r in trip) for trip, _, _ in deal(split, fold_id)]


def fixed_bundles(split: str, fold_id: str, cell_seed: int, n: int, cfg, starts: str = "aligned"):
    """The first `n` bundles of the split's deal, with the uniforms of `cell_seed` (the same for every arm)."""
    entries = deal(split, fold_id)
    if not 1 <= n <= len(entries):
        raise ValueError(f"{n} bundles requested; the deal has {len(entries)}")
    purpose, runs, specs, out = PURPOSE[split], MF.all_runs(), {}, []
    for j, (trip, aligned, draws) in enumerate(entries[:n]):
        if starts == "aligned":
            off = aligned
        elif starts == "staggered":
            rng = np.random.default_rng([STAGGER_SEED, int(cell_seed), j] + [run_code(r) for r in trip])
            o = rng.integers(0, STAGGER_MAX + 1, N_SLOTS)
            off = tuple(int(x) for x in o - o.min())
        else:
            raise ValueError(starts)
        for r, a in zip(trip, draws):
            if (r, a) not in specs:
                specs[r, a] = keyed_spec(runs[r], purpose, cell_seed, a, cfg)
        out.append(Bundle(tuple(specs[r, a] for r, a in zip(trip, draws)), off,
                          {"fold": fold_id, "split": split, "runs": list(trip), "offsets": list(off), "bundle": j,
                           "draws": list(draws), "starts": starts, "draw_seed": [int(purpose), int(cell_seed)]}))
    return out


class TrainBundles(FB.TrainBundles):
    """Training bundles from the fold's TRAINING runs only. `next()` -> (bundle, history tables, borrowed flags).

    The frozen class's constructor, state and donor tables (with ct_folds its one group holds every training run);
    only the draw of a bundle differs: three distinct runs, then a schedule, then the uniforms."""

    def __init__(self, fold_id: str, cell_seed: int, cfg, bank, borrow_share: float):
        super().__init__(fold_id, cell_seed, cfg, bank, borrow_share)
        if len(self.groups) != 1 or len(self.runs) <= N_SLOTS:
            raise ValueError(f"{fold_id}: training bundles need one group with more than {N_SLOTS} runs")

    def next(self):
        _bound_caches()
        idx = self.rng.choice(len(self.runs), N_SLOTS, replace=False)
        runs = [self.runs[int(i)] for i in idx]
        sched = aligned_schedules(runs)
        off = tuple(int(x) for x in sched[int(self.rng.integers(len(sched)))])
        specs = tuple(E.make_spec(r, self.rng, self.meta) for r in runs)
        here, tables, borrowed = {s.run_id for s in specs}, [], []
        for sp in specs:                                     # multifront's borrowing, unchanged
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
