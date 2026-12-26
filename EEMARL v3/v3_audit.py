# -*- coding: utf-8 -*-
"""EEMARL v3 audit analysis (2026-12-26, DEVELOPMENT data). Reads results/audit/<world>/ (v3_headroom.py --stage audit)
and results/stage2/<world>/; runs no simulation. Writes results/audit/AUDIT.md and AUDIT.json.

The reviewer's missing checks of Stage 1 (Tushit Roy's review, 2026-12-26), on the same development bundles as Stage 2
(select runs of MF1/MF4 or CL1/CL4, seeds 10-19 x 240 bundles, paired by seed):

  1 factorial    independent -> joint changes three frozen parts at once (slot priority, the answer of a denied high
                 want, partner provision). All 8 combinations at five information levels: each part added alone to
                 independent, removed alone from joint, and its main effect (mean of its 4 on-off pairs)
  2 spending     the same rule at prices 0 ... 3 (score - price x cost) traces its spending curve. Matched spending:
                 joint's outcome interpolated (per seed, along its own curve) at the spending of the independent rule,
                 minus the independent rule; and the reverse where it lies inside the curve. Plus the Pareto frontier of
                 every deployable rule and the frozen learners on E1, P1, depth and cost per bundle: the SAME rule's
                 four outcomes, never the best of four different rules
  3 burn scope   the burn posterior from each honeypot's own decoy log against the shared decoy log (SIEM), with the
                 calibration of both posteriors
  4, 5           the leakage tests (test_v3.py, audit 4) and the result verifier (v3_verify.py, audit 5) report
                 separately; their status is quoted here from results/VERIFY.json

Every number here is a development-data number of rules already analysed in earlier studies; nothing here is an
independent evaluation. Intervals are paired by seed on fixed development folds (conditional on these attacks), not
over new attacks.

  python v3_audit.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

import v3_setup as V

HERE = V.HERE
RESULTS = HERE / "results"
WORLDS = {"camlds": "camlds_camlds", "cl_privesc": "casinolimit_privesc", "cl_none": "casinolimit_none"}
TITLE = {"camlds": "CAM-LDS", "cl_privesc": "CasinoLimit, goal privesc", "cl_none": "CasinoLimit, no goal"}
METRICS = ("E1", "P1", "depth", "cost_per_bundle", "cost_per_engaged")
BETTER = {"E1": 1, "P1": 1, "depth": 1, "cost_per_bundle": -1, "cost_per_engaged": -1}
PARETO = ("E1", "P1", "depth", "cost_per_bundle")
PARTS = {"slot": ("rotating", "priority"), "denied": ("ordinary", "cheap"), "partner": ("none", "provide")}


def _load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def per_rule(folder):
    """{rule: {fold: {seed: summary}}} and {rule: {fold: {seed: job record}}} from a run folder's jobs."""
    per, raw = {}, {}
    for p in sorted((folder / "jobs").glob("*.json")):
        j = _load(p)
        for n, r in j["rules"].items():
            per.setdefault(n, {}).setdefault(j["fold"], {})[j["seed"]] = r["summary"]
            raw.setdefault(n, {}).setdefault(j["fold"], {})[j["seed"]] = r
    return per, raw


def val(s, m):
    x = s.get(m)
    return x["value"] if isinstance(x, dict) else x


def diffs(per, a, b, m):
    out = {}
    for f in per[a]:
        d = [val(per[a][f][s], m) - val(per[b][f][s], m) for s in sorted(per[a][f])
             if val(per[a][f][s], m) is not None and val(per[b][f][s], m) is not None]
        if d:
            out[f] = d
    return out


def contrast(per, a, b, metrics, HR):
    return {m: (HR.paired(diffs(per, a, b, m)) if diffs(per, a, b, m) else None) for m in metrics}


def mean_of(per_d, HR):
    """{fold: [x per seed]} -> paired summary (mean of fold means, interval)."""
    return HR.paired(per_d) if per_d else None


# ── 1 factorial ─────────────────────────────────────────────────────────────────────────────────────────────────
def coord(R, slot, denied, partner):
    return R.coordination_name((slot, denied, partner))


