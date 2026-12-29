# -*- coding: utf-8 -*-
"""Stage 4C checks of EEMARL v3 (CAM-LDS world, one process). Like test_stage4, the checks use test_v3's random stub
encoder weights, so they do not depend on trained files.

  python test_stage4c.py             every check; writes results/SELFTEST_STAGE4C.json

What is checked
  own zone      the actor's features hide every other zone (their blocks hold only the zone's identity, no attack of
                another view, the honeypot's own decoy log), on the same states where the team features show them
  fork          a forked own-zone feature state advanced with a shadow step gives exactly the real step's features,
                and advancing the fork leaves the original unchanged (the counterfactual branch)
  arms          four arms (central / local critic x GAE / counterfactual credit), configurations C00 (GAE) and C10
                (counterfactual), critic widths (central = global state + the actor's features; local = the actor's)
  critic only   mappo and ippo (and mappo_cf and ippo_cf) collect the same rollout: actor inputs, responses, rewards,
                costs and counterfactual gains equal; only the critic rows differ, the central row = global state + the
                local row
  credit        counterfactual team credit with own-zone actors = an independent replay of both branches; an ordinary
                answer gets 0; every honeypot pays its own cost
  start         the start loader refuses another arm, teacher or weights; the start gate (Stage 3's tolerance) and the
                regression against another computer's rule score catch a changed cell
  cell          a smoke cell is deterministic, trains on training runs only, starts from the Stage 3 score, records
                the own-zone scope and its configuration; a full start is refused for a smoke cell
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


def _bundles(n=8, seed=97):
    import v3_setup as V
    w = V.world()
    return V.dev_bundles(w.dev_folds[0], seed, n)


def _vec(n, seed=10):
    import v3_setup as V
    import v3_stage4 as S4
    import v3_stage4c as C
    f = V.world().dev_folds[0]
    return C.Vec(n, f, seed, S4.fresh_predictor(f))


def _gen(seed=1):
    import torch
    return torch.Generator().manual_seed(seed)


class _Fixed:
    """A stub actor: the same large logit for one response per honeypot (deterministic sampling)."""

    def __init__(self, acts):
        self.acts = list(acts)

    def eval(self):
        return self

    def __call__(self, x):
        import torch
        n = x.shape[0]
        out = torch.zeros((n, 6))
        for r in range(n):
            out[r, self.acts[r % 4]] = 60.0
        return out


@check
def test_actor_features_hide_other_zones():
    import numpy as np
    import v3_setup as V
    import v3_stage3 as S
    import v3_stage4 as S4
    import v3_stage4c as C
    w = V.world()
    ad = w.MA.FrontAdapter(w.cfg, w.crules)
    f = w.dev_folds[0]
    loc, team = C.make_features(ad.env, w.cfg, f), S4.make_features(ad.env, w.cfg, f)
    assert loc.scope == "local" and loc.burn_scope == "own" and team.scope == "team"
    g_ = np.random.default_rng(3)
    ticks = shown = 0
    for b in _bundles():
        ad.reset(b)
        loc.begin()
        team.begin()
        while not ad.done:
            v = ad.env.view()
            X, _, _ = loc.build(v)
            Xt, _, _ = team.build(v)
            T = int(v["tick"])
            for i in range(S.N_AG):
                for r in range(S.N_AG):
                    j = (r + T) % S.N_AG
                    if j == i:
                        continue
                    o = S.Z0 + r * S.Z_DIM
                    want = np.zeros(S.Z_DIM)
                    want[S.Z_ZONE + j] = 1.0
                    assert np.array_equal(X[i, o:o + S.Z_DIM], want), "another zone's block shows more than its name"
                    shown += int(np.abs(Xt[i, o:o + S.Z_DIM] - want).sum() > 0)
                for q in range(S.N_SLOTS):
                    o = S.S0 + q * S.SLOT_DIM
                    if X[i, o + S.S_PRESENT] > 0:
                        assert X[i, o + S.S_OTHER] == 0.0, "an attack of another honeypot's view"
            acts = [int(a) for a in g_.integers(0, 6, 4)]
            _, _, info, _ = ad.step(acts)
            loc.observe(info)
            team.observe(info)
            ticks += 1
    assert shown > 0, "the team features never showed another zone: the check would be empty"
    print(f"  {ticks} ticks: other zones hidden from every own-zone actor ({shown} blocks the team console shows)")


@check
def test_fork_of_own_zone_features():
    import numpy as np
    import v3_setup as V
    import v3_stage4 as S4
    import v3_stage4c as C
    w = V.world()
    ad = w.MA.FrontAdapter(w.cfg, w.crules)
    sh = w.MA.FrontAdapter(w.cfg, w.crules)
    F = C.make_features(ad.env, w.cfg, w.dev_folds[0])
    g_ = np.random.default_rng(5)
    n = 0
    for b in _bundles():
        ad.reset(b)
        F.begin()
        while not ad.done:
            X0, _, act = F.build(ad.env.view())
            G = S4.fork(F)
            other = sh.shadow_from(ad)
            alt = [int(a) for a in g_.integers(0, 6, 4)]
            _, d_alt, info_alt, _ = other.step(alt)
            G.observe(info_alt)
            if not d_alt:
                G.build(other.env.view())
            X1, _, _ = F.build(ad.env.view())
            assert np.array_equal(X0, X1), "advancing a fork changed the original"
            G = S4.fork(F)
            same = sh.shadow_from(ad)
            _, d_sh, info_sh, _ = same.step(list(act))
            G.observe(info_sh)
            _, d, info, _ = ad.step(act)
            F.observe(info)
            assert d == d_sh
            if not d:
                Xr, _, ar = F.build(ad.env.view())
                Xs, _, as_ = G.build(same.env.view())
                assert np.array_equal(Xr, Xs) and np.array_equal(ar, as_), "fork + shadow differ from the real step"
            n += 1
    print(f"  {n} ticks: fork + shadow step = real step with own-zone features; forks leave the original unchanged")


@check
def test_arms_configurations_and_critic_widths():
    import v3_setup as V
    import v3_stage3 as S
    import v3_stage4 as S4
    import v3_stage4c as C
    w = V.world()
    assert {k: (a.critic, a.credit, a.privileged) for k, a in C.ARMS.items()} == {
        "mappo": ("central", "gae", False), "ippo": ("local", "gae", False),
        "mappo_cf": ("central", "cf", False), "ippo_cf": ("local", "cf", False)}
    for k, a in C.ARMS.items():
        assert C.ARM_CONFIG[k] == ("C10" if a.credit == "cf" else "C00")
        hp = C.hp_of(False, k)
        assert all(hp[x] == v for x, v in S4.CONFIGS[C.ARM_CONFIG[k]].items())
        assert hp == S4.hp_of(False, "mappo_cf" if a.credit == "cf" else "ippo")      # Stage 4's values exactly
        sm = C.hp_of(True, k)
        assert all(sm[x] == v for x, v in S4.SMOKE["hp"].items())
    for a_, b_ in C.QUESTIONS:
        assert C.ARM_CONFIG[a_] == C.ARM_CONFIG[b_] and C.ARMS[a_].credit == C.ARMS[b_].credit
        assert C.ARMS[a_].central and not C.ARMS[b_].central
    assert S4.critic_width(True) == w.AD.GLOBAL2_DIM + S.DIM and S4.critic_width(False) == S.DIM
    assert C.SCALE == 0.125 and C.SEEDS == (10, 11, 12, 13, 14) and S4.BUDGET == 1_392_640
    assert C.code_identity() != S4.code_identity()
    print("  4 arms; GAE C00, counterfactual C10 (= Stage 4's values); central-critic pairs share their values; "
          f"critic widths {S4.critic_width(True)} / {S4.critic_width(False)}")


@check
def test_the_critic_does_not_change_the_rollout():
    import numpy as np
    import v3_setup as V
    import v3_stage4 as S4
    import v3_stage4c as C
    w = V.world()
    G = w.AD.GLOBAL2_DIM
    actor = S4.warm(C.S3.make_actor(6), 0.125)
    for need_cf in (False, True):
        b0, cf0, f0 = S4.collect(actor, _vec(3, seed=13), 40, True, need_cf, 0.3, _gen(4), 0.99)
        b1, cf1, f1 = S4.collect(actor, _vec(3, seed=13), 40, False, need_cf, 0.3, _gen(4), 0.99)
        for k in b0:
            if k != "critic":
                assert np.array_equal(b0[k], b1[k]), k
        assert np.array_equal(b0["critic"][..., G:], b1["critic"])
        assert cf0["at"] == cf1["at"] and cf0["gain"] == cf1["gain"] and cf0["row_at"] == cf1["row_at"]
        assert all((x is None and y is None) or np.array_equal(x[G:], y) for x, y in zip(cf0["row"], cf1["row"]))
        assert bool(cf0["at"]) == need_cf and len(f0) == len(f1)
    print("  3 bundles x 40 ticks, GAE and counterfactual: same rollout and gains; central row = global + local row")


@check
def test_counterfactual_credit_with_own_zone_actors():
    import numpy as np
    import v3_setup as V
    import v3_stage4 as S4
    w = V.world()
    lam = 0.4
    cases = 0
    for acts in ([2, 2, 2, 2], [5, 0, 3, 2], [3, 4, 1, 0], [0, 0, 0, 0]):
        vec = _vec(2, seed=12)
        ad = vec.envs[0]
        expect = {}
        r_real, _, i_real, _ = w.MA.FrontAdapter(w.cfg, w.crules).shadow_from(ad).step(list(acts))
        t_real = r_real + i_real["cost"] + lam * S4.C_TARGET * S4.engaged_of(i_real)
        for i in range(4):
            if acts[i] == 0:
                continue
            alt = list(acts)
            alt[i] = 0
            r_cf, _, i_cf, _ = w.MA.FrontAdapter(w.cfg, w.crules).shadow_from(ad).step(alt)
            expect[i] = t_real - (r_cf + i_cf["cost"] + lam * S4.C_TARGET * S4.engaged_of(i_cf))
        b, cf, _ = S4.collect(_Fixed(acts), vec, 6, False, True, lam, _gen(), 0.99)
        got = {i: g for (t, k, i), g in zip(cf["at"], cf["gain"]) if (t, k) == (0, 0)}
        assert set(got) == set(expect), (got, expect)
        for i in expect:
            assert abs(got[i] - expect[i]) < 1e-12, (i, got[i], expect[i])

        class _Zero:
            def __call__(self, x):
                import torch
                return torch.zeros(x.shape[0])

            def eval(self):
                return self

            def train(self):
                return self

        c, _, _, _ = S4.advantages("cf", b, cf, _Zero(), w.C.M.ValueNorm(), S4.hp_of(), lam)
        team = np.zeros_like(c, dtype=np.float64)
        for (t, k, i), g in zip(cf["at"], cf["gain"]):
            team[t, k, i] = g
        assert np.allclose(c, (team - (1 + lam) * b["own_cost"]).astype(np.float32), rtol=0, atol=1e-6)
        assert np.all(c[b["act"] == 0] == 0.0)
        cases += 1
    print(f"  {cases} joint responses: team credit = independent replay of both branches; ordinary -> 0")


@check
def test_start_loader_and_gate():
    import v3_setup as V
    import v3_stage3 as S
    import v3_stage4c as C
    torch = S._torch()
    f = V.world().dev_folds[0]
    with tempfile.TemporaryDirectory(prefix="v3_stage4c_test_") as tmp:
        tmp = Path(tmp)
        d = S.cell_dir(tmp, C.START_ARM, f, 10)
        r = S.run_cell(C.START_ARM, f, 10, d, smoke=True)
        actor, res, _ = C.load_start(f, 10, tmp)
        assert S.weights_sha(actor) == r["weights_sha256"]
        p = d / "result.json"
        good = p.read_text(encoding="utf-8")
        for key, bad in (("teacher", "joint:predicted"), ("arm", "bc_team_joint"), ("weights_sha256", "0" * 64),
                         ("code", "x")):
            q = json.loads(good)
            q[key] = bad
            p.write_text(json.dumps(q), encoding="utf-8")
            try:
                C.load_start(f, 10, tmp)
            except RuntimeError:
                continue
            finally:
                p.write_text(good, encoding="utf-8")
            raise AssertionError(f"a start with another {key} was accepted")
        # the gate: the student exactly the rule passes; 3% worse on E1 fails; a rule score unlike the reference fails
        q = json.loads(good)
        q["student"] = q["teacher_summary"]
        p.write_text(json.dumps(q), encoding="utf-8")
        g = C.start_gate(tmp, (f,), (10,))
        assert g["passed"] and g["exact"] == 1 and g["within"] == 1, g
        worse = json.loads(json.dumps(q))
        worse["student"]["E1"]["value"] *= 0.97
        p.write_text(json.dumps(worse), encoding="utf-8")
        assert not C.start_gate(tmp, (f,), (10,))["passed"]
        p.write_text(json.dumps(q), encoding="utf-8")
        ref = tmp / "ref"
        rd = S.cell_dir(ref, C.START_ARM, f, 10)
        rd.mkdir(parents=True)
        other = json.loads(json.dumps(q))
        other["teacher_summary"]["E1"]["value"] += 0.01
        (rd / "result.json").write_text(json.dumps(other), encoding="utf-8")
        g = C.start_gate(tmp, (f,), (10,), ref)
        assert not g["passed"] and g["reference_cells"] == 1 and g["rule_equal_reference"] == 0
        assert not C.start_gate(tmp, (f,), (10, 11))["passed"]          # a missing start
    del torch
    print("  another arm / teacher / weights / code refused; gate: exact passes, -3% E1 fails, a rule score unlike "
          "the other computer's fails, a missing start fails")


@check
def test_cell_is_deterministic_and_records_its_design():
    import v3_setup as V
    import v3_stage3 as S
    import v3_stage4 as S4
    import v3_stage4c as C
    w = V.world()
    f = w.dev_folds[0]
    train = {r for ids in w.MF.parts(w.MF.fold_index(f))["train"].values() for r in ids}
    with tempfile.TemporaryDirectory(prefix="v3_stage4c_test_") as tmp:
        tmp = Path(tmp)
        S.run_cell(C.START_ARM, f, 10, S.cell_dir(tmp / "start", C.START_ARM, f, 10), smoke=True)
        r1 = C.train_cell("mappo", f, 10, tmp / "a", smoke=True, root_starts=tmp / "start")
        r2 = C.train_cell("mappo", f, 10, tmp / "b", smoke=True, root_starts=tmp / "start")
        rs = {a: C.train_cell(a, f, 10, tmp / a, smoke=True, root_starts=tmp / "start")
              for a in ("ippo", "mappo_cf", "ippo_cf")}
        p = S.cell_dir(tmp / "start", C.START_ARM, f, 10) / "result.json"
        q = json.loads(p.read_text(encoding="utf-8"))
        q["smoke"] = False
        p.write_text(json.dumps(q), encoding="utf-8")
        try:
            C.train_cell("ippo", f, 10, tmp / "x", smoke=True, root_starts=tmp / "start")
            raise AssertionError("a full start was accepted for a smoke cell")
        except RuntimeError:
            pass
    for k in ("weights_sha256", "score", "curve", "chosen_update", "final_lambda", "bundles", "training_runs"):
        assert r1[k] == r2[k], k
    strip = lambda d: [{k: v for k, v in x.items() if not k.startswith("seconds")} for x in d]
    assert strip(r1["diagnostics"]) == strip(r2["diagnostics"])
    allr = [r1] + list(rs.values())
    assert all(not r["problems"] for r in allr), [r["problems"] for r in allr]
    assert all(r["score"]["start"] == r1["score"]["start"] and r["bundles"] == r1["bundles"] for r in allr)
    for r in allr:
        a = C.ARMS[r["arm"]]
        assert r["values"]["scope"] == "local" and r["values"]["teacher"] == C.TEACHER
        assert r["values"]["config"] == C.ARM_CONFIG[r["arm"]]
        assert r["values"]["critic_width"] == S4.critic_width(a.central)
        assert r["version"] == C.VERSION and r["code"] == C.code_identity()
        assert set(r["training_runs"]) <= train and r["training_runs"]
        assert all(d["decisions"] == S4.SMOKE["hp"]["n_envs"] * S4.SMOKE["hp"]["rollout_len"] * 4
                   for d in r["diagnostics"])
        assert all((d["branches"] > 0) == (a.credit == "cf") for d in r["diagnostics"])
    print(f"  two smoke cells identical (weights {r1['weights_sha256'][:12]}); 4 arms from the same start and "
          "bundles; training runs only; a full start refused for a smoke cell")


def main():
    t0 = time.time()
    _setup()
    import v3_stage4c as C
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
           "code": C.code_identity(), "seconds": time.time() - t0}
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "SELFTEST_STAGE4C.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(f"SELFTEST STAGE 4C {'PASS' if ok else 'FAIL'}: {len(TESTS) - len(bad)}/{len(TESTS)} checks "
          f"({time.time() - t0:.0f}s)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
