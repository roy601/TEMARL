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
  goal         CasinoLimit's goal keeps every frozen uniform, matches Tushit Roy's target rule, and never enters an actor
               input (only through the end of a stream)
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


# ── runner ───────────────────────────────────────────────────────────────────────────────────────────────────────
def run_group(g):
    import v3_setup as V
    dataset, goal = GROUPS[g]
    t0 = time.time()
    V.load(dataset, goal)
    import v3_headroom as HR
    HR._init(dataset, goal)
    bad = 0
    names = [n for n, (_, gs) in TESTS.items() if g in gs]
    for n in names:
        t = time.time()
        try:
            TESTS[n][0]()
            print(f"PASS  {g}: {n} ({time.time() - t:.0f}s)", flush=True)
        except BaseException:
            bad += 1
            print(f"FAIL  {g}: {n}\n{traceback.format_exc()}", flush=True)
    print(f"GROUP {g}: {len(names) - bad}/{len(names)} passed ({time.time() - t0:.0f}s)")
    return 1 if bad else 0


def main(argv):
    if argv:
        return run_group(argv[0])
    procs = {g: subprocess.Popen([sys.executable, str(Path(__file__).resolve()), g], cwd=str(HERE)) for g in GROUPS}
    codes = {g: p.wait() for g, p in procs.items()}
    ok = all(c == 0 for c in codes.values())
    print("SELFTEST " + ("PASS" if ok else "FAIL") + f": {codes}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
