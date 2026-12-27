"""EEMARL v3 Stage 4 pilot: numbers that the Stage 4 report does not hold (reads saved cells only; no simulation).

  1. ippo_cf - comparator (a) at each scale (the report has this contrast for mappo_cf only);
  2. second-computer check: mappo_cf on PC 2 (results/stage4_pc2, rebuilt starts) - mappo_cf on PC 1 (results/stage4,
     PC 1's starts), same folds, seeds and score bundles;
  3. selection curves: mean change of selection E1 from the start at each evaluation, the largest lambda, and the share
     of rollout decisions that differ from the rule at the last update, per arm and scale.
Contrasts use v3_headroom.contrast (paired by fold and seed, as in the report). Development data only.

  python v3_stage4_extra.py            writes results/stage4_pc2/EXTRA.md and EXTRA.json
"""
from __future__ import annotations

import json
import sys
import time

import numpy as np

import v3_setup as V
import v3_stage4 as S4

VERSION = "EEMARL v3 stage 4 extra 0.1 (2026-12-27)"
MAIN_ROOT = V.RESULTS / "stage4_pc2"
PC1_ROOT = V.RESULTS / "stage4"
METRICS = S4.METRICS


def cells(root, arm, scale, folds, seeds):
    out = {}
    for f in folds:
        for s in seeds:
            p = S4.cell_dir(root, arm, scale, f, s) / "result.json"
            if p.exists():
                out.setdefault(f, {})[s] = json.loads(p.read_text(encoding="utf-8"))
    return out


def scores(c, which="chosen"):
    return {f: {s: r["score"][which] for s, r in v.items()} for f, v in c.items()}


def complete(c, folds, seeds):
    return all(len(c.get(f, {})) == len(seeds) for f in folds)


