"""Inspect saved S6 defenders on fresh matched validation draws."""
import argparse
from collections import Counter
import gzip
import hashlib
import json

import numpy as np
import torch

import run_s6_independent as independent
from eemarl.envs.rules import ACTIONS, HIGH_TYPES
from eemarl.fusion.reliability import RecentError
from strict_observation import EncoderCache, LocalEpisodes, actor_logits
from strict_train import E

pilot, cost, checkpoint = independent.pilot, independent.cost, independent.checkpoint
ROOT = pilot.HERE / "s6_matched_replay_results"
DRAW_SEED, REPEATS = 980_000, 200
FOCUS = (0, 2, 3)
HIGH = {ACTIONS.index(action) for action in HIGH_TYPES}
FAILURES = ("already exposed", "no defender", "local budget denial", "ordinary", "low_network",
            "lure failed", "high failed")


def opportunity(info, exposed_before):
    """Use engine outcomes only after the two actors have made their decisions."""
    agent = E.ZONE_AGENT.get(info["zone"])
    proposed = info["proposed"][agent] if agent is not None else None
    executed = info["executed"][agent] if agent is not None else None
    denied = proposed in HIGH and proposed != executed
    if (proposed != executed and not denied) or info["denied"] < denied:
        raise ValueError("Unexpected downgrade in the original simulator")
    failure = None
    if not info["engaged"]:
        if exposed_before:
            failure = "already exposed"
        elif agent is None:
            failure = "no defender"
        elif denied:
            failure = "local budget denial"
        elif executed in HIGH:
            failure = "high failed"
        elif ACTIONS[executed].startswith("lure_"):
            failure = "lure failed"
        else:
            failure = ACTIONS[executed]
    return dict(tick=info["t"], zone=info["zone"], proposed=ACTIONS[proposed] if proposed is not None else None,
                executed=ACTIONS[executed] if executed is not None else None, denied_here=denied,
                denied_elsewhere=info["denied"] - int(denied), exposed_before=exposed_before,
                engaged=info["engaged"], objective=info["objective"], failure=failure,
                engagement_probability=info["rho"])


class ObservedEnv:
    """Record realized actions while delegating every transition to the simulator."""

    def __init__(self, env, intervention=None):
        self.env = env
        self.goals = []
        self.denied = 0
        self.high_requests = 0
        self.intervention = intervention
        self.prefix = hashlib.sha256()
        self.edit = None

    def __getattr__(self, name):
        return getattr(self.env, name)

    def step(self, actions):
        exposed_before = self.env.burned
        draw_prefix = self.prefix.hexdigest()
        proposals = actions.tolist()
        if self.intervention is not None and self.env.t == self.intervention["tick"]:
            target = self.intervention
            if (draw_prefix != target["prefix"] or proposals != target["proposals"]
                    or exposed_before != target["exposed_before"]):
                raise ValueError("Intervention did not reach the baseline decision state")
            actions = actions.copy()
            actions[E.ZONE_AGENT[target["zone"]]] = target["action"]
        reward, done, info = self.env.step(actions)
        self.prefix.update(bytes(info["proposed"] + info["executed"]))
        self.denied += info["denied"]
        self.high_requests += sum(action in HIGH for action in info["proposed"])
        if self.env.spec.p1 and info["goal_cmd"] and info["in_target"]:
            event = opportunity(info, exposed_before)
            event.update(prefix=draw_prefix, proposals=proposals)
            self.goals.append(event)
            if self.intervention is not None and info["t"] == self.intervention["tick"]:
                if info["zone"] != self.intervention["zone"]:
                    raise ValueError("Intervention changed the realized goal zone")
                self.edit = event
        return reward, done, info

    def trace(self, row):
        if sum(g["objective"] for g in self.goals) != int(row["p1"] > 0 and not row["protected"]):
            raise ValueError("Goal-loss counts differ from the simulator outcome")
        if self.denied != row["denied_requests"] or self.denied > self.high_requests:
            raise ValueError("Budget counts differ from the simulator outcome")
        if self.intervention is not None and self.edit is None:
            raise ValueError("Scheduled intervention was not applied at a goal opportunity")
        return dict(high_requests=self.high_requests, denied=self.denied, goals=self.goals, edit=self.edit)


