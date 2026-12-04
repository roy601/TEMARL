# -*- coding: utf-8 -*-
"""DRD-PPO (Li, Zhao & Wu 2025, Sci. Rep. 15:16830) adapted to TEMARL's frozen deception environment
(CAM-LDS D1.0 and CasinoLimit CL-D1.0).

Kept from the paper: one centralised PPO agent that chooses the whole deception deployment; actor and critic
with one hidden layer of 32 units and a softmax output; Adam lr 0.005; discount 0.9; clip 0.2; reward =
+R1 when the attack hits a deception resource, -R1 when it hits a real asset, minus the deployment cost of
high-interaction (0.5) and low-interaction (0.1) resources (Eqs. 5-6, Table 2). R1 = 1 and "cost charged for
the deployment at the attack" were recovered from the paper's Figs. 5-6 (reproductions/li2025_drdppo, A13).
PPO details the paper does not give (activation, GAE, epochs, batch, gradient clipping, critic)
are TEMARL's own MAPPO settings, as the adapted-baseline rule requires (THESIS_DECISIONS.md, 2026-12-03).

Changed for the shared environment: the paper's network, CVSS attacker and honeypot types do not exist here.
Every attacker command is one attack; the deployment is one of TEMARL's 171 legal joint actions (at most
K = 2 decoys over the four defended zones); the state is everything TEMARL's four agents observe together,
without the history embedding h. See ADAPTATION_REGISTER.md for every component.
"""
from __future__ import annotations

import itertools
import random
from dataclasses import dataclass

import numpy as np
import torch
import torch.nn as nn


VERSION = "1.0"

PAPER_HP = {
    "lr": 0.005,            # Table 2 / text (actor and critic)
    "gamma": 0.9,           # Table 2
    "clip": 0.2,            # text p. 10 (Table 2 prints 0.9: paper inconsistency 4; 0.2 used, as in our replication)
    "hidden": 32,           # Table 2: one hidden layer of 32, softmax output
    "R1": 1.0,              # recovered from Figs. 5-6 (replication A13, D1): reward + cost = 0.996 / 0.997
    "cost_high": 0.5,       # Table 2: H-honeypot (high interaction)
    "cost_low": 0.1,        # Table 2: F-honeypot (low interaction)
    "entropy_coef": 0.0,    # Eq. 17: the actor loss has no entropy term (our replication's reading, A9)
}
# Not published by the paper -> TEMARL's declared MAPPO settings (adapted-baseline rule, THESIS_DECISIONS 2026-12-03;
# camlds_real_full_arch/mappo_cmd.py HP). Everything here is TEMARL's value, not a choice made for this baseline.
ASSUMED_HP = {
    "activation": "relu",       # TEMARL actor/critic
    "gae_lambda": 0.95,         # TEMARL
    "epochs": 10,               # TEMARL ppo_epochs, one minibatch
    "n_envs": 64,               # TEMARL rollout: 64 parallel episodes ...
    "rollout_len": 64,          # ... x 64 steps = 4,096 steps per update
    "max_grad_norm": 10.0,      # TEMARL
    "adam_eps": 1e-5,           # TEMARL
    "advantage_norm": True,     # TEMARL
    "critic": "LayerNorm, 2 x 128 ReLU, orthogonal init",   # TEMARL critic (paper: critic not described)
}

# Paper resource types -> TEMARL D3FEND decoys, declared before any run.
# High interaction (H-honeypot, a cloned server the attacker can work inside): a whole decoy host or environment.
# Low interaction (F-honeypot, fake traffic / artefacts that point the attacker elsewhere): lures and artefacts.
HIGH = ("decoy_network_resource", "decoy_environment")
LOW = ("decoy_credential", "decoy_file", "decoy_persona")


def joint_actions(E, k: int) -> np.ndarray:
    """Every four-zone joint action with at most k non-null decoys, in a fixed order (171 for k = 2)."""
    rows = [a for a in itertools.product(range(E.N_ACTIONS), repeat=E.N_AGENTS)
            if sum(x != E.NULL for x in a) <= k]
    return np.asarray(rows, np.int64)


def action_costs(E) -> np.ndarray:
    """Cost of one decoy of each TEMARL action (null = 0)."""
    c = np.zeros(E.N_ACTIONS, np.float32)
    for name in HIGH:
        c[E.ACTIONS.index(name)] = PAPER_HP["cost_high"]
    for name in LOW:
        c[E.ACTIONS.index(name)] = PAPER_HP["cost_low"]
    if c[E.NULL] != 0 or (c[np.arange(E.N_ACTIONS) != E.NULL] == 0).any():
        raise RuntimeError("every non-null TEMARL action needs a declared paper resource type")
    return c


