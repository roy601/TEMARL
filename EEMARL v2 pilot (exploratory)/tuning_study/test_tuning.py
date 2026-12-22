# -*- coding: utf-8 -*-
"""Engineering checks of the tuning study (PROTOCOL.md section 10, checks 1-9) and checks of the tuning rules. Each
compares the code with the unchanged multifront code, the frozen encoder or a hand-made case.
Run all: `python tune.py selftest` (or one: `python test_tuning.py test_strict_input_allow_list`)."""
from __future__ import annotations

import ts_common as P  # noqa: E402  first: sys.path

import copy  # noqa: E402
import shutil  # noqa: E402
import sys  # noqa: E402
from types import SimpleNamespace  # noqa: E402

import numpy as np  # noqa: E402
import torch  # noqa: E402

import mf_adapter as D  # noqa: E402
import mf_bundles as B  # noqa: E402
import mf_cell as MC  # noqa: E402
import mf_evaluate as MEV  # noqa: E402
import mf_folds as MF  # noqa: E402
import mf_rollout as MR  # noqa: E402
import mf_train as MT  # noqa: E402
import test_multifront as TM  # noqa: E402
import ts_cell as CL  # noqa: E402
import ts_evaluate as EV  # noqa: E402
import ts_model as TMD  # noqa: E402
import ts_rollout as R  # noqa: E402
import ts_strict as ST  # noqa: E402
import ts_train as TT  # noqa: E402
import ts_tune as TU  # noqa: E402
from eemarl.fusion.reliability import RecentError  # noqa: E402
from ts_common import A, AD, E, H_DIM, M, N_SLOTS, NA, S, WORLD, cells, paths  # noqa: E402

CFG, _ = cells.config()
TINY = dict(MT.HP, n_envs=6, rollout_len=16, ppo_epochs=2, n_evals=2)
TMP = TM.SMOKE / "tuning_tests"
W = cells.data.W


def tmp(name):
    p = TMP / name
    shutil.rmtree(p, ignore_errors=True)
    return p


def same_state(x, y):
    return set(x) == set(y) and all(torch.equal(x[k], y[k]) for k in x)


def tiny_hp(config):
    return dict(TT.hp_of(config), n_envs=6, rollout_len=16, ppo_epochs=2, n_evals=2)


def noisy_actor(model, seed=0):
    """An actor whose responses really differ (the frozen head starts almost uniform)."""
    actor, critic, *_ = TT.build(TT.ARMS["MAPPO_CF_silent"], model, seed, "cpu", TT.hp_of("C00"))
    g = torch.Generator().manual_seed(9)
    with torch.no_grad():
        p = actor.head.inner[-1].weight
        p.add_(0.5 * torch.randn(p.shape, generator=g))
    return actor


def played(n_ticks=14, seed=0, strict=True, n_bundles=4, start=0):
    """Adapters after random play (denials, redirects and exposures happen), one per training bundle."""
    model, _ = TM.smoke_encoder()
    bank = M.HistoryBank(model, W, "cpu")
    rf = RecentError.from_actor(noisy_actor(model))
    own = ST.OwnHistory(model, W, rf, "cpu")
    src = B.TrainBundles("MF1", seed, CFG, bank, 0.0)
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(start):
        src.next()
    for _ in range(n_bundles):
        e = ST.StrictFrontAdapter(CFG, WORLD, rf, own=own, strict=strict).reset(*src.next())
        for _ in range(n_ticks):
            if e.done:
                break
            e.step(rng.integers(0, NA, A))
        out.append(e)
    return out, model, bank, own, rf


def copy_of(e):
    c = copy.deepcopy(e)
    c.own = e.own                                    # the encoder is not copied (OwnHistory drops it)
    return c


def honeypot_view(e, i):
    return [np.array(x[i]) for x in e.actor_arrays()] + [e.critic_input(False)[i].copy()]


def same_view(x, y):
    return all(np.array_equal(a, b) for a, b in zip(x, y))


def zone_of(i):
    return E.AGENT_ZONE[i]


