# -*- coding: utf-8 -*-
"""Stage 3 checks of EEMARL v3 (CAM-LDS world, one process). The rule checks use test_v3's random stub encoder
weights, so they do not depend on trained files.

  python test_stage3.py              every check; writes results/SELFTEST_STAGE3.json

What is checked
  sufficiency   from ONE honeypot's team features a hand decoder gives exactly that honeypot's action of the teacher,
                for the joint rule and five other combinations of the coordination parts; from the local features the
                own proposals give, after the simulator's budget, exactly the independent rule's executed actions
  teacher       the teacher inside the feature builder acts exactly as the rule built by v3_rules
  leakage       the features use only the view, the logged records and response scores (a simulator proxy refuses
                anything else); changing every attack's future commands, zones and draws changes no feature before a
                changed command executes; a local honeypot's features do not change when every other honeypot's view
                is emptied (team features do: positive control)
  memory        the memory block is the honeypot's own executed responses and own decoy-log outcomes
  scoring       the policy wrapper with the hand decoder in place of the network gives exactly the teacher's summary
                through v3_headroom.play, with agreement 1
  actor         the network is invariant to the order of the attack slots
  training      a (smoke-size) cell is deterministic: same weights and same summaries twice; training bundles come
                from the fold's training runs only
"""
from __future__ import annotations

import json
import sys
import tempfile
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
TESTS = []


def check(fn):
    TESTS.append(fn)
    return fn


def _setup():
    import v3_setup as V
    V.load("camlds")
    import test_v3 as T
    import v3_headroom as HR
    HR._init("camlds", None)
    T._install_stubs()
    return V, T


def _pair(teacher, scope, bundles, fn):
    """Plays the teacher on one adapter through a feature builder; fn(view, X, label, act, ad) is called every tick."""
    import numpy as np
    import v3_setup as V
    import v3_stage3 as S
    w = V.world()
    ad = w.MA.FrontAdapter(w.cfg, w.crules)
    F = S.Features(ad.env, w.cfg, w.dev_folds[0], teacher, scope)
    n = 0
    for b in bundles:
        ad.reset(b)
        F.begin()
        while not ad.done:
            view = ad.env.view()
            X, label, act = F.build(view)
            fn(view, X, label, act, ad)
            _, _, info, _ = ad.step(np.asarray(act))
            F.observe(info)
            n += 1
    return n


@check
def test_team_features_decode_to_the_teacher():
    import numpy as np
    import v3_rules as R
    import v3_setup as V
    import v3_stage3 as S
    w = V.world()
    f = w.dev_folds[0]
    bundles = V.dev_bundles(f, 91, 12)
    for coord in ("joint", "independent", "priority.ordinary.none", "rotating.cheap.provide", "priority.cheap.none",
                  "rotating.ordinary.provide"):
        parts = R.parts_of(coord)
        ref_ad = w.MA.FrontAdapter(w.cfg, w.crules)
        ref = R.build(f"{coord}:predicted", ref_ad.env, w.cfg, f)
        it = iter(bundles)
        state = {"b": None}

        def fn(view, X, label, act, ad, parts=parts, ref=ref, ref_ad=ref_ad):
            if state["b"] is not ad.bundle:            # a new bundle: restart the reference in lockstep
                state["b"] = ad.bundle
                ref_ad.reset(ad.bundle)
                ref.begin()
            r = np.asarray(ref(ref_ad.env.view()), np.int64)
            assert np.array_equal(r, act), f"{coord}: the teacher in the features acts {act}, the rule {r}"
            d = np.array([S.decode(x, *parts) for x in X])
            assert np.array_equal(d, act), f"{coord}: decoded {d}, teacher {act} at tick {view['tick']}"
            d2 = np.array([S.decode_rule(x, *parts[1:]) for x in X])     # rule-branch inputs only
            assert np.array_equal(d2, act), f"{coord}: decoded from the rule inputs {d2}, teacher {act}"
            _, _, info, _ = ref_ad.step(r)
            ref.observe(info)

        n = _pair(f"{coord}:predicted", "team", list(it), fn)
    print(f"  6 coordinations decoded exactly from one honeypot's team features and from its {S.RULE_DIM} rule "
          f"inputs alone ({n} ticks each)")


