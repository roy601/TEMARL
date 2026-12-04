# -*- coding: utf-8 -*-
"""EEMARL environment: the frozen D1.0 `CommandEngagementEnv` plus the declared defender rules of `rules.py`.

`step` follows the frozen D1.0 step line by line; the only changes are marked `# EEMARL`. With
`rules.D1_EQUIVALENT` it reproduces D1.0 exactly (rewards, done flags, info, statistics, observations), which
tests/test_env.py checks step by step on every CAM-LDS run.

The class is defined at module level (picklable for resumable training) and subclasses the environment module
registered as `env_cmd` (D1.0 for CAM-LDS, loaded through `paths.load_camlds`).
"""
from __future__ import annotations

import sys
from typing import Sequence

import numpy as np

from .. import paths
from .rules import HIGH_TYPES, LOW_TYPES, PRIMARY, Rules

if "env_cmd" not in sys.modules:
    paths.load_camlds()
E = sys.modules["env_cmd"]

TERM_NONE, TERM_OBJECTIVE, TERM_HORIZON = 0, 1, 2


def action_costs(rules: Rules) -> np.ndarray:
    c = np.zeros(E.N_ACTIONS, np.float64)
    for name in HIGH_TYPES:
        c[E.ACTIONS.index(name)] = rules.cost_high
    for name in LOW_TYPES:
        c[E.ACTIONS.index(name)] = rules.cost_low
    return c


class LeakageError(RuntimeError):
    """Raised when anything asks for the next command or zone while a learned policy is being run."""


