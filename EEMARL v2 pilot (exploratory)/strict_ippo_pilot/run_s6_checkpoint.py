"""Re-select saved S6 actors under a cost cap and engagement floors."""
import argparse
from pathlib import Path

import numpy as np
import torch

import run_s6_cost as cost
from strict_observation import EncoderCache
from eemarl.fusion.reliability import RecentError

pilot = cost.pilot
ROOT = pilot.HERE / "s6_checkpoint_results"
CAP, MIN_E1, MIN_DEPTH = 3.90, 6.0, 7.0
REPORT_SEED, REPEATS = 860_000, 60
RULES = ("cost_only", "cost_and_floors")


def select(curve):
    prior = cost.pick(curve)["cost_3_90"]
    eligible = [r for r in curve if r["val_cost"] <= CAP + cost.EPS
                and r["val_E1"] >= MIN_E1 and r["val_depth"] >= MIN_DEPTH]
    best = max(eligible, key=lambda r: (r["val_P1"], r["val_E1"], r["val_depth"], -r["update"]),
               default=None)
    return dict(cost_only=prior, cost_and_floors=best["update"] if best else None)


def evaluate_cell(record, device):
    seed, learner = record["seed"], record["learner"]
    selected = select(record["curve"])
    cfg, rules = pilot.cells.config()
    traces = pilot.cells.P.runs(pilot.val_fold(cost.FOLD), "val")
    specs = pilot.cells.R.specs(traces, REPORT_SEED + seed, REPEATS, cfg)
    labels = [(trace["id"], repeat) for trace in traces for repeat in range(REPEATS)]
    if [spec.run_id for spec in specs] != [run for run, _ in labels]:
        raise ValueError("Reporting episode order differs")
    model, enc = pilot.load_encoder(cost.FOLD, seed, device)
    bank = EncoderCache(model, enc["window"], device)
    actor = pilot.build_actor(pilot.arms.get(pilot.LEARNERS[learner]).fusion).to(device)
    cell = pilot.cell_path(cost.RESULTS, cost.FOLD, seed, learner, cost.OBJECTIVE)
    checkpoint = cell / "checkpoints.pt"
    if pilot.paths.sha_file(checkpoint) != record["files"]["checkpoints.pt"]:
        raise ValueError(f"{checkpoint}: changed after verification")
    weights = torch.load(checkpoint, map_location="cpu", weights_only=True)
    outcomes = {}
    for update in sorted({u for u in selected.values() if u is not None}):
        actor.load_state_dict(weights[update], strict=True)
        recent = RecentError.from_actor(actor)
        episodes = pilot.evaluate(actor, bank, recent, specs, cfg, pilot.cells.MAX_STEPS, rules,
                                  device, strict_feedback=True)
        rows = [dict(row, run=run, repeat=repeat)
                for row, (run, repeat) in zip(episodes, labels, strict=True)]
        outcomes[str(update)] = {"metrics": pilot.summarise(rows), "rows": rows}
    curve = {r["update"]: r for r in record["curve"]}
    return {"seed": seed, "learner": learner, "parent_identity": record["identity_sha256"],
            "weights_sha256": record["files"]["checkpoints.pt"], "selected": selected,
            "selection_metrics": {k: curve[u] if u is not None else None for k, u in selected.items()},
            "outcomes": outcomes}


def report(data):
    cells = {(r["seed"], r["learner"]): r for r in data}
    common = [seed for seed in pilot.SEEDS if all(
        cells[seed, learner]["selected"][rule] is not None for learner in pilot.LEARNERS for rule in RULES)]
    lines = [
        "# S6 checkpoint selection with a cost cap and engagement floors", "",
        f"Selection cap {CAP:.2f}, E1 minimum {MIN_E1:.1f}, depth minimum {MIN_DEPTH:.1f}. "
        f"Reporting uses {REPEATS} fresh draws per trace on the same validation traces.", "",
        f"Summary means use the same {len(common)}/5 seeds across learners and rules. "
        "Infeasible cells are shown in the per-seed table.", "",
        "| Rule | Learner | Feasible | E1 | P1 | Depth | Actual cost |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for rule in RULES:
        for learner in pilot.LEARNERS:
            matched = [cells[seed, learner] for seed in common]
            rows = [r["outcomes"][str(r["selected"][rule])]["metrics"] for r in matched]
            n = sum(cells[seed, learner]["selected"][rule] is not None for seed in pilot.SEEDS)
            metrics = "— | — | — | —"
            if rows:
                e1, p1, depth, expense = (np.mean([r[k] for r in rows]) for k in ("E1", "P1", "depth", "cost"))
                metrics = f"{e1:.3f} | {p1:.2%} | {depth:.3f} | {expense:.3f}"
            lines.append(f"| {rule} | {learner} | {n}/5 | {metrics} |")
    lines += ["", "| Seed | Learner | Rule | Update | E1 | P1 | Depth | Actual cost | Reporting constraints breached |",
              "| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |"]
    for r in data:
        for rule, update in r["selected"].items():
            prefix = f"| {r['seed']} | {r['learner']} | {rule} |"
            if update is None:
                lines.append(f"{prefix} Infeasible | — | — | — | — | — |")
                continue
            m = r["outcomes"][str(update)]["metrics"]
            failed = [name for name, condition in (
                ("cost", m["cost"] > CAP + cost.EPS), ("E1", m["E1"] < MIN_E1),
                ("depth", m["depth"] < MIN_DEPTH))
                if condition and (name == "cost" or rule == "cost_and_floors")]
            lines.append(f"{prefix} {update} | {m['E1']:.3f} | {m['P1']:.2%} | {m['depth']:.3f} | "
                         f"{m['cost']:.3f} | {', '.join(failed) or 'None'} |")
    return "\n".join(lines) + "\n"


def selftest():
    def row(u, e1, depth, p1, expense):
        return dict(update=u, val_E1=e1, val_depth=depth, val_P1=p1, val_cost=expense)

    rows = [row(1, 5.9, 8, .6, 3), row(2, 7, 6.9, .9, 3), row(3, 8, 8, 1, 3.91),
            row(4, 6, 7, .3, 3.90), row(5, 6, 7, .3, 3.90)]
    if select(rows[::-1]) != dict(cost_only=2, cost_and_floors=4):
        raise AssertionError("Selection failed cap, minimums or earliest tie-break")
    if select(rows[:3])["cost_and_floors"] is not None:
        raise AssertionError("An infeasible cell was selected")
    print("S6 CHECKPOINT SELFTEST PASS", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("selftest", "run"))
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    args = parser.parse_args()
    if args.stage == "selftest":
        selftest()
        return
    pilot.devices.configure(args.device, pilot.THREADS)
    pilot.devices.preflight(args.device)
    stack = cost.lock(cost.RESULTS, args.device)
    with pilot.workers.single_writer(ROOT / "run.lock"):
        records = cost.verify(cost.RESULTS, stack)
        evaluated = []
        for record in records:
            result = evaluate_cell(record, args.device)
            evaluated.append(result)
            print(f"S6/s{result['seed']}/{result['learner']} {result['selected']}", flush=True)
        pilot.paths.write_json(ROOT / "RESULTS.json", {
            "report_seed": REPORT_SEED, "repeats_per_trace": REPEATS, "cap": CAP, "min_e1": MIN_E1,
            "min_depth": MIN_DEPTH, "stack": stack, "cells": evaluated,
        })
        pilot.paths.write_bytes(ROOT / "SUMMARY.md", report(evaluated).encode("utf-8"))


if __name__ == "__main__":
    main()
