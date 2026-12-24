# -*- coding: utf-8 -*-
"""CasinoLimit headroom (exploratory, decides nothing; written 2026-12-24 AFTER the CL transfer test was opened).

Question: is there room for an adaptive response policy to beat the best single fixed response on E1 / depth?
Only SELECT bundles (development data, ct_bundles.fixed_bundles("select", ...)) are played; no held-out bundle.
The frozen code is imported, never changed.

Policies, all without observations; "hindsight" = the best one chosen per bundle after seeing that bundle's outcome
(an optimistic upper bound for that policy family, not a learnable policy):
  fold_best_fixed     one class for all honeypots, the best on the fold's select bundles (what best_fixed does)
  hind_fixed          hindsight: best single class per bundle
  hind_per_honeypot   hindsight: best class per honeypot per bundle (6^4 combinations)
  hind_switch         hindsight: class a until tick t, then class b (all honeypots), t in SWITCH_T
"""
from __future__ import annotations

import itertools
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "casinolimit_transfer"))
import ct_setup as CS  # noqa: E402  (the CasinoLimit wiring)
import numpy as np  # noqa: E402

CF = CS.CF
B, EV = CF.B, CF.EV
A, NA, CLASSES = CF.A, CF.NA, CF.CLASSES
SWITCH_T = (4, 8, 16, 32, 64, 128)
DRAW_SEED = 900                                    # uniforms of the select deal (not a training or eval seed)
METRICS = ("E1", "depth", "cost_per_engaged")


def one(policy, b, cfg, crules):
    return EV.summarise(CF.play(policy, [b], cfg, crules))


def val(s, m):
    v = CF.metric(s, m)
    return float("nan") if v is None else float(v)


def const(acts):
    a = np.asarray(acts, np.int64)
    return lambda i, env: a


def switch(a, b, t):
    n = {"k": 0}
    first, second = np.full(A, a, np.int64), np.full(A, b, np.int64)

    def pol(i, env):
        n["k"] += 1
        return first if n["k"] <= t else second
    return pol


def run(fold, n_bundles):
    cfg, _ = CF.cells.config()
    crules = CF.world(CF.PRIMARY)
    bs = B.fixed_bundles("select", fold, DRAW_SEED, n_bundles, cfg)
    fixed = [[one(const([c] * A), b, cfg, crules) for c in range(NA)] for b in bs]
    fold_c = max(range(NA), key=lambda c: (np.mean([val(f[c], "E1") for f in fixed]), -c))
    out = {k: [] for k in ("fold_best_fixed", "hind_fixed", "hind_per_honeypot", "hind_switch")}
    for b, f in zip(bs, fixed):
        out["fold_best_fixed"].append(f[fold_c])
        out["hind_fixed"].append(max(f, key=lambda s: val(s, "E1")))
        combos = [one(const(c), b, cfg, crules) for c in itertools.product(range(NA), repeat=A)]
        out["hind_per_honeypot"].append(max(combos, key=lambda s: val(s, "E1")))
        sw = [one(switch(x, y, t), b, cfg, crules) for x in range(NA) for y in range(NA) if x != y for t in SWITCH_T]
        out["hind_switch"].append(max(sw + list(f), key=lambda s: val(s, "E1")))
    table = {k: {m: float(np.nanmean([val(s, m) for s in v])) for m in METRICS} for k, v in out.items()}
    return {"fold": fold, "bundles": n_bundles, "fold_best_fixed_class": CLASSES[fold_c], "table": table}


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    folds = sys.argv[2].split(",") if len(sys.argv) > 2 else list(CS.ct_folds.FOLDS)
    res = []
    for f in folds:
        t = time.time()
        r = run(f, n)
        r["seconds"] = round(time.time() - t, 1)
        res.append(r)
        print(f, r["fold_best_fixed_class"], {k: {m: round(x, 3) for m, x in v.items()} for k, v in r["table"].items()},
              r["seconds"], "s", flush=True)
    (HERE / "HEADROOM.json").write_text(json.dumps({"select_only": True, "draw_seed": DRAW_SEED, "folds": res},
                                                   indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