# ── check 1: strict input ────────────────────────────────────────────────────────────────────────────────
def test_strict_input_allow_list():
    envs, *_ = played(n_ticks=22, n_bundles=6)
    rng = np.random.default_rng(1)
    tested = moved = 0
    for e in envs:
        if e.done:
            continue
        L = e.s_local
        assert (L[:, list(ST.ZEROED)] == 0).all()
        assert (L[:, AD.L_MYACT:AD.L_MYACT + NA].argmax(1) == e.chosen).all()
        assert np.array_equal(L[:, list(ST.KEPT)][:, :AD.L_MYACT], e.local[:, :AD.L_MYACT])   # id, sighted, techniques
        for i in range(A):
            base = honeypot_view(e, i)
            others = [j for j in range(A) if j != i]
            c = copy_of(e)                           # other honeypots' requests and executed responses
            c.chosen[others] = rng.integers(0, NA, len(others))
            c.last_exec[others] = rng.integers(0, NA, len(others))
            c.granted[others], c.denied[others] = rng.integers(0, 2, len(others)), rng.integers(0, 2, len(others))
            c._build()
            assert same_view(base, honeypot_view(c, i)), ("other honeypots", i)
            c = copy_of(e)                           # my executed response after the team's limit, the team load
            c.last_exec[i] = (int(c.last_exec[i]) + 1) % NA
            c.granted[i], c.denied[i] = 1.0 - c.granted[i], 1.0 - c.denied[i]
            c.n_high = int(rng.integers(0, A + 1))
            c._build()
            assert same_view(base, honeypot_view(c, i)), ("own execution / load", i)
            c = copy_of(e)                           # redirects, compromise flags
            for s in c.env.streams:
                s.pending = int(rng.integers(-1, AD.NP))
            c.compromised[:] = rng.integers(0, 2, AD.NP)
            c._build()
            assert same_view(base, honeypot_view(c, i)), ("redirects / compromise", i)
            if all(s.offset <= e.env.T for s in e.env.streams):      # the tick (same attacks active)
                c = copy_of(e)
                c.env.T += 3
                c._build()
                assert same_view(base, honeypot_view(c, i)), ("tick", i)
            for k, s in enumerate(e.env.streams):    # attackers in other zones: move them, change their commands
                if s.zone == zone_of(i):
                    continue
                c = copy_of(e)
                q = c.env.streams[k]
                q.zone = int(rng.choice([z for z in range(AD.NP) if z != zone_of(i)]))
                q.last_labels = tuple(int(x) for x in rng.choice(AD.NT, 3, replace=False))
                q.burned, q.progress, q.done = True, q.progress + 1, not q.done
                c._build()
                assert same_view(base, honeypot_view(c, i)), ("attacker in another zone", i, k)
                moved += 1
                if not s.done and s.offset <= e.env.T:        # positive control: the same attacker in MY zone is seen
                    c = copy_of(e)
                    c.env.streams[k].zone = zone_of(i)
                    c._build()
                    assert not same_view(base, honeypot_view(c, i))
            tested += 1
    assert tested >= 8 and moved >= 8, (tested, moved)


