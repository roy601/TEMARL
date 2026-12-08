# -*- coding: utf-8 -*-
"""Adapted DRD-PPO (Li, Zhao and Wu 2025, Sci. Rep. 15:16830, DOI 10.1038/s41598-025-00348-0) inside EEMARL
2.0-response.

Kept from the paper: one centralised PPO agent that chooses the whole deception configuration at every step
(Algorithm 1, Eqs. 4, 7); an actor with one hidden layer of 32 units and a softmax output (p. 10); Adam with
learning rate 0.005, discount 0.9, clip 0.2 (text p. 10; Table 2 prints 0.9); the clipped surrogate of Eq. 17 with
no entropy term; GAE advantages (Eqs. 19-20); the squared critic error of Eq. 21; the reward of Eqs. 5-6 with
R1 = 1, minus the cost of the deployment in place (H-honeypot 0.5, F-honeypot 0.1); at most two H-honeypots.

Adapted (REGISTER.md gives the reasons): the paper's network, CVSS attacker and honeypot types do not exist here.
H-honeypot = EEMARL's two high response classes, F-honeypot = the three low classes (same costs). The action is
one softmax over the 897 feasible joint response vectors (one class per defended zone): at most K = 2 high classes
(Eq. 10) and no low class unless a high class is played (Eq. 12), so arbitration never denies a request. The state is the union of EEMARL's four local observations plus the
executed high and low counts / K (Eq. 3's honeypot counts). Every attacker command is one attack: +1 if a
response engaged it, otherwise -1. Details the paper
does not give are EEMARL's: ReLU, orthogonal initialisation, the critic network, GAE lambda 0.95, 10 epochs of one
minibatch, 64 x 64 rollouts, gradient clipping 10, Adam eps 1e-5, advantage normalisation, budget and selection.
"""
from __future__ import annotations

import itertools
import random

import numpy as np
import torch
import torch.nn as nn

from common.core import E, trainer
from eemarl import device as DEV
from eemarl.envs.env import action_costs
from eemarl.envs.rules import ACTIONS, HIGH_TYPES, LOW_TYPES

M = trainer.M                                            # EEMARL's frozen MAPPO helpers (read-only)

NAME = "drdppo"
VERSION = "2.1"                    # 2.1: paper Eq. 12 applied (user 2026-12-09); 2.0 never frozen or run
HP = {
    # Li et al. 2025 (Table 2 and p. 10; R1 recovered from Figs. 5-6 in the D1.0 replication)
    "lr": 0.005, "gamma": 0.9, "clip": 0.2, "hidden": 32, "R1": 1.0, "cost_high": 0.5, "cost_low": 0.1,
    "entropy_coef": 0.0, "max_high": 2, "f_needs_h": True,          # Eq. 10 (alpha = 2) and Eq. 12
    # EEMARL's settings where the paper is silent (trainer.HP / mappo_cmd)
    "activation": "relu", "gae_lambda": 0.95, "ppo_epochs": 10, "n_minibatch": 1, "n_envs": 64,
    "rollout_len": 64, "max_grad_norm": 10.0, "adam_eps": 1e-5, "advantage_norm": True,
    "critic": "EEMARL Critic (LayerNorm, 2 x 128 ReLU, orthogonal init)",
}
CODE_FILES = ("adapted_drdppo/drdppo.py",)

for _k in ("gae_lambda", "ppo_epochs", "n_minibatch", "n_envs", "rollout_len", "max_grad_norm"):
    if HP[_k] != trainer.HP[_k]:                         # the borrowed values must be EEMARL's
        raise RuntimeError(f"HP[{_k!r}] differs from EEMARL's trainer.HP")

HIGH = tuple(ACTIONS.index(n) for n in HIGH_TYPES)      # H-honeypot: high_environment, high_persona
LOW = tuple(ACTIONS.index(n) for n in LOW_TYPES)        # F-honeypot: low_network, lure_credential, lure_file


def joint_actions(max_high: int = HP["max_high"], f_needs_h: bool = HP["f_needs_h"]) -> np.ndarray:
    """Every feasible joint response vector (one class per defended zone), in a fixed order: at most `max_high`
    high classes (Eq. 10) and, with `f_needs_h`, no low class unless some zone plays a high class (Eq. 12: F-honeypots
    only when an H-honeypot exists). 897 vectors (1 + 512 + 384); 1,152 without Eq. 12."""
    rows = []
    for a in itertools.product(range(E.N_ACTIONS), repeat=E.N_AGENTS):
        n_high = sum(x in HIGH for x in a)
        if n_high > max_high or (f_needs_h and n_high == 0 and any(x in LOW for x in a)):
            continue
        rows.append(a)
    return np.asarray(rows, np.int64)


