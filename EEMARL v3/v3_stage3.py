# -*- coding: utf-8 -*-
"""EEMARL v3, Stage 3: decision features, deception memory and behaviour cloning (PLAN.md sections 5, 6.4 and 6.7).

Question. Can the v3 actor, given decision features built from encoder v3's predictions, reproduce its teacher rule
closely enough that Stage 4 can start from it? Gate (PLAN.md section 5, Stage 3): the BC policy within 2% of its rule
on every endpoint (E1, P1, depth, cost per engaged command), as the level over the development folds. CAM-LDS only (the
study owner's decision of 2026-12-27). Development data only.

Teacher. joint:predicted (the study owner's choice of 2026-12-27): the joint rule of v3_rules on encoder v3's predicted
response scores. It is a CENTRALISED reference: priority slots, a cheap answer when denied and partner provision need
every zone's intention (v3_rules docstring).

Actor input (deployable: past only; built in float64, cast to float32 for the network). Per honeypot i and tick:
  global    K / 4, partner capacity / 4, tick / 64, own zone (one-hot), own place in the rotating zone priority
  own zone  the honeypot's own zone block (as below), always in the same place (0.2: before, the network had to find
            its own block among the four; its errors on development select runs sat at the decision boundaries)
  zones     four blocks in rotating-priority order (the order in which the simulator and the joint rule break ties).
            Per zone: is it me, which zone, its want under the teacher's information level (has a want, wants high,
            which high class, which cheap class, margin), attacks seen and wired there, their largest burn posterior,
            goal hazard, P(next command executes there), and (0.3) its place in the teacher's slot order among the
            zones that want high (one-hot; computed exactly from the margins and the rotating priority)
  attacks   up to three attack slots (DeepSets: one shared encoder, sum and max pooling; slots by first appearance).
            Per attack: where it is relative to me (seen in my zone, wired to me, in another honeypot's view), the
            predicted response scores of its next command (encoder v3: the teacher's own numbers), the response scores
            of its last command, P(moved), goal hazard, burn posterior (shared decoy log), novelty fallback, commands
            logged so far / 64
  memory    the honeypot's own last MEMORY executed responses, whether a command engaged in its zone, whether a command
            arrived in its zone (its own decoy log)
Scopes
  team      every honeypot's view: a deception console (shared attack log, shared decoy log, every zone's want). The
            same information as the joint teacher plus the burn posterior; less than the frozen learners' actors, which
            also see attacks outside every view and the simulator's active-attack mask
  local     the honeypot's own view only (attacks seen in its zone or wired to it, with their logged history from the
            shared attack log, as v3_rules' predicted level), the burn posterior of its OWN decoy log, attack slots by
            first appearance in its own view, and its own memory; the other zones' blocks hold only their identity
Sufficiency (test_stage3.py): from the team features alone a hand decoder gives exactly the joint teacher's actions,
and so does a second decoder that reads only the RULE_IDX inputs; from the local features alone the own proposals give,
after the simulator's budget, exactly the independent rule's executed actions. A BC gap is therefore a learning gap,
not missing information (team scope).

Actor (0.3). logits = rule(x[RULE_IDX]) + extra(x). The rule branch reads only what the rule decides on (K, partner
capacity, and per block: is-me, has a want, wants high, high class, cheap class, place in the slot order). The extra
branch reads every input (attack slots by DeepSets); its last layer starts at zero, and behaviour cloning trains the
rule branch only, so the BC policy is a function of the rule inputs alone; Stage 4 trains both. Reason (development
data, 0.2, full run on PC 1): the single network failed the gate on P1 (-3.7%; MF4 -7.5%), and even the control (the
independent rule, a function of four flags) agreed only 0.993 on MF4 select bundles against 1.000 on training bundles:
the network also used inputs that the rule ignores (zone identity, tick, margins, attack scores), whose relation to the
action differs between a fold's training runs and its select runs.

Arms (each development fold x learner seed)
  bc_team_joint         team scope,  teacher joint:predicted        the gate
  bc_local_joint        local scope, teacher joint:predicted        diagnostic: how much of the joint rule a
                                                                    decentralised actor reaches (Stage 4 headroom)
  bc_local_independent  local scope, teacher independent:predicted  control: the pipeline reaches a rule it can represent.
                                                                    Labels are the own proposals (high class if the own
                                                                    want is high), which execute exactly as the rule

Training (fixed values, not tuned). DAgger: round 0 plays the teacher; later rounds play the BC policy (greedy) mixed
with the teacher tick by tick (teacher share BETAS[r]). Every visited state is labelled with the teacher's action and
kept. Cross-entropy, Adam, CPU, one thread, seeded. Data: TRAINING bundles of the fold (mf_bundles.TrainBundles: the
fold's training runs only; encoder v3 was trained on the same runs, so its predictions there are in-sample). No
checkpoint selection: the policy after the last round is scored.
Scoring: greedy actions on the learners' own development score bundles (select runs, seeds 10-19 x 240 bundles), with
the teacher on the same bundles in the same job (its summary must equal the saved Stage 2 job: regression).

  python v3_stage3.py --workers 6                 every arm, fold and seed into results/stage3/cells/ (resumes)
  python v3_stage3.py --smoke                     tiny cells into a temporary folder (deleted afterwards)
  python v3_stage3.py --report                    results/stage3/STAGE3.md and STAGE3.json (no simulation)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import v3_setup as V  # noqa: E402  first

VERSION = "EEMARL v3 stage 3 0.3 (2026-12-27)"
HERE = V.HERE
OUT = V.RESULTS / "stage3"
DATASET = "camlds"
ARMS = {"bc_team_joint": ("team", "joint:predicted"),
        "bc_local_joint": ("local", "joint:predicted"),
        "bc_local_independent": ("local", "independent:predicted")}
GATE_ARM = "bc_team_joint"
GATE_TOLERANCE = 0.02                                # PLAN.md Stage 3: within 2% of the rule on every endpoint
SCOPES = ("team", "local")
METRICS = ("E1", "P1", "depth", "cost_per_engaged")
BETTER = {"E1": 1, "P1": 1, "depth": 1, "cost_per_engaged": -1}

# ── training values (fixed before any result; not tuned) ─────────────────────────────────────────────────────────
ROUNDS = 4
BETAS = (1.0, 0.5, 0.25, 0.0)                        # teacher share of the acting policy per DAgger round
BUNDLES_PER_ROUND = 300
EPOCHS = (40, 20, 20, 30)
BATCH = 1024
LR = 1e-3
HIDDEN = 256
SLOT_HIDDEN = 64
MIX_SEED = 930_000                                   # + cell seed: the tick-by-tick teacher / student choice
SMOKE = {"rounds": 2, "bundles": 6, "epochs": (2, 2), "score_bundles": 24, "seeds": (10,), "folds": ("MF1",)}

# ── feature layout ───────────────────────────────────────────────────────────────────────────────────────────────
NA, N_AG, N_SLOTS, MEMORY = 6, 4, 3, 4
HIGH, LURES, CHEAP = frozenset((2, 5)), frozenset((3, 4)), (1, 3, 4)
G_K, G_CAP, G_T, G_ME, G_RANK = 0, 1, 2, 3, 3 + N_AG
G_DIM = 3 + 2 * N_AG                                 # 11
Z_ME, Z_ZONE = 0, 1
Z_WANT = Z_ZONE + N_AG
Z_HIGH, Z_HI5, Z_CHEAP = Z_WANT + 1, Z_WANT + 2, Z_WANT + 3
Z_MARGIN = Z_CHEAP + 3
Z_SEEN, Z_WIRED, Z_BURN, Z_GOAL, Z_STAY = (Z_MARGIN + 1 + k for k in range(5))
Z_PRIO = Z_STAY + 1                                  # 0.3: place in the teacher's slot order among high wants (one-hot)
Z_DIM = Z_PRIO + N_AG                                # 21
S_PRESENT, S_HERE, S_WIRED, S_OTHER, S_PRED = 0, 1, 2, 3, 4
S_LAST = S_PRED + NA
S_MOVED, S_GOAL, S_BURN, S_NOVEL, S_N = (S_LAST + NA + k for k in range(5))
SLOT_DIM = S_N + 1                                   # 21
M_DIM = MEMORY * (NA + 2)                            # 32
O0 = G_DIM                                           # the honeypot's own zone block, always here
Z0 = O0 + Z_DIM                                      # the four zone blocks in rotating-priority order
S0 = Z0 + N_AG * Z_DIM
M0 = S0 + N_SLOTS * SLOT_DIM
DIM = M0 + M_DIM                                     # 211
STEP_NORM = 64.0
# 0.3: the inputs of the rule branch, exactly what the joint rule decides on (decode_rule reads only these): K, partner
# capacity, and per block (own block, then the four in rotating order) is-me, has a want, wants high, high class, cheap
# class and place in the slot order. Everything else (zone identity, tick, margins, counts, burn, goal hazard, P(stay),
# attack slots, memory) goes to the extra branch only.
_RULE_Z = (Z_WANT, Z_HIGH, Z_HI5) + tuple(Z_CHEAP + k for k in range(3)) + tuple(Z_PRIO + k for k in range(N_AG))
RULE_IDX = ((G_K, G_CAP) + tuple(O0 + z for z in _RULE_Z)
            + tuple(Z0 + r * Z_DIM + z for r in range(N_AG) for z in (Z_ME,) + _RULE_Z))
RULE_DIM = len(RULE_IDX)                             # 56


def _torch():
    import torch
    torch.set_num_threads(1)
    return torch


def _sha_file(p):
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


_LOADED = _sha_file(Path(__file__))                  # this file as imported


def code_identity():
    """v3's code identity (every numerical v3 file and the frozen code) + this file. Refuses to continue if this file
    changed while the process ran."""
    if _sha_file(Path(__file__)) != _LOADED:
        raise RuntimeError("v3_stage3.py changed while this process was running. Restart it.")
    w = V.world()
    return w.paths.fingerprint({"v3": V.code_identity(), "stage3": _LOADED, "version": VERSION})


def budget(proposed, tick, k):
    """The simulator's Rule 2 (sim.arbitrate): at most k high responses in rotating zone priority, the rest ordinary."""
    acts = np.asarray(proposed, np.int64).copy()
    order = [(tick + j) % N_AG for j in range(N_AG)]
    req = [i for i in order if int(acts[i]) in HIGH]
    for i in req[k:]:
        acts[i] = 0
    return acts


