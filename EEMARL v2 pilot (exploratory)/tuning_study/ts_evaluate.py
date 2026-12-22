# -*- coding: utf-8 -*-
"""Greedy evaluation with strict inputs: multifront's `mf_evaluate.evaluate` line by line, with the
`StrictFrontAdapter` and per-honeypot actor inputs. Metrics are multifront's (`summarise`, `key`): always the full
response costs; the goal-loss penalty is not part of any metric."""
from __future__ import annotations

import numpy as np
import torch

from ts_common import A, WORLD  # noqa: F401  first: sys.path
from mf_actor import decide  # noqa: E402
from mf_evaluate import BATCH, key, summarise, value  # noqa: E402,F401  (re-exported)
from ts_strict import StrictFrontAdapter  # noqa: E402


def actor_tensors(envs, device):
    """Stack the actor inputs of several adapters: one row per (bundle, honeypot)."""
    parts = list(zip(*(e.actor_arrays() for e in envs)))
    t = lambda x: torch.as_tensor(np.ascontiguousarray(x), device=device)
    loc, h, mask, sig, rec = (np.stack(p) for p in parts)
    return (t(loc.reshape(-1, loc.shape[-1])), t(h.reshape(-1, h.shape[-2], h.shape[-1])),
            t(mask.reshape(-1, mask.shape[-1])), t(sig.reshape(-1, sig.shape[-1])), t(rec.reshape(-1, rec.shape[-1])))


@torch.no_grad()
def evaluate(actor, bundles, bank, own, cfg, crules=WORLD, device="cpu", setting=None, strict=True):
    """One row per bundle, in order. `own`: the OwnHistory of the cell's encoder (strict inputs)."""
    from eemarl.fusion.reliability import RecentError
    actor.eval()
    recent_fn = RecentError.from_actor(actor) if actor.needs_recent else None
    rows = []
    for start in range(0, len(bundles), BATCH):
        envs = []
        for b in bundles[start:start + BATCH]:
            envs.append(StrictFrontAdapter(cfg, crules, recent_fn, own=own, strict=strict)
                        .reset(b, [bank.table(s) for s in b.specs]))
        live = [e for e in envs if not e.done]
        while live:
            n = len(live)
            base, f, _ = actor.encode(*actor_tensors(live, device))
            order = torch.as_tensor(np.array([e.speaking_order() for e in live], np.int64), device=device)
            act, _, _ = decide(actor, base.reshape(n, A, -1), f.reshape(n, A, -1), order)
            for e, a in zip(live, act.cpu().numpy()):
                e.step(a)
            live = [e for e in live if not e.done]
        rows += [e.row({"setting": setting} if setting else None) for e in envs]
    return rows