def paper_costs() -> np.ndarray:
    """Per-class deployment cost: H-honeypot 0.5, F-honeypot 0.1, ordinary 0 (Table 2)."""
    c = np.zeros(E.N_ACTIONS, np.float64)
    c[list(HIGH)] = HP["cost_high"]
    c[list(LOW)] = HP["cost_low"]
    return c


class StateEncoder:
    """Eq. 3 filled with what EEMARL's four actors observe together: the four local observations, flattened (each
    zone's current response and engagement, where the last command was seen and its techniques, pending lure,
    compromise, load, time) + the executed H and F counts / K. No history embedding, global state, exposure flag,
    goal progress or future command."""

    def __init__(self, k: int):
        self.k = float(k)
        self.dim = E.N_AGENTS * E.LOCAL_DIM + 2
        self._buf = np.zeros((E.N_AGENTS, E.LOCAL_DIM), np.float32)

    def __call__(self, env, out=None) -> np.ndarray:
        x = np.empty(self.dim, np.float32) if out is None else out
        env.local_obs(out=self._buf)
        x[:-2] = self._buf.reshape(-1)
        d = [int(a) for a in env.decoys]
        x[-2] = sum(a in HIGH for a in d) / self.k
        x[-1] = sum(a in LOW for a in d) / self.k
        return x


def drd_reward(info: dict, costs: np.ndarray) -> float:
    """Eqs. 5-6 per attacker command: +R1 if a response engaged it (the attack hit a deception resource), else
    -R1 (it hit a real asset), minus the cost of the executed configuration in place at that command."""
    r1 = HP["R1"]
    return (r1 if info["engaged"] else -r1) - float(costs[np.asarray(info["executed"], np.int64)].sum())


def _ortho(m: nn.Linear, gain: float) -> nn.Linear:
    nn.init.orthogonal_(m.weight, gain)
    nn.init.zeros_(m.bias)
    return m


def make_actor(state_dim: int, n_actions: int) -> nn.Module:
    """One hidden layer of 32, softmax over the joint actions (as logits); ReLU and init as EEMARL's actor."""
    return nn.Sequential(_ortho(nn.Linear(state_dim, HP["hidden"]), np.sqrt(2)), nn.ReLU(),
                         _ortho(nn.Linear(HP["hidden"], n_actions), 0.01))


def actor_loss(new_lp, old_lp, adv):
    """Eq. 17 (as PPO: the advantage multiplies both terms inside the min), no entropy term; EEMARL's function."""
    return M.clipped_policy_loss(new_lp, old_lp, adv, torch.zeros_like(new_lp), HP["clip"], HP["entropy_coef"])


def critic_loss(v, ret):
    """Eq. 21 with the square (the printed equation omits it)."""
    return ((v - ret) ** 2).mean()


def gae(rewards, done, values, last_value):
    """Eqs. 19-20 with EEMARL's compute_gae (episodes end at their last command; rollouts bootstrap)."""
    adv, ret = M.compute_gae(rewards, done, values[..., None], last_value[..., None], HP["gamma"], HP["gae_lambda"])
    return adv[..., 0], ret[..., 0]


def _state(m: nn.Module) -> dict:
    return {k: v.detach().cpu().clone() for k, v in m.state_dict().items()}


class Policy:
    """Deployment: the most probable joint response vector (greedy, as EEMARL's MAPPO is evaluated)."""

    def __init__(self, actor_state: dict, k: int):
        self.actions = joint_actions()
        self.enc = StateEncoder(k)
        self.actor = make_actor(self.enc.dim, len(self.actions))
        self.actor.load_state_dict(actor_state)
        self.actor.eval()
        self._x = np.zeros(self.enc.dim, np.float32)

    @torch.no_grad()
    def __call__(self, env):
        x = torch.from_numpy(self.enc(env, self._x))
        return self.actions[int(torch.argmax(self.actor(x)))].tolist()


def _seed_all(seed: int):
    random.seed(seed)
    np.random.seed(seed % (2 ** 32))
    torch.manual_seed(seed)


