# -*- coding: utf-8 -*-
"""Every EEMARL metric, computed from step traces only (METRIC_SPEC.md gives the same formulas in words).

Two layers:
  episode_counts(trace)  one dict of raw counts per episode (numerators and denominators);
  run_metrics(rows)      final statistical unit = attack run: "mean" metrics average the run's episodes
                         (all seeds and repeats, equal weight); "ratio" metrics are pooled ratios
                         (sum of numerators / sum of denominators over the run's episodes), so an episode with
                         a zero denominator never produces an undefined value. A run whose pooled denominator
                         is 0 has no value for that metric (reported as missing, never as 0).
"""
from __future__ import annotations

from collections import defaultdict
from typing import Dict, List

import numpy as np

from ..envs.env import E
from . import trace as TR

H_SUCCESS = 3                          # primary window for successful reallocation / precision / churn
H_SENSITIVITY = (1, 5)                 # reported as sensitivity only, never used for selection


def _longest_true_run(x: np.ndarray) -> int:
    best = cur = 0
    for v in x:
        cur = cur + 1 if v else 0
        best = max(best, cur)
    return best


def _window_hits(eng_zone: np.ndarray, t0: int, H: int, zones) -> bool:
    """Any engagement in one of `zones` at steps t0 .. t0+H-1 (eng_zone[s] = engaged zone or -1)."""
    w = eng_zone[t0:t0 + H]
    return bool(np.isin(w, list(zones)).any())


