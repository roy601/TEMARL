# -*- coding: utf-8 -*-
"""Decision of the multi-front pilot from the held-out rows and the LOCKED criteria. Same files -> same bytes.

Differences are paired by (fold, seed): both arms saw the same training bundles, starts and evaluation draws.
Mean = average of the five fold means. The interval covers TRAINING RANDOMNESS on these five folds only: its
standard error is built from the seed variance inside each fold (Welch-Satterthwaite t). Folds share attack
families, so nothing here is evidence about unseen families; the sign of every fold mean is reported next to it."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy import stats

import mf_cell as CL
import mf_evaluate as EV
from mf_common import HERE, paths

CRITERIA = HERE / "CRITERIA.json"
TABLE = ("P1", "E1", "joint_protection", "reward_per_bundle", "cost_per_bundle", "exposed", "depth", "denial_rate",
         "useful_high_share", "lure_engagements_per_bundle", "handoffs_reserved_per_bundle",
         "redirects_engaged_per_bundle", "lure_chains_per_bundle", "dead_ends_per_bundle",
         "dead_end_exposures_per_bundle")
REPORTED = (("MAPPO", "IPPO"), ("MAPPO_TD", "IPPO_TD"), ("IPPO_CF", "IPPO"), ("IPPO_TD", "IPPO"), ("MAPPO_TD", "MAPPO"))


def paired(diffs):
    """diffs: {fold: [difference per seed]} -> mean of fold means, 95% interval over seeds, fold means."""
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


def load(root, design=None, arms=CL.ARM_NAMES, folds=CL.FOLDS, seeds=CL.SEEDS):
    out = {}
    for a, f, s in CL.plan(arms, folds, seeds):
        st = CL.heldout_status(a, f, s, root, design)
        if st != "complete":
            raise RuntimeError(f"{CL.name_of(a, f, s)}: held-out evaluation {st}; the summary needs every planned cell")
        out[a, f, s] = paths.read_json(CL.cell_dir(a, f, s, root, "heldout") / "eval.json")
    return out


def contrast(ev, x, y, metric, setting, folds, seeds):
    val = lambda a, f, s: EV.value(ev[a, f, s]["final"][setting], metric)
    pairs = {f: [(val(x, f, s), val(y, f, s)) for s in seeds] for f in folds}
    if any(None in p for ps in pairs.values() for p in ps):
        return None
    return paired({f: [a - b for a, b in ps] for f, ps in pairs.items()})


def holm(ps):
    """Holm-adjusted p-values, in the input order. A missing p (no variance estimate) counts as 1."""
    ps = [1.0 if p is None else p for p in ps]
    order, out, worst = np.argsort(ps, kind="stable"), [0.0] * len(ps), 0.0
    for k, i in enumerate(order):
        worst = max(worst, min(1.0, (len(ps) - k) * ps[i]))
        out[i] = worst
    return out


def decide(ev, crit, folds, seeds):
    """The locked rule: every endpoint of the main contrast on its own; the attribution family only where it passed."""
    p = crit["primary"]
    x, y = p["contrast"]
    level = lambda a, m: float(np.mean([np.mean([EV.value(ev[a, f, s]["final"][p["setting"]], m) for s in seeds]) for f in folds]))
    enough = lambda d, q: q < 0.05 and d["mean"] > 0
    same = lambda d: d["folds_positive"] >= p["min_folds_positive"]
    diffs = [contrast(ev, x, y, e["metric"], p["setting"], folds, seeds) for e in p["endpoints"]]
    unseen = [f for f in folds if f not in crit["seen_in_development"]["folds"]]
    out, text = {"contrast": [x, y], "endpoints": []}, []
    for e, d, q in zip(p["endpoints"], diffs, holm([d["p_two_sided"] for d in diffs])):
        g = e["guard"]
        loss = level(y, g["metric"]) - level(x, g["metric"])
        if g["relative"]:
            loss /= level(y, g["metric"])
        checks = {"difference_at_least_minimum": d["mean"] >= e["min_difference"], "holm_p_below_0.05": enough(d, q),
                  "folds_same_direction": same(d), "other_metric_kept": loss <= g["max_loss"]}
        passed = all(checks.values())
        cs = [contrast(ev, *a["contrast"], e["metric"], p["setting"], folds, seeds) for a in crit["attribution"]]
        family = [{**c, "contrast": a["contrast"], "about": a["about"], "p_holm": h,
                   "decision": "not decided (this endpoint failed)" if not passed else "PASS" if enough(c, h) and same(c) else "FAIL"}
                  for a, c, h in zip(crit["attribution"], cs, holm([c["p_two_sided"] for c in cs]))]
        out["endpoints"].append({**d, "metric": e["metric"], "p_holm": q, "guard_metric": g["metric"], "guard_loss": loss,
                                 "guard_relative": g["relative"], "checks": checks, "pass": passed, "attribution": family,
                                 "mean_folds_not_seen_in_development": float(np.mean([d["by_fold"][f] for f in unseen])) if unseen else None})
        ok = {a["about"]: a["decision"] == "PASS" for a in family}
        say = ["endpoint_fails"] if not passed else [
            "passes_with_critic" if ok["central critic"] else "passes_critic_not_shown",
            "beats_long_ippo" if ok["not only faster than IPPO"] else "long_ippo_not_beaten"]
        text += [crit["conclusions"][k].format(claim=e["claim"]) for k in say]
    out["conclusion"] = " ".join(text) if any(e["pass"] for e in out["endpoints"]) else crit["conclusions"]["nothing_passes"]
    return out


def compute(root=CL.RESULTS, design=None, arms=CL.ARM_NAMES, folds=CL.FOLDS, seeds=CL.SEEDS, criteria=None):
    root = Path(root)
    lock = root / "CRITERIA_LOCK.json"
    if criteria is None:
        criteria = paths.read_json(lock)["criteria"]
        if criteria != paths.read_json(CRITERIA):
            raise ValueError("CRITERIA.json differs from the copy locked at the first run")
    ev = load(root, design, arms, folds, seeds)
    out = {"pilot": CL.PILOT, "criteria": criteria, "cells": len(ev), "folds": list(folds), "seeds": list(seeds),
           "analysis_code_sha256": paths.sha_lf(HERE / "analysis.py"),
           "decision": decide(ev, criteria, folds, seeds) if set(arms) == set(CL.ARM_NAMES) else None, "settings": {}}
    pairs = [tuple(criteria["primary"]["contrast"])] + [tuple(a["contrast"]) for a in criteria["attribution"]] + list(REPORTED)
    for k in CL.SETTINGS:
        mean = lambda a, m: [np.mean(v) if None not in v else None for v in
                             ([EV.value(ev[a, f, s]["final"][k], m) for s in seeds] for f in folds)]
        tab = {a: {m: (None if None in (q := mean(a, m)) else float(np.mean(q))) for m in TABLE} for a in arms}
        con = {f"{x} - {y}": {m: contrast(ev, x, y, m, k, folds, seeds) for m in ("P1", "E1", "reward_per_bundle", "cost_per_bundle")}
               for x, y in pairs if x in arms and y in arms}
        out["settings"][k] = {"arms": tab, "contrasts": con}
    return json.loads(json.dumps(paths._clean(out)))


def markdown(s):
    f = lambda x, d=3: "-" if x is None else f"{x:.{d}f}"
    sign = lambda x, d: "-" if x is None else f"{x:+.{d}f}"
    g = lambda c, d=3: "-" if c is None else (f"{c['mean']:+.{d}f} [{f(c['low'], d)}, {f(c['high'], d)}], folds + "
                                             f"{c['folds_positive']}/{c['folds']}")
    L = [f"# {s['pilot']}: held-out summary", "",
         f"{s['cells']} cells ({len(s['folds'])} folds x {len(s['seeds'])} seeds). Exploratory: every run was already used in "
         "earlier studies of this project, the overlap of the three attacks is synthetic, and each fold tests new runs of "
         "attack families that were seen in training. Intervals cover training randomness only.", ""]
    d = s["decision"]
    if d:
        L += ["## Decision (criteria locked before the first cell)", "", f"Main contrast: **{d['contrast'][0]} - {d['contrast'][1]}**", ""]
        for e in d["endpoints"]:
            n = 3 if e["metric"] == "P1" else 2
            lost = f"{100 * e['guard_loss']:+.1f}%" if e["guard_relative"] else f"{e['guard_loss']:+.3f}"
            L += [f"### {e['metric']}: **{'PASS' if e['pass'] else 'FAIL'}**", "",
                  f"{g(e, n)}, Holm p {e['p_holm']:.4f}; loss of {e['guard_metric']} {lost}", "",
                  "By fold: " + ", ".join(f"{k} {v:+.{n}f}" for k, v in e["by_fold"].items())
                  + f". Mean over the folds not seen in the development check: {sign(e['mean_folds_not_seen_in_development'], n)}", ""]
            L += [f"- {'yes' if v else 'NO'}: {k.replace('_', ' ')}" for k, v in e["checks"].items()] + [""]
            L += [f"- {a['about']} ({a['contrast'][0]} - {a['contrast'][1]}): {g(a, n)}, Holm p {a['p_holm']:.4f}: {a['decision']}"
                  for a in e["attribution"]] + [""]
        L += [f"**Conclusion:** {d['conclusion']}", ""]
    for k, b in s["settings"].items():
        L += [f"## {k}", "", "| Arm | " + " | ".join(TABLE) + " |", "|---" * (len(TABLE) + 1) + "|"]
        L += [f"| {a} | " + " | ".join(f(r[m]) for m in TABLE) + " |" for a, r in b["arms"].items()]
        L += ["", "| Contrast | P1 | E1 | reward per bundle | cost per bundle |", "|---|---|---|---|---|"]
        L += [f"| {n} | " + " | ".join(g(c[m], 3 if m == "P1" else 2) for m in c) + " |" for n, c in b["contrasts"].items()] + [""]
    return "\n".join(L) + "\n"


def write(root=CL.RESULTS, **kw):
    s = compute(root, **kw)
    paths.write_json(Path(root) / "summary.json", s)
    (Path(root) / "SUMMARY.md").write_text(markdown(s), encoding="utf-8", newline="\n")
    return s


def reproduces(root=CL.RESULTS, **kw):
    p = Path(root) / "summary.json"
    if not p.exists():
        return "summary.json not written"
    if not CL.close(paths.read_json(p), compute(root, **kw)):
        return "summary.json differs from a recomputation"
    if (Path(root) / "SUMMARY.md").read_text(encoding="utf-8") != markdown(paths.read_json(p)):
        return "SUMMARY.md differs from summary.json"
    return None
