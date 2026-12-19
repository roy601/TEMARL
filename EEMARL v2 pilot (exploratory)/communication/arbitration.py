# -*- coding: utf-8 -*-
"""Stage 0 of COMMUNICATION_MAPPO_PLAN.md (EEMARL v2, exploratory): who gets the high slot, and how protection
was lost. Diagnosis only, no training. Nothing in concurrent/ or concurrent_training/ is edited.

  ArbitratedEnv   sim 0.2's ConcurrentEnv with ONLY `arbitrate` overridden. Rules:
                    normal         the simulator's own rotating zone-ID priority (super().arbitrate, unchanged)
                    goal_priority  privileged goal-priority heuristic (NOT an oracle and NOT an upper bound)
                    random         seeded uniform choice among the requesting zones (control)
                  The simulator's own `step` still receives the ORIGINAL proposals. So its counters, the adapter's
                  grant/denial feedback and the next observations follow the original request. Only the agents
                  that keep a high response change; the number of high responses is min(K, requests) under every
                  rule, and a losing request falls back to response 0, as in the simulator.
  DiagAdapter     concurrent_training's Adapter on an ArbitratedEnv, plus a compact trace of every command and tick
  diag_evaluate   evaluate.evaluate's greedy loop (same batching), with DiagAdapter; returns (rows, traces)
  classify        events at goal-threatening commands, lost-stream pathways, slot use, slot denial-associated
                  loss share (association only)

Goal-threatening command (the simulator's own progress rule in sim.py): the command's goal flag is true AND its
effective zone, after any pending redirect, is the stream's target. Goal progress grows exactly when such a
command is not engaged; DiagAdapter checks this on every command and stops with an error otherwise. Requesting or
getting a high response is not part of the definition.

Goal-priority ranking of the requesting zones (ties: the simulator's rotating order):
  1. a stream whose next command executes in that zone is goal-threatening (the best stream of the zone counts:
     same-zone streams count once);
  2. then that stream's goal progress;
  3. a zone whose streams are all non-threatening comes next; a request with no stream in the zone (for example a
     partner-only request) comes last.
Exposure is deliberately NOT used: a goal-threatening command of an already exposed stream still ranks first.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Callable, List, Optional, Sequence

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
CT = HERE.parent / "concurrent_training"
for _p in (str(HERE), str(CT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import common as C  # noqa: E402  (puts v.1 and the simulator on sys.path; the working folder becomes v.1)
import adapter as AD  # noqa: E402
import evaluate as EV  # noqa: E402
from eemarl.envs.rules import PRIMARY  # noqa: E402

S, E = C.S, C.E
A = E.N_AGENTS
HIGH = S.HIGH
RULES = ("normal", "goal_priority", "random")
RANDOM_SEED = 64_000_000
NO_STREAM = (-1, 0)                    # rank of a requesting zone without any stream


class ArbitratedEnv(S.ConcurrentEnv):
    def __init__(self, cfg, rules=S.PRIMARY_RULES, base_rules=PRIMARY, rule: str = "normal"):
        if rule not in RULES:
            raise ValueError(f"rule must be one of {RULES}")
        super().__init__(cfg, rules, base_rules)
        self.rule = rule
        self.random_key = None         # tuple of non-negative ints (DiagAdapter.reset); the random rule needs it
        self.last = None
        self.changed_decisions = 0

    def reset(self, specs, offsets):
        self.last = None
        self.changed_decisions = 0
        return super().reset(specs, offsets)

    @staticmethod
    def next_command(s):
        """(effective zone, goal-threatening) of the stream's next command, as step() will execute it."""
        t = s.t
        nz = s.pending if s.pending >= 0 else int(s.spec.positions[t])
        return nz, bool(s.spec.goal_cmd[t]) and nz == s.spec.target

    def zone_scores(self):
        """Agent -> (1, goal progress) if a stream's next command in its zone is goal-threatening, else (0, 0).
        The best stream of the zone counts. Agents whose zone has no stream are absent."""
        out = {}
        for s in self.active():
            nz, thr = self.next_command(s)
            ag = E.ZONE_AGENT.get(nz)
            if ag is None:
                continue
            sc = (1, int(s.progress)) if thr else (0, 0)
            if sc > out.get(ag, NO_STREAM):
                out[ag] = sc
        return out

    def arbitrate(self, proposed):
        base = super().arbitrate(proposed)
        acts = base
        if self.rule != "normal":
            acts = S.validated_actions(proposed)
            order = [(self.T + j) % A for j in range(A)]
            requests = [i for i in order if int(acts[i]) in HIGH]
            k = self.crules.k
            if len(requests) > k:
                if self.rule == "goal_priority":
                    sc = self.zone_scores()
                    ranked = sorted(requests, key=lambda i: (-sc.get(i, NO_STREAM)[0], -sc.get(i, NO_STREAM)[1],
                                                             order.index(i)))
                    winners = set(ranked[:k])
                else:
                    if self.random_key is None:
                        raise RuntimeError("the random rule needs random_key (DiagAdapter.reset sets it)")
                    rng = np.random.default_rng([RANDOM_SEED, *self.random_key, int(self.T)])
                    winners = {int(x) for x in rng.choice(np.array(sorted(requests)), size=k, replace=False)}
                for i in requests:
                    if i not in winners:
                        acts[i] = 0
        self.changed_decisions += int(not np.array_equal(acts, base))
        self.last = {"T": int(self.T), "base": [int(x) for x in base], "acts": [int(x) for x in acts]}
        return acts