def episode_counts(tr: dict, windows=(H_SUCCESS,) + H_SENSITIVITY) -> List[dict]:
    """Raw per-episode counts. K and the cost table come from the trace header (the evaluated rules)."""
    agent_of = {int(z): i for i, z in enumerate(tr["defended"])}
    k_capacity = int(tr["header"]["k_capacity"])
    cost_of = _cost_table(tr)
    cost_high = float(cost_of.max()) if cost_of.max() > 0 else 1.0
    out = []
    for k, sl in TR.episode_slices(tr):
        g = {key: tr[key][sl] for key in ("t", "zone", "zone_prev", "followed", "engaged", "act", "dec_before",
                                          "n_active", "chain", "wired", "r_cost", "objective", "eligible",
                                          "covered", "category", "changed", "n_act", "n_deact", "n_realloc",
                                          "n_switch", "gate_mean", "gate_lo", "gate_hi")}
        labels = [tuple(tr["lab"][tr["lab_ptr"][i]:tr["lab_ptr"][i + 1]]) for i in range(sl.start, sl.stop)]
        L = len(g["t"])
        horizon = int(tr["ep_horizon"][k])
        act = g["act"].astype(np.int64)
        eng = g["engaged"].astype(bool)
        zone = g["zone"].astype(np.int64)
        eng_zone = np.where(eng, zone, -1)
        c = {"run": str(tr["ep_run"][k]), "scenario": str(tr["ep_scenario"][k]), "episode": k,
             "p1_eligible": bool(tr["ep_p1"][k]), "length": L, "horizon": horizon}
        # deception
        c["engaged"] = int(eng.sum())
        c["eligible"] = int(g["eligible"].sum())
        c["covered"] = int(g["covered"].sum())
        c["episode_hit"] = float(c["engaged"] > 0)
        c["exposed"] = float(bool(tr["ep_exposed"][k]))
        c["decoy_steps"] = int(g["n_active"].astype(np.int64).sum())
        c["cost"] = float(-g["r_cost"].astype(np.float64).sum())
        # correction prompt 7.2: maximum possible cost under K = 2 over the horizon (K high-interaction decoys).
        # The soft K rule never masks, so a policy deploying more than K decoys can exceed 1.
        c["cost_max_horizon"] = float(k_capacity * cost_high * horizon)
        c["cost_max_length"] = float(k_capacity * cost_high * L)
        c["cost_max_all_agents"] = float(E.N_AGENTS * cost_high * horizon)
        c["over_capacity_steps"] = int((g["n_active"].astype(np.int64) > k_capacity).sum())
        c["undefended"] = L - c["eligible"]
        # protection (CAM-LDS): objective step index t -> T = t + 1 commands; protected = censored at horizon
        obj = np.flatnonzero(g["objective"])
        c["protected"] = float(len(obj) == 0)
        t_obj = int(g["t"][obj[0]]) + 1 if len(obj) else horizon
        c["time_to_objective_norm"] = min(t_obj, horizon) / horizon
        # interaction depth
        techs = set()
        for i in np.flatnonzero(eng):
            techs.update(labels[i])
        c["distinct_techniques"] = len(techs)
        c["lure_chains"] = int(g["chain"].sum())
        c["longest_engagement"] = _longest_true_run(eng)
        # placement events (t = 0 deployments count as activations; changes need a previous step)
        c["transitions"] = max(L - 1, 0)
        c["changes"] = int(g["changed"].sum())
        c["activations"] = int(g["n_act"].astype(np.int64).sum())
        c["deactivations"] = int(g["n_deact"].astype(np.int64).sum())
        c["reallocations"] = int(g["n_realloc"].astype(np.int64).sum())
        c["type_switches"] = int(g["n_switch"].astype(np.int64).sum())
        on, was = act != 0, g["dec_before"].astype(np.int64) != 0
        c["switch_eligible"] = int((on & was)[1:].sum())
        c["capacity_slots"] = k_capacity * L
        # response time: the attacker enters a new defended zone at t (zone != zone at t-1)
        compat = np.zeros(L, bool)
        for i in range(L):
            if g["covered"][i]:
                compat[i] = E.command_payoff(labels[i], int(act[i, agent_of[int(zone[i])]]),
                                             "max") > 0
        events = [i for i in range(L) if g["eligible"][i] and zone[i] != g["zone_prev"][i]]
        rt, censored = [], 0
        for j, i in enumerate(events):
            end = events[j + 1] if j + 1 < len(events) else L
            hit = np.flatnonzero(compat[i:end])
            if len(hit):
                rt.append(int(hit[0]))
            else:
                censored += 1
        c["response_events"] = len(events)
        c["response_sum"] = float(sum(rt))
        c["response_n"] = len(rt)
        c["response_censored"] = censored
        # window-based placement quality
        for H in windows:
            ok_re = ok_any = n_re = ok_pl = n_pl = churn_n = churn_unprod = 0
            for t in range(L):
                if t + H > L:
                    continue
                new_z = [int(z) for z in E.AGENT_ZONE if act[t, agent_of[int(z)]] != 0
                         and g["dec_before"][t, agent_of[int(z)]] == 0]
                if g["n_realloc"][t] >= 1:
                    n_re += 1
                    ok_re += _window_hits(eng_zone, t, H, new_z)
                    ok_any += bool(eng[t:t + H].any())
                for z in new_z:
                    n_pl += 1
                    ok_pl += _window_hits(eng_zone, t, H, [z])
                if g["changed"][t]:
                    churn_n += 1
                    churn_unprod += not eng[t:t + H].any()
            c[f"realloc_eligible_H{H}"], c[f"realloc_success_H{H}"] = n_re, ok_re
            c[f"realloc_any_engagement_H{H}"] = ok_any
            c[f"newplace_eligible_H{H}"], c[f"newplace_success_H{H}"] = n_pl, ok_pl
            c[f"changes_eligible_H{H}"], c[f"changes_unproductive_H{H}"] = churn_n, churn_unprod
        # placement kinds of every active decoy-step: reactive (zone where the attacker was last observed),
        # lure-partner (the zone the previous step's lure pointed to), anticipatory (any other zone)
        cat = g["category"]
        for name, code in (("reactive", TR.CAT_REACTIVE), ("anticipatory", TR.CAT_ANTICIPATORY),
                           ("lure", TR.CAT_LURE)):
            c[f"E1_{name}"] = int((eng & (cat == code)).sum())
            c[f"covered_{name}"] = int((cat == code).sum())
        kinds = {"reactive": [0, 0, 0, 0.0], "anticipatory": [0, 0, 0, 0.0], "lure": [0, 0, 0, 0.0]}
        prev_wired = np.concatenate([[-1], g["wired"][:-1].astype(np.int64)])
        for i in range(L):
            for ai, z in enumerate(E.AGENT_ZONE):
                a = int(act[i, ai])
                if a == 0:
                    continue
                kind = ("reactive" if z == g["zone_prev"][i] else
                        "lure" if z == prev_wired[i] else "anticipatory")
                v = kinds[kind]
                v[0] += 1
                v[1] += int(zone[i] == z)
                v[2] += int(eng[i] and zone[i] == z)
                v[3] += float(cost_of[a])
        for name, (n, arr, en, cs) in kinds.items():
            c[f"dsteps_{name}"], c[f"arrivals_{name}"] = n, arr
            c[f"dengaged_{name}"], c[f"cost_{name}"] = en, cs
        # gate (history arms): per-step, per-agent mean of the 64 gate units
        gm = g["gate_mean"].astype(np.float64)
        if np.isfinite(gm).all() and L:
            c["gate_sum"] = float(gm.sum())
            c["gate_sq"] = float((gm ** 2).sum())
            c["gate_n"] = int(gm.size)
            c["gate_agent_sum"] = gm.sum(0).tolist()
            c["gate_lo_units"] = int(g["gate_lo"].astype(np.int64).sum())
            c["gate_hi_units"] = int(g["gate_hi"].astype(np.int64).sum())
            c["gate_hist"] = np.histogram(gm.reshape(-1), bins=GATE_BINS, range=(0.0, 1.0))[0].tolist()
        out.append(c)
    return out