def factorial(per, R, HR, metrics):
    out = {}
    for lv in R.AUDIT_FACTORIAL_LEVELS:
        cells = {}
        for slot in PARTS["slot"]:
            for denied in PARTS["denied"]:
                for partner in PARTS["partner"]:
                    n = f"{coord(R, slot, denied, partner)}:{lv}"
                    cells[f"{slot}.{denied}.{partner}"] = {m: HR.level(per[n], m) for m in metrics}
        ind, jnt = f"independent:{lv}", f"joint:{lv}"
        add, rem, main = {}, {}, {}
        for part, (off, on) in PARTS.items():
            base = dict(slot="rotating", denied="ordinary", partner="none")
            a = f"{coord(R, **dict(base, **{part: on}))}:{lv}"
            add[part] = contrast(per, a, ind, metrics, HR)
            full = dict(slot="priority", denied="cheap", partner="provide")
            r_ = f"{coord(R, **dict(full, **{part: off}))}:{lv}"
            rem[part] = contrast(per, jnt, r_, metrics, HR)
            others = [k for k in PARTS if k != part]
            main[part] = {}
            for m in metrics:
                acc = {}
                for o1 in PARTS[others[0]]:
                    for o2 in PARTS[others[1]]:
                        kw = {others[0]: o1, others[1]: o2}
                        hi = f"{coord(R, **dict(kw, **{part: on}))}:{lv}"
                        lo = f"{coord(R, **dict(kw, **{part: off}))}:{lv}"
                        for f, d in diffs(per, hi, lo, m).items():
                            acc.setdefault(f, []).append(np.asarray(d))
                main[part][m] = mean_of({f: list(np.mean(v, axis=0)) for f, v in acc.items()}, HR)
        out[lv] = {"cells": cells, "added_to_independent": add, "removed_from_joint": rem, "main_effect": main,
                   "joint_minus_independent": contrast(per, jnt, ind, metrics, HR)}
    return out


# ── 2 spending ──────────────────────────────────────────────────────────────────────────────────────────────────
def curve_names(R, c, lv, st):
    """(price, rule name) of one spending curve, the rule itself (price 0) first, then by price (subsidies < 0)."""
    return [(0.0, f"{c}:{lv}{st}")] + sorted((p, f"{c}:{lv}@{p:g}{st}") for p in R.AUDIT_PRICES + R.AUDIT_SUBSIDIES)


def at_budget(per, names, f, s, budget, m):
    """Metric m of a price curve, interpolated (linear in spending) at `budget` for seed s of fold f; None outside."""
    pts = sorted((val(per[n][f][s], "cost_per_bundle"), val(per[n][f][s], m)) for _, n in names)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    if None in ys or budget < xs[0] - 1e-12 or budget > xs[-1] + 1e-12:
        return None
    return float(np.interp(budget, xs, ys))


def spending(per, R, HR, metrics):
    out = {}
    for lv, st in R.AUDIT_PRICE_RULES:
        key = f"{lv}{st}"
        ci, cj = curve_names(R, "independent", lv, st), curve_names(R, "joint", lv, st)
        curves = {c: [{"price": p, **{m: HR.level(per[n], m) for m in metrics}} for p, n in sorted(names)]
                  for c, names in (("independent", ci), ("joint", cj))}
        matched = {}
        for label, own, other in (("joint at the independent rule's spending", ci[0][1], cj),
                                  ("independent at the joint rule's spending", cj[0][1], ci)):
            res, cover = {}, [0, 0]
            for m in metrics:
                if m == "cost_per_bundle":
                    continue
                d = {}
                for f in per[own]:
                    for s in sorted(per[own][f]):
                        b = val(per[own][f][s], "cost_per_bundle")
                        y = at_budget(per, other, f, s, b, m)
                        x = val(per[own][f][s], m)
                        if m == "E1":
                            cover[1] += 1
                            cover[0] += y is not None
                        if y is not None and x is not None:
                            sign = 1 if label.startswith("joint") else -1     # always joint minus independent
                            d.setdefault(f, []).append(sign * (y - x))
                res[m] = mean_of(d, HR) if d else None
            matched[label] = {"joint_minus_independent": res, "seeds_inside_curve": cover[0], "seeds": cover[1]}
        out[key] = {"curves": curves, "matched": matched}
    return out


def dominates(a, b, has_p1):
    ms = [m for m in PARETO if has_p1 or m != "P1"]
    ge = all(BETTER[m] * (a[m] - b[m]) >= -1e-12 for m in ms)
    gt = any(BETTER[m] * (a[m] - b[m]) > 1e-12 for m in ms)
    return ge and gt