# ── decision features ────────────────────────────────────────────────────────────────────────────────────────────
class Features:
    """Decision features of every honeypot for one tick, and the teacher's labels. The teacher (a v3_rules rule on the
    predicted level) is held here, so the features use exactly the teacher's predicted scores and wants."""

    def __init__(self, env, cfg, fold, teacher="joint:predicted", scope="team"):
        import v3_rules as R
        from v3_knowledge import BurnTracker
        w = V.world()
        if scope not in SCOPES:
            raise ValueError(f"scope must be one of {SCOPES}")
        if (w.E.N_AGENTS, w.C.N_SLOTS) != (N_AG, N_SLOTS):
            raise RuntimeError("the feature layout is for four honeypots and three attack slots")
        coord, level, price, standing = R.split_name(teacher)
        if level != "predicted" or price or standing:
            raise ValueError("Stage 3 teachers are <coordination>:predicted (no price, no standing decoys)")
        self.parts = R.parts_of(coord)
        self.teacher_name, self.scope, self.fold = teacher, scope, fold
        self.rule = R.build(teacher, env, cfg, fold)
        self.proposal_labels = self.parts == R.COORDINATION["independent"]
        self.burn_scope = "shared" if scope == "team" else "own"      # local: the honeypot's own decoy log only
        self.burn = BurnTracker.of(env, cfg, self.burn_scope)
        self.score = env.score
        self.begin()

    def begin(self):
        self.rule.begin()
        self.burn.begin()
        # attack slots by first appearance: in any view (team), or in the honeypot's own view (local)
        self.slot_of = [{} for _ in range(N_AG)] if self.scope == "local" else {}
        self.mem = np.zeros((N_AG, MEMORY, NA + 2))

    def _slot(self, key, j):
        d = self.slot_of[j] if self.scope == "local" else self.slot_of
        if key not in d:
            if len(d) >= N_SLOTS:
                raise RuntimeError("more attacks than attack slots")
            d[key] = len(d)
        return d[key]

    def observe(self, info):
        self.rule.observe(info)
        self.burn.update(info)
        exe = [int(a) for a in info["executed"]]
        engaged = {r["ag"] for r in info["streams"] if r["ag"] is not None and r["engaged"]}
        arrived = {r["ag"] for r in info["streams"] if r["ag"] is not None}
        self.mem[:, 1:] = self.mem[:, :-1].copy()
        self.mem[:, 0] = 0.0
        for i in range(N_AG):
            self.mem[i, 0, exe[i]] = 1.0
            self.mem[i, 0, NA] = float(i in engaged)
            self.mem[i, 0, NA + 1] = float(i in arrived)

    def _attack(self, key, lab, j):
        """Per-attack values (location flags left at zero) of an attack in honeypot j's view."""
        row = np.zeros(SLOT_DIM)
        row[S_PRESENT] = 1.0
        row[S_BURN] = self.burn.posterior(key, j if self.burn_scope == "own" else None)
        live = self.rule.live
        node = live.where.get(key, 0)
        n = self.rule.logged.get(key, (None, None, 0))[2]
        row[S_N] = n / STEP_NORM
        if lab is None or not node:
            return row, None
        row[S_PRED:S_PRED + NA] = self.rule.vector(key, lab)
        row[S_LAST:S_LAST + NA] = [self.score(tuple(lab), a) for a in range(NA)]
        h = live.P.full(node)
        row[S_MOVED], row[S_GOAL], row[S_NOVEL] = h["moved"], h["goal"], float(h["novel"])
        return row, h

    def build(self, view):
        """-> (X (4, DIM) float64, labels (4,), teacher's joint action (4,))."""
        T, K, cap = int(view["tick"]), int(view["k"]), int(view["partner_capacity"])
        W = self.rule.wants(view)
        act = np.asarray(self.rule(view), np.int64)
        if self.proposal_labels:
            label = np.array([(W[i]["hi"] if W[i]["high"] else W[i]["cheap"]) if i in W else 0 for i in range(N_AG)],
                             np.int64)
            if not np.array_equal(budget(label, T, K), act):
                raise RuntimeError("the own proposals do not execute as the independent rule")
        else:
            label = act
        where, rows, slot = {}, {}, {}
        for j, ag in enumerate(view["agents"]):
            for kind in ("seen", "wired"):
                for key, lab in ag[kind]:
                    where[key] = (j, kind, lab)
                    slot[key] = self._slot(key, j)
                    rows[key] = self._attack(key, lab, j)
        blk = np.zeros((N_AG, Z_DIM))
        for j, ag in enumerate(view["agents"]):
            b = blk[j]
            b[Z_ZONE + j] = 1.0
            if j in W:
                w = W[j]
                b[Z_WANT], b[Z_HIGH], b[Z_HI5] = 1.0, float(w["high"]), float(w["hi"] == 5)
                b[Z_CHEAP + CHEAP.index(int(w["cheap"]))] = 1.0
                b[Z_MARGIN] = float(w["margin"])
            b[Z_SEEN] = len(ag["seen"]) / N_SLOTS
            b[Z_WIRED] = len(ag["wired"]) / N_SLOTS
            for kind in ("seen", "wired"):
                for key, lab in ag[kind]:
                    r, h = rows[key]
                    b[Z_BURN] = max(b[Z_BURN], r[S_BURN])
                    if h is not None:
                        b[Z_GOAL] = max(b[Z_GOAL], h["goal"])
                        b[Z_STAY] = max(b[Z_STAY], 1.0 if kind == "wired" else 1.0 - h["moved"])
        # place of each high want in the teacher's slot order (heuristics.Joint: priority = larger margin first, then
        # the rotating zone priority; rotating = the rotating zone priority), computed exactly in float64
        rank = lambda j: (j - T) % N_AG
        high = [j for j in W if W[j]["high"]]
        order = sorted(high, key=rank) if self.parts[0] == "rotating" else \
            sorted(high, key=lambda j: (-bool(W[j].get("threat")), -W[j]["margin"], rank(j)))
        for p, j in enumerate(order):
            blk[j][Z_PRIO + p] = 1.0
        X = np.zeros((N_AG, DIM))
        for i in range(N_AG):
            x = X[i]
            x[G_K], x[G_CAP], x[G_T] = K / N_AG, cap / N_AG, T / STEP_NORM
            x[G_ME + i] = 1.0
            x[G_RANK + (i - T) % N_AG] = 1.0
            for r in range(N_AG):
                j = (r + T) % N_AG
                o = Z0 + r * Z_DIM
                if self.scope == "team" or j == i:
                    x[o:o + Z_DIM] = blk[j]
                else:
                    x[o + Z_ZONE + j] = 1.0
                x[o + Z_ME] = float(j == i)
            x[O0:O0 + Z_DIM] = blk[i]
            x[O0 + Z_ME] = 1.0
            if self.scope == "local":                  # the slot order a local honeypot can see: its own want only
                for o in (O0, Z0 + rank(i) * Z_DIM):
                    x[o + Z_PRIO:o + Z_PRIO + N_AG] = 0.0
                    x[o + Z_PRIO] = float(i in W and W[i]["high"])
            for key, (j, kind, lab) in where.items():
                if self.scope == "local" and j != i:
                    continue
                o = S0 + slot[key] * SLOT_DIM
                x[o:o + SLOT_DIM] = rows[key][0]
                x[o + S_HERE] = float(j == i and kind == "seen")
                x[o + S_WIRED] = float(j == i and kind == "wired")
                x[o + S_OTHER] = float(j != i)
            x[M0:] = self.mem[i].ravel()
        return X, label, act


