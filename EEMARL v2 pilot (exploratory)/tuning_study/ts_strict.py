# -*- coding: utf-8 -*-
"""Strict local inputs and own-window histories (PROTOCOL.md section 4).

`StrictFrontAdapter` is multifront's `FrontAdapter` (same world, same reward, same counters, same critic inputs of
the central critic) plus, per honeypot i:

  strict local input   multifront's local input with 12 dimensions set to zero (L_WIRED, L_COMP, L_LOAD, L_STEP,
                       L_OCC x 6, L_GRANTED, L_DENIED) and L_MYACT = the response i CHOSE last tick (multifront: the
                       executed one, which shows a denial).
  own-window h(i, k)   the frozen encoder on the last W = 16 commands of attacker k that i saw executed in its own
                       zone (oldest first, right-aligned, as v.1's HistoryBank); zero if i has not seen k. It is what i
                       remembers of k, so it stays when k moves on.
  own recent factor    v.1's recent-error factor (RecentError.column) on the same own sequence: own command j predicted
                       from the own history [0, j), smoothed towards the prior.
  pooling mask         i's own sighted flags (attackers in its zone now).

With `strict=False` every array is multifront's (the equivalence check). The world is only ever advanced by the
simulator's own `step`; nothing here changes a reward, a counter or a metric.
"""
from __future__ import annotations

import numpy as np
import torch

from ts_common import A, AD, E, H_DIM, N_SLOTS, WORLD  # noqa: F401  first: sys.path
from eemarl.fusion.reliability import RECENT_K, RECENT_M, set_f1_np  # noqa: E402
from mf_adapter import FrontAdapter  # noqa: E402

NT, NA = AD.NT, AD.NA
ZEROED = tuple([AD.L_WIRED, AD.L_COMP, AD.L_LOAD, AD.L_STEP] + list(range(AD.L_OCC, AD.L_OCC + AD.NP))
               + [AD.L_GRANTED, AD.L_DENIED])
KEPT = tuple(sorted(set(range(AD.LOCAL2_DIM)) - set(ZEROED)))          # L_AGENT .. L_ENGAGED
LOCAL_CRITIC_DIM = AD.LOCAL2_DIM + N_SLOTS * H_DIM + 2 * N_SLOTS        # 304, as multifront's local critic
INPUT_VERSION = {"name": "strict local 1.0 (PROTOCOL.md section 4)", "zeroed": list(ZEROED),
                 "my_action": "chosen", "history": "own window", "pooling": "own sighted", "borrowed": 0.0,
                 "local_critic": ["strict local", "own h", "own sighted", "own sighted"]}
if len(ZEROED) != 12 or KEPT != tuple(range(AD.L_AGENT, AD.L_ENGAGED + 1)) or LOCAL_CRITIC_DIM != 304:
    raise RuntimeError("the adapter's field layout is not the one the protocol describes")
_ZERO = np.array(ZEROED, np.int64)
_ROWS = np.arange(A)


class OwnHistory:
    """The frozen encoder on own windows, and the set F1 of each own prediction (RecentError's formula).

    One encoder forward per window with batch size 1, so a window always gives the same h whatever else is computed
    (resume, counterfactual branches, other bundles). Both are cached by (run, command indices): a speed-up only,
    dropped when pickled. `recent`: the RecentError of the actor that plays (v.1's frozen head and prior)."""

    CAP = 300_000                                    # entries per cache before it is cleared (memory bound)

    def __init__(self, model, window, recent, device="cpu"):
        self.window, self.device, self.recent = int(window), device, recent
        self.model = model
        self._h, self._step = {}, {}
        self.calls = self.misses = 0
        if model is not None:
            model.to(device).eval()
            for p in model.parameters():
                p.requires_grad_(False)

    def __getstate__(self):
        return dict(self.__dict__, model=None, _h={}, _step={})      # the encoder is re-attached on resume

    @torch.no_grad()
    def h(self, spec, idx):
        """idx: indices of the commands of `spec` in the window, oldest first (1 to W of them)."""
        key = (spec.run_id, idx)
        v = self._h.get(key)
        if v is not None:
            return v
        W = self.window
        x = np.zeros((1, W, NT), np.float32)
        m = np.zeros((1, W), np.float32)
        start = W - len(idx)
        for j, t in enumerate(idx):
            x[0, start + j, list(spec.commands[t])] = 1.0
            m[0, start + j] = 1.0
        v = self.model.history(torch.from_numpy(x).to(self.device),
                               torch.from_numpy(m).to(self.device)).float().cpu().numpy()[0].copy()
        if not np.isfinite(v).all():
            raise FloatingPointError("non-finite own-window history")
        self.misses += 1
        if len(self._h) >= self.CAP:
            self._h.clear()
        self._h[key] = v
        return v

    def observe(self, spec, seen, t):
        """A honeypot that saw the own commands `seen` (oldest first) now sees command t of `spec`.
        -> (set F1 of the prediction of t from the own history so far, None for the first own command; own h after
        t)."""
        before = tuple(seen[-self.window:])
        key = (spec.run_id, before, t)
        self.calls += 1
        hit = self._step.get(key)
        if hit is None:
            f1 = None
            if before:                               # RecentError.column: row j predicts command j
                z = np.asarray(self.h(spec, before), np.float64) @ self.recent.W.T + self.recent.b
                f1 = set_f1_np(1.0 / (1.0 + np.exp(-z)), spec.commands[t])
            hit = (f1, self.h(spec, (before + (t,))[-self.window:]))
            if len(self._step) >= self.CAP:
                self._step.clear()
            self._step[key] = hit
        return hit


