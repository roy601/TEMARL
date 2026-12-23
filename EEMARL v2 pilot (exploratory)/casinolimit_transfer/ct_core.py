# -*- coding: utf-8 -*-
"""Training cells, held-out evaluation, references and the decision rule of the CasinoLimit transfer.

The numbers come from the frozen code, unchanged: training cells are the tuning study's `ts_cell.run_cell`; held-out
evaluation and references are the confirmation stage's `cf_core.evaluate_cell` / `reference_cell` (480 primary bundles,
240 in each of one_high_slot, no_dead_end_risk, staggered_starts; ordinary, random, each fixed class, best fixed chosen
on 240 fresh select bundles); paired differences and Holm are multifront's `analysis.paired` / `holm`. New here:

  design     the tuning study's production design + {"casinolimit": code identity}: a cell made by other CasinoLimit
             code is "invalid: another design". The encoders live in the tuning study's encoder folder under fold
             names CL1-CL5 (ts_cell resolves only that symbolic folder on every computer; it also enforces the full
             protocol 1.2 update cap there).
  plan       the three arms at their CAM-LDS-tuned configurations only (results/tuning/TUNED.json), 5 folds x seeds
             10-19 = 150 cells; no C00 duplicates, no tuning on CasinoLimit.
  markers    ct_code.json in every evaluation folder (the frozen evaluation code does not know this wiring).
  decide     CRITERIA_CL.json: E1, depth and cost per engaged command (P1 does not exist: no goal is recorded).

Every evaluation refuses to run before results/HELDOUT_OPENED.json exists (cltransfer.py open).
"""
from __future__ import annotations

import ct_setup as CS  # first: the CasinoLimit wiring

import json  # noqa: E402
from pathlib import Path  # noqa: E402

CF, TC, TT, TEV, MC, X, paths = CS.CF, CS.TC, CS.TT, CS.TEV, CS.MC, CS.X, CS.paths
MAN = CF.MAN
HERE = CS.HERE
ROOT = HERE / "results"
OPENED = CF.OPENED                                          # HELDOUT_OPENED.json
CRITERIA_PATH = HERE / "CRITERIA_CL.json"
CRITERIA = json.loads(CRITERIA_PATH.read_text(encoding="utf-8"))
FOLDS = tuple(CS.ct_folds.FOLDS)
SEEDS = tuple(range(10, 20))
DECISIVE = tuple(CRITERIA["primary"]["decisive_folds"])
TUNED = dict(CRITERIA["arms_and_configs"])
PRIMARY, SETTINGS, BUNDLES = CF.PRIMARY, CF.SETTINGS, CF.BUNDLES
CLASSES, REFERENCES = CF.CLASSES, CF.REFERENCES
LABEL = ("CasinoLimit transfer: first EEMARL v2 run on these attackers; they were analysed before "
         "(CL 1.0 prediction, CL-D1.0 single-attack deception)")
TUNED_JSON = CS.TSDIR / "results" / "tuning" / "TUNED.json"
MARKER = "ct_code.json"
TABLE = ("E1", "depth", "cost_per_engaged", "exposed", "cost_per_bundle", "denial_rate", "same_zone_tick_share",
         "multi_stream_tick_share")
CONTRAST_METRICS = ("E1", "depth", "cost_per_engaged", "exposed")
if (set(TUNED) != set(TT.ARM_NAMES) or tuple(CRITERIA["folds"]) != FOLDS or CRITERIA["seeds"] != "10-19"
        or not set(DECISIVE) <= set(FOLDS) or set(CRITERIA["evaluation"]) != set(SETTINGS)
        or any(CRITERIA["evaluation"][k] != BUNDLES[k] for k in SETTINGS)
        or any(e["metric"] == "P1" or (e["guard"] or {}).get("metric") == "P1" for e in CRITERIA["primary"]["endpoints"])):
    raise RuntimeError("CRITERIA_CL.json does not describe this study")


def code_sha():
    return CS.code_identity()


def tuned_from_file():
    """The CAM-LDS tuning result (stages A+B) must name exactly the configurations this study uses."""
    t = paths.read_json(TUNED_JSON)["tuned_config"]
    if t != TUNED:
        raise RuntimeError(f"results/tuning/TUNED.json says {t}; CRITERIA_CL.json uses {TUNED}")
    return dict(t)


# ── design and plan ─────────────────────────────────────────────────────────────────────────────────────────
def design_of(d=None):
    return TC.design_of(dict({"casinolimit": {"version": CS.VERSION, "code": code_sha()}}, **(d or {})))


def plan(folds=FOLDS, seeds=SEEDS):
    """Seed-major (an interrupted run leaves complete seeds), the slow counterfactual arms first in each seed."""
    slow = lambda a: TT.ARMS[a].credit != "cf"
    return [(a, TUNED[a], f, s) for s in seeds for f in folds for a in sorted(TT.ARM_NAMES, key=slow)]