# ── check 2: own-window history and its reliability factor ───────────────────────────────────────────────
def test_own_window_equals_the_encoder_on_seen_commands():
    model, _ = TM.smoke_encoder()
    bank = M.HistoryBank(model, W, "cpu")
    rf = RecentError.from_actor(noisy_actor(model))
    own = ST.OwnHistory(model, W, rf, "cpu")
    src = B.TrainBundles("MF4", 3, CFG, bank, 0.0)
    rng = np.random.default_rng(3)
    longest = checked = 0
    for n_b in range(6):
        e = ST.StrictFrontAdapter(CFG, WORLD, rf, own=own, strict=True).reset(*src.next())
        slot = {s.spec.run_id: k for k, s in enumerate(e.env.streams)}
        ref = [[[] for _ in range(N_SLOTS)] for _ in range(A)]
        while not e.done:
            acts = rng.integers(0, NA, A) if n_b % 2 else np.roll([3, 5, 4, 2], n_b)   # random, or lures + partners
            _, done, info, _ = e.step(acts)
            for rec in info["streams"]:              # who saw which command, from the simulator's own record
                if rec["ag"] is not None:
                    ref[rec["ag"]][slot[rec["s"]]].append(rec["t"])
            if done:
                break
            assert e._seen == ref
            for i in range(A):
                for k in range(N_SLOTS):
                    seen = ref[i][k]
                    if not seen:
                        assert not e.s_h[i, k].any()
                        continue
                    sp = e.env.streams[k].spec
                    cmds = tuple(sp.commands[t] for t in seen)
                    fake = SimpleNamespace(run_id=f"own {sp.run_id} {tuple(seen)}", commands=cmds,
                                           horizon=len(cmds))        # the bank caches by run id
                    table = bank.table(fake)              # v.1's frozen bank on exactly the commands i saw
                    assert np.allclose(e.s_h[i, k], table[len(cmds)], rtol=1e-5, atol=1e-6), (i, k, len(cmds))
                    col = rf.column(table, cmds, len(cmds))
                    assert abs(float(e.s_recent[i, k]) - float(col[len(cmds)])) <= 1e-6
                    longest, checked = max(longest, len(seen)), checked + 1
    assert longest > W and checked > 200, (longest, checked)       # windows longer than 16 were cut correctly
    actor = noisy_actor(model)
    r, _ = actor.slot_reliability(torch.zeros(2, N_SLOTS, H_DIM), torch.full((2, N_SLOTS), 0.7))
    assert not r.any()                                              # zero h -> reliability zero (v.1's rule)


# ── check 3: pooling ─────────────────────────────────────────────────────────────────────────────────────
def test_pooling_ignores_attackers_outside_my_zone():
    envs, model, *_ = played(n_ticks=10, n_bundles=6, start=3)
    actor = noisy_actor(model)
    g = torch.Generator().manual_seed(4)
    hits = positive = 0
    for e in envs:
        if e.done:
            continue
        x = list(EV.actor_tensors([e], "cpu"))
        assert torch.equal(x[2], x[3])                               # pooling mask = own sighted flags
        with torch.no_grad():
            base = actor.encode(*x)[0]
        for i in range(A):
            out = (x[2][i] == 0).nonzero().reshape(-1)
            if not len(out):
                continue
            y = [v.clone() for v in x]
            y[1][i, out] = torch.randn(len(out), H_DIM, generator=g)   # an attacker elsewhere, with any history
            y[4][i, out] = torch.rand(len(out), generator=g)
            with torch.no_grad():
                assert torch.equal(actor.encode(*y)[0][i], base[i])
                for scale in (0.01, 0.1, 1.0, 3.0):                  # positive control: pooled if it were in my zone
                    h = scale * torch.randn(1, 1, H_DIM, generator=g)
                    if float(actor.slot_reliability(h, torch.ones(1, 1))[0]) > 0:
                        z = [v.clone() for v in y]
                        z[1][i, out[0]], z[4][i, out[0]] = h[0, 0], 1.0
                        z[2][i, out[0]] = z[3][i, out[0]] = 1.0
                        assert not torch.equal(actor.encode(*z)[0][i], base[i])
                        positive += 1
                        break
            hits += 1
    assert hits >= 10 and positive >= 3, (hits, positive)


# ── check 4: equivalence with multifront when the strict input is off ────────────────────────────────────
def test_equivalence_with_multifront_trainer():
    model, _ = TM.smoke_encoder()
    kw = dict(budget=96 * 4, hp=dict(TINY, n_evals=2), select_bundles=4)
    pairs = ((MT.ARMS["MAPPO_CF_silent"], TT.ARMS["MAPPO_CF_silent"]),
             (MT.Arm("IPPO_silent", "local", "gae", False), TT.ARMS["strict_IPPO"]))
    for mf_arm, ts_arm in pairs:
        a = MT.train(mf_arm, model, CFG, "MF1", 1, **kw)
        b = TT.train(ts_arm, model, CFG, "MF1", 1, "C00", strict=False, borrow=P.trainer.BORROWED_SHARE, **kw)
        for net in ("actor", "critic"):
            assert same_state(a[net].state_dict(), b[net].state_dict()), (ts_arm.name, net)
        assert a["curve"] == b["curve"] and a["best_update"] == b["best_update"], ts_arm.name
        assert a["history_augmentation"] == b["history_augmentation"] and a["history_augmentation"]["borrowed"] > 0
        da, db = a["diagnostics"], b["diagnostics"]
        for x, y in zip(da, db):
            for k in ("loss_pi", "loss_v", "approx_kl", "mean_reward", "denied", "branches"):
                assert x.get(k) == y.get(k), (ts_arm.name, k)


