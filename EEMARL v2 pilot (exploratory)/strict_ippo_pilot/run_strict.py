"""Matched v.1 single-attack MAPPO versus strict parameter-shared IPPO."""
from __future__ import annotations

import argparse
import gzip
import io
import json
import os
import sys
import tempfile
import unittest
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
V1 = HERE.parents[1] / "EEMARL v.1"
sys.path.insert(0, str(V1))
sys.path.insert(0, str(HERE.parent / "concurrent_training"))
# The frozen v.1 runner resolves its dataset relative to the project folder.
os.chdir(V1)

import numpy as np
import torch

import pool as workers
from eemarl import arms, cells, device as devices, paths
from eemarl.encoders import registry
from eemarl.fusion.gmu import build_actor
from eemarl.marl.evaluate import summarise
from strict_observation import CRITIC_DIM, OBJECTIVES, evaluate
from strict_train import HP, budget, train

RESULTS = HERE / "results"
REWARD_RESULTS = HERE / "reward_results"
S6_RESULTS = HERE / "s6_results"
FOLDS = {"S2": "goal_loss_transfer", "S3": "exploration_pilot"}
ENCODER_HOMES = dict(FOLDS, S6="goal_loss_transfer")
LEARNERS = {"MAPPO": "allpos_MAPPO", "IPPO": "allpos_IPPO"}
SEEDS = range(5)
STEPS = 1_024_000
FINAL_SEED = 720_000
THREADS = 1
TINY_HP = dict(HP, n_envs=4, rollout_len=8, ppo_epochs=2, n_evals=2)
METRICS = ("E1", "P1", "depth", "exposed", "cost")


@lru_cache(maxsize=2)
def val_fold(fold_id):
    fold = cells.fold_by_id(fold_id)
    train_ids, val_ids, test_ids = (set(fold[f"{part}_runs"]) for part in ("train", "val", "test"))
    if train_ids & val_ids or train_ids & test_ids or val_ids & test_ids or not train_ids or not val_ids:
        raise ValueError(f"{fold_id}: invalid split membership")
    steps = [row for row in fold["_steps"] if row["run"] in (train_ids | val_ids)]
    if {row["run"] for row in steps} != train_ids | val_ids:
        raise ValueError(f"{fold_id}: missing training or validation observations")
    return dict(fold, _steps=steps, test_runs=[])


def encoder_record(fold_id, seed):
    home = paths.RESULTS / ENCODER_HOMES[fold_id]
    records = home / "encoders"
    record = paths.read_json(registry.record_path("allpos", fold_id, seed, records))
    checkpoint = home / "encoders_trained" / "variants" / "allpos" / fold_id / f"s{seed}" / "encoder.pt"
    if ((record["arch"], record["fold"], record["seed"]) != ("allpos", fold_id, seed)
            or (paths.REPO / record["checkpoint"]).resolve() != checkpoint.resolve()
            or record["test_used"] is not False or record["update_cap"] != cells.R.ENCODER_BUDGET["allpos"]):
        raise ValueError(f"{fold_id}/s{seed}: unexpected encoder provenance")
    data = cells.data.fold_data(val_fold(fold_id))
    identity = paths.fingerprint({"arch": "allpos", "fold": fold_id, "seed": seed,
                                  "cap": record["update_cap"], "train": data["train"], "val": data["val"],
                                  "code": paths.execution_code_identity()})
    training = paths.read_json(checkpoint.with_name("train_result.json"))
    if not (training["execution_code"] == paths.execution_code_identity()
            and training["identity"] == record["training_identity"] == identity
            and training["checkpoint_sha256"] == record["checkpoint_sha256"] == paths.sha_file(checkpoint)):
        raise ValueError(f"{checkpoint}: training identity or checkpoint hash differs")
    return records, record


def load_encoder(fold_id, seed, device):
    records, _ = encoder_record(fold_id, seed)
    return registry.load("allpos", val_fold(fold_id), seed, device, out_root=records)


def plan():
    return [(fold, seed, learner) for fold in FOLDS for seed in SEEDS for learner in LEARNERS]