@check
def test_local_features_give_the_independent_rule():
    import numpy as np
    import v3_setup as V
    import v3_stage3 as S
    bundles = V.dev_bundles(V.world().dev_folds[0], 92, 12)

    def fn(view, X, label, act, ad):
        prop = np.array([S.own_proposal(x) for x in X])
        assert np.array_equal(prop, label), (prop, label)
        assert np.array_equal(S.budget(prop, view["tick"], view["k"]), act)
        assert np.array_equal(ad.env.arbitrate(prop), act), "the local budget differs from the simulator's"

    n = _pair("independent:predicted", "local", bundles, fn)
    print(f"  {n} ticks: own proposals + the simulator's budget = the independent rule")


@check
def test_features_use_only_view_and_scores():
    import numpy as np
    import test_v3 as T
    import v3_setup as V
    import v3_stage3 as S
    w = V.world()
    f = w.dev_folds[0]
    bundles = V.dev_bundles(f, 93, 8)
    for teacher, scope in (("joint:predicted", "team"), ("joint:predicted", "local"), ("independent:predicted", "local")):
        A_, B_ = w.MA.FrontAdapter(w.cfg, w.crules), w.MA.FrontAdapter(w.cfg, w.crules)
        Fa, Fb = S.Features(A_.env, w.cfg, f, teacher, scope), S.Features(T.ScoreOnly(B_.env), w.cfg, f, teacher, scope)
        for b in bundles:
            A_.reset(b)
            B_.reset(b)
            Fa.begin()
            Fb.begin()
            while not A_.done:
                xa, la, aa = Fa.build(A_.env.view())
                xb, lb, ab = Fb.build(B_.env.view())
                assert np.array_equal(xa, xb) and np.array_equal(la, lb) and np.array_equal(aa, ab)
                _, _, ia, _ = A_.step(aa)
                _, _, ib, _ = B_.step(ab)
                Fa.observe(ia)
                Fb.observe(ib)
    print("  features identical with a simulator proxy that answers only scores (3 teacher/scope pairs)")


@check
def test_features_ignore_the_future():
    import numpy as np
    import test_v3 as T
    import v3_setup as V
    import v3_stage3 as S
    w = V.world()
    f = w.dev_folds[0]
    bundles = V.dev_bundles(f, 95, 8)
    ticks = 0
    for scope in SCOPE_LIST:
        A_, B_ = w.MA.FrontAdapter(w.cfg, w.crules), w.MA.FrontAdapter(w.cfg, w.crules)
        Fa, Fb = S.Features(A_.env, w.cfg, f, "joint:predicted", scope), S.Features(B_.env, w.cfg, f, "joint:predicted",
                                                                                     scope)
        for b in bundles:
            b2, cut = T._perturb_future(b)
            A_.reset(b)
            B_.reset(b2)
            Fa.begin()
            Fb.begin()
            while not A_.done:
                frontier = any(s.t >= cut[s.key] for s in A_.env.active())
                xa, _, aa = Fa.build(A_.env.view())
                xb, _, ab = Fb.build(B_.env.view())
                assert np.array_equal(xa, xb), f"{scope}: features differ before a perturbed command ({b.key})"
                ticks += 1
                if frontier:
                    break
                _, _, ia, _ = A_.step(aa)
                _, _, ib, _ = B_.step(aa)
                Fa.observe(ia)
                Fb.observe(ib)
    print(f"  {ticks} ticks: features unchanged by every attack's future commands, zones and draws")


SCOPE_LIST = ("team", "local")


