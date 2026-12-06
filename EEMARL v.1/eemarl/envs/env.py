"""Fixed honeypots; transient response decisions. Legacy observation slots encode last responses."""
from __future__ import annotations

import sys
from typing import Sequence

import numpy as np

from .. import paths
from .rules import ACTIONS, HIGH_TYPES, INHERITED_COLUMN, LOW_TYPES, LURE_TYPES, PRIMARY, Rules

if "env_cmd" not in sys.modules:
    paths.load_camlds()
E = sys.modules["env_cmd"]
# Each response class must sit on the D1.0 payoff column it declares it inherits (rules.INHERITED_COLUMN).
if tuple(INHERITED_COLUMN[a] for a in ACTIONS) != tuple(E.ACTIONS):
    raise ImportError("response classes do not match the inherited D1.0 payoff columns")

TERM_NONE, TERM_OBJECTIVE, TERM_HORIZON = 0, 1, 2


def decision_history(table, t, width=64):
    """Past-only history at decision t; before command zero everyone sees h=0.

    Enforced even for borrowed tables with a nonzero initial row. The selected
    initial response acts on command zero; there is no automatic warm-up step.
    """
    if not isinstance(t, (int, np.integer)) or t < 0:
        raise ValueError("decision index must be a nonnegative integer")
    if t == 0 or table is None:
        return np.zeros(width, np.float32)
    if t >= len(table):
        raise ValueError("history table does not cover the current decision")
    row = np.asarray(table[t], np.float32)
    if row.shape != (width,) or not np.isfinite(row).all():
        raise ValueError("history must be a finite vector of the declared width")
    return row


def validated_actions(actions):
    """Reject invalid proposals before casting; never silently truncate floats."""
    raw = np.asarray(actions)
    if (raw.shape != (E.N_AGENTS,) or raw.dtype.kind not in "iu"
            or (raw < 0).any() or (raw >= E.N_ACTIONS).any()):
        raise ValueError("joint action must contain four integer response IDs in [0, 5]")
    return raw.astype(np.int64, copy=True)


def action_costs(rules: Rules) -> np.ndarray:
    c = np.zeros(E.N_ACTIONS, np.float64)
    for name in HIGH_TYPES:
        c[ACTIONS.index(name)] = rules.cost_high
    for name in LOW_TYPES:
        c[ACTIONS.index(name)] = rules.cost_low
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
        self.high = frozenset(ACTIONS.index(n) for n in HIGH_TYPES)
        self.lures = frozenset(ACTIONS.index(n) for n in LURE_TYPES)

    def response_score(self, labels, action):
        # Compatibility inherited from the published-project tactic mapping, NOT observed response effects.
        if action == 0: return self.rules.ordinary_efficacy
        return E.command_payoff(labels, action, self.cfg.aggregation)

    def arbitrate(self, proposed):
        acts = validated_actions(proposed)
        if self.rules.capacity == "hard":
            order = [(self.t + j) % E.N_AGENTS for j in range(E.N_AGENTS)]
            requests = [i for i in order if int(acts[i]) in self.high]
            for i in requests[self.cfg.k_capacity:]: acts[i] = 0
        return acts

    def reset(self, spec):
        super().reset(spec)
        self.st.update({"cost": 0.0, "chain_bonus_events": 0, "dead_end_exposures": 0,
                        "high_decoy_steps": 0, "low_decoy_steps": 0, "hard_collisions": 0,
                        "denied_requests": 0, "budget_binding_steps": 0})
        self.episode_reward = 0.0
        self.honeypots_present = (True,) * E.N_AGENTS
        return self

    def step(self, actions: Sequence[int]):
        if self.done:
            raise RuntimeError("step() on a finished episode; call reset()")
        acts = validated_actions(actions)
        t = self.t
        labels = self.spec.commands[t]
        u = self.spec.u[:, t]
        cfg, R, NULL = self.cfg, self.rules, E.NULL
        zone_prev, decoys_before = self.zone, self.decoys.copy()           # EEMARL: trace fields

        proposed = acts.copy()
        acts = self.arbitrate(proposed)
        denied = int(np.count_nonzero(proposed != acts))          # high requests downgraded by the budget
        self.st["denied_requests"] += denied
        self.st["budget_binding_steps"] += int(denied > 0)
        n_active = int((acts != NULL).sum())  # special responses, never honeypot existence
        n_high = sum(int(x) in self.high for x in acts)
        phi = 1.0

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
        if ag is not None and not self.burned:
            rho = phi * cfg.efficacy * self.response_score(labels, d)
            if u[E.U_ENGAGE] < rho:
                engaged = True
                if u[E.U_BURN] < cfg.beta * (1.0 - rho):
                    exposed = True
                if d in self.lures:
                    lure = True
                    self.st["lure_engagements"] += 1
                    if R.lure_redirect:                                     # EEMARL: knockout switch
                        partners = [z for z in E.AGENT_ZONE
                                    if z != nz and int(acts[E.ZONE_AGENT[z]]) in self.high]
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
            if followed and self._chain_open and d in self.high:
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
        self.load = n_high
        self.cur_cmd = labels
        self.st["decoys_deployed"] += n_active
        if n_active >= 2:
            self.st["multi_decoy_steps"] += 1
        for i in range(E.N_AGENTS):
            if acts[i] != NULL:
                self.st[E._DECOY_KEY[i]] += 1
        if n_high > cfg.k_capacity:
            self.st["capacity_violations"] += 1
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
                "proposed": proposed.tolist(), "executed": acts.tolist(), "n_high": n_high,
                "denied": denied, "honeypots_present": self.honeypots_present,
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
