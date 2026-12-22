# -*- coding: utf-8 -*-
"""Parallel bundles and one PPO rollout with per-honeypot actor inputs.

Multifront's `mf_rollout` line by line, except that each honeypot has its own history, pooling mask and recent
factor (strict inputs: ts_strict), so these arrays are stored per honeypot instead of once per bundle. With
`strict=False` they are multifront's arrays repeated over the honeypots, which is exactly what multifront's
`update_inputs` builds. The branches, the step and the three advantages are multifront's own functions.
"""
from __future__ import annotations

import numpy as np
import torch

from ts_common import A, AD, H_DIM, N_SLOTS, WORLD  # noqa: F401  first: sys.path
from mf_actor import ANN_DIM, counterfactuals, decide  # noqa: E402
from mf_adapter import CENTRAL_CRITIC_DIM  # noqa: E402
from mf_rollout import VecFronts, advantages, values  # noqa: E402,F401  (advantages, values: re-exported)
from ts_strict import LOCAL_CRITIC_DIM, StrictFrontAdapter  # noqa: E402

if CENTRAL_CRITIC_DIM != 633:
    raise RuntimeError("multifront's central critic input is not the one the protocol describes")


def critic_dim(centralised: bool) -> int:
    return CENTRAL_CRITIC_DIM if centralised else LOCAL_CRITIC_DIM


class VecStrict(VecFronts):
    """n parallel bundles of `StrictFrontAdapter`s that share one own-history encoder; a finished bundle is replaced
    by the next training bundle at once (as multifront)."""

    def __init__(self, n, cfg, source, recent_fn, own, strict=True, crules=WORLD, penalty=None):
        kw = {} if penalty is None else {"penalty": penalty}
        self.envs = [StrictFrontAdapter(cfg, crules, recent_fn, own=own, strict=strict, **kw) for _ in range(n)]
        self.shadow = StrictFrontAdapter(cfg, crules, recent_fn, own=own, strict=strict, **kw)
        self.source = source
        self.own = own
        self.strict = bool(strict)
        self.base_costs = self.envs[0].env.costs.copy()
        self.set_cost_factor(1.0)
        for e in self.envs:
            e.reset(*source.next())


@torch.no_grad()
def collect(actor, vec, T, centralised, need_cf, device):
    """T joint ticks of every bundle with the current actor. Everything the update needs, as numpy arrays."""
    NE = len(vec.envs)
    b = {"local": np.zeros((T, NE, A, AD.LOCAL2_DIM), np.float32),
         "h": np.zeros((T, NE, A, N_SLOTS, H_DIM), np.float32), "mask": np.zeros((T, NE, A, N_SLOTS), np.float32),
         "sighted": np.zeros((T, NE, A, N_SLOTS), np.float32), "recent": np.ones((T, NE, A, N_SLOTS), np.float32),
         "heard": np.zeros((T, NE, A, ANN_DIM), np.float32),
         "critic": np.zeros((T + 1, NE * A, critic_dim(centralised)), np.float32),
         "act": np.zeros((T, NE, A), np.int64), "exe": np.zeros((T, NE, A), np.int64),
         "logp": np.zeros((T, NE, A), np.float32), "rew": np.zeros((T, NE), np.float32),
         "done": np.zeros((T, NE), np.float32), "ncmd": np.zeros((T, NE), np.int64)}
    cf = {"at": [], "joint": [], "reward": [], "row": [], "row_at": []}      # row: critic row of the other branch
    finished, gate_sum = [], 0.0
    actor.eval()
    for t in range(T):
        for k, e in enumerate(vec.envs):
            (b["local"][t, k], b["h"][t, k], b["mask"][t, k], b["sighted"][t, k],
             b["recent"][t, k]) = e.actor_arrays()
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
    n = b["local"][ticks].shape[0] * b["local"].shape[1] * A
    t = lambda x: torch.as_tensor(x, device=device)
    return (t(b["local"][ticks].reshape(n, -1)), t(b["h"][ticks].reshape(n, N_SLOTS, H_DIM)),
            t(b["mask"][ticks].reshape(n, N_SLOTS)), t(b["sighted"][ticks].reshape(n, N_SLOTS)),
            t(b["recent"][ticks].reshape(n, N_SLOTS)))