def stack_of(device):
    return dict(devices.stack(device), torch_threads=THREADS,
                cublas_workspace=os.environ["CUBLAS_WORKSPACE_CONFIG"])


def cell_path(root, fold, seed, learner, objective=None):
    parent = root / "cells" if objective is None else root / "cells" / objective
    return parent / fold / f"s{seed}" / learner


def designs(fold, seed, repeats):
    cfg, rules = cells.config()
    training = cells.P.runs(val_fold(fold), "train")
    select, _ = cells.eval_specs(val_fold(fold), "val", seed, repeats, cfg)
    validation = cells.P.runs(val_fold(fold), "val")
    final = cells.R.specs(validation, FINAL_SEED + seed, repeats, cfg)
    labels = [{"run": row["id"], "repeat": k} for row in validation for k in range(repeats)]
    if len(final) != len(labels) or any(spec.run_id != label["run"] for spec, label in zip(final, labels)):
        raise RuntimeError("Final episode labels do not match the frozen replay order")
    if not any(spec.p1 for spec in final):
        raise RuntimeError(f"{fold}: no protection-eligible validation episodes")
    return cfg, rules, training, select, final, labels


@lru_cache(maxsize=1)
def code_identity():
    return paths.fingerprint({
        "v1": paths.execution_code_identity(),
        **{p: paths.sha_lf(HERE / p) for p in ("run_strict.py", "strict_train.py", "strict_observation.py")},
    })


def identity_for(fold, seed, learner, design, record, stack, hp, steps, objective=None):
    cfg, rules, training, select, final, labels = design
    return paths.fingerprint({
        "fold": fold, "seed": seed, "learner": learner, "stack": stack, "encoder": record,
        "cri_dim": CRITIC_DIM, "hp": hp, "steps": steps, "max_steps": cells.MAX_STEPS,
        "cfg": cfg.to_dict(), "rules": rules.to_dict(), "train": training,
        "select": select, "final": final, "labels": labels, "code": code_identity(),
        "objective": objective, "reward_terms": OBJECTIVES.get(objective),
    })


def check_cell(dest, identity, labels, hp, steps, objective=None):
    result = paths.read_json(dest / "result.json")
    if result["identity_sha256"] != identity:
        raise ValueError(f"{dest}: stale cell identity")
    if objective is not None:
        penalty, bonus = OBJECTIVES[objective]
        book = result["reward_accounting"]
        if (result["objective"] != objective or book["eligible_losses"] < 0 or book["new_techniques"] < 0
                or not np.isclose(book["goal_penalty"], penalty * book["eligible_losses"], rtol=0, atol=1e-7)
                or not np.isclose(book["depth_bonus"], bonus * book["new_techniques"], rtol=1e-9, atol=1e-7)
                or not np.isclose(book["shaped_reward"],
                                  book["base_reward"] - book["goal_penalty"] + book["depth_bonus"],
                                  rtol=1e-9, atol=1e-5)):
            raise ValueError(f"{dest}: reward accounting mismatch")
    if (result["learner"], f"s{result['seed']}", result["fold"]) != (
            dest.name, dest.parent.name, dest.parent.parent.name):
        raise ValueError(f"{dest}: cell metadata does not agree with its path")
    n_updates, achieved = budget(steps, hp)
    checks = sorted({round(n_updates * k / hp["n_evals"]) for k in range(1, hp["n_evals"] + 1)} - {0})
    if (result["env_steps_achieved"] != achieved or result["n_updates"] != n_updates
            or [r["update"] for r in result["diagnostics"]] != list(range(1, n_updates + 1))
            or [r["update"] for r in result["curve"]] != checks):
        raise ValueError(f"{dest}: incomplete training or validation curve")
    best = max(result["curve"], key=lambda row: (
        row["val_E1"], row["val_P1"] if row["val_P1"] is not None else -1))
    if result["best_update"] != best["update"]:
        raise ValueError(f"{dest}: checkpoint selection mismatch")
    for name in ("actor.pt", "rows.json.gz"):
        if paths.sha_file(dest / name) != result["files"][name]:
            raise ValueError(f"{dest / name}: file hash mismatch")
    rows = json.loads(gzip.decompress((dest / "rows.json.gz").read_bytes()))
    if [{k: row[k] for k in ("run", "repeat")} for row in rows] != labels:
        raise ValueError(f"{dest}: missing or misordered final draws")
    if summarise(rows) != result["final"]:
        raise ValueError(f"{dest}: final metrics differ from episode rows")
    # Validate the complete selected actor against the expected architecture without affecting training RNG.
    with torch.random.fork_rng(devices=[]):
        actor = build_actor(arms.get("allpos_MAPPO").fusion)
        actor.load_state_dict(torch.load(dest / "actor.pt", map_location="cpu", weights_only=True))
        if any(not torch.isfinite(value).all() for value in actor.state_dict().values()):
            raise ValueError(f"{dest}: nonfinite actor state")
    return result