def decode(x, slot="priority", denied="cheap", partner="provide"):
    """The joint rule (heuristics.Joint.__call__) computed from ONE honeypot's team features alone: its own action.
    Zones are indexed by their place in the rotating priority, so rotation ties need no tick."""
    K, cap = int(round(x[G_K] * N_AG)), int(round(x[G_CAP] * N_AG))
    W, me = {}, None
    for r in range(N_AG):
        z = x[Z0 + r * Z_DIM:Z0 + (r + 1) * Z_DIM]
        if z[Z_ME] > 0.5:
            me = r
        if z[Z_WANT] > 0.5:
            W[r] = {"high": z[Z_HIGH] > 0.5, "hi": 5 if z[Z_HI5] > 0.5 else 2,
                    "cheap": CHEAP[int(np.argmax(z[Z_CHEAP:Z_CHEAP + 3]))], "margin": float(z[Z_MARGIN])}
    a = np.zeros(N_AG, np.int64)
    high = [i for i in W if W[i]["high"]]
    order = sorted(high) if slot == "rotating" else sorted(high, key=lambda i: (-W[i]["margin"], i))
    granted = order[:K]
    for i, w in W.items():
        if i in granted:
            a[i] = w["hi"]
        elif w["high"]:
            a[i] = w["cheap"] if denied == "cheap" else 0
        else:
            a[i] = w["cheap"]
    slots, room = K - len(granted), {i: cap for i in granted}
    for i in sorted(i for i in W if int(a[i]) in LURES):
        open_p = [q for q in sorted(room) if q != i and room[q] > 0]
        if open_p:
            room[open_p[0]] -= 1
            continue
        idle = [q for q in range(N_AG) if q not in W and int(a[q]) not in HIGH]
        if partner == "provide" and slots > 0 and idle:
            q = idle[0]
            a[q] = W[i]["hi"]
            room[q] = cap - 1
            slots -= 1
    return int(a[me])


