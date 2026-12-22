"""Evaluate one fixed, past-only response switch on saved S6 MAPPO actors."""
import argparse
import gzip
import json
import math

import numpy as np
import torch

import run_s6_matched_replay as matched
from eemarl.fusion.reliability import RecentError
from strict_observation import EncoderCache

pilot, cost = matched.pilot, matched.cost
ROOT = pilot.HERE / "s6_local_switch_results"
CAP = matched.checkpoint.CAP
ENVIRONMENT = matched.ACTIONS.index("high_environment")
PERSONA = matched.ACTIONS.index("high_persona")
E = matched.E
METRICS = ("E1", "P1", "depth", "cost")


def switch_response(local, proposed):
    """Switch only after the agent's own last high_environment failed locally."""
    out = proposed.copy()
    trigger = ((proposed == ENVIRONMENT) & (local[..., E.O_SIGHTED] == 1)
               & (local[..., E.O_MYDECOY + ENVIRONMENT] == 1) & (local[..., E.O_MYENGAGED] == 0))
    out[trigger] = PERSONA
    return out


def within_cap(cost_value):
    return math.isfinite(cost_value) and cost_value <= CAP + cost.EPS


def evaluate(record, device, repeats, *, smoke=False):
    seed, _, update, weights, digest = record
    cfg, rules = pilot.cells.config()
    traces = pilot.cells.P.runs(pilot.val_fold(cost.FOLD), "val")
    specs = pilot.cells.R.specs(traces, matched.DRAW_SEED + seed, repeats, cfg)
    labels = [(trace["id"], k) for trace in traces for k in range(repeats)]
    if [spec.run_id for spec in specs] != [run for run, _ in labels]:
        raise ValueError("S6 draw IDs differ")
    if pilot.paths.sha_file(weights) != digest:
        raise ValueError("MAPPO checkpoint changed after verification")
    model, provenance = pilot.load_encoder(cost.FOLD, seed, device)
    bank = EncoderCache(model, provenance["window"], device)
    actor = pilot.build_actor(pilot.arms.get(pilot.LEARNERS["MAPPO"]).fusion).to(device)
    actor.load_state_dict(torch.load(weights, map_location="cpu", weights_only=True)[update], strict=True)
    recent = RecentError.from_actor(actor)
    baseline = matched.replay(actor, bank, recent, specs, cfg, rules, device)
    switched = matched.replay(actor, bank, recent, specs, cfg, rules, device, local_rule=switch_response)
    if smoke:
        control = matched.replay(actor, bank, recent, specs, cfg, rules, device, local_rule=lambda local, acts: acts)
        canonical = pilot.evaluate(actor, bank, recent, specs, cfg, pilot.cells.MAX_STEPS, rules,
                                   device, strict_feedback=True)
        if baseline != control or [row for row, _ in baseline] != canonical:
            raise ValueError("Baseline or no-op rule changed the original MAPPO replay")
    pairs = []
    for (run, repeat), (a, baseline_trace), (b, trace) in zip(labels, baseline, switched, strict=True):
        if a["run"] != run or any(a[k] != b[k] for k in ("run", "p1", "scenario", "horizon")):
            raise ValueError("Replay episode order or eligibility differs")
        if not trace["local_switches"] and (a, baseline_trace) != (b, trace):
            raise ValueError("An episode with zero substitutions changed")
        pairs.append(dict(run=run, repeat=repeat, original=a, switched=b,
                          switches=trace["local_switches"]))
    original = pilot.summarise([a for a, _ in baseline])
    adjusted = pilot.summarise([b for b, _ in switched])
    return dict(seed=seed, update=update, draw_seed=matched.DRAW_SEED + seed, weights_sha256=digest,
                original=original, switched=adjusted, episodes=pairs)


