# -*- coding: utf-8 -*-
"""Rules for the Stage 1 headroom study (EEMARL v3). No learning.

Built on concurrent/heuristics.py (frozen 2026-12-18), imported read-only: its joint rule with four switchable parts
(information level, slot allocation, denied-response handling, partner provision), its local want of one attack and
its 'high wins' combination. v3 adds information levels. The three frozen levels are handed to the frozen code
unchanged, and test_v3.py checks that they give exactly the frozen actions and the committed P1-study numbers.

Information levels (what the honeypots use; DEPLOYABLE = past only, nothing a defender cannot log)
  allowed            DEPLOYABLE (frozen 'allowed'): per honeypot, the attacks in its zone after the last tick and the
                     attacks redirected to it, each with the command executed LAST (v.1's local view)
  allowed_burn       DEPLOYABLE: 'allowed' without the attacks whose burn posterior (v3_knowledge.BurnTracker, shared
                     decoy logs) is at least TAU = 0.5
  allowed_sum        DEPLOYABLE: 'allowed', but a zone with two or more attacks answers the largest SUMMED score over
                     their commands (the two-stream rule of the frozen 'current_goal' level) instead of 'high wins'
  lookup             DEPLOYABLE: the attacks of 'allowed', each answered for the EXPECTED response scores of its next
                     command under a first-order count model of technique sets (next set given the last one), fitted on
                     the fold's training runs only (the runs the frozen encoders were trained on), with additive
                     back-off ALPHA = 1 to the training marginal. 'allowed' is the same rule with 'next = last'. This is
                     the count-lookup predictor of PLAN.md Stage 2, used as a decision rule
  lookup_burn        DEPLOYABLE: 'lookup' without the attacks whose burn posterior is at least TAU
  lookup_sum         DEPLOYABLE: 'lookup' with the summed two-stream rule of 'allowed_sum'
  zone               PRIVILEGED, zone only: the zone in which each attack's command executes THIS tick, with the command
                     executed last as its techniques (an attack with no command executed yet gives no want)
  tech               PRIVILEGED, techniques only: the CURRENT command of each attack of 'allowed', assumed to execute in
                     that honeypot's zone
  current            PRIVILEGED (frozen 'current'): the current command of every attack and the zone it executes in
  current_burn       PRIVILEGED: 'current' without the attacks that are already exposed
  current_goal       PRIVILEGED (frozen 'current_goal'): 'current' + which current commands are goal commands in their
                     target zone (a zone with one answers it first)
  current_goal_burn  PRIVILEGED: 'current_goal' without exposed attacks

Coordination (frozen parts; held fixed inside a comparison)
  independent  rotating slots, ordinary when denied, no partner provision: each zone acts alone (decentralised)
  joint        priority slots, cheap answer when denied, partner provision: needs every zone's intention before
               acting, so it is a CENTRALISED reference (or what announce-then-act could reach)

Standing decoys (deployable rules only)
  <rule>+low   the deployable rule, but every zone it gives no want (no attack seen there after the last tick, none
               redirected there) and leaves at ordinary answers low_network instead: low-interaction decoys on every
               host, upgraded where attackers are. It can answer the first command of an attack in a new zone, which
               no information level above can. Partner provision and every other response are kept

Simple rules
  null       ordinary in every zone
  fixed_a    response a in every zone, every tick (the K = 2 budget turns extra high requests into ordinary);
             best_fixed is the best of fixed_1 .. fixed_5 on development data
  present_a  DEPLOYABLE: response a in the zones with an attack seen there after the last tick or redirected there,
             ordinary in the others

Privileged rules are references: they are neither policies nor proven upper bounds (they are not optimal planners).
"""
from __future__ import annotations

import numpy as np

from v3_knowledge import BurnTracker
from v3_setup import world

LEVELS = ("allowed", "allowed_burn", "allowed_sum", "lookup", "lookup_burn", "lookup_sum", "zone", "tech", "current",
          "current_burn", "current_goal", "current_goal_burn")
DEPLOYABLE_LEVELS = frozenset(("allowed", "allowed_burn", "allowed_sum", "lookup", "lookup_burn", "lookup_sum"))
NEEDS_FOLD = frozenset(("lookup", "lookup_burn", "lookup_sum"))     # fitted on the fold's training runs
SUMMED = frozenset(("allowed_sum", "lookup_sum"))                   # summed two-stream rule
BURN_LEVELS = frozenset(("allowed_burn", "lookup_burn"))            # deployable burn posterior
ALPHA = 1.0                                          # back-off weight of the training marginal (fixed, not tuned)
FROZEN_LEVELS = frozenset(("allowed", "current", "current_goal"))
COORDINATION = {"independent": ("rotating", "ordinary", "none"), "joint": ("priority", "cheap", "provide")}
TAU = 0.5
SHORT = {0: "ordinary", 1: "low_network", 2: "high_environment", 3: "lure_credential", 4: "lure_file", 5: "high_persona"}