@check
def test_local_scope_sees_only_its_own_view():
    import copy
    import numpy as np
    import v3_setup as V
    import v3_stage3 as S
    w = V.world()
    f = w.dev_folds[0]
    bundles = V.dev_bundles(f, 96, 12)
    for scope, must_equal in (("local", True), ("team", False)):
        ad = w.MA.FrontAdapter(w.cfg, w.crules)
        F = S.Features(ad.env, w.cfg, f, "joint:predicted", scope)
        alone = [S.Features(ad.env, w.cfg, f, "joint:predicted", scope) for _ in range(4)]
        differs = 0
        for b in bundles:
            ad.reset(b)
            for g in [F] + alone:
                g.begin()
            while not ad.done:
                view = ad.env.view()
                X, _, act = F.build(view)
                for i, g in enumerate(alone):
                    v = copy.deepcopy(view)
                    for j in range(4):
                        if j != i:
                            v["agents"][j] = {"seen": [], "wired": []}
                    xi = g.build(v)[0][i]
                    if must_equal:
                        assert np.array_equal(xi, X[i]), f"local honeypot {i} reacted to another zone's view"
                    else:
                        differs += int(not np.array_equal(xi, X[i]))
                _, _, info, _ = ad.step(act)
                for g in [F] + alone:
                    g.observe(info)
        if not must_equal:
            assert differs > 0, "team features never used another zone's view (positive control failed)"
    print(f"  local features ignore the other zones' views; team features use them ({differs} honeypot-ticks differ)")


@check
def test_memory_is_the_own_log():
    import numpy as np
    import v3_setup as V
    import v3_stage3 as S
    w = V.world()
    f = w.dev_folds[0]
    ad = w.MA.FrontAdapter(w.cfg, w.crules)
    F = S.Features(ad.env, w.cfg, f, "joint:predicted", "team")
    hist = []
    for b in V.dev_bundles(f, 97, 8):
        ad.reset(b)
        F.begin()
        hist = []
        while not ad.done:
            X, _, act = F.build(ad.env.view())
            for i in range(4):
                mem = X[i, S.M0:].reshape(S.MEMORY, S.NA + 2)
                for k, (exe, eng, arr) in enumerate(reversed(hist[-S.MEMORY:])):
                    assert mem[k, :S.NA].argmax() == exe[i] and mem[k, :S.NA].sum() == 1
                    assert mem[k, S.NA] == float(i in eng) and mem[k, S.NA + 1] == float(i in arr)
                for k in range(len(hist), S.MEMORY):
                    assert not mem[k].any()
            _, _, info, _ = ad.step(act)
            F.observe(info)
            hist.append(([int(a) for a in info["executed"]],
                         {r["ag"] for r in info["streams"] if r["ag"] is not None and r["engaged"]},
                         {r["ag"] for r in info["streams"] if r["ag"] is not None}))
    print("  memory = own executed responses and own decoy-log outcomes, newest first")


@check
def test_decoder_policy_reproduces_the_teacher_through_play():
    import numpy as np
    import v3_headroom as HR
    import v3_setup as V
    import v3_stage3 as S
    w = V.world()
    f = w.dev_folds[0]
    bundles = V.dev_bundles(f, 98, 24)
    for teacher, scope, chooser in (("joint:predicted", "team", lambda X: [S.decode(x) for x in X]),
                                    ("independent:predicted", "local", lambda X: [S.own_proposal(x) for x in X])):
        rows_t, _, goals_t = HR.play(teacher, bundles, f)
        holder = {}

        def make(env, teacher=teacher, scope=scope, chooser=chooser):
            holder["p"] = S.BCPolicy(env, w.cfg, f, teacher, scope, None, chooser)
            return holder["p"]

        rows_s, _, goals_s = HR.play(make, bundles, f)
        st, ss = HR.summary_of(rows_t), HR.summary_of(rows_s)
        if scope == "team":                            # the same executed AND proposed actions
            assert ss == st and goals_s == goals_t, teacher
        else:                                          # proposals: the budget's denials are counted, outcomes equal
            keep = [k for k in st if k not in ("denial_rate",)]
            assert {k: ss[k] for k in keep} == {k: st[k] for k in keep} and goals_s == goals_t, teacher
        n = holder["p"].n
        assert n["joint_agree"] == n["ticks"], (teacher, n)
        if scope == "team":
            assert n["agent_agree"] == n["agent_ticks"], n
    print("  decoder in the policy wrapper = the teacher's summary through play (joint/team, independent/local)")


