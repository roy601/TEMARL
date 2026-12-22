"""Test single defensive response substitutions at fixed S6 replay states."""
import argparse
import gzip
import json

import torch

import run_s6_matched_replay as matched
from eemarl.fusion.reliability import RecentError
from strict_observation import EncoderCache

pilot, cost = matched.pilot, matched.cost
ROOT = pilot.HERE / "s6_alternative_response_results"
SEEDS = (2, 3)
METRICS = ("P1", "E1", "depth", "cost")


def targets(baseline):
    # The baseline chooses the intervention tick once, before comparing actions.
    # Include every eligible episode with an opportunity, regardless of final outcome.
    return {i: event for i, (_, trace) in enumerate(baseline)
            if (event := next((g for g in trace["goals"] if g["failure"] == "high failed"), None)) is not None}


def validate(baseline, changed, schedule, action=None):
    for i, ((before, initial), (after, replayed)) in enumerate(zip(baseline, changed, strict=True)):
        if any(before[k] != after[k] for k in ("run", "p1", "horizon", "scenario")):
            raise ValueError("Paired replay episode identity differs")
        edit = replayed["edit"]
        target = schedule.get(i)
        if target is None:
            if (before, initial) != (after, replayed):
                raise ValueError("Replay changed an episode outside the intervention cohort")
            continue
        selected = target["proposed"] if action is None else action
        if edit is None or edit["proposed"] != selected:
            raise ValueError("Replay did not record the requested intervention")
        if any(edit[k] != target[k] for k in ("tick", "zone", "prefix", "proposals", "exposed_before")):
            raise ValueError("Baseline and intervention prefixes differ")
        if selected == target["proposed"] and (before != after or initial["goals"] != replayed["goals"]):
            raise ValueError("Reapplying the original action changed the replay")


def evaluate(record, device, repeats):
    seed, _, update, weights, digest = record
    cfg, rules = pilot.cells.config()
    traces = pilot.cells.P.runs(pilot.val_fold(cost.FOLD), "val")
    draw_seed = matched.DRAW_SEED + seed
    specs = pilot.cells.R.specs(traces, draw_seed, repeats, cfg)
    labels = [(trace["id"], k) for trace in traces for k in range(repeats)]
    if [spec.run_id for spec in specs] != [run for run, _ in labels]:
        raise ValueError("Replay draws do not match the frozen S6 episode order")
    if pilot.paths.sha_file(weights) != digest:
        raise ValueError("MAPPO checkpoint changed after verification")
    actor = pilot.build_actor(pilot.arms.get(pilot.LEARNERS["MAPPO"]).fusion).to(device)
    actor.load_state_dict(torch.load(weights, map_location="cpu", weights_only=True)[update], strict=True)
    model, encoder = pilot.load_encoder(cost.FOLD, seed, device)
    bank = EncoderCache(model, encoder["window"], device)
    recent = RecentError.from_actor(actor)

    def replay(schedule=None):
        rows = matched.replay(actor, bank, recent, specs, cfg, rules, device, interventions=schedule)
        if [row["run"] for row, _ in rows] != [run for run, _ in labels]:
            raise ValueError("Replay produced out-of-order episode rows")
        return rows

    baseline = replay()
    cohort = targets(baseline)
    placebo = replay({i: dict(event, action=matched.ACTIONS.index(event["proposed"]))
                      for i, event in cohort.items()})
    validate(baseline, placebo, cohort)

    def summarize(episodes):
        rows = [row for row, _ in episodes]
        selected = [rows[i] for i in cohort]
        return dict(all=pilot.summarise(rows), target=pilot.summarise(selected) if selected else None)

    reference = summarize(baseline)
    alternatives = {}
    for index, name in enumerate(matched.ACTIONS):
        changed = replay({i: dict(event, action=index) for i, event in cohort.items()})
        validate(baseline, changed, cohort, name)
        scores = summarize(changed)
        edits = {i: changed[i][1]["edit"] for i in cohort}
        gained = sum(changed[i][0]["protected"] > baseline[i][0]["protected"] for i in cohort)
        lost = sum(changed[i][0]["protected"] < baseline[i][0]["protected"] for i in cohort)
        alternatives[name] = dict(scores=scores, gained=gained, lost=lost,
                                  changed_actions=sum(event["proposed"] != name for event in cohort.values()),
                                  denied=sum(event["denied_here"] for event in edits.values()),
                                  engaged=sum(event["engaged"] for event in edits.values()),
                                  episodes=[dict(run=labels[i][0], repeat=labels[i][1], outcome=changed[i][0],
                                                 decision=edit) for i, edit in edits.items()])
        print(f"S6/s{seed} {name} done ({len(cohort)} intervention episodes)", flush=True)
    return dict(seed=seed, update=update, weights_sha256=digest, draw_seed=draw_seed, repeats=repeats,
                reference=reference, alternatives=alternatives,
                targets=[dict(run=labels[i][0], repeat=labels[i][1], outcome=baseline[i][0], decision=event)
                         for i, event in cohort.items()])