_W = world()                                         # v3_setup.load(dataset) must come first
H, E = _W.H, _W.E


def canon(labels):
    """Hashable technique set of one command."""
    return tuple(sorted(labels))


class Lookup:
    """First-order count model of the next command's technique set, fitted on one fold's training runs only."""

    def __init__(self, fold):
        runs = _W.MF.all_runs()
        self.fold = fold
        self.runs = tuple(_W.MF.encoder_fold(fold)["train_runs"])
        self.trans, self.marg, self.rep = {}, {}, {}
        for rid in self.runs:
            cmds = [tuple(c) for c in runs[rid]["commands"]]
            for c in cmds:
                self.rep.setdefault(canon(c), c)
            for a, b in zip(cmds, cmds[1:]):
                ka, kb = canon(a), canon(b)
                row = self.trans.setdefault(ka, {})
                row[kb] = row.get(kb, 0) + 1
                self.marg[kb] = self.marg.get(kb, 0) + 1
        self.n_marg = sum(self.marg.values())
        if not self.n_marg:
            raise RuntimeError(f"{fold}: no training transitions")

    def distribution(self, last):
        """P(next technique set | last command's techniques): counts + ALPHA x training marginal."""
        row = self.trans.get(canon(last), {})
        n = sum(row.values())
        return {k: (row.get(k, 0) + ALPHA * m / self.n_marg) / (n + ALPHA) for k, m in self.marg.items()}


_LOOKUP = {}


def lookup_table(fold):
    if fold not in _LOOKUP:
        _LOOKUP[fold] = Lookup(fold)
    return _LOOKUP[fold]


def arriving_zone(s):
    """PRIVILEGED: the zone in which stream s executes its current command (a redirect wins, as in sim.step)."""
    return s.pending if s.pending >= 0 else int(s.spec.positions[s.t])


class InfoJoint(H.Joint):
    """heuristics.Joint with the v3 information levels. Decisions are the frozen Joint.__call__ on these wants."""

    def __init__(self, env, cfg, info="allowed", slot="rotating", denied="ordinary", partner="none", tau=TAU, fold=None):
        if info not in LEVELS:
            raise ValueError(f"unknown information level {info!r}; levels: {LEVELS}")
        if info in NEEDS_FOLD and fold is None:
            raise ValueError(f"level {info!r} is fitted on a fold's training runs: give the fold")
        super().__init__(env, info if info in FROZEN_LEVELS else "allowed", slot, denied, partner)
        self.info, self.tau = info, float(tau)
        self.privileged = info not in DEPLOYABLE_LEVELS
        self.name = f"{info}/{slot}/{denied}/{partner}"
        self.tracker = BurnTracker.of(env, cfg) if info in BURN_LEVELS else None
        self.table = lookup_table(fold) if info in NEEDS_FOLD else None
        self._scores, self._expected = {}, {}

    def expected(self, last):
        """Expected response scores of the next command of an attack whose last command had techniques `last`."""
        key = canon(last)
        if key not in self._expected:
            sc = np.zeros(6)
            for k, p in self.table.distribution(last).items():
                if k not in self._scores:
                    self._scores[k] = np.array([self.env.score(self.table.rep[k], a) for a in range(6)])
                sc += p * self._scores[k]
            self._expected[key] = [float(x) for x in sc]
        return self._expected[key]

    def begin(self):
        if self.tracker is not None:
            self.tracker.begin()

    def observe(self, info):
        if self.tracker is not None:
            self.tracker.update(info)

    def wants(self, view):
        env, info = self.env, self.info
        if info in FROZEN_LEVELS:
            return H.agent_wants(env, view, info)
        out = {}
        if info in NEEDS_FOLD or info == "allowed_sum":
            for i, a in enumerate(view["agents"]):
                scs = [self.expected(lab) if self.table is not None else [env.score(lab, x) for x in range(6)]
                       for key, lab in a["seen"] + a["wired"]
                       if lab is not None and (self.tracker is None or self.tracker.posterior(key) < self.tau)]
                if scs:
                    out[i] = (H._want([sum(s[x] for s in scs) for x in range(6)]) if info in SUMMED
                              else H._combine([H._want(s) for s in scs]))
            return out
        if info in ("allowed_burn", "tech"):
            by = {s.key: s for s in env.active()} if info == "tech" else None
            for i, a in enumerate(view["agents"]):
                items = a["seen"] + a["wired"]
                if info == "allowed_burn":
                    labs = [lab for key, lab in items if self.tracker.posterior(key) < self.tau]
                else:
                    labs = [by[key].spec.commands[by[key].t] for key, _ in items if key in by]
                ws = [w for w in (H.stream_want(env, lab) for lab in labs) if w is not None]
                if ws:
                    out[i] = H._combine(ws)
            return out
        drop, goal = info.endswith("_burn"), info.startswith("current_goal")
        per = [[] for _ in range(E.N_AGENTS)]
        for s in env._stream_order(env.active()):
            if drop and s.burned:
                continue
            nz = arriving_zone(s)
            ag = E.ZONE_AGENT.get(nz)
            if ag is None:
                continue
            if info == "zone":
                if s.last_labels is not None:
                    per[ag].append((s.last_labels, False))
            else:
                per[ag].append((s.spec.commands[s.t], goal and bool(s.spec.goal_cmd[s.t]) and nz == s.spec.target))
        for i, items in enumerate(per):
            if not items:
                continue
            if not goal:
                out[i] = H._combine([H.stream_want(env, lab) for lab, _ in items])
                continue
            threat = [lab for lab, g in items if g]
            if threat:
                out[i] = dict(H.stream_want(env, threat[0]), threat=True)
            else:
                out[i] = H._want([sum(env.score(lab, a) for lab, _ in items) for a in range(6)])
        return out


