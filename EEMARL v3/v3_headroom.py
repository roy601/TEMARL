# -*- coding: utf-8 -*-
"""EEMARL v3, Stage 1: headroom of the three-attack world on DEVELOPMENT data (PLAN.md section 5, Stage 1).

Question. On each dataset, how much better than the comparators (best_fixed and the frozen learners) can a team of
honeypots do on E1, P1, depth and cost per engaged command if it knows more (where the next command executes, which
techniques it has, whether the attacker is exposed, which commands are goal commands) or if it coordinates (shared
intentions)? This decides which v3 parts are worth building (PLAN.md Stage 1 gate).

Data. Only the SELECT runs of the development folds (CAM-LDS MF1, MF4; CasinoLimit CL1, CL4), on exactly the bundles on
which the frozen learner cells were scored (ts_cell: uniform seed = seed + 5000, 240 bundles, seeds 10-19). So every
rule meets the same attacks, starts and draws as the learners, and the differences are paired by seed. No evaluation
run is read. The lookup levels are fitted on the fold's training runs (v3_rules.Lookup). Learner levels are read from
the frozen result files (CAM-LDS tuning confirmation cells, CasinoLimit
transfer cells; comparable only in the frozen world, i.e. CasinoLimit with goal 'none').

  python v3_headroom.py --dataset camlds --workers 6
  python v3_headroom.py --dataset casinolimit --goal privesc --workers 6      (also: arrival, all, none)
  python v3_headroom.py --dataset camlds --smoke                              (2 seeds x 24 bundles, temporary folder)
  python v3_headroom.py --dataset camlds --stage 2 --workers 6                (Stage 2: v3_rules.STAGE2_RULES, the
                                                                               encoder and count lookups as decision
                                                                               rules, into results/stage2/)

Output: results/headroom/<dataset>_<goal>/HEADROOM.json, HEADROOM.md and jobs/<fold>_s<seed>.json (every rule's
summary on that seed's bundles). Metrics are the frozen ones (concurrent_training/evaluate.summarise; cost per engaged =
total executed cost / total engaged commands, ts_cell.cost_per_engaged).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import v3_setup as V  # noqa: E402  first

HERE = V.HERE
METRICS = ("E1", "P1", "depth", "cost_per_engaged")
BETTER = {"E1": 1, "P1": 1, "depth": 1, "cost_per_engaged": -1}
# provisional minima for the Stage 1 gate: the frozen tuning-study / CasinoLimit-transfer minima (relative: share of
# the comparator's level). The v3 minima are set in Stage 5 from the development pilot (PLAN.md section 6).
MINIMUM = {"E1": (0.5, False), "depth": (0.5, False), "P1": (0.03, False), "cost_per_engaged": (0.05, True)}
GUARD = {"E1": ("P1", 0.02, False), "depth": ("P1", 0.02, False), "P1": ("E1", 0.05, True),
         "cost_per_engaged": ("E1", 0.05, True)}
GATE_FACTOR = 2.0                                    # GO if the headroom is at least twice the minimum
EXTRA = ("exposed", "cost_per_bundle", "useful_high_share", "denial_rate", "high_agent_ticks_per_bundle",
         "lure_engagements_per_bundle", "dead_ends_per_bundle", "dead_end_exposures_per_bundle",
         "redirects_engaged_per_bundle", "lure_chains_per_bundle", "joint_protection")
LEARNERS = {"camlds": (("strict_IPPO", "C00"), ("MAPPO_CF_silent", "C10"), ("IPPO_CF_strict", "C10")),
            "casinolimit": (("strict_IPPO", "C00"), ("MAPPO_CF_silent", "C10"), ("IPPO_CF_strict", "C10"))}
LEARNER_CELLS = {"camlds": V.V2 / "tuning_study" / "results" / "confirmation" / "cells",
                 "casinolimit": V.V2 / "casinolimit_transfer" / "results" / "cells"}
GOAL_OUTCOMES = ("engaged", "missed_unexposed", "missed_exposed", "redirected_away")
TITLE = {1: "Stage 1 headroom", 2: "Stage 2 decision rules (encoder v3 and count lookups)",
         "audit": "audit rules (coordination factorial, spending curves, own vs shared burn log)"}
FOLDER = {1: "headroom", 2: "stage2", "audit": "audit"}


# ── one job: every rule on the bundles of one (fold, seed) ──────────────────────────────────────────────────────
_R = None


def _init(dataset, goal):
    global _R
    V.load(dataset, goal)
    import v3_rules as R
    _R = R


def _ratio(num, den):
    return {"value": (float(num) / float(den)) if den else None, "num": float(num), "den": float(den)}


def play(rule_name, bundles, fold=None, own=False):
    """Run one rule on bundles through multifront's FrontAdapter (the learners' evaluation path, greedy actions).
    `rule_name`: a name of v3_rules.names() (or any name v3_rules.known accepts), or a function env -> rule (tests).
    `fold`: the development fold of the bundles (the lookup levels are fitted on its training runs).
    -> (bundle rows, burn-posterior calibration, goal-command outcomes); with own=True also, as a fourth item, a dict of
    three more calibrations: 'own' (the OWN-log posterior, every honeypot about every attack it has logged), and the
    decision-relevant pairs only, 'view' (shared posterior) and 'own_view' (own posterior), counted once per (honeypot,
    attack) with the attack in the honeypot's view (seen there or wired) at decision time."""
    import numpy as np
    from v3_knowledge import BurnTracker, Calibration
    w = V.world()
    ad = w.MA.FrontAdapter(w.cfg, w.crules)
    rule = _R.build(rule_name, ad.env, w.cfg, fold) if isinstance(rule_name, str) else rule_name(ad.env)
    probe = BurnTracker.of(ad.env, w.cfg)            # shared posterior under this rule, for its calibration only
    probe_own = BurnTracker.of(ad.env, w.cfg, "own") if own else None
    cal, goals, rows = Calibration(), dict.fromkeys(GOAL_OUTCOMES, 0), []
    extra = {"own": Calibration(), "view": Calibration(), "own_view": Calibration()}
    for b in bundles:
        ad.reset(b)
        probe.begin()
        if probe_own is not None:
            probe_own.begin()
        if hasattr(rule, "begin"):
            rule.begin()
        env = ad.env
        while not ad.done:
            for s in env.active():
                if s.key in probe.p:
                    cal.add(probe.p[s.key], s.burned)
                if probe_own is not None:
                    for i in range(w.E.N_AGENTS):
                        if (i, s.key) in probe_own.p:
                            extra["own"].add(probe_own.p[(i, s.key)], s.burned)
            view = env.view()
            if probe_own is not None:                 # before the rule acts on the view
                burned = {s.key: s.burned for s in env.active()}
                for i, ag in enumerate(view["agents"]):
                    for key in dict.fromkeys(k for k, _ in ag["seen"] + ag["wired"]):
                        if key in burned and key in probe.p:
                            extra["view"].add(probe.p[key], burned[key])
                        if key in burned and (i, key) in probe_own.p:
                            extra["own_view"].add(probe_own.p[(i, key)], burned[key])
            burned_before = {s.key: s.burned for s in env.streams}
            a = np.asarray(rule(view), np.int64)
            _, _, info, _ = ad.step(a)
            probe.update(info)
            if probe_own is not None:
                probe_own.update(info)
            if hasattr(rule, "observe"):
                rule.observe(info)
            by = {s.key: s for s in env.streams}
            for r in info["streams"]:
                s = by[r["s"]]
                if not (s.spec.p1 and bool(s.spec.goal_cmd[r["t"]]) and int(s.spec.positions[r["t"]]) == s.spec.target):
                    continue
                if r["followed"] and r["nz"] != s.spec.target:
                    goals["redirected_away"] += 1
                elif r["engaged"]:
                    goals["engaged"] += 1
                else:
                    goals["missed_exposed" if burned_before[s.key] else "missed_unexposed"] += 1
        rows.append(ad.row())
    return (rows, cal, goals, extra) if own else (rows, cal, goals)


