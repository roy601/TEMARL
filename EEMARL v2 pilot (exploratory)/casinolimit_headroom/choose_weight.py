# -*- coding: utf-8 -*-
"""Choose the training cost weight W for the CasinoLimit cost-weight variant (exploratory; select bundles only).

Rule, written before this script was run (2026-12-24):
  W* = the largest W in WEIGHTS such that, averaged over the five folds, the E1 of the per-bundle REWARD_W-best policy
  is at least the E1 of the per-bundle E1-best policy minus MARGIN. Policies: the 6 fixed classes and the switch family
  (class a until tick t, then b). REWARD_W = training reward with costs scaled by W
  = reward_per_bundle + (1 - W) * cost_per_bundle. If no W qualifies, W* = 0.
Nothing here is trained; this only asks which W makes the reward point at E1 on development data.
"""
from __future__ import annotations

import json
import time

import numpy as np

import headroom as H

WEIGHTS = (1.0, 0.75, 0.5, 0.25, 0.1, 0.0)
MARGIN = 0.5
N_BUNDLES = 40
M = ("E1", "depth", "cost_per_engaged", "reward_per_bundle", "cost_per_bundle")


def main():
    cfg, _ = H.CF.cells.config()
    crules = H.CF.world(H.CF.PRIMARY)
    pols = [lambda c=c: H.const([c] * H.A) for c in range(H.NA)] + \
           [lambda a=a, b=b, t=t: H.switch(a, b, t) for a in range(H.NA) for b in range(H.NA) if a != b
            for t in H.SWITCH_T]
    per_fold = {}
    for fold in H.CS.ct_folds.FOLDS:
        t0 = time.time()
        bs = H.B.fixed_bundles("select", fold, H.DRAW_SEED, N_BUNDLES, cfg)
        V = np.array([[[H.val(H.one(p(), b, cfg, crules), m) for m in M] for p in pols] for b in bs])
        V = np.nan_to_num(V, nan=0.0)        # cost_per_engaged undefined only when nothing was engaged
        idx = np.arange(len(bs))
        e1_best = V[idx, np.argmax(V[:, :, 0], 1)]
        row = {"E1_best": dict(zip(M[:3], e1_best.mean(0)[:3].round(3).tolist()))}
        for w in WEIGHTS:
            rw = V[:, :, 3] + (1.0 - w) * V[:, :, 4]
            pick = V[idx, np.argmax(rw, 1)]
            row[str(w)] = dict(zip(M[:3], pick.mean(0)[:3].round(3).tolist()))
        row["seconds"] = round(time.time() - t0, 1)
        per_fold[fold] = row
        print(fold, json.dumps(row), flush=True)
    mean = lambda key, m: float(np.mean([per_fold[f][key][m] for f in per_fold]))
    table = {str(w): {m: mean(str(w), m) for m in M[:3]} for w in WEIGHTS}
    best = {m: mean("E1_best", m) for m in M[:3]}
    ok = [w for w in WEIGHTS if table[str(w)]["E1"] >= best["E1"] - MARGIN]
    chosen = max(ok) if ok else 0.0
    out = {"rule": __doc__.split("Rule,")[1].split("Nothing")[0].strip(), "weights": list(WEIGHTS), "margin": MARGIN,
           "bundles_per_fold": N_BUNDLES, "select_only": True, "E1_best_mean": best, "reward_best_mean": table,
           "qualifying": ok, "chosen_W": chosen, "per_fold": per_fold}
    (H.HERE / "CHOSEN_WEIGHT.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("E1-best", best)
    for w in WEIGHTS:
        print("W", w, table[str(w)])
    print("CHOSEN W", chosen)


if __name__ == "__main__":
    main()