def run_cell(fold, seed, learner, device, root, *, hp=None, steps=STEPS, repeats=cells.REPEATS,
             stop_after_update=None, objective=None):
    hp = dict(HP if hp is None else hp)
    config = designs(fold, seed, repeats)
    cfg, rules, training, select, final, labels = config
    _, record = encoder_record(fold, seed)
    identity = identity_for(fold, seed, learner, config, record, stack_of(device), hp, steps, objective)
    dest = cell_path(root, fold, seed, learner, objective)
    if (dest / "result.json").is_file():
        return "skip", check_cell(dest, identity, labels, hp, steps, objective)

    model, loaded = load_encoder(fold, seed, device)
    if loaded != record:
        raise RuntimeError("Encoder record changed during setup")
    arm = arms.get(LEARNERS[learner])
    resume = dest / "resume.pkl"
    out = train(arm, model, cfg, training, select, seed, steps, record["window"], cells.MAX_STEPS,
                rules, device, hp, resume, stop_after_update=stop_after_update, verbose=True, identity=identity,
                objective=objective)
    actor, bank, recent_fn = (out.pop(k) for k in ("actor", "bank", "recent_fn"))
    rows = [dict(row, **label) for row, label in zip(
        evaluate(actor, bank, recent_fn, final, cfg, cells.MAX_STEPS, rules, device,
                 strict_feedback=objective is not None), labels, strict=True)]
    weights = io.BytesIO()
    torch.save({name: value.cpu() for name, value in actor.state_dict().items()}, weights)
    paths.write_bytes(dest / "actor.pt", weights.getvalue())
    paths.write_bytes(dest / "rows.json.gz", gzip.compress(
        json.dumps(paths._clean(rows), allow_nan=False).encode("utf-8"), mtime=0))
    out.update(fold=fold, seed=seed, learner=learner, objective=objective, final=summarise(rows),
               files={name: paths.sha_file(dest / name) for name in ("actor.pt", "rows.json.gz")})
    paths.write_json(dest / "result.json", out)
    verified = check_cell(dest, identity, labels, hp, steps, objective)
    resume.unlink(missing_ok=True)
    return "done", verified


def job(item):
    fold, seed, learner, objective, device, root = item
    devices.configure(device, THREADS)
    status, result = run_cell(fold, seed, learner, device, root, objective=objective)
    score = result["final"]
    return status, (f"{objective or 'original'}/{fold}/s{seed}/{learner} E1 {score['E1']:.3f} "
                    f"P1 {score['P1']} depth {score['depth']:.3f}")


def results_lock(root, device, write=False, reward_pilot=False, additional_fold=False):
    file = root / "RUN.json"
    current = {"stack": stack_of(device), "code": code_identity(), "reward_pilot": reward_pilot}
    if additional_fold:
        current["additional_fold"] = "S6"
    if file.exists():
        if paths.read_json(file) != current:
            raise RuntimeError(f"{root}: code or device stack differs. Use a fresh results directory.")
    elif write:
        paths.write_json(file, current)
    else:
        raise RuntimeError(f"{file}: no production run found")
    return current["stack"]


def planned_cells(reward_pilot, additional_fold=False):
    if additional_fold:
        return [("S6", seed, learner, "goal_loss_depth") for seed in SEEDS for learner in LEARNERS]
    return [(*cell, objective) for objective in (OBJECTIVES if reward_pilot else (None,)) for cell in plan()]


