# -*- coding: utf-8 -*-
"""Result tables from traces (Tables 1-9 of the correction prompt). Test numbers appear only through
`report.open_test`, which refuses unless every expected cell, counterfactual and reference evaluation exists
and the freeze matches.

Statistical unit: attack run (repeats and seeds pooled per run). Primary units: the 29 variant-held-out test
runs; the 3 unseen-scenario folds (13 runs) are descriptive. Paired bootstrap 95% CI (10,000, seed 20261103),
paired Wilcoxon, Holm within each preregistered family (PROTOCOL.md Section 9). Equivalence is never claimed.
"""
from __future__ import annotations

from collections import defaultdict

import numpy as np

from .. import arms, cells, paths
from ..metrics import compute as MC
from ..metrics import trace as TR

EV1 = paths.load_evaluate_d1()                     # frozen D1.0 statistics
T = arms.TEMARL
KNOCKOUTS = ("knockout_zone", "knockout_type", "knockout_reactive", "knockout_anticipatory", "knockout_lure")
CF_CONDITIONS = ("best_fixed", "zone_frozen", "random_matched") + KNOCKOUTS + ("history_zero", "history_shuffled")
FAMILIES = {
    "F1_history": [(T, "NoHistory_MAPPO", m) for m in ("E1", "P1")],
    "F2_learner": [(T, "allpos_IPPO", m) for m in ("E1", "P1")],
    "F3_encoder": [(T, b, m) for b in ("lstm_MAPPO", "gru_MAPPO") for m in ("E1", "P1")],
    "F4_dynamic_vs_fixed": [(f"{T}:dynamic", f"{T}:best_fixed", m) for m in ("E1", "P1")],
    # Delta E1(k), Delta P1(k): the full policy minus the same policy with placement kind k removed
    "F5_placement_kinds": [(f"{T}:dynamic", f"{T}:{k}", m) for k in KNOCKOUTS for m in ("E1", "P1")],
    # every requested arm against random and best fixed placement (correction prompt Section 11)
    "F6_vs_references": [(a.name, f"ref:{r}", m) for a in arms.MAIN for r in ("random", "best_fixed")
                         for m in ("E1", "P1")],
}
MAIN_TABLE = ("P1", "decoy_hit_rate", "E1", "distinct_techniques", "time_to_target", "normalised_cost")
BEHAVIOUR_TABLE = ("coverage", "change_rate", "successful_reallocation", "response_time", "capacity_use",
                   "exposure_rate")
SUPPORT_TABLE = ("command_hit_rate", "coverage_all_commands", "decoy_efficiency", "over_capacity_share",
                 "type_switch_rate", "successful_reallocation_any_zone", "placement_precision",
                 "unproductive_change_share", "cost_per_step_norm", "cost_share_of_max_spend")
DEPTH_TABLE = ("distinct_techniques", "lure_chains", "longest_engagement")
KINDS_TABLE = ("anticipatory_engagement_share", "reactive_engagement_share", "lure_engagement_share",
               "anticipatory_yield", "reactive_yield", "lure_partner_yield", "anticipatory_precision")


def contrast(a: dict, b: dict) -> dict:
    """Paired over the attack runs present in both (a - b)."""
    keys = sorted(set(a) & set(b))
    if not keys:
        return {"mean_diff": None, "ci95": [None, None], "p": None, "n_runs": 0, "a_better": 0, "b_better": 0,
                "ties": 0, "cohens_dz": None}
    d = np.array([a[k] - b[k] for k in keys], np.float64)
    lo, hi = EV1.bootstrap_ci(d)
    sd = float(d.std(ddof=1)) if len(d) > 1 else float("nan")
    return {"mean_diff": float(d.mean()), "ci95": [lo, hi], "p": EV1.wilcoxon_p(d), "n_runs": len(keys),
            "a_better": int((d > 0).sum()), "b_better": int((d < 0).sum()), "ties": int((d == 0).sum()),
            "cohens_dz": float(d.mean() / sd) if sd and np.isfinite(sd) and sd > 0 else None}


def family(values: dict, pairs, scen_of: dict = None) -> list:
    out = []
    for a, b, m in pairs:
        c = {"a": a, "b": b, "metric": m, **contrast(values[a][m], values[b][m])}
        if scen_of is not None:                     # scenarios are imbalanced (gate): equal weight per scenario
            d = {k: values[a][m][k] - values[b][m][k] for k in set(values[a][m]) & set(values[b][m])}
            c["scenario_balanced_diff"] = scenario_balanced(d, scen_of) if d else None
        out.append(c)
    ps = [c["p"] if c["p"] is not None else 1.0 for c in out]
    for c, ph in zip(out, EV1.holm(ps)):
        c["p_holm"] = ph
        shown = c["n_runs"] > 0 and (c["ci95"][0] > 0 or c["ci95"][1] < 0) and ph < 0.05
        c["verdict"] = "difference shown" if shown else "no difference shown"
    return out


