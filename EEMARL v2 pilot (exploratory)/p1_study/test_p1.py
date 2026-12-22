# -*- coding: utf-8 -*-
"""Checks of the P1 study. Each compares the code with the unchanged multi-front code, the frozen simulator or a
hand-made case. Run all: `python p1.py selftest` (or one: `python test_p1.py test_checkpoint_rule`)."""
from __future__ import annotations

import p1_common as P  # noqa: E402  first: sys.path

import shutil  # noqa: E402
import sys  # noqa: E402

import numpy as np  # noqa: E402
import torch  # noqa: E402

import goal_probe as GP  # noqa: E402
import mf_actor as ACT  # noqa: E402
import mf_adapter as D  # noqa: E402
import mf_bundles as B  # noqa: E402
import mf_evaluate as EV  # noqa: E402
import mf_folds as MF  # noqa: E402
import mf_train as MT  # noqa: E402
import p1_cell as CL  # noqa: E402
import p1_diagnose as DG  # noqa: E402
import p1_model as MD  # noqa: E402
import p1_train as PT  # noqa: E402
import test_multifront as TM  # noqa: E402
from p1_common import A, AD, FRESH, H_DIM, M, N_SLOTS, NA, WORLD, cells, paths  # noqa: E402

CFG, _ = cells.config()
TINY = dict(MT.HP, n_envs=6, rollout_len=16, ppo_epochs=2, n_evals=2)
TMP = TM.SMOKE / "p1_tests"
ALL = PT.Arm("ALL", "central", "cf", goal_head=True, priv_critic=True, lagrange_target=0.6)


def fake_probe(seed=0, bias=-1.0):
    g = np.random.default_rng(seed)
    return {"identity": f"test {seed}", "weights": [float(v) for v in g.normal(0, 0.5, H_DIM)], "bias": bias}


def tmp(name):
    p = TMP / name
    shutil.rmtree(p, ignore_errors=True)
    return p


def same_state(x, y):
    return set(x) == set(y) and all(torch.equal(x[k], y[k]) for k in x)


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


# ── the multi-front learner is unchanged when every option is off ────────────────────────────────────────
def test_without_options_training_is_multifront():
    model, _ = TM.smoke_encoder()
    kw = dict(budget=96 * 4, hp=dict(TINY, n_evals=1), select_bundles=4)
    for name in ("MAPPO_CF", "IPPO"):
        a = MT.train(MT.ARMS[name], model, CFG, "MF1", 1, **kw)
        b = PT.train(PT.ARMS[name], model, CFG, "MF1", 1, **kw)
        for net in ("actor", "critic"):
            assert same_state(a[net].state_dict(), b[net].state_dict()), (name, net)
        assert a["curve"] == b["curve"] and a["selected"] == b["selected"] and a["untrained"] == b["untrained"]
        assert len(a["diagnostics"]) == len(b["diagnostics"]) == 4
        for p, q in zip(a["diagnostics"], b["diagnostics"]):
            assert all(p[k] == q[k] for k in p if not k.startswith("seconds")), name
            assert q["goal_penalty"] == 5.0
        assert a["history_augmentation"] == b["history_augmentation"] and b["probe_sha256"] is None


