"""EEMARL v3 Stage 4 pilots: numbers that the Stage 4 report does not hold (reads saved cells only; no simulation).

  1. ippo_cf - comparator (a) at each scale (the report has this contrast for mappo_cf only);
  2. second-computer check (0.1): mappo_cf in --root - mappo_cf in --second (results/stage4: PC 1's starts), same
     folds, seeds and score bundles;
  3. previous version (0.2): every arm and scale in --root - the same arm and scale in --previous, after checking that
     both started from the same start (weights and score) and were scored on the same bundles;
  4. selection curves: mean change of selection E1 from the start at each evaluation, the largest lambda, the share
     of rollout decisions that differ from the rule at the last update, and (0.3 of this file) the critic's explained
     variance (mean over the last tenth of the updates), per arm and scale;
  5. (0.4 of this file) --pair NEW=OLD: arm NEW in --root - arm OLD in --previous, with the same-start check of 3
     (0.5: mappo_cf_priv - 0.3's mappo_cf);
  6. (0.4 of this file) reproduction: every cell in --root of an arm that has no complete set there but is in
     --previous (0.5: the 2 REPRO cells of mappo_cf) must equal the --previous cell exactly (weights, curve, chosen
     update, score); a difference is a problem.
Contrasts use v3_headroom.contrast (paired by fold and seed, as in the report). Development data only.

  python v3_stage4_extra.py                                          0.1: results/stage4_pc2 (+ PC 1's results/stage4)
  python v3_stage4_extra.py --root stage4_pc2_v02 --previous stage4_pc2                   0.2 vs 0.1 (PC 2, same starts)
  python v3_stage4_extra.py --root stage4_v03_pc2                                  0.3 (its starts differ from 0.2's)
  python v3_stage4_extra.py --root stage4_v04_pc2 --previous stage4_v03_pc2               0.4 vs 0.3 (PC 2, same starts)
  python v3_stage4_extra.py --root stage4_v05_pc2 --previous stage4_v03_pc2 --pair mappo_cf_priv=mappo_cf
                                                                                      0.5 vs 0.3 (+ the reproduction)
Writes EXTRA.md and EXTRA.json in the --root folder.
"""
from __future__ import annotations

import argparse
import json
import sys
import time

import numpy as np

import v3_setup as V
import v3_stage4 as S4

VERSION = "EEMARL v3 stage 4 extra 0.4 (2026-12-29)"  # 0.3: + the critic's explained variance in the curves;
                                                     # 0.4: + --pair and the reproduction check
SCALES = (0.25, 0.125)                               # every scale a pilot has used (0.1: both; 0.2-0.5: 0.125)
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


