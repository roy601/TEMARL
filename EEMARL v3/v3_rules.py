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
  lookup2            DEPLOYABLE (Stage 2): 'lookup' with a second-order count model (next set given the last TWO sets),
                     backed off (ALPHA) to the first-order distribution. Reads each attack's logged command records
                     (observe): the comparator a learned encoder has to beat
  lookup2_burn, lookup2_sum            as for lookup
  predicted          DEPLOYABLE (Stage 2): the attacks of 'allowed', each answered for the response scores of its next
                     command PREDICTED by the fold's encoder v3 (v3_encoder.py, trained on the fold's training runs only),
                     run live on the logged command records (techniques and executed zone of every command so far)
  predicted_burn, predicted_sum        as for lookup
  zone               PRIVILEGED, zone only: the zone in which each attack's command executes THIS tick, with the command
                     executed last as its techniques (an attack with no command executed yet gives no want)
  tech               PRIVILEGED, techniques only: the CURRENT command of each attack of 'allowed', assumed to execute in
                     that honeypot's zone
  current            PRIVILEGED (frozen 'current'): the current command of every attack and the zone it executes in
  current_burn       PRIVILEGED: 'current' without the attacks that are already exposed
  current_goal       PRIVILEGED (frozen 'current_goal'): 'current' + which current commands are goal commands in their
                     target zone (a zone with one answers it first)
  current_goal_burn  PRIVILEGED: 'current_goal' without exposed attacks
  <x>_burn_own       DEPLOYABLE (audit, 2026-12-26): <x>_burn with the burn posterior of the honeypot's OWN decoy log
                     (v3_knowledge scope 'own'), for x in allowed, lookup, lookup2, predicted. The plain <x>_burn levels
                     use the SHARED decoy log of every honeypot (a deception console / SIEM)