def report(results):
    lines = ["# S6 alternative defensive response replay", "",
             "For each saved MAPPO policy, replace the response at the first eligible goal-zone command "
             "where an executed high response failed and the honeypot was still unexposed. "
             "Each arm shares the baseline state, draws, and other agents' proposals at that decision. "
             "After the single edit, the unchanged policy controls the rest of the episode.", "",
             "## All replay episodes", "",
             "| Seed | Response | Target episodes | P1 | ΔP1 (pp) | E1 | ΔE1 | Depth | ΔDepth | Cost | ΔCost |",
             "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for seed in results:
        baseline = seed["reference"]["all"]
        methods = {"baseline": baseline, **{k: v["scores"]["all"] for k, v in seed["alternatives"].items()}}
        for name, score in methods.items():
            values = [f"{score['P1']:.2%}", f"{100 * (score['P1'] - baseline['P1']):+.2f}"]
            for metric in METRICS[1:]:
                values.extend((f"{score[metric]:.3f}", f"{score[metric] - baseline[metric]:+.3f}"))
            lines.append(f"| {seed['seed']} | {name} | {len(seed['targets'])} | " + " | ".join(values) + " |")
    lines += ["", "## Intervention episodes only", "",
              "| Seed | Response | Changed actions | Engaged at edit | Denied at edit | Protection gained | Protection lost | "
              "P1 | E1 | Depth | Cost |",
              "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for seed in results:
        baseline = seed["reference"]["target"]
        if baseline is None:
            continue
        lines.append(f"| {seed['seed']} | baseline | — | 0 | 0 | — | — | "
                     f"{baseline['P1']:.2%} | {baseline['E1']:.3f} | {baseline['depth']:.3f} | {baseline['cost']:.3f} |")
        for name, arm in seed["alternatives"].items():
            m = arm["scores"]["target"]
            lines.append(f"| {seed['seed']} | {name} | {arm['changed_actions']} | {arm['engaged']} | {arm['denied']} | "
                         f"{arm['gained']} | {arm['lost']} | {m['P1']:.2%} | {m['E1']:.3f} | "
                         f"{m['depth']:.3f} | {m['cost']:.3f} |")
    lines += ["", "This is a retrospective simulator diagnostic conditioned on baseline failures. "
              "It does not estimate the performance of a policy that can identify those moments online. "
              "Cost is measured after replay and may exceed the earlier checkpoint-selection cap. "
              "Draws reuse the S6 validation traces.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("smoke", "run"))
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    args = parser.parse_args()
    pilot.devices.configure(args.device, pilot.THREADS)
    pilot.devices.preflight(args.device)
    records = [r for r in matched.sources() if r[0] in SEEDS and r[1] == "MAPPO"]
    if [r[0] for r in records] != list(SEEDS):
        raise ValueError("Missing a requested saved MAPPO seed")
    with pilot.workers.single_writer(ROOT / "run.lock"):
        repeats = 8 if args.stage == "smoke" else matched.REPEATS
        results = [evaluate(record, args.device, repeats) for record in records]
        if not all(result["targets"] for result in results):
            raise ValueError("No eligible alternate response opportunities in at least one seed")
        if args.stage == "smoke":
            print("Alternative replay smoke passed: both seeds, all actions, exact placebo and unchanged controls.",
                  flush=True)
            return 0
        bundle = dict(fold="S6", stack=pilot.stack_of(args.device), results=results)
        pilot.paths.write_bytes(ROOT / "RESULTS.json.gz", gzip.compress(
            json.dumps(pilot.paths._clean(bundle), allow_nan=False).encode("utf-8"), mtime=0))
        pilot.paths.write_bytes(ROOT / "SUMMARY.md", report(results).encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
