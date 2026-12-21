# -*- coding: utf-8 -*-
"""Parallel bundles, one PPO rollout, and the three ways to turn it into an advantage.

  gae  v.1's generalised advantage estimate (lambda 0.95): the same team reward for all four honeypots.
  td   one-step advantage r + gamma V(s') - V(s): the control for "no lambda tail" in `cf`.
  cf   counterfactual credit of honeypot i in tick t:
           C = [r + gamma V_i(s')] - [r_cf + gamma V_i(s'_cf)]
       where the second branch is the same tick, replayed by the simulator with the same pre-drawn uniforms, in
       which i answers `ordinary`, honeypots that spoke before i keep their responses and honeypots that speak
       after i decide again with the same uniforms. C is exactly 0 when i answered `ordinary` or when no executed
       response changes. If the two branches leave every attack in the same state, the continuation is the same
       and only the reward difference counts; the critic is asked only about real differences.
The critic's regression targets are the GAE returns in every case.
"""
from __future__ import annotations

import numpy as np
import torch

from mf_actor import ANN_DIM, counterfactuals, decide
from mf_adapter import FrontAdapter, attack_state, critic_dim
from mf_common import A, AD, H_DIM, M, N_SLOTS, WORLD

CREDITS = ("gae", "td", "cf")
VALUE_BATCH = 16384


class VecFronts:
    """n parallel bundles; a finished bundle is replaced by the next training bundle at once (as v.1)."""

    def __init__(self, n, cfg, source, recent_fn=None, crules=WORLD, penalty=None):
        kw = {} if penalty is None else {"penalty": penalty}
        self.envs = [FrontAdapter(cfg, crules, recent_fn, **kw) for _ in range(n)]
        self.shadow = FrontAdapter(cfg, crules, recent_fn, **kw)
        self.source = source
        self.base_costs = self.envs[0].env.costs.copy()
        self.set_cost_factor(1.0)
        for e in self.envs:
            e.reset(*source.next())

    def set_cost_factor(self, c: float):
        for e in self.envs:
            e.env.costs = self.base_costs * c
        self.cost_factor = float(c)

    def critic_input(self, centralised):
        return np.concatenate([e.critic_input(centralised) for e in self.envs], 0)

    def orders(self):
        return np.array([e.speaking_order() for e in self.envs], np.int64)

    def branches(self, act, tick_of, agent_of, joint, centralised):
        """Counterfactual branches of this tick, before the real step. Per branch: (env, agent, reward of the
        branch or None, reward change if only costs differ, state after the branch, done, critic row)."""
        out, facts = [], {}
        for e, i, alt in zip(tick_of, agent_of, joint):
            ad = self.envs[e]
            if e not in facts:
                facts[e] = (ad.executed(act[e]), ad.arriving())
            now, arriving = facts[e]
            instead = ad.executed(alt)
            if ad.same_attacks(now, instead, arriving):
                diff = -(float(ad.env.costs[now].sum()) - float(ad.env.costs[instead].sum()))
                out.append((e, i, None, diff, None, True, None))
                continue
            sh = self.shadow.shadow_from(ad)
            r, done, _, _ = sh.step(alt)
            out.append((e, i, r, None, attack_state(sh.env), done,
                        None if done else sh.critic_input(centralised)[i].copy()))
        return out

    def step(self, act):
        n = len(self.envs)
        rew, done = np.zeros(n, np.float64), np.zeros(n, np.float32)
        ncmd, exe, states, rows = np.zeros(n, np.int64), np.zeros((n, A), np.int64), [], []
        for k, e in enumerate(self.envs):
            r, d, info, nc = e.step(act[k])
            rew[k], ncmd[k], exe[k] = r, nc, info["executed"]
            states.append(attack_state(e.env))
            if d:
                done[k] = 1.0
                rows.append(e.row())
                e.reset(*self.source.next())
        return rew, done, ncmd, exe, states, rows


@torch.no_grad()
def values(critic, x, device):
    """Critic outputs (normalised scale) for a 2-D numpy array of critic rows."""
    out = [critic(torch.as_tensor(x[k:k + VALUE_BATCH], device=device)).float().cpu().numpy()
           for k in range(0, len(x), VALUE_BATCH)]
    return np.concatenate(out).reshape(-1) if out else np.zeros(0, np.float32)


