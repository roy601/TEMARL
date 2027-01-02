# -*- coding: utf-8 -*-
"""Step 3b-ii (option b): a DEPLOYABLE learner on KYPO, to see how much of the privileged ceiling it captures.

The headroom gate (kt_headroom) showed a large PRIVILEGED (oracle) ceiling over the deployable best_fixed on KYPO,
almost all of it coordination. That ceiling is not deployable. This trains the frozen CL-D1.0 MAPPO / IPPO learner
(camlds_real_full_arch/mappo_cmd, via cl_world) on KYPO and measures how much of the ceiling a DEPLOYABLE policy
reaches. No privileged information; no encoder (arm NoHistory — KYPO has no pretrained CL-1.0 encoder), so the learner
sees only the current local state and, for MAPPO, a central critic (coordination). No frozen file is edited.

  capture = (learner_dwell - best_fixed) / (clairvoyant_coord - best_fixed)   on the SAME split

Measured on the VALIDATION split only — the test split is NOT opened here (this is a development probe). best_fixed and
clairvoyant_coord on validation are read from the committed headroom jobs (results_headroom/jobs/K*.json).

  python -I kt_train.py --smoke                               tiny code check (CPU, seconds)
  python -I kt_train.py --fold K1 --learner MAPPO --seed 0 --env-steps 500000 --device cuda --out results_learner
  python -I kt_train.py --capture --out results_learner       read the cells -> CAPTURE.md / .json

MAPPO = central critic (coordination); IPPO = independent critics (no coordination). Heavy (RL); use PC 1 / PC 2 GPU.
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

PRIMARY_REWARD = "proposal"
MAX_STEPS = 512
MIN_COMMANDS = 5
VAL_SEED = 100_000
EVAL_REPEATS = 20
HEADROOM_JOBS = HERE / "results_headroom" / "jobs"     # committed; validation best_fixed / clairvoyant_coord


def _world():
    sys.path.insert(0, str(CLD1))
    import cl_world as CW  # noqa: E402  (first)
    sys.path.insert(0, str(HERE))
    import kt_corpus as KC  # noqa: E402
    import numpy as np  # noqa: E402
    return CW, KC, np


def run_fold(fold_id, learner, seed, env_steps, device, out_dir, repeats=EVAL_REPEATS, smoke=False, verbose=False):
    CW, KC, np = _world()
    marl, env = CW.marl, CW.env
    if smoke:
        marl.HP.update(n_envs=2, rollout_len=4, n_evals=1)
        env_steps, repeats = 8, 1
    steps = KC.load(str(HERE / "out"))
    lid = {t: i for i, t in enumerate(CW.LABELS)}
    folds = {f["fold"]: f for f in KC.folds(steps)}
    f = folds[fold_id]
    usable = lambda rs: [r for r in KC.world_runs(steps, rs, lid, group=fold_id) if len(r["commands"]) >= MIN_COMMANDS]
    train_runs = usable(f["train_runs"])
    val_runs = usable(f["val_runs"])
    for r in train_runs + val_runs:
        r["scenario"] = "casinolimit"              # reuse the frozen no-goal / entry=start metadata
    cfg = CW.B.EnvConfig(reward=PRIMARY_REWARD)
    meta = CW.scenario_metadata()
    rng = np.random.default_rng(VAL_SEED + seed)
    val_specs = [env.make_spec(r, rng, meta) for r in val_runs for _ in range(repeats)]
    t0 = time.time()
    res = marl.train(None, cfg, train_runs, val_specs, [], seed, env_steps, CW.W, MAX_STEPS,
                     centralised=(learner == "MAPPO"), device=device, verbose=verbose)
    out = {"fold": fold_id, "learner": learner, "seed": seed, "arm": "NoHistory", "env_steps": env_steps,
           "best_validation_dwell": res.get("best_validation_dwell"), "best_update": res.get("best_update"),
           "n_train_runs": len(train_runs), "n_val_runs": len(val_runs), "eval_repeats": repeats,
           "wall_seconds": time.time() - t0, "device": device, "reward": PRIMARY_REWARD}
    if not smoke:
        dest = Path(out_dir) / "cells"
        dest.mkdir(parents=True, exist_ok=True)
        (dest / f"{fold_id}_{learner}_s{seed}.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    return out


def _val_reference(fold_id):
    """best_fixed and clairvoyant_coord dwell on the VALIDATION split, from the committed headroom job."""
    j = json.loads((HEADROOM_JOBS / f"{fold_id}.json").read_text(encoding="utf-8"))
    v = j["validation"]
    return v["best_fixed"]["dwell"], v["clairvoyant_coord"]["dwell"], v["clairvoyant_local"]["dwell"]


def capture(out_dir):
    cells = sorted((Path(out_dir) / "cells").glob("*.json"))
    rows, by_learner = [], {}
    for p in cells:
        c = json.loads(p.read_text(encoding="utf-8"))
        floor, ceil, loc = _val_reference(c["fold"])
        d = c["best_validation_dwell"]
        cap = (d - floor) / (ceil - floor) if ceil > floor else None
        row = {**c, "val_best_fixed": floor, "val_clairvoyant_coord": ceil, "val_clairvoyant_local": loc,
               "learner_minus_best_fixed": d - floor, "capture_fraction": cap}
        rows.append(row)
        by_learner.setdefault(c["learner"], []).append(row)
    summary = {}
    for lr, rs in by_learner.items():
        caps = [x["capture_fraction"] for x in rs if x["capture_fraction"] is not None]
        dlt = [x["learner_minus_best_fixed"] for x in rs]
        summary[lr] = {"cells": len(rs), "mean_capture_fraction": (sum(caps) / len(caps)) if caps else None,
                       "mean_dwell_minus_best_fixed": sum(dlt) / len(dlt) if dlt else None,
                       "beats_best_fixed_cells": sum(1 for x in dlt if x > 0)}
    agg = {"version": "kt_train capture 1.0 (2027-01-02)", "split": "validation (test NOT opened)",
           "rows": rows, "summary": summary}
    out = Path(out_dir)
    (out / "CAPTURE.json").write_text(json.dumps(agg, indent=1) + "\n", encoding="utf-8")
    L = ["# KYPO deployable learner: how much of the privileged ceiling it captures", "",
         f"{agg['version']}. Split: {agg['split']}. Arm NoHistory (no encoder). "
         "capture = (learner_dwell - best_fixed) / (clairvoyant_coord - best_fixed), on validation.", "",
         "| learner | cells | mean capture | mean dwell - best_fixed | cells beating best_fixed |",
         "|---|---|---|---|---|"]
    for lr, s in sorted(summary.items()):
        mc = "-" if s["mean_capture_fraction"] is None else f"{s['mean_capture_fraction']:+.3f}"
        md = "-" if s["mean_dwell_minus_best_fixed"] is None else f"{s['mean_dwell_minus_best_fixed']:+.3f}"
        L.append(f"| {lr} | {s['cells']} | {mc} | {md} | {s['beats_best_fixed_cells']}/{s['cells']} |")
    L += ["", "| fold | learner | seed | learner dwell | best_fixed | clairvoyant_coord | capture |",
          "|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda x: (x["fold"], x["learner"], x["seed"])):
        cap = "-" if r["capture_fraction"] is None else f"{r['capture_fraction']:+.3f}"
        L.append(f"| {r['fold']} | {r['learner']} | {r['seed']} | {r['best_validation_dwell']:.3f} | "
                 f"{r['val_best_fixed']:.3f} | {r['val_clairvoyant_coord']:.3f} | {cap} |")
    L += ["", "MAPPO has a central critic (coordination); IPPO does not. capture ~ 0 means the deployable learner does "
          "not reach the privileged ceiling (as on CasinoLimit).", ""]
    (out / "CAPTURE.md").write_text("\n".join(L), encoding="utf-8")
    return agg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--fold", default=None)
    ap.add_argument("--learner", default="MAPPO", choices=["MAPPO", "IPPO"])
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--env-steps", type=int, default=500_000)
    ap.add_argument("--device", default="cpu", choices=["cpu", "cuda"])
    ap.add_argument("--out", default=str(HERE / "results_learner"))
    ap.add_argument("--capture", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    if a.smoke:
        t0 = time.time()
        for lr in ("MAPPO", "IPPO"):
            o = run_fold("K1", lr, 0, a.env_steps, "cpu", a.out, smoke=True)
            print(f"smoke {lr}: best_val_dwell {o['best_validation_dwell']} ({o['wall_seconds']:.0f}s)")
        print(f"smoke ok ({time.time() - t0:.0f}s)")
        return 0
    if a.capture:
        agg = capture(a.out)
        print("capture:", {k: round(v["mean_capture_fraction"], 3) if v["mean_capture_fraction"] is not None else None
                           for k, v in agg["summary"].items()}, "->", Path(a.out) / "CAPTURE.md")
        return 0
    if a.fold:
        import torch
        if a.device == "cuda" and not torch.cuda.is_available():
            raise SystemExit("CUDA unavailable")
        o = run_fold(a.fold, a.learner, a.seed, a.env_steps, a.device, a.out, verbose=a.verbose)
        print(f"{a.fold} {a.learner} s{a.seed}: best_val_dwell {o['best_validation_dwell']:.3f} "
              f"[{o['wall_seconds']:.0f}s] -> {Path(a.out) / 'cells' / (a.fold + '_' + a.learner + '_s' + str(a.seed) + '.json')}")
        return 0
    ap.error("choose --smoke, --fold, or --capture")


if __name__ == "__main__":
    raise SystemExit(main())
