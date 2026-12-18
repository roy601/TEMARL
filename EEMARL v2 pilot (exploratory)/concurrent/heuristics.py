"""Reference heuristics for the concurrent simulator (engineering version 0.1, 2026-12-18). No learning.

Both heuristics see only ConcurrentEnv.view():
  - for each agent, the streams that were in its zone after the last tick, with the command executed last
    (v.1 local observation: sighted + the command just executed);
  - the streams wired to it (v.1: O_WIRED), with their last command (v.1 agents see every past command through
    the shared history input).
They never see the current command, the current zone of a stream that was not redirected, or the future.

Local want of one agent (the same in both heuristics). For each stream it sees, from the LAST command's
response scores (v.1 response_score, i.e. the inherited payoff columns):
  - best high class (2 or 5) and best cheap class (1, 3 or 4; ties prefer low_network);
  - wants high if the best high score is above the best cheap score;
  - with two streams in one zone, high wins (as in the coordination audit, rule R2);
  - a stream before its first command gives no want (ordinary).
The margin of a want is (best high score - best cheap score).

Independent: every agent proposes its own want, idle agents propose ordinary. The simulator's budget rule
  decides (rotating priority; a denied high falls back to ordinary). Lures are given without knowing whether a
  partner exists.

Coordinated: the same wants, joined before acting (as if the agents shared their intentions; this is an upper
  reference for what decentralised policies could learn, not a decentralised policy itself):
  1. the K slots go to the high wants with the largest margins (ties: rotating zone priority);
  2. an agent whose high want got no slot uses its best cheap response instead of ordinary;
  3. each lure that has no partner among the high zones gets one if a slot is left: an idle agent (no stream
     in its zone) executes the high class that the lured stream's last command prefers;
  4. each partner serves at most partner_capacity lures.

PRIVILEGED variants (independent_privileged, coordinated_privileged) are references only, never policies:
  they use each active stream's CURRENT command and zone (what v.1 seals from learned policies). They show the
  ceiling of myopic response choice, and whether joint slot allocation matters once the response choice itself
  is right. The allowed heuristics react one command late; the privileged ones do not.
  protection_first_privileged additionally sees which current commands are GOAL commands in their target zone
  (the commands whose non-engagement completes the attack). It is the coordinated rule with a protection aim:
  - in a zone with such a command, the zone's response is the best one for that command;
  - in other zones with two streams, the response with the largest summed score over both commands;
  - the K slots go first to zones with a goal command, then by margin.
  It shows how much of the protection lost to concurrency a protection-aimed allocation could recover.
"""
from __future__ import annotations

import numpy as np

from sim import E, HIGH, LURES


def stream_want(env, labels):
    if labels is None:
        return None
    sc = [env.score(labels, a) for a in range(6)]
    hi = 2 if sc[2] >= sc[5] else 5
    cheap = max((1, 3, 4), key=lambda a: (sc[a], -a))
    return {"high": sc[hi] > sc[cheap] + 1e-9, "hi": hi, "cheap": cheap, "margin": sc[hi] - sc[cheap],
            "lure": cheap in LURES}


def _privileged_labels(env):
    """agent -> current command labels of the streams that will execute in its zone this tick (PRIVILEGED)."""
    out = [[] for _ in range(E.N_AGENTS)]
    for s in env._stream_order(env.active()):            # same rotating stream order as the view
        nz = s.pending if s.pending >= 0 else int(s.spec.positions[s.t])
        ag = E.ZONE_AGENT.get(nz)
        if ag is not None:
            out[ag].append(s.spec.commands[s.t])
    return out


