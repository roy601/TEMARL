"""Reference heuristics for the concurrent simulator (version 0.2, 2026-12-18). No learning.

One joint rule with four separately switchable parts, so that a comparison can change ONE part at a time.

1. Information level and local response rule (`info`; held constant within a comparison)
   - "allowed": what v.1 agents may see, through ConcurrentEnv.view(): per agent, the streams that were in its
     zone after the last tick, with the command executed LAST, and streams wired (redirected) to it. Local want
     per stream from the last command's response scores; with two streams in one zone, high wins.
   - "current": PRIVILEGED. The CURRENT command of each stream and the zone it executes in (sealed from learned
     policies in v.1). Same local rule as "allowed".
   - "current_goal": PRIVILEGED. As "current", and it also sees which current commands are GOAL commands in
     their target zone. Local rule: a zone with such a command answers that command; another zone with two
     streams takes the response with the largest summed score over both commands.
   Local want of one stream: best high class (2 or 5) and best cheap class (1, 3 or 4; ties prefer
   low_network); it wants high if the best high score is above the best cheap score; margin = the difference.

2. Slot allocation (`slot`)
   - "rotating": the K slots go to high wants in rotating zone-ID priority, as the simulator's own budget rule.
   - "priority": the K slots go to zones with a goal command first (only "current_goal" knows them), then by
     the largest margin, then rotating zone-ID priority.

3. Denied-response handling (`denied`)
   - "ordinary": a zone whose high want gets no slot answers ordinary (v.1's budget fallback).
   - "cheap": it answers with its best cheap response.

4. Partner provision (`partner`)
   - "none": no zone acts only to serve as a lure partner.
   - "provide": each lure without a partner among the high zones gets one if a slot is left: an idle agent (no
     stream in its zone) executes the high class preferred by the lured stream's command; each partner serves
     at most partner_capacity lures.

Named combinations
   independent           info, rotating, ordinary, none   (each zone acts on its own want; the budget decides)
   joint (all three)     info, priority, cheap, provide   (was "coordinated" in version 0.1)
Parts 2-4 need the agents to know each other's wants before acting (shared intentions). The joint rule is
therefore a centralised reference, not a decentralised policy, and the privileged levels are
privileged-information references: they are neither policies nor proven upper bounds (they are not optimal
planners, and a learned policy could do better).
"""
from __future__ import annotations

import itertools

import numpy as np

from sim import E, HIGH, LURES

INFO = ("allowed", "current", "current_goal")
SLOT = ("rotating", "priority")
DENIED = ("ordinary", "cheap")
PARTNER = ("none", "provide")


def stream_want(env, labels):
    if labels is None:
        return None
    sc = [env.score(labels, a) for a in range(6)]
    return _want(sc)


def _want(sc):
    hi = 2 if sc[2] >= sc[5] else 5
    cheap = max((1, 3, 4), key=lambda a: (sc[a], -a))
    return {"high": sc[hi] > sc[cheap] + 1e-9, "hi": hi, "cheap": cheap, "margin": sc[hi] - sc[cheap],
            "lure": cheap in LURES, "threat": False}


def _current(env, goal=False):
    """agent -> [(current labels, is goal command in target zone)] (PRIVILEGED)."""
    out = [[] for _ in range(E.N_AGENTS)]
    for s in env._stream_order(env.active()):            # same rotating stream order as the view
        nz = s.pending if s.pending >= 0 else int(s.spec.positions[s.t])
        ag = E.ZONE_AGENT.get(nz)
        if ag is not None:
            out[ag].append((s.spec.commands[s.t], goal and bool(s.spec.goal_cmd[s.t]) and nz == s.spec.target))
    return out


def _combine(ws):
    """Several stream wants in one zone, 'high wins' rule (allowed and current levels)."""
    hw = [w for w in ws if w["high"]]
    if hw:
        best = max(hw, key=lambda w: w["margin"])
        return dict(best, cheap=max(ws, key=lambda w: w["lure"])["cheap"], threat=False)
    lw = [w for w in ws if w["lure"]]
    return dict(lw[0] if lw else ws[0], threat=False)