# ── trace ────────────────────────────────────────────────────────────────────────────────────────────────

CMD_COLUMNS = ("slot", "T", "t", "nz", "ag", "threat", "req", "granted", "prop", "d", "engaged", "exposed",
               "burned_before", "progress_before", "progress_after", "followed", "wired", "capacity_block",
               "dead_end", "chain", "objective", "done")
COL = {c: i for i, c in enumerate(CMD_COLUMNS)}
TICK_COLUMNS = ("T", "proposed", "base", "executed", "changed", "use")
USE = ("threat", "command", "exposed_stream", "partner_only", "no_command")


def random_key(cell_seed: int, bundle_key: dict):
    """Independent of batch size, bundle order and worker: the cell seed + a hash of the full bundle key."""
    raw = hashlib.sha256(json.dumps(bundle_key, sort_keys=True).encode("utf-8")).digest()
    return (int(cell_seed),) + tuple(int.from_bytes(raw[i:i + 4], "little") for i in range(0, 16, 4))


class DiagAdapter(AD.Adapter):
    def __init__(self, cfg, crules=S.PRIMARY_RULES, recent_fn=None, base_rules=PRIMARY, rule: str = "normal",
                 cell_seed: int = 0, max_steps: int = C.MAX_STEPS):
        super().__init__(cfg, crules, recent_fn, base_rules, max_steps)
        self.env = ArbitratedEnv(cfg, crules, base_rules, rule)
        self.rule, self.cell_seed = rule, int(cell_seed)
        self.cmds, self.ticks = [], []

    def reset(self, bundle, tables=None, borrowed=None):
        self.env.random_key = random_key(self.cell_seed, bundle.key)
        self.cmds, self.ticks = [], []
        return super().reset(bundle, tables, borrowed)

    def step(self, actions):
        env = self.env
        if self.done:
            raise RuntimeError("step() on a finished bundle; call reset()")
        T = int(env.T)
        slot = {s.key: k for k, s in enumerate(env.streams)}
        pre = {}
        for s in env.active():
            nz, thr = env.next_command(s)
            pre[s.key] = (s.t, nz, thr, bool(s.burned), int(s.progress), s.st["capacity_blocks"], s.st["dead_ends"])
        r, done, info, n_cmd = super().step(actions)
        prop, exe = [int(x) for x in info["proposed"]], [int(x) for x in info["executed"]]
        if env.last is None or env.last["T"] != T or env.last["acts"] != exe:
            raise RuntimeError("the arbitration record does not match the executed responses")
        recs = info["streams"]
        if set(pre) != {x["s"] for x in recs}:
            raise RuntimeError("the active streams changed inside the tick")
        streams = {s.key: s for s in env.streams}
        for x in recs:
            key = x["s"]
            s = streams[key]
            t, nz, thr, burned, prog, cb, de = pre[key]
            if x["t"] != t or x["nz"] != nz:
                raise RuntimeError(f"{key}: expected zone {nz} at command {t}, the simulator executed zone "
                                   f"{x['nz']} at command {x['t']}")
            if s.progress - prog != int(thr and not x["engaged"]):
                raise RuntimeError(f"{key}: goal progress disagrees with the goal-threatening definition at "
                                   f"command {t}")
            ag = -1 if x["ag"] is None else int(x["ag"])
            self.cmds.append([slot[key], T, t, nz, ag, int(thr),
                              int(ag >= 0 and prop[ag] in HIGH), int(ag >= 0 and exe[ag] in HIGH),
                              prop[ag] if ag >= 0 else -1, int(x["d"]), int(x["engaged"]), int(x["exposed"]),
                              int(burned), prog, int(s.progress), int(x["followed"]), int(x["wired"]),
                              s.st["capacity_blocks"] - cb, s.st["dead_ends"] - de, int(x["chain"]),
                              int(s.objective), int(s.done)])
        use = []
        for i, z in enumerate(E.AGENT_ZONE):
            if exe[i] not in HIGH:
                use.append(-1)
                continue
            here = [x for x in recs if x["nz"] == z]
            if any(pre[x["s"]][2] for x in here):
                use.append(0)                            # a goal-threatening command in the zone
            elif any(not pre[x["s"]][3] for x in here):
                use.append(1)                            # a command of an unexposed stream, not goal-threatening
            elif here:
                use.append(2)                            # only commands of already exposed streams
            elif any(x["wired"] == z for x in recs):
                use.append(3)                            # no command; the zone took a partner handoff
            else:
                use.append(4)                            # no command and no handoff
        self.ticks.append([T, prop, env.last["base"], exe, int(env.last["base"] != exe), use])
        return r, done, info, n_cmd

    def trace(self) -> dict:
        if not self.done:
            raise RuntimeError("trace() of an unfinished bundle")
        return {"key": dict(self.bundle.key), "rule": self.rule, "goal_steps": int(self.cfg.goal_steps),
                "streams": [{"slot": k, "run": s.key, "p1": int(bool(s.spec.p1)), "objective": int(s.objective),
                             "progress": int(s.progress), "horizon": int(s.spec.horizon)}
                            for k, s in enumerate(self.env.streams)],
                "changed_decisions": int(self.env.changed_decisions), "cmds": self.cmds, "ticks": self.ticks}