def main():
    import v3_headroom as HR
    V.load(S4.DATASET)
    folds, seeds = tuple(V.world().dev_folds), tuple(S4.PILOT_SEEDS)
    out = {"version": VERSION, "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "folds": folds, "seeds": seeds,
           "vs_comparator_a": {}, "second_computer": {}, "curves": {}, "problems": []}
    ca = S4.comparator_a(folds, seeds)
    out["comparator_a"] = {"rule": ca["rule"], "levels": ca["levels"]}
    for sc in S4.WARM_SCALES:
        n = S4.scale_name(sc)
        c = cells(MAIN_ROOT, "ippo_cf", sc, folds, seeds)
        keys = {(f, s): r["bundles"]["score_keys_sha256"] for f, v in c.items() for s, r in v.items()}
        if any(ca["bundle_keys"].get(k) != {v} for k, v in keys.items()):
            out["problems"].append(f"ippo_cf {n}: comparator (a) scored on other bundles")
        out["vs_comparator_a"][f"ippo_cf {n} - comparator (a)"] = {
            m: HR.contrast(scores(c), ca["summaries"], m) for m in METRICS}
        a, b = cells(MAIN_ROOT, "mappo_cf", sc, folds, seeds), cells(PC1_ROOT, "mappo_cf", sc, folds, seeds)
        if complete(a, folds, seeds) and complete(b, folds, seeds):
            same_bundles = all(a[f][s]["bundles"]["score_keys_sha256"] == b[f][s]["bundles"]["score_keys_sha256"]
                               for f in folds for s in seeds)
            same_start = sum(a[f][s]["score"]["start"] == b[f][s]["score"]["start"] for f in folds for s in seeds)
            out["second_computer"][f"mappo_cf {n}"] = {
                "pc2_levels": {m: HR.level(scores(a), m) for m in METRICS},
                "pc1_levels": {m: HR.level(scores(b), m) for m in METRICS},
                "pc2_minus_pc1": {m: HR.contrast(scores(a), scores(b), m) for m in METRICS},
                "pc2_vs_start": {m: HR.contrast(scores(a), scores(a, "start"), m) for m in METRICS},
                "pc1_vs_start": {m: HR.contrast(scores(b), scores(b, "start"), m) for m in METRICS},
                "same_score_bundles": same_bundles, "same_start_score_cells": same_start,
                "pc1_torch": sorted({b[f][s]["torch"] for f in folds for s in seeds}),
                "pc2_torch": sorted({a[f][s]["torch"] for f in folds for s in seeds})}
        else:
            out["problems"].append(f"mappo_cf {n}: PC 1 or PC 2 cells incomplete")
        for arm in S4.ARMS:
            c = cells(MAIN_ROOT, arm, sc, folds, seeds)
            flat = [r for v in c.values() for r in v.values()]
            if not flat:
                continue
            d_e1 = np.mean([[x["E1"] - r["curve"][0]["E1"] for x in r["curve"]] for r in flat], axis=0)
            out["curves"][f"{arm} {n}"] = {
                "updates": [x["update"] for x in flat[0]["curve"]],
                "select_E1_minus_start": [float(x) for x in d_e1],
                "max_lambda": float(max(max(d["lambda"] for d in r["diagnostics"]) for r in flat)),
                "deviates_from_rule_last": float(np.mean([r["diagnostics"][-1]["deviates_from_rule"] for r in flat])),
                "agreement_with_rule_last": float(np.mean([r["curve"][-1]["agreement_with_rule"] for r in flat])),
                "kl_coef_zero_from_update": next((d["update"] for d in flat[0]["diagnostics"] if d["kl_coef"] == 0),
                                                 None)}
    (MAIN_ROOT / "EXTRA.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    write_md(out, MAIN_ROOT / "EXTRA.md")
    print(f"EXTRA written to {MAIN_ROOT / 'EXTRA.md'}; problems: {out['problems'] or 'none'}")
    return 0


def _f(x, d=3):
    x = x["value"] if isinstance(x, dict) and "value" in x else x
    return "–" if x is None else f"{x:.{d}f}"


def _ci(c):
    return f"{c['mean']:+.3f} [{c['low']:+.3f}, {c['high']:+.3f}] ({c['folds_positive']}/{c['folds']})"


def write_md(o, path):
    L = ["# Stage 4 pilot: extra numbers (development data)", "",
         f"{o['version']}; written {o['written']}. CAM-LDS, folds {', '.join(o['folds'])}, seeds "
         f"{o['seeds'][0]}-{o['seeds'][-1]}; read from saved cells only. Paired differences: mean of fold means "
         "[95% interval] (folds with the difference > 0); for cost per engaged, lower is better.", "",
         f"## 1. ippo_cf - comparator (a) (`{o['comparator_a']['rule']}`)", "",
         "| Contrast | E1 | P1 | depth | cost per engaged |", "|---|---|---|---|---|"]
    for k, r in o["vs_comparator_a"].items():
        L.append(f"| {k} | " + " | ".join(_ci(r[m]) for m in METRICS) + " |")
    L += ["", "## 2. Second computer: mappo_cf on PC 2 (rebuilt starts) vs PC 1", "",
          "| Arm | computer | E1 | P1 | depth | cost per engaged |", "|---|---|---|---|---|---|"]
    for k, r in o["second_computer"].items():
        L.append(f"| {k} | PC 2 | " + " | ".join(_f(r["pc2_levels"][m]) for m in METRICS) + " |")
        L.append(f"| {k} | PC 1 | " + " | ".join(_f(r["pc1_levels"][m]) for m in METRICS) + " |")
    L += ["", "| Contrast | E1 | P1 | depth | cost per engaged |", "|---|---|---|---|---|"]
    for k, r in o["second_computer"].items():
        L.append(f"| {k}: PC 2 - PC 1 | " + " | ".join(_ci(r["pc2_minus_pc1"][m]) for m in METRICS) + " |")
        L.append(f"| {k} - start, PC 2 | " + " | ".join(_ci(r["pc2_vs_start"][m]) for m in METRICS) + " |")
        L.append(f"| {k} - start, PC 1 | " + " | ".join(_ci(r["pc1_vs_start"][m]) for m in METRICS) + " |")
    for k, r in o["second_computer"].items():
        L.append(f"\n{k}: same score bundles {r['same_score_bundles']}; start score equal in "
                 f"{r['same_start_score_cells']} of 10 cells; torch PC 1 {r['pc1_torch']}, PC 2 {r['pc2_torch']}.")
    L += ["", "## 3. Selection curves (PC 2)", "",
          "Mean change of selection E1 from the start at each evaluation (120 selection bundles per cell, 10 cells).",
          "", "| Arm | " + " | ".join(f"u{u}" for u in next(iter(o["curves"].values()))["updates"]) +
          " | max λ | deviates from rule (last) |", "|---|" + "---|" * (len(next(iter(o["curves"].values()))["updates"])
                                                         + 2)]
    for k, r in o["curves"].items():
        L.append(f"| {k} | " + " | ".join(f"{x:+.2f}" for x in r["select_E1_minus_start"]) +
                 f" | {r['max_lambda']:.2f} | {r['deviates_from_rule_last']:.3f} |")
    kz = {r["kl_coef_zero_from_update"] for r in o["curves"].values()}
    L += ["", f"The KL anchor to the start reaches 0 at update {sorted(x for x in kz if x is not None)}.", "",
          "Problems: " + ("; ".join(o["problems"]) if o["problems"] else "none")]
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