class StateEncoder:
    """Paper Eq. 3 (deployment counts, targets, node states), filled with what TEMARL's agents observe together.

    = TEMARL's four local observations, flattened (where the last command was seen and its techniques, each
      zone's decoy and engagement, a pending lure, each defended zone's compromise, load, time),
    + the paper's two counts (high- and low-interaction resources deployed, divided by K).
    No history embedding h, no global state, no exposure flag, no goal progress, no future command."""

    def __init__(self, E, k: int):
        self.E, self.k = E, float(k)
        names = list(E.ACTIONS)
        self.high = np.asarray([names.index(n) for n in HIGH])
        self.low = np.asarray([names.index(n) for n in LOW])
        self.dim = E.N_AGENTS * E.LOCAL_DIM + 2
        self._buf = np.zeros((E.N_AGENTS, E.LOCAL_DIM), np.float32)

    def __call__(self, env) -> np.ndarray:
        o = env.local_obs(self._buf).ravel()
        d = env.decoys
        counts = np.asarray([np.isin(d, self.high).sum(), np.isin(d, self.low).sum()], np.float32) / self.k
        return np.concatenate([o, counts]).astype(np.float32)


def drd_reward(info: dict, joint: np.ndarray, costs: np.ndarray) -> float:
    """Eqs. 5-6 per attacker command: +R1 if a decoy engaged it (the attack hit a deception resource), else -R1
    (it hit a real asset), minus the cost of the deployment in place at that attack."""
    r1 = PAPER_HP["R1"]
    return (r1 if info["engaged"] else -r1) - float(costs[joint].sum())


def _ortho(m: nn.Linear, gain: float) -> nn.Linear:
    nn.init.orthogonal_(m.weight, gain)
    nn.init.zeros_(m.bias)
    return m


def make_nets(state_dim: int, n_actions: int):
    """Actor: the paper's one hidden layer of 32 and a softmax output (ReLU from TEMARL). Critic: TEMARL's."""
    h = PAPER_HP["hidden"]
    actor = nn.Sequential(_ortho(nn.Linear(state_dim, h), np.sqrt(2)), nn.ReLU(),
                          _ortho(nn.Linear(h, n_actions), 0.01))
    critic = nn.Sequential(nn.LayerNorm(state_dim),
                           _ortho(nn.Linear(state_dim, 128), np.sqrt(2)), nn.ReLU(),
                           _ortho(nn.Linear(128, 128), np.sqrt(2)), nn.ReLU(),
                           _ortho(nn.Linear(128, 1), 1.0))
    return actor, critic


class DRDPPOPolicy:
    """Deployment: the most probable configuration (greedy, as TEMARL's MAPPO is evaluated)."""

    def __init__(self, E, actor_state: dict, k: int):
        self.E = E
        self.actions = joint_actions(E, k)
        self.state = StateEncoder(E, k)
        self.actor, _ = make_nets(self.state.dim, len(self.actions))
        self.actor.load_state_dict(actor_state)
        self.actor.eval()

    @torch.no_grad()
    def __call__(self, env):
        logits = self.actor(torch.from_numpy(self.state(env)))
        return self.actions[int(torch.argmax(logits))].tolist()


def _seed_all(seed: int):
    random.seed(seed)
    np.random.seed(seed % (2 ** 32))
    torch.manual_seed(seed)


def _cpu_state(m: nn.Module) -> dict:
    return {k: v.detach().cpu().clone() for k, v in m.state_dict().items()}


@dataclass
class TrainResult:
    actor_state: dict
    critic_state: dict
    best_step: int
    best_val: dict
    curve: list
    episodes: int
    updates: int


def gae(rewards, done, values, last_value):
    """TEMARL's compute_gae (episodes end at their last command; rollouts bootstrap from the critic)."""
    gamma, lam = PAPER_HP["gamma"], ASSUMED_HP["gae_lambda"]
    adv = np.zeros_like(values)
    carry = np.zeros_like(last_value)
    for t in reversed(range(len(rewards))):
        nxt = last_value if t == len(rewards) - 1 else values[t + 1]
        live = 1.0 - done[t]
        carry = rewards[t] + gamma * nxt * live - values[t] + gamma * lam * live * carry
        adv[t] = carry
    return adv, adv + values


