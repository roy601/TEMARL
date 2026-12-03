# -*- coding: utf-8 -*-
"""Adapted Lin et al. 2026 (IEEE TMLCN, DOI 10.1109/TMLCN.2026.3684465) inside TEMARL's environment.

Kept from the paper (Algorithm 1, Sec. V-B): tabular Q-learning; the state is the attacker's current
ATT&CK tactic; epsilon-greedy action choice with epsilon reset to eps0 at each episode and decayed by rho
after every step; the Bellman update y = r + gamma * max_a' Q[t', a'] (no bootstrap at a terminal state);
the reward shaping (-5 on disconnection, |T|+1 at the final tactic, index(t')+1 for progress to a
deeper tactic, 1 to sustain); the defaults alpha 1e-4, gamma 0.90, eps0 0.8, eps_min 0.01, rho 0.95.

Adapted (declared in README.md): enterprise ATT&CK tactics in kill-chain order instead of ATT&CK for
ICS; a command with several tactics takes its deepest one; the action is one of TEMARL's decoy types
(or none) in the zone where the attacker was last seen; "disconnection" = the deception being exposed;
a command that no decoy engaged gives no reward (it never touched the honeypot); reaching the final
tactic gives |T|+1 without bootstrap but does not end the episode (the recorded attacker continues).
"""
from __future__ import annotations

import copy

import numpy as np

# Enterprise ATT&CK tactics in kill-chain order (as d1_data.TACTIC_SLUGS)
TACTIC_ORDER = ("reconnaissance", "resource-development", "initial-access", "execution", "persistence",
                "privilege-escalation", "defense-evasion", "credential-access", "discovery",
                "lateral-movement", "collection", "command-and-control", "exfiltration", "impact")
TACTIC_INDEX = {t: i for i, t in enumerate(TACTIC_ORDER)}
N_TACTICS = len(TACTIC_ORDER)
START = 0                          # state before the first command (Lin: "start at initial tactic")
N_STATES = N_TACTICS + 1           # state k + 1 = tactic k
TERMINAL = N_TACTICS               # state of the final tactic (impact), Lin's tau_T

VERSION = "1.1"   # 1.0 (run 2026-12-03) superseded: progress reward off by one; training stopped at impact
HP = {"alpha": 1e-4, "gamma": 0.90, "eps0": 0.8, "eps_min": 0.01, "rho": 0.95}   # Lin et al., Sec. VI


def _slug(name: str) -> str:
    return name.strip().lower().replace("&", "and").replace("_", "-").replace(" ", "-")


def label_tactics(E) -> np.ndarray:
    """Tactic index of every label of the loaded world's env_cmd (each technique has one tactic in the
    frozen vocabulary; CasinoLimit's world supplies the same field)."""
    out = []
    for t in E.LABELS:
        info = E.TECHNIQUES[t]
        tac = info.get("tactic") if isinstance(info, dict) else None
        if tac is None:
            from vocab_v2 import tactic_of
            tac = tactic_of(info["id"])
        k = _slug(tac)
        if k not in TACTIC_INDEX:
            raise ValueError(f"{t}: tactic {tac!r} is not an enterprise ATT&CK tactic")
        out.append(TACTIC_INDEX[k])
    return np.asarray(out, np.int64)


class Mapper:
    """Lin's MAPPER: a command -> its tactic state. Deepest tactic of the command's labels."""

    def __init__(self, E):
        self.tac = label_tactics(E)

    def state(self, labels) -> int:
        if not labels:
            return START
        return 1 + int(self.tac[list(labels)].max())


def lin_reward(prev_state: int, new_state: int, engaged: bool, exposed: bool):
    """(reward, disconnected) per Algorithm 1 lines 13 and 18-24, mapped to TEMARL's events.

    Tactics are numbered from 1 as in the paper (tau_1 ... tau_T), so state k = tactic k and index(t') = k;
    then the terminal bonus |T| + 1 equals index(tau_T) + 1, as Algorithm 1 implies."""
    if exposed:
        return -5.0, True                                  # disconnection / detection penalty (l. 13)
    if not engaged:
        return 0.0, False                                  # the honeypot was not involved (assumed)
    if new_state == TERMINAL:
        return float(N_TACTICS + 1), False                 # full kill-chain coverage: |T| + 1 (l. 19)
    if new_state > prev_state:
        return float(new_state + 1), False                 # index(t') + 1 (l. 21)
    return 1.0, False                                      # sustain the engagement (l. 23)