def test_goal_actor_starts_as_the_multifront_actor():
    model, _ = TM.smoke_encoder()
    pr = fake_probe()
    a0, c0, *_ = MT.build(MT.ARMS["MAPPO_CF"], model, 5, "cpu", TINY)
    s0 = torch.get_rng_state()
    a1, c1, *_ = PT.build(PT.ARMS["MAPPO_CF"], model, 5, "cpu", TINY)
    s1 = torch.get_rng_state()
    a2, c2, *_ = PT.build(PT.ARMS["MAPPO_CF_G"], model, 5, "cpu", TINY, pr)
    s2 = torch.get_rng_state()
    assert torch.equal(s0, s1) and torch.equal(s1, s2), "the goal head changed the global random stream"
    assert same_state(a0.state_dict(), a1.state_dict()) and same_state(c0.state_dict(), c1.state_dict())
    assert same_state(c1.state_dict(), c2.state_dict()), "the goal arm starts from another critic"
    assert same_state(a1.state_dict(), {k: v for k, v in a2.state_dict().items() if not k.startswith(("goal.", "probe_"))})
    assert torch.equal(a2.probe_w, torch.tensor(pr["weights"], dtype=torch.float32)) and float(a2.probe_b) == pr["bias"]
    n, g = 40, torch.Generator().manual_seed(1)
    x = (torch.randn(n, AD.LOCAL2_DIM, generator=g), torch.randn(n, N_SLOTS, H_DIM, generator=g),
         (torch.rand(n, N_SLOTS, generator=g) > .3).float(), (torch.rand(n, N_SLOTS, generator=g) > .5).float())
    rec, heard = torch.rand(n, N_SLOTS, generator=g), torch.rand(n, ACT.ANN_DIM, generator=g)
    assert torch.equal(a1.encode(*x, rec)[0], a2.encode(*x, rec)[0])
    assert torch.equal(a1(*x, recent=rec, heard=heard), a2(*x, recent=rec, heard=heard))
    with torch.no_grad():
        a2.goal[-1].weight.normal_(generator=g)
    y = a2.encode(*x, rec)[0]
    assert not torch.allclose(y, a1.encode(*x, rec)[0]), "the goal head does not reach the logits"
    with torch.no_grad():
        a2.probe_b.fill_(4.0)
    assert not torch.allclose(a2.encode(*x, rec)[0], y), "the goal term does not read the probe"
    f = a2.goal_features(x[1], torch.zeros_like(x[2]), x[3], rec)
    assert torch.equal(f, torch.zeros_like(f)), "an inactive stream reached the goal term"
    try:
        MD.GoalActor(True).goal_features(x[1], x[2], x[3], rec)
        raise AssertionError("ran without its probe")
    except RuntimeError:
        pass


def test_every_variant_starts_from_the_same_policy_and_draws():
    model, _ = TM.smoke_encoder()
    logs = {}
    for name in list(PT.PILOT_ARMS) + ["IPPO_CF_GP", "IPPO_CF_L60"]:
        first, orig = {}, PT.collect

        def keep(*a, **k):
            out = orig(*a, **k)
            first.setdefault("b", {q: out[0][q].copy() for q in ("act", "rew", "done", "local", "logp", "heard", "critic")})
            return out
        PT.collect = keep
        try:
            PT.train(PT.ARMS[name], model, CFG, "MF1", 3, budget=96, hp=dict(TINY, n_evals=1), select_bundles=4,
                     probe=fake_probe())
        finally:
            PT.collect = orig
        logs[name] = first["b"]
    ref = logs["MAPPO_CF"]
    for name, b in logs.items():
        arm = PT.ARMS[name]
        for k in ("act", "rew", "done", "local", "logp", "heard"):
            assert np.array_equal(b[k], ref[k]), (name, k)
        assert b["critic"].shape[-1] == MD.critic_dim(arm.centralised, arm.priv_critic), name
        if arm.centralised:
            assert np.array_equal(b["critic"][..., :ref["critic"].shape[-1]], ref["critic"]), name


# ── step 3: the privileged critic input ──────────────────────────────────────────────────────────────────
def test_privileged_flag_is_the_simulators_goal_rule():
    """The flag is 1 exactly when the simulator would count the coming command as goal progress if not engaged."""
    model, _ = TM.smoke_encoder()
    bank = M.HistoryBank(model, cells.data.W, "cpu")
    src = B.TrainBundles("MF1", 4, CFG, bank, 0.0)
    ad, rng = MD.PrivAdapter(CFG, WORLD, None), np.random.default_rng(0)
    ones = redirected = checked = 0
    for _ in range(40):
        ad.reset(*src.next())
        while not ad.done:
            flags, T = MD.goal_next(ad.env), ad.env.T
            before = [(s.progress, s.offset <= T and not s.done, s.pending) for s in ad.env.streams]
            for c in (True, False):
                assert np.array_equal(ad.critic_input(c)[:, -N_SLOTS:], np.repeat(flags[None], A, 0))
            _, _, info, _ = ad.step(rng.integers(0, NA, A))
            eng = {r["s"]: r["engaged"] for r in info["streams"]}
            for k, s in enumerate(ad.env.streams):
                p0, active, pend = before[k]
                if not active:
                    assert flags[k] == 0
                    continue
                assert s.progress - p0 == int(flags[k] > 0 and not eng[s.key]), "flag differs from the simulator"
                ones, redirected, checked = ones + int(flags[k] > 0), redirected + int(pend >= 0), checked + 1
    assert ones > 0 and redirected > 0 and checked > 100, (ones, redirected, checked)