def explained_variance_last_tenth(flat):
    """The critic's explained variance of its regression targets, mean over the last tenth of the updates of each cell
    (0.3: the last 34 of 340), then over the cells."""
    per = []
    for r in flat:
        d = r["diagnostics"]
        k = max(1, -(-len(d) // 10))
        per.append(np.mean([x["explained_variance"] for x in d[-k:]]))
    return float(np.mean(per))


def reproduce(x, y, name, problems):
    """Cells of x (incomplete arm of --root) that must equal y's (--previous) exactly."""
    out = {}
    for f, v in x.items():
        for s, r in v.items():
            q = y.get(f, {}).get(s)
            if q is None:
                problems.append(f"reproduction {name} {f} s{s}: no cell in --previous")
                continue
            same = {k: r[k] == q[k] for k in ("weights_sha256", "curve", "chosen_update", "score", "final_lambda")}
            same["start_weights"] = r["start"]["weights_sha256"] == q["start"]["weights_sha256"]
            same["values_except_critic_width"] = ({k: v for k, v in r["values"].items() if k != "critic_width"} ==
                                                  {k: v for k, v in q["values"].items() if k != "critic_width"})
            out[f"{name} {f} s{s}"] = {"same": same, "torch": (r["torch"], q["torch"]),
                                       "versions": (r["version"], q["version"])}
            if not all(same.values()):
                problems.append(f"reproduction {name} {f} s{s} differs: {[k for k, ok in same.items() if not ok]}")
    return out


def complete(c, folds, seeds):
    return all(len(c.get(f, {})) == len(seeds) for f in folds)


def scales_in(root, folds, seeds):
    return tuple(sc for sc in SCALES if any(complete(cells(root, a, sc, folds, seeds), folds, seeds) for a in S4.ARMS))


def main(argv=None):
    import v3_headroom as HR
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default="stage4_pc2")
    ap.add_argument("--second", default=None, help="results folder of the second computer (0.1 default: stage4)")
    ap.add_argument("--previous", default=None, help="results folder of the previous version, same starts")
    ap.add_argument("--pair", nargs="*", default=[], help="NEW=OLD: arm NEW in --root - arm OLD in --previous")
    a = ap.parse_args(argv)
    pairs = [tuple(x.split("=", 1)) for x in a.pair]
    if any(len(x) != 2 or x[0] not in S4.ARMS or x[1] not in S4.ARMS for x in pairs) or (pairs and not a.previous):
        raise SystemExit(f"--pair NEW=OLD with arms of {list(S4.ARMS)}, and --previous")
    second = a.second if a.second is not None else ("stage4" if a.root == "stage4_pc2" and not a.previous else "")
    root, root2, prev = V.RESULTS / a.root, (V.RESULTS / second if second else None), \
        (V.RESULTS / a.previous if a.previous else None)
    V.load(S4.DATASET)
    folds, seeds = tuple(V.world().dev_folds), tuple(S4.PILOT_SEEDS)
    scales = scales_in(root, folds, seeds)
    out = {"version": VERSION, "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "root": a.root, "second": second or None,
           "previous": a.previous, "folds": folds, "seeds": seeds, "scales": scales, "vs_comparator_a": {},
           "second_computer": {}, "vs_previous": {}, "curves": {}, "reproduction": {}, "problems": []}
    if not scales:
        raise SystemExit(f"{root}: no complete arm")
    ca = S4.comparator_a(folds, seeds)
    out["comparator_a"] = {"rule": ca["rule"], "levels": ca["levels"]}
    for sc in scales:
        n = S4.scale_name(sc)
        c = cells(root, "ippo_cf", sc, folds, seeds)
        if complete(c, folds, seeds):
            keys = {(f, s): r["bundles"]["score_keys_sha256"] for f, v in c.items() for s, r in v.items()}
            if any(ca["bundle_keys"].get(k) != {v} for k, v in keys.items()):
                out["problems"].append(f"ippo_cf {n}: comparator (a) scored on other bundles")
            out["vs_comparator_a"][f"ippo_cf {n} - comparator (a)"] = {
                m: HR.contrast(scores(c), ca["summaries"], m) for m in METRICS}
        if root2 is not None:
            x, y = cells(root, "mappo_cf", sc, folds, seeds), cells(root2, "mappo_cf", sc, folds, seeds)
            if complete(x, folds, seeds) and complete(y, folds, seeds):
                out["second_computer"][f"mappo_cf {n}"] = {
                    "pc2_levels": {m: HR.level(scores(x), m) for m in METRICS},
                    "pc1_levels": {m: HR.level(scores(y), m) for m in METRICS},
                    "pc2_minus_pc1": {m: HR.contrast(scores(x), scores(y), m) for m in METRICS},
                    "pc2_vs_start": {m: HR.contrast(scores(x), scores(x, "start"), m) for m in METRICS},
                    "pc1_vs_start": {m: HR.contrast(scores(y), scores(y, "start"), m) for m in METRICS},
                    "same_score_bundles": all(x[f][s]["bundles"]["score_keys_sha256"] ==
                                              y[f][s]["bundles"]["score_keys_sha256"] for f in folds for s in seeds),
                    "same_start_score_cells": sum(x[f][s]["score"]["start"] == y[f][s]["score"]["start"]
                                                  for f in folds for s in seeds),
                    "pc1_torch": sorted({y[f][s]["torch"] for f in folds for s in seeds}),
                    "pc2_torch": sorted({x[f][s]["torch"] for f in folds for s in seeds})}
            else:
                out["problems"].append(f"mappo_cf {n}: cells of {second} or {a.root} incomplete")
        for arm, old in [(x, x) for x in S4.ARMS] + pairs:
            x = cells(root, arm, sc, folds, seeds)
            if prev is not None:
                y = cells(prev, old, sc, folds, seeds)
                if x and not complete(x, folds, seeds) and old == arm:     # reproduction cells (0.5: REPRO)
                    out["reproduction"].update(reproduce(x, y, f"{arm} {n}", out["problems"]))
                if complete(x, folds, seeds) and complete(y, folds, seeds):
                    pp = [(x[f][s], y[f][s]) for f in folds for s in seeds]
                    same = {"start_weights": sum(p["start"]["weights_sha256"] == q["start"]["weights_sha256"]
                                                 for p, q in pp),
                            "start_score": sum(p["score"]["start"] == q["score"]["start"] for p, q in pp),
                            "score_bundles": sum(p["bundles"]["score_keys_sha256"] == q["bundles"]["score_keys_sha256"]
                                                 for p, q in pp)}
                    if min(same.values()) != len(pp):
                        out["problems"].append(f"{arm} {n}: not the same start or bundles as {a.previous} ({same})")
                    out["vs_previous"][f"{arm} {n}" + (f" vs {old}" if old != arm else "")] = {
                        "levels": {m: HR.level(scores(x), m) for m in METRICS},
                        "previous_levels": {m: HR.level(scores(y), m) for m in METRICS},
                        "minus_previous": {m: HR.contrast(scores(x), scores(y), m) for m in METRICS},
                        "same_cells": same, "pairs": len(pp),
                        "values": x[folds[0]][seeds[0]]["values"], "previous_values": y[folds[0]][seeds[0]]["values"]}
            flat = [r for v in x.values() for r in v.values()]
            if not flat or not complete(x, folds, seeds) or f"{arm} {n}" in out["curves"]:
                continue
            d_e1 = np.mean([[p["E1"] - r["curve"][0]["E1"] for p in r["curve"]] for r in flat], axis=0)
            out["curves"][f"{arm} {n}"] = {
                "updates": [p["update"] for p in flat[0]["curve"]],
                "select_E1_minus_start": [float(v) for v in d_e1],
                "max_lambda": float(max(max(d["lambda"] for d in r["diagnostics"]) for r in flat)),
                "deviates_from_rule_last": float(np.mean([r["diagnostics"][-1]["deviates_from_rule"] for r in flat])),
                "agreement_with_rule_last": float(np.mean([r["curve"][-1]["agreement_with_rule"] for r in flat])),
                "explained_variance_last_tenth": explained_variance_last_tenth(flat),
                "kl_coef_zero_from_update": next((d["update"] for d in flat[0]["diagnostics"] if d["kl_coef"] == 0),
                                                 None)}
    (root / "EXTRA.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    write_md(out, root / "EXTRA.md")
    print(f"EXTRA written to {root / 'EXTRA.md'}; problems: {out['problems'] or 'none'}")
    return 0


def _f(x, d=3):
    x = x["value"] if isinstance(x, dict) and "value" in x else x
    return "–" if x is None else f"{x:.{d}f}"


def _ci(c):
    iv = "[–]" if c.get("low") is None or c.get("high") is None else f"[{c['low']:+.3f}, {c['high']:+.3f}]"
    return f"{c['mean']:+.3f} {iv} ({c['folds_positive']}/{c['folds']})"


def _table(head, rows):
    return [f"| {head} | E1 | P1 | depth | cost per engaged |", "|---|---|---|---|---|"] + rows


def write_md(o, path):
    sec = iter(range(1, 10))
    L = [f"# Stage 4 pilot: extra numbers (`results/{o['root']}`; development data)", "",
         f"{o['version']}; written {o['written']}. CAM-LDS, folds {', '.join(o['folds'])}, seeds "
         f"{o['seeds'][0]}-{o['seeds'][-1]}; read from saved cells only. Paired differences: mean of fold means "
         "[95% interval] (folds with the difference > 0); for cost per engaged, lower is better.", "",
         f"## {next(sec)}. ippo_cf - comparator (a) (`{o['comparator_a']['rule']}`)", ""]
    L += _table("Contrast", [f"| {k} | " + " | ".join(_ci(r[m]) for m in METRICS) + " |"
                             for k, r in o["vs_comparator_a"].items()])
    if o["second_computer"]:
        L += ["", f"## {next(sec)}. Second computer: mappo_cf in `{o['root']}` (PC 2, rebuilt starts) vs "
                  f"`{o['second']}` (PC 1)", "",
              "| Arm | computer | E1 | P1 | depth | cost per engaged |", "|---|---|---|---|---|---|"]
        for k, r in o["second_computer"].items():
            L.append(f"| {k} | PC 2 | " + " | ".join(_f(r["pc2_levels"][m]) for m in METRICS) + " |")
            L.append(f"| {k} | PC 1 | " + " | ".join(_f(r["pc1_levels"][m]) for m in METRICS) + " |")
        L.append("")
        rows = []
        for k, r in o["second_computer"].items():
            rows.append(f"| {k}: PC 2 - PC 1 | " + " | ".join(_ci(r["pc2_minus_pc1"][m]) for m in METRICS) + " |")
            rows.append(f"| {k} - start, PC 2 | " + " | ".join(_ci(r["pc2_vs_start"][m]) for m in METRICS) + " |")
            rows.append(f"| {k} - start, PC 1 | " + " | ".join(_ci(r["pc1_vs_start"][m]) for m in METRICS) + " |")
        L += _table("Contrast", rows)
        for k, r in o["second_computer"].items():
            L.append(f"\n{k}: same score bundles {r['same_score_bundles']}; start score equal in "
                     f"{r['same_start_score_cells']} of 10 cells; torch PC 1 {r['pc1_torch']}, PC 2 {r['pc2_torch']}.")
    if o["vs_previous"]:
        L += ["", f"## {next(sec)}. This version - previous version (`{o['previous']}`), same starts and bundles", "",
              "| Arm | version | E1 | P1 | depth | cost per engaged |", "|---|---|---|---|---|---|"]
        for k, r in o["vs_previous"].items():
            L.append(f"| {k} | this | " + " | ".join(_f(r["levels"][m]) for m in METRICS) + " |")
            L.append(f"| {k} | previous | " + " | ".join(_f(r["previous_levels"][m]) for m in METRICS) + " |")
        L.append("")
        L += _table("Contrast", [f"| {k}: this - previous | " + " | ".join(_ci(r["minus_previous"][m]) for m in METRICS)
                                 + " |" for k, r in o["vs_previous"].items()])
        for k, r in o["vs_previous"].items():
            diff = {v: (r["previous_values"].get(v), r["values"].get(v)) for v in r["values"]
                    if r["values"].get(v) != r["previous_values"].get(v)}
            L.append(f"\n{k}: same start weights {r['same_cells']['start_weights']}, start score "
                     f"{r['same_cells']['start_score']}, score bundles {r['same_cells']['score_bundles']} of "
                     f"{r['pairs']} cells; values changed (previous, this): {diff or 'none'}.")
    if o.get("reproduction"):
        L += ["", f"## {next(sec)}. Reproduction of `{o['previous']}` with this code", "",
              "| Cell | weights | curve | chosen update | score | final λ | start | values | torch (this, previous) |",
              "|---|---|---|---|---|---|---|---|---|"]
        yn = lambda v: "same" if v else "DIFFERENT"
        for k, r in o["reproduction"].items():
            sm = r["same"]
            L.append(f"| {k} | " + " | ".join(yn(sm[x]) for x in ("weights_sha256", "curve", "chosen_update", "score",
                                                                    "final_lambda", "start_weights",
                                                                    "values_except_critic_width"))
                     + f" | {r['torch'][0]}, {r['torch'][1]} |")
    first = next(iter(o["curves"].values()))
    L += ["", f"## {next(sec)}. Selection curves", "",
          "Mean change of selection E1 from the start at each evaluation (120 selection bundles per cell, 10 cells).",
          "", "| Arm | " + " | ".join(f"u{u}" for u in first["updates"]) +
          " | max λ | deviates from rule (last) | critic explained variance (last tenth) |",
          "|---|" + "---|" * (len(first["updates"]) + 3)]
    for k, r in o["curves"].items():
        ev = r.get("explained_variance_last_tenth")
        L.append(f"| {k} | " + " | ".join(f"{x:+.2f}" for x in r["select_E1_minus_start"]) +
                 f" | {r['max_lambda']:.2f} | {r['deviates_from_rule_last']:.3f} | {_f(ev)} |")
    kz = {r["kl_coef_zero_from_update"] for r in o["curves"].values()}
    L += ["", f"The KL anchor to the start reaches 0 at update {sorted(x for x in kz if x is not None)}.", "",
          "Problems: " + ("; ".join(o["problems"]) if o["problems"] else "none")]
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