Information scope of the deployable levels (what crosses zones)
  allowed, lookup      the honeypot's own view: attacks in its zone and attacks handed to it, with the command executed
                       last (a handed-over attack's last command executed in the luring zone: the handoff passes it on)
  lookup2, predicted   as above, plus each such attack's earlier logged commands in every zone (shared attack log)
  *_burn               shared decoy log; *_burn_own: own decoy log + whether another zone executed high that tick
  The frozen learners' actors see more: every active attack's encoded history and the occupancy of every zone.

Coordination (frozen parts; held fixed inside a comparison)
  independent  rotating slots, ordinary when denied, no partner provision: each zone acts alone (decentralised). The
               frozen rule assigns the K slots itself, but in exactly the simulator's own rotating budget order, so it
               equals every zone proposing its own want and the simulator's budget deciding (test_v3.py checks this)
  joint        priority slots, cheap answer when denied, partner provision: needs every zone's intention before
               acting, so it is a CENTRALISED reference (or what announce-then-act could reach)
  <slot>.<denied>.<partner>   any of the 8 combinations of the three frozen parts, e.g. 'priority.ordinary.none'
               (audit: the factorial ablation of independent -> joint)

Spending (audit, 2026-12-26)
  <coord>:<level>@<price>   the rule answers response scores minus price x response cost (the declared costs), so a
               high response is wanted only if its score margin over the best cheap response exceeds price x (0.5 -
               0.1). price 0 is the rule itself; a negative price is a subsidy (high responses are wanted even at a
               score margin below 0, so the rule spends more). A sweep over prices traces the rule's spending curve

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

import itertools
import math

import numpy as np

from v3_knowledge import BurnTracker
from v3_setup import RESULTS, world

LEVELS = ("allowed", "allowed_burn", "allowed_sum", "lookup", "lookup_burn", "lookup_sum", "lookup2", "lookup2_burn",
          "lookup2_sum", "predicted", "predicted_burn", "predicted_sum", "zone", "tech", "current", "current_burn",
          "current_goal", "current_goal_burn", "allowed_burn_own", "lookup_burn_own", "lookup2_burn_own",
          "predicted_burn_own")
OWN_BURN_LEVELS = frozenset(("allowed_burn_own", "lookup_burn_own", "lookup2_burn_own", "predicted_burn_own"))
STAGE1_LEVELS = ("allowed", "allowed_burn", "allowed_sum", "lookup", "lookup_burn", "lookup_sum", "zone", "tech",
                 "current", "current_burn", "current_goal", "current_goal_burn")       # the levels of Stage 1, in order
LOOKUP_LEVELS = frozenset(("lookup", "lookup_burn", "lookup_sum", "lookup_burn_own"))
LOOKUP2_LEVELS = frozenset(("lookup2", "lookup2_burn", "lookup2_sum", "lookup2_burn_own"))
PREDICTED_LEVELS = frozenset(("predicted", "predicted_burn", "predicted_sum", "predicted_burn_own"))
NEEDS_FOLD = LOOKUP_LEVELS | LOOKUP2_LEVELS | PREDICTED_LEVELS       # fitted on the fold's training runs
DEPLOYABLE_LEVELS = frozenset(("allowed", "allowed_burn", "allowed_sum", "allowed_burn_own")) | NEEDS_FOLD
SUMMED = frozenset(("allowed_sum", "lookup_sum", "lookup2_sum", "predicted_sum"))              # summed two-stream rule
BURN_LEVELS = frozenset(("allowed_burn", "lookup_burn", "lookup2_burn", "predicted_burn")) | OWN_BURN_LEVELS
ALPHA = 1.0                                          # back-off weight of the training marginal (fixed, not tuned)
FROZEN_LEVELS = frozenset(("allowed", "current", "current_goal"))
COORDINATION = {"independent": ("rotating", "ordinary", "none"), "joint": ("priority", "cheap", "provide")}
PRICE = "@"                                          # <coord>:<level>@<price>: answers score - price x cost (< 0: subsidy)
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
        self.trans, self.marg, self.rep, self.trans2 = {}, {}, {}, {}
        for rid in self.runs:
            cmds = [tuple(c) for c in runs[rid]["commands"]]
            for c in cmds:
                self.rep.setdefault(canon(c), c)
            for a, b in zip(cmds, cmds[1:]):
                ka, kb = canon(a), canon(b)
                row = self.trans.setdefault(ka, {})
                row[kb] = row.get(kb, 0) + 1
                self.marg[kb] = self.marg.get(kb, 0) + 1
            for a, b, c in zip(cmds, cmds[1:], cmds[2:]):
                row = self.trans2.setdefault((canon(a), canon(b)), {})
                row[canon(c)] = row.get(canon(c), 0) + 1
        self.n_marg = sum(self.marg.values())
        if not self.n_marg:
            raise RuntimeError(f"{fold}: no training transitions")

    def distribution(self, last):
        """P(next technique set | last command's techniques): counts + ALPHA x training marginal."""
        row = self.trans.get(canon(last), {})
        n = sum(row.values())
        return {k: (row.get(k, 0) + ALPHA * m / self.n_marg) / (n + ALPHA) for k, m in self.marg.items()}

    def distribution2(self, prev, last):
        """P(next set | the last two commands' sets): counts + ALPHA x the first-order distribution. Without a previous
        command it is the first-order distribution."""
        base = self.distribution(last)
        if prev is None:
            return base
        row = self.trans2.get((canon(prev), canon(last)), {})
        n = sum(row.values())
        return {k: (row.get(k, 0) + ALPHA * p) / (n + ALPHA) for k, p in base.items()}


_LOOKUP = {}


def lookup_table(fold):
    if fold not in _LOOKUP:
        _LOOKUP[fold] = Lookup(fold)
    return _LOOKUP[fold]


_PREDICTORS = {}


def predictor_of(fold):
    """The fold's encoder v3 (results/encoder/<dataset>/<fold>/weights.npz), loaded once per process."""
    if fold not in _PREDICTORS:
        import v3_encoder as X
        path = RESULTS / "encoder" / _W.dataset / fold / "weights.npz"
        if not path.exists():
            raise FileNotFoundError(f"{path}: train the encoder first (python v3_encoder.py --dataset {_W.dataset})")
        _PREDICTORS[fold] = X.Predictor.load(path, X.Scorer(_W.MA.FrontAdapter(_W.cfg, _W.crules).env), E.NT, E.N_POS)
    return _PREDICTORS[fold]


def use_predictor(fold, predictor):
    """Tests: rules of this fold use the given predictor."""
    _PREDICTORS[fold] = predictor


def encoder_ids():
    """Fingerprints of the encoder weights used in this process."""
    return {f: p.sha for f, p in sorted(_PREDICTORS.items())}


def arriving_zone(s):
    """PRIVILEGED: the zone in which stream s executes its current command (a redirect wins, as in sim.step)."""
    return s.pending if s.pending >= 0 else int(s.spec.positions[s.t])


_COSTS = None


def costs():
    """The declared response costs of the world (the frozen action_costs), read once from a fresh simulator."""
    global _COSTS
    if _COSTS is None:
        _COSTS = tuple(float(c) for c in _W.MA.FrontAdapter(_W.cfg, _W.crules).env.costs)
    return _COSTS


class _Priced:
    """The rule's view of the simulator with response scores minus price x cost; everything else is passed through
    (so a simulator proxy in the tests still refuses what a deployable rule must not read)."""

    def __init__(self, env, price):
        self.__dict__.update(_env=env, _price=float(price), _costs=costs())

    def score(self, labels, a):
        return self._env.score(labels, a) - self._price * self._costs[int(a)]

    def __getattr__(self, name):
        return getattr(self._env, name)


class InfoJoint(H.Joint):
    """heuristics.Joint with the v3 information levels. Decisions are the frozen Joint.__call__ on these wants."""

    def __init__(self, env, cfg, info="allowed", slot="rotating", denied="ordinary", partner="none", tau=TAU, fold=None,
                 price=0.0):
        if info not in LEVELS:
            raise ValueError(f"unknown information level {info!r}; levels: {LEVELS}")
        if info in NEEDS_FOLD and fold is None:
            raise ValueError(f"level {info!r} is fitted on a fold's training runs: give the fold")
        if not math.isfinite(float(price)):
            raise ValueError("price must be a finite number (negative: a subsidy)")
        super().__init__(env, info if info in FROZEN_LEVELS else "allowed", slot, denied, partner)
        self.info, self.tau, self.price = info, float(tau), float(price)
        self.privileged = info not in DEPLOYABLE_LEVELS
        self.name = f"{info}/{slot}/{denied}/{partner}" + (f"{PRICE}{self.price:g}" if self.price else "")
        self.scope = "own" if info in OWN_BURN_LEVELS else "shared"
        # the burn posterior always uses the TRUE response scores (engagement probabilities), never the priced ones
        self.tracker = BurnTracker.of(env, cfg, self.scope) if info in BURN_LEVELS else None
        if self.price:
            self.env = _Priced(env, self.price)
        self.table = lookup_table(fold) if info in LOOKUP_LEVELS | LOOKUP2_LEVELS else None
        self.live = None
        if info in PREDICTED_LEVELS:
            import v3_encoder as X
            self.live = X.Live(predictor_of(fold))
        self.logged = {} if info in LOOKUP2_LEVELS | PREDICTED_LEVELS else None
        self._scores, self._expected, self._expected2 = {}, {}, {}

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

    def expected2(self, prev, last):
        """Expected response scores of the next command under the second-order count model."""
        key = (None if prev is None else canon(prev), canon(last))
        if key not in self._expected2:
            sc = np.zeros(6)
            for k, p in self.table.distribution2(prev, last).items():
                if k not in self._scores:
                    self._scores[k] = np.array([self.env.score(self.table.rep[k], a) for a in range(6)])
                sc += p * self._scores[k]
            self._expected2[key] = [float(x) for x in sc]
        return self._expected2[key]

    def begin(self):
        if self.tracker is not None:
            self.tracker.begin()
        if self.live is not None:
            self.live.begin()
        if self.logged is not None:
            self.logged = {}

    def observe(self, info):
        if self.tracker is not None:
            self.tracker.update(info)
        if self.live is not None:
            self.live.update(info)
        if self.logged is not None:                   # (previous, last) techniques and count of logged commands
            for r in info["streams"]:
                prev, last, n = self.logged.get(r["s"], (None, None, 0))
                if n != int(r["t"]):
                    raise RuntimeError(f"{r['s']}: command {r['t']} logged after {n} commands")
                self.logged[r["s"]] = (last, tuple(r["labels"]), n + 1)

    def vector(self, key, lab):
        """Response-score vector for one attack in view (lab: the techniques of its command executed last)."""
        if self.logged is not None:
            prev, last, _ = self.logged.get(key, (None, None, 0))
            if last is None or canon(last) != canon(lab):
                raise RuntimeError(f"{key}: the logged commands and the view disagree")
            if self.live is not None:
                sc = self.live.prediction(key)["score"]
                if self.price:
                    c = costs()
                    sc = [float(sc[a]) - self.price * c[a] for a in range(6)]
                return sc
            return self.expected2(prev, last)
        if self.table is not None:
            return self.expected(lab)
        return [self.env.score(lab, x) for x in range(6)]

    def posterior(self, key, agent):
        """Burn posterior of attack `key` as honeypot `agent` knows it (shared or own decoy log)."""
        return self.tracker.posterior(key, agent if self.scope == "own" else None)

    def wants(self, view):
        env, info = self.env, self.info
        if info in FROZEN_LEVELS:
            return H.agent_wants(env, view, info)
        out = {}
        if info in NEEDS_FOLD or info == "allowed_sum":
            for i, a in enumerate(view["agents"]):
                scs = [self.vector(key, lab) for key, lab in a["seen"] + a["wired"]
                       if lab is not None and (self.tracker is None or self.posterior(key, i) < self.tau)]
                if scs:
                    out[i] = (H._want([sum(s[x] for s in scs) for x in range(6)]) if info in SUMMED
                              else H._combine([H._want(s) for s in scs]))
            return out
        if info in ("allowed_burn", "allowed_burn_own", "tech"):
            by = {s.key: s for s in env.active()} if info == "tech" else None
            for i, a in enumerate(view["agents"]):
                items = a["seen"] + a["wired"]
                if info != "tech":
                    labs = [lab for key, lab in items if self.posterior(key, i) < self.tau]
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


def names(levels=LEVELS):
    """Every rule over the given information levels, in report order."""
    return (["null"] + [f"fixed_{a}" for a in range(1, 6)] + [f"present_{a}" for a in range(1, 6)]
            + [f"{c}:{lv}" for c in COORDINATION for lv in levels]
            + [f"{c}:{lv}{STANDING}" for c in COORDINATION for lv in levels if lv in DEPLOYABLE_LEVELS])


STAGE1_RULES = tuple(names(STAGE1_LEVELS))           # the 47 rules of Stage 1, in their report order
STAGE2_LEVELS = ("allowed", "lookup", "lookup_burn", "lookup_sum", "lookup2", "lookup2_burn", "lookup2_sum", "predicted",
                 "predicted_burn", "predicted_sum", "tech")
STAGE2_RULES = tuple(["null"] + [f"fixed_{a}" for a in range(1, 6)]
                     + [f"{c}:{lv}" for c in COORDINATION for lv in STAGE2_LEVELS]
                     + [f"{c}:{lv}{STANDING}" for c in COORDINATION for lv in STAGE2_LEVELS
                        if lv in DEPLOYABLE_LEVELS and lv != "allowed"])


def parts_of(coord: str):
    """(slot, denied, partner) of a coordination name: 'independent', 'joint' or '<slot>.<denied>.<partner>'."""
    if coord in COORDINATION:
        return COORDINATION[coord]
    p = tuple(coord.split("."))
    if len(p) != 3 or p[0] not in H.SLOT or p[1] not in H.DENIED or p[2] not in H.PARTNER:
        raise ValueError(f"unknown coordination {coord!r}: independent, joint or <slot>.<denied>.<partner> with slot in "
                         f"{H.SLOT}, denied in {H.DENIED}, partner in {H.PARTNER}")
    return p


def split_name(name: str):
    """'<coord>:<level>[@<price>][+low]' -> (coord, level, price, standing)."""
    standing = name.endswith(STANDING)
    coord, rest = name.removesuffix(STANDING).split(":", 1)
    level, _, price = rest.partition(PRICE)
    return coord, level, (float(price) if price else 0.0), standing


def known(name: str) -> bool:
    """A rule name build() accepts: names(), any coordination of the three frozen parts, a price, own-log burn."""
    if name in names():
        return True
    try:
        coord, level, price, standing = split_name(name)
        parts_of(coord)
    except ValueError:
        return False
    return level in LEVELS and math.isfinite(price) and (not standing or level in DEPLOYABLE_LEVELS)


# ── audit rules (2026-12-26, development data; the reviewer's missing checks) ───────────────────────────────────
AUDIT_FACTORIAL_LEVELS = ("allowed", "lookup", "predicted", "predicted_sum", "tech")
AUDIT_PRICE_RULES = (("lookup", ""), ("predicted", ""), ("predicted_sum", STANDING))
AUDIT_PRICES = (0.1, 0.2, 0.3, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0)  # 3.0: no high response is wanted any more
AUDIT_SUBSIDIES = (-2.0, -1.0, -0.5, -0.25)            # negative prices: the curve continues above the rule's spending
AUDIT_BURN = (("allowed_burn", ""), ("lookup_burn", ""), ("predicted_burn", ""), ("lookup_burn", STANDING),
              ("predicted_burn", STANDING))


def coordination_name(parts) -> str:
    for k, v in COORDINATION.items():
        if tuple(parts) == v:
            return k
    return ".".join(parts)


def audit_rules():
    """The audit's rules, in report order:
      simple       null, fixed_1..5 (best_fixed)
      factorial    the 8 combinations of slot x denied x partner at each AUDIT_FACTORIAL_LEVELS level
                   (independent = rotating.ordinary.none, joint = priority.cheap.provide)
      spending     independent and joint at each AUDIT_PRICE_RULES rule, price 0, every AUDIT_PRICES price and every
                   AUDIT_SUBSIDIES subsidy (so either rule's curve can reach the other's spending)
      burn scope   independent and joint at each AUDIT_BURN rule with the shared and with the own decoy log"""
    out = ["null"] + [f"fixed_{a}" for a in range(1, 6)]
    for lv in AUDIT_FACTORIAL_LEVELS:
        for parts in itertools.product(H.SLOT, H.DENIED, H.PARTNER):
            out.append(f"{coordination_name(parts)}:{lv}")
    for c in COORDINATION:
        for lv, st in AUDIT_PRICE_RULES:
            for p in (0.0,) + AUDIT_PRICES + AUDIT_SUBSIDIES:
                out.append(f"{c}:{lv}" + (f"{PRICE}{p:g}" if p else "") + st)
    for c in COORDINATION:
        for lv, st in AUDIT_BURN:
            for own in ("", "_own"):
                out.append(f"{c}:{lv}{own}{st}")
    seen, rules = set(), []
    for n in out:                                     # keep the first occurrence (price 0 = the factorial rule)
        if n not in seen:
            seen.add(n)
            rules.append(n)
    return tuple(rules)


def is_deployable(name: str) -> bool:
    if name == "null" or name.startswith(("fixed_", "present_")):
        return True
    return split_name(name)[1] in DEPLOYABLE_LEVELS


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
    coord, level, price, _ = split_name(name)
    return InfoJoint(env, cfg, level, *parts_of(coord), fold=fold, price=price)