def summary_of(rows):
    w = V.world()
    s = w.EV0.summarise(rows)
    out = {m: s[m] for m in ("E1", "P1", "depth") + EXTRA}
    out["cost_per_engaged"] = _ratio(s["cost_per_bundle"]["num"], s["E1"]["num"])
    out["bundles"], out["streams"], out["eligible_streams"] = s["bundles"], s["streams"], s["eligible_streams"]
    return out


def _cal_list(cal):
    return [cal.n.tolist(), cal.sp.tolist(), cal.sy.tolist(), cal.sq, cal.count, cal.pos]


def _job(job):
    fold, seed, rules = job[:3]
    own = bool(job[3]) if len(job) > 3 else False    # the audit also records the own-log posterior's calibration
    t0 = time.time()
    bundles = V.score_bundles(fold, seed)
    out = {}
    for name in rules:
        res = play(name, bundles, fold, own=own)
        rows, cal, goals = res[:3]
        out[name] = {"summary": summary_of(rows), "calibration": _cal_list(cal), "goal_commands": goals}
        if own:
            for k, c in res[3].items():
                out[name][f"calibration_{k}"] = _cal_list(c)
    keys = [[b.key.get("runs"), b.key.get("offsets")] for b in bundles]
    return {"fold": fold, "seed": seed, "rules": out, "bundle_keys_sha256": V.world().paths.fingerprint(keys),
            "seconds": time.time() - t0, "code": V.code_identity(), "encoders": _R.encoder_ids()}


