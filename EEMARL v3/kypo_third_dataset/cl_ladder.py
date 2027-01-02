# -*- coding: utf-8 -*-
"""Apples-to-apples: the SAME CL-D1.0 headroom ladder on CasinoLimit's own runs (EEMARL v3).

This is the comparator for kt_headroom (KYPO). It runs Temarl_Test_v1_L1/baselines_cmd.ladder / .headroom UNCHANGED
on CasinoLimit's runs (cl_world.folds / cl_world.runs), with the identical reward, max_steps, seeds, usable filter and
metrics kt_headroom uses, and writes jobs/<fold>.json in kt_headroom's schema so kt_headroom.aggregate reads them.
No training; no frozen file edited.

  python -I cl_ladder.py --fold F1 --out results_cl_ladder
  python -I cl_ladder.py --aggregate --out results_cl_ladder
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
CLD1 = REPO / "casinolimit_d1"
sys.path.insert(0, str(HERE))
import kt_headroom as KH  # noqa: E402  (reuse constants, aggregate, write_report)


def run_fold(fold_id: str, repeats: int, cap: int = 0) -> dict:
    import numpy as np
    sys.path.insert(0, str(CLD1))
    import cl_world as CW  # noqa: E402  (first)
    cfg = CW.B.EnvConfig(reward=KH.PRIMARY_REWARD)
    meta = CW.scenario_metadata()
    folds = {f["fold"]: f for f in CW.folds()}
    if fold_id not in folds:
        raise ValueError(f"unknown fold {fold_id!r}; folds {sorted(folds)}")
    f = folds[fold_id]
    usable = lambda rs: [r for r in rs if len(r["commands"]) >= KH.MIN_COMMANDS]
    vr = usable(CW.runs(f, "val"))
    tr = usable(CW.runs(f, "test"))
    if cap:
        vr, tr = vr[:cap], tr[:cap]
    rng_v = np.random.default_rng(KH.VAL_SEED)
    rng_t = np.random.default_rng(KH.TEST_SEED)
    vs = [CW.env.make_spec(r, rng_v, meta) for r in vr for _ in range(repeats)]
    ts = [CW.env.make_spec(r, rng_t, meta) for r in tr for _ in range(repeats)]
    block = CW.B.ladder(vs, ts, cfg, KH.MAX_STEPS, seed=KH.LADDER_SEED)
    hr = {m: CW.B.headroom(block["test"], m) for m in KH.METRICS}
    return {"fold": fold_id, "repeats": repeats, "reward": KH.PRIMARY_REWARD, "max_steps": KH.MAX_STEPS,
            "n_val_runs": len(vr), "n_test_runs": len(tr),
            "selected_on_validation": block["selected_on_validation"],
            "test": {p: {k: block["test"][p][k] for k in KH.REPORT} for p in KH.POLICIES},
            "validation": {p: {k: block["validation"][p][k] for k in KH.REPORT} for p in KH.POLICIES},
            "headroom": hr}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fold", default=None)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--aggregate", action="store_true")
    ap.add_argument("--out", default=str(HERE / "results_cl_ladder"))
    ap.add_argument("--repeats", type=int, default=1)
    a = ap.parse_args()
    if a.smoke:
        t0 = time.time()
        j = run_fold("F1", repeats=1, cap=8)
        print(f"smoke F1 headroom(dwell) {j['headroom']['dwell']['headroom']:+.3f} "
              f"(floor {j['headroom']['dwell']['floor_best_fixed']:.3f}, ceiling {j['headroom']['dwell']['ceiling']:.3f}) "
              f"[{time.time() - t0:.0f}s]")
        return 0
    if a.fold:
        out = Path(a.out)
        (out / "jobs").mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        j = run_fold(a.fold, a.repeats)
        (out / "jobs" / f"{a.fold}.json").write_text(json.dumps(j, indent=1) + "\n", encoding="utf-8")
        h = j["headroom"]["dwell"]
        print(f"fold {a.fold}: headroom(dwell) {h['headroom']:+.3f} (floor {h['floor_best_fixed']:.3f}, "
              f"ceiling {h['ceiling']:.3f}) [{time.time() - t0:.0f}s] -> {out / 'jobs' / (a.fold + '.json')}")
        return 0
    if a.aggregate:
        agg = KH.aggregate(a.out)
        agg["world"] = "frozen CL-D1.0 single-attack on CASINOLIMIT runs (comparator for KYPO)"
        KH.write_report(agg, a.out)
        print(f"aggregate: any_headroom={agg['any_headroom']} per_metric={agg['per_metric_headroom']} "
              f"-> {Path(a.out) / 'KT_HEADROOM.md'}")
        return 0
    ap.error("choose --smoke, --fold, or --aggregate")


if __name__ == "__main__":
    raise SystemExit(main())
