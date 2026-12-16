# -*- coding: utf-8 -*-
"""Adapted D3O-IIoT version 2.1: version 2.0 (d3o.py, frozen 2026-12-09, unchanged) with ONE correction.

The correction (found in review, 2026-12-12; REGISTER.md "Version 2.1"):
Version 2.0 forces no-op where the last-seen zone has no honeypot (zone 0; about 1/3 of training decisions), but
its TD target took the target network's max over all five decisions at the next state. In such a state only
no-op can be executed, so the other four Q-values are never trained there and only add an upward bias to the
target. The paper's Eq. 14 is a max over the decisions the agent can take; in the paper every decision can always
be taken, so the paper never meets this case. Version 2.1 stores the next state's executable decisions with each
transition and takes the max over those only (standard invalid-action masking). Everything else is version 2.0:
network, state, reward, controller, TTLs, action mapping, hyper-parameters, exploration, deployment policy.

Results go to results/d3o_iiot_v2_1/ (a new method name), so version 2.0's frozen code and its 320 cells stay
as they are.
"""
from __future__ import annotations

import copy

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from adapted_d3o import d3o as V20
from adapted_d3o.d3o import (PAPER_ACTIONS, NO_OP, DuelingDQN, State22, Controller, Policy, available,  # noqa: F401
                             d3o_reward, greedy, parameter_count, _state, _seed_all)
from common.core import trainer
from eemarl import device as DEV

NAME = "d3o_iiot_v2_1"
VERSION = "2.1"                    # 2.1: next-state max over executable decisions only (2.0 otherwise unchanged)
CODE_FILES = ("adapted_d3o/d3o.py", "adapted_d3o/d3o_v2_1.py")
HP = {**V20.HP, "next_state_max": "executable decisions only"}
N_ACTIONS = len(PAPER_ACTIONS)
if HP["discount"] != trainer.HP["gamma"]:
    raise RuntimeError("the discount must be EEMARL's (trainer.HP['gamma'])")


def executable_mask(allowed: np.ndarray) -> np.ndarray:
    """Boolean mask over the five decisions; no-op is always executable."""
    m = np.zeros(N_ACTIONS, bool)
    m[np.asarray(allowed, np.int64)] = True
    if not m[NO_OP]:
        raise RuntimeError("no-op must always be executable")
    return m


class ReplayBuffer(V20.ReplayBuffer):
    """Version 2.0's uniform replay (same capacity, same sampling draws) plus the next state's executable mask."""

    def __init__(self, capacity: int, dim: int = 22):
        super().__init__(capacity, dim)
        self.m2 = np.ones((capacity, N_ACTIONS), bool)

    def add(self, s, a, r, s2, d, m2):
        self.m2[self.i] = m2                              # before super() moves the write position
        super().add(s, a, r, s2, d)

    def sample(self, n: int, rng: np.random.Generator):
        ix = rng.integers(self.n, size=n)
        return (torch.from_numpy(self.s[ix]), torch.from_numpy(self.a[ix]), torch.from_numpy(self.r[ix]),
                torch.from_numpy(self.s2[ix]), torch.from_numpy(self.d[ix]), torch.from_numpy(self.m2[ix]))


def td_update(online, target, opt, batch):
    """Version 2.0's update (Eqs. 14-15, clipping 1.0, soft target) with the next-state max over executable
    decisions only."""
    s, a, r, s2, d, m2 = batch
    if not bool(m2.any(dim=1).all()):
        raise RuntimeError("a next state with no executable decision")
    with torch.no_grad():
        q2 = target(s2).masked_fill(~m2, float("-inf")).max(dim=1).values
        y = r + HP["discount"] * (1.0 - d) * q2
    q = online(s).gather(1, a[:, None]).squeeze(1)
    loss = F.mse_loss(q, y)
    opt.zero_grad(set_to_none=True)
    loss.backward()
    nn.utils.clip_grad_norm_(online.parameters(), HP["grad_clip"])
    opt.step()
    with torch.no_grad():                                 # Eq. 15, all tensors at once
        tps = list(target.parameters())
        torch._foreach_mul_(tps, 1.0 - HP["target_tau"])
        torch._foreach_add_(tps, list(online.parameters()), alpha=HP["target_tau"])
    return float(loss)