def decode_rule(x, denied="cheap", partner="provide"):
    """As decode, but from the rule-branch inputs only (RULE_IDX; every other input is set to zero first) and with the
    slot order read from the place features instead of the margins: the rule branch has all the rule needs."""
    y = np.zeros(DIM)
    idx = list(RULE_IDX)
    y[idx] = np.asarray(x, np.float64)[idx]
    K, cap = int(round(y[G_K] * N_AG)), int(round(y[G_CAP] * N_AG))
    W, me, place = {}, None, {}
    for r in range(N_AG):
        z = y[Z0 + r * Z_DIM:Z0 + (r + 1) * Z_DIM]
        if z[Z_ME] > 0.5:
            me = r
        if z[Z_WANT] > 0.5:
            W[r] = {"high": z[Z_HIGH] > 0.5, "hi": 5 if z[Z_HI5] > 0.5 else 2,
                    "cheap": CHEAP[int(np.argmax(z[Z_CHEAP:Z_CHEAP + 3]))]}
        if z[Z_PRIO:Z_PRIO + N_AG].any():
            place[r] = int(np.argmax(z[Z_PRIO:Z_PRIO + N_AG]))
    a = np.zeros(N_AG, np.int64)
    granted = sorted((i for i in W if W[i]["high"]), key=lambda i: place[i])[:K]
    for i, w in W.items():
        if i in granted:
            a[i] = w["hi"]
        elif w["high"]:
            a[i] = w["cheap"] if denied == "cheap" else 0
        else:
            a[i] = w["cheap"]
    slots, room = K - len(granted), {i: cap for i in granted}
    for i in sorted(i for i in W if int(a[i]) in LURES):
        open_p = [q for q in sorted(room) if q != i and room[q] > 0]
        if open_p:
            room[open_p[0]] -= 1
            continue
        idle = [q for q in range(N_AG) if q not in W and int(a[q]) not in HIGH]
        if partner == "provide" and slots > 0 and idle:
            q = idle[0]
            a[q] = W[i]["hi"]
            room[q] = cap - 1
            slots -= 1
    return int(a[me])