def pairs(folds=FOLDS, seeds=SEEDS):
    return [(f, s) for s in seeds for f in folds]


def _marker_ok(dest):
    try:
        return paths.read_json(Path(dest) / MARKER)["code"] == code_sha()
    except (OSError, ValueError, KeyError):
        return False


def _write_marker(dest):
    paths.write_json(Path(dest) / MARKER, {"code": code_sha(), "version": CS.VERSION})


# ── training ────────────────────────────────────────────────────────────────────────────────────────────────
def train_cell(arm, config, fold, seed, device="cpu", root=ROOT, design=None, heartbeat=None, stop_after_update=None):
    """ts_cell.run_cell; a resume state written by other CasinoLimit code is dropped first."""
    d = design_of(design)
    res = TC.cell_dir(arm, config, fold, seed, root) / "resume"
    if (res / "state.pkl").exists() and not _marker_ok(res):
        (res / "state.pkl").unlink()
    res.mkdir(parents=True, exist_ok=True)
    _write_marker(res)
    return TC.run_cell(arm, config, fold, seed, device, root, d, stop_after_update, heartbeat, stage="casinolimit")


def train_status(arm, config, fold, seed, root=ROOT, design=None, require_actor=False, stack=None, encoder_here=True):
    return TC.cell_status(arm, config, fold, seed, root, design_of(design), require_actor, stack, encoder_here)


# ── held-out evaluation and references (cf_core's, unchanged) ───────────────────────────────────────────────
def evaluate_cell(arm, config, fold, seed, device="cpu", root=ROOT, design=None, heartbeat=None, n=None):
    out = CF.evaluate_cell(arm, config, fold, seed, device, root, design_of(design), heartbeat, n)
    _write_marker(CF.eval_dir(arm, fold, seed, root, config))
    return out


def reference_cell(fold, seed, device="cpu", root=ROOT, design=None, heartbeat=None, n=None):
    out = CF.reference_cell(fold, seed, device, root, design_of(design), heartbeat, n)
    _write_marker(CF.eval_dir("references", fold, seed, root))
    return out


def eval_status(arm, config, fold, seed, root=ROOT, design=None, n=None, encoder_here=True):
    st = CF.eval_status(arm, config, fold, seed, root, design_of(design), n, encoder_here)
    if st == "complete" and not _marker_ok(CF.eval_dir(arm, fold, seed, root, config)):
        return "invalid: evaluated by other CasinoLimit code"
    return st


def reference_status(fold, seed, root=ROOT, n=None):
    st = CF.reference_status(fold, seed, root, n)
    if st == "complete" and not _marker_ok(CF.eval_dir("references", fold, seed, root)):
        return "invalid: evaluated by other CasinoLimit code"
    return st


def load(root=ROOT, folds=FOLDS, seeds=SEEDS, n=None, encoder_here=True, design=None):
    """{(arm, config, fold, seed): final}, {(fold, seed): references}, [problems]."""
    ev, ref, bad = {}, {}, []
    for a, c, f, s in plan(folds, seeds):
        st = eval_status(a, c, f, s, root, design, n, encoder_here)
        if st != "complete":
            bad.append(f"{a}/{c}/{f}/s{s}: {st}")
            continue
        ev[a, c, f, s] = paths.read_json(CF.eval_dir(a, f, s, root, c) / "eval.json")["final"]
    for f, s in pairs(folds, seeds):
        st = reference_status(f, s, root, n)
        if st != "complete":
            bad.append(f"references/{f}/s{s}: {st}")
            continue
        ref[f, s] = paths.read_json(CF.eval_dir("references", f, s, root) / "eval.json")
    return ev, ref, bad


# ── the decision (CRITERIA_CL.json) ─────────────────────────────────────────────────────────────────────────
def _level(ev, a, m, folds, seeds, setting=PRIMARY):
    return CF.strict_level(ev, a, m, setting, folds, seeds)


def _guard(ev, x, y, g, folds, seeds):
    """Loss of the guard metric of x against y (positive = x worse; guard metrics are 'higher is better'). None: no
    guard."""
    if g is None:
        return None
    ly = _level(ev, y, g["metric"], folds, seeds)
    loss = ly - _level(ev, x, g["metric"], folds, seeds)
    return loss / ly if g["relative"] else loss


