# -*- coding: utf-8 -*-
"""Greedy evaluation of a two-stream actor on bundles, and the bundle-row summary (INTERFACE.md section 8)."""
from __future__ import annotations

from typing import Callable, List, Optional, Sequence

import numpy as np
import torch

from common import N_SLOTS, S
from eemarl.envs.rules import PRIMARY

from adapter import A, Adapter

BATCH = 128
STREAM_SUMS = ("lure_engagements", "terminal_lures", "exposed_lures", "handoffs_reserved", "redirects",
               "redirects_engaged", "lure_chains", "dead_ends", "capacity_blocks", "dead_end_exposures",
               "same_zone_commands", "undefended_commands")
BUNDLE_SUMS = ("high_requests", "grants", "denials", "useful_high", "idle_high")


def actor_tensors(envs: Sequence[Adapter], device):
    """Stack the actor inputs of several adapters: one row per (bundle, agent). The h, mask and recent arrays of
    a bundle are shared by its four agents."""
    loc = np.stack([e.local for e in envs]).reshape(-1, envs[0].local.shape[1])
    h = np.repeat(np.stack([e.h for e in envs]), A, 0)
    mask = np.repeat(np.stack([e.mask for e in envs]), A, 0)
    sig = np.stack([e.sighted for e in envs]).reshape(-1, N_SLOTS)
    rec = np.repeat(np.stack([e.recent for e in envs]), A, 0)
    t = lambda x: torch.as_tensor(x, device=device)
    return t(loc), t(h), t(mask), t(sig), t(rec)


@torch.no_grad()
def evaluate(actor, bundles: Sequence, bank, cfg, crules=S.PRIMARY_RULES, device="cpu",
             policy: Optional[Callable] = None, setting: Optional[str] = None, batch: int = BATCH,
             base_rules=PRIMARY) -> List[dict]:
    """Rows in bundle order. `actor`: argmax per agent (greedy, as v.1). `policy(adapter) -> joint action`
    instead of an actor (heuristics, tests). Always the full costs (no curriculum)."""
    if (actor is None) == (policy is None):
        raise ValueError("give exactly one of actor or policy")
    recent_fn = None
    if actor is not None:
        actor.eval()
        if actor.needs_recent:
            from eemarl.fusion.reliability import RecentError
            recent_fn = RecentError.from_actor(actor)
    rows = []
    for start in range(0, len(bundles), batch):
        chunk = bundles[start:start + batch]
        envs = []
        for b in chunk:
            e = Adapter(cfg, crules, recent_fn, base_rules)
            tables = [bank.table(sp) for sp in b.specs] if bank is not None else None
            e.reset(b, tables, [False] * len(b.specs))
            envs.append(e)
        live = [i for i, e in enumerate(envs) if not e.done]
        while live:
            if actor is not None:
                L, H, Mk, Sg, R = actor_tensors([envs[i] for i in live], device)
                acts = actor(L, H, Mk, Sg, recent=R).argmax(-1).cpu().numpy().reshape(len(live), A)
            else:
                acts = [policy(envs[i]) for i in live]
            for j, i in enumerate(live):
                envs[i].step(np.asarray(acts[j], np.int64))
            live = [i for i in live if not envs[i].done]
        extra = {"setting": setting} if setting is not None else None
        rows += [e.row(extra) for e in envs]
    return rows


def _ratio(num, den):
    return {"value": (float(num) / float(den)) if den else None, "num": float(num), "den": float(den)}


def summarise(rows: Sequence[dict]) -> dict:
    """Every metric as value + numerator + denominator. E1, depth, exposure: per stream. P1: per eligible stream.
    Joint protection: bundles with at least one eligible stream, all eligible streams protected."""
    if not rows:
        raise ValueError("no bundles")
    st = [s for r in rows for s in r["streams"]]
    elig = [s for s in st if s["p1"] > 0]
    jb = [[s for s in r["streams"] if s["p1"] > 0] for r in rows]
    jb = [x for x in jb if x]
    n_b, ticks, cmds = len(rows), sum(r["ticks"] for r in rows), sum(r["commands"] for r in rows)
    cost = sum(r["env_cost"] for r in rows)
    out = {
        "E1": _ratio(sum(s["dwell"] for s in st), len(st)),
        "P1": _ratio(sum(s["protected"] for s in elig), len(elig)),
        "joint_protection": _ratio(sum(all(s["protected"] > 0 for s in x) for x in jb), len(jb)),
        "both_eligible_bundles": float(sum(len(x) == N_SLOTS for x in jb)),
        "depth": _ratio(sum(s["depth"] for s in st), len(st)),
        "exposed": _ratio(sum(s["exposed"] for s in st), len(st)),
        "cost_per_bundle": _ratio(cost, n_b),
        "cost_per_tick": _ratio(cost, ticks),
        "cost_per_command": _ratio(cost, cmds),
        "reward_per_bundle": _ratio(sum(r["env_reward"] for r in rows), n_b),
        "high_agent_ticks_per_bundle": _ratio(sum(r["env_high_executed"] for r in rows), n_b),
        "denial_rate": _ratio(sum(r["denials"] for r in rows), sum(r["high_requests"] for r in rows)),
        "same_zone_tick_share": _ratio(sum(r["env_same_zone_ticks"] for r in rows), ticks),
        "multi_stream_tick_share": _ratio(sum(r["env_multi_stream_ticks"] for r in rows), ticks),
        "useful_high_share": _ratio(sum(r["useful_high"] for r in rows),
                                    sum(r["useful_high"] + r["idle_high"] for r in rows)),
        "bundles": n_b, "streams": len(st), "eligible_streams": len(elig), "ticks": ticks, "commands": cmds,
    }
    for k in BUNDLE_SUMS:
        out[f"{k}_per_bundle"] = _ratio(sum(r[k] for r in rows), n_b)
    for k in STREAM_SUMS:
        out[f"{k}_per_bundle"] = _ratio(sum(s[k] for s in st), n_b)
    return out


def key(summary: dict):
    """Checkpoint key: per-stream E1, then P1 (v.1's rule)."""
    p1 = summary["P1"]["value"]
    return (summary["E1"]["value"], p1 if p1 is not None else -np.inf)
