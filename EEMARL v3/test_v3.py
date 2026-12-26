# -*- coding: utf-8 -*-
"""Stage 0 checks of EEMARL v3. One world per process, so the checks run in groups:

  python test_v3.py                  every group, each in its own process
  python test_v3.py camlds           CAM-LDS
  python test_v3.py cl_goal          CasinoLimit with the default goal rule (privesc)
  python test_v3.py cl_none          CasinoLimit without a goal (the frozen transfer world)

What is checked
  regression   v3 reproduces frozen numbers exactly: the P1 study's committed rule results (CAM-LDS) and the frozen
               best-fixed tables of the confirmation / transfer references (both datasets), on the same bundles
  leakage      deployable rules can use only the view and response scores (a simulator proxy refuses anything else;
               privileged rules are refused, the positive control) and, for the lookup levels, the fold's training
               runs only; the burn posterior reads only logged fields
  audit 4      (2026-12-26) changing every attack's future commands, zones and draws changes no deployable action
               before a changed command executes (privileged rules do: positive control); every independent rule is
               each honeypot's own proposal plus the simulator's budget, and its want ignores the other honeypots'
               views; the own-log burn posterior ignores other zones' records (shared does: positive control); the
               audit's rule names build the intended rules
  goal         CasinoLimit's goal keeps every frozen uniform, matches Tushit Roy's target rule, and never enters an actor
               input (only through the end of a stream)
  stage 2      encoder v3: the numpy predictor equals the torch model, predictions are past-only, the live predictor
               reads only the logged command records (a redirected command in the zone where it executed), training
               uses the fold's training runs only, a saturated copy gate gives exactly the 'allowed' actions; the
               second-order lookup matches a hand computation; the Stage 1 rule list is unchanged. The rule checks use
               random stub weights, so they do not depend on trained files
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
GROUPS = {"camlds": ("camlds", None), "cl_goal": ("casinolimit", "privesc"), "cl_none": ("casinolimit", "none")}
TESTS = {}


def group(*names):
    def deco(fn):
        TESTS[fn.__name__] = (fn, names)
        return fn
    return deco


ALL = tuple(GROUPS)


# ── helpers ──────────────────────────────────────────────────────────────────────────────────────────────────────
def _w():
    import v3_setup as V
    return V.world()


def _HR():
    import v3_headroom as HR
    return HR


class ScoreOnly:
    """A simulator that answers only response scores and the declared world rules: all a deployable rule may use."""

    def __init__(self, env):
        self.__dict__["_e"] = env

    def score(self, labels, a):
        return self._e.score(labels, a)

    @property
    def crules(self):
        return self._e.crules

    def __getattr__(self, name):
        raise AssertionError(f"a deployable rule asked the simulator for {name!r}")


def lockstep(make_a, make_b, bundles, wrap_b=None):
    """Two rules on two adapters with the same bundles; returns the number of ticks with identical actions (raises at
    the first difference)."""
    import numpy as np
    w = _w()
    A_, B_ = w.MA.FrontAdapter(w.cfg, w.crules), w.MA.FrontAdapter(w.cfg, w.crules)
    ra, rb = make_a(A_.env), make_b(wrap_b(B_.env) if wrap_b else B_.env)
    n = 0
    for b in bundles:
        A_.reset(b)
        B_.reset(b)
        for r in (ra, rb):
            if hasattr(r, "begin"):
                r.begin()
        while not A_.done:
            x, y = np.asarray(ra(A_.env.view()), np.int64), np.asarray(rb(B_.env.view()), np.int64)
            if not np.array_equal(x, y):
                raise AssertionError(f"actions differ at tick {A_.env.T} of {b.key}: {x} vs {y}")
            _, _, ia, _ = A_.step(x)
            _, _, ib, _ = B_.step(y)
            for r, i in ((ra, ia), (rb, ib)):
                if hasattr(r, "observe"):
                    r.observe(i)
            n += 1
        assert B_.done
    return n


def _stub_weights(seed=0, copy=False, S=2, Hd=8):
    """Random ensemble weights in the encoder's layout (tests only). copy=True saturates the score copy gate, so the
    predicted scores are exactly the scores of the last command."""
    import numpy as np
    w = _w()
    NT, NP = int(w.E.NT), int(w.E.N_POS)
    D = NT + NP + 2
    g = np.random.default_rng(seed)
    shapes = {"inp.weight": (Hd, D), "inp.bias": (Hd,), "gru.weight_ih_l0": (3 * Hd, Hd), "gru.weight_hh_l0": (3 * Hd, Hd),
              "gru.bias_ih_l0": (3 * Hd,), "gru.bias_hh_l0": (3 * Hd,), "score.weight": (6, Hd), "score.bias": (6,),
              "score_gate.weight": (1, Hd), "score_gate.bias": (1,), "tech.weight": (NT, Hd), "tech.bias": (NT,),
              "tech_gate.weight": (1, Hd), "tech_gate.bias": (1,), "moved.weight": (1, Hd), "moved.bias": (1,),
              "goal.weight": (1, Hd), "goal.bias": (1,)}
    W = {k: g.normal(0.0, 0.5, (S,) + v).astype(np.float32) for k, v in shapes.items()}
    if copy:
        W["score_gate.weight"][:] = 0.0
        W["score_gate.bias"][:] = 60.0
    return W


def _stub_predictor(seed=0, copy=False):
    import v3_encoder as X
    w = _w()
    return X.Predictor(_stub_weights(seed, copy), X.Scorer(w.MA.FrontAdapter(w.cfg, w.crules).env), w.E.NT, w.E.N_POS)


def _install_stubs(copy=False):
    import v3_rules as R
    for f in _w().dev_folds:
        R.use_predictor(f, _stub_predictor(17, copy))


def frozen_reference(fold, seed):
    import v3_setup as V
    w = _w()
    base = (V.V2 / "tuning_study" / "results" / "confirmation" / "heldout" / "references") if w.dataset == "camlds" \
        else (V.V2 / "casinolimit_transfer" / "results" / "heldout" / "references")
    e = json.loads((base / fold / f"s{seed}" / "eval.json").read_text(encoding="utf-8"))
    return e["best_fixed_select"]                     # select-bundle table only (development data)


# ── regression ───────────────────────────────────────────────────────────────────────────────────────────────────
@group("camlds")
def test_p1_study_numbers():
    """The P1 study's committed privileged-rule results (seed 100, 120 select bundles) with v3's runner, both through
    the frozen heuristics classes and through v3's level names."""
    import numpy as np
    import v3_setup as V
    w, HR = _w(), _HR()
    out = V.V2 / "p1_study" / "headroom" / "outputs"
    pat = re.compile(r"^(MF\d) select (independent|joint)\(current_goal\)\s+P1 ([\d.]+)\s+E1 ([\d.]+)\s+exposed ([\d.]+)")
    seen = 0
    for fold in ("MF1", "MF4"):
        want = {}
        for line in (out / f"r_{fold}_select.txt").read_text(encoding="utf-8").splitlines():
            m = pat.match(line)
            if m:
                want[m.group(2)] = m.group(3, 4, 5)
        assert set(want) == {"independent", "joint"}, want
        bundles = w.B.fixed_bundles("select", fold, 100, 120, w.cfg)
        for coord, frozen in (("independent", w.H.Independent), ("joint", w.H.JointAll)):
            for make in (lambda env, f=frozen: f(env, "current_goal"), f"{coord}:current_goal"):
                rows, _, _ = HR.play(make, bundles)
                st = [s for r in rows for s in r["streams"]]
                el = [s for s in st if s["p1"] > 0]
                got = (f"{np.mean([s['protected'] for s in el]):.3f}", f"{np.mean([s['dwell'] for s in st]):.2f}",
                       f"{np.mean([s['exposed'] for s in el]):.3f}")
                assert got == want[coord], (fold, coord, got, want[coord])
                seen += 1
    assert seen == 8