@torch.no_grad()
def diag_evaluate(actor, bundles: Sequence, bank, cfg, crules=S.PRIMARY_RULES, device="cpu",
                  policy: Optional[Callable] = None, setting: Optional[str] = None, batch: int = EV.BATCH,
                  base_rules=PRIMARY, rule: str = "normal", cell_seed: int = 0):
    """evaluate.evaluate with DiagAdapter (same greedy argmax, same batches of 128 bundles). Returns
    (rows, traces) in bundle order. Under the normal rule the rows equal evaluate.evaluate's (tested)."""
    if (actor is None) == (policy is None):
        raise ValueError("give exactly one of actor or policy")
    recent_fn = None
    if actor is not None:
        actor.eval()
        if actor.needs_recent:
            from eemarl.fusion.reliability import RecentError
            recent_fn = RecentError.from_actor(actor)
    rows, traces = [], []
    for start in range(0, len(bundles), batch):
        chunk = bundles[start:start + batch]
        envs = []
        for b in chunk:
            e = DiagAdapter(cfg, crules, recent_fn, base_rules, rule=rule, cell_seed=cell_seed)
            tables = [bank.table(sp) for sp in b.specs] if bank is not None else None
            e.reset(b, tables, [False] * len(b.specs))
            envs.append(e)
        live = [i for i, e in enumerate(envs) if not e.done]
        while live:
            if actor is not None:
                L, H, Mk, Sg, R = EV.actor_tensors([envs[i] for i in live], device)
                acts = actor(L, H, Mk, Sg, recent=R).argmax(-1).cpu().numpy().reshape(len(live), A)
            else:
                acts = [policy(envs[i]) for i in live]
            for j, i in enumerate(live):
                envs[i].step(np.asarray(acts[j], np.int64))
            live = [i for i in live if not envs[i].done]
        extra = {"setting": setting} if setting is not None else None
        rows += [e.row(extra) for e in envs]
        traces += [e.trace() for e in envs]
    return rows, traces


# ── classification (association only) ───────────────────────────────────────────────────────────────────

EVENTS = ("D_fail", "D_success", "N_fail", "N_success", "G_fail", "G_success", "X", "U")
PATHWAYS = ("D_fail", "N_fail", "G_fail", "X", "U", "multiple")
COUNTS = ("bundles", "streams", "eligible", "lost", "lost_with_D_fail", "eligible_with_threat",
          "partner_event_streams", "partner_failure_streams", "lost_partner_event", "lost_partner_failure",
          "ticks", "high_requests", "denials", "executed_high", "changed_decisions", "bundles_with_changes")