def decide(ev, crit=CRITERIA, folds=DECISIVE, seeds=SEEDS):
    p, need_folds = crit["primary"], int(crit["primary"]["min_folds_right_sign"])
    x, y = ((a, TUNED[a]) for a in p["contrast"])
    out = {"contrast": [list(x), list(y)], "folds": list(folds), "min_folds_right_sign": need_folds, "endpoints": []}
    diffs = [CF.contrast(ev, x, y, e["metric"], PRIMARY, folds, seeds) for e in p["endpoints"]]
    if None in diffs:
        raise RuntimeError("an endpoint is undefined in a decisive cell; the rule cannot be applied")
    qs = MAN.holm([d["p_two_sided"] for d in diffs])
    text = []
    for e, d, q in zip(p["endpoints"], diffs, qs):
        sg, g = (1.0 if e["better"] == "higher" else -1.0), e["guard"]
        base = _level(ev, y, e["metric"], folds, seeds)
        need = e["min_difference"] * (abs(base) if e["relative"] else 1.0)
        right = sum(sg * v > 0 for v in d["by_fold"].values())
        loss = _guard(ev, x, y, g, folds, seeds)
        checks = {"difference_reaches_minimum": sg * d["mean"] >= need,
                  "holm_p_below_0.05_right_sign": q < 0.05 and sg * d["mean"] > 0,
                  "enough_folds_right_sign": right >= need_folds,
                  "guard_holds": True if g is None else loss <= g["max_loss"]}
        passed = all(checks.values())
        cs = [((ax, TUNED[ax]), (ay, TUNED[ay])) for ax, ay in (a["contrast"] for a in crit["attribution"])]
        cd = [CF.contrast(ev, cx, cy, e["metric"], PRIMARY, folds, seeds) for cx, cy in cs]
        if None in cd:
            raise RuntimeError("an attribution contrast is undefined in a decisive cell")
        fam = []
        for a, (cx, cy), c, h in zip(crit["attribution"], cs, cd, MAN.holm([c["p_two_sided"] for c in cd])):
            gl = _guard(ev, cx, cy, g, folds, seeds)
            ok = (h < 0.05 and sg * c["mean"] > 0 and sum(sg * v > 0 for v in c["by_fold"].values()) >= need_folds
                  and (g is None or gl <= g["max_loss"]))
            fam.append({**c, "about": a["about"], "contrast": [list(cx), list(cy)], "p_holm": h, "guard_loss": gl,
                        "decision": ("PASS" if ok else "FAIL") if passed else "not decided (this endpoint failed)"})
        out["endpoints"].append({**d, "metric": e["metric"], "better": e["better"], "minimum": need,
                                 "relative_minimum": e["relative"], "strict_IPPO_level": base, "p_holm": q,
                                 "guard_metric": g["metric"] if g else None, "guard_loss": loss,
                                 "guard_relative": g["relative"] if g else None,
                                 "guard_max_loss": g["max_loss"] if g else None, "folds_right_sign": right,
                                 "checks": checks, "pass": passed, "attribution": fam})
        if passed:
            critic = next(a for a in fam if a["about"] == "central critic")["decision"] == "PASS"
            text.append(crit["conclusions"]["passes_with_critic" if critic else "passes_critic_not_shown"]
                        .format(claim=e["claim"]))
        else:
            text.append(crit["conclusions"]["endpoint_fails"].format(claim=e["claim"]))
    out["conclusion"] = " ".join(text) if any(e["pass"] for e in out["endpoints"]) \
        else crit["conclusions"]["nothing_passes"]
    return out


def describe(ev, ref, folds=FOLDS, seeds=SEEDS):
    """Decides nothing: every setting, all five folds, the references."""
    p = CRITERIA["primary"]["contrast"]
    att = [a["contrast"] for a in CRITERIA["attribution"]]
    out = {}
    for k in SETTINGS:
        arms = {f"{a} {TUNED[a]}": {m: CF.level(ev, (a, TUNED[a]), m, k, folds, seeds) for m in TABLE}
                for a in TT.ARM_NAMES}
        by_fold = {f"{a} {TUNED[a]}": {f: {m: CF.level(ev, (a, TUNED[a]), m, k, (f,), seeds) for m in CONTRAST_METRICS}
                                       for f in folds} for a in TT.ARM_NAMES}
        con = {f"{xa} - {ya}": {m: CF.contrast(ev, (xa, TUNED[xa]), (ya, TUNED[ya]), m, k, folds, seeds)
                                for m in CONTRAST_METRICS} for xa, ya in [p] + att}
        rl = lambda pick, m: CF.avg(CF.avg(CF.metric(ref[f, s]["final"][pick(f, s)][k], m) for s in seeds)
                                    for f in folds)
        refs = {name: {m: rl(lambda f, s, nm=name: nm, m) for m in TABLE} for name in REFERENCES}
        refs["best_fixed"] = {m: rl(lambda f, s: "fixed_" + ref[f, s]["best_fixed"], m) for m in TABLE}
        out[k] = {"arms": arms, "by_fold": by_fold, "contrasts": con, "references": refs}
    out["best_fixed_chosen"] = {f"{f}/s{s}": ref[f, s]["best_fixed"] for f, s in pairs(folds, seeds)}
    return out