def test_privileged_input_reaches_the_critic_only():
    model, _ = TM.smoke_encoder()
    bank = M.HistoryBank(model, cells.data.W, "cpu")
    s1, s2 = (B.TrainBundles("MF1", 6, CFG, bank, 0.2) for _ in range(2))
    fr, pv, rng = D.FrontAdapter(CFG, WORLD, None), MD.PrivAdapter(CFG, WORLD, None), np.random.default_rng(1)
    for _ in range(10):
        fr.reset(*s1.next())
        pv.reset(*s2.next())
        while not fr.done:
            for k in ("local", "h", "mask", "sighted", "recent"):
                assert np.array_equal(getattr(fr, k), getattr(pv, k)), k
            for c in (True, False):
                x, y = fr.critic_input(c), pv.critic_input(c)
                assert y.shape == (A, MD.critic_dim(c, True)) and y.dtype == x.dtype and np.array_equal(y[:, :-N_SLOTS], x)
            act = rng.integers(0, NA, A)
            r1, r2 = fr.step(act), pv.step(act)
            assert r1[0] == r2[0] and r1[1] == r2[1]
        assert pv.done


# ── step 4: the Lagrangian goal-loss penalty ─────────────────────────────────────────────────────────────
def test_lagrangian_penalty():
    assert PT.next_penalty(5.0, 0.7, 0.6) == 5.0 + 2.0 * (0.7 - 0.6)
    assert PT.next_penalty(0.1, 0.0, 0.6) == 0.0 and PT.next_penalty(49.9, 1.0, 0.55) == 50.0
    assert PT.next_penalty(5.0, None, 0.6) == 5.0 and PT.next_penalty(5.0, 0.9, None) == 5.0
    rows = [{"streams": [{"p1": 1.0, "protected": 1.0}, {"p1": 0.0, "protected": 0.0}, {"p1": 1.0, "protected": 0.0}]}]
    assert PT.goal_rate(rows) == 0.5 and PT.goal_rate([]) is None
    model, _ = TM.smoke_encoder()
    seen, orig = [], MD.P1Vec.set_penalty

    def spy(self, v):
        seen.append(v)
        return orig(self, v)
    MD.P1Vec.set_penalty = spy
    try:
        r = PT.train(PT.ARMS["MAPPO_CF_L55"], model, CFG, "MF1", 2, budget=96 * 6, hp=dict(TINY, n_evals=1), select_bundles=4)
    finally:
        MD.P1Vec.set_penalty = orig
    diag = r["diagnostics"]
    assert [x["goal_penalty"] for x in diag] == seen and seen[0] == 5.0
    assert CL.penalties_follow_the_rule("MAPPO_CF_L55", diag) and not CL.penalties_follow_the_rule("MAPPO_CF", diag)
    assert len(set(seen)) > 1, "the penalty never moved"
    assert r["final_penalty"] == PT.next_penalty(diag[-1]["goal_penalty"], diag[-1]["train_goal_rate"], 0.55)
    # the penalty reaches every bundle, the counterfactual copy and the reward
    bank = M.HistoryBank(model, cells.data.W, "cpu")
    vec = MD.P1Vec(3, CFG, B.TrainBundles("MF1", 0, CFG, bank, 0.0), None)
    vec.set_penalty(7.5)
    assert all(e.penalty == 7.5 for e in vec.envs) and vec.shadow.shadow_from(vec.envs[0]).penalty == 7.5
    s1, s2 = (B.TrainBundles("MF1", 0, CFG, bank, 0.0) for _ in range(2))
    lo, hi, lost = D.FrontAdapter(CFG, WORLD, None, penalty=5.0), D.FrontAdapter(CFG, WORLD, None, penalty=7.5), 0
    for _ in range(6):
        lo.reset(*s1.next())
        hi.reset(*s2.next())
        while not lo.done:
            before = sum(s.objective for s in lo.env.streams if s.spec.p1)
            r_lo, r_hi = lo.step(np.zeros(A, np.int64))[0], hi.step(np.zeros(A, np.int64))[0]
            n = sum(s.objective for s in lo.env.streams if s.spec.p1) - before
            assert abs((r_lo - r_hi) - 2.5 * n) < 1e-9
            lost += n
    assert lost > 0