def own_proposal(x):
    """The independent rule's proposal from ONE honeypot's local features: its own want's high class or cheap class."""
    for r in range(N_AG):
        z = x[Z0 + r * Z_DIM:Z0 + (r + 1) * Z_DIM]
        if z[Z_ME] > 0.5:
            if z[Z_WANT] < 0.5:
                return 0
            return (5 if z[Z_HI5] > 0.5 else 2) if z[Z_HIGH] > 0.5 else CHEAP[int(np.argmax(z[Z_CHEAP:Z_CHEAP + 3]))]
    raise ValueError("no own zone block")


# ── the actor ────────────────────────────────────────────────────────────────────────────────────────────────────
def make_actor(seed):
    torch = _torch()
    nn = torch.nn
    torch.manual_seed(int(seed))

    class BCActor(nn.Module):
        """Shared by the four honeypots (their own zone and rank are inputs). logits = rule(x[RULE_IDX]) + extra(x).
        rule: what the joint rule decides on (RULE_IDX). extra: every input, attack slots by DeepSets; its last layer
        starts at zero, so the actor is exactly the rule branch until the extra branch is trained (Stage 4). Behaviour
        cloning trains the rule branch only (bc_parameters)."""

        def __init__(self):
            super().__init__()
            self.rule = nn.Sequential(nn.Linear(RULE_DIM, HIDDEN), nn.ReLU(), nn.Linear(HIDDEN, HIDDEN), nn.ReLU(),
                                      nn.Linear(HIDDEN, NA))
            self.slot = nn.Sequential(nn.Linear(SLOT_DIM, SLOT_HIDDEN), nn.ReLU(),
                                      nn.Linear(SLOT_HIDDEN, SLOT_HIDDEN), nn.ReLU())
            last = nn.Linear(HIDDEN, NA)
            nn.init.zeros_(last.weight)
            nn.init.zeros_(last.bias)
            self.extra = nn.Sequential(nn.Linear(S0 + M_DIM + 2 * SLOT_HIDDEN, HIDDEN), nn.ReLU(), last)
            self.register_buffer("rule_idx", torch.tensor(RULE_IDX, dtype=torch.long))

        def bc_parameters(self):
            return list(self.rule.parameters())

        def extra_logits(self, x):
            B = x.shape[0]
            s = x[:, S0:M0].reshape(B, N_SLOTS, SLOT_DIM)
            p = s[..., S_PRESENT:S_PRESENT + 1]
            e = self.slot(s) * p
            mx = torch.where(p > 0, e, torch.full_like(e, -1e4)).max(1).values
            mx = torch.where(p.sum(1) > 0, mx, torch.zeros_like(mx))
            return self.extra(torch.cat([x[:, :S0], x[:, M0:], e.sum(1), mx], 1))

        def forward(self, x):
            return self.rule(x[:, self.rule_idx]) + self.extra_logits(x)

    return BCActor()


def weights_sha(actor):
    h = hashlib.sha256()
    for k, v in sorted(actor.state_dict().items()):
        h.update(k.encode())
        h.update(np.ascontiguousarray(v.detach().cpu().numpy(), np.float32).tobytes())
    return h.hexdigest()


def greedy(actor, X):
    torch = _torch()
    with torch.no_grad():
        return actor(torch.as_tensor(np.asarray(X, np.float32))).argmax(-1).numpy().astype(np.int64)


class BCPolicy:
    """The BC actor as a rule for v3_headroom.play: greedy action of each honeypot from its own features. Counts how
    often it gives the teacher's label (proposal labels: compared after the simulator's budget)."""
    privileged = False

    def __init__(self, env, cfg, fold, teacher, scope, actor, chooser=None):
        self.f = Features(env, cfg, fold, teacher, scope)
        self.actor, self.name = actor, f"bc[{scope}]<{teacher}"
        self.choose = chooser or (lambda X: greedy(self.actor, X))       # chooser: tests only (a hand decoder)
        self.n = {"agent_ticks": 0, "agent_agree": 0, "ticks": 0, "joint_agree": 0}

    def begin(self):
        self.f.begin()

    def observe(self, info):
        self.f.observe(info)

    def __call__(self, view):
        X, label, act = self.f.build(view)
        a = np.asarray(self.choose(X), np.int64)
        T, K = int(view["tick"]), int(view["k"])
        mine, theirs = (budget(a, T, K), act) if self.f.proposal_labels else (a, label)
        self.n["agent_ticks"] += N_AG
        self.n["agent_agree"] += int((a == label).sum())
        self.n["ticks"] += 1
        self.n["joint_agree"] += int(np.array_equal(budget(mine, T, K), budget(theirs, T, K)))
        return a