def report(results):
    lines = ["# S6 local-history high_persona switching", "",
             "The rule switches a proposed high_environment to high_persona only when the same agent "
             "sighted activity in the preceding tick, executed high_environment, and did not engage it. "
             "Both arms use the same frozen policy, episode draws, and simulator arbitration.", "",
             f"The {CAP:.2f} cap is a gate on measured mean episode cost. All runs are shown, including "
             "over-cap results. The simulator keeps its original per-tick high-response budget.", "",
             "| Seed | Policy | E1 | P1 | Depth | Actual cost | Within cap |",
             "| --- | --- | ---: | ---: | ---: | ---: | --- |"]
    for row in [*results, dict(seed="Mean", **{
        method: {m: float(np.mean([r[method][m] for r in results])) for m in METRICS}
        for method in ("original", "switched")
    })]:
        for method in ("original", "switched"):
            m = row[method]
            lines.append(f"| {row['seed']} | {method} | {m['E1']:.3f} | {m['P1']:.2%} | {m['depth']:.3f} | "
                         f"{m['cost']:.3f} | {'yes' if within_cap(m['cost']) else 'no'} |")
    lines += ["", "| Seed | Switched episodes | Total switches | Protection gained | Protection lost | ΔP1 (pp) | ΔCost |",
              "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in results:
        episodes = row["episodes"]
        gain = sum(p["original"]["p1"] > 0 and p["switched"]["protected"] > p["original"]["protected"] for p in episodes)
        loss = sum(p["original"]["p1"] > 0 and p["switched"]["protected"] < p["original"]["protected"] for p in episodes)
        a, b = row["original"], row["switched"]
        lines.append(f"| {row['seed']} | {sum(p['switches'] > 0 for p in episodes)} | "
                     f"{sum(p['switches'] for p in episodes)} | {gain} | {loss} | "
                     f"{100 * (b['P1'] - a['P1']):+.2f} | {b['cost'] - a['cost']:+.3f} |")
    lines += ["", "The fixed rule is exploratory. Draws match the earlier S6 replay and reuse its validation traces.", ""]
    return "\n".join(lines)


def selftest():
    local = np.zeros((1, E.N_AGENTS, E.LOCAL_DIM), np.float32)
    proposed = np.array([[ENVIRONMENT, ENVIRONMENT, ENVIRONMENT, 0]])
    local[..., E.O_SIGHTED] = 1
    local[..., E.O_MYDECOY + ENVIRONMENT] = 1
    local[0, 1, E.O_MYENGAGED] = 1
    local[0, 2, E.O_SIGHTED] = 0
    if switch_response(local, proposed).tolist() != [[PERSONA, ENVIRONMENT, ENVIRONMENT, 0]]:
        raise AssertionError("Local switch triggered on the wrong agents")
    if proposed.tolist() != [[ENVIRONMENT, ENVIRONMENT, ENVIRONMENT, 0]]:
        raise AssertionError("Rule mutated the input action array")
    if not within_cap(3.90) or within_cap(3.901):
        raise AssertionError("Cost cap check failed")
    print("Local rule and cap selftest passed.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("selftest", "smoke", "run"))
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    args = parser.parse_args()
    if args.stage == "selftest":
        selftest()
        return 0
    pilot.devices.configure(args.device, pilot.THREADS)
    pilot.devices.preflight(args.device)
    records = [r for r in matched.sources() if r[1] == "MAPPO"]
    if [r[0] for r in records] != list(pilot.SEEDS):
        raise ValueError("Expected five verified MAPPO checkpoints")
    if args.stage == "smoke":
        for seed in (0, 2, 3):
            evaluate(records[seed], args.device, 8, smoke=True)
        print("Local switch smoke passed, including exact no-op parity.", flush=True)
        return 0
    with pilot.workers.single_writer(ROOT / "run.lock"):
        results = []
        for record in records:
            row = evaluate(record, args.device, matched.REPEATS)
            results.append(row)
            print(f"S6/s{row['seed']} done ({len(results)}/5)", flush=True)
        bundle = dict(fold="S6", stack=pilot.stack_of(args.device), cap=CAP, repeats=matched.REPEATS,
                      results=results)
        pilot.paths.write_bytes(ROOT / "RESULTS.json.gz", gzip.compress(
            json.dumps(pilot.paths._clean(bundle), allow_nan=False).encode("utf-8"), mtime=0))
        pilot.paths.write_bytes(ROOT / "SUMMARY.md", report(results).encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