# ── checkpoint rule ──────────────────────────────────────────────────────────────────────────────────────
def test_checkpoint_rule():
    mk = lambda u, e1, p1: {"update": u, "summary": {"E1": {"value": e1}, "P1": {"value": p1}}}
    checks = [mk(17, 10.0, 0.30), mk(34, 12.0, 0.31), mk(51, 11.5, 0.36), mk(68, 11.3, 0.39), mk(85, 11.0, 0.40)]
    assert PT.choose(checks)["update"] == 51                  # E1 >= 11.4 keeps 34 and 51; 51 protects more
    checks.append(mk(102, 11.4, 0.36))                        # exactly 95 %: kept; equal P1 -> the earlier one
    assert PT.choose(checks)["update"] == 51
    checks.append(mk(119, 11.45, 0.37))
    assert PT.choose(checks)["update"] == 119
    checks.append(mk(136, 13.0, 0.10))                        # a new best E1 moves the bar to 12.35
    assert PT.choose(checks)["update"] == 136
    curve = [{"update": 0, "selectable": False, "val_E1": 99.0, "val_P1": 1.0}] + [
        {"update": c["update"], "selectable": True, "val_E1": c["summary"]["E1"]["value"],
         "val_P1": c["summary"]["P1"]["value"]} for c in checks]
    assert PT.choose_from_curve(curve)["update"] == 136 and PT.choose_from_curve(curve[:5])["update"] == 51


# ── step 2: the goal probe ───────────────────────────────────────────────────────────────────────────────
def test_probe_mathematics():
    g = np.random.default_rng(0)
    for n_pos, n_neg in ((7, 13), (30, 5)):
        pos, neg = np.round(g.normal(1, 1, n_pos), 1), np.round(g.normal(0, 1, n_neg), 1)   # rounded: ties
        brute = np.mean([1.0 if p > q else 0.5 if p == q else 0.0 for p in pos for q in neg])
        assert abs(GP.auc(pos, neg) - brute) < 1e-12
    assert GP.auc([], [1.0]) is None
    x = g.normal(size=(3000, 6)) * np.array([1, 10, 0.1, 1, 1, 1]) + np.array([0, 5, -2, 0, 0, 0])
    w_true = np.array([1.5, 0.0, 20.0, -1.0, 0.0, 0.0])
    y = g.random(3000) < 1 / (1 + np.exp(-((x - x.mean(0)) @ w_true - 1.5)))
    w, b = GP.fit_logistic(x, y)
    p = GP.predict(x, w, b)
    assert GP.auc(p[y], p[~y]) > 0.85
    w2, b2 = GP.fit_logistic(x * 3.0 + 1.0, y)
    assert np.allclose(GP.predict(x * 3.0 + 1.0, w2, b2), p, atol=1e-6), "standardisation is not folded back"
    assert np.corrcoef(w * x.std(0), w_true * x.std(0))[0, 1] > 0.95
    noise, rare = g.normal(size=(4000, 5)), g.random(4000) < 0.1       # no signal, 10 % positives
    w3, b3 = GP.fit_logistic(noise, rare)
    assert abs(GP.predict(noise, w3, b3).mean() - 0.5) < 0.03, "the fit is not class-balanced"
    probs = [np.array([0.1, 0.2, 0.9, 0.3]), np.array([0.5, 0.1, 0.1, 0.1])]
    flags = [np.array([False, False, True, True]), np.zeros(4, bool)]
    assert GP.first_goal_auc(probs, flags) == 1.0             # 0.9 against the 6 non-goal commands at index 0..4
    probs[0][2] = 0.15
    assert abs(GP.first_goal_auc(probs, flags) - 4 / 6) < 1e-12
    assert GP.first_goal_auc([np.array([0.5])], [np.zeros(1, bool)]) is None
    assert np.allclose(GP.time_features([0, 25, 50]), [[0, 0], [0.5, 0.25], [1, 1]])
    mk = lambda ok: {"gate": {"passed": ok}}
    assert GP.step2_kept([mk(True)] * 4 + [mk(False)] * 2) and not GP.step2_kept([mk(True)] * 3 + [mk(False)] * 3)
    try:
        GP.step2_kept([mk(True)] * 5 + [None])
        raise AssertionError("decided with a probe missing")
    except RuntimeError:
        pass