@group("camlds", "cl_none")
def test_fixed_rules_reproduce_frozen_references():
    """Every fixed response on the score bundles of two seeds of each development fold gives exactly the E1 and P1 of
    the frozen reference cells' best-fixed tables (cf_core.best_fixed on the same 240 select bundles)."""
    w, HR = _w(), _HR()
    import v3_setup as V
    classes = list(w.E.ACTIONS)
    n = 0
    for fold in w.dev_folds:
        for seed in (10, 11):
            ref = frozen_reference(fold, seed)
            bundles = V.score_bundles(fold, seed)
            for c in range(6):
                rows, _, _ = HR.play("null" if c == 0 else f"fixed_{c}", bundles)
                s = HR.summary_of(rows)
                want = ref[classes[c]]
                assert abs(s["E1"]["value"] - want["E1"]) < 1e-12, (fold, seed, c, s["E1"]["value"], want["E1"])
                if want["P1"] is None:
                    assert s["P1"]["value"] is None
                else:
                    assert abs(s["P1"]["value"] - want["P1"]) < 1e-12, (fold, seed, c)
                n += 1
    assert n == 24


@group("camlds")
def test_frozen_levels_give_frozen_actions():
    """The three frozen information levels, through v3_rules, act exactly like heuristics.Joint, tick by tick."""
    import v3_rules as R
    import v3_setup as V
    w = _w()
    bundles = V.dev_bundles("MF1", 77, 24) + V.dev_bundles("MF4", 78, 24)
    for lvl in sorted(R.FROZEN_LEVELS):
        for coord, parts in R.COORDINATION.items():
            n = lockstep(lambda env: R.build(f"{coord}:{lvl}", env, w.cfg), lambda env: w.H.Joint(env, lvl, *parts), bundles)
            assert n > 500, n


@group("camlds")
def test_paired_matches_frozen():
    """v3_headroom.paired is multifront's analysis.paired."""
    import numpy as np
    import importlib
    MAN = importlib.import_module("analysis")
    assert Path(MAN.__file__).resolve().parent.name == "multifront", MAN.__file__
    rng = np.random.default_rng(5)
    for _ in range(20):
        d = {f"F{k}": list(rng.normal(rng.normal(), 1.0, int(rng.integers(2, 12)))) for k in range(int(rng.integers(1, 6)))}
        a, b = _HR().paired(d), MAN.paired(d)
        for k in ("mean", "low", "high", "p_two_sided", "folds_positive", "pairs"):
            x, y = a[k], b[k]
            assert (x is None and y is None) or abs(x - y) < 1e-12, (k, x, y)


@group("camlds")
def test_learner_files_are_the_score_bundles():
    w, HR = _w(), _HR()
    import v3_setup as V
    lv = HR.learner_values("camlds", "camlds", w.dev_folds, V.LEARNER_SEEDS)
    assert sorted(lv) == ["IPPO_CF_strict C10", "MAPPO_CF_silent C10", "strict_IPPO C00"], sorted(lv)
    for k, per in lv.items():
        assert sorted(per) == list(w.dev_folds) and all(len(v) == 10 for v in per.values()), k


# ── leakage ──────────────────────────────────────────────────────────────────────────────────────────────────────
@group(*ALL)
def test_deployable_rules_use_only_view_and_scores():
    """Every deployable rule, given a simulator proxy that answers only scores, acts exactly as with the real one;
    every privileged rule is refused by the proxy (positive control)."""
    import v3_rules as R
    import v3_setup as V
    w = _w()
    f = w.dev_folds[0]
    bundles = V.dev_bundles(f, 91, 12)
    _install_stubs()
    for name in R.names():
        if R.is_deployable(name):
            lockstep(lambda env, n=name: R.build(n, env, w.cfg, f), lambda env, n=name: R.build(n, env, w.cfg, f),
                     bundles, wrap_b=ScoreOnly)
        else:
            try:
                lockstep(lambda env, n=name: R.build(n, env, w.cfg, f), lambda env, n=name: R.build(n, env, w.cfg, f),
                         bundles, wrap_b=ScoreOnly)
            except AssertionError as ex:
                assert "asked the simulator" in str(ex), (name, ex)
            else:
                raise AssertionError(f"{name} is called privileged but used nothing privileged")