def _cost_table(tr) -> np.ndarray:
    from ..envs.env import action_costs
    from ..envs.rules import Rules
    rules = tr["header"].get("rules")
    return action_costs(Rules(**{**rules, "lure_receivers": tuple(rules["lure_receivers"])
                                 if rules.get("lure_receivers") is not None else None})) \
        if rules else np.zeros(E.N_ACTIONS)


# metric name -> (kind, numerator, denominator or None, P1-eligible runs only, family)
METRICS: Dict[str, tuple] = {
    # deception
    "E1": ("mean", "engaged", None, False, "deception"),
    # share of attacks (episodes) with at least one engaged command: the user's "percentage of attacks that
    # contacted or were trapped by a placed decoy"
    "decoy_hit_rate": ("mean", "episode_hit", None, False, "deception"),
    "command_hit_rate": ("ratio", "engaged", "eligible", False, "deception"),
    "exposure_rate": ("mean", "exposed", None, False, "deception"),
    "decoy_efficiency": ("ratio", "engaged", "decoy_steps", False, "deception"),
    # protection
    "P1": ("mean", "protected", None, True, "protection"),
    "time_to_target": ("mean", "time_to_objective_norm", None, True, "protection"),
    # interaction depth
    "distinct_techniques": ("mean", "distinct_techniques", None, False, "depth"),
    "lure_chains": ("mean", "lure_chains", None, False, "depth"),
    "longest_engagement": ("mean", "longest_engagement", None, False, "depth"),
    # placement
    # correction prompt 7.2: covered eligible commands / eligible commands (eligible = in a defended zone); the
    # all-commands version counts commands in undefended zones as uncovered
    "coverage": ("ratio", "covered", "eligible", False, "placement"),
    "coverage_all_commands": ("ratio", "covered", "length", False, "placement"),
    "normalised_cost": ("ratio", "cost", "cost_max_horizon", False, "placement"),
    "cost_per_step_norm": ("ratio", "cost", "cost_max_length", False, "placement"),
    "cost_share_of_max_spend": ("ratio", "cost", "cost_max_all_agents", False, "placement"),
    "change_rate": ("ratio", "changes", "transitions", False, "placement"),
    "reallocations_per_100": ("ratio100", "reallocations", "length", False, "placement"),
    "type_switch_rate": ("ratio", "type_switches", "switch_eligible", False, "placement"),
    "activations_per_100": ("ratio100", "activations", "length", False, "placement"),
    "deactivations_per_100": ("ratio100", "deactivations", "length", False, "placement"),
    "capacity_use": ("ratio", "decoy_steps", "capacity_slots", False, "placement"),
    "over_capacity_share": ("ratio", "over_capacity_steps", "length", False, "placement"),
    "response_time": ("ratio", "response_sum", "response_n", False, "placement"),
    "response_censored_share": ("ratio", "response_censored", "response_events", False, "placement"),
    "successful_reallocation": ("ratio", f"realloc_success_H{H_SUCCESS}", f"realloc_eligible_H{H_SUCCESS}",
                                False, "placement"),
    "placement_precision": ("ratio", f"newplace_success_H{H_SUCCESS}", f"newplace_eligible_H{H_SUCCESS}",
                            False, "placement"),
    "changes_per_100": ("ratio100", "changes", "length", False, "placement"),
    "unproductive_change_share": ("ratio", f"changes_unproductive_H{H_SUCCESS}",
                                  f"changes_eligible_H{H_SUCCESS}", False, "placement"),
    # placement kinds
    "anticipatory_engagement_share": ("ratio", "E1_anticipatory", "engaged", False, "kinds"),
    "reactive_engagement_share": ("ratio", "E1_reactive", "engaged", False, "kinds"),
    "lure_engagement_share": ("ratio", "E1_lure", "engaged", False, "kinds"),
    "E1_anticipatory": ("mean", "E1_anticipatory", None, False, "kinds"),
    "anticipatory_precision": ("ratio", "arrivals_anticipatory", "dsteps_anticipatory", False, "kinds"),
    "anticipatory_yield": ("ratio", "dengaged_anticipatory", "dsteps_anticipatory", False, "kinds"),
    "reactive_yield": ("ratio", "dengaged_reactive", "dsteps_reactive", False, "kinds"),
    "lure_partner_yield": ("ratio", "dengaged_lure", "dsteps_lure", False, "kinds"),
    "anticipatory_cost_per_engagement": ("ratio", "cost_anticipatory", "dengaged_anticipatory", False, "kinds"),
    "reactive_cost_per_engagement": ("ratio", "cost_reactive", "dengaged_reactive", False, "kinds"),
}
METRICS[f"successful_reallocation_any_zone"] = ("ratio", f"realloc_any_engagement_H{H_SUCCESS}",
                                                f"realloc_eligible_H{H_SUCCESS}", False, "sensitivity")
