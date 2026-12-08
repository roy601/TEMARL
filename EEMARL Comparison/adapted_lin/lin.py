# -*- coding: utf-8 -*-
"""Adapted Lin et al. 2026 (IEEE TMLCN, DOI 10.1109/TMLCN.2026.3684465) inside EEMARL 2.0-response.

Kept from the paper (Algorithm 1, Sec. V-B, Sec. VI): tabular Q-learning with Q initialised to 0; the small-state
setting (state = the attacker's current ATT&CK tactic, from a mapper); epsilon-greedy with epsilon reset to eps0
at each episode and decayed by rho after every step, floored at eps_min; the Bellman update
y = r + gamma * max_a' Q[t', a'] with no bootstrap at a terminal state; the reward shaping (-5 on disconnection,
|T| + 1 at the final tactic, index(t') + 1 for a deeper tactic, 1 to sustain); the session ends at disconnection;
alpha 1e-4, gamma 0.90, eps0 0.8, eps_min 0.01, rho 0.95.

Adapted (REGISTER.md gives the reasons): the state is the tactic of the most recently OBSERVED command (Lin maps
the packet it has just received; EEMARL must respond before the next command arrives). Lin's single adaptive
honeypot = the permanent honeypot of the zone where the attacker was last seen (the declared entry zone before
command 0); it chooses one of EEMARL's six response classes, every other zone plays `ordinary`. Enterprise ATT&CK
tactics in kill-chain order (14) instead of ATT&CK for ICS; a command with several tactics takes its deepest one; a
START state for the decision before command 0 (nothing observed yet), learned from like any other state.
Disconnection = the deception is exposed; its -5 is learned as a terminal update (the paper's text; the printed
Algorithm 1 breaks before the update). A command no response engaged earns 0. The end of a recorded run is not a
disconnection. Reaching the final tactic gives |T| + 1 without bootstrap but does not end the episode (the recorded
attacker continues).
"""
from __future__ import annotations

import copy

import numpy as np

from common.core import E

NAME = "lin2026"
VERSION = "2.0"                    # 2.0: EEMARL 2.0-response port (D1.0 placement versions 1.0/1.1 not reused)
HP = {"alpha": 1e-4, "gamma": 0.90, "eps0": 0.8, "eps_min": 0.01, "rho": 0.95}     # Lin et al., Sec. VI
CODE_FILES = ("adapted_lin/lin.py",)

TACTIC_ORDER = ("reconnaissance", "resource-development", "initial-access", "execution", "persistence",
                "privilege-escalation", "defense-evasion", "credential-access", "discovery",
                "lateral-movement", "collection", "command-and-control", "exfiltration", "impact")
TACTIC_INDEX = {t: i for i, t in enumerate(TACTIC_ORDER)}
N_TACTICS = len(TACTIC_ORDER)
START = 0                          # nothing observed yet (decision before command 0)
N_STATES = N_TACTICS + 1           # state k (1..14) = tactic k, numbered from 1 as in the paper
TERMINAL = N_TACTICS               # the final tactic (impact), Lin's tau_T


def _slug(name: str) -> str:
    return name.strip().lower().replace("&", "and").replace("_", "-").replace(" ", "-")


def label_tactics() -> np.ndarray:
    """Kill-chain index of each of the 81 technique labels (each has exactly one tactic in the vocabulary)."""
    out = []
    for t in E.LABELS:
        k = _slug(E.TECHNIQUES[t]["tactic"])
        if k not in TACTIC_INDEX:
            raise ValueError(f"{t}: tactic {E.TECHNIQUES[t]['tactic']!r} is not an enterprise ATT&CK tactic")
        out.append(TACTIC_INDEX[k])
    return np.asarray(out, np.int64)


class Mapper:
    """Lin's MAPPER: an observed command -> its tactic state (deepest tactic of its labels); START if none."""

    def __init__(self):
        self.tac = label_tactics()

    def state(self, labels) -> int:
        if not labels:
            return START
        return 1 + int(self.tac[list(labels)].max())