@torch.no_grad()
def replay(actor, bank, recent, specs, cfg, rules, device, *, interventions=None, local_rule=None):
    if interventions is not None and local_rule is not None:
        raise ValueError("Use either scheduled interventions or a local rule")
    actor.eval()
    episodes = []
    for start in range(0, len(specs), 128):
        batch = specs[start:start + 128]
        vec = LocalEpisodes(bank, recent, cfg, rules, pilot.cells.MAX_STEPS, batch, strict_feedback=True)
        vec.envs = [ObservedEnv(env, (interventions or {}).get(start + i)) for i, env in enumerate(vec.envs)]
        active = np.arange(len(batch))
        results = [None] * len(batch)
        switches = np.zeros(len(batch), dtype=int)
        while len(active):
            logits = actor_logits(actor, vec.local[active], vec.hcur[active], vec.rcur[active], device)
            actions = logits.argmax(-1).cpu().numpy().reshape(-1, E.N_AGENTS)
            if local_rule is not None:
                proposed = local_rule(vec.local[active], actions)
                switches[active] += np.count_nonzero(proposed != actions, axis=1)
                actions = proposed
            _, done, finished = vec.step(actions, active)
            ended = done.astype(bool)
            for i, row in zip(active[ended], finished, strict=True):
                trace = vec.envs[i].trace(row)
                trace["local_switches"] = int(switches[i])
                results[i] = (row, trace)
            active = active[~ended]
        episodes.extend(results)
    return episodes


def sources():
    parent = pilot.paths.read_json(independent.ROOT / "RESULTS.json")
    cells = {(row["seed"], row["learner"]): row for row in parent["cells"]}
    if (parent["ippo"] != "independent" or parent["objective"] != cost.OBJECTIVE
            or len(parent["cells"]) != 10 or set(cells) != set(cost.cohort())):
        raise ValueError("Expected a completed five-seed independent IPPO comparison")
    archived = {row["seed"]: row for row in independent.mappo_records()}
    for seed in pilot.SEEDS:
        _, key = independent.identity(seed, parent["stack"], pilot.HP, pilot.STEPS, pilot.cells.REPEATS)
        dest = independent.folder(independent.ROOT, seed)
        ippo = independent.verify_cell(dest, key, seed, pilot.HP, pilot.STEPS)
        mappo = archived[seed]
        mappo_dir = pilot.cell_path(cost.RESULTS, cost.FOLD, seed, "MAPPO", cost.OBJECTIVE)
        for learner, identity, digest, curve, weights in (
            ("MAPPO", mappo["identity_sha256"], mappo["files"]["checkpoints.pt"],
             mappo["curve"], mappo_dir / "checkpoints.pt"),
            ("IPPO", key, ippo["weights_sha256"], ippo["curve"], dest / "checkpoints.pt"),
        ):
            row = cells[seed, learner]
            rescored = row["rescored_curve"]
            update = checkpoint.select(rescored)["cost_only"]
            if (row["parent_identity"] != identity or row["weights_sha256"] != digest
                    or [r["update"] for r in curve] != [r["update"] for r in rescored]
                    or update is None or update != row["selected"]["cost_only"]
                    or row["selection_metrics"]["cost_only"] != next(r for r in rescored if r["update"] == update)):
                raise ValueError(f"S6/s{seed}/{learner}: selected checkpoint provenance differs")
            yield seed, learner, update, weights, digest