def test_probe_reads_training_and_select_runs_only():
    model, rec = TM.smoke_encoder()
    out = guarded(lambda: GP.fit("MF1", 0, model, rec["checkpoint_sha256"], CFG))
    g = out["gate"]
    assert g["passed"] == (g["G1"] and g["G2"]) and g["G1"] == (g["auc_probe"] >= g["auc_time_only"] + 0.05)
    assert g["G2"] == (g["first_goal_auc"] >= 0.70) and out["train_goal_commands"] > 0 and len(out["weights"]) == H_DIM
    tr = {r["id"] for r in GP.split_runs("MF1", "train")}
    sel = {r["id"] for r in GP.split_runs("MF1", "select")}
    p = MF.parts(MF.fold_index("MF1"))
    assert tr == {r for ids in p["train"].values() for r in ids} and sel == {r for ids in p["select"].values() for r in ids}
    assert out["train_rows"] == sum(len(MF.all_runs()[r]["commands"]) for r in tr)
    for bad in ("eval", "test"):
        try:
            GP.split_runs("MF1", bad)
            raise AssertionError(f"accepted split {bad}")
        except ValueError:
            pass
    spec = P.spec_of(MF.all_runs()[sorted(tr)[0]], CFG)                # labels: goal command in its recorded target zone
    assert np.array_equal(P.goal_flags(spec), np.asarray(spec.goal_cmd, bool) & (np.asarray(spec.positions) == spec.target))
    root = tmp("probe_store")
    p1, new1 = GP.ensure("MF1", 0, CFG, str(TM.SMOKE), root)
    p2, new2 = GP.ensure("MF1", 0, CFG, str(TM.SMOKE), root)
    assert new1 and not new2 and p1["weights"] == p2["weights"] and GP.load("MF1", 0, CFG, str(TM.SMOKE), root) == p2
    x = paths.read_json(GP.path_of("MF1", 0, root))
    x["identity"] = "another encoder"
    paths.write_json(GP.path_of("MF1", 0, root), x)
    assert GP.load("MF1", 0, CFG, str(TM.SMOKE), root) is None, "a probe of another encoder was accepted"


def test_nothing_reads_held_out_runs():
    model, _ = TM.smoke_encoder()

    def work():
        r = PT.train(ALL, model, CFG, "MF1", 0, budget=96, hp=dict(TINY, n_evals=1), select_bundles=4, probe=fake_probe())
        b = B.fixed_bundles("select", "MF1", FRESH, 8, CFG)
        EV.evaluate(r["actor"], b, r["bank"], CFG)
        DG.play_actor(r["actor"], b, r["bank"], CFG)
        DG.play_rule(b, r["bank"], CFG)
    guarded(work)
    for f in sorted(P.HERE.glob("*.py")):
        if f.name != "test_p1.py":
            s = f.read_text(encoding="utf-8")
            assert 'fixed_bundles("eval"' not in s and '["eval"]' not in s and "'eval'" not in s, f.name