# ── analysis ─────────────────────────────────────────────────────────────────────────────────────────────────────
def value(summary, m):
    x = summary[m]
    return x["value"] if isinstance(x, dict) else x


def paired(diffs):
    """{fold: [difference per seed]} -> mean of fold means and its 95% interval (multifront analysis.paired's
    formula: Welch-Satterthwaite over the fold variances). test_v3.py checks it against the frozen function."""
    import numpy as np
    from scipy import stats
    folds = {f: float(np.mean(d)) for f, d in diffs.items()}
    F = len(folds)
    mean = float(np.mean(list(folds.values())))
    parts = [(np.var(d, ddof=1) / len(d), len(d) - 1) for d in diffs.values()] if all(len(d) > 1 for d in diffs.values()) else []
    v = sum(p for p, _ in parts)
    out = {"mean": mean, "by_fold": folds, "folds_positive": sum(m > 0 for m in folds.values()), "folds": F,
           "pairs": sum(map(len, diffs.values())), "low": None, "high": None, "p_two_sided": None}
    if parts and v > 0:
        se, df = float(np.sqrt(v)) / F, float(v ** 2 / sum(p * p / k for p, k in parts if p > 0))
        h = float(stats.t.ppf(0.975, df)) * se
        out.update(low=mean - h, high=mean + h, p_two_sided=float(2 * stats.t.sf(abs(mean) / se, df)), se=se, df=df)
    return out


def learner_values(dataset, goal, folds, seeds, smoke=False):
    """{(arm, config): {fold: {seed: summary}}} from the frozen result files, only where the world and the bundles are
    the frozen ones (not CasinoLimit with a goal, not a smoke run). Every (arm, fold, seed) file must exist: a missing
    one stops the analysis (audit 2026-12-26; before, a missing file was skipped silently)."""
    if smoke or (dataset == "casinolimit" and goal != "none"):
        return {}
    out = {}
    root = LEARNER_CELLS[dataset]
    missing = [str(root / arm / config / f / f"s{s}" / "result.json") for arm, config in LEARNERS[dataset]
               for f in folds for s in seeds if not (root / arm / config / f / f"s{s}" / "result.json").exists()]
    if missing:
        raise RuntimeError(f"{len(missing)} frozen learner result files are missing, e.g. {missing[0]}")
    for arm, config in LEARNERS[dataset]:
        per = {}
        for f in folds:
            for s in seeds:
                p = root / arm / config / f / f"s{s}" / "result.json"
                r = json.loads(p.read_text(encoding="utf-8"))
                want = {"split": "select", "uniform_seed": int(s) + V.SCORE_OFFSET, "n": V.SCORE_BUNDLES}
                if r.get("score_bundles") != want:
                    raise RuntimeError(f"{p}: scored on {r.get('score_bundles')}, not on {want}")
                summ = {m: r["score"][m] for m in ("E1", "P1", "depth") + EXTRA if m in r["score"]}
                summ["cost_per_engaged"] = {"value": r["cost_per_engaged"]}
                per.setdefault(f, {})[s] = summ
        if per:
            out[f"{arm} {config}"] = per
    return out


