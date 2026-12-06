# -*- coding: utf-8 -*-
"""Validation-only fixed-response gate. References fitted on training runs.
Repeated validation runs are clustered by run ID before descriptive bootstrap.
Future-informed heuristics are nondeployable references, not optimal ceilings.

Hard criteria (all required, declared in PROTOCOL.md before the response gate ran): EG1 protection measurable,
EG2 responses change outcomes, EG3 headroom above fixed/greedy, EG4 room above random. Coordination value
(joint minus local privileged heuristic) and coordination events (lure chains, dead ends, budget denials per
reference) are reported, never pass/fail.
"""
from __future__ import annotations

import hashlib
import itertools
import weakref
from collections import Counter
from types import SimpleNamespace

import numpy as np

from .. import paths
from .env import E, EEMARLEnv, run_episode
from .rules import ACTIONS, HIGH_TYPES, LURE_TYPES, PRIMARY

HIGH_IDS = tuple(ACTIONS.index(n) for n in HIGH_TYPES)
LURE_IDS = tuple(ACTIONS.index(n) for n in LURE_TYPES)

GATE_SEED, GATE_REPEATS = 300_000, 20
FIT_SEED, FIT_REPEATS = 400_000, 5
REFERENCES = ("none", "random", "fixed", "greedy", "planner", "clairvoyant", "clairvoyant_local")


class NullPolicy:
    def __call__(self,env): return np.zeros(4,dtype=int)
class FixedJointPolicy:
    def __init__(self,joint): self.joint=np.asarray(joint,dtype=int)
    def __call__(self,env): return self.joint.copy()
def episode_key(spec) -> int:
    """A 64-bit key of one episode: its run and its own per-step random numbers (fixed by the evaluation seed and
    repeat), so it does not depend on batching, on the order episodes run in, or on other episodes."""
    h = hashlib.sha256(spec.run_id.encode("utf-8") + np.ascontiguousarray(spec.u, dtype="<f8").tobytes())
    return int.from_bytes(h.digest()[:8], "little")


class RandomPolicy:
    """Uniform random response per agent (the budget arbitration then applies, as for every policy). Each episode
    has its OWN generator, held by its environment object: the batched evaluator runs many episodes at once and
    calls `begin` for all of them before the first step, so one shared generator would make the actions depend
    on the batch size and on when other episodes end (fixed 2026-12-06)."""
    def __init__(self,seed): self.seed=int(seed); self._rng=weakref.WeakKeyDictionary()
    def begin(self,env): self._rng[env]=np.random.default_rng([self.seed, episode_key(env.spec)])
    def __call__(self,env): return self._rng[env].integers(0,E.N_ACTIONS,E.N_AGENTS)
class ReactivePolicy:
    def __init__(self,cfg): pass
    def __call__(self,env):
        out=np.zeros(4,dtype=int); ai=E.ZONE_AGENT.get(env.zone)
        if ai is not None and env.cur_cmd:
            out[ai]=int(np.argmax([env.response_score(env.cur_cmd,a) for a in range(6)]))
        return out
class ClairvoyantLocalPolicy(ReactivePolicy):
    """Privileged, nondeployable, LOCAL: the agent of the next zone sees the next command and plays its best
    response; no agent holds a receiver for another agent's lure or adapts to an incoming handoff."""
    def __call__(self,env):
        out=np.zeros(4,dtype=int); ai=E.ZONE_AGENT.get(env.peek_next_zone())
        if ai is not None:
            labs=env.peek_next_command()
            out[ai]=int(np.argmax([env.response_score(labs,a) for a in range(6)]))
        return out
class ClairvoyantCoordPolicy(ReactivePolicy):
    """Privileged, nondeployable, JOINT version of the same heuristic. Two coordinated moves, nothing else:
    (a) when the best response at the next zone is a lure, one other agent holds a high response so the
    handoff has a receiver (no dead end); (b) an attacker arriving through a handoff is met with the best
    high response (chain completion) when one is compatible. At most two high responses: always within K."""
    def __call__(self,env):
        out=np.zeros(4,dtype=int); nz=env.peek_next_zone(); ai=E.ZONE_AGENT.get(nz)
        if ai is None:
            return out
        labs=env.peek_next_command()
        score=lambda a: env.response_score(labs,a)  # noqa: E731
        if env.pending >= 0:                          # a handoff arrives now (own lure succeeded last step)
            hi=max(HIGH_IDS,key=score)
            if score(hi) > 0:
                out[ai]=hi
                return out
        best=int(np.argmax([score(a) for a in range(6)]))
        out[ai]=best
        if best in LURE_IDS:
            out[next(i for i in range(E.N_AGENTS) if i!=ai)]=HIGH_IDS[0]
        return out