class LinAgent:
    def __init__(self, n_actions: int, rng: np.random.Generator, hp: dict = HP):
        self.hp = dict(hp)
        self.Q = np.zeros((N_STATES, n_actions), np.float64)
        self.rng = rng

    def act(self, s: int, eps: float) -> int:
        if self.rng.random() < eps:
            return int(self.rng.integers(self.Q.shape[1]))
        return int(np.argmax(self.Q[s]))                   # ties: the first (index 0 = no decoy)

    def update(self, s, a, r, s2, terminal):
        y = r if terminal else r + self.hp["gamma"] * self.Q[s2].max()
        self.Q[s, a] += self.hp["alpha"] * (y - self.Q[s, a])


def joint_action(E, env, a: int):
    """Lin's single honeypot -> TEMARL: decoy type `a` in the zone where the attacker was last seen; no
    decoy before the first command (the entry zone is not observable, as in D1.0's greedy policy) and
    none if that position has no agent."""
    acts = [E.NULL] * E.N_AGENTS
    if not env.cur_cmd:
        return acts
    ag = E.ZONE_AGENT.get(env.zone)
    if ag is not None:
        acts[ag] = int(a)
    return acts


class LinPolicy:
    """Deployment: the greedy action of the learned table (epsilon = 0)."""

    def __init__(self, E, Q, mapper: Mapper):
        self.E, self.Q, self.mapper = E, Q, mapper

    def __call__(self, env):
        return joint_action(self.E, env, int(np.argmax(self.Q[self.mapper.state(env.cur_cmd)])))


def train(E, evaluate, summary, train_runs, val_specs, cfg, seed: int, env_steps: int, max_steps: int,
          n_checks: int = 10):
    """Lin's Algorithm 1 over TEMARL's training runs, for `env_steps` environment steps. The table kept is
    the one with the best validation E1 at `n_checks` evenly spaced checks (TEMARL's selection rule)."""
    rng = np.random.default_rng(seed)
    mapper = Mapper(E)
    agent = LinAgent(E.N_ACTIONS, rng)
    pool = E.ReplayPool(train_runs, seed=900_000 + seed, meta=E.scenario_metadata(cfg.goals))
    env = E.CommandEngagementEnv(cfg, max_steps)
    checks = sorted({int(round(env_steps * k / n_checks)) for k in range(1, n_checks + 1)})
    hp = agent.hp
    steps, episodes, curve = 0, 0, []
    best = {"E1": -np.inf, "Q": None, "step": 0, "summary": None}
    def check():
        sm = summary(evaluate(LinPolicy(E, agent.Q.copy(), mapper), val_specs, cfg, max_steps))
        curve.append({"step": steps, "val_E1": sm["E1"], "val_P1": sm["P1"], "episodes": episodes})
        if sm["E1"] > best["E1"]:
            best.update({"E1": sm["E1"], "Q": agent.Q.copy(), "step": steps, "summary": sm})

    while steps < env_steps:
        env.reset(pool.next())
        episodes += 1
        eps = hp["eps0"]                                       # Alg. 1 l. 3: epsilon reset each episode
        # The first packet arrives before the honeypot can act (no command seen yet, no decoy: the
        # same rule as LinPolicy). It is Alg. 1 l. 5 "receive packet", not a decision: no update.
        env.step(joint_action(E, env, E.NULL))
        steps += 1
        s = mapper.state(env.cur_cmd)                          # Alg. 1 l. 6: t <- MAPPER(F_i)
        if steps in checks:
            check()
        while not env.done and steps < env_steps:
            a = agent.act(s, eps)
            _, done, info = env.step(joint_action(E, env, a))
            steps += 1
            s2 = mapper.state(info["labels"])
            r, disconnected = lin_reward(s, s2, info["engaged"], info["exposed"])
            # no bootstrap at the final tactic (Alg. 1 l. 26), on disconnection or at the end of the run
            agent.update(s, a, r, s2, disconnected or done or s2 == TERMINAL)
            eps = max(eps * hp["rho"], hp["eps_min"])
            s = s2
            if steps in checks:
                check()
            if disconnected:
                break                                          # Alg. 1 l. 14: the session ends here
            # Reaching the final tactic does not end the episode: in TEMARL's environment the recorded
            # attacker continues, and Lin must act at test time in every state it meets (declared).
    return {"Q": best["Q"], "best_step": best["step"], "best_val": best["summary"], "curve": curve,
            "episodes": episodes, "final_Q": agent.Q, "mapper": mapper}
