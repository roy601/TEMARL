"""Two simultaneous streams, K=1, local MAPPO actors versus independent IPPO."""
import argparse
from pathlib import Path
import tempfile

import numpy as np
import torch

import bundles as B
import cell as C
from common import HERE, S, cells, code_identity, paths
from eemarl import device as DEV
from evaluate import summarise
from pool import run_jobs, single_writer
import train as TR
from train_independent_concurrent import evaluate, train
import run_strict as encoders

ROOT = HERE / "independent_results"
FOLDS = ("S2", "S3")
SEEDS = tuple(range(5))
LEARNERS = ("MAPPO", "Independent IPPO")
METRICS = ("E1", "P1", "depth", "joint_protection", "cost_per_bundle", "multi_stream_tick_share")


def cohort():
    return [(fold, seed, learner) for fold in FOLDS for seed in SEEDS for learner in LEARNERS]


def design(fold_id, seed, device, budget, hp, repeats):
    fold = C.pilot_fold(fold_id)
    _, encoder = encoders.encoder_record(fold_id, seed)
    cfg, _ = cells.config()
    final = B.validation_bundles(fold, seed, repeats, B.FINAL_SEED, cfg, max_offset=0)
    identity = paths.fingerprint(dict(fold=fold_id, seed=seed, budget=budget, hp=hp, repeats=repeats,
                                     encoder=encoder, stack=encoders.stack_of(device),
                                     env=cfg.to_dict(), rules=S.PRIMARY_RULES.to_dict(), parent=code_identity(),
                                     sources={str(p): paths.sha_lf(p) for p in (
                                         HERE / "local_concurrent.py", HERE / "train_independent_concurrent.py",
                                         HERE / "run_independent_pilot.py",
                                         HERE.parent / "strict_ippo_pilot" / "strict_observation.py")}))
    return fold, final, identity


def check(dest, identity, bundles, budget):
    result = paths.read_json(dest / "result.json")
    if result["identity"] != identity or not budget - 1 <= result["commands"] <= budget:
        raise ValueError(f"{dest}: identity or budget differs")
    expected_files = ("actor.pt", "rows.json.gz")
    if set(result["files"]) != set(expected_files):
        raise ValueError(f"{dest}: incomplete file manifest")
    for name in expected_files:
        if paths.sha_file(dest / name) != result["files"][name]:
            raise ValueError(f"{dest / name}: digest differs")
    rows = C.read_rows(dest / "rows.json.gz")
    if len(rows) != len(bundles) or any(
            {k: row[k] for k in b.key} != b.key for row, b in zip(rows, bundles, strict=True)):
        raise ValueError(f"{dest}: reporting bundle order or labels differ")
    if any(len(r["streams"]) != 2 or r["env_multi_stream_ticks"] < 1
           or r["offset_a"] != 0 or r["offset_b"] != 0 for r in rows):
        raise ValueError(f"{dest}: reporting is not simultaneous")
    if summarise(rows) != result["final"]:
        raise ValueError(f"{dest}: reporting metrics differ")
    return result


def cell_dir(root, fold_id, seed, learner):
    return root / fold_id / f"s{seed}" / learner.replace(" ", "_")


def cell(root, fold_id, seed, learner, device, budget=TR.BUDGET, hp=TR.HP, repeats=10, progress=None):
    fold, bundles, base = design(fold_id, seed, device, budget, hp, repeats)
    identity = paths.fingerprint(dict(base=base, learner=learner))
    dest = cell_dir(root, fold_id, seed, learner)
    if (dest / "result.json").exists():
        check(dest, identity, bundles, budget)
        return "skip"
    model, _ = encoders.load_encoder(fold_id, seed, device)
    cfg, _ = cells.config()
    actors, bank, metrics = train(model, fold, seed, device, learner == "Independent IPPO", budget, hp,
                                  TR.SELECT_REPEATS, progress or (lambda **kw: None))
    rows = evaluate(actors, bank, cfg, S.PRIMARY_RULES, bundles, device)
    dest.mkdir(parents=True, exist_ok=True)
    digest = C.write_rows(dest / "rows.json.gz", rows)
    import io

    buffer = io.BytesIO()
    torch.save({k: v.detach().cpu() for k, v in actors.state_dict().items()}, buffer)
    paths.write_bytes(dest / "actor.pt", buffer.getvalue())
    metrics.update(identity=identity, fold=fold_id, seed=seed, learner=learner, final=summarise(rows),
                   files={"rows.json.gz": digest, "actor.pt": paths.sha_file(dest / "actor.pt")})
    paths.write_json(dest / "result.json", metrics)
    check(dest, identity, bundles, budget)
    return "done"


def job(item):
    root, fold_id, seed, learner, device = item
    DEV.configure(device, 1)

    def progress(phase, update, commands, budget):
        if update == 1 or update % 10 == 0 or commands >= budget - 1:
            print(f"{fold_id}/s{seed}/{learner} {commands:,}/{budget:,} commands", flush=True)

    return cell(root, fold_id, seed, learner, device, progress=progress), f"{fold_id}/s{seed}/{learner}"


