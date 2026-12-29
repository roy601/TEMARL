# -*- coding: utf-8 -*-
"""Stage 4 checks of EEMARL v3 (CAM-LDS world, one process). Like test_stage3, the checks use test_v3's random stub
encoder weights, so they do not depend on trained files.

  python test_stage4.py              every check; writes results/SELFTEST_STAGE4.json

What is checked
  fork          a forked feature state advanced with a shadow step gives exactly the features of the real step, and
                advancing the fork leaves the original unchanged
  shadow        the shadow step (multifront's one-tick branch) with the real responses reproduces the real step
  compaction    compacting the encoder's state tree changes no feature; parallel training bundles with a tiny
                compaction threshold give exactly the rollout of a large one, and the tree is never emptied mid-episode
  reward        the cost Lagrangian changes the training reward by exactly -lam x cost + lam x C_TARGET x engaged and
                nothing else (same actions, same states)
  credit        counterfactual credit: exactly 0 team credit when the honeypot answered ordinary or when the branch
                leaves every attack alike; the team part equals an independent replay of both branches; every
                honeypot pays its own cost; the value part is asked only where the attacks differ
  critics       the local critic sees exactly the honeypot's actor features; the central one adds only the simulator's
                global state
  privileged    (0.5) the privileged block holds, for every attack, exactly the command the simulator executes next
                (techniques, zone), its target, goal flag and the commands left (independent recount); finished
                attacks are 0; the privileged arm's rollout (actor inputs, responses, rewards, credit) is
                mappo_cf's, and its critic rows are mappo_cf's with the block inserted; a local privileged critic is
                refused
  warm start    logits exactly x the scale (each pilot scale), greedy actions unchanged; scales that are not powers
                of two are refused; the start policy reproduces its Stage 3 score
  update        while the critic warms up the actor does not change; afterwards it does, and the KL anchor is 0 at
                the start
  anchor        the KL anchor coefficient falls linearly from KL_START to 0 at KL_DECAY of the budget (0.5 = 0.3: 0
                from update 44 of 340, 174,080 ticks) and stays 0; a cell's updates use exactly this schedule; 0.5's
                budget is 0.3's, the critic warm-up 10 updates and the 10 checkpoints every 34 updates
  configs       each arm's hyperparameters are the frozen tuning study's C00 / C10 (0.3; 0.5: mappo_cf_priv C10)
  selection     the selection rule (guards, ties, the start always admissible; 0.3: cap = the start's cost)
  cell          a smoke-size cell is deterministic; it trains on training runs only and selects and scores on select
                runs only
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


def _bundles(n=8, seed=97):
    import v3_setup as V
    w = V.world()
    return V.dev_bundles(w.dev_folds[0], seed, n)


@check
def test_fork_is_an_independent_copy():
    import numpy as np
    import v3_setup as V
    import v3_stage3 as S
    import v3_stage4 as S4
    w = V.world()
    ad = w.MA.FrontAdapter(w.cfg, w.crules)
    sh = w.MA.FrontAdapter(w.cfg, w.crules)
    F = S4.make_features(ad.env, w.cfg, w.dev_folds[0])
    g_ = np.random.default_rng(5)
    n = 0
    for b in _bundles():
        ad.reset(b)
        F.begin()
        while not ad.done:
            X0, _, act = F.build(ad.env.view())
            G = S4.fork(F)
            other = sh.shadow_from(ad)                  # a different joint response in the fork first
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
    print(f"  {n} ticks: fork + shadow step = real step; forks leave the original unchanged")


@check
def test_shadow_step_reproduces_the_real_step():
    import numpy as np
    import v3_setup as V
    w = V.world()
    ad = w.MA.FrontAdapter(w.cfg, w.crules)
    sh = w.MA.FrontAdapter(w.cfg, w.crules)
    g = np.random.default_rng(11)
    n = 0
    for b in _bundles():
        ad.reset(b)
        while not ad.done:
            a = [int(x) for x in g.integers(0, 6, 4)]
            s = sh.shadow_from(ad)
            r_s, d_s, i_s, _ = s.step(list(a))
            r, d, i, _ = ad.step(list(a))
            assert (r, d) == (r_s, d_s) and i == i_s
            assert w.MA.attack_state(ad.env) == w.MA.attack_state(s.env)
            if not d:
                assert np.array_equal(ad.glob, s.glob)
            n += 1
    print(f"  {n} ticks with random responses: the shadow step equals the real step (reward, record, attacks, state)")


@check
def test_compaction_changes_no_feature():
    import copy
    import numpy as np
    import v3_rules as R
    import v3_setup as V
    import v3_stage3 as S
    import v3_stage4 as S4
    w = V.world()
    f = w.dev_folds[0]
    keep = R.predictor_of(f)
    out = []
    for compacting in (False, True):
        P = S4.fresh_predictor(f)
        R.use_predictor(f, P)
        try:
            ad = w.MA.FrontAdapter(w.cfg, w.crules)
            F = S4.make_features(ad.env, w.cfg, f)
        finally:
            R.use_predictor(f, keep)
        xs = []
        for b in _bundles():
            ad.reset(b)
            F.begin()
            while not ad.done:
                if compacting:
                    S4.compact(P, [F.rule.live])
                X, _, act = F.build(ad.env.view())
                xs.append(X)
                _, _, info, _ = ad.step(act)
                F.observe(info)
        out.append((np.concatenate(xs), P.generation))
    assert np.array_equal(out[0][0], out[1][0])
    assert out[1][1] > out[0][1] + 10
    print(f"  {len(out[0][0]) // 4} ticks, {out[1][1] - out[0][1]} compactions: features identical")


def _vec(n, seed=10):
    import v3_setup as V
    import v3_stage4 as S4
    f = V.world().dev_folds[0]
    return S4.Vec(n, f, seed, S4.fresh_predictor(f))


def _gen(seed=1):
    import torch
    return torch.Generator().manual_seed(seed)


@check
def test_parallel_bundles_with_compaction_give_the_same_rollout():
    import numpy as np
    import v3_stage3 as S
    import v3_stage4 as S4
    torch = S4._torch()
    actor = S4.warm(S4.make_actor(3), 0.25)
    old = S4.COMPACT_AT
    res = []
    try:
        for at in (10 ** 9, 40):
            S4.COMPACT_AT = at
            vec = _vec(4)
            b, cf, fin = S4.collect(actor, vec, 48, True, True, 0.3, _gen(), 0.99)
            res.append((b, cf, vec.compactions, len(fin)))
    finally:
        S4.COMPACT_AT = old
    (b1, cf1, c1, f1), (b2, cf2, c2, f2) = res
    assert c1 == 0 and c2 > 0, (c1, c2)
    for k in b1:
        assert np.array_equal(b1[k], b2[k]), k
    assert cf1["at"] == cf2["at"] and cf1["gain"] == cf2["gain"] and cf1["row_at"] == cf2["row_at"]
    assert all((x is None and y is None) or np.array_equal(x, y) for x, y in zip(cf1["row"], cf2["row"]))
    print(f"  4 bundles x 48 ticks, {c2} compactions, {f1} finished bundles: rollout and branches identical")
    del torch


@check
def test_lagrangian_changes_only_the_reward():
    import numpy as np
    import v3_stage3 as S
    import v3_stage4 as S4
    actor = S4.warm(S4.make_actor(4), 0.125)
    lam = 0.7
    b0, _, _ = S4.collect(actor, _vec(3), 40, False, False, 0.0, _gen(), 0.99)
    b1, _, _ = S4.collect(actor, _vec(3), 40, False, False, lam, _gen(), 0.99)
    for k in ("x", "act", "exe", "done", "cost", "engaged", "own_cost", "critic"):
        assert np.array_equal(b0[k], b1[k]), k
    want = b0["rew"] - lam * b0["cost"] + lam * S4.C_TARGET * b0["engaged"]
    assert np.allclose(b1["rew"], want, rtol=0, atol=1e-12)
    assert np.allclose(b0["team"] - b0["cost"], b0["rew"], rtol=0, atol=1e-12)
    assert np.allclose(b0["own_cost"].sum(-1), b0["cost"], rtol=0, atol=1e-12)
    print(f"  3 bundles x 40 ticks: reward(lam) - reward(0) = -lam cost + lam C_TARGET engaged; actions and states equal")


@check
def test_counterfactual_credit():
    import numpy as np
    import v3_setup as V
    import v3_stage4 as S4
    w = V.world()
    lam = 0.4
    cases = 0
    for acts in ([2, 2, 2, 2], [5, 0, 3, 2], [3, 4, 1, 0], [0, 0, 0, 0]):
        vec = _vec(2, seed=12)
        # independent replay of tick 0 of bundle 0: real and branch responses, from two fresh copies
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
        b, cf, _ = S4.collect(_Fixed(acts), vec, 6, True, True, lam, _gen(), 0.99)
        assert np.array_equal(b["act"], np.broadcast_to(np.asarray(acts), b["act"].shape))
        got = {i: g for (t, k, i), g in zip(cf["at"], cf["gain"]) if (t, k) == (0, 0)}
        assert set(got) == set(expect), (got, expect)
        for i in expect:
            assert abs(got[i] - expect[i]) < 1e-12, (i, got[i], expect[i])
        assert all(b["act"][t, k, i] != 0 for t, k, i in cf["at"])
        assert len(cf["row_at"]) == len(cf["row"]) and len(cf["row"]) <= len(cf["at"])

        class _Zero:
            def __call__(self, x):
                import torch
                return torch.zeros(x.shape[0])

            def eval(self):
                return self

            def train(self):
                return self

        vn = w.C.M.ValueNorm()
        hp = S4.hp_of()
        c, ret, old, info = S4.advantages("cf", b, cf, _Zero(), vn, hp, lam)
        team = np.zeros_like(c, dtype=np.float64)
        for (t, k, i), g in zip(cf["at"], cf["gain"]):
            team[t, k, i] = g
        assert np.allclose(c, (team - (1 + lam) * b["own_cost"]).astype(np.float32), rtol=0, atol=1e-6)
        zero = b["act"] == 0
        assert np.all(c[zero] == 0.0), "an ordinary answer must get no credit"
        cases += 1
    print(f"  {cases} joint responses: team credit = independent replay of both branches; ordinary -> 0; own cost "
          "paid by its honeypot")


@check
def test_critic_inputs():
    import numpy as np
    import v3_setup as V
    import v3_stage3 as S
    import v3_stage4 as S4
    w = V.world()
    ad = w.MA.FrontAdapter(w.cfg, w.crules)
    F = S4.make_features(ad.env, w.cfg, w.dev_folds[0])
    b = _bundles(4)[0]
    ad.reset(b)
    F.begin()
    X, _, _ = F.build(ad.env.view())
    loc, cen = S4.critic_rows(ad, X, False), S4.critic_rows(ad, X, True)
    assert loc.shape == (4, S.DIM) and np.array_equal(loc, X.astype(np.float32))
    assert cen.shape == (4, S4.critic_width(True)) and S4.critic_width(False) == S.DIM
    assert np.array_equal(cen[:, w.AD.GLOBAL2_DIM:], X.astype(np.float32))
    assert all(np.array_equal(cen[i, :w.AD.GLOBAL2_DIM], ad.glob) for i in range(4))
    print(f"  local critic = the actor's {S.DIM} features; central = {w.AD.GLOBAL2_DIM} global + the same features")


@check
def test_privileged_block():
    import numpy as np
    import v3_setup as V
    import v3_stage3 as S
    import v3_stage4 as S4
    w = V.world()
    NT, NP, NS, G = w.AD.NT, w.AD.NP, w.AD.N_SLOTS, w.AD.GLOBAL2_DIM
    parts, D = S4._priv_layout()
    assert D == 2 * NT + 2 * NP + 5 and S4.priv_width() == NS * D
    assert S4.critic_width(True, True) == S.DIM + G + NS * D and S4.critic_width(True) == S.DIM + G
    for bad in (lambda: S4.Arm("x", "local", "cf", True), lambda: S4.critic_width(False, True)):
        try:
            bad()
        except ValueError:
            continue
        raise AssertionError("a local privileged critic was accepted")
    rng = np.random.default_rng(5)
    n = {"ticks": 0, "executed": 0, "waiting": 0, "finished": 0, "followed": 0}
    top = 0.0
    for bundle in _bundles(8, seed=41):
        ad = w.MA.FrontAdapter(w.cfg, w.crules)
        ad.reset(bundle)
        F = S4.make_features(ad.env, w.cfg, w.dev_folds[0])
        F.begin()
        env, ms = ad.env, ad.max_steps
        while not ad.done:
            P = S4.privileged_block(ad).reshape(NS, D)
            top = max(top, float(P.max()))
            assert np.isfinite(P).all() and P.min() >= 0
            X, _, _ = F.build(env.view())
            row = S4.critic_rows(ad, X, True, True)
            assert np.array_equal(row[:, :G], np.repeat(ad.glob[None].astype(np.float32), 4, 0))
            assert np.array_equal(row[:, G:G + NS * D], np.repeat(P.reshape(1, -1), 4, 0))
            assert np.array_equal(row[:, G + NS * D:], X.astype(np.float32))
            assert np.array_equal(np.delete(row, np.s_[G:G + NS * D], 1), S4.critic_rows(ad, X, True))
            sl = lambda k, name: P[k, parts[name][0]:parts[name][1]]
            before = []
            for k, s in enumerate(env.streams):
                sp, t = s.spec, s.t
                ran = s.offset <= env.T and not s.done
                before.append((ran, t, s.pending >= 0))
                if s.done:
                    assert not P[k].any(), "a finished attack must be all 0"
                    n["finished"] += 1
                    continue
                cnt = np.zeros(NT)                    # independent recount (no cache)
                for c in sp.commands[t:]:
                    for tau in c:
                        cnt[int(tau)] += 1
                assert np.allclose(sl(k, "techs_left"), cnt / ms, rtol=0, atol=1e-6)
                assert sl(k, "now")[0] == float(s.offset <= env.T)
                assert abs(sl(k, "wait")[0] - max(0, s.offset - env.T) / ms) < 1e-7
                assert abs(sl(k, "left")[0] - (sp.horizon - t) / ms) < 1e-7
                assert abs(sl(k, "goals_left")[0] - sum(bool(x) for x in sp.goal_cmd[t:]) / ms) < 1e-7
                assert sl(k, "goal")[0] == float(bool(sp.goal_cmd[t]))
                assert np.flatnonzero(sl(k, "target")).tolist() == [int(sp.target)]
                n["waiting"] += int(s.offset > env.T)
            _, _, info, _ = ad.step(rng.integers(0, 6, 4).tolist())
            F.observe(info)
            for k, s in enumerate(env.streams):       # the block named exactly what the simulator executed
                ran, t0, followed = before[k]
                if not ran:
                    assert s.t == t0
                    continue
                assert s.t == t0 + 1
                assert np.flatnonzero(sl(k, "cmd")).tolist() == sorted({int(x) for x in s.last_labels})
                assert np.flatnonzero(sl(k, "zone")).tolist() == [int(s.zone)]
                n["executed"] += 1
                n["followed"] += int(followed)
            n["ticks"] += 1
    assert n["executed"] > 0 and n["waiting"] > 0 and n["finished"] > 0, n
    print(f"  {n['ticks']} ticks of 8 bundles: the block named the executed command and zone in all "
          f"{n['executed']} commands ({n['followed']} after a lure); waiting {n['waiting']}, finished {n['finished']} "
          f"slots; widths {NS} x {D} = {NS * D} (critic {S4.critic_width(True, True)}); largest value {top:.3f}")


@check
def test_privileged_arm_changes_only_the_critic():
    import numpy as np
    import v3_setup as V
    import v3_stage4 as S4
    w = V.world()
    G, PW = w.AD.GLOBAL2_DIM, S4.priv_width()
    actor = S4.warm(S4.make_actor(6), 0.125)
    lam = 0.3
    b0, cf0, f0 = S4.collect(actor, _vec(3, seed=13), 40, True, True, lam, _gen(4), 0.99)
    b1, cf1, f1 = S4.collect(actor, _vec(3, seed=13), 40, True, True, lam, _gen(4), 0.99, privileged=True)
    for k in b0:
        if k != "critic":
            assert np.array_equal(b0[k], b1[k]), k          # actor inputs, responses, rewards, costs: mappo_cf's
    assert np.array_equal(np.delete(b1["critic"], np.s_[G:G + PW], 3), b0["critic"])
    assert np.abs(b1["critic"][..., G:G + PW]).sum() > 0
    assert cf0["at"] == cf1["at"] and cf0["gain"] == cf1["gain"] and cf0["row_at"] == cf1["row_at"]
    rows = [(x, y) for x, y in zip(cf0["row"], cf1["row"]) if x is not None]
    assert all(np.array_equal(np.delete(y, np.s_[G:G + PW]), x) for x, y in rows)
    assert len(f0) == len(f1)
    print(f"  3 bundles x 40 ticks: rollout and team credit identical; critic rows (incl. {len(rows)} branch rows) "
          f"= mappo_cf's + the {PW}-wide block")


@check
def test_warm_start_scales_logits_exactly():
    import numpy as np
    import v3_stage3 as S
    import v3_stage4 as S4
    torch = S4._torch()
    a = S4.make_actor(9)
    g = np.random.default_rng(2)
    X = torch.as_tensor(g.normal(size=(256, S.DIM)).astype(np.float32))
    with torch.no_grad():
        a.rule[-1].weight.mul_(37.0)                  # sharp logits, as a trained BC actor
        z = a(X)
        for sc in S4.WARM_SCALES:
            z2 = S4.warm(a, sc)(X)
            assert torch.equal(z2, z * sc), f"logits not exactly scaled by {sc}"
            assert torch.equal(z2.argmax(-1), z.argmax(-1))
        assert torch.equal(a(X), z), "warm() changed the original actor"
    for bad in (0.2, 0.3, -0.25, 0.0):
        try:
            S4.warm(a, bad)
        except ValueError:
            continue
        raise AssertionError(f"scale {bad} accepted")
    print(f"  logits exactly x {S4.WARM_SCALES}, greedy actions unchanged, original untouched; other scales refused")


@check
def test_critic_warmup_freezes_the_actor():
    import copy
    import numpy as np
    import v3_setup as V
    import v3_stage3 as S
    import v3_stage4 as S4
    torch = S4._torch()
    w = V.world()
    actor = S4.warm(S4.make_actor(5), 0.25)
    start = copy.deepcopy(actor)
    hp = dict(S4.hp_of(), ppo_epochs=2)
    for train_actor in (False, True):
        a = copy.deepcopy(actor)
        critic = w.C.M.Critic(S4.critic_width(True))
        oa = torch.optim.Adam(a.parameters(), lr=hp["lr"], eps=1e-5)
        oc = torch.optim.Adam(critic.parameters(), lr=hp["lr"], eps=1e-5)
        vn = w.C.M.ValueNorm()
        b, cf, _ = S4.collect(a, _vec(2), 16, True, True, 0.0, _gen(), 0.99)
        adv, ret, old, _ = S4.advantages("cf", b, cf, critic, vn, hp, 0.0)
        before = S.weights_sha(a)
        d = S4.ppo_update(a, start, critic, oa, oc, vn, b, adv, ret, old, hp, 1.0, train_actor, _gen(3))
        changed = S.weights_sha(a) != before
        assert changed == train_actor, (train_actor, changed)
        assert abs(d["kl_start"]) < 1e-6 or train_actor, d["kl_start"]
    print("  actor unchanged while the critic warms up; changed after; KL to the start 0 before any actor step")


@check
def test_kl_anchor_schedule():
    import v3_stage4 as S4
    B, hp = S4.BUDGET, S4.hp_of()
    per = hp["n_envs"] * hp["rollout_len"]
    n_upd = B // per
    assert n_upd == 340 and n_upd * per == B and B == 1_392_640           # 0.5: 0.3's 340 updates
    assert S4.kl_coef_at(0, B) == S4.KL_START
    assert abs(S4.kl_coef_at(S4.KL_DECAY * B / 2, B) - S4.KL_START / 2) < 1e-12
    assert S4.kl_coef_at(S4.KL_DECAY * B, B) == 0.0 and S4.kl_coef_at(B, B) == 0.0
    coefs = [S4.kl_coef_at((u - 1) * per, B) for u in range(1, n_upd + 1)]
    assert all(a >= b for a, b in zip(coefs, coefs[1:])), "not falling"
    first_zero = next(u for u, c in zip(range(1, n_upd + 1), coefs) if c == 0.0)
    assert all(c == 0.0 for c in coefs[first_zero - 1:])
    assert (S4.KL_DECAY, first_zero) == (0.125, 44), (S4.KL_DECAY, first_zero)   # 0.2-0.4: also 44
    # 0.3's schedule exactly: the anchor ends after 174,080 ticks
    assert S4.KL_DECAY * B == 174_080
    assert coefs == [S4.KL_START * max(0.0, 1.0 - (u - 1) * per / (0.125 * 1_392_640)) for u in range(1, 341)]
    assert S4.CRITIC_WARMUP == 10 and hp["n_evals"] == 10
    assert S4.eval_updates(n_upd, hp["n_evals"]) == list(range(34, 341, 34))
    print(f"  budget {B:,} ticks = {n_upd} updates (0.3's); KL anchor {S4.KL_START} -> 0 at {S4.KL_DECAY} of the "
          f"budget: 0 from update {first_zero}; critic warm-up {S4.CRITIC_WARMUP}; checkpoints every "
          f"{n_upd // hp['n_evals']} updates")


@check
def test_tuned_configurations():
    import json
    import v3_stage4 as S4
    cfg = json.loads((HERE.parent / "EEMARL v2 pilot (exploratory)" / "tuning_study" / "configs.json")
                     .read_text(encoding="utf-8"))["configs"]
    for k in ("C00", "C10"):
        assert cfg[k] == S4.CONFIGS[k], (k, cfg[k], S4.CONFIGS[k])
    for arm, c in S4.ARM_CONFIG.items():
        hp = S4.hp_of(arm=arm)
        assert all(hp[k] == v for k, v in cfg[c].items()), arm
    assert S4.ARM_CONFIG == {"mappo_cf": "C10", "ippo": "C00", "ippo_cf": "C10", "mappo_cf_priv": "C10"}
    assert S4.hp_of() == S4.hp_of(arm="ippo") and S4.hp_of(arm="mappo_cf_priv") == S4.hp_of(arm="mappo_cf")
    assert S4.PILOT_ARMS == ("mappo_cf_priv",)
    p, m = S4.ARMS["mappo_cf_priv"], S4.ARMS["mappo_cf"]
    assert (p.critic, p.credit, p.privileged) == (m.critic, m.credit, True) and not m.privileged
    print("  configurations = the frozen tuning study's C00 / C10; mappo_cf C10, ippo C00, ippo_cf C10, "
          "mappo_cf_priv C10 (= mappo_cf + the privileged block)")


@check
def test_selection_rule():
    import v3_stage4 as S4
    G, C = S4.P1_GUARD, S4.C_TARGET
    c = lambda e, p, k, u: {"update": u, "E1": e, "P1": p, "cost_per_engaged": k}
    curve = [c(10.0, 0.30, 0.60, 0), c(11.0, 0.30 - G - 1e-9, 0.60, 1), c(10.5, 0.29, C + 1e-9, 2),
             c(10.4, 0.29, 0.62, 3), c(10.4, 0.31, 0.62, 4), c(10.4, 0.31, 0.62, 5)]
    k, ok = S4.choose(curve)
    assert ok == [True, False, False, True, True, True] and k == 4, (k, ok)
    k, ok = S4.choose([c(10.0, 0.3, 0.9, 0), c(10.2, 0.3, 0.85, 1), c(10.3, 0.3, 0.95, 2)])
    assert k == 1 and ok == [True, True, False], (k, ok)       # start above C_TARGET: its own cost is the cap
    k, _ = S4.choose([c(10.0, 0.3, 0.6, 0), c(9.0, 0.4, 0.5, 1)])
    assert k == 0
    # 0.3: c_target = the start's cost, so the cap is the start's cost
    st = c(10.0, 0.30, 0.70, 0)
    k, ok = S4.choose([st, c(10.5, 0.30, 0.70 + 1e-9, 1), c(10.4, 0.30, 0.69, 2)], S4.c_target_of(st))
    assert ok == [True, False, True] and k == 2, (k, ok)
    for bad in (None, 0.0, float("nan")):
        try:
            S4.c_target_of(c(10.0, 0.3, bad, 0))
        except RuntimeError:
            continue
        raise AssertionError(f"c_target_of accepted {bad}")
    print("  P1 and cost guards, E1 then P1, earliest of ties, the start always admissible")


@check
def test_cell_is_deterministic_and_uses_development_runs_only():
    import v3_setup as V
    import v3_stage3 as S
    import v3_stage4 as S4
    w = V.world()
    f = w.dev_folds[0]
    train = {r for ids in w.MF.parts(w.MF.fold_index(f))["train"].values() for r in ids}
    with tempfile.TemporaryDirectory(prefix="v3_stage4_test_") as tmp:
        tmp = Path(tmp)
        S4.SB().run_cell(f, 10, tmp / "start" / f / "s10", smoke=True)
        r1 = S4.train_cell("mappo_cf", 0.25, f, 10, tmp / "a", smoke=True, start_root=tmp / "start")
        r2 = S4.train_cell("mappo_cf", 0.25, f, 10, tmp / "b", smoke=True, start_root=tmp / "start")
        r3 = S4.train_cell("ippo", 0.125, f, 10, tmp / "c", smoke=True, start_root=tmp / "start")
        r4 = S4.train_cell("mappo_cf_priv", 0.25, f, 10, tmp / "d", smoke=True, start_root=tmp / "start")
    for k in ("weights_sha256", "score", "curve", "chosen_update", "final_lambda", "bundles", "training_runs"):
        assert r1[k] == r2[k], k
    strip = lambda d: [{k: v for k, v in x.items() if not k.startswith("seconds")} for x in d]
    assert strip(r1["diagnostics"]) == strip(r2["diagnostics"])
    assert not r1["problems"] and not r3["problems"] and not r4["problems"], (r1["problems"], r3["problems"],
                                                                              r4["problems"])
    assert r1["score"]["start"] == r3["score"]["start"] == r4["score"]["start"]
    assert r4["values"]["critic_width"] == S4.critic_width(True, True) != r1["values"]["critic_width"]
    assert r4["arm_spec"]["privileged"] is True and r1["arm_spec"]["privileged"] is False
    assert r4["bundles"] == r1["bundles"]
    assert set(r1["training_runs"]) <= train and r1["training_runs"]
    for name in ("select", "score"):
        n = r1["bundles"][name]
        assert n == (S4.SMOKE["select_bundles"] if name == "select" else S4.SMOKE["score_bundles"])
    for b in V.dev_bundles(f, 10, 8) + V.dev_bundles(f, 10 + V.SCORE_OFFSET, 8):
        assert b.key["split"] == "select"
    assert r1["diagnostics"][0]["actor_trained"] is False and r1["diagnostics"][-1]["actor_trained"] is True
    per = S4.SMOKE["hp"]["n_envs"] * S4.SMOKE["hp"]["rollout_len"]
    assert [d["kl_coef"] for d in r1["diagnostics"]] == [S4.kl_coef_at(d["ticks"] - per, S4.SMOKE["budget"])
                                                         for d in r1["diagnostics"]]
    assert r1["values"]["kl_decay"] == S4.KL_DECAY
    assert r1["values"]["c_target"] == S4.c_target_of(r1["curve"][0]) == r3["values"]["c_target"]
    assert r1["values"]["config"] == "C10" and r3["values"]["config"] == "C00"
    assert r1["values"]["hp"]["lr"] == 1e-3 and r3["values"]["hp"]["lr"] == 5e-4
    print(f"  two smoke cells identical (weights {r1['weights_sha256'][:12]}); start = its Stage 3 score; training "
          "runs only for training; select runs for selection and scoring")


def main():
    t0 = time.time()
    _setup()
    import v3_stage4 as S4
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
           "code": S4.code_identity(), "seconds": time.time() - t0}
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "SELFTEST_STAGE4.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(f"SELFTEST STAGE 4 {'PASS' if ok else 'FAIL'}: {len(TESTS) - len(bad)}/{len(TESTS)} checks "
          f"({time.time() - t0:.0f}s)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