class TransitionPlanner(ReactivePolicy):
    def __init__(self,runs,cfg):
        self.transitions={}
        for r in runs:
            for a,b in zip(r['commands'],r['commands'][1:]):
                self.transitions.setdefault(tuple(a),Counter()).update([tuple(b)])
    def __call__(self,env):
        labs=self.transitions.get(tuple(env.cur_cmd),{})
        predicted=max(labs,key=labs.get) if labs else env.cur_cmd
        out=np.zeros(4,dtype=int); ai=E.ZONE_AGENT.get(env.zone)
        if ai is not None and predicted:
            out[ai]=int(np.argmax([env.response_score(predicted,a) for a in range(6)]))
        return out
B=SimpleNamespace(NullPolicy=NullPolicy,FixedJointPolicy=FixedJointPolicy,RandomPolicy=RandomPolicy,
    ReactivePolicy=ReactivePolicy,ClairvoyantCoordPolicy=ClairvoyantCoordPolicy,
    ClairvoyantLocalPolicy=ClairvoyantLocalPolicy)
def _modules():
    import sys
    return paths.load_camlds(),sys.modules[__name__],B


def _rows(policy, specs, cfg, rules):
    env = EEMARLEnv(cfg, 64, rules)
    return [run_episode(env, s, policy) for s in specs]


def _summ(rows):
    p = [r["protected"] for r in rows if r["p1"] > 0]
    n = len(rows)
    length = sum(r["length"] for r in rows)
    return {"E1": float(np.mean([r["dwell"] for r in rows])), "P1": float(np.mean(p)) if p else None,
            "goal_reached": float(1 - np.mean(p)) if p else None,
            "cost": float(np.mean([r["cost"] for r in rows])),
            "lure_chains": float(np.mean([r["lure_chains"] for r in rows])),
            "dead_ends": float(np.mean([r["dead_ends"] for r in rows])),
            "exposed": float(np.mean([r["exposed"] for r in rows])),
            "multi_decoy_share": float(sum(r["multi_decoy_steps"] for r in rows) / max(length, 1)),
            "lure_engagements": float(np.mean([r["lure_engagements"] for r in rows])),
            "denied_requests": float(np.mean([r["denied_requests"] for r in rows])),
            "budget_binding_share": float(sum(r["budget_binding_steps"] for r in rows) / max(length, 1)),
            "episodes": n, "p1_episodes": len(p)}


def fit_fixed(fold, cfg, rules=PRIMARY, joints=None):
    """Best constant joint action per outcome on the fold's TRAINING runs (ties: first in action order)."""
    R, _, B = _modules()
    specs = R.specs(R.P.runs(fold, "train"), FIT_SEED, FIT_REPEATS, cfg)
    joints = list(itertools.product(range(E.N_ACTIONS), repeat=E.N_AGENTS)) if joints is None else joints
    e1, p1 = [], []
    p1_specs = [s for s in specs if s.p1]
    for j in joints:
        rows = _rows(B.FixedJointPolicy(j), specs, cfg, rules)
        e1.append(np.mean([r["dwell"] for r in rows]))
        p1.append(np.mean([r["protected"] for r, s in zip(rows, specs) if s.p1]) if p1_specs else -1.0)
    return {"E1": list(joints[int(np.argmax(e1))]),
            "P1": list(joints[int(np.argmax(p1))]) if p1_specs else None}