def level(per_fold, m):
    """Mean over folds of the fold mean over seeds of the per-seed value (the frozen criteria's 'mean of fold means';
    the same for rules and learners)."""
    import numpy as np
    vals = []
    for f, seeds in per_fold.items():
        xs = [value(x, m) for x in seeds.values()]
        if not xs or any(x is None for x in xs):
            return None
        vals.append(float(np.mean(xs)))
    return float(np.mean(vals)) if vals else None


def contrast(a, b, m):
    """Paired by fold and seed: a - b on metric m (both {fold: {seed: summary}})."""
    diffs = {}
    for f in a:
        if f not in b:
            continue
        common = sorted(set(a[f]) & set(b[f]))
        d = [value(a[f][s], m) - value(b[f][s], m) for s in common
             if value(a[f][s], m) is not None and value(b[f][s], m) is not None]
        if d:
            diffs[f] = d
    return paired(diffs) if diffs else None


def minimum(m, ref_level):
    x, rel = MINIMUM[m]
    return x * abs(ref_level) if rel else x


def better_gap(m, c):
    """Signed improvement (positive = better) of a contrast mean."""
    return None if c is None else BETTER[m] * c["mean"]


def guard_ok(m, cand, ref, lv):
    g, allowance, rel = GUARD[m]
    if lv[cand].get(g) is None or lv[ref].get(g) is None:
        return True                                   # the guard metric does not exist here (no P1)
    loss = BETTER[g] * (lv[ref][g] - lv[cand][g])
    return loss <= (allowance * abs(lv[ref][g]) if rel else allowance)