def train(ctx):
    """Algorithm 1 on EEMARL's training runs for ctx.env_steps environment steps (64 episodes x 64 steps per
    update); EEMARL's selection rule at ctx.checks."""
    DEV.configure("cpu", 1)
    _seed_all(ctx.seed)
    k = int(ctx.cfg.k_capacity)
    if k != HP["max_high"]:
        raise RuntimeError(f"EEMARL K = {k}, but the paper's H-honeypot limit is {HP['max_high']}")
    costs = paper_costs()
    if not np.array_equal(costs, action_costs(ctx.rules)):
        raise RuntimeError("the paper's H/F costs differ from EEMARL's response costs")
    actions = joint_actions()
    enc = StateEncoder(k)
    actor, critic = make_actor(enc.dim, len(actions)), M.Critic(enc.dim)
    opt_a = torch.optim.Adam(actor.parameters(), lr=HP["lr"], eps=HP["adam_eps"])
    opt_c = torch.optim.Adam(critic.parameters(), lr=HP["lr"], eps=HP["adam_eps"])

    T, N = HP["rollout_len"], HP["n_envs"]
    n_updates = ctx.env_steps // (T * N)
    if n_updates * T * N != ctx.env_steps:
        raise RuntimeError("the budget is not a whole number of updates")
    checks = set(ctx.checks)
    pool = ctx.pool()
    envs = [ctx.env() for _ in range(N)]
    for e in envs:
        e.reset(pool.next())
    obs = np.stack([enc(e) for e in envs])
    started, finished, denied, steps = N, 0, 0, 0
    log = []

    for upd in range(1, n_updates + 1):
        bS = np.zeros((T, N, enc.dim), np.float32)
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
                bV[t] = critic(x).numpy()
                for i, e in enumerate(envs):
                    _, done, info = e.step(actions[bA[t, i]].tolist())
                    bR[t, i] = drd_reward(info, costs)
                    denied += info["denied"]
                    if done:
                        bD[t, i] = 1.0
                        finished += 1
                        e.reset(pool.next())
                        started += 1
                    enc(e, obs[i])
                steps += N
            v_last = critic(torch.from_numpy(obs)).numpy()
        adv, ret = gae(bR, bD, bV, v_last)

        S = torch.from_numpy(bS.reshape(T * N, -1))
        A = torch.from_numpy(bA.reshape(-1))
        LP = torch.from_numpy(bLP.reshape(-1))
        R = torch.from_numpy(ret.reshape(-1))
        ADV = torch.from_numpy(adv.reshape(-1))
        ADV = (ADV - ADV.mean()) / (ADV.std() + 1e-8)
        ent = kl = cf = 0.0
        n_mb = 0
        for _ in range(HP["ppo_epochs"]):
            for ix in trainer.minibatches(torch.randperm(T * N), HP["n_minibatch"]):
                dist = torch.distributions.Categorical(logits=actor(S[ix]))
                new_lp = dist.log_prob(A[ix])
                loss_a = actor_loss(new_lp, LP[ix], ADV[ix])
                opt_a.zero_grad(set_to_none=True)
                loss_a.backward()
                nn.utils.clip_grad_norm_(actor.parameters(), HP["max_grad_norm"])
                opt_a.step()
                loss_c = critic_loss(critic(S[ix]), R[ix])
                opt_c.zero_grad(set_to_none=True)
                loss_c.backward()
                nn.utils.clip_grad_norm_(critic.parameters(), HP["max_grad_norm"])
                opt_c.step()
                with torch.no_grad():
                    ent += float(dist.entropy().mean())
                    kl += float((LP[ix] - new_lp).mean())
                    cf += float(((torch.exp(new_lp - LP[ix]) - 1.0).abs() > HP["clip"]).float().mean())
                n_mb += 1
        log.append([upd, ent / n_mb, kl / n_mb, cf / n_mb, float(bR.mean())])

        step = upd * T * N
        if step in checks:
            st = _state(actor)
            ctx.check(step, Policy(st, k), st, started)

    best = ctx.best
    sel = {f"actor_selected__{n.replace('.', '_')}": v.numpy() for n, v in best["payload"].items()}
    flat = torch.cat([p.detach().reshape(-1) for p in actor.parameters()]).numpy()
    return {"policy": Policy(best["payload"], k), "best_step": best["step"], "best_validation": best["summary"],
            "curve": ctx.curve, "episodes": started,
            "params": {**sel, "actor_final_flat": flat},
            "extra": {"n_joint_actions": int(len(actions)), "env_steps_taken": steps, "updates": n_updates,
                      "episodes_finished": finished, "denied_requests": int(denied),
                      "update_log_columns": ["update", "entropy", "approx_kl", "clip_frac", "mean_reward"],
                      "update_log": log}}