def compute(root=ROOT, folds=FOLDS, seeds=SEEDS, n=None, encoder_here=True, design=None, decisive=DECISIVE):
    ev, ref, bad = load(root, folds, seeds, n, encoder_here, design)
    if bad:
        raise RuntimeError(f"{len(bad)} planned evaluations are not complete, e.g. {bad[:3]}")
    out = {"study": CS.VERSION, "label": LABEL, "tuned": dict(TUNED), "folds": list(folds), "seeds": list(seeds),
           "decisive_folds": list(decisive), "cells": len(ev), "references": len(ref), "criteria": CRITERIA,
           "analysis_code": code_sha(), "decision": decide(ev, folds=decisive, seeds=seeds),
           "descriptive": describe(ev, ref, folds, seeds)}
    return json.loads(json.dumps(paths._clean(out)))


def markdown(s):
    f = lambda v, d=3: "-" if v is None else f"{v:.{d}f}"
    g = lambda c, d=3: "-" if c is None else f"{c['mean']:+.{d}f} [{f(c['low'], d)}, {f(c['high'], d)}]"
    d = s["decision"]
    L = [f"# CasinoLimit transfer of the tuning-study design ({s['study']})", "", s["label"] + ".", "",
         f"{s['cells']} evaluated training cells, {s['references']} reference cells; folds {', '.join(s['folds'])}, "
         f"seeds {s['seeds'][0]}-{s['seeds'][-1]}. Configurations from the CAM-LDS tuning (not tuned here): "
         f"{s['tuned']}. P1 is not defined: CasinoLimit records no attacker goal. New seeds give new draws, not new "
         "attackers. Intervals cover training randomness only.", "",
         f"## Decision: {d['contrast'][0][0]} ({d['contrast'][0][1]}) - {d['contrast'][1][0]} ({d['contrast'][1][1]}), "
         f"primary, folds {', '.join(d['folds'])} (at least {d['min_folds_right_sign']} with the better sign)", ""]
    for e in d["endpoints"]:
        n = 4 if e["metric"] == "cost_per_engaged" else 3
        guard = "none" if e["guard_metric"] is None else (
            f"loss of {e['guard_metric']} {100 * e['guard_loss']:+.1f}% (max {e['guard_max_loss']})" if e["guard_relative"]
            else f"loss of {e['guard_metric']} {e['guard_loss']:+.3f} (max {e['guard_max_loss']})")
        L += [f"### {e['metric']} ({e['better']} is better): **{'PASS' if e['pass'] else 'FAIL'}**", "",
              f"Difference {g(e, n)}, Holm p {f(e['p_holm'], 4)}; minimum {e['minimum']:.{n}f} "
              f"(strict_IPPO level {f(e['strict_IPPO_level'], n)}); guard: {guard}", "",
              "By fold: " + ", ".join(f"{k} {v:+.{n}f}" for k, v in e["by_fold"].items()), ""]
        L += [f"- {'yes' if v else 'NO'}: {k.replace('_', ' ')}" for k, v in e["checks"].items()] + [""]
        L += [f"- {a['about']} ({a['contrast'][0][0]} - {a['contrast'][1][0]}): {g(a, n)}, Holm p "
              f"{f(a['p_holm'], 4)}: {a['decision']}" for a in e["attribution"]] + [""]
    L += [f"**Conclusion:** {d['conclusion']}", "", "## Descriptive (decides nothing)", ""]
    for k, b in s["descriptive"].items():
        if k == "best_fixed_chosen":
            continue
        L += [f"### {k}", "", "| arm / reference | " + " | ".join(TABLE) + " |", "|---" * (len(TABLE) + 1) + "|"]
        L += [f"| {a} | " + " | ".join(f(r[m]) for m in TABLE) + " |" for a, r in {**b["arms"], **b["references"]}.items()]
        L += ["", "| contrast | " + " | ".join(CONTRAST_METRICS) + " |", "|---" * (len(CONTRAST_METRICS) + 1) + "|"]
        L += [f"| {nm} | " + " | ".join(g(c[m], 4 if m == "cost_per_engaged" else 3) for m in CONTRAST_METRICS) + " |"
              for nm, c in b["contrasts"].items()] + [""]
        L += ["| arm, by fold | " + " | ".join(s["folds"]) + " |", "|---" * (len(s["folds"]) + 1) + "|"]
        L += [f"| {a} E1 / depth | " + " | ".join(f"{f(v[fo]['E1'], 2)} / {f(v[fo]['depth'], 2)}" for fo in s["folds"])
              + " |" for a, v in b["by_fold"].items()] + [""]
    L += ["Best fixed response chosen per (fold, seed): " + ", ".join(f"{k} {v}" for k, v in
                                                                      s["descriptive"]["best_fixed_chosen"].items()), ""]
    return "\n".join(L) + "\n"
