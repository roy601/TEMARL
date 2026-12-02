# -*- coding: utf-8 -*-
"""Protocol D1.2: train the comparator cells (Hawkeyes gated, Hawkeyes ungated, QMIX), test sealed.

From the repository root, one world per process (CasinoLimit needs its own process):

    python deception_comparison/frozen/d1_2/run_d12.py list --world camlds
    python deception_comparison/frozen/d1_2/run_d12.py run  --world camlds      --workers 20
    python deception_comparison/frozen/d1_2/run_d12.py run  --world casinolimit --workers 20

`run` refuses unless the protocol is frozen and unchanged (spec_d12.py). Finished cells are skipped; a cell
that started its test but did not finish stops with an error instead of playing it again (TEST_STARTED marker,
written before the first test episode). Failed workers are listed in results/<world>/FAILED_CELLS.txt and the
run exits with code 1.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
if (HERE / "hawkeyes_d12.py").exists():                       # the frozen copy: everything flat in HERE
    COMP = [HERE]
else:                                                         # the draft: the comparators' own folders
    _A = HERE.parent / "track_a_our_env"
    COMP = [_A, _A / "hawkeyes", _A / "qmix"]
for _p in reversed(COMP):
    sys.path.insert(1, str(_p))

ARMS = ("hawkeyes_gated", "hawkeyes_ungated", "qmix")
WORLDS = ("camlds", "casinolimit")
SEEDS = range(10)
ENV_STEPS = 2_000_000
REPEATS, VAL_SEED, TEST_SEED = 20, 100_000, 200_000          # D1.0 and CL-D1.0
TEST_SPLIT = "test"                                          # tests rehearse with "val"; never changed in a run
OUT = HERE / "results"


def world_folds(world):
    import common as CM
    if CM.WORLD != world:
        raise RuntimeError(f"world {world} is not the loaded one ({CM.WORLD})")
    if world == "camlds":
        import run_d1 as R
        return R.P.data.folds()
    import cl_world as C
    return C.folds()


def n_folds(world):
    return {"camlds": 32, "casinolimit": 5}[world]


def cell_dir(world, arm, fold_id, seed, out=None):
    return (out or OUT) / world / "cells" / arm / fold_id / f"s{seed}"


def specs(world, fold, split, seed, cfg):
    """D1.0's / CL-D1.0's spec builders, unchanged: `repeats` replays of each run, matched randomness."""
    base = {"val": VAL_SEED, "test": TEST_SEED}[split]
    if world == "camlds":
        import run_d1 as R
        return R.specs(R.P.runs(fold, split), base + seed, REPEATS, cfg)
    import cl_world as C
    return C.specs(C.runs(fold, split), base + seed, REPEATS)


def config(world):
    import common as CM
    if world == "camlds":
        import run_d1 as R
        return R.setting(None)[0], 64
    import cl_world as C
    import run_cl
    if not __import__("numpy").array_equal(CM.E.PAYOFF, C.PAYOFF):
        raise RuntimeError("CasinoLimit payoff table is not CL-D1.0's main table")
    return run_cl.setting("main"), C.MAX_STEPS


def train_arm(arm, train_runs, val_specs, cfg, seed, max_steps, env_steps):
    """-> (evaluation policy, training record, model state)."""
    if arm.startswith("hawkeyes"):
        import hawkeyes_d12 as H
        gated = arm == "hawkeyes_gated"
        res = H.train(train_runs, val_specs, cfg, seed, env_steps, max_steps, gated=gated)
        pol = H.HawkeyesPolicy(res["agents"], res["topology"], gated)
        rec = {"curve": res["curve"], "best_step": res["best_step"], "best_val": res["best_val"],
               "episodes": res["episodes"], "init_zones": res["init_zones"], "links": res["links"]}
        return pol, rec, res["agents"].state_dict()
    import qmix_d12 as Q
    res = Q.train(train_runs, val_specs, cfg, seed, env_steps, max_steps)
    best = max(res["curve"], key=lambda c: c["val_E1"]) if res["curve"] else None
    rec = {"curve": res["curve"], "best_step": res["best_step"],
           "best_val": {"E1": best["val_E1"], "P1": best["val_P1"]} if best else None, "episodes": res["episodes"]}
    return Q.QmixPolicy(res["agent"]), rec, res["agent"].state_dict()


def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=float), encoding="utf-8")
    os.replace(tmp, path)


def run_cell(world, arm, fold_index, seed, env_steps=ENV_STEPS, out=None):
    import torch
    import spec_d12
    import common as CM
    bad = spec_d12.check()
    if bad:
        raise SystemExit("refusing to run: " + "; ".join(bad))
    if world not in WORLDS or arm not in ARMS or seed not in SEEDS or not 0 <= fold_index < n_folds(world):
        raise SystemExit(f"not a D1.2 cell: {world}, {arm}, fold {fold_index}, seed {seed}")
    CM.load_world(world)
    fold = world_folds(world)[fold_index]
    dest = cell_dir(world, arm, fold["fold"], seed, out)
    if (dest / "result.json").exists():
        print(f"{world} {arm} {fold['fold']} s{seed}: already done")
        return
    if (dest / "sealed_test.json").exists() or (dest / "TEST_STARTED.json").exists():
        raise SystemExit(f"{dest}: the test was started but result.json is missing. Investigate; do not rerun.")
    torch.set_num_threads(1)
    t0 = time.time()
    cfg, max_steps = config(world)
    tr = (__import__("run_d1").P.runs(fold, "train") if world == "camlds"
          else __import__("cl_world").runs(fold, "train"))
    va = specs(world, fold, "val", seed, cfg)
    pol, rec, state = train_arm(arm, tr, va, cfg, seed, max_steps, env_steps)
    dest.mkdir(parents=True, exist_ok=True)
    torch.save(state, dest / "model.pt")
    write_json(dest / "TEST_STARTED.json", {"started": time.strftime("%Y-%m-%d %H:%M:%S")})   # before any test episode
    te = specs(world, fold, TEST_SPLIT, seed, cfg)
    rows = CM.evaluate(pol, te, cfg, max_steps)
    blob = json.dumps({"test": rows}, sort_keys=True, default=float).encode("utf-8")
    tmp = dest / "sealed_test.json.tmp"
    tmp.write_bytes(blob)
    os.replace(tmp, dest / "sealed_test.json")
    write_json(dest / "result.json", {
        "protocol": "D1.2", "world": world, "arm": arm, "fold": fold["fold"], "family": fold.get("family"),
        "seed": seed, "env_steps": env_steps, "val_seed": VAL_SEED + seed, "test_seed": TEST_SEED + seed,
        "eval_repeats": REPEATS, "test_split": TEST_SPLIT, "env_config": cfg.to_dict(), **rec,
        "sealed_test_sha256": hashlib.sha256(blob).hexdigest(), "test_episodes": len(rows),
        "spec_sha256": hashlib.sha256(spec_d12.SPEC.read_bytes()).hexdigest(),
        "torch": torch.__version__, "seconds": round(time.time() - t0, 1)})
    print(f"{world} {arm} {fold['fold']} s{seed}: done in {(time.time() - t0) / 60:.1f} min; best validation "
          f"{rec['best_val']} (test sealed)", flush=True)


def jobs(world):
    return [(arm, f, s) for s in SEEDS for f in range(n_folds(world)) for arm in ARMS]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["list", "cell", "run"])
    ap.add_argument("--world", choices=WORLDS, required=True)
    ap.add_argument("--arm", choices=ARMS)
    ap.add_argument("--fold", type=int)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--workers", type=int, default=20)
    a = ap.parse_args()
    if a.stage == "cell":
        if a.arm is None or a.fold is None or a.seed is None:
            raise SystemExit("cell needs --arm, --fold and --seed")
        run_cell(a.world, a.arm, a.fold, a.seed)
        return
    import common as CM
    CM.load_world(a.world)
    folds = world_folds(a.world)
    todo = [(arm, f, s) for arm, f, s in jobs(a.world)
            if not (cell_dir(a.world, arm, folds[f]["fold"], s) / "result.json").exists()]
    if a.stage == "list":
        print(f"{a.world}: {len(jobs(a.world))} cells, {len(jobs(a.world)) - len(todo)} done, {len(todo)} to do")
        return
    import spec_d12
    bad = spec_d12.check()
    if bad:
        raise SystemExit("refusing to run: " + "; ".join(bad))
    running, queue, failed = [], list(todo), []
    while queue or running:
        while queue and len(running) < a.workers:
            arm, f, s = queue.pop(0)
            running.append(((arm, f, s), subprocess.Popen([sys.executable, "-W", "ignore", __file__, "cell",
                                                           "--world", a.world, "--arm", arm, "--fold", str(f),
                                                           "--seed", str(s)])))
        time.sleep(5)
        still = []
        for job, p in running:
            if p.poll() is None:
                still.append((job, p))
            elif p.returncode != 0:
                failed.append(f"{job[0]} fold {job[1]} seed {job[2]}: exit code {p.returncode}")
        running = still
    if failed:
        log = OUT / a.world / "FAILED_CELLS.txt"
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as fh:
            fh.write("".join(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {x}\n" for x in failed))
    left = [j for j in jobs(a.world) if not (cell_dir(a.world, j[0], folds[j[1]]["fold"], j[2]) / "result.json").exists()]
    print(f"{a.world}: all cells finished (test sealed)" if not left else
          f"{len(left)} cells missing; {len(failed)} workers failed (see FAILED_CELLS.txt)")
    if left or failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