def run_seed(seed, records, device, *, repeats=REPEATS, check_parity=False):
    cfg, rules = pilot.cells.config()
    traces = pilot.cells.P.runs(pilot.val_fold(cost.FOLD), "val")
    specs = pilot.cells.R.specs(traces, DRAW_SEED + seed, repeats, cfg)
    labels = [(trace["id"], k) for trace in traces for k in range(repeats)]
    if [spec.run_id for spec in specs] != [run for run, _ in labels]:
        raise ValueError("Fresh draw labels differ")
    model, encoder = pilot.load_encoder(cost.FOLD, seed, device)
    bank = EncoderCache(model, encoder["window"], device)
    results = {}
    for _, learner, update, weights, digest in records:
        if pilot.paths.sha_file(weights) != digest:
            raise ValueError(f"{weights}: checkpoint content changed")
        actor = (pilot.build_actor(pilot.arms.get(pilot.LEARNERS[learner]).fusion)
                 if learner == "MAPPO" else independent.Actors("gmu")).to(device)
        snapshots = torch.load(weights, map_location="cpu", weights_only=True)
        actor.load_state_dict(snapshots[update], strict=True)
        recent = RecentError.from_actor(actor if learner == "MAPPO" else actor[0])
        rows, telemetry = zip(*replay(actor, bank, recent, specs, cfg, rules, device), strict=True)
        if check_parity:
            reference = pilot.evaluate(actor, bank, recent, specs, cfg, pilot.cells.MAX_STEPS,
                                       rules, device, strict_feedback=True)
            if list(rows) != reference:
                raise ValueError(f"S6/s{seed}/{learner}: logging changed canonical evaluation")
        if [row["run"] for row in rows] != [run for run, _ in labels]:
            raise ValueError(f"S6/s{seed}/{learner}: episode order differs")
        episodes = [dict(row, trace=log, repeat=k)
                    for (_, k), row, log in zip(labels, rows, telemetry, strict=True)]
        results[learner] = dict(update=update, weights_sha256=digest, metrics=pilot.summarise(rows), episodes=episodes)
    return dict(seed=seed, learners=results)


def paired(result):
    learners = result["learners"]
    pairs = zip(learners["MAPPO"]["episodes"], learners["IPPO"]["episodes"], strict=True)
    counts = Counter()
    for a, b in pairs:
        if (a["run"], a["repeat"], a["p1"]) != (b["run"], b["repeat"], b["p1"]):
            raise ValueError("Paired episode identity or eligibility differs")
        if a["p1"]:
            counts[bool(a["protected"]), bool(b["protected"])] += 1
    return counts


def totals(episodes):
    goals = [event for row in episodes for event in row["trace"]["goals"]]
    return dict(requests=sum(row["trace"]["high_requests"] for row in episodes),
                denials=sum(row["trace"]["denied"] for row in episodes),
                local_denials=sum(g["denied_here"] for g in goals),
                denied_engaged=sum(g["denied_here"] and g["engaged"] for g in goals),
                failure=Counter(g["failure"] for g in goals if g["failure"]),
                terminal=Counter(g["failure"] for g in goals if g["objective"]),
                responses=Counter((g["proposed"] or "none", g["executed"] or "none",
                                   g["exposed_before"], g["engaged"]) for g in goals))