def gate_fold(fold, cfg, rules=PRIMARY, joints=None, repeats=GATE_REPEATS) -> dict:
    R, G, B = _modules()
    train = R.P.runs(fold, "train")
    val_runs = R.P.runs(fold, "val")
    specs = R.specs(val_runs, GATE_SEED, repeats, cfg)
    fixed = fit_fixed(fold, cfg, rules, joints)
    refs = {"none": B.NullPolicy(), "random": B.RandomPolicy(GATE_SEED), "greedy": B.ReactivePolicy(cfg),
            "planner": G.TransitionPlanner(train, cfg), "clairvoyant": B.ClairvoyantCoordPolicy(cfg),
            "clairvoyant_local": B.ClairvoyantLocalPolicy(cfg)}
    out = {"fold": fold["fold"], "family": fold["family"], "val_runs": [r["id"] for r in val_runs],
           "scenarios": sorted({r["scenario"] for r in val_runs}), "fixed_joints": fixed, "refs": {}}
    out["per_run"], out["run_meta"] = {}, {}
    for name, pol in refs.items():
        out["refs"][name] = _summ(_rows(pol, specs, cfg, rules))
    for run in val_runs:
        rs = R.specs([run], GATE_SEED, repeats, cfg)
        rr = {name: _summ(_rows(pol, rs, cfg, rules)) for name, pol in refs.items()}
        fx = _summ(_rows(B.FixedJointPolicy(fixed["E1"]), rs, cfg, rules))      # E1 (and events) by the E1 joint
        if fixed["P1"] is not None:                                             # P1 by the P1-fitted joint
            fp = _summ(_rows(B.FixedJointPolicy(fixed["P1"]), rs, cfg, rules))
            fx["P1"], fx["goal_reached"] = fp["P1"], fp["goal_reached"]
        rr["fixed"] = fx
        out["per_run"][run["id"]] = rr
        pos = [E.POS_ID[z] for z in run["positions"]]
        out["run_meta"][run["id"]] = {
            "scenario": run["scenario"], "commands": len(pos), "p1_eligible": bool(rs[0].p1),
            "defended_zones_visited": len({z for z in run["positions"] if E.POS_ID[z] in E.AGENT_ZONE}),
            "zone_change_rate": sum(a != b for a, b in zip(pos, pos[1:])) / max(len(pos) - 1, 1)}
    fx_e1 = _summ(_rows(B.FixedJointPolicy(fixed["E1"]), specs, cfg, rules))
    fx_p1 = _summ(_rows(B.FixedJointPolicy(fixed["P1"]), specs, cfg, rules)) if fixed["P1"] else None
    out["refs"]["fixed"] = {"E1": fx_e1["E1"], "P1": fx_p1["P1"] if fx_p1 else None,
                            "cost": fx_e1["cost"], "by_E1": fx_e1, "by_P1": fx_p1}
    # reachability and coordination descriptors of the recorded validation runs (no policy involved)
    zones, pos_actions = Counter(), Counter()
    changes = n_cmd = 0
    for r in val_runs:
        pos = [E.POS_ID[z] for z in r["positions"]]
        zones.update(E.POSITIONS[z] for z in pos)
        changes += sum(a != b for a, b in zip(pos, pos[1:]))
        n_cmd += len(pos)
        for c in r["commands"]:
            for d in range(1, E.N_ACTIONS):
                pos_actions[E.ACTIONS[d]] += E.command_payoff(c, d, cfg.aggregation) > 0
    out["recorded"] = {"commands": n_cmd, "zone_share": {z: n / n_cmd for z, n in zones.items()},
                       "zone_change_rate": changes / max(n_cmd - len(val_runs), 1),
                       "defended_zones_visited_per_run": float(np.mean(
                           [len({z for z in r["positions"] if E.POS_ID[z] in E.AGENT_ZONE}) for r in val_runs])),
                       "action_engageable_share": {a: n / n_cmd for a, n in pos_actions.items()},
                       "p1_eligible_runs": int(sum(s.p1 for s in specs[::repeats]))}
    return out


def _boot(d, n=10_000, seed=20261103):
    d = np.asarray(d, np.float64)
    rng = np.random.default_rng(seed)
    m = d[rng.integers(0, len(d), (n, len(d)))].mean(1)
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


def _diff(per_fold, a, b, m, b2=None):
    """Per-fold difference a - b (b2: the better of b and b2 in that fold), on folds where both exist."""
    d = []
    for f in per_fold:
        x = f["refs"][a][m]
        y = f["refs"][b][m]
        if b2 is not None and f["refs"][b2][m] is not None and y is not None:
            y = max(y, f["refs"][b2][m])
        if x is not None and y is not None:
            d.append(x - y)
    return {"mean": float(np.mean(d)), "ci": _boot(d), "n_unique_runs": len(d)} if d else None


