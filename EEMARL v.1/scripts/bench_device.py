# -*- coding: utf-8 -*-
"""Timing benchmark: choose the device and worker count BEFORE the full run. Not a result, writes nothing
under results_standalone/ except BENCH_<device>_w<workers>.json.

Each worker trains the same short real-size cell (full PPO batch: 64 envs x 64 steps x 4 agents, 10 epochs)
three times: U=2 and U=8 updates with one validation evaluation, and U=8 with two. From these:
  u = seconds per PPO update, v = seconds per validation evaluation, s = fixed setup.
Full cell estimate = s + 488 u + 11 v (10 validation checks + the final evaluation). All workers run at the
same time, so contention on the CPU / GPU is included.

  python scripts/bench_device.py --device cpu  --workers 20
  python scripts/bench_device.py --device cuda --workers 1
  python scripts/bench_device.py --device cuda --workers 8
"""
import argparse
import os
import shutil
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
N_UPDATES = 488
N_CELLS = 2880


def _one(arm, device, tmp):
    import torch
    from eemarl.device import configure
    configure(device)
    import helpers
    from eemarl import cells
    from eemarl.marl import trainer
    f = helpers.fold0()
    hp0 = dict(trainer.HP)
    per = hp0["n_envs"] * hp0["rollout_len"]
    times = {}
    for tag, upd, nev in (("u2e1", 2, 1), ("u8e1", 8, 1), ("u8e2", 8, 2)):
        out = Path(tmp) / tag
        t = time.perf_counter()
        cells.run_cell(arm, f, 0, device, out=out, env_steps=per * upd, repeats=cells.REPEATS,
                       hp=dict(hp0, n_evals=nev), enc_root=helpers.SMOKE / "encoders", test=False)
        if device == "cuda":
            torch.cuda.synchronize()
        times[tag] = time.perf_counter() - t
        shutil.rmtree(out, ignore_errors=True)
    u = (times["u8e1"] - times["u2e1"]) / 6
    v = max(times["u8e2"] - times["u8e1"], 0.0)
    s = max(times["u2e1"] - 2 * u - v, 0.0)
    return {"u_sec_per_update": u, "v_sec_per_validation": v, "setup_sec": s,
            "cell_min_estimate": (s + N_UPDATES * u + 11 * v) / 60, "raw": times}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="cuda", choices=["cpu", "cuda"])
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--arm", default="allpos_MAPPO",
                    help="allpos_MAPPO, lstm_MAPPO, gru_MAPPO, NoHistory_MAPPO, ... (arm names as in eemarl/arms.py)")
    a = ap.parse_args()
    from eemarl import paths
    from eemarl.device import preflight
    info = preflight(a.device)
    print("device:", info, flush=True)
    from eemarl import arms
    enc = arms.get(a.arm).encoder                              # KeyError/ValueError for an unknown arm
    if enc is not None:                                        # a small real encoder of THIS arm, trained once
        import helpers
        helpers.smoke_encoder(enc)
    tmp = tempfile.mkdtemp(prefix="eemarl_bench_")
    t = time.perf_counter()
    with ProcessPoolExecutor(max_workers=a.workers, mp_context=get_context("spawn")) as ex:
        res = list(ex.map(_one, [a.arm] * a.workers, [a.device] * a.workers,
                          [os.path.join(tmp, f"w{i}") for i in range(a.workers)]))
    shutil.rmtree(tmp, ignore_errors=True)
    cell = sum(r["cell_min_estimate"] for r in res) / len(res)
    rep = {"device": info, "workers": a.workers, "arm": a.arm, "per_worker": res,
           "cell_minutes_estimate": cell, "bench_wall_seconds": time.perf_counter() - t,
           "all_2880_cells_hours_estimate": N_CELLS * cell / a.workers / 60,
           "note": "timing only; RL cells of other arms differ slightly; encoder training not included"}
    paths.write_json(paths.RESULTS / f"BENCH_{a.device}_w{a.workers}.json", rep)
    print(f"{a.device} x {a.workers} workers: about {cell:.1f} min per cell, "
          f"about {rep['all_2880_cells_hours_estimate']:.0f} h for all {N_CELLS} RL cells")


if __name__ == "__main__":
    main()
