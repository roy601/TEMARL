# -*- coding: utf-8 -*-
"""Announce-then-act: the four honeypots answer one after another inside a tick.

Order (public information only): zones with a visible attacker, or with an attacker that was just redirected to
them, answer first; the other zones answer last. Inside each group the order is the simulator's own rotating zone
priority. A honeypot announces the response it has chosen (3 bits) and every later honeypot hears the
announcements made so far in the SAME tick. The recorded command itself is still hidden from all of them.

Network: the unchanged two-attack actor (`concurrent_training/actor.py`: v.1's gated state/history fusion per
attack, mean over active attacks, v.1 head) gives base logits. A small residual head reads the fused feature and
the announcements heard and adds to the logits. Its last layer starts at zero, so an untrained actor is exactly
the actor without announcements. `listens=False` keeps the same network and feeds zeros (the no-message arm).
"""
from __future__ import annotations

import numpy as np
import torch
import torch.nn as nn

from mf_common import A, AC, NA  # first: puts v.1 on sys.path
from eemarl.fusion import gmu

WORD = 1 + NA                                        # spoken flag + one-hot response
ANN_DIM = A * WORD                                   # one word per zone; the listener's own word stays zero


class _Tap(nn.Module):
    """The unchanged head; keeps its input so that the residual head can read the same feature."""

    def __init__(self, inner):
        super().__init__()
        self.inner, self.feature = inner, None

    def forward(self, f):
        self.feature = f
        return self.inner(f)


class AnnounceActor(AC.TwoStreamGatedActor):
    def __init__(self, use_history: bool = True, listens: bool = True):
        super().__init__(use_history)
        self.listens = bool(listens)
        self.head = _Tap(self.head)
        last = nn.Linear(gmu.HEAD_HIDDEN, NA)
        nn.init.zeros_(last.weight)
        nn.init.zeros_(last.bias)
        self.listen = nn.Sequential(gmu._ortho(nn.Linear(gmu.BRANCH_DIM + ANN_DIM, gmu.HEAD_HIDDEN), np.sqrt(2)),
                                    nn.ReLU(), last)

    def encode(self, local, h, mask, sighted, recent=None):
        """(base logits, fused feature, effective gate), one row per honeypot; no announcement is used."""
        logits, gate = super().forward(local, h, mask, sighted, recent=recent, return_gate=True)
        f, self.head.feature = self.head.feature, None
        return logits, f, gate

    def respond(self, base, feature, heard):
        return base + self.listen(torch.cat([feature, heard if self.listens else torch.zeros_like(heard)], -1))

    def forward(self, local, h, mask, sighted, recent=None, heard=None):
        base, f, _ = self.encode(local, h, mask, sighted, recent)
        if heard is None:
            raise ValueError("the announcements heard are part of the input")
        return self.respond(base, f, heard)


def draw(logits, u):
    """Inverse-CDF sample: the same logits and the same uniform always give the same response.
    The running sum is a matrix product because CUDA has no deterministic cumsum."""
    upto = torch.ones(NA, NA - 1, device=logits.device, dtype=logits.dtype).triu()
    return (u.unsqueeze(-1) >= torch.softmax(logits, -1) @ upto).sum(-1)


def _say(board, rows, zone, response):
    board[rows, zone] = 0.0
    board[rows, zone, 0] = 1.0
    board[rows, zone, 1 + response] = 1.0


@torch.no_grad()
def decide(actor, base, feature, order, u=None):
    """Sequential decisions of n joint ticks. base (n, A, NA), feature (n, A, D), order (n, A) zone-agent indices
    in speaking order, u (n, A) uniforms (None: greedy). -> responses (n, A), logits (n, A, NA), heard (n, A, ANN)."""
    n, dev = base.shape[0], base.device
    rows = torch.arange(n, device=dev)
    board = torch.zeros(n, A, WORD, device=dev, dtype=base.dtype)
    heard = torch.zeros(n, A, ANN_DIM, device=dev, dtype=base.dtype)
    act = torch.zeros(n, A, dtype=torch.long, device=dev)
    logits = torch.zeros_like(base)
    for p in range(A):
        i = order[:, p]
        said = board.reshape(n, ANN_DIM)
        lg = actor.respond(base[rows, i], feature[rows, i], said)
        a = lg.argmax(-1) if u is None else draw(lg, u[rows, i])
        heard[rows, i], act[rows, i], logits[rows, i] = said, a, lg
        _say(board, rows, i, a)
    return act, logits, heard


@torch.no_grad()
def counterfactuals(actor, base, feature, order, u, act, heard):
    """What the team would have done if ONE honeypot had answered `ordinary` instead.

    One branch per (tick, honeypot) whose response was not ordinary. Honeypots that spoke earlier keep their
    responses; honeypots that speak later hear the changed announcement and decide again with the SAME uniforms.
    -> tick index (b,), honeypot index (b,), joint responses (b, A)."""
    dev = base.device
    position = torch.argsort(order, 1)                                    # honeypot -> speaking position
    e, i = torch.nonzero(act != 0, as_tuple=True)
    joint = act[e].clone()
    rows = torch.arange(len(e), device=dev)
    joint[rows, i] = 0
    if not actor.listens or not len(e):                                   # nobody hears the change
        return e, i, joint
    board = heard[e, i].reshape(-1, A, WORD).clone()                      # what was said before honeypot i spoke
    _say(board, rows, i, torch.zeros_like(i))
    first = position[e, i]
    for q in range(1, A):
        s = torch.nonzero(first < q, as_tuple=True)[0]
        if not len(s):
            continue
        es = e[s]
        j = order[es, q]
        a = draw(actor.respond(base[es, j], feature[es, j], board[s].reshape(len(s), ANN_DIM)), u[es, j])
        joint[s, j] = a
        _say(board, s, j, a)
    return e, i, joint