def pareto(levels, deployable, learners, has_p1):
    """Non-dominated set among the deployable rules and the learners (levels only: descriptive)."""
    cand = {n: v for n, v in levels.items() if (n in deployable or n in learners)
            and all(v.get(m) is not None for m in PARETO if has_p1 or m != "P1")}
    front = sorted([n for n in cand if not any(dominates(cand[o], cand[n], has_p1) for o in cand if o != n)],
                   key=lambda n: -cand[n]["E1"])
    beaten = {}
    for ref in learners + ["best_fixed"]:
        r = levels.get(ref)
        if r is None:
            continue
        beaten[ref] = sorted([n for n in cand if n in deployable and dominates(cand[n], r, has_p1)],
                             key=lambda n: -cand[n]["E1"])
    return {"frontier": front, "dominating": beaten}


# ── 3 burn scope ────────────────────────────────────────────────────────────────────────────────────────────────
def burn(per, raw, R, HR, metrics):
    from v3_knowledge import Calibration
    out = {}
    for c in R.COORDINATION:
        for lv, st in R.AUDIT_BURN:
            a, b = f"{c}:{lv}_own{st}", f"{c}:{lv}{st}"
            out[f"{c}:{lv}{st}"] = contrast(per, a, b, metrics, HR)
    cal = {}
    ref = "independent:predicted_burn_own"
    for kind, field in (("shared", "calibration"), ("own", "calibration_own"), ("shared_in_view", "calibration_view"),
                        ("own_in_view", "calibration_own_view")):
        C = Calibration()
        if not all(field in r for f in raw[ref] for r in raw[ref][f].values()):
            cal[kind] = {"n": 0}
            continue
        for f in raw[ref]:
            for s, r in raw[ref][f].items():
                bn, sp, sy, sq, cnt, pos = r[field]
                C.n += np.asarray(bn)
                C.sp += np.asarray(sp)
                C.sy += np.asarray(sy)
                C.sq += sq
                C.count += cnt
                C.pos += pos
        sm = C.summary()
        cal[kind] = {k: sm[k] for k in ("n", "positive_rate", "brier", "brier_base_rate", "ece")} if sm.get("n") else sm
    return {"contrasts": out, "calibration_under": ref, "calibration": cal}


# ── regression with Stage 2 ─────────────────────────────────────────────────────────────────────────────────────
def regression(raw_a, raw_s):
    same = total = 0
    bad = []
    for n in sorted(set(raw_a) & set(raw_s)):
        for f in raw_a[n]:
            for s, r in raw_a[n][f].items():
                o = raw_s[n].get(f, {}).get(s)
                if o is None:
                    continue
                total += 1
                if all(r[k] == o[k] for k in ("summary", "calibration", "goal_commands")):
                    same += 1
                elif len(bad) < 10:
                    bad.append(f"{n} {f} s{s}")
    return {"rules": sorted(set(raw_a) & set(raw_s)), "pairs": total, "identical": same, "different": bad}


# ── report ──────────────────────────────────────────────────────────────────────────────────────────────────────
def _f(x, d=3):
    return "-" if x is None else f"{x:.{d}f}"


def _ci(c, d=2):
    if c is None:
        return "-"
    if c.get("low") is None:
        return f"{c['mean']:+.{d}f}"
    return f"{c['mean']:+.{d}f} [{c['low']:+.{d}f}, {c['high']:+.{d}f}]"