# ── check 5: the critic ──────────────────────────────────────────────────────────────────────────────────
def test_critic_128_equals_the_frozen_critic():
    for dim in (R.critic_dim(True), R.critic_dim(False), 304, 633):
        torch.manual_seed(11)
        a = M.Critic(dim)
        torch.manual_seed(11)
        b = TMD.Critic(dim, 128)
        assert same_state(a.state_dict(), b.state_dict()), dim
        x = torch.randn(5, dim)
        assert torch.equal(a(x), b(x))
    model, _ = TM.smoke_encoder()
    for arm in TT.ARM_NAMES:                                       # whole build: networks and optimiser settings
        t = TT.build(TT.ARMS[arm], model, 7, "cpu", TT.hp_of("C00"))
        m = MT.build(MT.Arm("x", TT.ARMS[arm].critic, TT.ARMS[arm].credit, False), model, 7, "cpu", MT.HP)
        assert same_state(t[0].state_dict(), m[0].state_dict()) and same_state(t[1].state_dict(), m[1].state_dict())
        wide = TT.build(TT.ARMS[arm], model, 7, "cpu", TT.hp_of("C08"))          # critic 256: the actor is the same
        assert same_state(t[0].state_dict(), wide[0].state_dict()) and wide[1].net[1].out_features == 256
        assert wide[2].param_groups[0]["lr"] == P.CONFIGS["C08"]["lr"]


# ── check 6: counterfactual branches ─────────────────────────────────────────────────────────────────────
def test_counterfactual_branches_copy_own_windows_and_credit_is_a_replay():
    model, _ = TM.smoke_encoder()
    for arm in ("MAPPO_CF_silent", "IPPO_CF_strict"):
        centralised = TT.ARMS[arm].centralised
        actor = noisy_actor(model, 2)
        torch.manual_seed(3)
        critic = TMD.Critic(R.critic_dim(centralised), 128)
        rf = RecentError.from_actor(actor)
        bank, own = M.HistoryBank(model, W, "cpu"), ST.OwnHistory(model, W, rf, "cpu")
        vec = R.VecStrict(5, CFG, B.TrainBundles("MF1", 2, CFG, bank, 0.0), rf, own)
        calls, orig = [], vec.branches

        def spy(act, tick_of, agent_of, joint, c):
            snap = [copy_of(e) for e in vec.envs]                      # before the real step
            out = orig(act, tick_of, agent_of, joint, c)
            calls.append((snap, [list(a) for a in act], list(tick_of), list(agent_of), [list(j) for j in joint], out))
            return out
        vec.branches = spy
        for _ in range(3):                                             # warm-up ticks: attacks under way
            R.collect(actor, vec, 8, centralised, False, "cpu")
        torch.manual_seed(5)
        b, cf, _, _ = R.collect(actor, vec, 8, centralised, True, "cpu")
        vnorm = M.ValueNorm()
        c, *_ = R.advantages("cf", b, cf, critic, vnorm, TT.hp_of("C00"), "cpu")
        want, n_value = {}, 0
        for t, (snap, act, tick_of, agent_of, joint, out) in enumerate(calls):
            real, r_of = {}, {}
            for (e, i, alt), o in zip(zip(tick_of, agent_of, joint), out):
                if e not in real:
                    real[e] = copy_of(snap[e])
                    r_of[e] = real[e].step(act[e])[0]               # the real tick, replayed (float64 reward)
                    assert abs(r_of[e] - float(b["rew"][t, e])) < 1e-5
                rp = copy_of(snap[e])
                r_cf, done_cf, _, _ = rp.step(alt)
                assert rp._seen == real[e]._seen and rp._f1 == real[e]._f1                # same own windows
                assert np.array_equal(rp.s_h, real[e].s_h) and np.array_equal(rp.s_recent, real[e].s_recent)
                same = D.attack_state(rp.env) == D.attack_state(real[e].env)
                r_real = r_of[e]
                if o[2] is None:                                       # multifront's shortcut: only costs differ
                    assert same and abs((r_real - r_cf) - o[3]) < 1e-9
                    gain = o[3]
                else:
                    assert abs(o[2] - r_cf) < 1e-12 and o[4] == D.attack_state(rp.env) and o[5] == done_cf
                    gain = r_real - r_cf
                    if not same:
                        row = None if done_cf else rp.critic_input(centralised)[i]
                        if row is not None:
                            assert np.array_equal(row, o[6])
                        with torch.no_grad():
                            v_cf = 0.0 if row is None else float(critic(torch.as_tensor(row[None]))[0])
                            v_next = float(critic(torch.as_tensor(b["critic"][t + 1][e * A + i][None]))[0])
                        gain += TT.hp_of("C00")["gamma"] * (v_next * (1.0 - float(b["done"][t, e])) - v_cf)
                        n_value += 1
                want[(t, e, i)] = gain
        assert want and n_value > 0, (len(want), n_value)
        got = {(t, e, i): float(c[t, e, i]) for (t, e, i) in want}
        assert all(abs(got[k] - want[k]) < 1e-4 for k in want), arm
        assert np.count_nonzero(c) <= len(want)