def analyse(dataset, goal, jobs, folds, seeds, rule_names, smoke=False):
    import numpy as np
    from v3_knowledge import Calibration
    R = _R
    per = {n: {f: {} for f in folds} for n in rule_names}
    cal, goals = {n: Calibration() for n in rule_names}, {n: dict.fromkeys(GOAL_OUTCOMES, 0) for n in rule_names}
    for j in jobs:
        for n, r in j["rules"].items():
            per[n][j["fold"]][j["seed"]] = r["summary"]
            c, (bn, sp, sy, sq, cnt, pos) = cal[n], r["calibration"]
            c.n += np.asarray(bn)
            c.sp += np.asarray(sp)
            c.sy += np.asarray(sy)
            c.sq += sq
            c.count += cnt
            c.pos += pos
            for k, v in r["goal_commands"].items():
                goals[n][k] += v
    has_p1 = any(per[rule_names[0]][f][s]["P1"]["value"] is not None for f in folds for s in per[rule_names[0]][f])
    metrics = [m for m in METRICS if has_p1 or m != "P1"]
    lv = {n: {m: level(per[n], m) for m in metrics + list(EXTRA)} for n in rule_names}
    pick = lambda names: max(names, key=lambda n: (lv[n]["E1"], lv[n].get("P1") or 0.0, -(lv[n]["cost_per_engaged"] or 9e9)))
    best_fixed = pick([n for n in rule_names if n.startswith("fixed_")])
    best_deployable = pick([n for n in rule_names if R.is_deployable(n)])
    learners = learner_values(dataset, goal, folds, seeds, smoke)
    for k, v in learners.items():
        per[k] = v
        lv[k] = {m: level(v, m) for m in metrics + list(EXTRA)}
    comparators = ["best_fixed", "best_deployable"] + sorted(learners)
    ref_of = lambda c: {"best_fixed": best_fixed, "best_deployable": best_deployable}.get(c, c)
    gates, dominating = {}, {}
    for c in comparators:
        ref = ref_of(c)
        gates[c] = {}
        for m in metrics:
            mn = minimum(m, lv[ref][m])
            best = {"any": None, "deployable": None}
            for n in rule_names:
                if n == ref or not guard_ok(m, n, ref, lv):
                    continue
                ct = contrast(per[n], per[ref], m)
                g = better_gap(m, ct)
                if g is None:
                    continue
                for kind in ("any", "deployable"):
                    if kind == "deployable" and not R.is_deployable(n):
                        continue
                    if best[kind] is None or g > best[kind]["gain"]:
                        best[kind] = {"rule": n, "gain": g, "contrast": ct}
            top = best["any"]["gain"] if best["any"] else None
            gates[c][m] = {"minimum": mn, "gate": GATE_FACTOR * mn, "best": best["any"], "best_deployable": best["deployable"],
                           "decision": "GO" if top is not None and top >= GATE_FACTOR * mn else "NO-GO"}
        dom = []
        for n in rule_names:
            if n == ref:
                continue
            gains = {m: better_gap(m, contrast(per[n], per[ref], m)) for m in metrics}
            if all(g is not None and g >= minimum(m, lv[ref][m]) for m, g in gains.items()):
                dom.append({"rule": n, "gains": gains, "deployable": R.is_deployable(n)})
        dominating[c] = sorted(dom, key=lambda x: -x["gains"]["E1"])
    info_value = {}
    pairs = [("lookup", "allowed"), ("tech", "lookup"), ("lookup_burn", "lookup"), ("allowed_sum", "allowed"),
             ("lookup_sum", "lookup"), ("allowed+low", "allowed"), ("lookup+low", "lookup"),
             ("lookup_sum+low", "lookup_sum"),
             ("lookup2", "lookup"), ("predicted", "lookup"), ("predicted", "lookup2"), ("tech", "predicted"),
             ("lookup2_sum", "lookup_sum"), ("predicted_sum", "lookup_sum"), ("predicted_sum", "lookup2_sum"),
             ("lookup2_burn", "lookup_burn"), ("predicted_burn", "lookup_burn"), ("predicted_burn", "lookup2_burn"),
             ("lookup2+low", "lookup+low"), ("predicted+low", "lookup+low"), ("predicted+low", "lookup2+low"),
             ("lookup2_sum+low", "lookup_sum+low"), ("predicted_sum+low", "lookup_sum+low"),
             ("predicted_sum+low", "lookup2_sum+low"), ("lookup2_burn+low", "lookup_burn+low"),
             ("predicted_burn+low", "lookup_burn+low"), ("predicted_burn+low", "lookup2_burn+low"),
             ("zone", "allowed"), ("tech", "allowed"), ("current", "allowed"), ("allowed_burn", "allowed"),
             ("current_burn", "current"), ("current_goal", "current"), ("current_goal_burn", "current_goal")]
    for coord in R.COORDINATION:
        for hi, lo in pairs:
            a, b = f"{coord}:{hi}", f"{coord}:{lo}"
            if a in per and b in per:
                info_value[f"{a} - {b}"] = {m: contrast(per[a], per[b], m) for m in metrics}
    for lvl in R.LEVELS:
        a, b = f"joint:{lvl}", f"independent:{lvl}"
        if a in per and b in per:
            info_value[f"{a} - {b}"] = {m: contrast(per[a], per[b], m) for m in metrics}
    return {"metrics": metrics, "levels": lv, "best_fixed": best_fixed, "best_deployable": best_deployable,
            "comparators": comparators, "gates": gates,
            "dominating": dominating, "information_value": info_value,
            "calibration": {n: cal[n].summary() for n in rule_names}, "goal_commands": goals,
            "learners": sorted(learners)}


# ── report ───────────────────────────────────────────────────────────────────────────────────────────────────────
def _f(x, d=3):
    return "-" if x is None else f"{x:.{d}f}"


def _ci(c, d=3):
    if c is None:
        return "-"
    lo, hi = c.get("low"), c.get("high")
    band = f" [{lo:.{d}f}, {hi:.{d}f}]" if lo is not None else ""
    return f"{c['mean']:+.{d}f}{band}"