def smoke_job(item):
    root, learner, device = item
    DEV.configure(device, 1)
    hp = dict(TR.HP, n_evals=2)
    return cell(root, "S2", 0, learner, device, 8192, hp, 2), learner


def verify(root, device):
    rows = []
    for fold_id, seed, learner in cohort():
        _, bundles, base = design(fold_id, seed, device, TR.BUDGET, TR.HP, 10)
        rows.append(check(cell_dir(root, fold_id, seed, learner),
                          paths.fingerprint(dict(base=base, learner=learner)), bundles, TR.BUDGET))
    return rows


def report(rows):
    table = ["# S2/S3 simultaneous defender comparison", "",
             "Two streams start at tick 0 and share one high-response slot. Both actors receive only "
             "agent-local observations and histories. Results are exploratory validation on reused traces.", "",
             "| Scope | Learner | E1 | P1 | Depth | Joint protection | Actual cost per bundle | Overlap |",
             "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for fold_id in (*FOLDS, "Overall"):
        for learner in LEARNERS:
            selected = [r for r in rows if r["learner"] == learner and fold_id in (r["fold"], "Overall")]
            e1, p1, depth, joint, cost, overlap = (np.mean([r["final"][k]["value"] for r in selected])
                                                 for k in METRICS)
            table.append(f"| {fold_id} | {learner} | {e1:.3f} | {p1:.2%} | {depth:.3f} | {joint:.2%} | "
                         f"{cost:.3f} | {overlap:.2%} |")
    table += ["", "| Fold | Seed | MAPPO − IPPO E1 | MAPPO − IPPO P1 (pp) | MAPPO commands | IPPO commands |",
              "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for a, b in zip(rows[::2], rows[1::2], strict=True):
        if (a["fold"], a["seed"]) != (b["fold"], b["seed"]):
            raise ValueError("Result pair does not match")
        e1, p1 = (a["final"][k]["value"] - b["final"][k]["value"] for k in ("E1", "P1"))
        table.append(f"| {a['fold']} | {a['seed']} | {e1:+.3f} | {100*p1:+.2f} | {a['commands']} | {b['commands']} |")
    table += ["", "An atomic simulator tick may process two commands. Both arms stop within one command of the "
              "same ceiling. The comparison varies policy sharing and critic information. "
              "Completed cells are reused on rerun. An interrupted cell starts again.", ""]
    return "\n".join(table)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("selftest", "preflight", "smoke", "run", "verify"))
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be positive")
    DEV.configure("cpu" if args.stage == "selftest" else args.device, 1)
    if args.stage == "selftest":
        import unittest
        import test_independent_concurrent

        suite = unittest.defaultTestLoader.loadTestsFromModule(test_independent_concurrent)
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    DEV.preflight(args.device)
    if args.stage == "preflight":
        for fold_id in FOLDS:
            for seed in SEEDS:
                encoders.load_encoder(fold_id, seed, args.device)
        print("Preflight passed for ten frozen encoders.", flush=True)
        return 0
    if args.stage == "smoke":
        with tempfile.TemporaryDirectory(prefix="concurrent_ippo_smoke_") as tmp:
            for learner in LEARNERS:
                for expected in ("done", "skip"):
                    if cell(Path(tmp), "S2", 0, learner, args.device, 128, C.TINY_HP, 2) != expected:
                        raise ValueError("Smoke cell did not train and verify")
            outcome = run_jobs([(Path(tmp) / "parallel", learner, args.device) for learner in LEARNERS],
                               "run_independent_pilot:smoke_job", 2,
                               lambda kind, msg: print(kind, msg, flush=True))
            if outcome.get("done") != 2 or outcome.get("failed"):
                raise RuntimeError(f"Parallel smoke failed: {outcome}")
        print("Concurrent smoke passed for both learners, including parallel production-size rollouts.", flush=True)
        return 0
    with single_writer(ROOT / "run.lock"):
        lock = ROOT / "STACK.json"
        expected = encoders.stack_of(args.device)
        if lock.exists():
            if paths.read_json(lock) != expected:
                raise ValueError("Existing results use a different device or software stack")
        elif args.stage == "run":
            paths.write_json(lock, expected)
        else:
            raise FileNotFoundError(lock)
        if args.stage == "run":
            jobs = [(ROOT, *item, args.device) for item in cohort()]
            result = run_jobs(jobs, "run_independent_pilot:job", args.workers,
                              lambda kind, msg: print(kind, msg, flush=True),
                              names=[f"{f}/s{s}/{l}" for f, s, l in cohort()])
            if result.get("failed"):
                raise RuntimeError(f"Concurrent pilot incomplete: {result}")
        rows = verify(ROOT, args.device)
        paths.write_json(ROOT / "RESULTS.json", rows)
        paths.write_bytes(ROOT / "SUMMARY.md", report(rows).encode("utf-8"))
        print(f"Verified {len(rows)}/{len(cohort())} cells.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