# ── check 7: resume ──────────────────────────────────────────────────────────────────────────────────────
def test_resume_equals_uninterrupted():
    model, _ = TM.smoke_encoder()
    root = tmp("resume")
    for arm in ("MAPPO_CF_silent", "strict_IPPO"):
        kw = dict(cfg=CFG, fold_id="MF1", seed=1, config="C08", budget=96 * 4, hp=tiny_hp("C08"), select_bundles=4)
        full = TT.train(TT.ARMS[arm], model, resume_path=root / f"{arm}_a.pkl", **kw)
        try:
            TT.train(TT.ARMS[arm], model, resume_path=root / f"{arm}_b.pkl", stop_after_update=2, **kw)
            raise AssertionError("did not stop")
        except TT.Interrupted:
            pass
        rest = TT.train(TT.ARMS[arm], model, resume_path=root / f"{arm}_b.pkl", **kw)
        for net in ("actor", "critic"):
            assert same_state(full[net].state_dict(), rest[net].state_dict()), (arm, net)
        assert full["curve"] == rest["curve"] and full["best_update"] == rest["best_update"], arm
        assert full["critic"].net[1].out_features == 256


# ── check 8: held-out guard ──────────────────────────────────────────────────────────────────────────────
class Guard(dict):
    """The run table with the fold's evaluation runs locked."""
    held = set()

    def __getitem__(self, k):
        assert k not in self.held, f"held-out run {k} was read"
        return super().__getitem__(k)

    def values(self):
        raise AssertionError("all runs were read")


def guarded(fn, fold="MF1"):
    Guard.held = {r for ids in MF.parts(MF.fold_index(fold))["eval"].values() for r in ids}
    real = MF.all_runs()
    MF.groups(), MF.encoder_fold(fold)
    orig, MF.all_runs = MF.all_runs, lambda: Guard(real)
    try:
        return fn()
    finally:
        MF.all_runs = orig