def write_md(res, path):
    R = _R
    A = res["analysis"]
    lv, metrics = A["levels"], A["metrics"]
    L = [f"# EEMARL v3 {TITLE[res.get('stage', 1)]}: {res['dataset']} (goal: {res['goal']})", "",
         "**Development data only.** The select runs of folds " + ", ".join(res["folds"]) + " on the exact bundles the frozen "
         f"learner cells were scored on (seeds {res['seeds'][0]}-{res['seeds'][-1]}, {V.SCORE_BUNDLES} bundles each, uniform "
         "seed = seed + 5000). No evaluation run was read. Every run was already analysed in earlier studies.", "",
         "Privileged rules see the simulator's present (the command about to execute, its zone, exposure, goal flags). They "
         "are references for what a better-informed team could reach; they are not policies and not proven upper bounds.", "",
         f"best_fixed on these data: **{R.label(A['best_fixed'])}** (highest E1 of the five fixed responses). Best "
         f"deployable rule: **{R.label(A['best_deployable'])}** (highest E1 of every deployable rule; ties: P1, then cost).",
         ""]
    cols = metrics + ["exposed", "cost_per_bundle", "useful_high_share", "lure_engagements_per_bundle",
                      "dead_end_exposures_per_bundle"]
    L += ["## Levels (mean of the development-fold levels)", "",
          "| Rule | Deployable | " + " | ".join(cols) + " |", "|---|---|" + "---|" * len(cols)]
    for n in res["rules"]:
        L.append(f"| {R.label(n)} | {'yes' if R.is_deployable(n) else 'no'} | " + " | ".join(_f(lv[n].get(m)) for m in cols) + " |")
    for k in A["learners"]:
        L.append(f"| learner {k} | yes | " + " | ".join(_f(lv[k].get(m)) for m in cols) + " |")
    L += ["", "## Headroom against each comparator (paired by seed on identical bundles)", "",
          f"Gate (provisional, PLAN.md Stage 1): GO if the best rule's gain, with the frozen guard holding, is at least "
          f"{GATE_FACTOR:g} x the frozen minimum (E1 0.5, depth 0.5, P1 0.03, cost per engaged 5% of the comparator).", ""]
    for c in A["comparators"]:
        named = {"best_fixed": A["best_fixed"], "best_deployable": A["best_deployable"]}.get(c)
        L += [f"### against {c}" + (f" ({R.label(named)})" if named else ""), "",
              "| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |",
              "|---|---|---|---|---|---|---|---|"]
        ref = named or c
        for m in metrics:
            g = A["gates"][c][m]
            b, bd = g["best"], g["best_deployable"]
            L.append(f"| {m} | {_f(lv[ref][m])} | {_f(g['minimum'])} | {R.label(b['rule']) if b else '-'} | "
                     f"{_ci(b['contrast']) if b else '-'} | {R.label(bd['rule']) if bd else '-'} | {_ci(bd['contrast']) if bd else '-'} | "
                     f"**{g['decision']}** |")
        dom = A["dominating"][c]
        L += ["", f"Rules better than {c} on every metric by at least its minimum: " +
              (", ".join(f"{R.label(x['rule'])}{' (deployable)' if x['deployable'] else ''}" for x in dom[:8]) if dom else "**none**"), ""]
    L += ["## Value of information and of coordination (paired contrasts, mean of fold means)", "",
          "| Contrast | " + " | ".join(metrics) + " |", "|---|" + "---|" * len(metrics)]
    for k, v in A["information_value"].items():
        L.append(f"| {k} | " + " | ".join(_ci(v[m]) for m in metrics) + " |")
    L += ["", "## Burn posterior (deployable, shared decoy logs): calibration under each rule", "",
          "| Rule | Observations | Exposed share | Brier | Brier of the base rate | ECE |", "|---|---|---|---|---|---|"]
    for n in res["rules"]:
        c = A["calibration"][n]
        if c.get("n"):
            L.append(f"| {R.label(n)} | {c['n']} | {_f(c['positive_rate'])} | {_f(c['brier'], 4)} | {_f(c['brier_base_rate'], 4)} | {_f(c['ece'], 4)} |")
    if "P1" in metrics:
        L += ["", "## Goal commands of eligible attacks (in the target zone, as recorded)", "",
              "| Rule | " + " | ".join(GOAL_OUTCOMES) + " |", "|---|" + "---|" * len(GOAL_OUTCOMES)]
        for n in res["rules"]:
            g = A["goal_commands"][n]
            L.append(f"| {R.label(n)} | " + " | ".join(str(g[k]) for k in GOAL_OUTCOMES) + " |")
    if res.get("encoders"):
        L += ["", "Encoder v3 weights used (sha256 of the arrays): "
              + ", ".join(f"{f} `{h[:12]}`" for f, h in res["encoders"].items())]
    L += ["", "## Run", "", f"- code identity: `{res['code'][:16]}`", f"- jobs: {len(res['jobs'])}, seconds per job (median): "
          f"{sorted(j['seconds'] for j in res['jobs'])[len(res['jobs']) // 2]:.0f}", f"- written {res['written']}", ""]
    Path(path).write_text("\n".join(L), encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dataset", choices=V.DATASETS, required=True)
    ap.add_argument("--goal", default=None, help="CasinoLimit goal rule (v3_goal.RULES); default privesc")
    ap.add_argument("--folds", nargs="+", default=None)
    ap.add_argument("--seeds", nargs="+", type=int, default=list(V.LEARNER_SEEDS))
    ap.add_argument("--rules", nargs="+", default=None)
    ap.add_argument("--stage", type=lambda x: int(x) if x in ("1", "2") else x, choices=(1, 2, "audit"), default=1,
                    help="1: the Stage 1 rules (v3_rules.STAGE1_RULES); 2: the Stage 2 rules (STAGE2_RULES); "
                         "audit: v3_rules.audit_rules() with the own-log calibration (results/audit/)")
    ap.add_argument("--workers", type=int, default=max(1, min(6, (os.cpu_count() or 2) - 2)))
    ap.add_argument("--smoke", action="store_true", help="2 seeds, 24 bundles each, into a temporary folder")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    w = V.load(a.dataset, a.goal)
    _init(a.dataset, a.goal)
    folds = tuple(a.folds or w.dev_folds)
    bad = [f for f in folds if f not in w.dev_folds]
    if bad:
        raise SystemExit(f"Stage 1 scores the development folds only ({w.dev_folds}); refused: {bad}")
    rules = list(a.rules or {1: _R.STAGE1_RULES, 2: _R.STAGE2_RULES, "audit": _R.audit_rules()}[a.stage])
    for n in rules:
        if not _R.known(n):
            raise SystemExit(f"unknown rule {n}")
    if len(set(rules)) != len(rules):
        raise SystemExit("a rule is listed twice")
    seeds = a.seeds[:2] if a.smoke else a.seeds
    if a.smoke:
        V.SCORE_BUNDLES = 24
    folder = FOLDER[a.stage] + ("_smoke" if a.smoke else "")
    out = Path(a.out) if a.out else (V.RESULTS / folder / f"{w.dataset}_{w.goal}")
    out = (V.START / out).resolve() if not out.is_absolute() else out
    (out / "jobs").mkdir(parents=True, exist_ok=True)
    own = a.stage == "audit"
    jobs_in = [(f, int(s), rules, own) if own else (f, int(s), rules) for f in folds for s in seeds]
    t0, results = time.time(), []
    print(f"{w.dataset} goal {w.goal}: {len(jobs_in)} jobs x {len(rules)} rules, {a.workers} workers -> {out}", flush=True)
    if a.workers <= 1 or a.smoke:
        results = [_job(j) for j in jobs_in]
    else:
        with ProcessPoolExecutor(a.workers, initializer=_init, initargs=(a.dataset, a.goal)) as ex:
            for r in ex.map(_job, jobs_in):
                print(f"  {r['fold']} s{r['seed']}: {r['seconds']:.0f}s", flush=True)
                results.append(r)
    codes = {r["code"] for r in results}
    encoders = {}
    for r in results:
        for f, h in r.get("encoders", {}).items():
            if encoders.setdefault(f, h) != h:
                raise SystemExit(f"workers used different encoder weights for {f}")
    if codes != {V.code_identity()}:
        raise SystemExit("workers ran different code")
    for r in results:
        w.paths.write_json(out / "jobs" / f"{r['fold']}_s{r['seed']}.json", r)
    res = {"study": f"EEMARL v3 {TITLE[a.stage]}", "stage": a.stage, "encoders": encoders, "own_calibration": own,
           "version": V.VERSION, "dataset": w.dataset, "goal": w.goal,
           "folds": list(folds), "split": "select", "seeds": list(seeds), "bundles_per_seed": V.SCORE_BUNDLES,
           "rules": rules, "code": V.code_identity(), "written": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "seconds": time.time() - t0, "smoke": bool(a.smoke),
           "jobs": [{"fold": r["fold"], "seed": r["seed"], "seconds": r["seconds"], "bundle_keys_sha256": r["bundle_keys_sha256"]}
                    for r in results]}
    res["analysis"] = analyse(w.dataset, w.goal, results, folds, seeds, rules, a.smoke)
    w.paths.write_json(out / "HEADROOM.json", res)
    write_md(res, out / "HEADROOM.md")
    print(f"wrote {out / 'HEADROOM.md'} ({time.time() - t0:.0f}s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