class StrictFrontAdapter(FrontAdapter):
    def __init__(self, cfg, crules=WORLD, recent_fn=None, own=None, strict=True, **kw):
        self.strict = bool(strict)
        if self.strict and own is None:
            raise ValueError("strict inputs need the own-history encoder")
        self.own = own
        self.s_local = np.zeros((A, AD.LOCAL2_DIM), np.float32)
        self.s_h = np.zeros((A, N_SLOTS, H_DIM), np.float32)           # own h(i, k); zero while i has not seen k
        self.s_recent = np.ones((A, N_SLOTS), np.float32)              # own recent factor (1 while unseen)
        self.chosen = np.zeros(A, np.int64)
        self._seen = self._f1 = self._done_t = None
        super().__init__(cfg, crules, recent_fn, **kw)

    # ── episode ──────────────────────────────────────────────────────────────────────────────────────────
    def reset(self, bundle, tables=None, borrowed=None):
        n = len(bundle.specs)
        self._seen = [[[] for _ in range(n)] for _ in range(A)]       # own command indices per (honeypot, slot)
        self._f1 = [[[] for _ in range(n)] for _ in range(A)]         # set F1 of own commands 1, 2, ...
        self._done_t = [0] * n
        self.s_h[:] = 0.0
        self.s_recent[:] = 1.0
        self.chosen = np.zeros(A, np.int64)                           # v.1 starts with NULL responses
        return super().reset(bundle, tables, borrowed)

    def step(self, actions):
        self.chosen = np.array(actions, np.int64).reshape(A)          # what each honeypot chose (before the limit)
        return super().step(actions)

    def _observe(self, i, k, spec, t):
        """Honeypot i saw command t of attacker k executed in its zone."""
        seen, f1 = self._seen[i][k], self._f1[i][k]
        score, h = self.own.observe(spec, seen, t)
        if score is not None:
            f1.append(score)
        seen.append(t)
        self.s_h[i, k] = h
        n = len(seen)                                # RecentError.column at the next own decision n
        got = [f1[j - 1] for j in range(max(1, n - RECENT_M), n)]     # f1[j - 1]: own command j
        self.s_recent[i, k] = (sum(got) + RECENT_K * self.own.recent.prior) / (len(got) + RECENT_K)

    def _build(self):
        super()._build()
        if not self.strict:
            return
        for k, s in enumerate(self.env.streams):
            if s.t != self._done_t[k]:
                if s.t != self._done_t[k] + 1:
                    raise RuntimeError("an attack advanced by more than one command in one tick")
                ag = E.ZONE_AGENT.get(s.zone)        # the zone the command was executed in
                if ag is not None:
                    self._observe(ag, k, s.spec, s.t - 1)
                self._done_t[k] = s.t
        L = self.s_local
        L[:] = self.local
        L[:, _ZERO] = 0.0
        L[:, AD.L_MYACT:AD.L_MYACT + NA] = 0.0
        L[_ROWS, AD.L_MYACT + self.chosen] = 1.0

    # ── what the networks see ────────────────────────────────────────────────────────────────────────────
    def actor_arrays(self):
        """Per honeypot: local (A, 106), h (A, S, H), pooling mask (A, S), sighted (A, S), recent (A, S)."""
        if self.strict:
            return self.s_local, self.s_h, self.sighted, self.sighted, self.s_recent
        return (self.local, np.broadcast_to(self.h, (A,) + self.h.shape), np.broadcast_to(self.mask, (A, N_SLOTS)),
                self.sighted, np.broadcast_to(self.recent, (A, N_SLOTS)))

    def critic_input(self, centralised: bool) -> np.ndarray:
        """Central: multifront's (full state, training only). Local strict: [strict local, own h, own sighted,
        own sighted] = 304, the layout of multifront's local critic."""
        if centralised or not self.strict:
            return super().critic_input(centralised)
        return np.concatenate([self.s_local, self.s_h.reshape(A, -1), self.sighted, self.sighted], 1)

    # ── one-tick counterfactual ──────────────────────────────────────────────────────────────────────────
    def shadow_from(self, other: "StrictFrontAdapter"):
        """Independent copy of `other` before its step, including every honeypot's own windows."""
        super().shadow_from(other)
        self.strict, self.own, self.chosen = other.strict, other.own, other.chosen.copy()
        if other.strict:
            self._seen = [[list(x) for x in row] for row in other._seen]
            self._f1 = [[list(x) for x in row] for row in other._f1]
            self._done_t = list(other._done_t)
            self.s_h[:] = other.s_h
            self.s_recent[:] = other.s_recent
        return self