def lin_reward(prev_state: int, new_state: int, engaged: bool, exposed: bool):
    """(reward, disconnected): Algorithm 1 lines 13 and 18-24 on EEMARL's events."""
    if exposed:
        return -5.0, True                                  # disconnection (l. 13)
    if not engaged:
        return 0.0, False                                  # the honeypot was not involved (assumed)
    if new_state == TERMINAL:
        return float(N_TACTICS + 1), False                 # |T| + 1 (l. 19)
    if new_state > prev_state:
        return float(new_state + 1), False                 # index(t') + 1 (l. 21)
    return 1.0, False                                      # sustain (l. 23)


class Agent:
    def __init__(self, rng: np.random.Generator, hp: dict = HP):
        self.hp = dict(hp)
        self.Q = np.zeros((N_STATES, E.N_ACTIONS), np.float64)
        self.rng = rng

    def act(self, s: int, eps: float) -> int:
        if self.rng.random() < eps:
            return int(self.rng.integers(E.N_ACTIONS))
        return int(np.argmax(self.Q[s]))                   # ties: the first (0 = ordinary)

    def update(self, s, a, r, s2, terminal):
        y = r if terminal else r + self.hp["gamma"] * self.Q[s2].max()
        self.Q[s, a] += self.hp["alpha"] * (y - self.Q[s, a])


def joint_action(env, a: int):
    """Response `a` for the honeypot of the zone where the attacker was last seen (`env.zone`: the declared
    entry zone before command 0); `ordinary` everywhere else, and everywhere if that zone has no honeypot."""
    acts = [0] * E.N_AGENTS
    ag = E.ZONE_AGENT.get(int(env.zone))
    if ag is not None:
        acts[ag] = int(a)
    return acts


class Policy:
    """Deployment: greedy action of a Q table (epsilon = 0). Reads only the last observed command and zone."""

    def __init__(self, Q, mapper: Mapper):
        self.Q, self.mapper = np.asarray(Q, np.float64), mapper

    def __call__(self, env):
        return joint_action(env, int(np.argmax(self.Q[self.mapper.state(env.cur_cmd)])))


def train(ctx):
    """Algorithm 1 over EEMARL's training runs for ctx.env_steps environment steps; EEMARL's selection rule at
    ctx.checks."""
    hp = HP
    rng = np.random.default_rng(ctx.seed)
    mapper = Mapper()
    agent = Agent(rng)
    pool, env = ctx.pool(), ctx.env()
    checks = set(ctx.checks)
    steps = episodes = disconnections = 0
    while steps < ctx.env_steps:
        env.reset(pool.next())
        episodes += 1
        eps = hp["eps0"]                                   # l. 3: epsilon reset each episode
        s = mapper.state(env.cur_cmd)                      # START: nothing observed before command 0
        while not env.done and steps < ctx.env_steps:
            a = agent.act(s, eps)                          # l. 7-9
            _, done, info = env.step(joint_action(env, a))
            steps += 1
            s2 = mapper.state(info["labels"])              # l. 5-6: t' <- MAPPER(F_{i+1})
            r, disconnected = lin_reward(s, s2, info["engaged"], info["exposed"])
            agent.update(s, a, r, s2, disconnected or done or s2 == TERMINAL)    # l. 26-27
            eps = max(eps * hp["rho"], hp["eps_min"])      # l. 28
            s = s2
            if steps in checks:
                ctx.check(steps, Policy(agent.Q.copy(), mapper), agent.Q.copy(), episodes)
            if disconnected:
                disconnections += 1
                break                                      # l. 14: the session ends
    best = ctx.best
    return {"policy": Policy(best["payload"], mapper), "best_step": best["step"],
            "best_validation": best["summary"], "curve": ctx.curve, "episodes": episodes,
            "params": {"q_selected": best["payload"], "q_final": agent.Q},
            "extra": {"disconnections": disconnections, "env_steps_taken": steps,
                      "q_selected_greedy_actions": [int(x) for x in np.argmax(best["payload"], 1)]}}