def _criteria_unique(per_fold) -> dict:
    """Hard criteria EG1-EG4 (all required) and reported diagnostics, declared in PROTOCOL.md before the gate ran."""
    pooled = lambda ref, m: [f["refs"][ref][m] for f in per_fold if f["refs"][ref][m] is not None]  # noqa: E731
    goal_none = float(np.mean(pooled("none", "goal_reached"))) if pooled("none", "goal_reached") else None
    c = {
        "EG1_protection_measurable": {"goal_reached_under_none": goal_none,
                                      "pass": goal_none is not None and goal_none >= 0.5},
        "EG2_actions_change_outcomes": {"fixed_minus_none_E1": _diff(per_fold, "fixed", "none", "E1"),
                                        "clairvoyant_minus_none_P1": _diff(per_fold, "clairvoyant", "none", "P1")},
        "EG3_headroom": {"E1": _diff(per_fold, "clairvoyant", "fixed", "E1", "greedy"),
                         "P1": _diff(per_fold, "clairvoyant", "fixed", "P1", "greedy")},
        "EG4_room_above_random": {"E1": _diff(per_fold, "clairvoyant", "random", "E1")},
    }
    pos = lambda r: r is not None and r["ci"][0] > 0                                       # noqa: E731
    c["EG2_actions_change_outcomes"]["pass"] = (pos(c["EG2_actions_change_outcomes"]["fixed_minus_none_E1"])
                                                and pos(c["EG2_actions_change_outcomes"]["clairvoyant_minus_none_P1"]))
    c["EG3_headroom"]["pass"] = pos(c["EG3_headroom"]["E1"]) and pos(c["EG3_headroom"]["P1"])
    c["EG4_room_above_random"]["pass"] = pos(c["EG4_room_above_random"]["E1"])
    c["pass"] = all(v["pass"] for k, v in c.items() if k.startswith("EG"))
    c["headroom_note"] = ("EG3/EG4 compare against a privileged heuristic, not an optimum: passing shows that "
                          "headroom exists (a lower bound), failing means headroom is not shown.")
    # reported only (never pass/fail): coordination pressure, reachability, prevalence, imbalance
    # History value is the question family F1 tests; a hard history criterion would let a negative answer block
    # the experiment that asks it (PROTOCOL.md Section 5), so it is measured and reported, never pass/fail.
    hist = {"E1": _diff(per_fold, "planner", "greedy", "E1"), "P1": _diff(per_fold, "planner", "greedy", "P1")}
    hist["shown"] = pos(hist["E1"]) or pos(hist["P1"])
    c["reported"] = {
        "history_can_help_planner_minus_greedy": hist,
        "coordination_value_E1": _diff(per_fold, "clairvoyant", "clairvoyant_local", "E1"),
        "coordination_value_P1": _diff(per_fold, "clairvoyant", "clairvoyant_local", "P1"),
        "coordination_events": {ref: {m: (float(np.mean(pooled(ref, m))) if pooled(ref, m) else None)
                                      for m in ("lure_engagements", "lure_chains", "dead_ends", "denied_requests",
                                                "budget_binding_share")}
                                for ref in ("random", "fixed", "clairvoyant", "clairvoyant_local")},
        "clairvoyant_multi_decoy_share": float(np.mean(pooled("clairvoyant", "multi_decoy_share"))),
        "clairvoyant_lure_chains_per_episode": float(np.mean(pooled("clairvoyant", "lure_chains"))),
        "clairvoyant_E1_share_from_chains": float(np.mean(pooled("clairvoyant", "lure_chains"))
                                                  / max(np.mean(pooled("clairvoyant", "E1")), 1e-9)),
        "defended_zones_visited_per_run": float(np.mean([f["recorded"]["defended_zones_visited_per_run"]
                                                         for f in per_fold])),
        "zone_change_rate": float(np.mean([f["recorded"]["zone_change_rate"] for f in per_fold])),
        "units_with_p1_runs": int(sum(f["recorded"]["p1_eligible_runs"] > 0 for f in per_fold)),
        "scenario_units": dict(Counter(s for f in per_fold for s in f["scenarios"])),
        "references_mean": {ref: {m: (float(np.mean(pooled(ref, m))) if pooled(ref, m) else None)
                                  for m in ("E1", "P1", "cost")} for ref in REFERENCES},
    }
    return c


def criteria(per_fold):
    grouped={}
    for f in per_fold:
        for rid,refs in f['per_run'].items(): grouped.setdefault(rid,[]).append(refs)
    unique=[]
    for rid,items in grouped.items():
        refs={}
        for name in items[0]:
            refs[name]={}
            for m in items[0][name]:
                vals=[r[name][m] for r in items if r[name][m] is not None]
                refs[name][m]=float(np.mean(vals)) if vals else None
        # descriptors of the run itself (its own scenario and recorded movement), not of the folds it sits in
        meta=next(f['run_meta'][rid] for f in per_fold if rid in f['per_run'])
        unique.append(dict(refs=refs, scenarios=[meta['scenario']], recorded=dict(
            defended_zones_visited_per_run=float(meta['defended_zones_visited']),
            zone_change_rate=float(meta['zone_change_rate']),
            p1_eligible_runs=int(meta['p1_eligible']))))
    result=_criteria_unique(unique)
    result['unique_validation_runs']=len(grouped)
    result['validation_slots']=sum(len(f['val_runs']) for f in per_fold)
    result['run_multiplicity']={r:len(v) for r,v in grouped.items()}
    result['uncertainty_note']='Repeated appearances averaged within run; bootstrap over unique validation runs; few units, descriptive.'
    result['recorded_by_fold']=[f['recorded'] for f in per_fold]
    return result
