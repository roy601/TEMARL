# -*- coding: utf-8 -*-
"""Two-stream gated actor (INTERFACE.md section 5). New design for concurrent bundles.

One pinned v.1 `GatedFusionTrunk` (state width LOCAL2_DIM); its state branch, history branch and gate are
applied once per stream slot. Per slot the v.1 reliability fallback is applied with that slot's own history
and recent-error factor; the slot outputs are averaged over ACTIVE slots, then the v.1 head gives the logits.
With one active slot this is exactly v.1's GatedActor formula; the result does not depend on slot order.
"""
from __future__ import annotations

import numpy as np
import torch
import torch.nn as nn

from common import E, H_DIM, N_SLOTS
from eemarl.fusion import gmu
from eemarl.fusion.reliability import confidence

from adapter import L_SIGHTED, LOCAL2_DIM


class TwoStreamGatedActor(nn.Module):
    def __init__(self, use_history: bool = True):
        super().__init__()
        self.use_history = bool(use_history)
        self.fusion = "gmu2" if use_history else "gmu2_no_history"
        self.trunk = gmu.GatedFusionTrunk(state_dim=LOCAL2_DIM, h_dim=H_DIM, gate_bias=gmu.GATE_BIAS,
                                          sighted_idx=L_SIGHTED)
        self.register_buffer("reliability_weight", torch.zeros(E.NT, H_DIM))
        self.register_buffer("reliability_bias", torch.zeros(E.NT))
        self.register_buffer("reliability_scores", torch.zeros(5))
        self.register_buffer("reliability_ready", torch.tensor(False))
        self.register_buffer("reliability_prior", torch.tensor(0.0))
        self.head = nn.Sequential(
            gmu._ortho(nn.Linear(gmu.BRANCH_DIM, gmu.HEAD_HIDDEN), np.sqrt(2)), nn.ReLU(),
            gmu._ortho(nn.Linear(gmu.HEAD_HIDDEN, E.N_ACTIONS), 0.01))

    def configure_reliability(self, encoder):
        """v.1's GatedActor.configure_reliability, unchanged."""
        if self.use_history and encoder is not None:
            if not hasattr(encoder, "reliability_scores"):
                raise RuntimeError("validation reliability calibration is missing")
            self.reliability_weight.copy_(encoder.head.weight.detach())
            self.reliability_bias.copy_(encoder.head.bias.detach())
            self.reliability_scores.copy_(encoder.reliability_scores.detach())
            self.reliability_prior.fill_(float(encoder.reliability_prior))
            self.reliability_ready.fill_(True)

    @property
    def needs_recent(self) -> bool:
        return bool(self.use_history and self.reliability_ready)

    def slot_reliability(self, h, recent):
        """h (B, S, H) -> (reliability (B, S, 1), cleaned h). v.1's formula, applied per slot."""
        finite = torch.isfinite(h).all(-1, keepdim=True)
        clean = torch.where(finite, h, torch.zeros_like(h))
        p = torch.nn.functional.linear(clean, self.reliability_weight, self.reliability_bias).sigmoid()
        bins = (confidence(p) * 5).long().clamp(max=4)
        r = self.reliability_scores[bins].unsqueeze(-1)
        valid = finite & (clean.abs().sum(-1, keepdim=True) > 0)
        r = r * valid * self.reliability_ready
        if self.needs_recent:
            if recent is None:
                raise RuntimeError("history actor called without its recent-error factors")
            r = r * torch.as_tensor(recent, device=h.device, dtype=h.dtype).reshape(h.shape[0], h.shape[1], 1)
        return r, clean

    def forward(self, local, h, mask, sighted, recent=None, return_gate: bool = False):
        """local (B, LOCAL2_DIM); h (B, S, H); mask (B, S) active streams; sighted (B, S) stream in my zone;
        recent (B, S) recent-error factors (history actors). Returns logits (B, 6) [, effective gate (B, 64)]."""
        B, nS = local.shape[0], h.shape[1]
        if h.shape != (B, nS, H_DIM) or mask.shape != (B, nS) or sighted.shape != (B, nS) or nS > N_SLOTS:
            raise ValueError("inconsistent actor input shapes")
        a = self.trunk.branch_state(local)
        a_s = a.unsqueeze(1).expand(B, nS, a.shape[-1])
        sig = sighted.to(a.dtype).unsqueeze(-1)
        if not self.use_history:
            b = self.trunk.branch_intent(torch.zeros_like(h))
            ent = torch.full((B, nS, 1), 0.5, device=a.device, dtype=a.dtype)
            g = self.trunk.gate(torch.cat([a_s, b, ent, sig], -1))
            out = g * a_s + (1.0 - g) * b
            g_eff = g
        else:
            r, clean = self.slot_reliability(h, recent)
            b = self.trunk.branch_intent(clean)
            g = self.trunk.gate(torch.cat([a_s, b, 1 - r, sig], -1))
            fused = g * a_s + (1.0 - g) * b
            out = r * fused + (1 - r) * a_s
            g_eff = 1 - r * (1 - g)
        m = (mask > 0).unsqueeze(-1)
        n = m.sum(1).to(a.dtype)                                # (B, 1)
        mean = torch.where(m, out, torch.zeros_like(out)).sum(1) / n.clamp(min=1.0)
        f = torch.where(n > 0, mean, a)
        logits = self.head(f)
        if not return_gate:
            return logits
        gate = torch.where(m, g_eff, torch.zeros_like(g_eff)).sum(1) / n.clamp(min=1.0)
        return logits, torch.where(n > 0, gate, torch.ones_like(gate))


def build_actor(fusion: str) -> TwoStreamGatedActor:
    """Arms use v.1's fusion names; the concurrent actor is the two-stream version of the same gate."""
    if fusion == "gmu":
        return TwoStreamGatedActor(True)
    if fusion == "gmu_no_history":
        return TwoStreamGatedActor(False)
    raise ValueError(f"no two-stream actor for fusion {fusion!r} (gmu and gmu_no_history only)")


def gate_parameters(actor):
    return list(actor.trunk.gate.parameters())
