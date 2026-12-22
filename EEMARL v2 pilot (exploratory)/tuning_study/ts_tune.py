# -*- coding: utf-8 -*-
"""Stage plans, the ranking rule and the choice of the tuned configuration (PROTOCOL.md section 6).

Ranking of the configurations of ONE arm, from that arm's cells only:
  1. guard first: mean P1 >= C00's mean P1 - 0.02 on the same folds and seeds (C00 always passes);
  2. higher mean E1 (mean over the configuration's cells of the cell's E1 on its 240 fresh select bundles);
  3. lower configuration number.
Stage B: the 3 best of stage A plus C00 (the 4th best instead if C00 is among the 3). Tuned: the first of the four
stage-B configurations in the same ranking over all 10 cells of each (stage A + stage B).
"""
from __future__ import annotations

from ts_common import CONFIG_NAMES, DEFAULT, P1_GUARD, STAGE_SEEDS, TUNING_FOLDS, paths  # noqa: F401  first

import mf_evaluate as MEV  # noqa: E402
import ts_cell as CL  # noqa: E402
import ts_train as TT  # noqa: E402

STAGES = ("A", "B")


def plan(arms, configs, folds, seeds):
    """Seed-major: an interrupted stage always leaves complete seeds first."""
    return [(a, c, f, s) for s in seeds for f in folds for c in configs for a in arms]


def stage_a_cells(arms=TT.ARM_NAMES):
    return plan(arms, CONFIG_NAMES, TUNING_FOLDS, STAGE_SEEDS["A"])


def stage_b_cells(chosen, arms=TT.ARM_NAMES):
    """chosen[arm]: the arm's four stage-B configurations."""
    return [c for c in plan(arms, CONFIG_NAMES, TUNING_FOLDS, STAGE_SEEDS["B"]) if c[1] in chosen[c[0]]]


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs)


def rank(scores, configs, pairs):
    """scores[config][(fold, seed)] = {"E1": x, "P1": y}. -> ranked list of rows, best first."""
    ref = mean(scores[DEFAULT][p]["P1"] for p in pairs)
    rows = []
    for c in configs:
        e1, p1 = mean(scores[c][p]["E1"] for p in pairs), mean(scores[c][p]["P1"] for p in pairs)
        guard = c == DEFAULT or p1 >= ref - P1_GUARD
        rows.append({"config": c, "mean_E1": e1, "mean_P1": p1, "guard": bool(guard), "cells": len(pairs)})
    rows.sort(key=lambda r: (not r["guard"], -r["mean_E1"], CONFIG_NAMES.index(r["config"])))
    for i, r in enumerate(rows):
        r["rank"] = i + 1
    return rows, ref


def stage_b_choice(ranked):
    """The 3 best plus C00; the 4th best instead of C00 if C00 is among the 3."""
    top = [r["config"] for r in ranked]
    return top[:4] if DEFAULT in top[:3] else top[:3] + [DEFAULT]


def cell_score(r):
    return {"E1": MEV.value(r["score"], "E1"), "P1": MEV.value(r["score"], "P1"), "depth": MEV.value(r["score"], "depth"),
            "cost_per_engaged": r["cost_per_engaged"], "cost_per_bundle": MEV.value(r["score"], "cost_per_bundle"),
            "select_E1": MEV.value(r["selected"], "E1"), "select_P1": MEV.value(r["selected"], "P1"),
            "best_update": r["best_update"], "wall_seconds": r["wall_seconds"]}


def collect_scores(cells, root=None, design=None, stack=None, encoder_here=True):
    """-> ({(arm, config, fold, seed): score}, [problems])."""
    root = root or CL.ROOT
    out, bad = {}, []
    for c in cells:
        st = CL.cell_status(*c, root, design, stack=stack, encoder_here=encoder_here)
        if st != "complete":
            bad.append(f"{CL.name_of(*c)}: {st}")
            continue
        out[c] = cell_score(paths.read_json(CL.cell_dir(*c, root) / "result.json"))
    return out, bad


def by_config(scores, arm, configs, folds, seeds):
    return {c: {(f, s): scores[(arm, c, f, s)] for f in folds for s in seeds} for c in configs}


def stage_a_ranking(scores, arms=TT.ARM_NAMES, folds=TUNING_FOLDS, seeds=None):
    seeds = seeds or STAGE_SEEDS["A"]
    pairs = [(f, s) for f in folds for s in seeds]
    out = {}
    for a in arms:
        ranked, ref = rank(by_config(scores, a, CONFIG_NAMES, folds, seeds), CONFIG_NAMES, pairs)
        out[a] = {"ranking": ranked, "C00_mean_P1": ref, "guard_floor": ref - P1_GUARD, "stage_b": stage_b_choice(ranked)}
    return out


def tuned_choice(scores, chosen, arms=TT.ARM_NAMES, folds=TUNING_FOLDS, seeds=None):
    """Per arm: its four stage-B configurations ranked over all 10 cells (stage A + B seeds)."""
    seeds = seeds or (STAGE_SEEDS["A"] + STAGE_SEEDS["B"])
    pairs = [(f, s) for f in folds for s in seeds]
    out = {}
    for a in arms:
        ranked, ref = rank(by_config(scores, a, chosen[a], folds, seeds), chosen[a], pairs)
        out[a] = {"ranking": ranked, "C00_mean_P1": ref, "guard_floor": ref - P1_GUARD, "tuned": ranked[0]["config"]}
    return out


def table_md(ranked, title):
    lines = [f"**{title}**", "", "| rank | config | mean E1 | mean P1 | guard | cells |", "|---|---|---|---|---|---|"]
    for r in ranked:
        lines.append(f"| {r['rank']} | {r['config']} | {r['mean_E1']:.3f} | {r['mean_P1']:.3f} | "
                     f"{'pass' if r['guard'] else 'FAIL'} | {r['cells']} |")
    return lines
