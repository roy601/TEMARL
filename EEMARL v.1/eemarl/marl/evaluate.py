# -*- coding: utf-8 -*-
"""Greedy evaluation of a trained actor (or a reference policy) with optional step traces, history
interventions and response interventions. The loop is D1.0's `evaluate_team` (batched, argmax per agent,
shared h), so traced and untraced runs give identical episodes."""
from __future__ import annotations

from typing import List, Optional, Sequence

import numpy as np
import torch

from ..envs.env import E, EEMARLEnv, decision_history, validated_actions
from ..envs.rules import PRIMARY
from ..metrics import trace as TR

H_DIM = 64
BATCH = 128
H_MODES = ("normal", "zero", "shuffled")


def summarise(rows: Sequence[dict]) -> dict:
    """E1 = mean engaged commands; P1 = mean protected over P1-eligible episodes (None if there are none)."""
    if not rows:
        raise ValueError("no episodes")
    p = [r["protected"] for r in rows if r["p1"] > 0]
    return {"E1": float(np.mean([r["dwell"] for r in rows])), "P1": float(np.mean(p)) if p else None,
            "depth": float(np.mean([r["depth"] for r in rows])),
            "exposed": float(np.mean([r["exposed"] for r in rows])),
            "cost": float(np.mean([r["cost"] for r in rows])),
            "reward": float(np.mean([r["episode_reward"] for r in rows])), "episodes": len(rows)}


def _gate_stats(g: torch.Tensor) -> np.ndarray:
    """(B, 64) gate -> (B, 4): mean, std, units below 0.05, units above 0.95."""
    g = g.float()
    return torch.stack([g.mean(1), g.std(1, unbiased=False), (g < 0.05).sum(1).float(),
                        (g > 0.95).sum(1).float()], 1).cpu().numpy()


@torch.no_grad()
def evaluate(actor, specs: Sequence, tables: Optional[Sequence[np.ndarray]], cfg, max_steps: int = 64,
             rules=PRIMARY, device="cpu", h_mode: str = "normal", donor_tables: Optional[Sequence] = None,
             intervention=None, policy=None, labels: Optional[Sequence[dict]] = None,
             header: Optional[dict] = None, trace: bool = False, batch: int = BATCH,
             allow_future: bool = False):
    """Returns (episode rows in spec order, trace arrays or None).

    actor   trained actor (greedy argmax per agent); or None with `policy(env) -> joint action`.
    h_mode  "normal": row t of the run's history table (commands [0, t)); "zero": h = 0;
            "shuffled": row min(t, last) of a borrowed history table (donor_tables[k], another run's).
    intervention  object with begin(k, env) and __call__(k, env, proposed joint action) -> joint action.
    """
    if (actor is None) == (policy is None):
        raise ValueError("give exactly one of actor or policy")
    if not isinstance(batch, (int, np.integer)) or isinstance(batch, bool) or batch < 1:
        raise ValueError("batch must be a positive integer")
    if h_mode not in H_MODES:
        raise ValueError(h_mode)
    if actor is not None:
        actor.eval()
    n, A = len(specs), E.N_AGENTS
    rows: List[Optional[dict]] = [None] * n
    tb = TR.TraceBuilder(header or {}, E.AGENT_ZONE) if trace else None

    def h_row(k, t):
        if t == 0 or h_mode == "zero" or tables is None:
            return np.zeros(H_DIM, np.float32)
        if h_mode == "shuffled":
            tab = donor_tables[k]
            return decision_history(tab, min(t, len(tab) - 1))
        return decision_history(tables[k], t)

    for s0 in range(0, n, batch):
        idx = list(range(s0, min(n, s0 + batch)))
        envs = [EEMARLEnv(cfg, max_steps, rules).reset(specs[k]) for k in idx]
        for e in envs:
            e.future_sealed = not allow_future             # only clairvoyant references may look ahead
        for j, k in enumerate(idx):
            if intervention is not None:
                intervention.begin(k, envs[j])
            if policy is not None and hasattr(policy, "begin"):
                policy.begin(envs[j])
            if tb is not None:
                tb.add_episode(k, specs[k], labels[k] if labels else {})
        local = np.zeros((len(idx), A, E.LOCAL_DIM), np.float32)
        while True:
            live = [j for j, e in enumerate(envs) if not e.done]
            if not live:
                break
            for j in live:
                envs[j].local_obs(out=local[j])
            Hm = gst = acts = None
            if actor is not None:
                Hm = np.stack([h_row(idx[j], envs[j].t) for j in live]).astype(np.float32)
                L = torch.as_tensor(local[live], device=device)
                Ht = torch.as_tensor(Hm, device=device)
                acts = np.zeros((len(live), A), np.int64)
                gst = np.full((len(live), 4, A), np.nan, np.float32)
                for ag in range(A):
                    logits, g = actor(L[:, ag], Ht, return_gate=True)
                    acts[:, ag] = logits.argmax(-1).cpu().numpy()
                    if g is not None:
                        gst[:, :, ag] = _gate_stats(g)
            for q, j in enumerate(live):
                env, k = envs[j], idx[j]
                a = acts[q] if actor is not None else validated_actions(policy(env))
                if intervention is not None:
                    a = validated_actions(intervention(k, env, a))
                if tb is not None:
                    oh, gh = TR.h64(local[j]), TR.h64(env.global_state())
                    hh = TR.h64(Hm[q]) if Hm is not None else np.uint64(0)
                _, _, info = env.step(a)
                if tb is not None:
                    tb.add_step(k, info, a, oh, gh, hh, gst[q] if gst is not None else None)
        for j, k in enumerate(idx):
            rows[k] = envs[j].episode_stats()
            rows[k]["spec_index"] = k
            if tb is not None:
                tb.finish_episode(k, envs[j])
    return rows, (tb.arrays() if tb is not None else None)