def test_resume_equals_uninterrupted():
    model, _ = TM.smoke_encoder()
    root = tmp("resume")
    kw = dict(cfg=CFG, fold_id="MF1", seed=1, budget=96 * 4, hp=TINY, select_bundles=4, probe=fake_probe())
    full = PT.train(ALL, model, resume_path=root / "a.pkl", **kw)
    try:
        PT.train(ALL, model, resume_path=root / "b.pkl", stop_after_update=2, **kw)
        raise AssertionError("did not stop")
    except PT.Interrupted:
        pass
    rest = PT.train(ALL, model, resume_path=root / "b.pkl", **kw)
    for net in ("actor", "critic"):
        assert same_state(full[net].state_dict(), rest[net].state_dict()), net
    assert full["curve"] == rest["curve"] and full["best_update"] == rest["best_update"]
    assert full["final_penalty"] == rest["final_penalty"]
    assert [x["goal_penalty"] for x in full["diagnostics"]] == [x["goal_penalty"] for x in rest["diagnostics"]]
    for other in (dict(kw, probe=fake_probe(1)), kw):
        try:
            PT.train(ALL if other is not kw else PT.ARMS["MAPPO_CF"], model, resume_path=root / "b.pkl", **other)
            raise AssertionError("accepted another cell's resume state")
        except RuntimeError as ex:
            assert "another cell" in str(ex)
    shutil.rmtree(root)


# ── step 1: the diagnosis ────────────────────────────────────────────────────────────────────────────────
def test_diagnosis_counts_add_up():
    model, _ = TM.smoke_encoder()
    actor, *_ = PT.build(PT.ARMS["MAPPO_CF"], model, 0, "cpu", TINY)
    g = torch.Generator().manual_seed(3)
    with torch.no_grad():
        for p in (actor.head.inner[-1].weight, actor.listen[-1].weight):
            p.add_(0.5 * torch.randn(p.shape, generator=g))
    bank = M.HistoryBank(model, cells.data.W, "cpu")
    bundles = B.fixed_bundles("select", "MF1", FRESH, 8, CFG)
    s = EV.summarise(EV.evaluate(actor, bundles, bank, CFG))
    for name, (out, rows) in (("actor", DG.play_actor(actor, bundles, bank, CFG)), ("rule", DG.play_rule(bundles, bank, CFG))):
        f = DG.finish(out, rows)
        elig = [x for r in rows for x in r["streams"] if x["p1"] > 0]
        lost = sum(1 for x in elig if not x["protected"])
        assert f["lost_streams"] == lost == f["goal_commands"].get("missed", 0) == sum(f["misses"].values()), name
        assert sum(f["exposures"].values()) == sum(x["exposed"] for x in elig), name
        assert lost > 0 and abs(sum(f["miss_shares"].values()) - 1.0) < 1e-12, name
        if name == "actor":
            assert f["P1"] == EV.value(s, "P1") and f["E1"] == EV.value(s, "E1"), "the diagnosis played differently"


# ── step 5: cells and the decision rule ──────────────────────────────────────────────────────────────────
def test_pilot_rule_on_known_answers():
    pairs = [(f, s) for f in ("MF1", "MF4") for s in (100, 101, 102)]

    def table(**v):
        sc = {("MAPPO_CF",) + p: {"E1": 10.0, "P1": 0.40} for p in pairs}
        for name, (dps, e1) in v.items():
            for p, d in zip(pairs, dps):
                sc[(name,) + p] = {"E1": e1, "P1": 0.40 + d}
        return sc
    up = lambda x, k=6: [x] * k + [-0.01] * (6 - k)
    names = ["MAPPO_CF_P", "MAPPO_CF_L65", "MAPPO_CF_L60", "MAPPO_CF_L55"]
    sc = table(MAPPO_CF_P=(up(0.03, 5), 9.6), MAPPO_CF_L65=(up(0.028), 9.9), MAPPO_CF_L60=(up(0.05), 9.4),
               MAPPO_CF_L55=(up(0.06, 3), 10.0))
    d = CL.decide(sc, names, pairs)
    v = d["variants"]
    assert v["MAPPO_CF_P"]["qualifies"] and v["MAPPO_CF_L65"]["qualifies"]
    assert not v["MAPPO_CF_L60"]["qualifies"] and not v["MAPPO_CF_L55"]["qualifies"]       # E1 0.94; 3 of 6 pairs
    assert d["chosen"] == "MAPPO_CF_P", "within 0.005 the earlier variant in the order wins"
    sc = table(MAPPO_CF_P=(up(0.03, 5), 9.6), MAPPO_CF_L65=(up(0.04), 9.9), MAPPO_CF_L60=(up(0.05), 9.4),
               MAPPO_CF_L55=(up(0.06, 3), 10.0))
    assert CL.decide(sc, names, pairs)["chosen"] == "MAPPO_CF_L65"
    sc = table(MAPPO_CF_P=(up(0.015), 9.9), MAPPO_CF_L65=(up(0.05), 9.0), MAPPO_CF_L60=(up(0.05, 3), 9.9),
               MAPPO_CF_L55=(up(-0.02), 10.5))
    d = CL.decide(sc, names, pairs)
    assert d["chosen"] is None and not d["main_run_recommended"]