def level(per_run: dict) -> dict:
    """Mean over attack runs with a bootstrap 95% CI (descriptive)."""
    v = np.array(list(per_run.values()), np.float64)
    if not len(v):
        return {"mean": None, "ci95": [None, None], "n_runs": 0}
    lo, hi = EV1.bootstrap_ci(v)
    return {"mean": float(v.mean()), "ci95": [lo, hi], "n_runs": int(len(v))}


def scenario_balanced(per_run: dict, scen_of: dict) -> float:
    by = defaultdict(list)
    for run, v in per_run.items():
        by[scen_of[run]].append(v)
    return float(np.mean([np.mean(v) for v in by.values()])) if by else float("nan")


def cell_counts(trace_path) -> list:
    return MC.episode_counts(TR.load(trace_path))


def collect(split="test", condition="dynamic", arm_names=None, folds=None, seeds=range(10), out=None):
    """{arm: episode-count rows} from the traces of complete cells. `folds` = list of fold dicts."""
    rows = {}
    for name in arm_names or [a.name for a in arms.MAIN]:
        acc = []
        for f in folds:
            for s in seeds:
                p = cells.cell_dir(name, f["fold"], s, out) / "traces" / f"{split}_{condition}.npz"
                if not p.exists():
                    raise FileNotFoundError(p)
                acc += [dict(r, family=f["family"], seed=s) for r in cell_counts(p)]
        rows[name] = acc
    return rows


def collect_refs(split="test", names=cells.REFERENCES, folds=None, seeds=range(10), out=None):
    """{"ref:<name>": episode-count rows} of the reference policies on the arms' episodes."""
    rows = {}
    for name in names:
        acc = []
        for f in folds:
            for s in seeds:
                p = cells.ref_dir(f["fold"], s, out) / "traces" / f"{split}_{name}.npz"
                if not p.exists():
                    raise FileNotFoundError(p)
                acc += [dict(r, family=f["family"], seed=s) for r in cell_counts(p)]
        rows[f"ref:{name}"] = acc
    return rows


def robustness(rows_a: list, rows_b: list, metrics=("E1", "P1")) -> dict:
    """Is a paired contrast carried by one seed or one scenario? Per seed: the contrast computed from that seed's
    episodes only; per scenario: the contrast over that scenario's runs. Descriptive."""
    out = {"by_seed": {}, "by_scenario": {}}
    for s in sorted({r["seed"] for r in rows_a}):
        a = MC.run_metrics([r for r in rows_a if r["seed"] == s], metrics)
        b = MC.run_metrics([r for r in rows_b if r["seed"] == s], metrics)
        out["by_seed"][s] = {m: contrast(a[m], b[m])["mean_diff"] for m in metrics}
    a, b = MC.run_metrics(rows_a, metrics), MC.run_metrics(rows_b, metrics)
    scen = {r["run"]: r["scenario"] for r in rows_a}
    for sc in sorted(set(scen.values())):
        runs = {k for k, v in scen.items() if v == sc}
        out["by_scenario"][sc] = {m: {"mean_diff": contrast({k: v for k, v in a[m].items() if k in runs},
                                                            {k: v for k, v in b[m].items() if k in runs})["mean_diff"],
                                      "n_runs": len(runs & set(a[m]) & set(b[m]))} for m in metrics}
    return out


def per_run_metrics(rows_by_arm: dict, family_filter="variant_held_out") -> dict:
    return {a: MC.run_metrics([r for r in rs if family_filter is None or r["family"] == family_filter])
            for a, rs in rows_by_arm.items()}


def completion_counts(out=None, seeds=range(10)) -> dict:
    fs = cells.folds()
    res = {}
    for a in arms.MAIN + arms.DIAGNOSTIC:
        done = sum(cells.cell_complete(a.name, f["fold"], s, out) for f in fs for s in seeds)
        cf = sum((cells.cell_dir(a.name, f["fold"], s, out) / "counterfactual_test_record.json").exists()
                 for f in fs for s in seeds)
        res[a.name] = {"expected": len(fs) * len(seeds), "complete": done, "counterfactual_test": cf}
    res["references"] = {"expected": len(fs) * len(seeds),
                         "complete": sum(cells.references_complete(f["fold"], s, out) for f in fs for s in seeds),
                         "counterfactual_test": None}
    return res
