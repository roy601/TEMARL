# -*- coding: utf-8 -*-
"""What steps 2 and 3 add to the multi-front learner, without editing it.

GoalActor (step 2): the multi-front announce-then-act actor plus a goal term. Per stream slot it computes the goal
  probe's probability from the SAME history row the actor already gets, times the actor's own reliability factor
  for that slot, masked by the active streams. A residual head reads [fused feature, the values of the streams in
  the honeypot's zone, their maximum, the maximum over all active streams] and adds to the logits. Its last layer
  starts at zero and its first layer is drawn from its own generator, so an untrained GoalActor equals the actor,
  and the actor and critic of every arm start from the same weights.
PrivAdapter (step 3): the critic input also holds, per stream slot, whether the stream's NEXT command is a goal
  command that counts (it runs in its target zone, after any redirect). Training only; actors never see it.
P1Vec: the multi-front parallel bundles with a choice of adapter, and the penalty of step 4.
"""
from __future__ import annotations

from p1_common import A, H_DIM, N_SLOTS, NA, WORLD  # first: sys.path

import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn as nn  # noqa: E402

import mf_adapter as D  # noqa: E402
import mf_rollout as R  # noqa: E402
from eemarl.fusion import gmu  # noqa: E402
from mf_actor import AnnounceActor  # noqa: E402

GOAL_HEAD_SEED = 940_000
N_GOAL = N_SLOTS + 2


class GoalActor(AnnounceActor):
    def __init__(self, listens: bool = True):
        super().__init__(True, listens)
        self.register_buffer("probe_w", torch.zeros(H_DIM))
        self.register_buffer("probe_b", torch.zeros(()))
        self.register_buffer("probe_ready", torch.tensor(False))
        with torch.random.fork_rng(devices=[]):          # the global CPU stream stays as without this head
            torch.default_generator.manual_seed(GOAL_HEAD_SEED)        # CPU only: no GPU generator is touched
            last = nn.Linear(gmu.HEAD_HIDDEN, NA)
            nn.init.zeros_(last.weight)
            nn.init.zeros_(last.bias)
            self.goal = nn.Sequential(gmu._ortho(nn.Linear(gmu.BRANCH_DIM + N_GOAL, gmu.HEAD_HIDDEN), np.sqrt(2)),
                                      nn.ReLU(), last)

    def set_probe(self, w, b):
        self.probe_w.copy_(torch.as_tensor(w, dtype=self.probe_w.dtype))
        self.probe_b.fill_(float(b))
        self.probe_ready.fill_(True)

    def goal_features(self, h, mask, sighted, recent):
        if not bool(self.probe_ready):
            raise RuntimeError("GoalActor without its goal probe")
        r, clean = self.slot_reliability(h, recent)                      # (B, S, 1), (B, S, H)
        p = torch.sigmoid(clean @ self.probe_w + self.probe_b) * r.squeeze(-1) * (mask > 0).to(h.dtype)
        seen = p * sighted.to(h.dtype)
        return torch.cat([seen, torch.amax(seen, 1, keepdim=True), torch.amax(p, 1, keepdim=True)], -1)

    def encode(self, local, h, mask, sighted, recent=None):
        logits, f, gate = super().encode(local, h, mask, sighted, recent)
        return logits + self.goal(torch.cat([f, self.goal_features(h, mask, sighted, recent)], -1)), f, gate


def goal_next(env) -> np.ndarray:
    """Per stream slot: 1 if the command it executes in the coming tick is a goal command that counts."""
    out = np.zeros(N_SLOTS, np.float32)
    for k, s in enumerate(env.streams):
        if s.offset <= env.T and not s.done:
            nz = s.pending if s.pending >= 0 else int(s.spec.positions[s.t])
            out[k] = float(bool(s.spec.goal_cmd[s.t]) and nz == s.spec.target)
    return out


class PrivAdapter(D.FrontAdapter):
    def critic_input(self, centralised: bool) -> np.ndarray:
        base = super().critic_input(centralised)
        return np.concatenate([base, np.repeat(goal_next(self.env)[None], A, 0)], 1)


def critic_dim(centralised: bool, privileged: bool) -> int:
    return D.critic_dim(centralised) + (N_SLOTS if privileged else 0)


class P1Vec(R.VecFronts):
    """`VecFronts` with a choice of adapter (same construction order, so the same bundles and draws)."""

    def __init__(self, n, cfg, source, recent_fn=None, crules=WORLD, penalty=None, adapter=D.FrontAdapter):
        kw = {} if penalty is None else {"penalty": penalty}
        self.envs = [adapter(cfg, crules, recent_fn, **kw) for _ in range(n)]
        self.shadow = adapter(cfg, crules, recent_fn, **kw)
        self.source = source
        self.base_costs = self.envs[0].env.costs.copy()
        self.set_cost_factor(1.0)
        for e in self.envs:
            e.reset(*source.next())

    def set_penalty(self, value: float):
        """Goal-loss penalty of the training reward (step 4); the counterfactual branches copy it."""
        for e in self.envs + [self.shadow]:
            e.penalty = float(value)
