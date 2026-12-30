# -*- coding: utf-8 -*-
"""Development data only: P(better than comparator (a)) of the Stage 4 learners, with the confirmation's own function
(v3_confirm.prob_better), for CRITERIA_v3 section 7. Reads existing cells; trains and simulates nothing.

Arms: `mappo_cf` (EEMARL v3) and strict `ippo` (the reported ablation) of Stage 4 0.3 and 0.4 (PC 2) and 0.5 (PC 1),
folds MF1 and MF4, seeds 10-14, score bundles (select runs). Comparator (a) is read from the zone-standing addendum
on the same bundles (bundle keys checked), as v3_stage4.comparator_a does.

  python v3_dev_prob_better.py        -> results/dev_prob_better/DEV_PROB_BETTER.md and .json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

import v3_confirm as C

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
RUNS = (("Stage 4 0.3 (PC 2)", "stage4_v03_pc2"), ("Stage 4 0.4, budget x3 (PC 2)", "stage4_v04_pc2"),
        ("Stage 4 0.5 (PC 1)", "stage4_v05_pc1"))
ARMS = (("EEMARL v3 (mappo_cf)", "mappo_cf"), ("strict IPPO (ippo)", "ippo"))
A_RULE = "joint:predicted_burn+low[DMZ,LAN,User]"
FOLDS = ("MF1", "MF4")


def paired(folder, arm):
    x, a = {}, {}
    for p in sorted((RESULTS / folder / "cells" / arm).glob("w0.125/*/s*/result.json")):
        f, s = p.parent.parent.name, int(p.parent.name[1:])
        r = json.loads(p.read_text("utf-8"))
        j = json.loads((RESULTS / "standing_zones" / "jobs" / f"{f}_s{s}.json").read_text("utf-8"))
        if r["bundles"]["score_keys_sha256"] != j["bundle_keys_sha256"]:
            raise RuntimeError(f"{folder} {arm} {f} s{s}: comparator (a) was scored on other bundles")
        x.setdefault(f, {})[s] = r["score"]["chosen"]
        a.setdefault(f, {})[s] = j["rules"][A_RULE]["summary"]
    return x, a


def main():
    out, L = {}, ["# P(better than comparator (a)) on development data (CRITERIA_v3 section 7)", "",
                  "Development data only (folds MF1 and MF4, seeds 10-14, select runs): not a result of the "
                  "confirmation. Computed with `v3_confirm.prob_better`, the confirmation's own function (ties 1/2; "
                  f"{C.BOOT_RESAMPLES} stratified percentile-bootstrap resamples). Meaningful in the confirmation: "
                  f"P(better) >= {C.GAMMA:.2f} on 30 paired runs.", ""]
    for title, folder in RUNS:
        for name, arm in ARMS:
            x, a = paired(folder, arm)
            if not x:
                continue
            row = {}
            for m in C.METRICS:
                pb = C.prob_better(x, a, m, FOLDS)
                diff = [C.BETTER[m] * (C._val(x[f][s], m) - C._val(a[f][s], m)) for f in FOLDS for s in sorted(x[f])]
                row[m] = {"prob_better": pb, "mean_gain": float(np.mean(diff))}
            out[f"{folder} {arm}"] = row
            L += [f"## {title}: {name} − (a)", "",
                  "| Endpoint | mean gain (better sign) | P(better) [95% CI] | wins/pairs |", "|---|---|---|---|"]
            for m in C.METRICS:
                pb = row[m]["prob_better"]
                L.append(f"| {m} | {row[m]['mean_gain']:+.3f} | {pb['p']:.2f} [{pb['low']:.2f}, {pb['high']:.2f}] | "
                         f"{pb['wins']}/{pb['n']} |")
            L.append("")
    od = RESULTS / "dev_prob_better"
    od.mkdir(parents=True, exist_ok=True)
    (od / "DEV_PROB_BETTER.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    (od / "DEV_PROB_BETTER.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