def command_class(c) -> str:
    """Class of a goal-threatening command record (a CMD_COLUMNS list).
    U: no agent defends the zone. X: the stream was exposed before this command. Otherwise by the defending
    zone's request: G granted high, D requested high and was denied, N did not request high; then _success if the
    command was engaged, _fail if not (a _fail command adds goal progress)."""
    if c[COL["ag"]] < 0:
        return "U"
    if c[COL["burned_before"]]:
        return "X"
    kind = "G" if c[COL["granted"]] else ("D" if c[COL["req"]] else "N")
    return kind + ("_success" if c[COL["engaged"]] else "_fail")


def classify(traces: Sequence[dict]) -> dict:
    """Counts over eligible streams (P1's denominator) and over all ticks (slot use). Overlapping event counts are
    the main diagnosis; a lost stream's pathway is the class of the commands that added its goal progress
    ('multiple' if they differ). slot_denial_associated_loss_share = lost eligible streams with at least one
    D_fail command / lost eligible streams (None when no eligible stream was lost)."""
    n = {k: 0 for k in COUNTS}
    ev = {k: 0 for k in EVENTS}
    path = {k: 0 for k in PATHWAYS}
    use = {k: 0 for k in USE}
    for tr in traces:
        n["bundles"] += 1
        gs = int(tr["goal_steps"])
        by_slot = defaultdict(list)
        for c in tr["cmds"]:
            by_slot[c[COL["slot"]]].append(c)
        for st in tr["streams"]:
            cmds = by_slot[st["slot"]]
            n["streams"] += 1
            added = sum(c[COL["progress_after"]] - c[COL["progress_before"]] for c in cmds)
            if added != st["progress"] or bool(st["objective"]) != (st["progress"] >= gs):
                raise ValueError(f"{st['run']}: trace progress disagrees with the stream record")
            if not st["p1"]:
                continue
            n["eligible"] += 1
            lost = bool(st["objective"])
            n["lost"] += int(lost)
            p_event = any(c[COL["wired"]] >= 0 or c[COL["followed"]] or c[COL["chain"]] for c in cmds)
            p_fail = any(c[COL["capacity_block"]] or c[COL["dead_end"]] for c in cmds)
            n["partner_event_streams"] += int(p_event)
            n["partner_failure_streams"] += int(p_fail)
            threat = [c for c in cmds if c[COL["threat"]]]
            n["eligible_with_threat"] += int(bool(threat))
            for c in threat:
                ev[command_class(c)] += 1
            if lost:
                n["lost_partner_event"] += int(p_event)
                n["lost_partner_failure"] += int(p_fail)
                pcls = {command_class(c) for c in threat if c[COL["progress_after"]] > c[COL["progress_before"]]}
                if not pcls:
                    raise ValueError(f"{st['run']}: lost without a goal-progress command")
                path[pcls.pop() if len(pcls) == 1 else "multiple"] += 1
                n["lost_with_D_fail"] += int(any(command_class(c) == "D_fail" for c in threat))
        n["changed_decisions"] += int(tr["changed_decisions"])
        n["bundles_with_changes"] += int(tr["changed_decisions"] > 0)
        for T, prop, base, exe, changed, u in tr["ticks"]:
            n["ticks"] += 1
            n["high_requests"] += sum(p in HIGH for p in prop)
            n["denials"] += sum(p in HIGH and x not in HIGH for p, x in zip(prop, exe))
            n["executed_high"] += sum(x in HIGH for x in exe)
            for code in u:
                if code >= 0:
                    use[USE[code]] += 1
    share = (n["lost_with_D_fail"] / n["lost"]) if n["lost"] else None
    return {"counts": n, "events": ev, "lost_pathways": path, "slot_use": use,
            "slot_denial_associated_loss_share": share}


def paired(normal_rows: Sequence[dict], rule_rows: Sequence[dict]) -> dict:
    """Same bundles under two rules: eligible streams protected under one rule and lost under the other."""
    if len(normal_rows) != len(rule_rows):
        raise ValueError("paired rows must cover the same bundles")
    out = {"eligible": 0, "lost_under_normal_protected_under_rule": 0, "protected_under_normal_lost_under_rule": 0}
    for a, b in zip(normal_rows, rule_rows):
        if any(a[k] != b[k] for k in ("fold", "run_a", "run_b", "offset_a", "offset_b", "schedule", "repeat",
                                       "draw_seed")):
            raise ValueError("paired rows are not the same bundles")
        for sa, sb in zip(a["streams"], b["streams"]):
            if sa["p1"] > 0:
                out["eligible"] += 1
                out["lost_under_normal_protected_under_rule"] += int(sa["protected"] == 0 and sb["protected"] == 1)
                out["protected_under_normal_lost_under_rule"] += int(sa["protected"] == 1 and sb["protected"] == 0)
    return out