class _NoBank:
    """mf_bundles.TrainBundles asks for a frozen-encoder history table per attack; the v3 actor reads none."""

    def table(self, spec):
        return None


# ── one cell ─────────────────────────────────────────────────────────────────────────────────────────────────────
def collect(feats, ad, source, n, actor, beta, rng):
    """n training bundles; acting policy: teacher with probability beta per tick, else the BC policy (greedy)."""
    Xs, Ys, n_ticks, n_student, agree = [], [], 0, 0, 0
    for _ in range(n):
        bundle, _, _ = source.next()
        ad.reset(bundle)
        feats.begin()
        while not ad.done:
            view = ad.env.view()
            X, label, act = feats.build(view)
            if actor is None or rng.random() < beta:
                a = act
            else:
                a = greedy(actor, X)
                n_student += 1
                agree += int((a == label).all())
            Xs.append(X)
            Ys.append(label)
            _, _, info, _ = ad.step(a)
            feats.observe(info)
            n_ticks += 1
    return (np.concatenate(Xs).astype(np.float32), np.concatenate(Ys),
            {"bundles": n, "ticks": n_ticks, "student_ticks": n_student,
             "student_ticks_all_agree": agree / n_student if n_student else None})


def fit(actor, opt, X, Y, epochs, seed):
    torch = _torch()
    Xt, Yt = torch.as_tensor(X), torch.as_tensor(Y)
    g = torch.Generator().manual_seed(int(seed))
    loss_fn = torch.nn.CrossEntropyLoss()
    actor.train()
    last = None
    for _ in range(epochs):
        perm = torch.randperm(len(Xt), generator=g)
        tot, nb = 0.0, 0
        for k in range(0, len(Xt), BATCH):
            idx = perm[k:k + BATCH]
            loss = loss_fn(actor(Xt[idx]), Yt[idx])
            opt.zero_grad()
            loss.backward()
            opt.step()
            tot, nb = tot + float(loss), nb + 1
        last = tot / max(nb, 1)
    actor.eval()
    with torch.no_grad():
        acc = float((actor(Xt).argmax(-1) == Yt).float().mean())
    return {"loss": last, "train_accuracy": acc, "samples": int(len(Xt))}