class Fixed:
    privileged = False

    def __init__(self, a: int):
        self.a = int(a)
        self.name = "null" if self.a == 0 else f"fixed_{SHORT[self.a]}"

    def __call__(self, view):
        return np.full(E.N_AGENTS, self.a, np.int64)


class Present:
    privileged = False

    def __init__(self, a: int):
        if not 1 <= int(a) <= 5:
            raise ValueError("present_a needs a response other than ordinary")
        self.a = int(a)
        self.name = f"present_{SHORT[self.a]}"

    def __call__(self, view):
        return np.array([self.a if (ag["seen"] or ag["wired"]) else 0 for ag in view["agents"]], np.int64)


class Standing:
    """Standing low_network decoys on top of a deployable rule (see '+low' above)."""
    privileged = False

    def __init__(self, base, a=1):
        if base.privileged:
            raise ValueError("standing decoys are defined for deployable rules only")
        self.base, self.a = base, int(a)
        self.name = f"{base.name}+{SHORT[self.a]}"

    def begin(self):
        self.base.begin()

    def observe(self, info):
        self.base.observe(info)

    def __call__(self, view):
        x = np.asarray(self.base(view), np.int64).copy()
        wants = self.base.wants(view)
        for i in range(E.N_AGENTS):
            if i not in wants and x[i] == 0:
                x[i] = self.a
        return x


STANDING = "+low"


def names():
    """Every rule of the headroom study, in report order."""
    return (["null"] + [f"fixed_{a}" for a in range(1, 6)] + [f"present_{a}" for a in range(1, 6)]
            + [f"{c}:{lv}" for c in COORDINATION for lv in LEVELS]
            + [f"{c}:{lv}{STANDING}" for c in COORDINATION for lv in LEVELS if lv in DEPLOYABLE_LEVELS])


def is_deployable(name: str) -> bool:
    if name == "null" or name.startswith(("fixed_", "present_")):
        return True
    return name.split(":", 1)[1].removesuffix(STANDING) in DEPLOYABLE_LEVELS


def label(name: str) -> str:
    """Readable name: fixed_1 -> fixed low_network."""
    for p in ("fixed_", "present_"):
        if name.startswith(p):
            return f"{p[:-1]} {SHORT[int(name[len(p):])]}"
    return name


def build(name: str, env, cfg, fold=None):
    """A fresh rule bound to `env` (the simulator it plays in). `fold`: needed by the levels fitted on a fold's
    training runs (NEEDS_FOLD); ignored by the others."""
    if name == "null":
        return Fixed(0)
    if name.startswith("fixed_"):
        return Fixed(int(name[6:]))
    if name.startswith("present_"):
        return Present(int(name[8:]))
    if name.endswith(STANDING):
        return Standing(build(name.removesuffix(STANDING), env, cfg, fold), 1)
    coord, level = name.split(":", 1)
    if coord not in COORDINATION:
        raise ValueError(f"unknown coordination {coord!r}")
    return InfoJoint(env, cfg, level, *COORDINATION[coord], fold=fold)
