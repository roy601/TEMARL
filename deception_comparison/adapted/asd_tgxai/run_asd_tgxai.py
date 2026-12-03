# -*- coding: utf-8 -*-
"""Train the ASD-TGXAI adapted baseline in TEMARL's frozen environment and compare it with TEMARL.

TEMARL is NOT retrained: its main allpos/MAPPO cells (and NoHistory/MAPPO as a reference) are read from
D1.0 (CAM-LDS) and CL-D1.0 (CasinoLimit). One world per process (CasinoLimit needs its own).

Run from the repository root:
  python deception_comparison/adapted/asd_tgxai/run_asd_tgxai.py smoke   --world camlds
  python deception_comparison/adapted/asd_tgxai/run_asd_tgxai.py run     --world camlds      --device cpu --workers 8
  python deception_comparison/adapted/asd_tgxai/run_asd_tgxai.py run     --world casinolimit --device cpu --workers 8
  python deception_comparison/adapted/asd_tgxai/run_asd_tgxai.py compare --world camlds
  python deception_comparison/adapted/asd_tgxai/run_asd_tgxai.py compare --world casinolimit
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

WORLDS = ("camlds", "casinolimit")
SEEDS = range(10)
N_FOLDS = {"camlds": 32, "casinolimit": 5}
PRIMARY_UNITS = {"camlds": 29, "casinolimit": 114}
OUTCOMES = {"camlds": ("E1", "P1"), "casinolimit": ("E1",)}   # CasinoLimit has no P1 (CL-D1.0)
ENV_STEPS = 2_000_000
PREDICTOR_SPEC_SEED = 700_000                                  # runs' commands do not depend on it
OUT = HERE / f"results_v{A.VERSION}"                           # results/ = v1.0 (never run; ignored)
METHOD = "ASD-TGXAI adapted to TEMARL's environment (not an exact reproduction)"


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


def one_spec_per_run(world, runs, cfg):
    """The training runs as episode specs (commands and recorded positions) for the threat predictor."""
    if world == "camlds":
        import run_d1
        return run_d1.specs(runs, PREDICTOR_SPEC_SEED, 1, cfg)
    import cl_world
    return cl_world.specs(runs, PREDICTOR_SPEC_SEED, 1)


def resolved_device(name):
    if name == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if name == "cuda" and not torch.cuda.is_available():
        raise SystemExit("--device cuda requested, but CUDA is unavailable")
    return name


def run_cell(world: str, fold_index: int, seed: int, env_steps=ENV_STEPS, device="cpu", out=None,
             test=True, predictor_updates=None):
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
    runs = train_runs(world, fold)
    val_specs = RD.specs(world, fold, "val", seed, cfg)
    result = A.train(E, CM.evaluate, CM.summary, one_spec_per_run(world, runs, cfg), runs, val_specs, cfg,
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
        "method": METHOD, "version": A.VERSION,
        "paper_doi": "10.1016/j.asej.2026.104061",
        "world": world, "fold": fold["fold"], "family": fold.get("family"), "seed": seed,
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


def adapted_rows(world, fold_id, seed):
    dest = cell_dir(world, fold_id, seed)
    if not (dest / "result.json").exists():
        raise SystemExit(f"missing ASD-TGXAI cell {dest}")
    result = json.loads((dest / "result.json").read_text(encoding="utf-8"))
    blob = (dest / "sealed_test.json").read_bytes()
    if hashlib.sha256(blob).hexdigest() != result["sealed_test_sha256"]:
        raise RuntimeError(f"test hash mismatch: {dest}")
    if (result.get("version") != A.VERSION or result["world"] != world or result["fold"] != fold_id
            or result["seed"] != seed or result["env_steps"] != ENV_STEPS
            or result["paper_hp"] != A.PAPER_HP or result["adapted_hp"] != A.ADAPTED_HP
            or result["eval_repeats"] != RD.REPEATS or result["test_seed"] != RD.TEST_SEED + seed):
        raise RuntimeError(f"cell identity mismatch (not a full-budget v{A.VERSION} cell): {dest}")
    return json.loads(blob)["test"]


def _episode_key(rows):
    """Test episodes are identical across methods: same run, scenario, horizon and P1 flag, same order."""
    return [(r["run"], r["scenario"], r["horizon"], r["p1"]) for r in rows]


def compare(world):
    _, folds = load_world(world)
    sys.path.insert(0, str(CM.REPO / "camlds_real_full_arch"))
    import evaluate_d1 as ED
    outcomes = OUTCOMES[world]
    primary = [f for f in folds if world == "casinolimit" or f.get("family") == "variant_held_out"]
    groups = {"primary": primary, "unseen": [f for f in folds if f not in primary]}
    methods = ("TEMARL", "NoHistory", "ASD-TGXAI")
    vals = {g: {(a, m): {} for a in methods for m in outcomes} for g in groups}
    n_paired = 0
    for group, fs in groups.items():
        for fold in fs:
            for method in methods:
                by_seed = {}
                for seed in SEEDS:
                    if method == "ASD-TGXAI":
                        by_seed[seed] = adapted_rows(world, fold["fold"], seed)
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
    n_units = len(vals["primary"][("ASD-TGXAI", "E1")])
    if n_units != PRIMARY_UNITS[world] or len(vals["primary"][("TEMARL", "E1")]) != n_units:
        raise RuntimeError(f"primary comparison must contain {PRIMARY_UNITS[world]} paired {world} test runs")

    report = {"method": METHOD, "version": A.VERSION, "world": world, "primary_units": n_units,
              "seeds": list(SEEDS), "repeats": RD.REPEATS, "paired_test_episodes": n_paired}
    lines = [f"ASD-TGXAI adapted baseline (v{A.VERSION}) vs TEMARL, {world}",
             f"Same frozen environment, folds, information, seeds 0-9, 2M-step budget and test episodes "
             f"({n_paired} test episodes checked identical to TEMARL's); simulation only.", ""]
    for group in ("primary", "unseen"):
        if not groups[group]:
            continue
        lines.append(f"{group} ({'tested; baseline added after TEMARL test opening' if group == 'primary' else 'descriptive only'}):")
        means = {a: {m: float(np.mean(list(vals[group][(a, m)].values())))
                     for m in outcomes} for a in methods}
        for a in methods:
            lines.append(f"  {a:11s} " + "  ".join(f"{m}={means[a][m]:.3f}" for m in outcomes))
        contrasts = [{"comparison": "TEMARL - ASD-TGXAI", "outcome": m,
                      **ED.contrast(vals[group][("TEMARL", m)], vals[group][("ASD-TGXAI", m)])}
                     for m in outcomes]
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
              "Every paper component is listed as kept, borrowed or changed in ADAPTATION_REGISTER.md.",
              "TEMARL's test results were opened before this baseline was run (CAM-LDS 2026-11-22, CasinoLimit",
              "2026-12-01); ASD-TGXAI's settings come from the paper or TEMARL's defaults, never from test data."]
    write_json(OUT / f"COMPARISON_{world}.json", report)
    (OUT / f"COMPARISON_{world}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def smoke(world="camlds"):
    E, folds = load_world(world)
    model = A.TGXAINet(len(E.LABELS), E.N_AGENTS)
    assert model(torch.zeros(2, 16, len(E.LABELS)), torch.ones(2, 16),
                 torch.tensor([0, -1]), torch.eye(E.N_AGENTS)).shape == (2, len(E.LABELS))
    out = Path(tempfile.mkdtemp(prefix="asd_tgxai_smoke_"))
    run_cell(world, 0, 0, env_steps=200, device="cpu", out=out, test=True, predictor_updates=4)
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
    cfg, max_steps = RD.config(world)
    one_val = RD.specs(world, folds[0], "val", 0, cfg)[:1]
    if len(CM.evaluate(reloaded, one_val, cfg, max_steps)) != 1:
        raise RuntimeError("reloaded smoke policy did not evaluate exactly one episode")
    print(f"SMOKE PASS ({world}): TGXAI, ASREF, adapter, training, test sealing and reload path")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["smoke", "list", "cell", "run", "compare"])
    ap.add_argument("--world", choices=WORLDS, default="camlds")
    ap.add_argument("--fold", type=int)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--workers", type=int, default=2)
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
    print(f"{w} ASD-TGXAI v{A.VERSION}: {len(jobs(w))} cells, {len(jobs(w))-len(todo)} done, {len(todo)} remaining")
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
    print(f"All {len(jobs(w))} {w} ASD-TGXAI cells finished. Run the compare stage.")


if __name__ == "__main__":
    main()

