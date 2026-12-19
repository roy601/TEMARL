# -*- coding: utf-8 -*-
"""Training/evaluation adapter around concurrent sim 0.2 (INTERFACE.md sections 4, 6 and 8).

`Adapter` owns one `sim.ConcurrentEnv` and builds, after every tick, the past-only arrays an actor may see and
the critic's inputs. It never changes the world: `step` calls the simulator's own `step` and reads its `info`.
"""
from __future__ import annotations

from typing import Optional, Sequence

import numpy as np

from common import E, H_DIM, MAX_STEPS, N_SLOTS, S, decision_history
from eemarl.envs.rules import PRIMARY

A = E.N_AGENTS
NT, NA, NP = E.NT, E.N_ACTIONS, E.N_POS
HIGH = np.array(sorted(S.HIGH))

# ── actor's local observation (per agent) ────────────────────────────────────────────────────────────────
L_AGENT = 0
L_SIGHTED = L_AGENT + A
L_NSEEN = L_SIGHTED + 1
L_TECH = L_NSEEN + 1
L_MYACT = L_TECH + NT
L_ENGAGED = L_MYACT + NA
L_WIRED = L_ENGAGED + 1
L_COMP = L_WIRED + 1
L_LOAD = L_COMP + 1
L_STEP = L_LOAD + 1
L_OCC = L_STEP + 1
L_GRANTED = L_OCC + NP
L_DENIED = L_GRANTED + 1
LOCAL2_DIM = L_DENIED + 1                       # 106

# ── MAPPO critic: per-slot block + shared block ─────────────────────────────────────────────────────────
B_ZONE = 0
B_CMD = B_ZONE + NP
B_BURNED = B_CMD + NT
B_PROGRESS = B_BURNED + 1
B_PENDING = B_PROGRESS + 1
B_PROCESSED = B_PENDING + NP
B_ACTIVE = B_PROCESSED + 1
B_DONE = B_ACTIVE + 1
B_STARTED = B_DONE + 1
SLOT_DIM = B_STARTED + 1                        # 99
G_EXEC = N_SLOTS * SLOT_DIM
G_COMP = G_EXEC + A * NA
G_LOAD = G_COMP + NP
G_STEP = G_LOAD + 1
GLOBAL2_DIM = G_STEP + 1                        # 230


def critic_dim(centralised: bool) -> int:
    return (GLOBAL2_DIM + N_SLOTS * H_DIM + A) if centralised else (LOCAL2_DIM + N_SLOTS * H_DIM + 2 * N_SLOTS)


COUNTERS = ("ticks", "commands", "high_requests", "grants", "denials", "useful_high", "idle_high")
STREAM_FIELDS = ("dwell", "depth", "protected", "p1", "completed", "exposed", "length", "horizon",
                 "lure_engagements", "terminal_lures", "exposed_lures", "handoffs_reserved", "dead_ends",
                 "capacity_blocks", "dead_end_exposures", "redirects", "redirects_engaged", "lure_chains",
                 "undefended_commands", "same_zone_commands", "reward")
ENV_FIELDS = ("ticks", "cost", "high_requests", "denied_requests", "budget_binding_ticks", "same_zone_ticks",
              "multi_stream_ticks", "reward", "high_executed")


