# -*- coding: utf-8 -*-
"""The critic of the tuning study: v.1's frozen `mappo_cmd.Critic` with its hidden width as a parameter (one of the six
tuned settings, PROTOCOL.md section 5). Same layers, same initialisation, same order of random draws: with 128 hidden
units it has the frozen critic's weights for the same seed (engineering check 5)."""
from __future__ import annotations

import numpy as np
import torch.nn as nn

from ts_common import M  # noqa: F401  first: sys.path


def _ortho(m, gain):
    nn.init.orthogonal_(m.weight, gain)
    nn.init.zeros_(m.bias)
    return m


class Critic(nn.Module):
    def __init__(self, in_dim: int, hidden: int):
        super().__init__()
        H = int(hidden)
        self.net = nn.Sequential(
            nn.LayerNorm(in_dim),
            _ortho(nn.Linear(in_dim, H), np.sqrt(2)), nn.ReLU(),
            _ortho(nn.Linear(H, H), np.sqrt(2)), nn.ReLU(),
            _ortho(nn.Linear(H, 1), 1.0))

    def forward(self, x):
        return self.net(x).squeeze(-1)
