"""Compare archived S6 MAPPO with newly trained, non-parameter-sharing IPPO."""
from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

import torch

import run_s6_checkpoint as checkpoint
from independent_ippo import Actors, train
from eemarl.fusion.reliability import RecentError
from strict_observation import EncoderCache

cost, pilot = checkpoint.cost, checkpoint.pilot
ROOT = pilot.HERE / "s6_independent_results"


def identity(seed, stack, hp, steps, repeats):
    design = pilot.designs(cost.FOLD, seed, repeats)
    _, encoder_rec = pilot.encoder_record(cost.FOLD, seed)
    base = pilot.identity_for(cost.FOLD, seed, "IPPO", design, encoder_rec, stack, hp, steps, cost.OBJECTIVE)
    return design, pilot.paths.fingerprint({
        "base": base, "scheme": "independent IPPO",
        "sources": {name: pilot.paths.sha_lf(pilot.HERE / name)
                    for name in ("independent_ippo.py", "run_s6_independent.py", "run_s6_checkpoint.py")},
    })


def folder(root, seed):
    return root / "cells" / f"s{seed}"


def verify_cell(dest, key, seed, hp, steps):
    result = pilot.paths.read_json(dest / "result.json")
    total, achieved = pilot.budget(steps, hp)
    expected = sorted({round(total * k / hp["n_evals"]) for k in range(1, hp["n_evals"] + 1)} - {0})
    if (result["identity"] != key or result["seed"] != seed or result["steps"] != achieved
            or [row["update"] for row in result["curve"]] != expected):
        raise ValueError(f"{dest}: wrong independent training identity or budget")
    weights = dest / "checkpoints.pt"
    if pilot.paths.sha_file(weights) != result["weights_sha256"]:
        raise ValueError(f"{weights}: hash differs")
    snapshots = torch.load(weights, map_location="cpu", weights_only=True)
    if set(snapshots) != set(expected):
        raise ValueError(f"{weights}: checkpoint schedule differs")
    with torch.random.fork_rng(devices=[]):
        actors = Actors("gmu")
        for tensors in snapshots.values():
            actors.load_state_dict(tensors, strict=True)
            if any(not torch.isfinite(tensor).all() for tensor in tensors.values()):
                raise ValueError(f"{weights}: nonfinite weights")
    checkpoint.select(result["curve"])
    return result


def run_cell(seed, device, root, *, hp=pilot.HP, steps=pilot.STEPS, repeats=pilot.cells.REPEATS,
             stop_after_update=None):
    design, key = identity(seed, pilot.stack_of(device), hp, steps, repeats)
    dest = folder(root, seed)
    if (dest / "result.json").exists():
        return "skip", verify_cell(dest, key, seed, hp, steps)
    encoder, encoder_rec = pilot.load_encoder(cost.FOLD, seed, device)
    resume = dest / "resume.pkl"
    curve, snapshots, achieved = train(encoder, design, seed=seed, window=encoder_rec["window"],
                                      device=device, hp=hp, steps=steps, objective=cost.OBJECTIVE,
                                      identity=key, resume=resume, stop_after_update=stop_after_update)
    weights = dest / "checkpoints.pt"
    cost.write_weights(weights, snapshots)
    pilot.paths.write_json(dest / "result.json", dict(identity=key, seed=seed, steps=achieved, curve=curve,
                                                     weights_sha256=pilot.paths.sha_file(weights)))
    result = verify_cell(dest, key, seed, hp, steps)
    resume.unlink(missing_ok=True)
    return "done", result


def job(item):
    seed, device, root = item
    pilot.devices.configure(device, pilot.THREADS)
    status, _ = run_cell(seed, device, root)
    return status, f"S6/s{seed}/independent IPPO"


def smoke_job(item):
    seed, device, root = item
    pilot.devices.configure(device, pilot.THREADS)
    status, result = run_cell(seed, device, root, hp=dict(pilot.HP, n_evals=1), steps=4096, repeats=2)
    if result["steps"] != 4096:
        raise AssertionError("Production-size PPO update did not complete")
    return status, f"S6/s{seed} production-size smoke"


