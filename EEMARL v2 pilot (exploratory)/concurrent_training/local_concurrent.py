"""Agent-local observations and independently parameterized concurrent actors."""
from collections import deque
import sys

import numpy as np
import torch
from torch import nn

from common import E, HERE, H_DIM, N_SLOTS, cells
from actor import build_actor
from adapter import (A, Adapter, L_AGENT, L_DENIED, L_ENGAGED, L_GRANTED, L_MYACT,
                     L_NSEEN, L_SIGHTED, L_TECH, LOCAL2_DIM)

sys.path.insert(0, str(HERE.parent / "strict_ippo_pilot"))
from strict_observation import EncoderCache


class LocalAdapter(Adapter):
    """Track only events that actually occurred at each honeypot."""

    def __init__(self, cfg, rules, bank):
        super().__init__(cfg, rules)
        self.bank = bank

    def _build(self):
        # Parent constructs network occupancy and stream-wide history here.
        # This pilot builds actor observations exclusively from past local events.
        pass

    def reset(self, bundle):
        super().reset(bundle)
        self.windows = [[deque(maxlen=cells.data.W) for _ in range(N_SLOTS)] for _ in range(A)]
        self.histories = np.zeros((A, N_SLOTS, H_DIM), np.float32)
        self.visible = np.zeros((A, N_SLOTS), np.float32)
        self.stored = np.zeros_like(self.visible)
        self.prior = np.full_like(self.visible, float(self.bank.model.reliability_prior))
        self.local.fill(0)
        self.local[np.arange(A), L_AGENT + np.arange(A)] = 1
        self.local[:, L_MYACT] = 1
        return self

    def step(self, actions):
        reward, done, info, count = super().step(actions)
        if self.granted.sum() > self.env.crules.k:
            raise ValueError("The simulator exceeded its high-response capacity")
        self.local.fill(0)
        self.visible.fill(0)
        agents = np.arange(A)
        self.local[agents, L_AGENT + agents] = 1
        self.local[agents, L_MYACT + self.last_exec] = 1
        self.local[:, L_ENGAGED] = self.engaged_zone
        self.local[:, L_GRANTED] = self.granted
        self.local[:, L_DENIED] = self.denied
        indices, windows = [], []
        for row in info["streams"]:
            agent = row["ag"]
            if agent is None:
                continue
            slot = next(i for i, stream in enumerate(self.env.streams) if stream.key == row["s"])
            labels = tuple(row["labels"])
            self.visible[agent, slot] = self.stored[agent, slot] = 1
            self.local[agent, L_SIGHTED] = 1
            self.local[agent, L_NSEEN] += 1 / N_SLOTS
            self.local[agent, L_TECH + np.asarray(labels, dtype=np.intp)] = 1
            window = self.windows[agent][slot]
            window.append(labels)
            indices.append((agent, slot))
            windows.append(tuple(window))
        for index, embedding in zip(indices, self.bank.embeddings(windows), strict=True):
            self.histories[index] = embedding
        return reward, done, count

    def actor_inputs(self):
        return self.local, self.histories, self.stored, self.visible, self.prior

    def global_critic_inputs(self):
        super()._global()
        return np.repeat(self.glob[None, :], A, axis=0)


class Actors(nn.ModuleList):
    def __init__(self, independent, encoder):
        super().__init__(build_actor("gmu") for _ in range(A if independent else 1))
        for actor in self:
            actor.configure_reliability(encoder)

    def forward(self, inputs):
        n = inputs[0].shape[0]
        if len(self) == 1:
            return self[0](*(x.flatten(0, 1) for x in inputs)).reshape(n, A, -1)
        return torch.stack([actor(*(x[:, i] for x in inputs))
                            for i, actor in enumerate(self)], dim=1)


def actor_inputs(envs, device):
    return tuple(torch.as_tensor(np.stack(items), device=device)
                 for items in zip(*(env.actor_inputs() for env in envs), strict=True))


def encoder_cache(encoder, device):
    return EncoderCache(encoder, cells.data.W, device)