def write_md(out, path):
    L = ["# EEMARL v3 audit (development data, 2026-12-26)", "",
         "The four checks a reviewer found missing after Stage 1, plus the result verifier. **Development data only**: the "
         "select runs of the development folds on the Stage 2 bundles (seeds 10–19 × 240 bundles, paired by seed). Every "
         "attack here was already analysed in earlier studies; intervals are conditional on these attacks, not over new "
         "attacks. Rules are heuristics, not learned policies; privileged rules are references, not bounds.", "",
         "Joint coordination needs every honeypot's intention before acting (a centralised reference, or what "
         "announce-then-act could reach); the independent rule is each honeypot's own proposal plus the simulator's "
         "budget (checked tick by tick, test_v3.py).", ""]
    ver = out.get("verify")
    L += ["## Checks 4 and 5", "",
          f"- Leakage tests (test_v3.py, audit 4): {out['tests']}",
          "- Result verifier (v3_verify.py, audit 5): " + (
              "not run yet" if not ver else
              f"**{'PASS' if ver['passed'] else 'FAIL'}** — {len(ver['folders'])} run folders, fast checks only (no "
              f"replay; {ver['written']}; results/VERIFY.md)" if not ver.get("replay") else
              f"**{'PASS' if ver['passed'] else 'FAIL'}** — {len(ver['folders'])} run folders, "
              f"{sum(r.get('replay', {}).get('rules', 0) for r in ver['folders'].values())} rule results replayed, "
              f"{sum(r.get('replay', {}).get('identical', 0) for r in ver['folders'].values())} identical "
              f"({ver['written']}; results/VERIFY.md)"), ""]
    for wk, W in out["worlds"].items():
        mets = W["metrics"]
        L += [f"## {TITLE[wk]}", "",
              f"Regression: {W['regression']['identical']}/{W['regression']['pairs']} (rule, fold, seed) results of the "
              f"audit run are identical to the Stage 2 run ({len(W['regression']['rules'])} shared rules).", "",
              "### 1. Coordination factorial", "",
              "Levels of the 8 combinations (slot.denied.partner; rotating.ordinary.none = independent, "
              "priority.cheap.provide = joint):", "",
              "| Level | Combination | " + " | ".join(mets) + " |", "|---|---|" + "---|" * len(mets)]
        for lv, F in W["factorial"].items():
            for k, v in F["cells"].items():
                L.append(f"| {lv} | {k} | " + " | ".join(_f(v[m]) for m in mets) + " |")
        L += ["", "Effect of each part (paired by seed; E1 / P1 / depth / cost per bundle):", "",
              "| Level | Part | Added to independent | Removed from joint (joint − without) | Main effect (mean of 4 pairs) |",
              "|---|---|---|---|---|"]
        show = [m for m in ("E1", "P1", "depth", "cost_per_bundle") if m in mets]
        for lv, F in W["factorial"].items():
            for part in PARTS:
                cell = lambda c: " / ".join(_ci(c[m]) if c and c.get(m) else "-" for m in show)
                L.append(f"| {lv} | {part} | {cell(F['added_to_independent'][part])} | "
                         f"{cell(F['removed_from_joint'][part])} | {cell(F['main_effect'][part])} |")
            L.append(f"| {lv} | **all three** (joint − independent) | {cell(F['joint_minus_independent'])} | | |")
        L += ["", "### 2. Matched spending", "",
              "Spending curves (price 0 = the rule itself; each price makes a high response worth price × 0.4 less "
              "against a cheap one; a negative price is a subsidy, so the rule spends more; partner provision is not "
              "priced):", "",
              "| Rule | Coordination | Price | " + " | ".join(mets) + " |", "|---|---|---|" + "---|" * len(mets)]
        for key, S in W["spending"].items():
            for c, pts in S["curves"].items():
                for p in pts:
                    L.append(f"| {key} | {c} | {p['price']:g} | " + " | ".join(_f(p[m]) for m in mets) + " |")
        L += ["", "Joint − independent at matched spending (per seed, interpolated along the other rule's curve; only "
              "seeds whose spending lies inside that curve; raw differences, so for cost per engaged lower is better):", "",
              "| Rule | Comparison | Seeds inside | " + " | ".join(m for m in mets if m != "cost_per_bundle") + " |",
              "|---|---|---|" + "---|" * (len(mets) - 1)]
        for key, S in W["spending"].items():
            for label, M in S["matched"].items():
                L.append(f"| {key} | {label} | {M['seeds_inside_curve']}/{M['seeds']} | " +
                         " | ".join(_ci(M["joint_minus_independent"].get(m)) for m in mets if m != "cost_per_bundle") + " |")
        P = W["pareto"]
        L += ["", "Pareto frontier of the deployable rules and the frozen learners on " +
              ", ".join(m for m in PARETO if W["has_p1"] or m != "P1") +
              " (cost per bundle lower is better; levels, descriptive):", "",
              "| Rule | " + " | ".join(m for m in PARETO if W["has_p1"] or m != "P1") + " |",
              "|---|" + "---|" * (len(PARETO) - (0 if W["has_p1"] else 1))]
        for n in P["frontier"]:
            v = W["levels"][n]
            L.append(f"| {n} | " + " | ".join(_f(v[m]) for m in PARETO if W["has_p1"] or m != "P1") + " |")
        L += [""]
        for ref, ns in P["dominating"].items():
            L.append(f"- deployable rules better than **{ref}** on every metric at once: "
                     + (", ".join(ns[:8]) + (f" (+{len(ns) - 8} more)" if len(ns) > 8 else "") if ns else "**none**"))
        B = W["burn"]
        L += ["", "### 3. Burn posterior: own decoy log − shared decoy log", "",
              "| Rule | " + " | ".join(show) + " |", "|---|" + "---|" * len(show)]
        for k, c in B["contrasts"].items():
            L.append(f"| {k} | " + " | ".join(_ci(c.get(m)) for m in show) + " |")
        L += ["", f"Calibration under {B['calibration_under']}. 'All logged': every active attack the posterior has "
              "logged, per tick (own log: every honeypot that logged it, also long after it left). 'In view': only the "
              "decision-relevant pairs, once per (honeypot, attack) with the attack in that honeypot's view at decision "
              "time; this is the comparison of the two logs.", "",
              "| Posterior | Pairs | Observations | Exposed share | Brier | Brier of the base rate | ECE |",
              "|---|---|---|---|---|---|---|"]
        for kind, lab, pairs in (("shared", "shared log", "all logged"), ("own", "own log (per honeypot)", "all logged"),
                                 ("shared_in_view", "shared log", "in view"),
                                 ("own_in_view", "own log (per honeypot)", "in view")):
            c = B["calibration"].get(kind, {"n": 0})
            if not c.get("n"):
                continue
            L.append(f"| {lab} | {pairs} | {c.get('n')} | {_f(c.get('positive_rate'))} | {_f(c.get('brier'), 4)} | "
                     f"{_f(c.get('brier_base_rate'), 4)} | {_f(c.get('ece'), 4)} |")
        L.append("")
    L += ["## Run", "", f"- written {out['written']}; audit runs' code identity: "
          + ", ".join(f"{k} `{v[:12]}`" for k, v in out["codes"].items()), ""]
    Path(path).write_text("\n".join(L), encoding="utf-8")