class EEMARLEnv(E.CommandEngagementEnv):
    """One replayed recorded attack at a time; four zone agents; declared EEMARL defender rules.

    `future_sealed = True` (set for every training and learned-policy evaluation episode) makes the
    clairvoyant helpers `peek_next_zone` / `peek_next_command` raise LeakageError."""

    future_sealed = False

    def peek_next_zone(self):
        if self.future_sealed:
            raise LeakageError("the next zone was requested during a learned-policy episode")
        return super().peek_next_zone()

    def peek_next_command(self):
        if self.future_sealed:
            raise LeakageError("the next command was requested during a learned-policy episode")
        return super().peek_next_command()

    def __init__(self, cfg=None, max_steps: int = 64, rules: Rules = PRIMARY):
        super().__init__(cfg if cfg is not None else E.EnvConfig(), max_steps)
        self.rules = rules
        self.costs = action_costs(rules)
        self.receivers = (None if rules.lure_receivers is None
                          else frozenset(E.ACTIONS.index(n) for n in rules.lure_receivers))
        self.high = frozenset(E.ACTIONS.index(n) for n in HIGH_TYPES)

    def reset(self, spec):
        super().reset(spec)
        self.st.update({"cost": 0.0, "chain_bonus_events": 0, "dead_end_exposures": 0,
                        "high_decoy_steps": 0, "low_decoy_steps": 0, "hard_collisions": 0})
        self.episode_reward = 0.0
        return self

    def step(self, actions: Sequence[int]):
        if self.done:
            raise RuntimeError("step() on a finished episode; call reset()")
        acts = np.asarray(actions, np.int64)
        if acts.shape != (E.N_AGENTS,) or acts.min() < 0 or acts.max() >= E.N_ACTIONS:
            raise ValueError(f"bad joint action {actions}")
        t = self.t
        labels = self.spec.commands[t]
        u = self.spec.u[:, t]
        cfg, R, NULL = self.cfg, self.rules, E.NULL
        zone_prev, decoys_before = self.zone, self.decoys.copy()           # EEMARL: trace fields

        n_active = int((acts != NULL).sum())
        if n_active <= cfg.k_capacity:
            phi = 1.0
        elif R.capacity == "soft":                                          # D1.0 rule (primary)
            phi = cfg.k_capacity / n_active
        else:                                                               # EEMARL switch: collision
            phi = 0.0

        followed = self.pending >= 0
        if followed:
            nz = self.pending
        elif cfg.movement == "recorded":
            nz = self._recorded(t)
        else:
            nz = self._move(u[E.U_MOVE], u[E.U_LATERAL])
        self.pending = -1
        self.zone = nz
        ag = E.ZONE_AGENT.get(nz)
        d = int(acts[ag]) if ag is not None else NULL
        if ag is None:
            self.st["undefended_commands"] += 1

        engaged = exposed = False
        wired = -1
        rho = 0.0
        lure = dead_end = dead_end_exposed = False
        if d != NULL and not self.burned:
            rho = phi * cfg.efficacy * E.command_payoff(labels, d, cfg.aggregation)
            if u[E.U_ENGAGE] < rho:
                engaged = True
                if u[E.U_BURN] < cfg.beta * (1.0 - rho):
                    exposed = True
                if d in E.LURES:
                    lure = True
                    self.st["lure_engagements"] += 1
                    if R.lure_redirect:                                     # EEMARL: knockout switch
                        if self.receivers is None:                          # D1.0: any active decoy
                            partners = [z for z in E.AGENT_ZONE
                                        if z != nz and acts[E.ZONE_AGENT[z]] != NULL]
                        else:                                               # EEMARL: typed receivers
                            partners = [z for z in E.AGENT_ZONE
                                        if z != nz and int(acts[E.ZONE_AGENT[z]]) in self.receivers]
                        if partners:
                            wired = partners[min(int(u[E.U_WIRE] * len(partners)), len(partners) - 1)]
                        else:
                            dead_end = True
                            self.st["dead_ends"] += 1
                            p_dead = cfg.beta if R.dead_end_exposure is None else R.dead_end_exposure
                            if u[E.U_DEAD] < p_dead:
                                exposed = True
                                dead_end_exposed = True
                                self.st["dead_end_exposures"] += 1
        if exposed:
            self.burned = True
            wired = -1
            self.st["exposed_at"] = t

        new_technique = engaged and bool(set(labels) - self.depth_set)
        chain = False
        if engaged:
            self.dwell += 1
            self.st[E._ENGAGED_KEY[nz]] += 1
            self.depth_set.update(labels)
            self.st["labels_engaged"] += len(labels)
            if nz == self.target:
                self.st["engaged_in_target"] += 1
            if followed and self._chain_open:
                self.st["lure_chains"] += 1
                chain = True
        else:
            self.compromised[nz] = 1.0
            if nz == self.target and bool(self.spec.goal_cmd[t]):
                self.progress += 1

        self._chain_open = wired >= 0
        if wired >= 0:
            self.pending = wired

        self.decoys = acts.copy()
        self.my_engaged[:] = False
        if engaged:
            self.my_engaged[ag] = True
        self.load = n_active
        self.cur_cmd = labels
        self.st["decoys_deployed"] += n_active
        if n_active >= 2:
            self.st["multi_decoy_steps"] += 1
        for i in range(E.N_AGENTS):
            if acts[i] != NULL:
                self.st[E._DECOY_KEY[i]] += 1
        if n_active > cfg.k_capacity:
            self.st["capacity_violations"] += 1
            if R.capacity == "hard":
                self.st["hard_collisions"] += 1
        cost = float(self.costs[acts].sum())                                # EEMARL: shared cost
        self.st["cost"] += cost
        n_high = sum(int(a) in self.high for a in acts)
        self.st["high_decoy_steps"] += n_high
        self.st["low_decoy_steps"] += n_active - n_high
        self.t += 1

        term = TERM_NONE
        if self.progress >= cfg.goal_steps:
            self.objective = True
            self.done = True
            self.st["objective_at"] = t
            term = TERM_OBJECTIVE
        elif self.t >= self.spec.horizon:
            self.done = True
            term = TERM_HORIZON

        r_engage = 1.0 if engaged else 0.0
        reward = r_engage
        r_depth = r_expose = 0.0
        if cfg.reward == "proposal":
            r_depth = cfg.depth_bonus * float(new_technique)
            r_expose = -cfg.exposure_penalty * float(exposed)
            reward += cfg.depth_bonus * float(new_technique) - cfg.exposure_penalty * float(exposed)
        r_chain = R.chain_bonus * float(chain)                              # EEMARL
        if chain and R.chain_bonus:
            self.st["chain_bonus_events"] += 1
        if r_chain or cost:
            reward += r_chain - cost
        self.episode_reward += reward

        info = {"engaged": engaged, "exposed": exposed, "zone": nz, "labels": labels, "rho": rho,
                "phi": phi, "wired": wired, "followed": followed,
                # EEMARL trace fields (decision-time state and separate reward components)
                "t": t, "zone_prev": zone_prev, "recorded_zone": int(self.spec.positions[t]),
                "decoys_before": decoys_before, "n_active": n_active, "lure": lure, "dead_end": dead_end,
                "dead_end_exposed": dead_end_exposed, "chain": chain, "goal_cmd": bool(self.spec.goal_cmd[t]),
                "in_target": nz == self.target, "progress": self.progress, "objective": self.objective,
                "new_technique": new_technique, "r_engage": r_engage, "r_depth": r_depth,
                "r_expose": r_expose, "r_chain": r_chain, "r_cost": -cost, "termination": term}
        return reward, self.done, info

    def episode_stats(self):
        s = super().episode_stats()
        s["episode_reward"] = float(self.episode_reward)
        return s


def run_episode(env: EEMARLEnv, spec, policy):
    """Roll one episode with `policy(env) -> joint action` (reference policies)."""
    env.reset(spec)
    if hasattr(policy, "begin"):
        policy.begin(env)
    while not env.done:
        env.step(policy(env))
    return env.episode_stats()