class Adapter:
    def __init__(self, cfg, crules=S.PRIMARY_RULES, recent_fn=None, base_rules=PRIMARY, max_steps: int = MAX_STEPS):
        self.env = S.ConcurrentEnv(cfg, crules, base_rules)
        self.cfg = cfg
        self.recent_fn = recent_fn
        self.max_steps = int(max_steps)
        self.local = np.zeros((A, LOCAL2_DIM), np.float32)
        self.h = np.zeros((N_SLOTS, H_DIM), np.float32)
        self.mask = np.zeros(N_SLOTS, np.float32)
        self.sighted = np.zeros((A, N_SLOTS), np.float32)
        self.recent = np.ones(N_SLOTS, np.float32)
        self.glob = np.zeros(GLOBAL2_DIM, np.float32)
        self.done = True

    # ── episode ──────────────────────────────────────────────────────────────────────────────────────────
    def reset(self, bundle, tables: Optional[Sequence] = None, borrowed: Optional[Sequence[bool]] = None):
        specs = tuple(bundle.specs)
        if not 1 <= len(specs) <= N_SLOTS:
            raise ValueError(f"a bundle holds 1..{N_SLOTS} streams")
        tables = list(tables) if tables is not None else [None] * len(specs)
        borrowed = [bool(b) for b in borrowed] if borrowed is not None else [False] * len(specs)
        if len(tables) != len(specs) or len(borrowed) != len(specs):
            raise ValueError("one history table and one borrowed flag per stream")
        for sp, tb, bor in zip(specs, tables, borrowed):
            if tb is not None and not bor and len(tb) < sp.horizon + 1:
                raise ValueError(f"{sp.run_id}: own history table does not cover the run")
        self.env.reset(specs, bundle.offsets)
        self.bundle = bundle
        self.tables, self.borrowed = tables, borrowed
        self.rc = [self.recent_fn.column(tb, sp.commands, sp.horizon)
                   if (self.recent_fn is not None and tb is not None) else None for sp, tb in zip(specs, tables)]
        self.last_exec = np.zeros(A, np.int64)              # v.1 starts with NULL responses
        self.engaged_zone = np.zeros(A, bool)
        self.compromised = np.zeros(NP, np.float32)
        self.n_high = 0
        self.granted = np.zeros(A, np.float32)
        self.denied = np.zeros(A, np.float32)
        self.ct = {k: 0 for k in COUNTERS}
        self.done = self.env.done
        self._build()
        return self

    def _active(self):
        T = self.env.T
        return [(k, s) for k, s in enumerate(self.env.streams) if s.offset <= T and not s.done]

    def _build(self):
        env = self.env
        L = self.local
        L[:] = 0.0
        self.h[:] = 0.0
        self.mask[:] = 0.0
        self.sighted[:] = 0.0
        self.recent[:] = 1.0
        k_norm = max(env.crules.k, 1)
        for i, z in enumerate(E.AGENT_ZONE):
            L[i, L_AGENT + i] = 1.0
            L[i, L_MYACT + int(self.last_exec[i])] = 1.0
            L[i, L_ENGAGED] = float(self.engaged_zone[i])
            L[i, L_COMP] = self.compromised[z]
            L[i, L_LOAD] = self.n_high / k_norm
            L[i, L_STEP] = env.T / self.max_steps
            L[i, L_GRANTED] = self.granted[i]
            L[i, L_DENIED] = self.denied[i]
        occ = np.zeros(NP, np.float32)
        for k, s in self._active():
            self.mask[k] = 1.0
            occ[s.zone] += 1.0
            ag = E.ZONE_AGENT.get(s.zone)
            if ag is not None:
                L[ag, L_SIGHTED] = 1.0
                L[ag, L_NSEEN] += 1.0 / N_SLOTS
                self.sighted[ag, k] = 1.0
                if s.last_labels is not None:
                    for tau in s.last_labels:
                        L[ag, L_TECH + tau] = 1.0
            if s.pending >= 0:
                aw = E.ZONE_AGENT.get(s.pending)
                if aw is not None:
                    L[aw, L_WIRED] = 1.0
            tb = self.tables[k]
            if tb is not None:
                self.h[k] = decision_history(tb, min(s.t, len(tb) - 1) if self.borrowed[k] else s.t)
            if self.rc[k] is not None:
                self.recent[k] = self.rc[k][min(s.t, len(self.rc[k]) - 1)]
        L[:, L_OCC:L_OCC + NP] = occ / N_SLOTS
        self._global()

    def _global(self):
        env, G = self.env, self.glob
        G[:] = 0.0
        T = env.T
        for k, s in enumerate(env.streams):
            b = k * SLOT_DIM
            started = s.offset <= T or s.done
            if started:
                G[b + B_ZONE + s.zone] = 1.0
            if s.last_labels is not None:
                for tau in s.last_labels:
                    G[b + B_CMD + tau] = 1.0
            G[b + B_BURNED] = float(s.burned)
            G[b + B_PROGRESS] = s.progress / self.cfg.goal_steps
            if s.pending >= 0:
                G[b + B_PENDING + s.pending] = 1.0
            G[b + B_PROCESSED] = s.t / self.max_steps
            G[b + B_ACTIVE] = float(started and not s.done)
            G[b + B_DONE] = float(s.done)
            G[b + B_STARTED] = float(started)
        for i in range(A):
            G[G_EXEC + i * NA + int(self.last_exec[i])] = 1.0
        G[G_COMP:G_COMP + NP] = self.compromised
        G[G_LOAD] = self.n_high / max(env.crules.k, 1)
        G[G_STEP] = T / self.max_steps

    def critic_input(self, centralised: bool) -> np.ndarray:
        """(A, critic_dim). Training only: never passed to an actor."""
        hh = np.repeat(self.h.reshape(1, -1), A, 0)
        if centralised:
            return np.concatenate([np.repeat(self.glob[None], A, 0), hh, np.eye(A, dtype=np.float32)], 1)
        return np.concatenate([self.local, hh, np.repeat(self.mask[None], A, 0), self.sighted], 1)

    def step(self, actions):
        """One tick. Returns (team reward, bundle done, info, commands processed in this tick)."""
        if self.done:
            raise RuntimeError("step() on a finished bundle; call reset()")
        r, done, info = self.env.step(actions)
        exe = np.asarray(info["executed"], np.int64)
        prop = np.asarray(info["proposed"], np.int64)
        req = np.isin(prop, HIGH)
        hi = np.isin(exe, HIGH)
        self.granted = (req & hi).astype(np.float32)
        self.denied = (req & ~hi).astype(np.float32)
        self.last_exec = exe.copy()
        self.engaged_zone[:] = False
        arrived = set()
        for rec in info["streams"]:
            ag = rec["ag"]
            if ag is not None:
                arrived.add(ag)
                if rec["engaged"]:
                    self.engaged_zone[ag] = True
            if not rec["engaged"]:
                self.compromised[rec["nz"]] = 1.0
        self.n_high = int(hi.sum())
        n_cmd = len(info["streams"])
        c = self.ct
        c["ticks"] += 1
        c["commands"] += n_cmd
        c["high_requests"] += int(req.sum())
        c["grants"] += int((req & hi).sum())
        c["denials"] += int((req & ~hi).sum())
        c["useful_high"] += sum(1 for i in range(A) if hi[i] and i in arrived)
        c["idle_high"] += sum(1 for i in range(A) if hi[i] and i not in arrived)
        self.done = bool(done)
        if not self.done:
            self._build()
        return r, self.done, info, n_cmd

    def row(self, extra: Optional[dict] = None) -> dict:
        """One evaluated bundle: key, bundle totals and one record per stream. Raises if unfinished."""
        streams = self.env.stream_stats()
        out = dict(self.bundle.key)
        out.update({f"env_{k}": float(self.env.st[k]) for k in ENV_FIELDS})
        out.update({k: int(v) for k, v in self.ct.items()})
        out["streams"] = [{"run": s["run"], "scenario": s["scenario"], "offset": int(s["offset"]),
                           "goal_progress": int(stream.progress),
                           **{k: float(s[k]) for k in STREAM_FIELDS}} for s, stream in zip(streams, self.env.streams)]
        if extra:
            out.update(extra)
        return out