def report(results):
    lines = ["# S6 matched defender replay", "",
             f"Saved cost-only policies, {REPEATS} fresh draws per S6 validation trace and seed. "
             "The previous checkpoint selection is fixed.", "",
             "| Seed | Learner | Update | E1 | P1 | Depth | Cost | High requests denied / total | "
             "Goal-zone denials | Engaged despite denial |",
             "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    diagnostics = {}
    for result in results:
        seed = result["seed"]
        for learner, run in result["learners"].items():
            m = run["metrics"]
            t = diagnostics[seed, learner] = totals(run["episodes"])
            protection = "N/A" if m["P1"] is None else f"{m['P1']:.2%}"
            lines.append(f"| {seed} | {learner} | {run['update']} | {m['E1']:.3f} | {protection} | "
                         f"{m['depth']:.3f} | {m['cost']:.3f} | {t['denials']}/{t['requests']} | "
                         f"{t['local_denials']} | {t['denied_engaged']} |")
    lines.extend(["", "| Seed | Both protected | MAPPO only | Independent IPPO only | Both lost |",
                  "| ---: | ---: | ---: | ---: | ---: |"])
    for result in results:
        counts = paired(result)
        values = " | ".join(str(counts[k]) for k in ((True, True), (True, False), (False, True), (False, False)))
        lines.append(f"| {result['seed']} | {values} |")
    lines.extend(["", "## Terminal failures when only the other learner protected", "",
                  "| Seed | Learner that lost | " + " | ".join(FAILURES) + " |",
                  "| ---: | --- | " + " | ".join(["---:"] * len(FAILURES)) + " |"])
    for result in results:
        seed = result["seed"]
        if seed not in FOCUS:
            continue
        for learner, peer in (("MAPPO", "IPPO"), ("IPPO", "MAPPO")):
            lost, protected = (result["learners"][name]["episodes"] for name in (learner, peer))
            discordant = [a for a, b in zip(lost, protected, strict=True)
                          if a["p1"] and not a["protected"] and b["protected"]]
            counts = totals(discordant)["terminal"]
            values = " | ".join(str(counts[name]) for name in FAILURES)
            lines.append(f"| {seed} | {learner} | {values} |")
    for title, key in (("All goal progress steps", "failure"), ("Steps where the objective was reached", "terminal")):
        lines.extend(["", f"## {title}", "", "| Seed | Learner | " + " | ".join(FAILURES) + " |",
                      "| ---: | --- | " + " | ".join(["---:"] * len(FAILURES)) + " |"])
        for (seed, learner), summary in diagnostics.items():
            counts = " | ".join(str(summary[key][name]) for name in FAILURES)
            lines.append(f"| {seed} | {learner} | {counts} |")
    lines.extend(["", "## Goal responses in seeds 0, 2, and 3", "",
                  "| Seed | Learner | Proposed | Executed | Already exposed | Opportunities | Engaged |",
                  "| ---: | --- | --- | --- | --- | ---: | ---: |"])
    for (seed, learner), summary in diagnostics.items():
        if seed in FOCUS:
            response = summary["responses"]
            for p, e, exposed in sorted({key[:3] for key in response}):
                engaged = response[p, e, exposed, True]
                lines.append(f"| {seed} | {learner} | {p} | {e} | {exposed} | "
                             f"{engaged + response[p, e, exposed, False]} | {engaged} |")
    lines.extend(["", "IPPO denotes independent IPPO. Goal counts use eligible commands that ran in the target "
                  "zone after simulator redirection. Failure categories prioritize prior exposure, then no defender, "
                  "then local denial, then the executed response. The comparison describes observed decisions. "
                  "It does not test alternative actions. Paired episodes share draws but trajectories can diverge. "
                  "Fresh draws reuse the same validation traces.", ""])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("selftest", "smoke", "run"))
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    args = parser.parse_args()
    if args.stage == "selftest":
        import unittest
        import test_s6_matched_replay

        suite = unittest.defaultTestLoader.loadTestsFromModule(test_s6_matched_replay)
        return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1
    pilot.devices.configure(args.device, pilot.THREADS)
    pilot.devices.preflight(args.device)
    records = list(sources())
    if args.stage == "smoke":
        paired(run_seed(0, [r for r in records if r[0] == 0], args.device, repeats=4, check_parity=True))
        print("Replay smoke passed: verified sources and exact untraced parity for both learners.", flush=True)
        return 0
    with pilot.workers.single_writer(ROOT / "run.lock"):
        results = []
        for seed in pilot.SEEDS:
            result = run_seed(seed, [r for r in records if r[0] == seed], args.device)
            counts = paired(result)
            results.append(result)
            print(f"S6 seed {seed} done ({len(results)}/5), {sum(counts.values())} eligible pairs", flush=True)
        bundle = dict(fold=cost.FOLD, stack=pilot.stack_of(args.device), repeats=REPEATS, draw_seed=DRAW_SEED,
                      focus=FOCUS, checkpoint_rule="cost_only", seeds=results)
        pilot.paths.write_bytes(ROOT / "RESULTS.json.gz", gzip.compress(
            json.dumps(pilot.paths._clean(bundle), allow_nan=False).encode("utf-8"), mtime=0))
        pilot.paths.write_bytes(ROOT / "SUMMARY.md", report(results).encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