def mappo_records():
    saved = pilot.paths.read_json(cost.RESULTS / "RUN.json")
    stack = saved["stack"]
    if saved != {"pilot": "S6 matched-cost checkpoint selection", "stack": stack,
                  "caps": cost.CAPS, "objective": cost.OBJECTIVE, "strict_code": pilot.code_identity(),
                  "driver": pilot.paths.sha_lf(Path(cost.__file__))}:
        raise ValueError("Archived MAPPO training provenance differs")
    records = []
    for seed in pilot.SEEDS:
        design = pilot.designs(cost.FOLD, seed, pilot.cells.REPEATS)
        _, encoder_rec = pilot.encoder_record(cost.FOLD, seed)
        key = cost.identity_for(seed, "MAPPO", design, encoder_rec, stack, pilot.HP, pilot.STEPS)
        dest = pilot.cell_path(cost.RESULTS, cost.FOLD, seed, "MAPPO", cost.OBJECTIVE)
        records.append(cost.check(dest, key, design[-1], pilot.HP, pilot.STEPS))
    return records


def evaluate_cell(root, result, device, *, learner="IPPO", repeats=checkpoint.REPEATS,
                  selection_repeats=pilot.cells.REPEATS):
    seed = result["seed"]
    cfg, rules = pilot.cells.config()
    traces = pilot.cells.P.runs(pilot.val_fold(cost.FOLD), "val")
    specs = pilot.cells.R.specs(traces, checkpoint.REPORT_SEED + seed, repeats, cfg)
    labels = [(trace["id"], repeat) for trace in traces for repeat in range(repeats)]
    if [spec.run_id for spec in specs] != [run for run, _ in labels]:
        raise ValueError("Independent reporting episode order differs")
    if learner == "MAPPO":
        weights = pilot.cell_path(cost.RESULTS, cost.FOLD, seed, learner, cost.OBJECTIVE) / "checkpoints.pt"
        digest = result["files"]["checkpoints.pt"]
        identity_key = result["identity_sha256"]
        actor = pilot.build_actor(pilot.arms.get(pilot.LEARNERS[learner]).fusion).to(device)
        reliability_actor = actor
    else:
        weights = folder(root, seed) / "checkpoints.pt"
        digest = result["weights_sha256"]
        identity_key = result["identity"]
        actor = Actors("gmu").to(device)
        reliability_actor = actor[0]
    if pilot.paths.sha_file(weights) != digest:
        raise ValueError(f"{weights}: changed after verification")
    snapshots = torch.load(weights, map_location="cpu", weights_only=True)
    encoder, provenance = pilot.load_encoder(cost.FOLD, seed, device)
    bank = EncoderCache(encoder, provenance["window"], device)
    select_specs = pilot.designs(cost.FOLD, seed, selection_repeats)[3]
    curve = {}
    for update, snapshot in sorted(snapshots.items()):
        actor.load_state_dict(snapshot)
        recent = RecentError.from_actor(reliability_actor)
        episodes = pilot.evaluate(actor, bank, recent, select_specs, cfg, pilot.cells.MAX_STEPS, rules,
                                  device, strict_feedback=True)
        curve[update] = dict(update=update, **{f"val_{k}": v for k, v in pilot.summarise(episodes).items()})
    selection = checkpoint.select(list(curve.values()))
    outcomes = {}
    for update in sorted({u for u in selection.values() if u is not None}):
        actor.load_state_dict(snapshots[update])
        recent = RecentError.from_actor(reliability_actor)
        episodes = pilot.evaluate(actor, bank, recent, specs, cfg, pilot.cells.MAX_STEPS, rules,
                                  device, strict_feedback=True)
        rows = [dict(row, run=run, repeat=repeat) for row, (run, repeat) in zip(episodes, labels, strict=True)]
        outcomes[str(update)] = {"metrics": pilot.summarise(rows), "rows": rows}
    return dict(seed=seed, learner=learner, parent_identity=identity_key, selected=selection,
                rescored_curve=list(curve.values()),
                selection_metrics={rule: curve[u] if u is not None else None for rule, u in selection.items()},
                outcomes=outcomes, weights_sha256=digest)