def main():
    V.load("camlds")                                  # v3_rules needs a world; only its name functions are used here
    import v3_headroom as HR
    import v3_rules as R
    out = {"study": "EEMARL v3 audit (development data)", "written": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "worlds": {}, "codes": {}}
    for wk, folder in WORLDS.items():
        a_dir, s_dir = RESULTS / "audit" / folder, RESULTS / "stage2" / folder
        if not (a_dir / "HEADROOM.json").exists():
            print(f"{wk}: no audit run yet ({a_dir})")
            continue
        res, sres = _load(a_dir / "HEADROOM.json"), _load(s_dir / "HEADROOM.json")
        per, raw = per_rule(a_dir)
        sper, sraw = per_rule(s_dir)
        has_p1 = "P1" in res["analysis"]["metrics"]
        mets = [m for m in METRICS if has_p1 or m != "P1"]
        levels = {n: {m: HR.level(per[n], m) for m in METRICS} for n in per}
        for n, v in sres["analysis"]["levels"].items():
            levels.setdefault(n, v)
        learners = sorted(set(res["analysis"]["learners"]) | set(sres["analysis"]["learners"]))
        for k in learners:
            levels[k] = (res if k in res["analysis"]["levels"] else sres)["analysis"]["levels"][k]
        bf = res["analysis"]["best_fixed"]
        levels["best_fixed"] = levels[bf]
        deployable = {n for n in levels if n not in learners and n != "best_fixed" and R.known(n) and R.is_deployable(n)}
        W = {"metrics": mets, "has_p1": has_p1, "best_fixed": bf, "learners": learners,
             "regression": regression(raw, sraw),
             "factorial": factorial(per, R, HR, mets),
             "spending": spending(per, R, HR, mets),
             "pareto": pareto(levels, deployable, learners, has_p1),
             "burn": burn(per, raw, R, HR, mets),
             "levels": {n: levels[n] for n in sorted(levels)}}
        out["worlds"][wk] = W
        out["codes"][wk] = res["code"]
        print(f"{wk}: {len(per)} audit rules, regression {W['regression']['identical']}/{W['regression']['pairs']}")
    vp, tp = RESULTS / "VERIFY.json", RESULTS / "SELFTEST.json"
    out["verify"] = _load(vp) if vp.exists() else None
    st = _load(tp) if tp.exists() else None
    audit_tests = sorted({n for g in (st or {}).get("groups", {}).values() if g for n in g["tests"]
                          if n in ("test_deployable_rules_ignore_future_commands_zones_and_draws",
                                   "test_independent_rules_are_local_proposals_under_the_budget",
                                   "test_own_burn_posterior_reads_only_its_own_zone", "test_audit_rule_names")})
    out["tests"] = ("not run yet (python test_v3.py)" if st is None else
                    f"**{'PASS' if st['passed'] else 'FAIL'}** — {st['checks'] - st['failed']}/{st['checks']} checks in "
                    f"{len(st['groups'])} worlds ({st['written']}), with the audit checks {', '.join(audit_tests)}")
    (RESULTS / "audit").mkdir(parents=True, exist_ok=True)
    (RESULTS / "audit" / "AUDIT.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    write_md(out, RESULTS / "audit" / "AUDIT.md")
    print("wrote", RESULTS / "audit" / "AUDIT.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
