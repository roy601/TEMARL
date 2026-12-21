"""Select S6 checkpoints under two shared validation mean-cost limits."""
from __future__ import annotations

import argparse
import gzip
import io
import json
import math
import tempfile
import unittest
from pathlib import Path

INVOCATION_DIR = Path.cwd()

import numpy as np
import torch

import run_strict as pilot

RESULTS = pilot.HERE / "s6_cost_results"
FOLD = "S6"
OBJECTIVE = "goal_loss_depth"
CAPS = {"cost_3_90": 3.90, "cost_4_30": 4.30}
RULES = ("e1_first", *CAPS)
EPS = 1e-9


def cohort():
    return [(seed, learner) for seed in pilot.SEEDS for learner in pilot.LEARNERS]


def pick(curve):
    """Use only checkpoint-selection scores. Final scores never enter this function."""
    for row in curve:
        if any(row[k] is None or not math.isfinite(row[k])
               for k in ("val_E1", "val_P1", "val_depth", "val_cost")):
            raise ValueError("Checkpoint selection requires finite E1, P1, depth and cost")
    if not curve:
        raise ValueError("No candidate checkpoints")
    original = max(curve, key=lambda r: (r["val_E1"], r["val_P1"], -r["update"]))
    selected = {"e1_first": original["update"]}
    for rule, limit in CAPS.items():
        feasible = [r for r in curve if r["val_cost"] <= limit + EPS]
        best = max(feasible, key=lambda r: (r["val_P1"], r["val_E1"], r["val_depth"], -r["update"]),
                   default=None)
        selected[rule] = None if best is None else best["update"]
    return selected


def identity_for(seed, learner, design, record, stack, hp, steps):
    base = pilot.identity_for(FOLD, seed, learner, design, record, stack, hp, steps, OBJECTIVE)
    return pilot.paths.fingerprint({"base": base, "capture_checkpoints": True, "caps": CAPS,
                                    "selection_code": pilot.paths.sha_lf(Path(__file__).resolve())})


def write_weights(path, weights):
    data = io.BytesIO()
    torch.save(weights, data)
    pilot.paths.write_bytes(path, data.getvalue())


def check(dest, identity, labels, hp, steps):
    record = pilot.paths.read_json(dest / "result.json")
    updates, achieved = pilot.budget(steps, hp)
    checks = sorted({round(updates * i / hp["n_evals"]) for i in range(1, hp["n_evals"] + 1)} - {0})
    if (record["identity_sha256"] != identity or record["fold"] != FOLD or record["objective"] != OBJECTIVE
            or record["learner"] != dest.name or f"s{record['seed']}" != dest.parent.name
            or record["n_updates"] != updates or record["env_steps_achieved"] != achieved
            or record["eval_at"] != checks or [row["update"] for row in record["curve"]] != checks
            or [row["update"] for row in record["diagnostics"]] != list(range(1, updates + 1))):
        raise ValueError(f"{dest}: training identity or validation schedule mismatch")
    selected = pick(record["curve"])
    if selected != record["selected"] or selected["e1_first"] != record["best_update"]:
        raise ValueError(f"{dest}: checkpoint selection mismatch")
    used = {u for u in selected.values() if u is not None}
    expected = {"checkpoints.pt", *(f"rows_{u}.json.gz" for u in used)}
    if set(record["files"]) != expected or set(record["final"]) != {str(u) for u in used}:
        raise ValueError(f"{dest}: missing checkpoint or evaluation artifact")
    for name, digest in record["files"].items():
        if pilot.paths.sha_file(dest / name) != digest:
            raise ValueError(f"{dest / name}: file hash mismatch")
    weights = torch.load(dest / "checkpoints.pt", map_location="cpu", weights_only=True)
    if set(weights) != set(checks):
        raise ValueError(f"{dest}: full checkpoint schedule is missing")
    with torch.random.fork_rng(devices=[]):
        actor = pilot.build_actor(pilot.arms.get(pilot.LEARNERS[record["learner"]]).fusion)
        for tensors in weights.values():
            actor.load_state_dict(tensors, strict=True)
            if any(not torch.isfinite(t).all() for t in tensors.values()):
                raise ValueError(f"{dest}: nonfinite candidate weights")
    for update in used:
        rows = json.loads(gzip.decompress((dest / f"rows_{update}.json.gz").read_bytes()))
        if ([{k: row[k] for k in ("run", "repeat")} for row in rows] != labels
                or pilot.summarise(rows) != record["final"][str(update)]):
            raise ValueError(f"{dest}: evaluation rows or metrics mismatch at update {update}")
    return record


