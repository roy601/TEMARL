# -*- coding: utf-8 -*-
"""Train the ASD-TGXAI adapted baseline on frozen CAM-LDS and compare it.

Run from the repository root:
  python deception_comparison/adapted/asd_tgxai/run_asd_tgxai.py smoke
  python deception_comparison/adapted/asd_tgxai/run_asd_tgxai.py list
  python deception_comparison/adapted/asd_tgxai/run_asd_tgxai.py run --device cuda --workers 2
  python deception_comparison/adapted/asd_tgxai/run_asd_tgxai.py compare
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
import asd_tgxai_adapter as A  # noqa: E402

SEEDS = range(10)
N_FOLDS = 32
ENV_STEPS = 2_000_000
OUT = HERE / "results"
METHOD = "ASD-TGXAI adapted to TEMARL CAM-LDS (not an exact reproduction)"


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
             test=True, predictor_updates=None):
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
    result = A.train(E, CM.evaluate, CM.summary, fold, train_runs, val_specs, cfg,
                     seed, env_steps, max_steps, device=device,
                     predictor_updates=predictor_updates)
    dest.mkdir(parents=True, exist_ok=True)
    torch.save({
        "predictor_state": result.predictor_state,
        "adjacency": result.adjacency,
        "q_table": result.q_table,
        "paper_hp": A.PAPER_HP,
        "adapted_hp": A.ADAPTED_HP,
        "joint_actions": A.all_joint_actions(E),
    }, dest / "model.pt")
    rec = {
        "method": METHOD,
        "paper_doi": "10.1016/j.asej.2026.104061",
        "world": "camlds", "fold": fold["fold"], "family": fold.get("family"), "seed": seed,
        "env_steps": env_steps,
        "budget_note": "2M TEMARL-matched environment interactions; paper gives no comparable step budget",
        "paper_hp": A.PAPER_HP, "adapted_hp": A.ADAPTED_HP,
        "architecture": "TGXAI 2-layer causal Transformer + 2-layer GCN; ASREF PSO + Q-learning + DE",
        "predictor": result.predictor,
        "q_states": A.N_Q_STATES,
        "joint_actions": int(len(A.all_joint_actions(E))),
        "best_step": result.best_step, "best_val": result.best_val, "curve": result.curve,
        "episodes": result.episodes, "final_epsilon": result.epsilon,
        "val_seed": RD.VAL_SEED + seed, "test_seed": RD.TEST_SEED + seed,
        "eval_repeats": RD.REPEATS, "env_config": cfg.to_dict(), "device": device,
        "torch": torch.__version__,
    }
    if test:
        write_json(dest / "TEST_STARTED.json", {"started": time.strftime("%Y-%m-%d %H:%M:%S")})
        policy = A.ASDTGXAIPolicy(E, result.predictor_state, result.adjacency,
                                  result.q_table, seed, device=device)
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


def adapted_rows(fold_id, seed):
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
    _, folds = load_camlds()
    sys.path.insert(0, str(CM.REPO / "camlds_real_full_arch"))
    import evaluate_d1 as ED
    groups = {
        "primary": [f for f in folds if f.get("family") == "variant_held_out"],
        "unseen": [f for f in folds if f.get("family") != "variant_held_out"],
    }
    methods = ("TEMARL", "NoHistory", "ASD-TGXAI")
    vals = {g: {(a, m): {} for a in methods for m in ("E1", "P1")} for g in groups}
    for group, fs in groups.items():
        for fold in fs:
            for method in methods:
                by_seed = {}
                for seed in SEEDS:
                    by_seed[seed] = (adapted_rows(fold["fold"], seed) if method == "ASD-TGXAI" else
                                     read_temarl_rows(fold["fold"], seed,
                                                      "allpos" if method == "TEMARL" else "NoHistory"))
                pr = ED.per_run(by_seed)
                for metric in ("E1", "P1"):
                    vals[group][(method, metric)].update(pr[metric])
    if len(vals["primary"][("ASD-TGXAI", "E1")]) != 29:
        raise RuntimeError("primary comparison must contain 29 paired CAM-LDS test runs")

    report = {"method": METHOD, "primary_units": 29, "seeds": list(SEEDS), "repeats": RD.REPEATS}
    lines = ["ASD-TGXAI adapted baseline vs TEMARL on CAM-LDS",
             "Same frozen environment, folds, observations, seeds, 2M-step budget and test episodes; simulation only.", ""]
    for group in ("primary", "unseen"):
        lines.append(f"{group} ({'post-hoc paired comparison' if group == 'primary' else 'descriptive only'}):")
        means = {a: {m: float(np.mean(list(vals[group][(a, m)].values())))
                     for m in ("E1", "P1")} for a in methods}
        for a in methods:
            lines.append(f"  {a:11s} E1={means[a]['E1']:.3f}  P1={means[a]['P1']:.3f}")
        contrasts = [{"comparison": "TEMARL - ASD-TGXAI", "outcome": m,
                      **ED.contrast(vals[group][("TEMARL", m)], vals[group][("ASD-TGXAI", m)])}
                     for m in ("E1", "P1")]
        if group == "primary":
            adjusted = ED.holm([x["p"] if x["p"] is not None else 1.0 for x in contrasts])
            for x, ph in zip(contrasts, adjusted):
                x["p_holm"] = ph
                x["verdict"] = ("TEMARL higher" if ph < 0.05 and x["ci"][0] > 0 else
                                "ASD-TGXAI higher" if ph < 0.05 and x["ci"][1] < 0 else
                                "no difference shown")
        for x in contrasts:
            suffix = f" Holm p={x['p_holm']:.4g}, {x['verdict']}" if group == "primary" else ""
            lines.append(f"  {x['comparison']} {x['outcome']}: {x['mean']:+.3f} "
                         f"[{x['ci'][0]:+.3f}, {x['ci'][1]:+.3f}], n={x['n_runs']}{suffix}")
        report[group] = {"means": means, "contrasts": contrasts}
        lines.append("")
    lines += ["Important: this is an adapted baseline, not a reproduction of the paper's Dionaea results.",
              "Paper-unstated architecture/action details are fixed in README.md and PROTOCOL.md."]
    write_json(OUT / "COMPARISON_CAM_LDS.json", report)
    (OUT / "COMPARISON_CAM_LDS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def smoke():
    E, folds = load_camlds()
    model = A.TGXAINet(len(E.LABELS), E.N_AGENTS)
    assert model(torch.zeros(2, 16, len(E.LABELS)), torch.ones(2, 16),
                 torch.tensor([0, -1]), torch.eye(E.N_AGENTS)).shape == (2, len(E.LABELS))
    out = Path(tempfile.mkdtemp(prefix="asd_tgxai_smoke_"))
    run_cell(0, 0, env_steps=200, device="cpu", out=out, test=True, predictor_updates=4)
    results = list(out.rglob("result.json"))
    sealed = list(out.rglob("sealed_test.json"))
    if len(results) != 1 or len(sealed) != 1:
        raise RuntimeError("smoke cell did not finish and seal exactly one test output")
    rec = json.loads(results[0].read_text(encoding="utf-8"))
    blob = sealed[0].read_bytes()
    if hashlib.sha256(blob).hexdigest() != rec.get("sealed_test_sha256"):
        raise RuntimeError("smoke test seal does not match its recorded SHA-256")
    checkpoint = torch.load(results[0].with_name("model.pt"), map_location="cpu", weights_only=False)
    reloaded = A.ASDTGXAIPolicy(E, checkpoint["predictor_state"], checkpoint["adjacency"],
                                checkpoint["q_table"], seed=0, device="cpu")
    cfg, max_steps = RD.config("camlds")
    one_val = RD.specs("camlds", folds[0], "val", 0, cfg)[:1]
    if len(CM.evaluate(reloaded, one_val, cfg, max_steps)) != 1:
        raise RuntimeError("reloaded smoke policy did not evaluate exactly one episode")
    print("SMOKE PASS: TGXAI, ASREF, CAM-LDS adapter, training, test sealing and reload path")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["smoke", "list", "cell", "run", "compare"])
    ap.add_argument("--fold", type=int)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--workers", type=int, default=2)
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
    print(f"CAM-LDS ASD-TGXAI: {len(jobs())} cells, {len(jobs())-len(todo)} done, {len(todo)} remaining")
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
    print("All 320 ASD-TGXAI cells finished. Run the compare stage.")


if __name__ == "__main__":
    main()

