# -*- coding: utf-8 -*-
"""Gated fusion: the project's verified GMU trunk, imported unchanged, and the actors built on it.

`GatedFusionTrunk` (Arevalo et al. 2017, arXiv:1702.01992) is loaded by path from
Temarl_Test_v1_L1/thesis_system/temarl_v2/policy.py; its class source must hash to the value pinned in
SOURCE_MANIFEST.json (identical in all 8 copies in the repository). Formula, as implemented:

    a = ReLU(LayerNorm(W_s s + b_s))          current local observation (state branch)
    b = ReLU(LayerNorm(W_h h + b_h))          history embedding (history branch)
    g = sigmoid(W_g [a, b, e, sighted] + b_g) e = 1 - reliability, sighted = "attacker in my zone" flag
    reliability = confidence factor(h) x recent-error factor (fusion/reliability.py; recent errors are scored
                  on commands already observed only)
    g_effective = 1 - reliability * (1 - g)
    z = g_effective * a + (1 - g_effective) * b

So g weights the CURRENT STATE and (1 - g) weights HISTORY. Gate bias b_g = 2.0 (g starts near 0.88).
The gate reads the branch outputs, validation-estimated uncertainty and the sighted flag: never the next
command, next zone, goal progress or exposure state (none of them is in the local observation).
"""
from __future__ import annotations

import hashlib
import importlib.util
import re
import sys

import numpy as np
import torch
import torch.nn as nn

from .. import paths

if "env_cmd" not in sys.modules:
    paths.load_camlds()
E = sys.modules["env_cmd"]
H_DIM = 64                                    # encoders_cmd.H_DIM (checked against mappo_cmd below)

FUSIONS = ("gmu", "gmu_no_history", "concat")


def _load_policy_module():
    src = paths.POLICY_PY.read_text(encoding="utf-8")
    m = re.search(r"class GatedFusionTrunk.*?(?=\n# \S+ Agent network|\nclass AgentNet)", src, re.S)
    pinned = paths.read_json(paths.ROOT / "SOURCE_MANIFEST.json")["gated_fusion_class_sha256"]
    if m is None or hashlib.sha256(m.group(0).encode("utf-8")).hexdigest() != pinned:
        raise RuntimeError("GatedFusionTrunk differs from the pinned verified implementation")
    spec = importlib.util.spec_from_file_location("temarl_v2_policy_eemarl", paths.POLICY_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_POLICY = _load_policy_module()
GatedFusionTrunk = _POLICY.GatedFusionTrunk
BRANCH_DIM = _POLICY.BRANCH_DIM
GATE_BIAS = 2.0
HEAD_HIDDEN = 64


def _ortho(m, gain):
    nn.init.orthogonal_(m.weight, gain)
    nn.init.zeros_(m.bias)
    return m


class GatedActor(nn.Module):
    """The last verified gated actor (TRR_WORKS/thesis_version_2310_markov_useful/mappo.py, confidence input
    extended with validation-calibrated history fallback). `use_history=False` is NoHistory: the same state branch, gate and head, with h replaced by zeros
    INSIDE the module, so any supplied h is ignored."""

    def __init__(self, use_history: bool = True):
        super().__init__()
        self.use_history = bool(use_history)
        self.fusion = "gmu" if use_history else "gmu_no_history"
        self.trunk = GatedFusionTrunk(state_dim=E.LOCAL_DIM, h_dim=H_DIM, gate_bias=GATE_BIAS,
                                      sighted_idx=E.O_SIGHTED)
        self.register_buffer("reliability_weight", torch.zeros(E.NT if hasattr(E, "NT") else 81, H_DIM))
        self.register_buffer("reliability_bias", torch.zeros(self.reliability_weight.shape[0]))
        self.register_buffer("reliability_scores", torch.zeros(5))
        self.register_buffer("reliability_ready", torch.tensor(False))
        self.register_buffer("reliability_prior", torch.tensor(0.0))
        self.head = nn.Sequential(
            _ortho(nn.Linear(BRANCH_DIM, HEAD_HIDDEN), np.sqrt(2)), nn.ReLU(),
            _ortho(nn.Linear(HEAD_HIDDEN, E.N_ACTIONS), 0.01))

    def configure_reliability(self, encoder):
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

    def forward(self, local, h, return_gate: bool = False, recent=None):
        """`recent`: recent-error factor per row (RecentError.column), required once reliability is configured:
        a history actor never runs without it (no silent default)."""
        if not self.use_history:
            h = torch.zeros_like(h)
            f, g, _ = self.trunk(torch.cat([local, h], -1))
        else:
            from .reliability import confidence
            finite = torch.isfinite(h).all(-1, keepdim=True)
            clean = torch.where(finite, h, torch.zeros_like(h))
            p = torch.nn.functional.linear(clean, self.reliability_weight, self.reliability_bias).sigmoid()
            bins = (confidence(p)*5).long().clamp(max=4)
            reliability = self.reliability_scores[bins].unsqueeze(-1)
            valid = torch.isfinite(h).all(-1, keepdim=True) & (clean.abs().sum(-1, keepdim=True)>0)
            reliability = reliability * valid * self.reliability_ready
            if self.needs_recent:
                if recent is None:
                    raise RuntimeError("history actor called without its recent-error factor")
                reliability = reliability * torch.as_tensor(recent, device=h.device, dtype=h.dtype).reshape(-1, 1)
            fused, learned, _ = self.trunk(torch.cat([local, clean], -1), entropy=1-reliability)
            a = self.trunk.branch_state(local)
            g = 1 - reliability*(1-learned)
            f = reliability*fused + (1-reliability)*a
        logits = self.head(f)
        return (logits, g) if return_gate else logits


class ConcatActor(nn.Module):
    """Concatenation diagnostic, width chosen to approximately match gated actor capacity."""

    fusion = "concat"
    use_history = True

    def __init__(self):
        super().__init__()
        inp = E.LOCAL_DIM + H_DIM
        with torch.random.fork_rng():
            target = sum(p.numel() for p in GatedActor().parameters())
        width = min(range(16,513), key=lambda w: abs((2*inp+(inp+1)*w+(w+1)*w+(w+1)*E.N_ACTIONS)-target))
        self.net = nn.Sequential(
            nn.LayerNorm(inp),
            _ortho(nn.Linear(inp, width), np.sqrt(2)), nn.ReLU(),
            _ortho(nn.Linear(width, width), np.sqrt(2)), nn.ReLU(),
            _ortho(nn.Linear(width, E.N_ACTIONS), 0.01))

    needs_recent = False

    def forward(self, local, h, return_gate: bool = False, recent=None):
        logits = self.net(torch.cat([local, h], -1))
        return (logits, None) if return_gate else logits


def build_actor(fusion: str) -> nn.Module:
    if fusion == "gmu":
        return GatedActor(True)
    if fusion == "gmu_no_history":
        return GatedActor(False)
    if fusion == "concat":
        return ConcatActor()
    raise ValueError(f"fusion must be one of {FUSIONS}")


def n_params(module: nn.Module) -> int:
    return int(sum(p.numel() for p in module.parameters()))


def gate_parameters(actor: nn.Module):
    return list(actor.trunk.gate.parameters()) if hasattr(actor, "trunk") else []
