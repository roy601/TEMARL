# -*- coding: utf-8 -*-
"""Greedy evaluation of an announce-then-act actor on fixed bundles. Metrics are the earlier pilots' own
(`concurrent_training/evaluate.py: summarise, key`): E1 and P1 are per attack stream; P1 = share of attacks whose
attacker never reached its goal. Always the full response costs; the goal-loss penalty is not part of any metric."""
from __future__ import annotations

import numpy as np
import torch

from mf_actor import decide
from mf_adapter import FrontAdapter
from mf_common import A, EV0, WORLD

BATCH = 128
key, summarise = EV0.key, EV0.summarise


@torch.no_grad()
def evaluate(actor, bundles, bank, cfg, crules=WORLD, device="cpu", setting=None, muted=False):
    """One row per bundle, in order. `muted`: announcements replaced by zeros (dependence check only)."""
    from eemarl.fusion.reliability import RecentError
    actor.eval()
    recent_fn = RecentError.from_actor(actor) if actor.needs_recent else None
    listens, actor.listens = actor.listens, actor.listens and not muted
    rows = []
    try:
        for start in range(0, len(bundles), BATCH):
            envs = []
            for b in bundles[start:start + BATCH]:
                envs.append(FrontAdapter(cfg, crules, recent_fn).reset(b, [bank.table(s) for s in b.specs]))
            live = [e for e in envs if not e.done]
            while live:
                n = len(live)
                base, f, _ = actor.encode(*EV0.actor_tensors(live, device))
                order = torch.as_tensor(np.array([e.speaking_order() for e in live], np.int64), device=device)
                act, _, _ = decide(actor, base.reshape(n, A, -1), f.reshape(n, A, -1), order)
                for e, a in zip(live, act.cpu().numpy()):
                    e.step(a)
                live = [e for e in live if not e.done]
            rows += [e.row({"setting": setting} if setting else None) for e in envs]
    finally:
        actor.listens = listens
    return rows


def value(summary, metric):
    x = summary[metric]
    return x["value"] if isinstance(x, dict) else x