for _H in H_SENSITIVITY:
    METRICS[f"successful_reallocation_H{_H}"] = ("ratio", f"realloc_success_H{_H}", f"realloc_eligible_H{_H}",
                                                False, "sensitivity")
    METRICS[f"placement_precision_H{_H}"] = ("ratio", f"newplace_success_H{_H}", f"newplace_eligible_H{_H}",
                                            False, "sensitivity")


def run_metrics(rows: List[dict], names=None) -> Dict[str, Dict[str, float]]:
    """{metric: {run: value}} from episode-count rows of any number of cells (seeds, repeats)."""
    by_run = defaultdict(list)
    for r in rows:
        by_run[r["run"]].append(r)
    out = {m: {} for m in (names or METRICS)}
    for m in out:
        kind, num, den, p1_only, _ = METRICS[m]
        for run, rs in by_run.items():
            if p1_only and not all(x["p1_eligible"] for x in rs):
                continue
            if kind == "mean":
                out[m][run] = float(np.mean([x[num] for x in rs]))
            else:
                d = float(sum(x[den] for x in rs))
                if d > 0:
                    out[m][run] = float(sum(x[num] for x in rs)) / d * (100.0 if kind == "ratio100" else 1.0)
    return out


GATE_BINS = 100


def gate_summary(rows: List[dict]) -> dict:
    """Gate statistics over every traced step and agent (g weights the current state; 1 - g weights h).
    Mean and std are exact; quantiles come from a 100-bin histogram of the per-step, per-agent mean gate
    (resolution 0.01); saturation = share of the 64 gate units below 0.05 / above 0.95."""
    rows = [r for r in rows if "gate_n" in r]
    if not rows:
        return {"available": False}
    n = sum(r["gate_n"] for r in rows)
    mean = sum(r["gate_sum"] for r in rows) / n
    std = float(np.sqrt(max(sum(r["gate_sq"] for r in rows) / n - mean ** 2, 0.0)))
    hist = np.sum([r["gate_hist"] for r in rows], 0)
    cdf = np.cumsum(hist) / hist.sum()
    centres = (np.arange(GATE_BINS) + 0.5) / GATE_BINS
    q = {f"p{p}": float(centres[min(int(np.searchsorted(cdf, p / 100.0)), GATE_BINS - 1)])
         for p in (5, 25, 50, 75, 95)}
    agent = np.sum([r["gate_agent_sum"] for r in rows], 0)
    steps = n / E.N_AGENTS
    return {"available": True, "mean_g": float(mean), "std_g": std, "quantiles_g": q,
            "per_zone_mean_g": dict(zip([E.POSITIONS[z] for z in E.AGENT_ZONE], map(float, agent / steps))),
            "saturated_below_0.05": sum(r["gate_lo_units"] for r in rows) / (64 * n),
            "saturated_above_0.95": sum(r["gate_hi_units"] for r in rows) / (64 * n),
            "history_weight_mean": float(1.0 - mean), "steps": int(steps)}