def verify(root, device, reward_pilot=False, additional_fold=False):
    stack = results_lock(root, device, reward_pilot=reward_pilot, additional_fold=additional_fold)
    checked = []
    cohort = planned_cells(reward_pilot, additional_fold)
    for fold, seed, learner, objective in cohort:
        design = designs(fold, seed, cells.REPEATS)
        _, record = encoder_record(fold, seed)
        identity = identity_for(fold, seed, learner, design, record, stack, HP, STEPS, objective)
        checked.append(check_cell(cell_path(root, fold, seed, learner, objective), identity, design[-1],
                                  HP, STEPS, objective))
    print(f"VERIFY PASS: {len(checked)}/{len(cohort)} cells, final episode rows and selected weights", flush=True)
    return checked


def report(root, data, additional_fold=False):
    folds = ("S6",) if additional_fold else tuple(FOLDS)
    protocol = ("S6 validation. Five paired seeds with a -5 goal-loss penalty and +0.20 per new "
                "engaged technique during training. Evaluation uses the original reward."
                if additional_fold else "Exploratory validation. Four agents, K=2, two folds, five paired seeds per fold.")
    lines = [
        "# MAPPO vs strict IPPO on the original single-attack simulator",
        "",
        protocol,
        "Within a fold both learners use the same local actors, encoder, reward, budget and evaluation draws.",
        "Only the critic's access to global state differs. P1 and exposure are percentages.",
        "",
        "| Fold | Learner | E1 | P1 | Depth | Exposure | Cost |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for fold in (folds if additional_fold else (*folds, "Overall")):
        for learner in LEARNERS:
            matched = [r["final"] for r in data if (r["fold"] == fold or fold == "Overall") and r["learner"] == learner]
            e1, p1, depth, exposed, cost = (np.mean([r[k] for r in matched]) for k in METRICS)
            lines.append(f"| {fold} | {learner} | {e1:.3f} | {p1:.2%} | {depth:.3f} | {exposed:.2%} | {cost:.3f} |")
    lines += ["", "## Paired differences (MAPPO minus IPPO)", "",
              "| Fold | Seed | E1 | P1 (pp) | Depth | Exposure (pp) | Cost |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    scores = {(r["fold"], r["seed"], r["learner"]): r["final"] for r in data}
    for fold in folds:
        for seed in SEEDS:
            a, b = (scores[fold, seed, arm] for arm in LEARNERS)
            e1, p1, depth, exposed, cost = (a[key] - b[key] for key in METRICS)
            lines.append(f"| {fold} | {seed} | {e1:+.3f} | {p1*100:+.2f} | {depth:+.3f} | "
                         f"{exposed*100:+.2f} | {cost:+.3f} |")
    lines += ["", "Selection and reporting use different random draws of the same validation traces. "
              "The folds and repeats are not independent attack samples.", ""]
    if additional_fold:
        lines += ["S6 uses a different training split. All its validation traces also occur in S2 or S3.",
                  "This fixed-reward comparison does not estimate the depth bonus effect on S6.", ""]
    paths.write_bytes(root / "SUMMARY.md", "\n".join(lines).encode("utf-8"))


def reward_report(root, data):
    lines = [
        "# Matched single-attack goal-loss and depth pilot", "",
        "Exploratory validation on S2 and S3, five paired seeds per fold. Evaluation uses the original reward.",
        "All conditions use the same restricted actor inputs and the same E1-first checkpoint selection.", "",
        "| Fold | Learner | Training reward | E1 | P1 | Depth | Exposure | Cost |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    scores = {(r["fold"], r["seed"], r["learner"], r["objective"]): r["final"] for r in data}
    for group in (*FOLDS, "Overall"):
        folds = tuple(FOLDS) if group == "Overall" else (group,)
        for learner in LEARNERS:
            for objective in OBJECTIVES:
                rows = [scores[fold, seed, learner, objective] for fold in folds for seed in SEEDS]
                e1, p1, depth, exposure, cost = (np.mean([r[key] for r in rows]) for key in METRICS)
                lines.append(f"| {group} | {learner} | {objective} | {e1:.3f} | {p1:.2%} | "
                             f"{depth:.3f} | {exposure:.2%} | {cost:.3f} |")
    lines += ["", "## Paired changes", "",
              "| Fold | Seed | Learner | Contrast | ΔE1 | ΔP1 (pp) | ΔDepth | ΔCost |",
              "| --- | ---: | --- | --- | ---: | ---: | ---: | ---: |"]
    for fold, seed, learner in plan():
        for first, second in (("goal_loss", "control"), ("goal_loss_depth", "goal_loss")):
            a, b = (scores[fold, seed, learner, key] for key in (first, second))
            e1, p1, depth, cost = (a[key] - b[key] for key in ("E1", "P1", "depth", "cost"))
            lines.append(f"| {fold} | {seed} | {learner} | {first} minus {second} | "
                         f"{e1:+.3f} | {p1 * 100:+.2f} | {depth:+.3f} | {cost:+.3f} |")
    lines += ["", "The second contrast measures the added depth incentive conditional on goal-loss shaping.",
              "Repeated draws use the same underlying validation traces. These are descriptive results.", ""]
    paths.write_bytes(root / "SUMMARY.md", "\n".join(lines).encode("utf-8"))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("selftest", "preflight", "smoke", "run", "verify"))
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--results", type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--reward-pilot", action="store_true")
    modes.add_argument("--additional-fold", action="store_true", help="S6 only, fixed goal-loss and depth reward")
    args = parser.parse_args(argv)
    if args.workers < 1:
        parser.error("--workers must be positive")
    default_root = S6_RESULTS if args.additional_fold else (REWARD_RESULTS if args.reward_pilot else RESULTS)
    root = (args.results or default_root).resolve()
    cohort = planned_cells(args.reward_pilot, args.additional_fold)
    folds = tuple(dict.fromkeys(fold for fold, _, _, _ in cohort))
    devices.configure("cpu" if args.stage == "selftest" else args.device, THREADS)
    if args.stage == "selftest":
        import test_strict
        suite = unittest.defaultTestLoader.loadTestsFromModule(test_strict)
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    if args.stage == "preflight":
        print(devices.preflight(args.device), flush=True)
        for fold in folds:
            for seed in SEEDS:
                load_encoder(fold, seed, args.device)
                designs(fold, seed, cells.REPEATS)
                print(f"{fold}/s{seed}: encoder loaded and verified", flush=True)
        print(f"PREFLIGHT PASS: {len(folds) * len(SEEDS)} frozen encoders, {len(cohort)} cells", flush=True)
    elif args.stage == "smoke":
        from test_strict import compare_resume, smoke_workers
        with tempfile.TemporaryDirectory(prefix="eemarl_strict_smoke_") as tmp:
            objective = "goal_loss_depth" if args.reward_pilot or args.additional_fold else None
            smoke_folds = ("S6", "S6") if args.additional_fold else ("S2", "S3")
            compare_resume(Path(tmp), args.device, objective, fold=smoke_folds[0])
            smoke_workers(Path(tmp) / "parallel", args.device, objective, folds=smoke_folds)
        print("SMOKE PASS: both learners, real encoders, exact resume and parallel workers", flush=True)
    else:
        with workers.single_writer(root / "run.lock"):
            if args.stage == "run":
                results_lock(root, args.device, write=True, reward_pilot=args.reward_pilot,
                             additional_fold=args.additional_fold)
                jobs = [(*cell, args.device, root) for cell in cohort]
                outcome = workers.run_jobs(jobs, "run_strict:job", args.workers,
                                           lambda kind, msg: print(kind, msg, flush=True),
                                           names=[f"{o or 'original'}/{f}/s{s}/{a}" for f, s, a, o in cohort])
                if outcome.get("failed"):
                    raise RuntimeError(f"Incomplete pilot: {outcome}")
            checked = verify(root, args.device, args.reward_pilot, args.additional_fold)
            if args.reward_pilot:
                reward_report(root, checked)
            else:
                report(root, checked, args.additional_fold)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
