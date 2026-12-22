"""Compare the fixed S6 depth-bonus run with ten fresh goal-loss-only cells."""
from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

INVOCATION_DIR = Path.cwd()

import numpy as np

import run_strict as pilot

RESULTS = pilot.HERE / "s6_goal_loss_results"
FOLD = "S6"
GOAL = "goal_loss"
COMBINED = "goal_loss_depth"


def cohort():
    return [(fold, seed, learner, GOAL) for fold, seed, learner, _ in pilot.planned_cells(False, True)]


def reference(device):
    # The previous runner verifies every reference cell against its original
    # code, stack, data, encoder, checkpoint selection and evaluation draws.
    return pilot.verify(pilot.S6_RESULTS, device, additional_fold=True)


def lock(root, device, baseline, *, write=False):
    path = root / "RUN.json"
    stack = pilot.stack_of(device)
    expected = {
        "pilot": "S6 goal-loss-only",
        "stack": stack,
        "driver": pilot.paths.sha_lf(Path(__file__).resolve()),
        "strict_code": pilot.code_identity(),
        "cohort": [list(cell) for cell in cohort()],
        "reward": list(pilot.OBJECTIVES[GOAL]),
        "reference": pilot.paths.fingerprint(baseline),
    }
    if path.exists():
        if pilot.paths.read_json(path) != expected:
            raise RuntimeError(f"{root}: code, device or reference differs. Use a fresh results directory.")
    elif write:
        pilot.paths.write_json(path, expected)
    else:
        raise FileNotFoundError(path)
    return stack


def verify(root, stack, *, hp=pilot.HP, steps=pilot.STEPS, repeats=pilot.cells.REPEATS):
    results = []
    for fold, seed, learner, objective in cohort():
        design = pilot.designs(fold, seed, repeats)
        _, record = pilot.encoder_record(fold, seed)
        identity = pilot.identity_for(fold, seed, learner, design, record, stack, hp, steps, objective)
        results.append(pilot.check_cell(pilot.cell_path(root, fold, seed, learner, objective),
                                        identity, design[-1], hp, steps, objective))
    print(f"S6 GOAL-LOSS VERIFY PASS: {len(results)}/{len(cohort())} cells, episode rows and actor weights",
          flush=True)
    return results


def report(root, goal, baseline):
    scores = {(row["objective"], row["learner"], row["seed"]): row["final"]
              for row in (*goal, *baseline)}
    lines = [
        "# S6 matched goal-loss versus goal-loss plus depth", "",
        "Five paired seeds. The simulator already rewards engagement and novel techniques. "
        "Both conditions use a -5 goal-loss penalty. The combined condition adds +0.20 "
        "per newly engaged distinct technique. Evaluation uses the original reward.", "",
        "| Training condition | Learner | E1 | P1 | Depth | Exposure | Cost |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for objective in (GOAL, COMBINED):
        for learner in pilot.LEARNERS:
            rows = [scores[objective, learner, seed] for seed in pilot.SEEDS]
            e1, p1, depth, exposure, cost = (np.mean([r[key] for r in rows]) for key in pilot.METRICS)
            lines.append(f"| {objective} | {learner} | {e1:.3f} | {p1:.2%} | "
                         f"{depth:.3f} | {exposure:.2%} | {cost:.3f} |")
    lines += ["", "## Paired depth-bonus effect (combined minus goal loss only)", "",
              "| Learner | Seed | ΔE1 | ΔP1 (pp) | ΔDepth | ΔExposure (pp) | ΔCost |",
              "| --- | --- | ---: | ---: | ---: | ---: | ---: |"]
    for learner in pilot.LEARNERS:
        differences = []
        for seed in pilot.SEEDS:
            a, b = (scores[objective, learner, seed] for objective in (COMBINED, GOAL))
            differences.append([a[key] - b[key] for key in pilot.METRICS])
        for seed, (e1, p1, depth, exposure, cost) in zip(
                (*pilot.SEEDS, "Mean"), (*differences, np.mean(differences, axis=0)), strict=True):
            lines.append(f"| {learner} | {seed} | {e1:+.3f} | {p1*100:+.2f} | "
                         f"{depth:+.3f} | {exposure*100:+.2f} | {cost:+.3f} |")
    lines += ["", "The comparison reuses the same validation traces and evaluation draws. "
              "Results are descriptive across these seeds and traces.", ""]
    pilot.paths.write_bytes(root / "SUMMARY.md", "\n".join(lines).encode("utf-8"))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("selftest", "preflight", "smoke", "run", "verify"))
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--results", type=Path, default=RESULTS)
    args = parser.parse_args(argv)
    if args.workers < 1:
        parser.error("--workers must be positive")
    root = (INVOCATION_DIR / args.results).resolve()
    if root == pilot.S6_RESULTS.resolve():
        parser.error("Choose a separate results directory from the existing depth-bonus run")

    if args.stage == "selftest":
        return pilot.main(["selftest"])
    pilot.devices.configure(args.device, pilot.THREADS)
    if args.stage == "preflight":
        pilot.main(["preflight", "--additional-fold", "--device", args.device])
        reference(args.device)
    elif args.stage == "smoke":
        from test_strict import compare_resume, smoke_workers

        with tempfile.TemporaryDirectory(prefix="eemarl_s6_goal_loss_") as tmp:
            compare_resume(Path(tmp), args.device, GOAL, fold=FOLD)
            smoke_workers(Path(tmp) / "parallel", args.device, GOAL, folds=(FOLD, FOLD))
        print("S6 GOAL-LOSS SMOKE PASS: both learners, exact resume and parallel workers", flush=True)
    else:
        with pilot.workers.single_writer(root / "run.lock"):
            baseline = reference(args.device)
            stack = lock(root, args.device, baseline, write=args.stage == "run")
            if args.stage == "run":
                jobs = [(*cell, args.device, root) for cell in cohort()]
                outcome = pilot.workers.run_jobs(
                    jobs, "run_strict:job", args.workers,
                    lambda kind, msg: print(kind, msg, flush=True),
                    names=[f"{fold}/s{seed}/{learner}" for fold, seed, learner, _ in cohort()],
                )
                if outcome.get("failed"):
                    raise RuntimeError(f"Incomplete S6 pilot: {outcome}")
            report(root, verify(root, stack), baseline)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