def run_cell(arm, fold, seed, out_dir, smoke=False):
    """Train one BC policy and score it with its teacher on the seed's development score bundles."""
    import v3_headroom as HR
    import v3_rules as R
    torch = _torch()
    t0 = time.time()
    w = V.world()
    scope, teacher = ARMS[arm]
    rounds = SMOKE["rounds"] if smoke else ROUNDS
    per = SMOKE["bundles"] if smoke else BUNDLES_PER_ROUND
    epochs = SMOKE["epochs"] if smoke else EPOCHS
    ad = w.MA.FrontAdapter(w.cfg, w.crules)
    feats = Features(ad.env, w.cfg, fold, teacher, scope)
    source = w.B.TrainBundles(fold, int(seed), w.cfg, _NoBank(), 0.0)
    rng = np.random.default_rng(MIX_SEED + int(seed))
    actor = make_actor(seed)
    opt = torch.optim.Adam(actor.bc_parameters(), lr=LR)                 # the rule branch only
    Xall, Yall, log = [], [], []
    for r in range(rounds):
        X, Y, c = collect(feats, ad, source, per, None if r == 0 else actor, BETAS[r] if r < len(BETAS) else 0.0, rng)
        Xall.append(X)
        Yall.append(Y)
        f = fit(actor, opt, np.concatenate(Xall), np.concatenate(Yall), epochs[r], 1000 * int(seed) + r)
        log.append(dict(round=r, beta=BETAS[r], **c, **f))
    bundles = (V.dev_bundles(fold, int(seed) + V.SCORE_OFFSET, SMOKE["score_bundles"]) if smoke
               else V.score_bundles(fold, seed))
    HR._R = R
    rows_t, cal_t, goals_t = HR.play(teacher, bundles, fold)
    holder = {}

    def make(env):
        holder["p"] = BCPolicy(env, w.cfg, fold, teacher, scope, actor)
        return holder["p"]

    rows_s, cal_s, goals_s = HR.play(make, bundles, fold)
    n = holder["p"].n
    out_dir.mkdir(parents=True, exist_ok=True)
    torch.save(actor.state_dict(), out_dir / "actor.pt")
    keys = [[b.key.get("runs"), b.key.get("offsets")] for b in bundles]
    res = {"version": VERSION, "arm": arm, "scope": scope, "teacher": teacher, "fold": fold, "seed": int(seed),
           "smoke": bool(smoke), "student": HR.summary_of(rows_s), "teacher_summary": HR.summary_of(rows_t),
           "goal_commands": {"student": goals_s, "teacher": goals_t},
           "agreement": {"agent": n["agent_agree"] / n["agent_ticks"], "joint_executed": n["joint_agree"] / n["ticks"],
                         **n},
           "training": log, "weights_sha256": weights_sha(actor), "bundle_keys_sha256": w.paths.fingerprint(keys),
           "score_bundles": len(bundles), "code": code_identity(), "encoders": R.encoder_ids(),
           "torch": torch.__version__, "numpy": np.__version__, "seconds": time.time() - t0,
           "values": {"rounds": rounds, "betas": list(BETAS[:rounds]), "bundles_per_round": per, "epochs": list(epochs),
                      "batch": BATCH, "lr": LR, "hidden": HIDDEN, "slot_hidden": SLOT_HIDDEN, "memory": MEMORY,
                      "rule_inputs": RULE_DIM, "inputs": DIM}}
    (out_dir / "result.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res


# ── many cells ───────────────────────────────────────────────────────────────────────────────────────────────────
def _init_worker():
    V.load(DATASET)
    _torch()


def _job(job):
    arm, fold, seed, out, smoke = job
    res = run_cell(arm, fold, seed, Path(out), smoke)
    return arm, fold, seed, res["seconds"], res["agreement"]["agent"]


def cell_dir(root, arm, fold, seed):
    return Path(root) / "cells" / arm / fold / f"s{seed}"


def run_all(arms, folds, seeds, workers, root, smoke=False):
    jobs = []
    now = code_identity()
    for arm in arms:
        for f in folds:
            for s in seeds:
                d = cell_dir(root, arm, f, s)
                p = d / "result.json"
                if p.exists() and not smoke:
                    old = json.loads(p.read_text(encoding="utf-8"))
                    if old.get("code") == now and (d / "actor.pt").exists():
                        continue
                jobs.append((arm, f, s, str(d), smoke))
    print(f"{len(jobs)} cells to run ({len(arms) * len(folds) * len(seeds) - len(jobs)} already done)", flush=True)
    if not jobs:
        return
    t0 = time.time()
    if workers <= 1:
        for j in jobs:
            print(_job(j), f"{time.time() - t0:.0f}s", flush=True)
        return
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker) as ex:
        for k, r in enumerate(ex.map(_job, jobs), 1):
            print(f"[{k}/{len(jobs)}] {r[0]} {r[1]} s{r[2]}: {r[3]:.0f}s, agreement {r[4]:.4f} "
                  f"({time.time() - t0:.0f}s)", flush=True)


# ── report ───────────────────────────────────────────────────────────────────────────────────────────────────────
def _val(s, m):
    x = s[m]
    return x["value"] if isinstance(x, dict) else x