def test_nothing_reads_held_out_runs():
    model, _ = TM.smoke_encoder()

    def work():
        for arm in TT.ARM_NAMES:
            r = TT.train(TT.ARMS[arm], model, CFG, "MF1", 0, "C00", budget=96, hp=dict(TINY, n_evals=1), select_bundles=4)
            d = CL.design_of({"score_bundles": 8})
            EV.evaluate(r["actor"], CL.score_bundles("MF1", 0, d, CFG), r["bank"], r["own"], CFG)
        TU.stage_a_cells(), TU.stage_b_cells({a: list(P.CONFIG_NAMES[:4]) for a in TT.ARM_NAMES})
    guarded(work)
    for f in sorted(P.HERE.glob("*.py")):
        if f.name != "test_tuning.py":
            s = f.read_text(encoding="utf-8")
            assert 'fixed_bundles("eval"' not in s and '["eval"]' not in s and "'eval'" not in s, f.name
            assert "heldout_bundles" not in s and "FINAL_SEED" not in s, f.name


# ── check 9: identity ────────────────────────────────────────────────────────────────────────────────────
def test_identity_covers_every_input():
    hp = TT.hp_of("C00")
    base = dict(arm=TT.ARMS["MAPPO_CF_silent"], config="C00", fold_id="MF1", seed=300, budget=TT.BUDGET, hp=hp,
                cfg=CFG, select_bundles=120, encoder_sha256="x", strict=True, borrow=0.0)
    ident = lambda **kw: TT.run_identity(**dict(base, **kw))
    changes = [dict(arm=TT.ARMS["strict_IPPO"]), dict(arm=TT.ARMS["IPPO_CF_strict"]), dict(config="C01"),
               dict(fold_id="MF4"), dict(seed=301), dict(budget=TT.BUDGET // 2), dict(hp=TT.hp_of("C01")),
               dict(hp=dict(hp, critic_hidden=256)), dict(select_bundles=60), dict(encoder_sha256="y"),
               dict(strict=False), dict(borrow=0.2)]
    ids = [ident()] + [ident(**c) for c in changes]
    assert len(set(ids)) == len(ids)
    assert set(P.NUMERICAL_FILES) == {f.name for f in P.HERE.glob("ts_*.py")}       # every numerical file is hashed
    d = CL.design_of()
    assert CL._identity("t", d) != CL._identity("t", dict(d, score_bundles=120))
    assert P.frozen_shas() == P.FROZEN_SHA256 and P.CRITERIA["tuning"]["configs_sha256"] == P.FROZEN_SHA256["configs.json"]


# ── the tuning rules ─────────────────────────────────────────────────────────────────────────────────────
def test_configs_are_the_protocol_grid():
    c = P.CONFIGS
    assert P.CONFIG_NAMES == tuple(f"C{i:02d}" for i in range(12))
    assert TT.hp_of("C00") == MT.HP                                   # C00 = multifront's hyperparameters
    grid = {"lr": (2.5e-4, 5e-4, 1e-3), "ppo_epochs": (5, 10, 15), "clip": (0.1, 0.2, 0.3),
            "entropy_coef": (0.005, 0.01, 0.02), "gae_lambda": (0.9, 0.95, 0.99), "critic_hidden": (128, 256)}
    for k, levels in grid.items():
        counts = [sum(abs(c[n][k] - v) < 1e-12 for n in c) for v in levels]
        assert counts == ([4, 4, 4] if len(levels) == 3 else [6, 6]), (k, counts)
    assert all(set(c[n]) == set(grid) for n in c)
    assert len({tuple(sorted(c[n].items())) for n in c}) == 12
    assert TU.stage_a_cells().__len__() == 144 and len(set(TU.stage_a_cells())) == 144


def _scores(table, arm="a", folds=("F",), seeds=(1, 2)):
    return {(arm, c, f, s): {"E1": e1, "P1": p1} for c, (e1, p1) in table.items() for f in folds for s in seeds}


def test_ranking_rule_and_stage_b_choice():
    names = P.CONFIG_NAMES
    pairs = [("F", 1), ("F", 2)]
    # C00: P1 0.30. Guard floor 0.28. C05 has the best E1 but fails the guard; C03 and C07 tie on E1 -> C03 first.
    t = {n: (5.0, 0.30) for n in names}
    t.update({"C05": (9.0, 0.279), "C03": (8.0, 0.29), "C07": (8.0, 0.40), "C01": (7.0, 0.28), "C02": (4.0, 0.5)})
    s = _scores(t)
    ranked, ref = TU.rank(TU.by_config(s, "a", names, ("F",), (1, 2)), names, pairs)
    order = [r["config"] for r in ranked]
    assert abs(ref - 0.30) < 1e-12 and order[:3] == ["C03", "C07", "C01"] and order[-1] == "C05"
    assert order[3:5] == ["C00", "C04"] and not ranked[-1]["guard"]
    assert TU.stage_b_choice(ranked) == ["C03", "C07", "C01", "C00"]
    t["C01"] = (4.5, 0.30)                                           # C00 now among the 3 best -> the 4th best joins
    ranked, _ = TU.rank(TU.by_config(_scores(t), "a", names, ("F",), (1, 2)), names, pairs)
    assert [r["config"] for r in ranked][:4] == ["C03", "C07", "C00", "C04"]
    assert TU.stage_b_choice(ranked) == ["C03", "C07", "C00", "C04"]
    t = {n: (1.0, 0.1) for n in names}                               # C00 always passes its own guard
    t["C00"] = (0.5, 0.9)
    ranked, _ = TU.rank(TU.by_config(_scores(t), "a", names, ("F",), (1, 2)), names, pairs)
    assert ranked[0]["config"] == "C00" and sum(r["guard"] for r in ranked) == 1
    chosen = {"a": ["C03", "C07", "C01", "C00"]}                     # tuned: ranked over the 4 stage-B configs only
    t = {n: (5.0, 0.3) for n in names}
    t.update({"C11": (99.0, 0.3), "C07": (6.0, 0.31)})
    out = TU.tuned_choice(_scores(t, seeds=(1, 2, 3)), chosen, arms=("a",), folds=("F",), seeds=(1, 2, 3))
    assert out["a"]["tuned"] == "C07" and [r["config"] for r in out["a"]["ranking"]] == ["C07", "C00", "C01", "C03"]
    cells = TU.stage_b_cells({a: ["C03", "C07", "C01", "C00"] for a in TT.ARM_NAMES})
    assert len(cells) == 72 and {c[3] for c in cells} == set(P.STAGE_SEEDS["B"])


def test_cell_runs_scores_and_checks_itself():
    model, _ = TM.smoke_encoder()
    root = tmp("cell")
    d = CL.design_of({"budget": 192, "hp_test": CL.TINY_HP, "select_bundles": 4, "score_bundles": 8,
                      "enc_home": str(TM.SMOKE)})
    c = ("IPPO_CF_strict", "C02", "MF1", 0)
    r = CL.run_cell(*c, "cpu", root, d, stage="test")
    assert CL.cell_status(*c, root, d, require_actor=True) == "complete"
    assert CL.cell_status(*c, root, d, encoder_here=False) == "complete"
    rows = MC.unpack(MC.read_gz(CL.cell_dir(*c, root) / "score_rows.json.gz"))
    cost, dwell = sum(x["env_cost"] for x in rows), sum(s["dwell"] for x in rows for s in x["streams"])
    assert abs(r["cost_per_engaged"] - cost / dwell) < 1e-12
    assert r["hp"]["lr"] == P.CONFIGS["C02"]["lr"] and r["hp"]["critic_hidden"] == 256 and r["hp"]["n_envs"] == 4
    assert r["history_augmentation"]["borrowed"] == 0 and r["score_bundles"]["uniform_seed"] == P.FRESH
    p = CL.cell_dir(*c, root) / "result.json"
    x = paths.read_json(p)
    x["score"]["E1"]["value"] += 0.5
    paths.write_json(p, x)
    assert CL.cell_status(*c, root, d).startswith("invalid")
    assert CL.cell_status("strict_IPPO", "C02", "MF1", 0, root, d) == "missing"
    assert not CL.full_encoder(TM.X.record("MF1", 0, TM.SMOKE))        # a smoke encoder never counts as production


if __name__ == "__main__":
    names = sys.argv[1:] or [n for n in dir() if n.startswith("test_")]
    for n in names:
        globals()[n]()
        print("PASS", n)