def run_cell(seed, learner, device, root, *, hp=pilot.HP, steps=pilot.STEPS,
             repeats=pilot.cells.REPEATS, stop_after_update=None):
    design = pilot.designs(FOLD, seed, repeats)
    cfg, rules, training, select, final, labels = design
    _, encoder_record = pilot.encoder_record(FOLD, seed)
    identity = identity_for(seed, learner, design, encoder_record, pilot.stack_of(device), hp, steps)
    dest = pilot.cell_path(root, FOLD, seed, learner, OBJECTIVE)
    if (dest / "result.json").exists():
        return "skip", check(dest, identity, labels, hp, steps)
    encoder, loaded = pilot.load_encoder(FOLD, seed, device)
    if loaded != encoder_record:
        raise RuntimeError("Encoder record changed during setup")
    resume = dest / "resume.pkl"
    out = pilot.train(pilot.arms.get(pilot.LEARNERS[learner]), encoder, cfg, training, select, seed,
                      steps, loaded["window"], pilot.cells.MAX_STEPS, rules, device, hp, resume,
                      stop_after_update=stop_after_update, verbose=True, identity=identity,
                      objective=OBJECTIVE, capture_checkpoints=True)
    actor, bank, recent, snapshots = (out.pop(k) for k in ("actor", "bank", "recent_fn", "checkpoints"))
    selected = pick(out["curve"])
    write_weights(dest / "checkpoints.pt", snapshots)
    names = ["checkpoints.pt"]
    metrics = {}
    for update in sorted({u for u in selected.values() if u is not None}):
        actor.load_state_dict(snapshots[update])
        rows = [dict(row, **label) for row, label in zip(
            pilot.evaluate(actor, bank, recent, final, cfg, pilot.cells.MAX_STEPS, rules, device,
                           strict_feedback=True), labels, strict=True)]
        name = f"rows_{update}.json.gz"
        pilot.paths.write_bytes(dest / name, gzip.compress(
            json.dumps(pilot.paths._clean(rows), allow_nan=False).encode("utf-8"), mtime=0))
        metrics[str(update)] = pilot.summarise(rows)
        names.append(name)
    out.update(fold=FOLD, seed=seed, learner=learner, objective=OBJECTIVE, selected=selected, final=metrics,
               files={name: pilot.paths.sha_file(dest / name) for name in names})
    pilot.paths.write_json(dest / "result.json", out)
    verified = check(dest, identity, labels, hp, steps)
    resume.unlink(missing_ok=True)
    return "done", verified


def job(item):
    seed, learner, device, root = item
    pilot.devices.configure(device, pilot.THREADS)
    status, _ = run_cell(seed, learner, device, root)
    return status, f"S6/s{seed}/{learner}"


def lock(root, device, *, write=False):
    path = root / "RUN.json"
    stack = pilot.stack_of(device)
    expected = {"pilot": "S6 matched-cost checkpoint selection", "stack": stack,
                "caps": CAPS, "objective": OBJECTIVE, "strict_code": pilot.code_identity(),
                "driver": pilot.paths.sha_lf(Path(__file__).resolve())}
    if path.exists():
        if pilot.paths.read_json(path) != expected:
            raise RuntimeError(f"{root}: experiment code, stack or limits differ")
    elif write:
        pilot.paths.write_json(path, expected)
    else:
        raise FileNotFoundError(path)
    return stack


def verify(root, stack, *, hp=pilot.HP, steps=pilot.STEPS, repeats=pilot.cells.REPEATS):
    results = []
    for seed, learner in cohort():
        design = pilot.designs(FOLD, seed, repeats)
        _, encoder_record = pilot.encoder_record(FOLD, seed)
        identity = identity_for(seed, learner, design, encoder_record, stack, hp, steps)
        results.append(check(pilot.cell_path(root, FOLD, seed, learner, OBJECTIVE), identity,
                             design[-1], hp, steps))
    print(f"S6 MATCHED-COST VERIFY PASS: {len(results)}/{len(cohort())} cells", flush=True)
    return results