def agent_wants(env, view, privileged=False):
    """agent -> combined want (or None if the agent sees no stream with a known command)."""
    out = {}
    labels = (_privileged_labels(env) if privileged else
              [[lab for _, lab in a["seen"] + a["wired"]] for a in view["agents"]])
    for i, labs in enumerate(labels):
        ws = [stream_want(env, lab) for lab in labs]
        ws = [w for w in ws if w is not None]
        if not ws:
            continue
        hw = [w for w in ws if w["high"]]
        if hw:
            best = max(hw, key=lambda w: w["margin"])
            out[i] = {"high": True, "hi": best["hi"], "margin": best["margin"],
                      "cheap": max(ws, key=lambda w: w["lure"])["cheap"]}
        else:
            lw = [w for w in ws if w["lure"]]
            best = lw[0] if lw else ws[0]
            out[i] = {"high": False, "hi": best["hi"], "margin": best["margin"], "cheap": best["cheap"]}
    return out


class Independent:
    name = "independent"
    privileged = False

    def __init__(self, env):
        self.env = env

    def __call__(self, view):
        a = np.zeros(E.N_AGENTS, np.int64)
        for i, w in agent_wants(self.env, view, self.privileged).items():
            a[i] = w["hi"] if w["high"] else w["cheap"]
        return a


class Coordinated:
    name = "coordinated"
    privileged = False

    def __init__(self, env):
        self.env = env
        self.unserved_lures = 0
        self.partners_added = 0

    def wants(self, view):
        return agent_wants(self.env, view, self.privileged)

    def __call__(self, view):
        T, K, cap = view["tick"], view["k"], view["partner_capacity"]
        rot = lambda i: (i - T) % E.N_AGENTS
        W = self.wants(view)
        a = np.zeros(E.N_AGENTS, np.int64)
        high_wants = sorted((i for i in W if W[i]["high"]),
                            key=lambda i: (-W[i].get("threat", False), -W[i]["margin"], rot(i)))
        granted = high_wants[:K]
        for i, w in W.items():
            a[i] = w["hi"] if i in granted else w["cheap"]
        slots = K - len(granted)
        room = {i: cap for i in granted}
        for i in sorted((i for i in W if int(a[i]) in LURES), key=rot):
            open_p = [q for q in sorted(room, key=rot) if q != i and room[q] > 0]
            if open_p:
                room[open_p[0]] -= 1
                continue
            idle = [q for q in sorted(range(E.N_AGENTS), key=rot) if q not in W and int(a[q]) not in HIGH]
            if slots > 0 and idle:
                q = idle[0]
                a[q] = W[i]["hi"]
                room[q] = cap - 1
                slots -= 1
                self.partners_added += 1
            else:
                self.unserved_lures += 1
        assert sum(int(x) in HIGH for x in a) <= K
        return a


class IndependentPrivileged(Independent):
    name = "independent_privileged"
    privileged = True


class CoordinatedPrivileged(Coordinated):
    name = "coordinated_privileged"
    privileged = True


class ProtectionFirstPrivileged(Coordinated):
    name = "protection_first_privileged"
    privileged = True

    def wants(self, view):
        env = self.env
        per = [[] for _ in range(E.N_AGENTS)]
        for s in env._stream_order(env.active()):
            nz = s.pending if s.pending >= 0 else int(s.spec.positions[s.t])
            ag = E.ZONE_AGENT.get(nz)
            if ag is not None:
                per[ag].append((s.spec.commands[s.t], bool(s.spec.goal_cmd[s.t]) and nz == s.spec.target))
        out = {}
        for i, items in enumerate(per):
            if not items:
                continue
            threat = [lab for lab, g in items if g]
            if threat:
                out[i] = dict(stream_want(env, threat[0]), threat=True)
                continue
            tot = [sum(env.score(lab, a) for lab, _ in items) for a in range(6)]
            hi = 2 if tot[2] >= tot[5] else 5
            cheap = max((1, 3, 4), key=lambda a: (tot[a], -a))
            out[i] = {"high": tot[hi] > tot[cheap] + 1e-9, "hi": hi, "cheap": cheap, "margin": tot[hi] - tot[cheap],
                      "lure": cheap in LURES, "threat": False}
        return out


POLICIES = {"independent": Independent, "coordinated": Coordinated,
            "independent_privileged": IndependentPrivileged, "coordinated_privileged": CoordinatedPrivileged,
            "protection_first_privileged": ProtectionFirstPrivileged}