def report(root=OUT, folds=None, seeds=None):
    import v3_headroom as HR
    w = V.world()
    folds = tuple(folds or w.dev_folds)
    seeds = tuple(seeds or V.LEARNER_SEEDS)
    stage2 = V.RESULTS / "stage2" / "camlds_camlds" / "jobs"
    now = code_identity()
    out = {"version": VERSION, "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "folds": folds, "seeds": seeds,
           "gate": {"arm": GATE_ARM, "tolerance": GATE_TOLERANCE}, "arms": {}, "problems": []}
    for arm, (scope, teacher) in ARMS.items():
        cells = {}
        for f in folds:
            for s in seeds:
                p = cell_dir(root, arm, f, s) / "result.json"
                if not p.exists():
                    out["problems"].append(f"missing {arm} {f} s{s}")
                    continue
                r = json.loads(p.read_text(encoding="utf-8"))
                if r["code"] != now:
                    out["problems"].append(f"{arm} {f} s{s}: written with other code")
                j = stage2 / f"{f}_s{s}.json"
                if j.exists():
                    ref = json.loads(j.read_text(encoding="utf-8"))["rules"][teacher]["summary"]
                    if ref != r["teacher_summary"]:
                        out["problems"].append(f"{arm} {f} s{s}: the teacher differs from its Stage 2 job")
                cells.setdefault(f, {})[s] = r
        if not cells:
            continue
        stu = {f: {s: c["student"] for s, c in v.items()} for f, v in cells.items()}
        tea = {f: {s: c["teacher_summary"] for s, c in v.items()} for f, v in cells.items()}
        rec = {"scope": scope, "teacher": teacher, "cells": sum(map(len, cells.values())), "metrics": {},
               "agreement": float(np.mean([c["agreement"]["agent"] for v in cells.values() for c in v.values()])),
               "joint_agreement": float(np.mean([c["agreement"]["joint_executed"] for v in cells.values()
                                                 for c in v.values()])),
               "train_accuracy": float(np.mean([c["training"][-1]["train_accuracy"] for v in cells.values()
                                                for c in v.values()]))}
        passed = True
        for m in METRICS:
            ls, lt = HR.level(stu, m), HR.level(tea, m)
            c = HR.contrast(stu, tea, m)
            rel = BETTER[m] * (ls - lt) / abs(lt) if lt else None
            ok = rel is not None and rel >= -GATE_TOLERANCE
            passed &= ok
            rec["metrics"][m] = {"student": ls, "teacher": lt, "difference": c, "relative_better": rel, "within": ok}
        rec["within_tolerance_on_every_endpoint"] = passed
        out["arms"][arm] = rec
    learners = {}
    try:
        lv = HR.learner_values(DATASET, "camlds", folds, seeds)
        learners = {k: {m: HR.level(v, m) for m in METRICS} for k, v in lv.items()}
    except Exception as ex:  # reference only
        out["problems"].append(f"frozen learners not read: {ex}")
    out["learners"] = learners
    g = out["arms"].get(GATE_ARM)
    out["gate"]["passed"] = bool(g and g["within_tolerance_on_every_endpoint"] and g["cells"] == len(folds) * len(seeds)
                                 and not [p for p in out["problems"] if p.startswith(GATE_ARM)])
    root.mkdir(parents=True, exist_ok=True)
    (root / "STAGE3.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    write_md(out, root / "STAGE3.md")
    return out


def _f(x, d=3):
    return "–" if x is None else f"{x:.{d}f}"


def write_md(o, path):
    L = [f"# Stage 3: behaviour cloning of the decision rule (development data)", "",
         f"{o['version']}; written {o['written']}. CAM-LDS, folds {', '.join(o['folds'])}, seeds "
         f"{o['seeds'][0]}-{o['seeds'][-1]}, the learners' own score bundles (select runs, 240 per seed). "
         "Development data, not an independent evaluation.", "",
         f"**Gate** (PLAN.md Stage 3): `{o['gate']['arm']}` within {100 * o['gate']['tolerance']:.0f}% of its rule on "
         f"every endpoint: **{'PASS' if o['gate'].get('passed') else 'FAIL'}**.", "",
         "| Arm | Scope | Teacher | Cells | Agreement (honeypot-ticks) | Joint action agreement | Training accuracy |",
         "|---|---|---|---|---|---|---|"]
    for a, r in o["arms"].items():
        L.append(f"| {a} | {r['scope']} | {r['teacher']} | {r['cells']} | {_f(r['agreement'], 4)} | "
                 f"{_f(r['joint_agreement'], 4)} | {_f(r['train_accuracy'], 4)} |")
    L += ["", "| Arm | Endpoint | BC policy | Teacher | BC − teacher [95% interval] | Relative (+ = better) | Within 2% |",
          "|---|---|---|---|---|---|---|"]
    for a, r in o["arms"].items():
        for m, x in r["metrics"].items():
            c = x["difference"] or {}
            ci = f"{_f(c.get('mean'))} [{_f(c.get('low'))}, {_f(c.get('high'))}]" if c else "–"
            rel = "–" if x["relative_better"] is None else f"{100 * x['relative_better']:+.2f}%"
            L.append(f"| {a} | {m} | {_f(x['student'])} | {_f(x['teacher'])} | {ci} | {rel} | "
                     f"{'yes' if x['within'] else '**no**'} |")
    if o.get("learners"):
        L += ["", "Frozen learners on the same bundles (reference, not part of the gate):", "",
              "| Learner | E1 | P1 | depth | cost per engaged |", "|---|---|---|---|---|"]
        for k, v in o["learners"].items():
            L.append(f"| {k} | " + " | ".join(_f(v[m]) for m in METRICS) + " |")
    L += ["", "Problems: " + ("; ".join(o["problems"]) if o["problems"] else "none")]
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--arms", nargs="*", default=list(ARMS))
    ap.add_argument("--folds", nargs="*", default=None)
    ap.add_argument("--seeds", nargs="*", type=int, default=None)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args(argv)
    V.load(DATASET)
    _torch()
    for arm in a.arms:
        if arm not in ARMS:
            raise SystemExit(f"unknown arm {arm}; arms: {list(ARMS)}")
    w = V.world()
    if a.report:
        o = report(OUT, a.folds, a.seeds)
        print(f"STAGE3 gate {'PASS' if o['gate'].get('passed') else 'FAIL'}; problems: {o['problems'] or 'none'}")
        return 0
    if a.smoke:
        tmp = Path(tempfile.mkdtemp(prefix="v3_stage3_smoke_"))
        try:
            run_all(a.arms, a.folds or SMOKE["folds"], a.seeds or SMOKE["seeds"], 1, tmp, smoke=True)
            for arm in a.arms:
                for f in a.folds or SMOKE["folds"]:
                    for s in a.seeds or SMOKE["seeds"]:
                        r = json.loads((cell_dir(tmp, arm, f, s) / "result.json").read_text(encoding="utf-8"))
                        print(f"SMOKE {arm} {f} s{s}: agreement {r['agreement']['agent']:.3f}, E1 student "
                              f"{_val(r['student'], 'E1'):.3f} teacher {_val(r['teacher_summary'], 'E1'):.3f}, "
                              f"{r['seconds']:.0f}s")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        print("SMOKE PASS")
        return 0
    for f in a.folds or ():
        if f not in w.dev_folds:
            raise SystemExit(f"Stage 3 uses the development folds {w.dev_folds} only")
    run_all(a.arms, tuple(a.folds or w.dev_folds), tuple(a.seeds or V.LEARNER_SEEDS), a.workers, OUT)
    o = report(OUT)
    print(f"STAGE3 gate {'PASS' if o['gate'].get('passed') else 'FAIL'}; problems: {o['problems'] or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
