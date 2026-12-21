# -*- coding: utf-8 -*-
"""Three-attack adapter: the frozen concurrent adapter + speaking order, training reward, critic inputs and an
exact one-tick counterfactual branch. The world is only ever advanced by the simulator's own `step`."""
from __future__ import annotations

import numpy as np

from mf_common import A, AD, GOAL_LOSS_PENALTY, H_DIM, N_SLOTS, S, WORLD

_HIGH_LIST = [a in S.HIGH for a in range(AD.NA)]
_LURE_LIST = [a in S.LURES for a in range(AD.NA)]
LOCAL_CRITIC_DIM = AD.critic_dim(False)
CENTRAL_CRITIC_DIM = AD.critic_dim(True) + (AD.LOCAL2_DIM - A) + 2 * N_SLOTS


def critic_dim(centralised: bool) -> int:
    return CENTRAL_CRITIC_DIM if centralised else LOCAL_CRITIC_DIM


class Env(S.ConcurrentEnv):
    """The frozen simulator with its response score remembered per (command labels, response): same numbers."""
    _memo: dict = {}

    def __init__(self, cfg, *args, **kw):
        super().__init__(cfg, *args, **kw)
        self._key = repr(sorted(cfg.to_dict().items(), key=str))

    def score(self, labels, action):
        k = (self._key, labels, action)
        v = Env._memo.get(k)
        if v is None:
            v = Env._memo[k] = super().score(labels, action)
        return v


def clone_env(env):
    """Independent copy of a running simulator; the pre-drawn uniforms and the recording are shared (read only)."""
    e = object.__new__(type(env))
    e.__dict__.update(env.__dict__)
    e.st = dict(env.st)
    e.streams = []
    for s in env.streams:
        n = object.__new__(S.Stream)
        n.__dict__.update(s.__dict__)
        n.depth_set, n.st = set(s.depth_set), dict(s.st)
        e.streams.append(n)
    return e


def attack_state(env):
    """What the attacks look like after a tick, as far as any critic can represent it."""
    return tuple((s.t, s.zone, s.pending, s.burned, s.progress, s.done) for s in env.streams)


class FrontAdapter(AD.Adapter):
    def __init__(self, cfg, crules=WORLD, recent_fn=None, penalty: float = GOAL_LOSS_PENALTY, **kw):
        super().__init__(cfg, crules, recent_fn, **kw)
        self.env = Env(cfg, crules)
        self.penalty = float(penalty)

    # ── who speaks first ─────────────────────────────────────────────────────────────────────────────────
    def speaking_order(self):
        """Public information: last-tick occupancy and announced redirects; ties by the rotating zone priority."""
        L, T = self.local, self.env.T
        busy = [L[0, AD.L_OCC + z] > 0 or L[i, AD.L_WIRED] > 0 for i, z in enumerate(AD.E.AGENT_ZONE)]
        turn = [(T + j) % A for j in range(A)]
        return [i for i in turn if busy[i]] + [i for i in turn if not busy[i]]

    # ── critics ──────────────────────────────────────────────────────────────────────────────────────────
    def critic_input(self, centralised: bool) -> np.ndarray:
        """(A, critic_dim). Central: the earlier pilots' global state + the agent's own local input. Local: the
        agent's local input. Neither holds announcements, future commands or the length of a recording."""
        base = super().critic_input(centralised)
        if not centralised:
            return base
        return np.concatenate([base, self.local[:, A:], np.repeat(self.mask[None], A, 0), self.sighted], 1)

    # ── one tick ─────────────────────────────────────────────────────────────────────────────────────────
    def step(self, actions):
        """`Adapter.step` of the earlier pilots (same arrays and counters, without its slow set look-ups), and the
        training reward: minus `penalty` once for every eligible attack that reaches its goal in this tick."""
        if self.done:
            raise RuntimeError("step() on a finished bundle; call reset()")
        streams = self.env.streams
        before = [s.objective for s in streams]
        r, done, info = self.env.step(actions)
        exe, prop = info["executed"], info["proposed"]
        req, hi = [_HIGH_LIST[a] for a in prop], [_HIGH_LIST[a] for a in exe]
        self.granted = np.array([float(q and h) for q, h in zip(req, hi)], np.float32)
        self.denied = np.array([float(q and not h) for q, h in zip(req, hi)], np.float32)
        self.last_exec = np.array(exe, np.int64)
        self.engaged_zone[:] = False
        arrived = set()
        for rec in info["streams"]:
            if rec["ag"] is not None:
                arrived.add(rec["ag"])
                if rec["engaged"]:
                    self.engaged_zone[rec["ag"]] = True
            if not rec["engaged"]:
                self.compromised[rec["nz"]] = 1.0
        n_cmd, c, useful = len(info["streams"]), self.ct, sum(1 for i in range(A) if hi[i] and i in arrived)
        self.n_high = sum(hi)
        c["ticks"] += 1
        c["commands"] += n_cmd
        c["high_requests"] += sum(req)
        c["grants"] += sum(q and h for q, h in zip(req, hi))
        c["denials"] += sum(q and not h for q, h in zip(req, hi))
        c["useful_high"] += useful
        c["idle_high"] += self.n_high - useful
        self.done = bool(done)
        if not self.done:
            self._build()
        lost = sum(bool(s.spec.p1) and s.objective and not b for s, b in zip(streams, before))
        return r - self.penalty * lost, self.done, info, n_cmd

    def executed(self, proposed):
        """`arbitrate` of the simulator for a list of responses; the budget changes nothing unless it is exceeded."""
        if sum(_HIGH_LIST[a] for a in proposed) <= self.env.crules.k:
            return proposed
        return self.env.arbitrate(proposed).tolist()

    # ── one-tick counterfactual ──────────────────────────────────────────────────────────────────────────
    def arriving(self):
        """Honeypots whose zone receives a command in this tick (simulator knowledge, training only)."""
        out = set()
        for s in self.env.active():
            z = s.pending if s.pending >= 0 else int(s.spec.positions[s.t])
            i = AD.E.ZONE_AGENT.get(z)
            if i is not None:
                out.add(i)
        return out

    def same_attacks(self, done_now, instead, arriving):
        """True if both executed joint responses must leave every attack in the same state with the same rewards:
        the attacked zones answer alike and no lure could notice a change in the set of high zones."""
        if any(done_now[i] != instead[i] for i in arriving):
            return False
        return not (any(_LURE_LIST[done_now[i]] for i in arriving)
                    and any(_HIGH_LIST[x] != _HIGH_LIST[y] for x, y in zip(done_now, instead)))

    def shadow_from(self, other: "FrontAdapter"):
        """Become an independent copy of `other` (before its step), reusing this object's arrays."""
        for k in ("bundle", "tables", "borrowed", "rc", "last_exec", "n_high", "granted", "denied", "done",
                  "recent_fn", "cfg", "max_steps", "penalty"):
            setattr(self, k, getattr(other, k))
        self.engaged_zone = other.engaged_zone.copy()
        self.compromised = other.compromised.copy()
        self.ct = dict(other.ct)
        self.env = clone_env(other.env)
        return self