def train(ctx):
    """Version 2.0's Algorithm 1 loop; the only differences are marked "v2.1"."""
    DEV.configure("cpu", 1)
    _seed_all(ctx.seed)
    rng = np.random.default_rng(ctx.seed)
    online = DuelingDQN()
    if parameter_count(online) != 15_558:
        raise RuntimeError(f"D3O has {parameter_count(online)} parameters; the paper states 15,558")
    target = copy.deepcopy(online).eval()
    opt = torch.optim.Adam(online.parameters(), lr=HP["lr"], eps=HP["adam_eps"], foreach=True)
    replay = ReplayBuffer(HP["replay_capacity"])          # v2.1: also stores the next state's mask
    enc, ctrl = State22(), Controller()
    pool, env = ctx.pool(), ctx.env()
    checks = set(ctx.checks)
    eps = HP["epsilon_start"]
    steps = episodes = updates = denied = forced = masked_next = 0
    counts = np.zeros(N_ACTIONS, np.int64)
    loss_sum, loss_n, rew_sum = 0.0, 0, 0.0
    log = []
    while steps < ctx.env_steps:
        env.reset(pool.next())                            # Alg. 1 l. 8
        ctrl.reset()
        episodes += 1
        s = enc(env, ctrl)                                # l. 9: the reset state (before command 0)
        while not env.done and steps < ctx.env_steps:
            allowed = available(env)
            forced += int(len(allowed) == 1)
            if rng.random() < eps:                        # l. 11, Eq. 16
                a = int(allowed[int(rng.integers(len(allowed)))])
            else:
                a = greedy(online, s, allowed)
            _, done, info = env.step(ctrl.act(env, a))    # l. 12
            ctrl.tick()                                   # l. 17: TTLs (Eq. 23)
            s2 = enc(env, ctrl)                           # l. 16
            r = d3o_reward(env, info, a)                  # l. 14-15
            m2 = executable_mask(available(env))          # v2.1: what can be done at s2 (past-only, as `allowed`)
            masked_next += int(not m2.all())
            replay.add(s, a, r, s2, float(done), m2)      # l. 18
            steps += 1
            counts[a] += 1
            denied += info["denied"]
            rew_sum += r
            if len(replay) >= HP["batch_size"]:           # l. 19-23
                loss_sum += td_update(online, target, opt, replay.sample(HP["batch_size"], rng))
                loss_n += 1
                updates += 1
            s = s2                                        # l. 25
            if steps in checks:
                st = _state(online)
                ctx.check(steps, Policy(st), st, episodes)
                log.append([steps, episodes, updates, eps, loss_sum / max(loss_n, 1), rew_sum / steps])
                loss_sum, loss_n = 0.0, 0
        eps = max(HP["epsilon_min"], HP["epsilon_decay"] * eps)      # l. 28: after each episode

    best = ctx.best
    sel = {f"q_selected__{n.replace('.', '_')}": v.numpy() for n, v in best["payload"].items()}
    flat = torch.cat([p.detach().reshape(-1) for p in online.parameters()]).numpy()
    return {"policy": Policy(best["payload"]), "best_step": best["step"], "best_validation": best["summary"],
            "curve": ctx.curve, "episodes": episodes,
            "params": {**sel, "q_final_flat": flat},
            "extra": {"env_steps_taken": steps, "updates": updates, "epsilon_final": eps,
                      "denied_requests": int(denied), "forced_noop_decisions": int(forced),
                      "masked_next_states": int(masked_next),
                      "training_decisions": dict(zip(PAPER_ACTIONS, counts.tolist())),
                      "check_log_columns": ["env_steps", "episodes", "updates", "epsilon", "mean_td_loss",
                                            "mean_reward_so_far"],
                      "check_log": log}}