def test_identity_changes_with_arm_probe_and_code():
    model, rec = TM.smoke_encoder()
    sha = rec["checkpoint_sha256"]
    ids = {n: PT.run_identity(a, "MF1", 0, 96, TINY, CFG, 4, sha, None) for n, a in PT.ARMS.items()}
    assert len(set(ids.values())) == len(ids)
    a = PT.ARMS["MAPPO_CF_G"]
    one = lambda p: PT.run_identity(a, "MF1", 0, 96, TINY, CFG, 4, sha, p)
    assert one("p1") == one("p1") != one("p2")
    assert GP.sha(fake_probe(0)) != GP.sha(fake_probe(1)) and GP.sha(None) is None
    import p1_teacher as TT                          # pilot 2: its own files, added to this identity (not changing it)
    files = {f.name for f in P.HERE.glob("*.py")} - {"p1.py", "test_p1.py", "test_teacher.py"}
    assert files == set(P.NUMERICAL_FILES) | set(TT.TEACHER_FILES), "a file that decides numbers is not part of an identity"
    assert not set(P.NUMERICAL_FILES) & set(TT.TEACHER_FILES)
    P.code_identity()
    orig = P._disk_identity
    P._disk_identity = lambda: "changed"
    try:
        P.code_identity()
        raise AssertionError("a changed file was not noticed")
    except RuntimeError:
        pass
    finally:
        P._disk_identity = orig


def test_pilot_cell_and_its_checks():
    root = tmp("cell")
    GP.ensure("MF1", 0, CFG, str(TM.SMOKE), root / "probes")
    d = CL.design_of({"budget": 192, "hp": CL.TINY_HP, "select_bundles": 4, "score_bundles": 8,
                      "enc_home": str(TM.SMOKE), "probe_root": str(root / "probes")})
    c = ("MAPPO_CF_GP", "MF1", 0)
    out = CL.run_cell(*c, "cpu", root, d)
    assert CL.cell_status(*c, root, d, require_actor=True) == "complete"
    assert CL.cell_status(*c, root, d, encoder_here=False) == "complete"
    assert out["score_bundles"] == {"split": "select", "uniform_seed": FRESH, "n": 8} and out["probe_sha256"]
    rp = CL.cell_dir(*c, root) / "result.json"
    keep = paths.read_json(rp)
    other = [x["update"] for x in keep["curve"] if x["selectable"] and x["update"] != keep["best_update"]][0]
    for change, why in ((lambda r: r.update(best_update=other), "selected checkpoint"),
                        (lambda r: r["score"]["P1"].update(value=r["score"]["P1"]["value"] + 0.1), "stored score"),
                        (lambda r: r["design"].update(score_bundles=16), "another cell or design")):
        r = paths.read_json(rp)
        change(r)
        paths.write_json(rp, r)
        st = CL.cell_status(*c, root, d)
        assert why in st, st
        paths.write_json(rp, keep)
    assert CL.cell_status(*c, root, d) == "complete"
    pf = GP.path_of("MF1", 0, root / "probes")
    x = paths.read_json(pf)
    x["identity"] = "another encoder"
    paths.write_json(pf, x)
    assert "not on this computer" in CL.cell_status(*c, root, d)
    shutil.rmtree(root)


if __name__ == "__main__":
    for n in sys.argv[1:] or [n for n in dir() if n.startswith("test_")]:
        globals()[n]()
        print("PASS", n)
