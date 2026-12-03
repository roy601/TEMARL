# -*- coding: utf-8 -*-
"""Adapted Lin et al. 2026 in TEMARL's common environment: train, test, and compare with TEMARL.

TEMARL is NOT retrained: its already-trained main cells (allpos, MAPPO) and their test episodes are read
from D1.0 (CAM-LDS) and CL-D1.0 (CasinoLimit). Lin runs on the same folds, seeds 0-9, 2,000,000
environment steps, validation seed 100000+s and test seed 200000+s, 20 repeats per run.

From the repository root (one world per process; CasinoLimit needs its own):

    python deception_comparison/adapted/lin2026/run_lin.py list    --world camlds
    python deception_comparison/adapted/lin2026/run_lin.py run     --world camlds      --workers 20
    python deception_comparison/adapted/lin2026/run_lin.py run     --world casinolimit --workers 20
    python deception_comparison/adapted/lin2026/run_lin.py compare --world camlds
    python deception_comparison/adapted/lin2026/run_lin.py compare --world casinolimit
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DC = HERE.parents[1]                                   # deception_comparison/
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(DC / "track_a_our_env"))
sys.path.insert(2, str(DC / "d1_2"))
import common as CM  # noqa: E402
import run_d12 as RD  # noqa: E402  (fold lists, environment setting and spec builders, unchanged)
import lin_adapter as L  # noqa: E402

WORLDS = ("camlds", "casinolimit")
SEEDS = range(10)
ENV_STEPS = 2_000_000
OUT = HERE / f"results_v{L.VERSION}"            # results/ holds v1.0 (superseded, kept as a record)


def cell_dir(world, fold_id, seed, out=None):
    return (out or OUT) / world / "cells" / fold_id / f"s{seed}"


def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=float), encoding="utf-8")
    os.replace(tmp, path)


def run_cell(world, fold_index, seed, env_steps=ENV_STEPS, out=None, test=True):
    CM.load_world(world)
    E = CM.E
    fold = RD.world_folds(world)[fold_index]
    dest = cell_dir(world, fold["fold"], seed, out)
    if (dest / "result.json").exists():
        print(f"{world} {fold['fold']} s{seed}: already done")
        return
    t0 = time.time()
    cfg, max_steps = RD.config(world)
    tr = (__import__("run_d1").P.runs(fold, "train") if world == "camlds"
          else __import__("cl_world").runs(fold, "train"))
    va = RD.specs(world, fold, "val", seed, cfg)
    res = L.train(E, CM.evaluate, CM.summary, tr, va, cfg, seed, env_steps, max_steps)
    pol = L.LinPolicy(E, res["Q"], res["mapper"])
    dest.mkdir(parents=True, exist_ok=True)
    np.save(dest / "q_table.npy", res["Q"])
    rec = {"method": "adapted Lin et al. 2026", "version": L.VERSION, "world": world, "fold": fold["fold"], "family": fold.get("family"),
           "seed": seed, "env_steps": env_steps, "hp": L.HP, "best_step": res["best_step"], "best_val": res["best_val"],
           "curve": res["curve"], "episodes": res["episodes"], "val_seed": RD.VAL_SEED + seed,
           "test_seed": RD.TEST_SEED + seed, "eval_repeats": RD.REPEATS, "env_config": cfg.to_dict()}
    if test:
        te = RD.specs(world, fold, "test", seed, cfg)
        rows = CM.evaluate(pol, te, cfg, max_steps)
        write_json(dest / "test_rows.json", {"test": rows})
        rec["test_summary"] = CM.summary(rows)
    rec["seconds"] = round(time.time() - t0, 1)
    write_json(dest / "result.json", rec)
    print(f"{world} {fold['fold']} s{seed}: {rec['seconds'] / 60:.1f} min, best validation {res['best_val']}", flush=True)


def jobs(world):
    return [(f, s) for s in SEEDS for f in range(RD.n_folds(world))]


# ── comparison with TEMARL's own (already opened) test episodes ──
def temarl_rows(world, fold_id, seed):
    sys.path.insert(0, str(CM.REPO / "camlds_real_full_arch"))
    import evaluate_d1 as ED
    if world == "camlds":
        d = CM.REPO / "camlds_real_full_arch" / "results_d1" / "main" / "cells" / "allpos" / fold_id / f"s{seed}" / "MAPPO"
    else:
        import run_cl
        d = run_cl.cell_dir(CM.REPO / "casinolimit_d1" / "results_cl", "main", run_cl.DEFAULT_NAME, "allpos",
                            fold_id, seed, "MAPPO")
    res, s = ED.read_sealed(d)                         # checks the file's SHA-256
    cfg, _ = RD.config(world)
    if (res["test_seed"] != RD.TEST_SEED + seed or res["eval_repeats"] != RD.REPEATS
            or res["arm"] != "allpos" or res["learner"] != "MAPPO" or res["env_config"] != cfg.to_dict()
            or str(res["fold"]) != str(fold_id) or res["seed"] != seed):
        raise RuntimeError(f"{d}: not TEMARL's main allpos/MAPPO cell with the same setting, test seed and repeats")
    return s["test"]


def compare(world):
    sys.path.insert(0, str(CM.REPO / "camlds_real_full_arch"))
    import evaluate_d1 as ED
    CM.load_world(world)
    folds = RD.world_folds(world)[:RD.n_folds(world)]
    outcomes = ("E1", "P1") if world == "camlds" else ("E1",)
    groups = {"primary": [f for f in folds if world == "casinolimit" or f["family"] == "variant_held_out"]}
    groups["unseen"] = [f for f in folds if f not in groups["primary"]]
    vals = {g: {(arm, m): {} for arm in ("TEMARL", "Lin") for m in outcomes} for g in groups}
    n_paired = [0]
    for g, fs in groups.items():
        for f in fs:
            for arm in ("TEMARL", "Lin"):
                by_seed = {}
                for s in SEEDS:
                    if arm == "TEMARL":
                        by_seed[s] = temarl_rows(world, f["fold"], s)
                    else:
                        p = cell_dir(world, f["fold"], s) / "test_rows.json"
                        if not p.exists():
                            raise SystemExit(f"missing Lin cell {p}")
                        rec = json.loads((p.parent / "result.json").read_text(encoding="utf-8"))
                        if rec.get("version") != L.VERSION or rec["env_steps"] != ENV_STEPS or rec["hp"] != L.HP:
                            raise RuntimeError(f"{p.parent}: not a full-budget version {L.VERSION} cell")
                        by_seed[s] = json.loads(p.read_text(encoding="utf-8"))["test"]
                        # the same test episodes as TEMARL, in the same order (run, scenario, horizon, P1 flag)
                        key = lambda rows: [(r["run"], r["scenario"], r["horizon"], r["p1"]) for r in rows]
                        if key(by_seed[s]) != key(temarl_rows(world, f["fold"], s)):
                            raise RuntimeError(f"{p.parent}: test episodes differ from TEMARL's")
                        n_paired[0] += len(by_seed[s])
                pr = ED.per_run(by_seed)
                for m in outcomes:
                    vals[g][(arm, m)].update(pr[m])
    n_units = len(vals["primary"][("TEMARL", "E1")])
    if list(SEEDS) == list(range(10)) and n_units != {"camlds": 29, "casinolimit": 114}[world]:
        raise RuntimeError(f"{n_units} primary units; expected 29 (CAM-LDS) or 114 (CasinoLimit)")
    lines = [f"Adapted Lin et al. 2026 (v{L.VERSION}) vs TEMARL, {world} (simulation; same folds, seeds 0-9, "
             f"20 repeats; {n_paired[0]} test episodes checked identical to TEMARL's)", ""]
    out = {"world": world, "version": L.VERSION, "paired_test_episodes": n_paired[0]}
    for g in ("primary", "unseen"):
        if not groups[g]:
            continue
        cs = [{"outcome": m, **ED.contrast(vals[g][("TEMARL", m)], vals[g][("Lin", m)])} for m in outcomes]
        if g == "primary":
            for c, ph in zip(cs, ED.holm([c["p"] if c["p"] is not None else 1.0 for c in cs])):
                c["p_holm"] = ph
                pos, neg = c["ci"][0] > 0, c["ci"][1] < 0
                ok = ph is not None and ph < 0.05
                c["verdict"] = ("TEMARL outperforms adapted Lin" if ok and pos else
                                "adapted Lin outperforms TEMARL" if ok and neg else "no difference shown")
        out[g] = cs
        lines.append(f"{g} folds ({'tested' if g == 'primary' else 'descriptive'}):")
        for c in cs:
            means = (np.mean(list(vals[g][('TEMARL', c['outcome'])].values())),
                     np.mean(list(vals[g][('Lin', c['outcome'])].values())))
            extra = f" p_holm={c['p_holm']:.4f} -> {c['verdict']}" if g == "primary" else ""
            lines.append(f"  {c['outcome']} TEMARL - Lin: {c['mean']:+.3f} [{c['ci'][0]:+.3f}, {c['ci'][1]:+.3f}] "
                         f"n={c['n_runs']}  (means {means[0]:.3f} vs {means[1]:.3f}){extra}")
        lines.append("")
    lines.append("TEMARL's test results were opened before this baseline was run (CAM-LDS 2026-11-22, "
                 "CasinoLimit 2026-12-01); Lin's settings come from the paper or TEMARL's defaults, never from test.")
    write_json(OUT / f"COMPARISON_{world}.json", out)
    (OUT / f"COMPARISON_{world}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["list", "cell", "run", "compare"])
    ap.add_argument("--world", choices=WORLDS, required=True)
    ap.add_argument("--fold", type=int)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--workers", type=int, default=20)
    ap.add_argument("--env-steps", type=int, default=ENV_STEPS)
    a = ap.parse_args()
    if a.stage == "cell":
        run_cell(a.world, a.fold, a.seed, a.env_steps)
        return
    if a.stage == "compare":
        compare(a.world)
        return
    CM.load_world(a.world)
    folds = RD.world_folds(a.world)
    todo = [(f, s) for f, s in jobs(a.world) if not (cell_dir(a.world, folds[f]["fold"], s) / "result.json").exists()]
    print(f"{a.world}: {len(jobs(a.world))} cells, {len(jobs(a.world)) - len(todo)} done, {len(todo)} to do", flush=True)
    if a.stage == "list":
        return
    env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    running, queue, failed = [], list(todo), []
    while queue or running:
        while queue and len(running) < a.workers:
            f, s = queue.pop(0)
            running.append(((f, s), subprocess.Popen([sys.executable, "-W", "ignore", __file__, "cell", "--world", a.world,
                                                      "--fold", str(f), "--seed", str(s),
                                                      "--env-steps", str(a.env_steps)], env=env)))
        time.sleep(3)
        still = []
        for job, p in running:
            if p.poll() is None:
                still.append((job, p))
            elif p.returncode != 0:
                failed.append(job)
        running = still
    left = [j for j in jobs(a.world) if not (cell_dir(a.world, folds[j[0]]["fold"], j[1]) / "result.json").exists()]
    print(f"{a.world}: all cells finished" if not left else f"{len(left)} cells missing; failed: {failed[:10]}")
    sys.exit(1 if left else 0)


if __name__ == "__main__":
    main()