def report(root, results):
    by_cell = {(r["seed"], r["learner"]): r for r in results}
    common = [seed for seed in pilot.SEEDS if all(
        by_cell[seed, learner]["selected"][rule] is not None for learner in pilot.LEARNERS for rule in RULES)]
    lines = [
        "# S6 matched-cost checkpoint pilot", "",
        "The same training reward and checkpoint candidates are used for both limits. "
        "A cap applies to mean cost on selection draws. Reporting draws can exceed it.", "",
        f"Means below use the same {len(common)}/{len(pilot.SEEDS)} seeds with feasible selections for "
        "both learners at both limits.", "",
        "| Selection | Learner | Feasible (all seeds) | Reporting cost over cap (all feasible) | E1 | P1 | Depth | Cost |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for rule in RULES:
        for learner in pilot.LEARNERS:
            valid = [r["final"][str(r["selected"][rule])]
                     for seed in pilot.SEEDS if (r := by_cell[seed, learner])["selected"][rule] is not None]
            matched = [by_cell[seed, learner] for seed in common]
            over = (f"{sum(row['cost'] > CAPS[rule] + EPS for row in valid)}/{len(valid)}"
                    if rule in CAPS and valid else "—")
            means = "— | — | — | —"
            if matched:
                e1, p1, depth, cost = (np.mean([r["final"][str(r["selected"][rule])][k] for r in matched])
                                       for k in ("E1", "P1", "depth", "cost"))
                means = f"{e1:.3f} | {p1:.2%} | {depth:.3f} | {cost:.3f}"
            lines.append(f"| {rule} | {learner} | {len(valid)}/{len(pilot.SEEDS)} | {over} | {means} |")
    lines += ["", "## Checkpoint and reporting metrics by seed", "",
              "| Seed | Learner | Selection | Update | Selection cost | E1 | P1 | Depth | Reporting cost |",
              "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for seed, learner in cohort():
        r = by_cell[seed, learner]
        curve = {row["update"]: row for row in r["curve"]}
        for rule, update in r["selected"].items():
            if update is None:
                lines.append(f"| {seed} | {learner} | {rule} | Infeasible | — | — | — | — | — |")
            else:
                row = r["final"][str(update)]
                lines.append(f"| {seed} | {learner} | {rule} | {update} | {curve[update]['val_cost']:.3f} | "
                             f"{row['E1']:.3f} | {row['P1']:.2%} | {row['depth']:.3f} | {row['cost']:.3f} |")
    lines += ["", "The paired settings reuse the same validation traces. Reporting draws were never used "
              "to choose a checkpoint. A higher cap permits different checkpoints but does not alter training.", ""]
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
    if args.stage == "selftest":
        import test_s6_cost

        pilot.devices.configure("cpu", pilot.THREADS)
        suite = unittest.defaultTestLoader.loadTestsFromModule(test_s6_cost)
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    pilot.devices.configure(args.device, pilot.THREADS)
    if args.stage == "preflight":
        return pilot.main(["preflight", "--additional-fold", "--device", args.device])
    if args.stage == "smoke":
        from test_s6_cost import smoke

        with tempfile.TemporaryDirectory(prefix="eemarl_s6_cost_") as tmp:
            smoke(Path(tmp), args.device)
        return 0
    with pilot.workers.single_writer(root / "run.lock"):
        stack = lock(root, args.device, write=args.stage == "run")
        if args.stage == "run":
            outcome = pilot.workers.run_jobs(
                [(seed, learner, args.device, root) for seed, learner in cohort()],
                "run_s6_cost:job", args.workers, lambda kind, msg: print(kind, msg, flush=True),
                names=[f"S6/s{seed}/{learner}" for seed, learner in cohort()],
            )
            if outcome.get("failed"):
                raise RuntimeError(f"Incomplete S6 matched-cost pilot: {outcome}")
        report(root, verify(root, stack))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
