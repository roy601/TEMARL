# Derived from concurrent/sim.py 0.2. Only partner eligibility adds LINKS;
# preparation, messages and mission-service costs are in environment.py.
"""Concurrent replay simulator, engineering version 0.2 (EEMARL v2 pilot, exploratory, 2026-12-18).

Two (or more) DISTINCT recorded attacks are replayed at the same time against the same four zone agents.
No learned policy is used here; this file only defines the world. Nothing in EEMARL v.1 is changed: the
per-command rules (engagement, exposure, lures, dead ends, chains, goal progress, costs, response scores) are
copied line by line from eemarl/envs/env.py and checked against it in test_sim.py (one stream, K=2, dead-end
0.4 must give exactly the v.1 episode outcomes). Response effects, engagement probabilities and the overlap of
two recorded attacks in time are SIMULATED: the attacks were recorded separately, and the schedules that overlap
them are synthetic.

Time
  - A tick is one decision of the four agents. Each active stream executes exactly one recorded command per
    tick, from its start tick (offset) on. No command waits, so there is no command queue.
  - A stream ends like a v.1 episode: when its goal is completed (objective) or after its last command.
  - The episode ends when every stream has ended. Ticks in which no stream is active are skipped.

Rule 1, same zone. Each zone executes ONE response per tick. If two streams are in the same zone, that response
  applies to both commands. Each command's engagement, exposure and dead-end draws use its own stream's
  pre-drawn uniforms, so they are evaluated separately.
Rule 2, shared high slots. At most K zones execute a high response (high_environment, high_persona) in a tick.
  High requests are served in rotating zone-ID priority, (t + j) mod 4 as in v.1's arbitrate. A request beyond
  K falls back to ordinary (v.1's fallback). A slot lasts one tick (1-tick hold): it is free again next tick.
Rule 3, lure partners. A successful lure (engaged lure response) can hand the attacker's NEXT command to a
  partner: another zone that executes a high response in the same tick (it cannot be luring, since a zone has
  one response). Each partner zone takes at most `partner_capacity` handoffs per tick (default 1).
  A lure NEEDS a handoff only if (a) its own command did not expose the deception and (b) the stream has a next
  command. Only such lures reserve partner capacity. They are served in rotating zone-ID priority, then rotating
  stream priority (sorted run IDs rotated by the tick); the stream's U_WIRE uniform picks among open partners,
  as in v.1.
  - handoff reserved: the next command of that stream is redirected to the partner zone.
  - no partner zone at all: dead end, with the dead-end exposure draw (probability `dead_end_exposure`;
    primary 0, v.1 0.4).
  - partner zones exist but all are full: capacity block, also a dead end with the same draw.
  Lures that need no handoff (exposed, or on the stream's last command) never reserve or block capacity:
  - with a partner zone executing high, nothing further happens (v.1 wires them and the wire is never used);
  - without any partner zone, they are a dead end with the dead-end draw, exactly as in v.1.
  This is the 0.2 correction: in 0.1 a lure on the LAST command reserved capacity and could block another
  stream's real handoff. One-stream outcomes are unchanged (the reservation had no effect there).
  Counted separately: lure engagements, terminal lures, exposed lures, handoffs reserved, redirects (the next
  command was executed in the partner zone), redirected commands engaged, chains (that engagement used a high
  response; v.1's chain bonus), dead ends, capacity blocks.
Rule 4, protection (P1). Per eligible stream (spec.p1, as in v.1): protected only if the stream ENDED without
  completing its goal. A stream that did not end is never counted as protected (reported as incomplete; with
  one command per tick this cannot happen, and it is asserted).

Exposure (`burned`), goal progress, depth set and chain state are per stream: each stream is a different
attacker.

Per-tick cost is the cost of the four executed responses, charged once per tick (shared, as in v.1).
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import List, Sequence

import numpy as np

V1 = Path(__file__).resolve().parents[2] / "EEMARL v.1"
if str(V1) not in sys.path:
    sys.path.insert(0, str(V1))

from eemarl.envs.env import E, EEMARLEnv, action_costs, validated_actions  # noqa: E402
from eemarl.envs.rules import PRIMARY  # noqa: E402

VERSION = "CAGE-inspired CAM-LDS network replay 0.1"
# Allowed decoy handoff links between four fixed zone agents. Native recorded
# routes remain unchanged (multi-hop enterprise routing is abstracted).
LINKS = frozenset({(0,1),(1,0),(1,2),(2,1),(1,3),(3,1),(2,3),(3,2)})
HIGH = frozenset((2, 5))
LURES = frozenset((3, 4))


@dataclass(frozen=True)
class ConcurrentRules:
    k: int = 1                        # zones that may execute a high response in one tick
    dead_end_exposure: float = 0.0    # extra exposure risk of a lure without a partner (v.1: 0.4)
    partner_capacity: int = 1         # handoffs one partner zone can take per tick
    name: str = "primary: K=1, 1-tick hold, dead-end 0, partner capacity 1"

    def __post_init__(self):
        if not isinstance(self.k, int) or isinstance(self.k, bool) or not 0 <= self.k <= E.N_AGENTS:
            raise ValueError("k must be an integer in [0, 4]")
        if not isinstance(self.partner_capacity, int) or isinstance(self.partner_capacity, bool) \
                or self.partner_capacity < 1:
            raise ValueError("partner_capacity must be a positive integer")
        if not (isinstance(self.dead_end_exposure, (int, float)) and 0.0 <= float(self.dead_end_exposure) <= 1.0):
            raise ValueError("dead_end_exposure must be a probability")

    def to_dict(self):
        return {"k": self.k, "dead_end_exposure": self.dead_end_exposure,
                "partner_capacity": self.partner_capacity, "hold_ticks": 1, "name": self.name}


PRIMARY_RULES = ConcurrentRules()
SETTINGS = {
    "primary_K1_dead0": PRIMARY_RULES,
    "K2_dead0": ConcurrentRules(k=2, name="sensitivity: K=2"),
    "K1_dead0.4": ConcurrentRules(dead_end_exposure=0.4, name="sensitivity: dead-end 0.4"),
    "K2_dead0.4": ConcurrentRules(k=2, dead_end_exposure=0.4, name="sensitivity: K=2 and dead-end 0.4 (v.1 values)"),
}


@dataclass
class Stream:
    spec: object
    offset: int
    t: int = 0                        # index of the next command
    zone: int = -1
    pending: int = -1
    burned: bool = False
    progress: int = 0
    objective: bool = False
    done: bool = False
    dwell: int = 0
    chain_open: bool = False
    last_labels: tuple = None         # the command executed last (None before the first)
    depth_set: set = field(default_factory=set)
    st: dict = field(default_factory=dict)

    def __post_init__(self):
        self.zone = self.spec.entry
        self.st = {"lure_engagements": 0, "terminal_lures": 0, "exposed_lures": 0, "handoffs_reserved": 0,
                   "dead_ends": 0, "capacity_blocks": 0, "dead_end_exposures": 0, "redirects": 0,
                   "redirects_engaged": 0, "lure_chains": 0,
                   "undefended_commands": 0, "exposed_at": -1, "objective_at": -1, "same_zone_commands": 0,
                   "reward": 0.0}

    @property
    def key(self):
        return self.spec.run_id

    def stats(self):
        return {"run": self.spec.run_id, "scenario": self.spec.scenario, "offset": self.offset,
                "dwell": float(self.dwell), "depth": float(len(self.depth_set)),
                "protected": float(self.done and not self.objective), "p1": float(self.spec.p1),
                "completed": float(self.done), "exposed": float(self.burned), "length": float(self.t),
                "horizon": float(self.spec.horizon), **{k: float(v) for k, v in self.st.items()}}


class ConcurrentEnv:
    def __init__(self, cfg, rules: ConcurrentRules = PRIMARY_RULES, base_rules=PRIMARY):
        if not isinstance(rules, ConcurrentRules):
            raise TypeError("rules must be ConcurrentRules")
        if base_rules.capacity != "hard" or not base_rules.lure_redirect:
            raise ValueError("the concurrent simulator implements the hard budget with lure redirects only")
        self.cfg = cfg
        self.crules = rules
        self.rules = replace(base_rules, dead_end_exposure=rules.dead_end_exposure)
        self._v1 = EEMARLEnv(cfg, 64, self.rules)          # response scores only
        self.costs = action_costs(self.rules)
        self.done = True

    def score(self, labels, action):
        return self._v1.response_score(labels, action)

    # ── episode ──────────────────────────────────────────────────────────────────────────────────────
    def reset(self, specs: Sequence, offsets: Sequence[int]):
        if len(specs) != len(offsets) or not specs:
            raise ValueError("one offset per stream")
        if any(not isinstance(o, (int, np.integer)) or isinstance(o, bool) or o < 0 for o in offsets) \
                or min(offsets) != 0:
            raise ValueError("offsets must be non-negative integers with the smallest 0")
        if len({s.run_id for s in specs}) != len(specs):
            raise ValueError("streams must be distinct recorded attacks")
        for sp in specs:
            if sp.horizon < 1 or len(sp.positions) != sp.horizon or len(sp.goal_cmd) != sp.horizon \
                    or sp.u.shape != (E.N_U, sp.horizon):
                raise ValueError(f"{sp.run_id}: inconsistent episode spec")
            if (np.asarray(sp.positions) < 0).any():
                raise ValueError(f"{sp.run_id}: a command has no recorded position")
        self.streams: List[Stream] = [Stream(sp, int(o)) for sp, o in zip(specs, offsets)]
        self.T = 0
        self.done = False
        self.st = {"ticks": 0, "cost": 0.0, "high_requests": 0, "denied_requests": 0, "budget_binding_ticks": 0,
                   "same_zone_ticks": 0, "multi_stream_ticks": 0, "reward": 0.0, "high_executed": 0}
        self._skip_idle()
        return self

    def active(self):
        return [s for s in self.streams if s.offset <= self.T and not s.done]

    def _skip_idle(self):
        if not self.active():
            waiting = [s.offset for s in self.streams if not s.done and s.offset > self.T]
            if waiting:
                self.T = min(waiting)
            else:
                self.done = True

    def _stream_order(self, streams):
        keys = sorted(s.key for s in self.streams)
        rot = {k: (i - self.T) % len(keys) for i, k in enumerate(keys)}
        return sorted(streams, key=lambda s: rot[s.key])

    # ── what agents may see (past only, like v.1's local observation + shared history) ───────────────
    def view(self):
        """Per agent: streams seen in its zone after the last tick (with the command executed last, None before
        the first command) and streams wired to it (redirect announced). No current or future command."""
        out = [{"seen": [], "wired": []} for _ in range(E.N_AGENTS)]
        for s in self._stream_order(self.active()):
            if s.pending >= 0:
                ag = E.ZONE_AGENT.get(s.pending)
                if ag is not None:
                    out[ag]["wired"].append((s.key, s.last_labels))
            else:
                ag = E.ZONE_AGENT.get(s.zone)
                if ag is not None:
                    out[ag]["seen"].append((s.key, s.last_labels))
        return {"tick": self.T, "k": self.crules.k, "partner_capacity": self.crules.partner_capacity,
                "agents": out}

    # ── rules ────────────────────────────────────────────────────────────────────────────────────────
    def arbitrate(self, proposed):
        """Rule 2: at most K high responses; rotating zone-ID priority; denied -> ordinary."""
        acts = validated_actions(proposed)
        order = [(self.T + j) % E.N_AGENTS for j in range(E.N_AGENTS)]
        requests = [i for i in order if int(acts[i]) in HIGH]
        for i in requests[self.crules.k:]:
            acts[i] = 0
        return acts

    def step(self, actions):
        if self.done:
            raise RuntimeError("step() on a finished episode; call reset()")
        cfg, R = self.cfg, self.rules
        proposed = validated_actions(actions)
        acts = self.arbitrate(proposed)
        denied = int(np.count_nonzero(proposed != acts))
        self.st["high_requests"] += sum(int(a) in HIGH for a in proposed)
        self.st["denied_requests"] += denied
        self.st["budget_binding_ticks"] += int(denied > 0)
        self.st["high_executed"] += sum(int(a) in HIGH for a in acts)
        act = self.active()
        self.st["ticks"] += 1
        self.st["multi_stream_ticks"] += int(len(act) >= 2)

        # zones and engagement draws (Rule 1: one response per zone, own uniforms per command)
        recs = []
        for s in act:
            t = s.t
            labels = s.spec.commands[t]
            u = s.spec.u[:, t]
            followed = s.pending >= 0
            if followed:
                nz = s.pending
            else:
                nz = int(s.spec.positions[t])
                if nz < 0:
                    raise RuntimeError(f"{s.key}: no recorded position for step {t}")
            s.pending = -1
            s.zone = nz
            ag = E.ZONE_AGENT.get(nz)
            d = int(acts[ag]) if ag is not None else E.NULL
            if ag is None:
                s.st["undefended_commands"] += 1
            engaged = exposed = False
            rho = 0.0
            if ag is not None and not s.burned:
                rho = cfg.efficacy * self.score(labels, d)
                if u[E.U_ENGAGE] < rho:
                    engaged = True
                    if u[E.U_BURN] < cfg.beta * (1.0 - rho):
                        exposed = True
            recs.append({"s": s, "t": t, "labels": labels, "u": u, "followed": followed, "nz": nz, "ag": ag,
                         "d": d, "engaged": engaged, "exposed": exposed, "wired": -1})
        zones = [r["nz"] for r in recs if r["ag"] is not None]
        same = {z for z in zones if zones.count(z) >= 2}
        self.st["same_zone_ticks"] += int(bool(same))
        for r in recs:
            r["s"].st["same_zone_commands"] += int(r["nz"] in same)

        # Rule 3: partners for engaged lures, rotating zone priority then rotating stream priority
        used = {}
        order = self._stream_order([r["s"] for r in recs])
        rank = {s.key: i for i, s in enumerate(order)}
        for r in sorted(recs, key=lambda r: ((r["ag"] - self.T) % E.N_AGENTS if r["ag"] is not None else 9,
                                             rank[r["s"].key])):
            s, nz = r["s"], r["nz"]
            if not (r["engaged"] and r["d"] in LURES):
                continue
            s.st["lure_engagements"] += 1
            terminal = r["t"] + 1 >= s.spec.horizon          # no next command to redirect
            s.st["terminal_lures"] += int(terminal)
            s.st["exposed_lures"] += int(r["exposed"])
            partners = [z for z in E.AGENT_ZONE if z != nz and (r["ag"], E.ZONE_AGENT[z]) in LINKS
                        and int(acts[E.ZONE_AGENT[z]]) in HIGH]
            dead = False
            if terminal or r["exposed"]:                      # needs no handoff: never reserves or blocks
                dead = not partners
            else:
                open_p = [z for z in partners if used.get(z, 0) < self.crules.partner_capacity]
                if open_p:
                    w = open_p[min(int(r["u"][E.U_WIRE] * len(open_p)), len(open_p) - 1)]
                    r["wired"] = w
                    used[w] = used.get(w, 0) + 1
                    s.st["handoffs_reserved"] += 1
                else:
                    dead = True
                    s.st["capacity_blocks"] += int(bool(partners))
            if dead:
                s.st["dead_ends"] += 1
                if r["u"][E.U_DEAD] < R.dead_end_exposure:
                    r["exposed"] = True
                    r["wired"] = -1
                    s.st["dead_end_exposures"] += 1

        # per-stream update, as v.1's step
        tick_reward = 0.0
        for r in recs:
            s, t, nz, d, labels = r["s"], r["t"], r["nz"], r["d"], r["labels"]
            engaged, exposed, wired = r["engaged"], r["exposed"], r["wired"]
            if exposed:
                s.burned = True
                wired = -1
                s.st["exposed_at"] = t
            new_technique = engaged and bool(set(labels) - s.depth_set)
            chain = False
            if engaged:
                s.dwell += 1
                s.depth_set.update(labels)
                if r["followed"]:
                    s.st["redirects_engaged"] += 1
                if r["followed"] and s.chain_open and d in HIGH:
                    s.st["lure_chains"] += 1
                    chain = True
            elif nz == s.spec.target and bool(s.spec.goal_cmd[t]):
                s.progress += 1
            s.st["redirects"] += int(r["followed"])
            s.chain_open = wired >= 0
            if wired >= 0:
                s.pending = wired
            s.last_labels = labels
            s.t += 1
            if s.progress >= cfg.goal_steps:
                s.objective = True
                s.done = True
                s.st["objective_at"] = t
            elif s.t >= s.spec.horizon:
                s.done = True
            rew = 1.0 if engaged else 0.0
            if cfg.reward == "proposal":
                rew += cfg.depth_bonus * float(new_technique) - cfg.exposure_penalty * float(exposed)
            rew += R.chain_bonus * float(chain)
            s.st["reward"] += rew
            tick_reward += rew
            r["wired"], r["new_technique"], r["chain"], r["reward"] = wired, new_technique, chain, rew

        cost = float(self.costs[acts].sum())
        self.st["cost"] += cost
        tick_reward -= cost
        self.st["reward"] += tick_reward
        self.T += 1
        self._skip_idle()
        info = {"executed": acts.tolist(), "proposed": proposed.tolist(), "denied": denied, "cost": cost,
                "streams": [{k: (v if k != "s" else v.key) for k, v in r.items() if k != "u"} for r in recs]}
        return tick_reward, self.done, info

    def stream_stats(self):
        if any(not s.done for s in self.streams):
            raise RuntimeError("episode not finished")
        return [s.stats() for s in self.streams]


def run_episode(env: ConcurrentEnv, specs, offsets, policy):
    """policy(view) -> joint action. The policy sees only env.view()."""
    env.reset(specs, offsets)
    if hasattr(policy, "begin"):
        policy.begin()
    while not env.done:
        env.step(policy(env.view()))
    return env.st, env.stream_stats()
