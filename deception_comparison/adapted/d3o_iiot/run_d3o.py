# -*- coding: utf-8 -*-
"""Train adapted D3O-IIoT on frozen CAM-LDS and compare with TEMARL D1.0.

Run from repository root:
  python deception_comparison/adapted/d3o_iiot/run_d3o.py smoke
  python deception_comparison/adapted/d3o_iiot/run_d3o.py list
  python deception_comparison/adapted/d3o_iiot/run_d3o.py run --device cuda --workers 4
  python deception_comparison/adapted/d3o_iiot/run_d3o.py compare
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
DC = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(DC / "track_a_our_env"))
sys.path.insert(2, str(DC / "d1_2"))
import common as CM  # noqa: E402
import run_d12 as RD  # noqa: E402
import d3o_adapter as D  # noqa: E402

SEEDS = range(10)
N_FOLDS = 32
ENV_STEPS = 2_000_000
OUT = HERE / "results"
METHOD = "D3O-IIoT adapted to TEMARL CAM-LDS (not an exact reproduction)"


def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=float), encoding="utf-8")
    os.replace(tmp, path)


def cell_dir(fold_id, seed, out=None):
    return (out or OUT) / "cells" / fold_id / f"s{seed}"


def load_camlds():
    CM.load_world("camlds")
    folds = RD.world_folds("camlds")
    if len(folds) != N_FOLDS:
        raise RuntimeError(f"expected {N_FOLDS} frozen CAM-LDS folds, found {len(folds)}")
    return CM.E, folds


def resolved_device(name):
    if name == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if name == "cuda" and not torch.cuda.is_available():
        raise SystemExit("--device cuda requested, but CUDA is unavailable")
    return name


def run_cell(fold_index: int, seed: int, env_steps=ENV_STEPS, device="cpu", out=None,
             test=True):
    E, folds = load_camlds()
    if seed not in SEEDS or not 0 <= fold_index < N_FOLDS:
        raise SystemExit(f"not a declared cell: fold={fold_index}, seed={seed}")
    fold = folds[fold_index]
    dest = cell_dir(fold["fold"], seed, out)
    if (dest / "result.json").exists():
        print(f"{fold['fold']} s{seed}: already done", flush=True)
        return
    if (dest / "TEST_STARTED.json").exists() or (dest / "sealed_test.json").exists():
        raise SystemExit(f"{dest}: test started but result is incomplete; investigate, do not overwrite")
    t0 = time.time()
    device = resolved_device(device)
    torch.set_num_threads(1)
    cfg, max_steps = RD.config("camlds")
    import run_d1
    train_runs = run_d1.P.runs(fold, "train")
    val_specs = RD.specs("camlds", fold, "val", seed, cfg)
    result = D.train(E, CM.evaluate, CM.summary, train_runs, val_specs, cfg,
                     seed, env_steps, max_steps, device=device)
    dest.mkdir(parents=True, exist_ok=True)
    torch.save({"model": result.state_dict, "state_schema": D.STATE_SCHEMA,
                "paper_actions": D.PAPER_ACTIONS, "temarl_action_ids": D.temarl_action_map(E)},
               dest / "model.pt")
    rec = {
        "method": METHOD, "paper_doi": "10.1038/s41598-025-33426-4",
        "world": "camlds", "fold": fold["fold"], "family": fold.get("family"), "seed": seed,
        "env_steps": env_steps, "paper_budget_steps_max": 40_000,
        "budget_note": "2M TEMARL-matched steps; paper used 200 episodes x at most 200 steps",
        "architecture": "22-128-64 shared; 64-32-1 value; 64-32-5 advantage",
        "parameters": 15_558, "hp": D.HP, "reward_weights": D.REWARD_WEIGHTS,
        "state_schema": D.STATE_SCHEMA, "paper_actions": D.PAPER_ACTIONS,
        "temarl_actions": [E.ACTIONS[i] for i in D.temarl_action_map(E)],
        "best_step": result.best_step, "best_val": result.best_val, "curve": result.curve,
        "episodes": result.episodes, "updates": result.updates, "final_epsilon": result.epsilon,
        "val_seed": RD.VAL_SEED + seed, "test_seed": RD.TEST_SEED + seed,
        "eval_repeats": RD.REPEATS, "env_config": cfg.to_dict(), "device": device,
        "torch": torch.__version__,
    }
    if test:
        write_json(dest / "TEST_STARTED.json", {"started": time.strftime("%Y-%m-%d %H:%M:%S")})
        policy = D.D3OPolicy(E, result.state_dict, device=device)
        test_specs = RD.specs("camlds", fold, "test", seed, cfg)
        rows = CM.evaluate(policy, test_specs, cfg, max_steps)
        blob = json.dumps({"test": rows}, sort_keys=True, default=float).encode("utf-8")
        tmp = dest / "sealed_test.json.tmp"
        tmp.write_bytes(blob)
        os.replace(tmp, dest / "sealed_test.json")
        rec["sealed_test_sha256"] = hashlib.sha256(blob).hexdigest()
        rec["test_episodes"] = len(rows)
    rec["seconds"] = round(time.time() - t0, 1)
    write_json(dest / "result.json", rec)
    print(f"{fold['fold']} s{seed}: {rec['seconds']/60:.1f} min; best validation {result.best_val}", flush=True)


def jobs():
    return [(f, s) for s in SEEDS for f in range(N_FOLDS)]


def read_temarl_rows(fold_id, seed, arm):
    sys.path.insert(0, str(CM.REPO / "camlds_real_full_arch"))
    import evaluate_d1 as ED
    d = (CM.REPO / "camlds_real_full_arch" / "results_d1" / "main" / "cells" /
         arm / fold_id / f"s{seed}" / "MAPPO")
    res, sealed = ED.read_sealed(d)
    cfg, _ = RD.config("camlds")
    if (res["test_seed"] != RD.TEST_SEED + seed or res["eval_repeats"] != RD.REPEATS
            or res["arm"] != arm or res["learner"] != "MAPPO"
            or res["env_config"] != cfg.to_dict() or str(res["fold"]) != str(fold_id)
            or res["seed"] != seed):
        raise RuntimeError(f"{d}: not the matching frozen D1.0 {arm}/MAPPO cell")
    return sealed["test"]


def _d3o_rows(fold_id, seed):
    dest = cell_dir(fold_id, seed)
    result = json.loads((dest / "result.json").read_text(encoding="utf-8"))
    blob = (dest / "sealed_test.json").read_bytes()
    if hashlib.sha256(blob).hexdigest() != result["sealed_test_sha256"]:
        raise RuntimeError(f"test hash mismatch: {dest}")
    if (result["fold"] != fold_id or result["seed"] != seed or result["env_steps"] != ENV_STEPS
            or result["eval_repeats"] != RD.REPEATS or result["test_seed"] != RD.TEST_SEED + seed):
        raise RuntimeError(f"cell identity mismatch: {dest}")
    return json.loads(blob)["test"]


def compare():
    E, folds = load_camlds()
    sys.path.insert(0, str(CM.REPO / "camlds_real_full_arch"))
    import evaluate_d1 as ED
    groups = {
        "primary": [f for f in folds if f.get("family") == "variant_held_out"],
        "unseen": [f for f in folds if f.get("family") != "variant_held_out"],
    }
    methods = ("TEMARL", "NoHistory", "D3O")
    vals = {g: {(a, m): {} for a in methods for m in ("E1", "P1")} for g in groups}
    for group, fs in groups.items():
        for fold in fs:
            for method in methods:
                by_seed = {}
                for seed in SEEDS:
                    by_seed[seed] = (_d3o_rows(fold["fold"], seed) if method == "D3O" else
                                     read_temarl_rows(fold["fold"], seed,
                                                      "allpos" if method == "TEMARL" else "NoHistory"))
                pr = ED.per_run(by_seed)
                for metric in ("E1", "P1"):
                    vals[group][(method, metric)].update(pr[metric])
    if len(vals["primary"][("D3O", "E1")]) != 29:
        raise RuntimeError("primary comparison must contain 29 paired CAM-LDS test runs")

    report = {"method": METHOD, "primary_units": 29, "seeds": list(SEEDS), "repeats": RD.REPEATS}
    lines = ["D3O-IIoT adapted baseline vs TEMARL on CAM-LDS",
             "Same frozen environment, folds, seeds, 2M-step budget and test episodes; simulation only.", ""]
    for group in ("primary", "unseen"):
        lines.append(f"{group} ({'confirmatory comparison mechanics; baseline added post-hoc' if group == 'primary' else 'descriptive only'}):")
        means = {a: {m: float(np.mean(list(vals[group][(a, m)].values())))
                     for m in ("E1", "P1")} for a in methods}
        for a in methods:
            lines.append(f"  {a:9s} E1={means[a]['E1']:.3f}  P1={means[a]['P1']:.3f}")
        contrasts = [{"comparison": "TEMARL - D3O", "outcome": m,
                      **ED.contrast(vals[group][("TEMARL", m)], vals[group][("D3O", m)])}
                     for m in ("E1", "P1")]
        if group == "primary":
            adjusted = ED.holm([x["p"] if x["p"] is not None else 1.0 for x in contrasts])
            for x, ph in zip(contrasts, adjusted):
                x["p_holm"] = ph
                x["verdict"] = ("TEMARL higher" if ph < 0.05 and x["ci"][0] > 0 else
                                "D3O higher" if ph < 0.05 and x["ci"][1] < 0 else
                                "no difference shown")
        for x in contrasts:
            suffix = f" Holm p={x['p_holm']:.4g}, {x['verdict']}" if group == "primary" else ""
            lines.append(f"  {x['comparison']} {x['outcome']}: {x['mean']:+.3f} "
                         f"[{x['ci'][0]:+.3f}, {x['ci'][1]:+.3f}], n={x['n_runs']}{suffix}")
        report[group] = {"means": means, "contrasts": contrasts}
        lines.append("")
    lines += ["Important: D3O is an adapted baseline, not a reproduction. Its original IIoT state, benign",
              "traffic, action transitions and node isolation are unavailable in CAM-LDS. The adapter and",
              "assumptions were fixed in README.md before these results were produced."]
    write_json(OUT / "COMPARISON_CAM_LDS.json", report)
    (OUT / "COMPARISON_CAM_LDS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def smoke():
    E, _ = load_camlds()
    model = D.DuelingDQN()
    assert D.parameter_count(model) == 15_558
    out = Path(tempfile.mkdtemp(prefix="d3o_smoke_"))
    run_cell(0, 0, env_steps=500, device="cpu", out=out, test=False)
    if not any(out.rglob("result.json")):
        raise RuntimeError("smoke cell did not finish")
    print("SMOKE PASS: architecture, CAM-LDS adapter and tiny training cell")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["smoke", "list", "cell", "run", "compare"])
    ap.add_argument("--fold", type=int)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    ap.add_argument("--env-steps", type=int, default=ENV_STEPS)
    a = ap.parse_args()
    if a.stage == "smoke":
        smoke(); return
    if a.stage == "cell":
        if a.fold is None or a.seed is None:
            raise SystemExit("cell requires --fold and --seed")
        run_cell(a.fold, a.seed, a.env_steps, a.device); return
    if a.stage == "compare":
        compare(); return
    _, folds = load_camlds()
    todo = [(f, s) for f, s in jobs()
            if not (cell_dir(folds[f]["fold"], s) / "result.json").exists()]
    print(f"CAM-LDS D3O: {len(jobs())} cells, {len(jobs())-len(todo)} done, {len(todo)} remaining")
    if a.stage == "list":
        return
    device = resolved_device(a.device)
    env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    queue, running, failed = list(todo), [], []
    while queue or running:
        while queue and len(running) < a.workers:
            f, s = queue.pop(0)
            cmd = [sys.executable, "-W", "ignore", __file__, "cell", "--fold", str(f),
                   "--seed", str(s), "--env-steps", str(a.env_steps), "--device", device]
            running.append(((f, s), subprocess.Popen(cmd, env=env)))
        time.sleep(3)
        live = []
        for job, proc in running:
            if proc.poll() is None:
                live.append((job, proc))
            elif proc.returncode != 0:
                failed.append(job)
        running = live
    left = [(f, s) for f, s in jobs()
            if not (cell_dir(folds[f]["fold"], s) / "result.json").exists()]
    if left:
        write_json(OUT / "FAILED_CELLS.json", {"missing": left, "failed": failed})
        raise SystemExit(f"{len(left)} cells missing; rerun the same command to resume")
    print("All 320 D3O cells finished. Run the compare stage.")


if __name__ == "__main__":
    main()

