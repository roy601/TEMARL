# -*- coding: utf-8 -*-
"""Protocol IDEA03-CADO 1.0: train the 20 cells (TEMARL, NoHistory x training seeds 0-9), test sealed.

Run with this folder's venv, from the repository root:

    PY=deception_comparison/track_b_their_env/cado_sim/venv/Scripts/python.exe
    $PY deception_comparison/track_b_their_env/cado_sim/run_cado.py list
    $PY deception_comparison/track_b_their_env/cado_sim/run_cado.py run --workers 8

`run` refuses unless the protocol is frozen and unchanged (spec_cado.py). Finished cells are skipped, so a
stopped run continues where it stopped. Each cell writes result.json (validation only) and
sealed_test.json (CADO's evaluation episodes; only its SHA-256 is in result.json); models stay local (.pt).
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
OUT = HERE / "results"
ARMS = ("temarl", "nohistory")
SEEDS = range(10)
ENV_STEPS = 2_000_000


def cell_dir(arm, seed, out=None):
    return (out or OUT) / "cells" / arm / f"s{seed}"


def jobs():
    return [(a, s) for s in SEEDS for a in ARMS]


def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=float), encoding="utf-8")
    os.replace(tmp, path)


def run_cell(arm: str, seed: int, env_steps: int = ENV_STEPS, out: Path = None):
    import torch
    import spec_cado
    import cado_temarl as C
    bad = spec_cado.check()
    if bad:
        raise SystemExit("refusing to run: " + "; ".join(bad))
    if arm not in ARMS or seed not in SEEDS:
        raise SystemExit(f"cell must be one of {ARMS} x seeds {list(SEEDS)}, got {arm!r}, {seed!r}")
    dest = cell_dir(arm, seed, out)
    if (dest / "result.json").exists():
        print(f"{arm} s{seed}: already done")
        return
    if (dest / "sealed_test.json").exists():
        # the evaluation episodes were played but the cell did not finish: never play them again silently
        raise SystemExit(f"{dest}: sealed_test.json exists without result.json. Investigate; do not rerun.")
    torch.set_num_threads(1)
    t0 = time.time()
    enc, enc_info = (C.pretrain_encoder(seed) if arm == "temarl" else (None, None))
    res = C.train(seed, env_steps, enc, use_history=(arm == "temarl"))
    agent = C.Agent(res["net"], enc, arm == "temarl")
    primary = C.evaluate(agent, C.EVAL_SEEDS, allow_eval_seeds=True)
    ood = C.evaluate(agent, C.EVAL_SEEDS, ood=True, allow_eval_seeds=True)
    blob = json.dumps({"primary": primary, "ood": ood}, sort_keys=True, default=float).encode("utf-8")
    dest.mkdir(parents=True, exist_ok=True)
    torch.save(res["net"].state_dict(), dest / "net.pt")
    if enc is not None:
        torch.save(enc.state_dict(), dest / "encoder.pt")
    tmp = dest / "sealed_test.json.tmp"
    tmp.write_bytes(blob)
    os.replace(tmp, dest / "sealed_test.json")          # sealed output complete, then the cell's record
    write_json(dest / "result.json", {
        "protocol": "IDEA03-CADO 1.0", "arm": arm, "seed": seed, "env_steps": env_steps,
        "curve": res["curve"], "best_step": res["best_step"], "best_val_utility": res["best_val_utility"],
        "encoder": enc_info, "sealed_test_sha256": hashlib.sha256(blob).hexdigest(),
        "episodes_sealed": {"primary": len(primary), "ood": len(ood)},
        "spec_sha256": hashlib.sha256(spec_cado.SPEC.read_bytes()).hexdigest(),
        "torch": torch.__version__, "seconds": round(time.time() - t0, 1)})
    print(f"{arm} s{seed}: done in {(time.time() - t0) / 60:.1f} min; best validation utility "
          f"{res['best_val_utility']:.4f} (test sealed)", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["list", "cell", "run"])
    ap.add_argument("--arm", choices=ARMS)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    todo = [(arm, s) for arm, s in jobs() if not (cell_dir(arm, s) / "result.json").exists()]
    if a.stage == "list":
        print(f"{len(jobs())} cells, {len(jobs()) - len(todo)} done, {len(todo)} to do")
        return
    if a.stage == "cell":
        if a.arm is None or a.seed is None:
            raise SystemExit("cell needs --arm and --seed")
        run_cell(a.arm, a.seed)
        return
    import spec_cado
    bad = spec_cado.check()
    if bad:
        raise SystemExit("refusing to run: " + "; ".join(bad))
    running, queue = [], list(todo)
    while queue or running:
        while queue and len(running) < a.workers:
            arm, s = queue.pop(0)
            running.append(subprocess.Popen([sys.executable, "-W", "ignore", __file__, "cell", "--arm", arm,
                                             "--seed", str(s)]))
        time.sleep(5)
        running = [p for p in running if p.poll() is None]
    left = [(arm, s) for arm, s in jobs() if not (cell_dir(arm, s) / "result.json").exists()]
    print("all 20 cells finished (test sealed)" if not left else f"{len(left)} cells missing: {left}")


if __name__ == "__main__":
    main()