@torch.no_grad()
def collect(actor, vec, T, centralised, need_cf, device):
    """T joint ticks of every bundle with the current actor. Everything the update needs, as numpy arrays."""
    NE = len(vec.envs)
    b = {"local": np.zeros((T, NE, A, AD.LOCAL2_DIM), np.float32), "h": np.zeros((T, NE, N_SLOTS, H_DIM), np.float32),
         "mask": np.zeros((T, NE, N_SLOTS), np.float32), "sighted": np.zeros((T, NE, A, N_SLOTS), np.float32),
         "recent": np.ones((T, NE, N_SLOTS), np.float32), "heard": np.zeros((T, NE, A, ANN_DIM), np.float32),
         "critic": np.zeros((T + 1, NE * A, critic_dim(centralised)), np.float32),
         "act": np.zeros((T, NE, A), np.int64), "exe": np.zeros((T, NE, A), np.int64),
         "logp": np.zeros((T, NE, A), np.float32), "rew": np.zeros((T, NE), np.float32),
         "done": np.zeros((T, NE), np.float32), "ncmd": np.zeros((T, NE), np.int64)}
    cf = {"at": [], "joint": [], "reward": [], "row": [], "row_at": []}      # row: critic row of the other branch
    finished, gate_sum = [], 0.0
    actor.eval()
    for t in range(T):
        for k, e in enumerate(vec.envs):
            b["local"][t, k], b["h"][t, k], b["mask"][t, k] = e.local, e.h, e.mask
            b["sighted"][t, k], b["recent"][t, k] = e.sighted, e.recent
        b["critic"][t] = vec.critic_input(centralised)
        L, H, Mk, Sg, R = update_inputs(b, slice(t, t + 1), device)
        base, f, gate = actor.encode(L, H, Mk, Sg, R)
        gate_sum += float(gate.mean())
        base, f = base.reshape(NE, A, -1), f.reshape(NE, A, -1)
        order = torch.as_tensor(vec.orders(), device=device)
        u = torch.rand(NE, A, device=device)
        act, logits, heard = decide(actor, base, f, order, u)
        b["logp"][t] = torch.log_softmax(logits, -1).gather(-1, act.unsqueeze(-1)).squeeze(-1).cpu().numpy()
        b["heard"][t] = heard.cpu().numpy() if actor.listens else 0.0
        a_np = b["act"][t] = act.cpu().numpy()
        pending = []
        if need_cf:
            e_, i_, joint = counterfactuals(actor, base, f, order, u, act, heard)
            joint = joint.cpu().numpy().tolist()
            pending = list(zip(vec.branches(a_np.tolist(), e_.cpu().numpy().tolist(), i_.cpu().numpy().tolist(), joint,
                                            centralised), joint))
        r, d, nc, ex, states, rows = vec.step(a_np)
        b["rew"][t], b["done"][t], b["ncmd"][t], b["exe"][t] = r, d, nc, ex
        finished += rows
        for (e, i, r_cf, cost_diff, state_cf, done_cf, row), alt in pending:
            cf["at"].append((t, e, i))
            cf["joint"].append(alt)
            if r_cf is None:
                cf["reward"].append(cost_diff)
                continue
            cf["reward"].append(float(r[e]) - r_cf)
            if state_cf != states[e]:
                cf["row_at"].append((len(cf["at"]) - 1, not done_cf))
                cf["row"].append(row)
    b["critic"][T] = vec.critic_input(centralised)
    return b, cf, finished, gate_sum / T


def update_inputs(b, ticks, device):
    """Actor inputs of the chosen ticks, one row per (tick, bundle, honeypot)."""
    n = b["local"][ticks].shape[0] * b["local"].shape[1]
    t = lambda x: torch.as_tensor(x, device=device)
    return (t(b["local"][ticks].reshape(n * A, -1)), t(np.repeat(b["h"][ticks].reshape(n, N_SLOTS, H_DIM), A, 0)),
            t(np.repeat(b["mask"][ticks].reshape(n, N_SLOTS), A, 0)), t(b["sighted"][ticks].reshape(n * A, N_SLOTS)),
            t(np.repeat(b["recent"][ticks].reshape(n, N_SLOTS), A, 0)))


def advantages(credit, b, cf, critic, vnorm, hp, device):
    """-> (advantage (T, NE, A), GAE returns, denormalised values, credit diagnostics)."""
    T, NE = b["rew"].shape
    raw = values(critic, b["critic"].reshape((T + 1) * NE * A, -1), device).reshape(T + 1, NE, A)
    scale = (lambda v: np.asarray(vnorm.denormalize(v), np.float32)) if vnorm.debias > 0 else (lambda v: v)
    v = scale(raw)
    adv, ret = M.compute_gae(b["rew"], b["done"], v[:T], v[T], hp["gamma"], hp["gae_lambda"])
    info = {"branches": len(cf["at"]), "branches_with_value": len(cf["row"])}
    if credit == "gae":
        return adv, ret, v[:T], info
    if credit == "td":
        live = (1.0 - b["done"])[..., None]
        return (b["rew"][..., None] + hp["gamma"] * v[1:] * live - v[:T]).astype(np.float32), ret, v[:T], info
    if credit != "cf":
        raise ValueError(credit)
    c = np.zeros((T, NE, A), np.float32)
    if cf["at"]:
        at = np.asarray(cf["at"])
        gain = np.asarray(cf["reward"], np.float64)
        if cf["row_at"]:
            which = np.asarray([k for k, _ in cf["row_at"]])
            live_cf = np.asarray([l for _, l in cf["row_at"]])
            v_cf = np.zeros(len(which))
            if live_cf.any():
                v_cf[live_cf] = scale(values(critic, np.stack([r for r in cf["row"] if r is not None]), device))
            t, e, i = at[which].T
            v_next = v[t + 1, e, i] * (1.0 - b["done"][t, e])
            gain[which] += hp["gamma"] * (v_next - v_cf)
            info["mean_abs_value_part"] = float(np.abs(v_next - v_cf).mean())
        c[at[:, 0], at[:, 1], at[:, 2]] = gain
        info["share_nonzero_credit"] = float((c != 0).mean())
        info["mean_abs_credit"] = float(np.abs(gain).mean())
    return c, ret, v[:T], info
