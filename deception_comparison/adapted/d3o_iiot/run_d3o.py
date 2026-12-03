# -*- coding: utf-8 -*-
"""Train adapted D3O-IIoT in TEMARL's frozen environment and compare with TEMARL's existing cells.

TEMARL is NOT retrained: its main allpos/MAPPO cells (and NoHistory/MAPPO as a reference) are read from
D1.0 (CAM-LDS) and CL-D1.0 (CasinoLimit). One world per process (CasinoLimit needs its own).

Run from repository root:
  python deception_comparison/adapted/d3o_iiot/run_d3o.py smoke   --world camlds
  python deception_comparison/adapted/d3o_iiot/run_d3o.py list    --world camlds
  python deception_comparison/adapted/d3o_iiot/run_d3o.py run     --world camlds      --device cuda --workers 4
  python deception_comparison/adapted/d3o_iiot/run_d3o.py run     --world casinolimit --device cuda --workers 4
  python deception_comparison/adapted/d3o_iiot/run_d3o.py compare --world camlds
  python deception_comparison/adapted/d3o_iiot/run_d3o.py compare --world casinolimit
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

WORLDS = ("camlds", "casinolimit")
SEEDS = range(10)
N_FOLDS = {"camlds": 32, "casinolimit": 5}
PRIMARY_UNITS = {"camlds": 29, "casinolimit": 114}
OUTCOMES = {"camlds": ("E1", "P1"), "casinolimit": ("E1",)}   # CasinoLimit has no P1 (CL-D1.0)
ENV_STEPS = 2_000_000
OUT = HERE / f"results_v{D.VERSION}"                           # results/ = v1.0 (never run; ignored)
METHOD = "D3O-IIoT adapted to TEMARL's environment (not an exact reproduction)"


def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=float), encoding="utf-8")
    os.replace(tmp, path)


def cell_dir(world, fold_id, seed, out=None):
    return (out or OUT) / world / "cells" / fold_id / f"s{seed}"


def load_world(world):
    CM.load_world(world)
    folds = RD.world_folds(world)[:RD.n_folds(world)]
    if len(folds) != N_FOLDS[world]:
        raise RuntimeError(f"expected {N_FOLDS[world]} frozen {world} folds, found {len(folds)}")
    return CM.E, folds


def load_camlds():                                  # kept for the tests
    return load_world("camlds")


def train_runs(world, fold):
    if world == "camlds":
        import run_d1
        return run_d1.P.runs(fold, "train")
    import cl_world
    return cl_world.runs(fold, "train")


def resolved_device(name):
    if name == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if name == "cuda" and not torch.cuda.is_available():
        raise SystemExit("--device cuda requested, but CUDA is unavailable")
    return name


def run_cell(world: str, fold_index: int, seed: int, env_steps=ENV_STEPS, device="cpu", out=None,
             test=True):
    E, folds = load_world(world)
    if seed not in SEEDS or not 0 <= fold_index < N_FOLDS[world]:
        raise SystemExit(f"not a declared cell: fold={fold_index}, seed={seed}")
    fold = folds[fold_index]
    dest = cell_dir(world, fold["fold"], seed, out)
    if (dest / "result.json").exists():
        print(f"{fold['fold']} s{seed}: already done", flush=True)
        return
    if (dest / "TEST_STARTED.json").exists() or (dest / "sealed_test.json").exists():
        raise SystemExit(f"{dest}: test started but result is incomplete; investigate, do not overwrite")
    t0 = time.time()
    device = resolved_device(device)
    torch.set_num_threads(1)
    cfg, max_steps = RD.config(world)
    val_specs = RD.specs(world, fold, "val", seed, cfg)
    result = D.train(E, CM.evaluate, CM.summary, train_runs(world, fold), val_specs, cfg,
                     seed, env_steps, max_steps, device=device)
    dest.mkdir(parents=True, exist_ok=True)
    torch.save({"model": result.state_dict, "state_schema": D.STATE_SCHEMA,
                "paper_actions": D.PAPER_ACTIONS, "temarl_action_ids": D.temarl_action_map(E)},
               dest / "model.pt")
    rec = {
        "method": METHOD, "version": D.VERSION, "paper_doi": "10.1038/s41598-025-33426-4",
        "world": world, "fold": fold["fold"], "family": fold.get("family"), "seed": seed,
        "env_steps": env_steps, "paper_budget_steps_max": 40_000,
        "budget_note": "2M TEMARL-matched steps; paper used 200 episodes x at most 200 steps",
        "architecture": "22-128-64 shared; 64-32-1 value; 64-32-5 advantage",
        "parameters": 15_558, "hp": D.HP, "reward_weights": D.REWARD_WEIGHTS,
        "state_schema": D.STATE_SCHEMA, "paper_actions": D.PAPER_ACTIONS, "ttl": list(D.TTL),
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
        test_specs = RD.specs(world, fold, "test", seed, cfg)
        rows = CM.evaluate(policy, test_specs, cfg, max_steps)
        blob = json.dumps({"test": rows}, sort_keys=True, default=float).encode("utf-8")
        tmp = dest / "sealed_test.json.tmp"
        tmp.write_bytes(blob)
        os.replace(tmp, dest / "sealed_test.json")
        rec["sealed_test_sha256"] = hashlib.sha256(blob).hexdigest()
        rec["test_episodes"] = len(rows)
    rec["seconds"] = round(time.time() - t0, 1)
    write_json(dest / "result.json", rec)
    print(f"{world} {fold['fold']} s{seed}: {rec['seconds']/60:.1f} min; best validation {result.best_val}",
          flush=True)


def jobs(world):
    return [(f, s) for s in SEEDS for f in range(N_FOLDS[world])]


def read_temarl_rows(world, fold_id, seed, arm):
    sys.path.insert(0, str(CM.REPO / "camlds_real_full_arch"))
    import evaluate_d1 as ED
    if world == "camlds":
        d = (CM.REPO / "camlds_real_full_arch" / "results_d1" / "main" / "cells" /
             arm / fold_id / f"s{seed}" / "MAPPO")
    else:
        import run_cl
        d = run_cl.cell_dir(CM.REPO / "casinolimit_d1" / "results_cl", "main", run_cl.DEFAULT_NAME, arm,
                            fold_id, seed, "MAPPO")
    res, sealed = ED.read_sealed(d)                    # checks the file's SHA-256
    cfg, _ = RD.config(world)
    if (res["test_seed"] != RD.TEST_SEED + seed or res["eval_repeats"] != RD.REPEATS
            or res["arm"] != arm or res["learner"] != "MAPPO"
            or res["env_config"] != cfg.to_dict() or str(res["fold"]) != str(fold_id)
            or res["seed"] != seed):
        raise RuntimeError(f"{d}: not the matching frozen {arm}/MAPPO cell")
    return sealed["test"]


def _d3o_rows(world, fold_id, seed):
    dest = cell_dir(world, fold_id, seed)
    if not (dest / "result.json").exists():
        raise SystemExit(f"missing D3O cell {dest}")
    result = json.loads((dest / "result.json").read_text(encoding="utf-8"))
    blob = (dest / "sealed_test.json").read_bytes()
    if hashlib.sha256(blob).hexdigest() != result["sealed_test_sha256"]:
        raise RuntimeError(f"test hash mismatch: {dest}")
    if (result.get("version") != D.VERSION or result["world"] != world or result["fold"] != fold_id
            or result["seed"] != seed or result["env_steps"] != ENV_STEPS or result["hp"] != D.HP
            or result["eval_repeats"] != RD.REPEATS or result["test_seed"] != RD.TEST_SEED + seed):
        raise RuntimeError(f"cell identity mismatch (not a full-budget v{D.VERSION} cell): {dest}")
    return json.loads(blob)["test"]


def _episode_key(rows):
    """Test episodes are identical across methods: same run, scenario, horizon and P1 flag, same order."""
    return [(r["run"], r["scenario"], r["horizon"], r["p1"]) for r in rows]


def compare(world):
    E, folds = load_world(world)
    sys.path.insert(0, str(CM.REPO / "camlds_real_full_arch"))
    import evaluate_d1 as ED
    outcomes = OUTCOMES[world]
    primary = [f for f in folds if world == "casinolimit" or f.get("family") == "variant_held_out"]
    groups = {"primary": primary, "unseen": [f for f in folds if f not in primary]}
    methods = ("TEMARL", "NoHistory", "D3O")
    vals = {g: {(a, m): {} for a in methods for m in outcomes} for g in groups}
    n_paired = 0
    for group, fs in groups.items():
        for fold in fs:
            for method in methods:
                by_seed = {}
                for seed in SEEDS:
                    if method == "D3O":
                        by_seed[seed] = _d3o_rows(world, fold["fold"], seed)
                        if _episode_key(by_seed[seed]) != _episode_key(
                                read_temarl_rows(world, fold["fold"], seed, "allpos")):
                            raise RuntimeError(f"{world} {fold['fold']} s{seed}: test episodes differ from TEMARL's")
                        n_paired += len(by_seed[seed])
                    else:
                        by_seed[seed] = read_temarl_rows(world, fold["fold"], seed,
                                                         "allpos" if method == "TEMARL" else "NoHistory")
                pr = ED.per_run(by_seed)
                for metric in outcomes:
                    vals[group][(method, metric)].update(pr[metric])
    n_units = len(vals["primary"][("D3O", "E1")])
    if n_units != PRIMARY_UNITS[world] or len(vals["primary"][("TEMARL", "E1")]) != n_units:
        raise RuntimeError(f"primary comparison must contain {PRIMARY_UNITS[world]} paired {world} test runs")

    report = {"method": METHOD, "version": D.VERSION, "world": world, "primary_units": n_units,
              "seeds": list(SEEDS), "repeats": RD.REPEATS, "paired_test_episodes": n_paired}
    lines = [f"D3O-IIoT adapted baseline (v{D.VERSION}) vs TEMARL, {world}",
             f"Same frozen environment, folds, seeds 0-9, 2M-step budget and test episodes "
             f"({n_paired} D3O test episodes checked identical to TEMARL's); simulation only.", ""]
    for group in ("primary", "unseen"):
        if not groups[group]:
            continue
        lines.append(f"{group} ({'tested; baseline added after TEMARL test opening' if group == 'primary' else 'descriptive only'}):")
        means = {a: {m: float(np.mean(list(vals[group][(a, m)].values())))
                     for m in outcomes} for a in methods}
        for a in methods:
            lines.append(f"  {a:9s} " + "  ".join(f"{m}={means[a][m]:.3f}" for m in outcomes))
        contrasts = [{"comparison": "TEMARL - D3O", "outcome": m,
                      **ED.contrast(vals[group][("TEMARL", m)], vals[group][("D3O", m)])}
                     for m in outcomes]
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
              "traffic, attacker transitions and node isolation do not exist in TEMARL's environment; every",
              "adaptation is listed in README.md. TEMARL's test results were opened before this baseline was run",
              "(CAM-LDS 2026-11-22, CasinoLimit 2026-12-01); D3O's settings come from the paper or TEMARL's",
              "defaults and were never chosen on test data."]
    write_json(OUT / f"COMPARISON_{world}.json", report)
    (OUT / f"COMPARISON_{world}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def smoke(world):
    load_world(world)
    model = D.DuelingDQN()
    assert D.parameter_count(model) == 15_558
    out = Path(tempfile.mkdtemp(prefix="d3o_smoke_"))
    run_cell(world, 0, 0, env_steps=500, device="cpu", out=out, test=False)
    if not any(out.rglob("result.json")):
        raise RuntimeError("smoke cell did not finish")
    print(f"SMOKE PASS ({world}): architecture, adapter and tiny training cell")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["smoke", "list", "cell", "run", "compare"])
    ap.add_argument("--world", choices=WORLDS, default="camlds")
    ap.add_argument("--fold", type=int)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    ap.add_argument("--env-steps", type=int, default=ENV_STEPS)
    a = ap.parse_args()
    w = a.world
    if a.stage == "smoke":
        smoke(w); return
    if a.stage == "cell":
        if a.fold is None or a.seed is None:
            raise SystemExit("cell requires --fold and --seed")
        run_cell(w, a.fold, a.seed, a.env_steps, a.device); return
    if a.stage == "compare":
        compare(w); return
    _, folds = load_world(w)
    todo = [(f, s) for f, s in jobs(w)
            if not (cell_dir(w, folds[f]["fold"], s) / "result.json").exists()]
    print(f"{w} D3O v{D.VERSION}: {len(jobs(w))} cells, {len(jobs(w))-len(todo)} done, {len(todo)} remaining")
    if a.stage == "list":
        return
    device = resolved_device(a.device)
    env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    queue, running, failed = list(todo), [], []
    while queue or running:
        while queue and len(running) < a.workers:
            f, s = queue.pop(0)
            cmd = [sys.executable, "-W", "ignore", __file__, "cell", "--world", w, "--fold", str(f),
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
    left = [(f, s) for f, s in jobs(w)
            if not (cell_dir(w, folds[f]["fold"], s) / "result.json").exists()]
    if left:
        write_json(OUT / w / "FAILED_CELLS.json", {"missing": left, "failed": failed})
        raise SystemExit(f"{len(left)} cells missing; rerun the same command to resume")
    print(f"All {len(jobs(w))} {w} D3O cells finished. Run the compare stage.")


if __name__ == "__main__":
    main()