def agent_wants(env, view, info="allowed"):
    """agent -> want (absent if the agent sees no stream with a known command)."""
    if info not in INFO:
        raise ValueError(info)
    out = {}
    if info == "allowed":
        per = [[lab for _, lab in a["seen"] + a["wired"]] for a in view["agents"]]
        for i, labs in enumerate(per):
            ws = [w for w in (stream_want(env, lab) for lab in labs) if w is not None]
            if ws:
                out[i] = _combine(ws)
        return out
    per = _current(env, goal=(info == "current_goal"))
    for i, items in enumerate(per):
        if not items:
            continue
        if info == "current":
            out[i] = _combine([stream_want(env, lab) for lab, _ in items])
            continue
        threat = [lab for lab, g in items if g]
        if threat:
            out[i] = dict(stream_want(env, threat[0]), threat=True)
        else:
            out[i] = _want([sum(env.score(lab, a) for lab, _ in items) for a in range(6)])
    return out


class Joint:
    """The joint rule with its four parts. `last` holds the counts of the last decision (for reporting)."""

    def __init__(self, env, info="allowed", slot="rotating", denied="ordinary", partner="none"):
        for v, allowed in ((info, INFO), (slot, SLOT), (denied, DENIED), (partner, PARTNER)):
            if v not in allowed:
                raise ValueError(v)
        self.env, self.info, self.slot, self.denied, self.partner = env, info, slot, denied, partner
        self.privileged = info != "allowed"
        self.name = f"{info}/{slot}/{denied}/{partner}"
        self.last = {}

    def wants(self, view):
        return agent_wants(self.env, view, self.info)

    def __call__(self, view):
        T, K, cap = view["tick"], view["k"], view["partner_capacity"]
        rot = lambda i: (i - T) % E.N_AGENTS
        W = self.wants(view)
        a = np.zeros(E.N_AGENTS, np.int64)
        high = [i for i in W if W[i]["high"]]
        if self.slot == "rotating":
            order = sorted(high, key=rot)
        else:
            order = sorted(high, key=lambda i: (-W[i]["threat"], -W[i]["margin"], rot(i)))
        granted = order[:K]
        for i, w in W.items():
            if i in granted:
                a[i] = w["hi"]
            elif w["high"]:
                a[i] = w["cheap"] if self.denied == "cheap" else 0
            else:
                a[i] = w["cheap"]
        slots, room, added, unserved = K - len(granted), {i: cap for i in granted}, 0, 0
        for i in sorted((i for i in W if int(a[i]) in LURES), key=rot):
            open_p = [q for q in sorted(room, key=rot) if q != i and room[q] > 0]
            if open_p:
                room[open_p[0]] -= 1
                continue
            idle = [q for q in sorted(range(E.N_AGENTS), key=rot) if q not in W and int(a[q]) not in HIGH]
            if self.partner == "provide" and slots > 0 and idle:
                q = idle[0]
                a[q] = W[i]["hi"]
                room[q] = cap - 1
                slots -= 1
                added += 1
            else:
                unserved += 1
        assert sum(int(x) in HIGH for x in a) <= K
        self.last = {"high_wants": len(high), "high_wants_unserved": len(high) - len(granted),
                     "partners_added": added, "lures_without_partner": unserved}
        return a


def Independent(env, info="allowed"):
    return Joint(env, info, "rotating", "ordinary", "none")


def JointAll(env, info="allowed"):
    return Joint(env, info, "priority", "cheap", "provide")


def factorial():
    """Every (info, slot, denied, partner) combination: 3 x 2 x 2 x 2 = 24 rules."""
    return list(itertools.product(INFO, SLOT, DENIED, PARTNER))
