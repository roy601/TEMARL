"""Rule-only audit of joint containment versus independent local voting."""
from collections import Counter
import gzip
from itertools import combinations, permutations, product
import json
import os
from pathlib import Path

import sim
from mission_env import Action, LinkCase, MissionEnv, ZONES
from eemarl.envs.rules import ACTIONS

os.chdir(sim.V1)
from eemarl import cells, paths

HERE = Path(__file__).resolve().parent
OUT = HERE / "mission_audit_results"
FOLDS = ("S2", "S3")
REPEATS = 3
DRAW_SEED = 94_021_000
MODES = ("independent_local", "coordinated_messages", "source_only")
HIGH_RESPONSE = ACTIONS.index("high_environment")


def defensive_action(observation, mode):
    """Compute one action with just one agent's observation."""
    response = HIGH_RESPONSE if observation["seen"] else 0
    link = observation["link"]
    if link is None:
        return Action(response=response)
    source = link["incident"] is not None
    alert = link["incident"] is True
    clear = link["service_in_use"] is False
    if link["phase"] == "alert":
        return Action(response=response, send=mode == "coordinated_messages" and (alert if source else clear))
    if mode == "source_only":
        vote = source and alert
    else:
        # Local vetoes already express the two conditions without exchanging bits.
        vote = alert if source else clear
        if mode == "coordinated_messages":
            vote = vote and link["message"] is True
    return Action(response=response, vote=vote)


def run_case(cfg, specs, case, mode):
    env = MissionEnv(cfg)
    if env.replay.crules.k != 1:
        raise ValueError("The audit requires K=1")
    observations = env.reset(specs, (0, 0), (case,))
    denied = grants = sent = ticks = 0
    reward_total = 0.0
    while not env.replay.done:
        actions = [defensive_action(observation, mode) for observation in observations]
        if mode == "coordinated_messages":
            sent += sum(obs["link"] is not None and obs["link"]["phase"] == "alert" for obs in observations)
        observations, reward, _, info = env.step(actions)
        replay_info = info["replay"]
        high = sum(action in sim.HIGH for action in replay_info["executed"])
        if high > 1:
            raise ValueError("A replay tick exceeded K=1")
        grants += high
        denied += replay_info["denied"]
        ticks += 1
        reward_total += reward
    summary = env.summary()
    return dict(summary, denied=denied, grants=grants, ticks=ticks, message_bits=sent,
                replay_cost=env.replay.st["cost"], reward=reward_total)


def run():
    cfg, _ = cells.config()
    if len(ZONES) != 4:
        raise ValueError("Expected the four existing honeypot zones")
    episodes = []
    split_info = {}
    for f, fold_id in enumerate(FOLDS):
        fold = cells.fold_by_id(fold_id)
        runs = sorted(cells.P.runs(fold, "val"), key=lambda r: r["id"])
        split_info[fold_id] = [r["id"] for r in runs]
        seed = DRAW_SEED + f
        specs = {r["id"]: cells.R.specs([r], seed + 100 * (i + 1), REPEATS, cfg)
                 for i, r in enumerate(runs)}
        for a, b in combinations(split_info[fold_id], 2):
            for repeat in range(REPEATS):
                pair = (specs[a][repeat], specs[b][repeat])
                for source, destination in permutations(ZONES, 2):
                    for incident, service in product((False, True), repeat=2):
                        case = LinkCase(0, source, destination, incident, service)
                        results = {mode: run_case(cfg, pair, case, mode) for mode in MODES}
                        reference = results["independent_local"]
                        for result in results.values():
                            if any(result[k] != reference[k] for k in
                                   ("streams", "replay_cost", "ticks", "denied", "grants", "cases_resolved")):
                                raise ValueError("A vote policy unexpectedly changed the matched replay or K usage")
                        episodes.append(dict(fold=fold_id, run_a=a, run_b=b, repeat=repeat,
                                             source=source, destination=destination, incident=incident,
                                             service_in_use=service, rules=results))
        print(f"{fold_id}: {len(episodes)} total matched cases", flush=True)
    return dict(zones=ZONES, k=1, repeats=REPEATS, folds=split_info, draw_seed=DRAW_SEED,
                penalties={"missed": 2, "outage": 3}, episodes=episodes)


def summarize(episodes, mode):
    results = [row["rules"][mode] for row in episodes]
    counters = Counter()
    for result in results:
        counters.update(result["mission"])
    streams = [stream for row in results for stream in row["streams"]]
    eligible = [s for s in streams if s["p1"]]
    counters.update(resolved=sum(r["cases_resolved"] for r in results),
                    unresolved=sum(r["cases_unresolved"] for r in results),
                    bits=sum(r["message_bits"] for r in results),
                    grants=sum(r["grants"] for r in results), denials=sum(r["denied"] for r in results))
    return counters, sum(s["dwell"] for s in streams) / len(streams), (
        sum(s["protected"] for s in eligible) / len(eligible) if eligible else None)


def markdown(bundle):
    episodes = bundle["episodes"]
    lines = ["# Matched mission coordination audit", "",
             "S2/S3 validation only. Both streams start at tick zero. All rules share the same local "
             "honeypot response rule and K=1. Synthetic link facts are balanced across their four "
             "combinations for every ordered zone pair. Counts reuse recorded traces.", "",
             "| Fold | Rule | Resolved | Unresolved | Contained / incidents | Service outages | Mission penalty | "
             "Bits sent | High grants | High denials | Replay E1 | Replay P1 |",
             "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for scope in (*FOLDS, "Overall"):
        rows = [r for r in episodes if scope in (r["fold"], "Overall")]
        for mode in MODES:
            m, e1, p1 = summarize(rows, mode)
            protection = f"{p1:.2%}" if p1 is not None else "N/A"
            lines.append(f"| {scope} | {mode} | {m['resolved']} | {m['unresolved']} | "
                         f"{m['contained']}/{m['incident']} | {m['outage']} | {m['penalty']:.0f} | "
                         f"{m['bits']} | {m['grants']} | {m['denials']} | {e1:.3f} | {protection} |")
    lines += ["", "Independent local votes use the source alert and destination service veto separately. "
              "The message rule sends both facts before voting. Source-only is a unilateral control. "
              "Synthetic containment and outage do not change recorded-stream E1 or P1.", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    result = run()
    paths.write_bytes(OUT / "RESULTS.json.gz", gzip.compress(
        json.dumps(paths._clean(result), allow_nan=False).encode("utf-8"), mtime=0))
    paths.write_bytes(OUT / "SUMMARY.md", markdown(result).encode("utf-8"))
    print(f"Verified {len(result['episodes'])} matched cases at K=1. Report: {OUT / 'SUMMARY.md'}")