@check
def test_actor_is_the_rule_branch_until_the_extra_branch_is_trained():
    """A fresh actor (and the BC optimiser's parameters) depends on the rule inputs only: changing every other input
    changes no logit; after a BC step the extra branch's output is still exactly zero."""
    import numpy as np
    import v3_stage3 as S
    torch = S._torch()
    actor = S.make_actor(5)
    g = np.random.default_rng(1)
    X = g.normal(size=(128, S.DIM)).astype(np.float32)
    Y = g.normal(size=(128, S.DIM)).astype(np.float32)
    idx = list(S.RULE_IDX)
    Y[:, idx] = X[:, idx]
    ids = {id(p) for p in actor.bc_parameters()}
    assert ids == {id(p) for p in actor.rule.parameters()} and not ids & {id(p) for p in actor.extra.parameters()}
    opt = torch.optim.Adam(actor.bc_parameters(), lr=1e-2)
    loss = torch.nn.functional.cross_entropy(actor(torch.as_tensor(X)), torch.as_tensor(g.integers(0, 6, 128)))
    opt.zero_grad()
    loss.backward()
    opt.step()
    with torch.no_grad():
        assert torch.equal(actor(torch.as_tensor(X)), actor(torch.as_tensor(Y)))
        assert float(actor.extra_logits(torch.as_tensor(Y)).abs().max()) == 0.0
    print(f"  the BC actor reads only its {S.RULE_DIM} rule inputs; the extra branch stays exactly zero under BC")


@check
def test_actor_is_invariant_to_slot_order():
    import numpy as np
    import v3_stage3 as S
    torch = S._torch()
    actor = S.make_actor(3)
    with torch.no_grad():                              # give the extra branch (zero at the start) some weight
        for p in actor.extra.parameters():
            p.add_(0.1 * torch.randn_like(p))
    g = np.random.default_rng(0)
    X = g.normal(size=(64, S.DIM)).astype(np.float32)
    s = X[:, S.S0:S.M0].reshape(64, S.N_SLOTS, S.SLOT_DIM)
    s[..., S.S_PRESENT] = g.integers(0, 2, size=(64, S.N_SLOTS))
    X[:, S.S0:S.M0] = s.reshape(64, -1)
    Y = X.copy()
    perm = [2, 0, 1]
    Y[:, S.S0:S.M0] = s[:, perm].reshape(64, -1)
    with torch.no_grad():
        a, b = actor(torch.as_tensor(X)), actor(torch.as_tensor(Y))
    assert float((a - b).abs().max()) < 1e-5
    print("  actor output unchanged by permuting the attack slots")


@check
def test_bc_cell_is_deterministic_and_trains_on_training_runs():
    import v3_setup as V
    import v3_stage3 as S
    w = V.world()
    f = w.dev_folds[0]
    train = {r for ids in w.MF.parts(w.MF.fold_index(f))["train"].values() for r in ids}
    src = w.B.TrainBundles(f, 10, w.cfg, S._NoBank(), 0.0)
    for _ in range(40):
        b, _, _ = src.next()
        assert set(b.key["runs"]) <= train, b.key
    with tempfile.TemporaryDirectory(prefix="v3_stage3_test_") as tmp:
        r1 = S.run_cell("bc_team_joint", f, 10, Path(tmp) / "a", smoke=True)
        r2 = S.run_cell("bc_team_joint", f, 10, Path(tmp) / "b", smoke=True)
    for k in ("weights_sha256", "student", "teacher_summary", "agreement", "bundle_keys_sha256"):
        assert r1[k] == r2[k], k
    assert [x["samples"] for x in r1["training"]] == [x["samples"] for x in r2["training"]]
    print(f"  two smoke cells identical (weights {r1['weights_sha256'][:12]}); training bundles from training runs only")


def main():
    t0 = time.time()
    V, _ = _setup()
    import v3_stage3 as S
    bad = []
    for fn in TESTS:
        t = time.time()
        try:
            fn()
            print(f"PASS  {fn.__name__} ({time.time() - t:.0f}s)", flush=True)
        except BaseException:
            bad.append(fn.__name__)
            print(f"FAIL  {fn.__name__}\n{traceback.format_exc()}", flush=True)
    ok = not bad
    rec = {"passed": ok, "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "checks": len(TESTS), "failed": bad,
           "code": S.code_identity(), "seconds": time.time() - t0}
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "SELFTEST_STAGE3.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(f"SELFTEST STAGE 3 {'PASS' if ok else 'FAIL'}: {len(TESTS) - len(bad)}/{len(TESTS)} checks "
          f"({time.time() - t0:.0f}s)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