def ppo_update(actor, critic, opt_a, opt_c, S, A, LP, adv, ret):
    """Clipped surrogate (Eq. 17, with the advantage inside the min; no entropy term, as Eq. 17); squared critic
    error (Eq. 21). One minibatch, TEMARL's epochs and gradient clipping."""
    clip, hp = PAPER_HP["clip"], ASSUMED_HP
    adv = (adv - adv.mean()) / (adv.std() + 1e-8)
    for _ in range(hp["epochs"]):
        dist = torch.distributions.Categorical(logits=actor(S))
        ratio = torch.exp(dist.log_prob(A) - LP)
        loss_a = (-torch.min(ratio * adv, ratio.clamp(1 - clip, 1 + clip) * adv).mean()
                  - PAPER_HP["entropy_coef"] * dist.entropy().mean())
        opt_a.zero_grad(set_to_none=True)
        loss_a.backward()
        nn.utils.clip_grad_norm_(actor.parameters(), hp["max_grad_norm"])
        opt_a.step()
        loss_c = ((critic(S).squeeze(-1) - ret) ** 2).mean()
        opt_c.zero_grad(set_to_none=True)
        loss_c.backward()
        nn.utils.clip_grad_norm_(critic.parameters(), hp["max_grad_norm"])
        opt_c.step()
    return float(dist.entropy().mean())


def train(E, evaluate, summary, train_runs, val_specs, cfg, seed: int, env_steps: int, max_steps: int,
          n_checks: int = 10) -> TrainResult:
    """TEMARL's schedule: env_steps // (64 x 64) updates of 4,096 steps each (1,998,848 steps for 2M, the same
    count as TEMARL); validation E1 at ten evenly spaced updates; the actor with the best validation E1 is kept
    (first maximum wins). Test data are never read here."""
    _seed_all(seed)
    hp = ASSUMED_HP
    k = int(cfg.k_capacity)
    actions = joint_actions(E, k)
    costs = action_costs(E)
    state = StateEncoder(E, k)
    actor, critic = make_nets(state.dim, len(actions))
    opt_a = torch.optim.Adam(actor.parameters(), lr=PAPER_HP["lr"], eps=hp["adam_eps"])
    opt_c = torch.optim.Adam(critic.parameters(), lr=PAPER_HP["lr"], eps=hp["adam_eps"])
    pool = E.ReplayPool(train_runs, seed=900_000 + seed, meta=E.scenario_metadata(cfg.goals))
    T, N = hp["rollout_len"], hp["n_envs"]
    envs = [E.CommandEngagementEnv(cfg, max_steps).reset(pool.next()) for _ in range(N)]
    n_updates = max(1, env_steps // (T * N))
    eval_at = {int(round(n_updates * c / n_checks)) for c in range(1, n_checks + 1)}
    episodes = N
    curve, recent = [], []
    best = {"E1": -np.inf, "actor": None, "critic": None, "step": 0, "summary": None}
    obs = np.stack([state(e) for e in envs])

    for upd in range(1, n_updates + 1):
        bS = np.zeros((T, N, state.dim), np.float32)
        bA = np.zeros((T, N), np.int64)
        bLP = np.zeros((T, N), np.float32)
        bV = np.zeros((T, N), np.float32)
        bR = np.zeros((T, N), np.float32)
        bD = np.zeros((T, N), np.float32)
        with torch.no_grad():
            for t in range(T):
                bS[t] = obs
                x = torch.from_numpy(obs)
                dist = torch.distributions.Categorical(logits=actor(x))
                a = dist.sample()
                bA[t], bLP[t] = a.numpy(), dist.log_prob(a).numpy()
                bV[t] = critic(x).squeeze(-1).numpy()
                for i, e in enumerate(envs):
                    joint = actions[bA[t, i]]
                    _, done, info = e.step(joint.tolist())
                    bR[t, i] = drd_reward(info, joint, costs)
                    if done:
                        bD[t, i] = 1.0
                        recent.append(e.dwell)
                        e.reset(pool.next())
                        episodes += 1
                    obs[i] = state(e)
            v_last = critic(torch.from_numpy(obs)).squeeze(-1).numpy()
        adv, ret = gae(bR, bD, bV, v_last)
        entropy = ppo_update(actor, critic, opt_a, opt_c, torch.from_numpy(bS.reshape(T * N, -1)),
                             torch.from_numpy(bA.reshape(-1)), torch.from_numpy(bLP.reshape(-1)),
                             torch.from_numpy(adv.reshape(-1)), torch.from_numpy(ret.reshape(-1)))
        if upd in eval_at:
            pol = DRDPPOPolicy(E, _cpu_state(actor), k)
            sm = summary(evaluate(pol, val_specs, cfg, max_steps))
            curve.append({"update": upd, "step": upd * T * N, "val_E1": sm["E1"], "val_P1": sm["P1"],
                          "episodes": episodes, "train_dwell": float(np.mean(recent[-400:])) if recent else 0.0,
                          "policy_entropy": entropy})
            if sm["E1"] > best["E1"]:
                best = {"E1": sm["E1"], "actor": _cpu_state(actor), "critic": _cpu_state(critic),
                        "step": upd * T * N, "summary": sm}
    if best["actor"] is None:
        raise RuntimeError("training completed without a validation checkpoint")
    return TrainResult(best["actor"], best["critic"], best["step"], best["summary"], curve, episodes, n_updates)