def save_comparison(root, records, device):
    independent = []
    for seed in pilot.SEEDS:
        _, key = identity(seed, pilot.stack_of(device), pilot.HP, pilot.STEPS, pilot.cells.REPEATS)
        independent.append(verify_cell(folder(root, seed), key, seed, pilot.HP, pilot.STEPS))
    print("Verified five independent IPPO cells and five archived MAPPO cells.", flush=True)
    rows = []
    for learned, archived in zip(independent, records, strict=True):
        mappo = evaluate_cell(root, archived, device, learner="MAPPO")
        ippo = evaluate_cell(root, learned, device)
        for rule in checkpoint.RULES:
            a, b = mappo["selected"][rule], ippo["selected"][rule]
            if a is not None and b is not None:
                row_ids = lambda x, u: [(r["run"], r["repeat"]) for r in x["outcomes"][str(u)]["rows"]]
                if row_ids(mappo, a) != row_ids(ippo, b):
                    raise ValueError(f"S6/s{learned['seed']}: reporting draws are not aligned")
        rows.extend((mappo, ippo))
        print(f"S6/s{learned['seed']} reporting done, MAPPO {mappo['selected']}, IPPO {ippo['selected']}", flush=True)
    pilot.paths.write_json(root / "RESULTS.json", {
        "ippo": "independent", "stack": pilot.stack_of(device), "objective": cost.OBJECTIVE,
        "report_seed": checkpoint.REPORT_SEED, "repeats": checkpoint.REPEATS,
        "cap": checkpoint.CAP, "min_e1": checkpoint.MIN_E1, "min_depth": checkpoint.MIN_DEPTH, "cells": rows,
    })
    summary = checkpoint.report(rows).replace("| IPPO |", "| Independent IPPO |")
    note = ("\nMAPPO uses the archived parameter-shared actors and centralized critic at training time. "
            "IPPO trains four independent local policies and critics from scratch with four separate "
            "actor optimizers, critic optimizers, and normalization states. Both use the same frozen "
            "encoder and team reward. Both checkpoint pools were rescored on this machine on identical "
            "selection draws before evaluation. This comparison changes parameter sharing as well as critic inputs. "
            "S6 uses one fold and reused validation traces.\n")
    pilot.paths.write_bytes(root / "SUMMARY.md", (summary + note).encode("utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("selftest", "preflight", "smoke", "run", "verify"))
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be positive")
    pilot.devices.configure("cpu" if args.stage == "selftest" else args.device, pilot.THREADS)
    if args.stage == "selftest":
        import unittest
        import test_s6_independent

        suite = unittest.defaultTestLoader.loadTestsFromModule(test_s6_independent)
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    pilot.devices.preflight(args.device)
    if args.stage == "smoke":
        from test_s6_independent import compare_resume

        with tempfile.TemporaryDirectory(prefix="s6_independent_smoke_") as temp:
            root = Path(temp)
            compare_resume(root, args.device)
            outcome = pilot.workers.run_jobs(
                [(seed, args.device, root / "parallel") for seed in (0, 1)], "run_s6_independent:smoke_job", 2,
                lambda kind, msg: print(kind, msg, flush=True))
            if outcome.get("done") != 2 or outcome.get("failed"):
                raise RuntimeError(f"Independent IPPO parallel smoke failed: {outcome}")
        print("Independent IPPO smoke passed: exact resume and two parallel production-size updates.", flush=True)
        return 0
    records = mappo_records()
    if args.stage == "preflight":
        for seed in pilot.SEEDS:
            pilot.load_encoder(cost.FOLD, seed, args.device)
        print("Preflight passed for all five MAPPO archives and all five encoders.", flush=True)
        return 0
    with pilot.workers.single_writer(ROOT / "run.lock"):
        if args.stage == "run":
            result = pilot.workers.run_jobs(
                [(seed, args.device, ROOT) for seed in pilot.SEEDS], "run_s6_independent:job", args.workers,
                lambda kind, msg: print(kind, msg, flush=True), names=[f"S6/s{seed}" for seed in pilot.SEEDS])
            if result.get("failed"):
                raise RuntimeError(f"Independent IPPO jobs failed: {result}")
        save_comparison(ROOT, records, args.device)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