def _perturb_future(bundle):
    """The bundle with every attack's commands, zones and draws replaced from the middle of its recording on (the
    command sets by ones with another best response). -> (perturbed bundle, {run: first perturbed command index})."""
    import dataclasses
    import numpy as np
    w = _w()
    env = w.MA.FrontAdapter(w.cfg, w.crules).env
    best = lambda c: int(np.argmax([env.score(c, a) for a in range(6)]))
    pool = sorted({tuple(sorted(c)) for sp in bundle.specs for c in sp.commands})
    zones = [int(z) for z in w.E.AGENT_ZONE]
    specs, cut = [], {}
    for sp in bundle.specs:
        m = max(1, sp.horizon // 2)
        cmds, pos, u = list(sp.commands), np.array(sp.positions).copy(), sp.u.copy()
        for t in range(m, sp.horizon):
            alt = [c for c in pool if best(c) != best(cmds[t])]
            if alt:
                cmds[t] = alt[t % len(alt)]
            pos[t] = zones[(zones.index(int(pos[t])) + 1) % len(zones)] if int(pos[t]) in zones else zones[0]
        u[:, m:] = 1.0 - u[:, m:]
        specs.append(dataclasses.replace(sp, commands=tuple(cmds), positions=pos, u=u))
        cut[sp.run_id] = m
    return type(bundle)(tuple(specs), bundle.offsets, dict(bundle.key, perturbed=True)), cut


def _first_difference_before_cut(make, bundles):
    """Plays `make(env)` on each bundle and on its perturbed copy in lockstep, comparing views and actions up to and
    including the first tick in which an attack is about to execute a perturbed command. -> None, or where the actions
    first differ."""
    import numpy as np
    w = _w()
    A_, B_ = w.MA.FrontAdapter(w.cfg, w.crules), w.MA.FrontAdapter(w.cfg, w.crules)
    ra, rb = make(A_.env), make(B_.env)
    for b in bundles:
        b2, cut = _perturb_future(b)
        A_.reset(b)
        B_.reset(b2)
        for r in (ra, rb):
            if hasattr(r, "begin"):
                r.begin()
        while not A_.done:
            frontier = any(s.t >= cut[s.key] for s in A_.env.active())
            va, vb = A_.env.view(), B_.env.view()
            assert va == vb, f"views differ before a perturbed command executed ({b.key})"
            x, y = np.asarray(ra(va), np.int64), np.asarray(rb(vb), np.int64)
            if not np.array_equal(x, y):
                return f"tick {A_.env.T} of {b.key}: {x} vs {y}"
            if frontier:
                break
            _, _, ia, _ = A_.step(x)
            _, _, ib, _ = B_.step(y)
            for r, i in ((ra, ia), (rb, ib)):
                if hasattr(r, "observe"):
                    r.observe(i)
    return None


AUDIT_SAMPLE = ("priority.ordinary.none:predicted", "rotating.cheap.provide:lookup2", "rotating.ordinary.provide:allowed",
                "joint:predicted@0.5", "joint:predicted_sum@1+low", "independent:predicted_burn_own+low",
                "joint:lookup2_burn_own", "independent:allowed_burn_own")


@group(*ALL)
def test_deployable_rules_ignore_future_commands_zones_and_draws():
    """Audit 4a: changing every attack's commands, zones and random draws from the middle of its recording on changes
    no action of a deployable rule until a changed command is about to execute (views are compared too). Privileged
    rules (current command or zone) do change an action in that window: the positive control."""
    import v3_rules as R
    import v3_setup as V
    w = _w()
    f = w.dev_folds[0]
    bundles = V.dev_bundles(f, 95, 8)
    _install_stubs()
    names = ([f"{c}:{lv}" for c in R.COORDINATION for lv in sorted(R.DEPLOYABLE_LEVELS)]
             + [f"joint:{lv}+low" for lv in ("predicted", "predicted_sum", "lookup2_burn_own")]
             + list(AUDIT_SAMPLE) + ["present_2", "fixed_1"])
    for n in names:
        assert R.is_deployable(n), n
        d = _first_difference_before_cut(lambda env, n=n: R.build(n, env, w.cfg, f), bundles)
        assert d is None, f"{n} reacted to the future: {d}"
    for n in ("joint:tech", "joint:current", "independent:zone", "joint:current_goal"):
        assert _first_difference_before_cut(lambda env, n=n: R.build(n, env, w.cfg, f), bundles) is not None, \
            f"positive control {n} never saw the perturbed present"
    print(f"  {len(names)} deployable rules unchanged by the future; 4 privileged rules changed (positive control)")


@group(*ALL)
def test_independent_rules_are_local_proposals_under_the_budget():
    """Audit 4b: every independent rule's joint action equals (i) each honeypot proposing its OWN want (high class if
    it wants high, else its cheap class; nothing -> ordinary, or low_network with standing decoys) and (ii) the
    simulator's own rotating budget (sim.arbitrate). Emptying every other honeypot's view changes no honeypot's want."""
    import numpy as np
    import v3_rules as R
    import v3_setup as V
    w = _w()
    f = w.dev_folds[0]
    bundles = V.dev_bundles(f, 97, 8)
    _install_stubs()
    names = ([f"independent:{lv}" for lv in sorted(R.DEPLOYABLE_LEVELS)]
             + ["independent:predicted@0.5", "independent:lookup_burn_own+low", "independent:predicted_sum+low",
                "independent:allowed+low"])
    ticks = 0
    for n in names:
        ad = w.MA.FrontAdapter(w.cfg, w.crules)
        rule = R.build(n, ad.env, w.cfg, f)
        base = rule.base if isinstance(rule, R.Standing) else rule
        idle = rule.a if isinstance(rule, R.Standing) else 0
        for b in bundles:
            ad.reset(b)
            rule.begin()
            while not ad.done:
                view = ad.env.view()
                a = np.asarray(rule(view), np.int64)
                W = base.wants(view)
                prop = [(W[i]["hi"] if W[i]["high"] else W[i]["cheap"]) if i in W else idle for i in range(w.E.N_AGENTS)]
                assert np.array_equal(ad.env.arbitrate(prop), a), (n, b.key, ad.env.T, prop, a)
                for i in range(w.E.N_AGENTS):
                    alone = dict(view, agents=[x if j == i else {"seen": [], "wired": []} for j, x in enumerate(view["agents"])])
                    assert base.wants(alone).get(i) == W.get(i), (n, i, ad.env.T)
                _, _, info, _ = ad.step(a)
                rule.observe(info)
                ticks += 1
    print(f"  {len(names)} independent rules, {ticks} ticks: local proposals + the simulator's budget, exactly")


@group("camlds", "cl_none")
def test_own_burn_posterior_reads_only_its_own_zone():
    """Audit 4c: an honeypot's own-log posterior is unchanged when every record logged in OTHER zones is altered
    (techniques, executed response, engaged); the shared posterior changes (positive control)."""
    import copy
    import numpy as np
    import v3_rules as R
    import v3_setup as V
    from v3_knowledge import BurnTracker
    w = _w()
    f = w.dev_folds[0]
    g = np.random.default_rng(5)
    changed_shared = compared = 0
    ad = w.MA.FrontAdapter(w.cfg, w.crules)
    rule = R.build("joint:allowed", ad.env, w.cfg, f)
    for b in V.dev_bundles(f, 99, 12):
        ad.reset(b)
        rule.begin()
        own = {i: (BurnTracker.of(ad.env, w.cfg, "own"), BurnTracker.of(ad.env, w.cfg, "own")) for i in range(w.E.N_AGENTS)}
        sh = (BurnTracker.of(ad.env, w.cfg), BurnTracker.of(ad.env, w.cfg))
        while not ad.done:
            a = rule(ad.env.view())
            _, _, info, _ = ad.step(a)
            rule.observe(info)
            for i, (real, alt) in own.items():
                other = copy.deepcopy(info)
                for r in other["streams"]:
                    if r["ag"] is not None and r["ag"] != i:
                        r["engaged"] = not r["engaged"]
                        r["d"] = int(g.integers(6))
                        r["labels"] = (int(g.integers(w.E.NT)),)
                real.update(info)
                alt.update(other)
                assert real.p.keys() == alt.p.keys() or all(k[0] != i for k in set(real.p) ^ set(alt.p))
                for k, v in real.p.items():
                    if k[0] == i:
                        assert alt.p[k] == v, (i, k)
                        compared += 1
                if i == 0:
                    sh[0].update(info)
                    sh[1].update(other)
                    changed_shared += any(sh[0].p.get(k) != sh[1].p.get(k) for k in set(sh[0].p) | set(sh[1].p))
    assert compared > 100 and changed_shared > 0, (compared, changed_shared)
    print(f"  {compared} own-log posteriors unchanged; shared posterior changed in {changed_shared} ticks (control)")


@group(*ALL)
def test_audit_rule_names():
    """The audit's names build the intended rules: the factorial's two corners are the independent and joint rules, a
    zero price is the rule itself, a price only lowers scores by price x cost (a subsidy raises them), own-log levels use
    scope 'own'; the audit's play records the own-log and the in-view calibrations."""
    import v3_rules as R
    w = _w()
    rules = R.audit_rules()
    assert len(rules) == len(set(rules)) == 6 + 40 + 2 * (13 + 13 + 14) + 20, len(rules)
    assert all(f"independent:lookup@{p:g}" in rules for p in R.AUDIT_SUBSIDIES) and min(R.AUDIT_SUBSIDIES) < 0
    assert all(R.known(n) for n in rules) and not R.known("joint:nothing") and not R.known("x.y.z:allowed")
    assert R.parts_of("independent") == ("rotating", "ordinary", "none") == R.parts_of("rotating.ordinary.none")
    ad = w.MA.FrontAdapter(w.cfg, w.crules)
    r = R.build("joint:lookup@0.5+low", ad.env, w.cfg, w.dev_folds[0])
    assert isinstance(r, R.Standing) and r.base.price == 0.5 and r.base.slot == "priority"
    c = R.costs()
    assert c == tuple(float(x) for x in ad.env.costs)
    lab = next(iter(R.lookup_table(w.dev_folds[0]).rep.values()))
    for a in range(6):
        assert abs(r.base.env.score(lab, a) - (ad.env.score(lab, a) - 0.5 * c[a])) < 1e-12
    sub = R.build("independent:lookup@-0.5", ad.env, w.cfg, w.dev_folds[0])
    assert sub.price == -0.5 and sub.slot == "rotating" and R.known("joint:predicted@-2+low")
    for a in range(6):
        assert abs(sub.env.score(lab, a) - (ad.env.score(lab, a) + 0.5 * c[a])) < 1e-12
    import v3_headroom as HR
    import v3_setup as V
    b = V.dev_bundles(w.dev_folds[0], 95, 12)
    rows, cal, goals, extra = HR.play("independent:lookup_burn_own", b, w.dev_folds[0], own=True)
    assert set(extra) == {"own", "view", "own_view"} and extra["own"].count > 0 and extra["view"].count > 0
    assert 0 < extra["own_view"].count <= extra["own"].count
    assert HR.play("independent:lookup_burn_own", b, w.dev_folds[0])[0] == rows      # recording changes no action
    assert r.base.tracker is None and R.build("independent:predicted_burn_own", ad.env, w.cfg, w.dev_folds[0]).scope == "own"
    assert R.build("independent:predicted_burn", ad.env, w.cfg, w.dev_folds[0]).scope == "shared"


@group(*ALL)
def test_lookup_is_fitted_on_training_runs_only():
    """The count model of the lookup levels uses exactly the fold's encoder training runs (never a select or evaluation
    run), the simulator's commands are the runs' commands, and its expected scores match a hand computation."""
    import numpy as np
    import v3_rules as R
    import v3_setup as V
    w = _w()
    runs = w.MF.all_runs()
    ad = w.MA.FrontAdapter(w.cfg, w.crules)
    for f in w.dev_folds:
        t = R.lookup_table(f)
        p = w.MF.parts(w.MF.fold_index(f))
        held = {r for s in ("select", "eval") for ids in p[s].values() for r in ids}
        assert t.runs == tuple(w.MF.encoder_fold(f)["train_runs"]) and not set(t.runs) & held, f
        for b in V.dev_bundles(f, 94, 12):
            for s in b.specs:
                assert [tuple(c) for c in s.commands] == [tuple(c) for c in runs[s.run_id]["commands"]], s.run_id
        for last in list(t.trans)[:5] + [("no such technique",)]:
            d = t.distribution(last)
            assert abs(sum(d.values()) - 1.0) < 1e-12
            row = t.trans.get(R.canon(last), {})
            n = sum(row.values())
            k = max(t.marg, key=t.marg.get)
            assert abs(d[k] - (row.get(k, 0) + R.ALPHA * t.marg[k] / t.n_marg) / (n + R.ALPHA)) < 1e-12
        rule = R.build("joint:lookup", ad.env, w.cfg, f)
        last = t.rep[next(iter(t.trans))]
        want = sum(pr * np.array([ad.env.score(t.rep[k], a) for a in range(6)]) for k, pr in t.distribution(last).items())
        assert np.allclose(rule.expected(last), want, rtol=0, atol=1e-12)
        print(f"  {f}: lookup fitted on {len(t.runs)} training runs, {len(t.trans)} technique sets with a successor")
    try:
        R.build("joint:lookup", ad.env, w.cfg)
    except ValueError:
        pass
    else:
        raise AssertionError("a lookup rule was built without a fold")


@group("camlds", "cl_none")
def test_standing_decoys_change_only_idle_zones():
    """'+low' keeps the base rule's response in every zone with a want and answers low_network in the other zones the
    base rule leaves at ordinary."""
    import numpy as np
    import v3_rules as R
    import v3_setup as V
    w = _w()
    f = w.dev_folds[0]
    ad = w.MA.FrontAdapter(w.cfg, w.crules)
    for name in ("joint:lookup", "independent:allowed_sum"):
        base, std = R.build(name, ad.env, w.cfg, f), R.build(name + R.STANDING, ad.env, w.cfg, f)
        assert R.is_deployable(name + R.STANDING) and std.name.endswith("+low_network")
        ticks = changed = 0
        for b in V.dev_bundles(f, 95, 12):
            ad.reset(b)
            while not ad.done:
                view = ad.env.view()
                xb, xs, wants = np.asarray(base(view)), np.asarray(std(view)), base.wants(view)
                for i in range(len(xb)):
                    want = xb[i] if (i in wants or xb[i] != 0) else 1
                    assert xs[i] == want, (name, ad.env.T, i, xb[i], xs[i])
                    changed += int(xs[i] != xb[i])
                ad.step(xs)
                ticks += 1
        assert ticks > 100 and changed > 0, (ticks, changed)
    try:
        R.Standing(R.build("joint:current", ad.env, w.cfg))
    except ValueError:
        pass
    else:
        raise AssertionError("standing decoys accepted a privileged rule")


@group("camlds")
def test_summed_two_stream_rule_by_hand():
    """allowed_sum acts like allowed in zones with one attack and answers the summed scores in a zone with two."""
    import v3_rules as R
    w = _w()
    env = w.MA.FrontAdapter(w.cfg, w.crules).env
    labs = []
    for r in w.MF.all_runs().values():
        labs += [tuple(c) for c in r["commands"] if tuple(c) not in labs]
        if len(labs) >= 8:
            break
    view = lambda agents: {"tick": 0, "k": 2, "partner_capacity": 1, "agents": agents}
    a, b = R.build("joint:allowed", env, w.cfg), R.build("joint:allowed_sum", env, w.cfg)
    one = view([{"seen": [(f"s{i}", labs[i])], "wired": []} for i in range(4)])
    assert a.wants(one) == b.wants(one)
    two = view([{"seen": [("x", labs[0])], "wired": [("y", labs[5])]}] + [{"seen": [], "wired": []} for _ in range(3)])
    got, want = b.wants(two)[0], w.H._want([env.score(labs[0], x) + env.score(labs[5], x) for x in range(6)])
    assert got == want, (got, want)


@group(*ALL)
def test_burn_tracker_reads_only_logged_fields():
    """Scrambling every field the tracker does not declare (exposed, wired, reward, followed, ...) changes nothing."""
    import random
    import numpy as np
    import v3_rules as R
    import v3_setup as V
    from v3_knowledge import READS, BurnTracker
    w = _w()
    rng = random.Random(3)
    ad = w.MA.FrontAdapter(w.cfg, w.crules)
    rule = R.build("joint:allowed", ad.env, w.cfg)
    ta, tb = BurnTracker.of(ad.env, w.cfg), BurnTracker.of(ad.env, w.cfg)
    steps = 0
    for b in V.dev_bundles(w.dev_folds[-1], 92, 12):
        ad.reset(b)
        ta.begin()
        tb.begin()
        while not ad.done:
            _, _, info, _ = ad.step(np.asarray(rule(ad.env.view()), np.int64))
            junk = {"executed": list(info["executed"]), "proposed": [rng.randrange(6) for _ in range(4)],
                    "denied": rng.randrange(5), "cost": rng.random(),
                    "streams": [{k: (v if k in READS else rng.choice([True, False, -1, 3, 0.5, None]))
                                 for k, v in r.items()} for r in info["streams"]]}
            ta.update(info)
            tb.update(junk)
            assert ta.p == tb.p
            steps += 1
    assert steps > 100


@group("camlds")
def test_burn_tracker_by_hand():
    from v3_knowledge import BurnTracker
    sc = {0: 0.05, 1: 0.1, 2: 0.9, 3: 0.45, 4: 0.45, 5: 0.9}
    t = BurnTracker(lambda lab, d: sc[d], beta=0.2, efficacy=1.0, dead_end_exposure=0.4)
    rec = lambda key, ag, d, eng: {"s": key, "ag": ag, "d": d, "labels": (7,), "engaged": eng}
    t.update({"executed": [2, 0, 0, 0], "streams": [rec("a", 0, 2, True)]})
    assert abs(t.posterior("a") - 0.02) < 1e-15
    t.update({"executed": [2, 0, 0, 0], "streams": [rec("a", 0, 2, False)]})
    assert abs(t.posterior("a") - 0.02 / (0.02 + 0.98 * 0.1)) < 1e-15
    t.update({"executed": [0, 3, 0, 0], "streams": [rec("b", 1, 3, True)]})           # lure, nobody high: dead end
    assert abs(t.posterior("b") - (1 - (1 - 0.2 * 0.55) * 0.6)) < 1e-15
    t.update({"executed": [5, 3, 0, 0], "streams": [rec("c", 1, 3, True)]})           # lure with a high partner
    assert abs(t.posterior("c") - 0.2 * 0.55) < 1e-15
    before = dict(t.p)
    t.update({"executed": [0, 0, 0, 0], "streams": [rec("a", None, 0, False)]})       # undefended zone: no log
    assert t.p == before
    own = BurnTracker(lambda lab, d: sc[d], 0.2, 1.0, 0.4, scope="own")
    own.update({"executed": [2, 0, 0, 0], "streams": [rec("a", 0, 2, True)]})
    assert abs(own.posterior("a", 0) - 0.2 * (1 - 0.9)) < 1e-15 and own.posterior("a", 1) == 0.0


@group("camlds", "cl_goal")
def test_burn_posterior_is_informative():
    """Under a deployable rule on development bundles the posterior beats the base rate and is calibrated."""
    import v3_setup as V
    from v3_knowledge import Calibration
    w, HR = _w(), _HR()
    total = Calibration()
    for f in w.dev_folds:
        _, cal, _ = HR.play("joint:allowed", V.dev_bundles(f, 93, 24))
        for k in ("n", "sp", "sy"):
            getattr(total, k)[:] += getattr(cal, k)
        total.sq += cal.sq
        total.count += cal.count
        total.pos += cal.pos
    s = total.summary()
    print("  burn posterior:", {k: s[k] for k in ("n", "positive_rate", "brier", "brier_base_rate", "ece")})
    assert s["n"] > 1000 and s["brier"] < 0.8 * s["brier_base_rate"] and s["ece"] < 0.05, s


# ── CasinoLimit goal ─────────────────────────────────────────────────────────────────────────────────────────────
@group("cl_goal")
def test_target_matches_mission():
    import importlib.util
    import v3_goal as G
    import v3_setup as V
    spec = importlib.util.spec_from_file_location("v3_mission_reference", str(V.MISSION))
    M = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(M)
    runs = _w().MF.all_runs()
    assert len(runs) == 114
    for r in runs.values():
        assert G.target_of(r["positions"]) == M.target_of(r["positions"]), r["id"]


@group("cl_goal")
def test_goal_rules_on_every_run():
    import numpy as np
    import v3_goal as G
    w = _w()
    runs, labels = w.MF.all_runs(), w.goal_labels
    assert labels and all(w.CW.tactic_table()[w.CW.LABELS[i]]["tactic"] == G.GOAL_TACTIC for i in labels)
    usable = [r for r in runs.values() if w.MF.usable(r)]
    count = {}
    for rule in G.RULES:
        n = 0
        for r in usable:
            m, g = G.goal_flags(r["commands"], r["positions"], rule, labels)
            if m is None:
                assert not g.any()
                continue
            n += 1
            on = np.array([x == m for x in r["positions"]])
            assert g.any() and not (g & ~on).any(), r["id"]
            if rule == "privesc":
                assert all(any(t in labels for t in c) == bool(f) for c, f, o in zip(r["commands"], g, on) if o)
            if rule == "arrival":
                assert g.sum() == 1 and int(np.argmax(g)) == G.target_of(r["positions"])[0]
            if rule == "all":
                assert (g == on).all()
        count[rule] = n
    print(f"  P1-eligible usable runs ({len(usable)} usable): {count}")
    assert count["none"] == 0 and 0 < count["privesc"] <= count["arrival"] == count["all"]


@group("cl_goal")
def test_goal_keeps_every_frozen_uniform():
    import numpy as np
    import v3_goal as G
    w = _w()
    assert w.frozen_make_spec is not None and w.E.make_spec.v3_rule == "privesc"
    meta = w.E.scenario_metadata(w.cfg.goals)
    for k, r in enumerate(sorted(w.MF.all_runs().values(), key=lambda r: r["id"])):
        r1, r2 = np.random.default_rng([11, k]), np.random.default_rng([11, k])
        a, b = w.frozen_make_spec(r, r1, meta), w.E.make_spec(r, r2, meta)
        assert np.array_equal(a.u, b.u) and a.commands == b.commands and np.array_equal(a.positions, b.positions)
        assert (a.entry, a.scenario, a.run_id) == (b.entry, b.scenario, b.run_id) and r1.random() == r2.random()
        assert a.target == -1 and not a.p1 and not a.goal_cmd.any()            # the frozen CasinoLimit spec
        m, g = G.goal_flags(r["commands"], r["positions"], "privesc", w.goal_labels)
        assert b.p1 == (m is not None) and np.array_equal(b.goal_cmd, g)
        assert b.target == (w.E.POS_ID[m] if m is not None else -1)


@group("cl_goal")
def test_goal_never_enters_actor_inputs():
    """With and without goals, every actor input and view is identical until a goal ends a stream."""
    import dataclasses
    import numpy as np
    import v3_rules as R
    import v3_setup as V
    from bundles import Bundle
    w = _w()
    compared = 0
    for b in V.score_bundles("CL1", 10)[:40]:
        plain = Bundle(tuple(dataclasses.replace(s, target=-1, goal_cmd=np.zeros(len(s.commands), bool), p1=False)
                             for s in b.specs), b.offsets, b.key)
        A_, B_ = w.MA.FrontAdapter(w.cfg, w.crules), w.MA.FrontAdapter(w.cfg, w.crules)
        A_.reset(b)
        B_.reset(plain)
        ra, rb = R.build("present_1", A_.env, w.cfg), R.build("present_1", B_.env, w.cfg)
        while not A_.done and not any(s.objective for s in A_.env.streams):
            for x in ("local", "h", "mask", "sighted", "recent"):
                assert np.array_equal(getattr(A_, x), getattr(B_, x)), x
            assert A_.env.view() == B_.env.view()
            a = np.asarray(ra(A_.env.view()), np.int64)
            assert np.array_equal(a, np.asarray(rb(B_.env.view()), np.int64))
            A_.step(a)
            B_.step(a)
            compared += 1
    assert compared > 1000, compared


@group("cl_goal")
def test_development_bundles_have_eligible_attacks():
    import v3_setup as V
    w = _w()
    for f in w.dev_folds:
        b = V.score_bundles(f, 10)
        el = sum(s.p1 for x in b for s in x.specs)
        assert el > 0, f
        print(f"  {f}: {el} eligible of {3 * len(b)} streams in the score bundles of seed 10")


@group("cl_none")
def test_no_goal_is_the_frozen_world():
    w = _w()
    assert w.goal == "none" and w.frozen_make_spec is None and not hasattr(w.E.make_spec, "v3_rule")


@group(*ALL)
def test_code_identity_is_stable():
    import v3_setup as V
    a = V.code_identity()
    assert a == V.code_identity() and len(a) >= 16


# ── Stage 2 ──────────────────────────────────────────────────────────────────────────────────────────────────────
WORLD_DIR = {"camlds": "camlds_camlds", "privesc": "casinolimit_privesc", "none": "casinolimit_none"}


@group(*ALL)
def test_stage1_rule_list_is_unchanged():
    """STAGE1_RULES is exactly the rule list of the committed Stage 1 run of this world (same names, same order)."""
    import v3_rules as R
    import v3_setup as V
    w = _w()
    res = json.loads((V.RESULTS / "headroom" / WORLD_DIR[w.goal] / "HEADROOM.json").read_text(encoding="utf-8"))
    assert list(R.STAGE1_RULES) == res["rules"] and len(R.STAGE1_RULES) == 47
    assert set(R.STAGE1_RULES) < set(R.names()) and set(R.STAGE2_RULES) < set(R.names())
    assert all(R.is_deployable(n) for n in R.STAGE2_RULES if not n.endswith((":tech", ":tech+low")))


@group("camlds", "cl_goal")
def test_encoder_numpy_matches_torch():
    """The numpy predictor (used by the rules) gives the torch model's outputs, every head, on whole runs."""
    import numpy as np
    import v3_encoder as X
    torch = X._torch()
    data = X.Data()
    nets = [X.make_net(data.D, data.NT, s) for s in (3, 4)]
    for n in nets:
        n.eval()
    W, sha = X.export(nets)
    P = X.Predictor(W, data.score, data.NT, data.NP, sha)
    rids = sorted(data.runs, key=lambda r: -len(data.runs[r]["commands"]))[:1] + sorted(data.runs)[:3]
    worst = 0.0
    for rid in rids:
        a = data.arrays(rid)
        with torch.no_grad():
            outs = [n(torch.from_numpy(a["x"][None]), torch.from_numpy(a["last_score"][None])) for n in nets]
        pr = P.run(a["cmds"], a["zones"])
        for k in ("score", "tech"):
            t = np.mean([o[k][0].numpy() for o in outs], 0)
            worst = max(worst, float(np.abs(t - np.array([p[k] for p in pr])).max()))
        for k in ("moved", "goal"):
            t = np.mean([torch.sigmoid(o[k][0]).numpy() for o in outs], 0)
            worst = max(worst, float(np.abs(t - np.array([p[k] for p in pr])).max()))
    assert worst < 1e-5, worst
    print(f"  numpy vs torch, {len(rids)} runs (longest {len(data.runs[rids[0]]['commands'])} commands): max |diff| {worst:.1e}")


@group("camlds", "cl_goal")
def test_predictor_is_past_only_and_reads_only_the_log():
    """(1) Changing commands after j leaves every prediction up to j unchanged. (2) In play, the live predictor's state
    of every attack equals the predictor run on that attack's logged commands (techniques and executed zone), and
    equals the run on the recorded zones until the attack is first redirected."""
    import numpy as np
    import v3_encoder as X
    import v3_rules as R
    import v3_setup as V
    w = _w()
    data = X.Data()
    P = _stub_predictor(5)
    for rid in sorted(data.runs)[:3]:
        a = data.arrays(rid)
        cmds, zs = list(a["cmds"]), list(a["zones"])
        j = len(cmds) // 2
        alt_c = cmds[:j + 1] + [cmds[0]] * (len(cmds) - j - 1)
        alt_z = zs[:j + 1] + [(zs[0] + 1) % data.NP] * (len(cmds) - j - 1)
        pa, pb = P.run(cmds, zs), P.run(alt_c, alt_z)
        assert all(pa[i]["score"] == pb[i]["score"] and pa[i]["goal"] == pb[i]["goal"] for i in range(j + 1)), rid
    f = w.dev_folds[0]
    ad = w.MA.FrontAdapter(w.cfg, w.crules)
    rule = R.build("joint:lookup", ad.env, w.cfg, f)          # partner provision: lures redirect attacks
    live = X.Live(P)
    checked = redirected = 0
    for b in V.dev_bundles(f, 97, 12):
        ad.reset(b)
        live.begin()
        log, moved_once = {}, set()
        while not ad.done:
            for s in ad.env.active():
                if s.t == 0:
                    continue
                c, z = zip(*log[s.key])
                want = P.run(list(c), list(z))[-1]["score"]
                assert live.prediction(s.key)["score"] == want, (s.key, s.t)
                if s.key not in moved_once:
                    assert list(z) == [int(x) for x in s.spec.positions[:s.t]], s.key
                checked += 1
            _, _, info, _ = ad.step(np.asarray(rule(ad.env.view()), np.int64))
            rule.observe(info)
            live.update(info)
            for r in info["streams"]:
                log.setdefault(r["s"], []).append((tuple(r["labels"]), int(r["nz"])))
                if r["followed"]:
                    moved_once.add(r["s"])
                    redirected += 1
    assert checked > 200 and redirected > 0, (checked, redirected)
    print(f"  {checked} live predictions checked, {redirected} redirected commands among them")


@group("camlds", "cl_goal")
def test_encoder_is_trained_on_training_runs_only():
    """The encoder split is the fold's encoder training runs (no select or evaluation run), the inner split is a
    partition of it, the count baselines equal v3_rules' lookup, and a trained encoder's record (if present) matches
    the split and its weights file."""
    import numpy as np
    import v3_encoder as X
    import v3_rules as R
    import v3_setup as V
    w = _w()
    data = X.Data()
    rec = V.RESULTS / "encoder" / w.dataset / "ENCODER.json"
    trained = {r["fold"]: r for r in json.loads(rec.read_text(encoding="utf-8"))["folds"]} if rec.exists() else {}
    for f in w.dev_folds:
        sp = X.split(f)
        p = w.MF.parts(w.MF.fold_index(f))
        held = {r for s_ in ("select", "eval") for ids in p[s_].values() for r in ids}
        assert sp["train"] == sorted(w.MF.encoder_fold(f)["train_runs"]) and not set(sp["train"]) & held
        assert sorted(sp["inner_train"] + sp["inner_val"]) == sp["train"] and not set(sp["inner_train"]) & set(sp["inner_val"])
        assert set(sp["select"]) == {r for ids in p["select"].values() for r in ids}
        C, T = X.Counts(data, sp["train"]), R.lookup_table(f)
        for last in list(T.trans)[:20]:
            d1, d2 = C.p1(last), T.distribution(last)
            assert set(d1) == set(d2) and max(abs(d1[k] - d2[k]) for k in d1) < 1e-12
        if f in trained:
            assert trained[f]["split"]["train"] == sp["train"] and trained[f]["split"]["select"] == sp["select"]
            z = np.load(V.RESULTS / "encoder" / w.dataset / f / "weights.npz")
            assert X.weights_sha({k: z[k] for k in z.files}) == trained[f]["weights_sha256"], f
            if "known_sets" in z.files:                # the fallback's sets come from the training runs only
                known = {tuple(int(i) for i in np.flatnonzero(row)) for row in z["known_sets"]}
                assert known == X.known_sets(data, sp["train"]), f
            print(f"  {f}: trained encoder record and weights match ({trained[f]['weights_sha256'][:12]})")
        else:
            print(f"  {f}: no trained encoder here (split checks only)")


@group("camlds", "cl_goal")
def test_novelty_fallback_repeats_the_last_command():
    """With known sets, a command whose technique set is not among them is answered with the scores and techniques of
    that command (repeat_previous); a known one gets the model's answer."""
    import numpy as np
    import v3_encoder as X
    w = _w()
    data = X.Data()
    rid = sorted(data.runs, key=lambda r: -len(data.runs[r]["commands"]))[0]
    cmds = [tuple(c) for c in data.runs[rid]["commands"]]
    zs = data.zones(data.runs[rid])
    known = set(tuple(sorted(c)) for c in cmds[::2])
    W = _stub_weights(9)
    W["known_sets"] = np.stack([X.multi_hot(k, data.NT) for k in sorted(known)]).astype(np.float32)
    P = X.Predictor(W, data.score, data.NT, data.NP)
    plain = X.Predictor(_stub_weights(9), data.score, data.NT, data.NP)
    assert P.known == known and plain.known is None
    n_novel = 0
    for c, a, b in zip(cmds, P.run(cmds, zs), plain.run(cmds, zs)):
        if tuple(sorted(c)) in known:
            assert not a["novel"] and a["score"] == b["score"]
        else:
            n_novel += 1
            assert a["novel"] and a["score"] == [float(v) for v in data.score(c)]
            assert np.array_equal(a["tech"], X.multi_hot(c, data.NT)) and a["goal"] == b["goal"]
    assert n_novel > 0


@group("camlds", "cl_goal")
def test_state_tree_reset_changes_nothing():
    """Emptying the predictor's state tree between episodes (memory bound) gives exactly the same actions."""
    import v3_encoder as X
    import v3_rules as R
    import v3_setup as V
    w = _w()
    f = w.dev_folds[0]
    small, big = _stub_predictor(23), _stub_predictor(23)
    small.MAX_NODES = 40

    def make(P):
        def mk(env):
            r = R.build("joint:predicted_sum+low", env, w.cfg, f)
            r.base.live = X.Live(P)
            return r
        return mk
    n = lockstep(make(small), make(big), V.dev_bundles(f, 99, 12))
    assert small.generation > 3 and big.generation == 1, (small.generation, big.generation)
    print(f"  {n} ticks identical; small tree emptied {small.generation - 1} times")


@group(*ALL)
def test_lookup2_by_hand():
    """The second-order lookup is a distribution, equals the encoder study's count baseline, backs off to the first
    order without a previous command, and in play reads exactly each attack's last two logged commands."""
    import numpy as np
    import v3_encoder as X
    import v3_rules as R
    import v3_setup as V
    w = _w()
    data = X.Data()
    f = w.dev_folds[0]
    T, C = R.lookup_table(f), X.Counts(data, X.split(f)["train"])
    pairs = []
    for rid in X.split(f)["select"]:
        cmds = [tuple(c) for c in data.runs[rid]["commands"]]
        pairs += list(zip(cmds, cmds[1:]))
    for prev, last in pairs[:60] + [(None, pairs[0][1])]:
        d, e = T.distribution2(prev, last), C.p2(prev, last)
        assert abs(sum(d.values()) - 1.0) < 1e-12 and max(abs(d[k] - e[k]) for k in d) < 1e-12
    assert T.distribution2(None, pairs[0][1]) == T.distribution(pairs[0][1])
    ad = w.MA.FrontAdapter(w.cfg, w.crules)
    rule = R.build("joint:lookup2", ad.env, w.cfg, f)
    n = 0
    for b in V.dev_bundles(f, 98, 8):
        ad.reset(b)
        rule.begin()
        while not ad.done:
            for s in ad.env.active():
                if s.t >= 1:
                    prev, last, k = rule.logged[s.key]
                    assert k == s.t and tuple(last) == tuple(s.spec.commands[s.t - 1])
                    assert (prev is None) == (s.t == 1) and (prev is None or tuple(prev) == tuple(s.spec.commands[s.t - 2]))
                    want = sum(pr * np.array([ad.env.score(T.rep[k_], a) for a in range(6)])
                               for k_, pr in T.distribution2(prev, last).items())
                    assert np.allclose(rule.vector(s.key, s.last_labels), want, rtol=0, atol=1e-12)
                    n += 1
            _, _, info, _ = ad.step(np.asarray(rule(ad.env.view()), np.int64))
            rule.observe(info)
    assert n > 100, n


@group("camlds", "cl_none")
def test_copy_predictor_gives_the_allowed_actions():
    """Wiring of the predicted levels: with the copy gate saturated (prediction = the scores of the last command),
    predicted, predicted_sum and predicted_burn act exactly like allowed, allowed_sum and allowed_burn."""
    import v3_rules as R
    import v3_setup as V
    w = _w()
    f = w.dev_folds[0]
    bundles = V.dev_bundles(f, 96, 12)
    _install_stubs(copy=True)
    try:
        ticks = 0
        for c in R.COORDINATION:
            for a, b in (("predicted", "allowed"), ("predicted_sum", "allowed_sum"), ("predicted_burn", "allowed_burn")):
                ticks += lockstep(lambda env, n=f"{c}:{a}": R.build(n, env, w.cfg, f),
                                  lambda env, n=f"{c}:{b}": R.build(n, env, w.cfg, f), bundles)
        print(f"  6 pairs, {ticks} ticks with identical actions")
    finally:
        _install_stubs(copy=False)


@group(*ALL)
def test_trained_weights_fit_the_world():
    """If trained encoder weights are present, they load and fit this world's input width (CasinoLimit's weights
    serve both of its worlds: the goal head is not used by any rule)."""
    import v3_encoder as X
    import v3_setup as V
    w = _w()
    for f in w.dev_folds:
        path = V.RESULTS / "encoder" / w.dataset / f / "weights.npz"
        if not path.exists():
            print(f"  {f}: no trained weights here")
            continue
        P = X.Predictor.load(path, X.Scorer(w.MA.FrontAdapter(w.cfg, w.crules).env), w.E.NT, w.E.N_POS)
        assert P.S == len(X.SEEDS) and P.H == X.HIDDEN, (P.S, P.H)
        print(f"  {f}: {P.S} seeds, hidden {P.H}, weights {P.sha[:12]}")


# ── runner ───────────────────────────────────────────────────────────────────────────────────────────────────────
def run_group(g, part=None):
    import v3_setup as V
    dataset, goal = GROUPS[g]
    t0 = time.time()
    V.load(dataset, goal)
    import v3_headroom as HR
    HR._init(dataset, goal)
    bad = []
    names = [n for n, (_, gs) in TESTS.items() if g in gs]
    for n in names:
        t = time.time()
        try:
            TESTS[n][0]()
            print(f"PASS  {g}: {n} ({time.time() - t:.0f}s)", flush=True)
        except BaseException:
            bad.append(n)
            print(f"FAIL  {g}: {n}\n{traceback.format_exc()}", flush=True)
    print(f"GROUP {g}: {len(names) - len(bad)}/{len(names)} passed ({time.time() - t0:.0f}s)")
    if part:
        Path(part).write_text(json.dumps({"group": g, "tests": names, "failed": bad, "code": V.code_identity()}),
                              encoding="utf-8")
    return 1 if bad else 0


def main(argv):
    if argv:
        return run_group(argv[0], argv[1] if len(argv) > 1 else None)
    import tempfile
    with tempfile.TemporaryDirectory(prefix="v3_selftest_") as tmp:
        parts = {g: Path(tmp) / f"{g}.json" for g in GROUPS}
        procs = {g: subprocess.Popen([sys.executable, str(Path(__file__).resolve()), g, str(parts[g])], cwd=str(HERE))
                 for g in GROUPS}
        codes = {g: p.wait() for g, p in procs.items()}
        groups = {g: json.loads(parts[g].read_text(encoding="utf-8")) if parts[g].exists() else None for g in GROUPS}
    ok = all(c == 0 for c in codes.values()) and all(groups.values())
    rec = {"passed": ok, "written": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "checks": sum(len(x["tests"]) for x in groups.values() if x),
           "failed": sum(len(x["failed"]) for x in groups.values() if x), "groups": groups, "exit_codes": codes}
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "SELFTEST.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print("SELFTEST " + ("PASS" if ok else "FAIL") + f": {codes}; {rec['checks'] - rec['failed']}/{rec['checks']} checks")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
