# -*- coding: utf-8 -*-
"""Declared placement interventions (correction prompt Section 7.3). Each one is applied to the SAME saved
policy on the SAME episodes (same pre-drawn uniforms), and names exactly one estimand. The policy keeps
acting on what it observes, which now reflects the intervened decoys (closed-loop counterfactual).

Random draws use np.random.default_rng([CF_SEED, condition id, episode index]): identical across arms, so
paired comparisons between arms remain matched.
"""
from __future__ import annotations

import numpy as np

from ..envs.env import E

CF_SEED = 500_000
NULL = E.NULL


class Intervention:
    name = "dynamic"
    estimand = "none: the policy as trained (must reproduce its sealed E1/P1)"
    cid = 0

    def begin(self, k, env):
        pass

    def __call__(self, k, env, a):
        return a


class _Redraw(Intervention):
    """Base for random controls that redraw only when the policy's own proposal changes (matched timing)."""

    def __init__(self):
        self.rng, self.prev, self.cur = {}, {}, {}

    def begin(self, k, env):
        self.rng[k] = np.random.default_rng([CF_SEED, self.cid, k])
        self.prev[k] = self.cur[k] = None

    def __call__(self, k, env, a):
        a = np.asarray(a, np.int64)
        if self.prev[k] is None or (a != self.prev[k]).any():
            self.cur[k] = self.draw(self.rng[k], a)
            self.prev[k] = a.copy()
        return self.cur[k]


class RandomMatched(_Redraw):
    name, cid = "random_matched", 1
    estimand = ("value of the policy's zone AND type choice, holding its per-step number of decoys and the "
                "steps at which it changes placement")

    def draw(self, rng, a):
        n = int((a != NULL).sum())
        out = np.zeros(E.N_AGENTS, np.int64)
        if n:
            out[rng.choice(E.N_AGENTS, n, replace=False)] = rng.integers(1, E.N_ACTIONS, n)
        return out


class ZoneKnockout(_Redraw):
    name, cid = "knockout_zone", 2
    estimand = "value of the policy's zone choice, holding its decoy types, capacity use and change timing"

    def draw(self, rng, a):
        types = a[a != NULL]
        out = np.zeros(E.N_AGENTS, np.int64)
        if len(types):
            out[rng.choice(E.N_AGENTS, len(types), replace=False)] = types
        return out


class TypeKnockout(_Redraw):
    name, cid = "knockout_type", 3
    estimand = "value of the policy's decoy-type choice, holding its zones, capacity use and change timing"

    def draw(self, rng, a):
        out = a.copy()
        on = a != NULL
        out[on] = rng.integers(1, E.N_ACTIONS, int(on.sum()))
        return out


class ReactiveKnockout(Intervention):
    name, cid = "knockout_reactive", 4
    estimand = "contribution of reactive placements (decoys in the zone where the attacker was last observed)"

    def __call__(self, k, env, a):
        a = np.asarray(a, np.int64).copy()
        ag = E.ZONE_AGENT.get(env.zone)
        if ag is not None:
            a[ag] = NULL
        return a


class AnticipatoryKnockout(Intervention):
    name, cid = "knockout_anticipatory", 5
    estimand = ("contribution of anticipatory placements (decoys outside the zone where the attacker was last "
                "observed and outside the zone a lure points to)")

    def __call__(self, k, env, a):
        a = np.asarray(a, np.int64).copy()
        for i, z in enumerate(E.AGENT_ZONE):
            if z != env.zone and z != env.pending:
                a[i] = NULL
        return a


class ZoneFrozen(Intervention):
    """The active zones are frozen to the two zones the policy covered most on its validation episodes; in
    those zones the policy's own type is used (or its most frequent type there when it proposes none)."""
    name, cid = "zone_frozen", 6
    estimand = "value of moving decoys between zones, holding the policy's type choice"

    def __init__(self, agents, default_type):
        self.agents = [int(i) for i in agents]
        self.default = {int(i): int(t) for i, t in default_type.items()}

    def __call__(self, k, env, a):
        out = np.zeros(E.N_AGENTS, np.int64)
        for i in self.agents:
            out[i] = a[i] if a[i] != NULL else self.default[i]
        return out


def zone_frozen_from_trace(tr) -> ZoneFrozen:
    """Z* and default types from the policy's own VALIDATION trace (never test)."""
    act = tr["act"].astype(np.int64)
    use = (act != NULL).sum(0)
    agents = sorted(range(E.N_AGENTS), key=lambda i: (-use[i], i))[:2]
    nonnull = act[act != NULL]
    overall = int(np.bincount(nonnull, minlength=E.N_ACTIONS)[1:].argmax() + 1) if len(nonnull) else 1
    default = {}
    for i in agents:
        col = act[:, i][act[:, i] != NULL]
        default[i] = int(np.bincount(col, minlength=E.N_ACTIONS)[1:].argmax() + 1) if len(col) else overall
    return ZoneFrozen(agents, default)


CONDITIONS = ("dynamic", "best_fixed", "zone_frozen", "random_matched", "knockout_zone", "knockout_type",
              "knockout_reactive", "knockout_anticipatory", "knockout_lure", "history_zero", "history_shuffled")
ESTIMANDS = {
    "dynamic": Intervention.estimand,
    "best_fixed": "dynamic placement versus the best constant joint placement fitted on the fold's training runs",
    "zone_frozen": ZoneFrozen.estimand,
    "random_matched": RandomMatched.estimand,
    "knockout_zone": ZoneKnockout.estimand,
    "knockout_type": TypeKnockout.estimand,
    "knockout_reactive": ReactiveKnockout.estimand,
    "knockout_anticipatory": AnticipatoryKnockout.estimand,
    "knockout_lure": "contribution of lure redirection (chains and dead ends): engaged lures neither redirect "
                     "nor dead-end",
    "history_zero": "reliance on h: the history input set to 0 at evaluation (history arms)",
    "history_shuffled": "sensitivity only: h borrowed from a different recorded run of the fold's training "
                        "split (interpret cautiously)",
}
