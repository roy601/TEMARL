# -*- coding: utf-8 -*-
"""Checks of the goal-answer teacher pilot (pilot 2 of the P1 study). Each compares the code with the unchanged
pilot-1 or multi-front code, the frozen simulator or a hand-made case. Run all with the pilot-1 checks:
`python p1.py selftest` (or one: `python test_teacher.py test_teacher_rule_on_known_answers`)."""
from __future__ import annotations

import test_p1 as TP  # noqa: E402  first: sys.path (through p1_common)

import copy  # noqa: E402
import json  # noqa: E402
import shutil  # noqa: E402
import sys  # noqa: E402

import numpy as np  # noqa: E402
import torch  # noqa: E402

import mf_adapter as D  # noqa: E402
import mf_bundles as B  # noqa: E402
import mf_cell as MC  # noqa: E402
import mf_evaluate as EV  # noqa: E402
import mf_rollout as R  # noqa: E402
import mf_train as MT  # noqa: E402
import p1_cell as CL  # noqa: E402
import p1_common as P  # noqa: E402
import p1_model as MD  # noqa: E402
import p1_teacher as TT  # noqa: E402
import p1_teacher_cell as TC  # noqa: E402
import p1_train as PT  # noqa: E402
import test_multifront as TM  # noqa: E402
from eemarl.fusion.reliability import RecentError  # noqa: E402
from p1_common import A, M, NA, WORLD, cells, paths  # noqa: E402

CFG, TINY, same_state, tmp = TP.CFG, TP.TINY, TP.same_state, TP.tmp
SMALL = dict(budget=96 * 4, hp=dict(TINY, n_evals=1), select_bundles=4)


def _json(x):
    return json.dumps(paths._clean(x), sort_keys=True)


# ── the targets are the simulator's goal rule ────────────────────────────────────────────────────────────
def test_teacher_targets_follow_the_simulator():
    """A target exactly for the first eligible, unexposed attack per honeypot whose coming command the simulator
    would count as goal progress if not engaged; it is the best-scoring response (ties: lowest index); the goal tick
    then advances the goal exactly when the command is not engaged."""
    model, _ = TM.smoke_encoder()
    bank = M.HistoryBank(model, cells.data.W, "cpu")
    src = B.TrainBundles("MF1", 4, CFG, bank, 0.0)
    ad, rng = D.FrontAdapter(CFG, WORLD, None), np.random.default_rng(0)
    hits = checked = redirected = 0
    for _ in range(40):
        ad.reset(*src.next())
        while not ad.done:
            env = ad.env
            flags, gt, tg = MD.goal_next(env), TT.goal_ticks(env), TT.teacher_targets(env)
            want = {}
            for k, s in enumerate(env.streams):
                if flags[k] > 0 and s.spec.p1 and not s.burned:
                    nz = s.pending if s.pending >= 0 else int(s.spec.positions[s.t])
                    want.setdefault(P.E.ZONE_AGENT[nz], s)
            assert {ag: s.key for ag, s, _, _ in gt} == {ag: s.key for ag, s in want.items()}
            for ag, s, best, sc in gt:
                assert tg[ag] == best and best == int(np.flatnonzero(sc == sc.max())[0])
                assert np.array_equal(sc, [env.score(s.spec.commands[s.t], x) for x in range(NA)])
                redirected += int(s.pending >= 0)
            assert all(tg[ag] == -1 for ag in range(A) if ag not in want) and tg.dtype == np.int64
            before = {s.key: s.progress for s in env.streams}
            _, _, info, _ = ad.step(rng.integers(0, NA, A))
            eng = {r["s"]: r["engaged"] for r in info["streams"]}
            for ag, s, _, _ in gt:
                assert s.progress - before[s.key] == int(not eng[s.key]), "target where the simulator counts nothing"
                hits += 1
            checked += 1
    assert hits > 20 and checked > 200, (hits, checked, redirected)


# ── weight 0 is the base arm; the term moves the policy ──────────────────────────────────────────────────
def test_weight_zero_is_the_base_arm():
    model, _ = TM.smoke_encoder()
    for name in ("MAPPO_CF", "IPPO"):
        a = PT.train(PT.ARMS[name], model, CFG, "MF1", 1, **SMALL)
        b = TT.train(TT.ARMS[name], model, CFG, "MF1", 1, **SMALL)
        for net in ("actor", "critic"):
            assert same_state(a[net].state_dict(), b[net].state_dict()), (name, net)
        assert a["curve"] == b["curve"] and a["selected"] == b["selected"] and a["untrained"] == b["untrained"]
        assert a["best_update"] == b["best_update"] and a["history_augmentation"] == b["history_augmentation"]
        assert len(a["diagnostics"]) == len(b["diagnostics"]) == 4
        for p, q in zip(a["diagnostics"], b["diagnostics"]):
            assert all(p[k] == q[k] for k in p if not k.startswith("seconds")), name
            assert q["teacher_weight"] == 0.0 and q["loss_teacher"] == 0.0
        assert sum(q["teacher_ticks"] for q in b["diagnostics"]) > 0, "no goal tick in the rollouts"


def test_teacher_term_raises_the_best_answer():
    """One rollout, the same start: weight 0 is multifront's update exactly; with the term, log pi(best) at the
    goal ticks rises more, and the information value teacher_ce is the same before either update."""
    model, _ = TM.smoke_encoder()
    hp = dict(TINY, ppo_epochs=2)
    arm = TT.ARMS["MAPPO_CF"].arm
    actor, critic, _, _, vn = PT.build(arm, model, 3, "cpu", hp)
    bank = M.HistoryBank(model, cells.data.W, "cpu", h_zero=False)
    vec = TT.TeachVec(hp["n_envs"], CFG, B.TrainBundles("MF1", 3, CFG, bank, 0.2), RecentError.from_actor(actor))
    T = 48
    critic.eval()
    b, cf, _, _ = PT.collect(actor, vec, T, True, True, "cpu", MD.critic_dim(True, False))
    tg = vec.take_targets(T)
    assert tg.shape == (T, hp["n_envs"], A) and (tg >= 0).sum() > 0
    adv, ret, old, _ = R.advantages("cf", b, cf, critic, vn, hp, "cpu")

    def update(fn, *extra):
        a, c, v = copy.deepcopy(actor), copy.deepcopy(critic), copy.deepcopy(vn)
        opt = lambda m: torch.optim.Adam(m.parameters(), lr=hp["lr"], eps=1e-5)
        torch.manual_seed(11)
        return a, c, fn(a, c, opt(a), opt(c), v, b, adv, ret, old, hp, 0.01, "cpu", *extra)

    def logp_best(a):
        x = R.update_inputs(b, slice(0, T), "cpu")
        with torch.no_grad():
            lp = torch.log_softmax(a(*x, heard=torch.as_tensor(b["heard"].reshape(-1, b["heard"].shape[-1]))), -1)
        t = torch.as_tensor(tg.reshape(-1))
        return float(lp[t >= 0].gather(-1, t[t >= 0].unsqueeze(-1)).mean())

    a0, c0, d0 = update(MT.ppo_update)
    a1, c1, d1 = update(TT.ppo_update, tg, 0.0)
    assert same_state(a0.state_dict(), a1.state_dict()) and same_state(c0.state_dict(), c1.state_dict())
    assert all(d0[k] == d1[k] for k in d0) and d1["loss_teacher"] == 0.0
    a2, c2, d2 = update(TT.ppo_update, tg, TT.TEACHER_WEIGHT)
    assert d2["loss_teacher"] > 0 and d1["teacher_ce"] == d2["teacher_ce"] > 0
    assert logp_best(a2) > logp_best(a1) + 1e-4, (logp_best(a2), logp_best(a1))
    assert abs(d1["teacher_ce"] + logp_best(actor)) < 1e-5, "teacher_ce is not -log pi(best) before the update"
    none = np.full_like(tg, -1)
    a3, _, d3 = update(TT.ppo_update, none, TT.TEACHER_WEIGHT)
    assert same_state(a0.state_dict(), a3.state_dict()) and d3["teacher_ce"] is None, "a term without goal ticks"


def test_teacher_resume_equals_uninterrupted():
    model, _ = TM.smoke_encoder()
    root = tmp("teacher_resume")
    arm = TT.ARMS["IPPO_T"]
    kw = dict(cfg=CFG, fold_id="MF1", seed=1, budget=96 * 4, hp=TINY, select_bundles=4)
    full = TT.train(arm, model, resume_path=root / "a.pkl", **kw)
    try:
        TT.train(arm, model, resume_path=root / "b.pkl", stop_after_update=2, **kw)
        raise AssertionError("did not stop")
    except PT.Interrupted:
        pass
    rest = TT.train(arm, model, resume_path=root / "b.pkl", **kw)
    for net in ("actor", "critic"):
        assert same_state(full[net].state_dict(), rest[net].state_dict()), net
    assert full["curve"] == rest["curve"] and full["best_update"] == rest["best_update"]
    drop = lambda x: {k: v for k, v in x.items() if not k.startswith("seconds")}
    assert [drop(x) for x in full["diagnostics"]] == [drop(x) for x in rest["diagnostics"]]
    try:
        TT.train(TT.ARMS["IPPO"], model, resume_path=root / "b.pkl", **kw)
        raise AssertionError("accepted another arm's resume state")
    except RuntimeError as ex:
        assert "another cell" in str(ex)
    shutil.rmtree(root)


# ── scoring, the cell and its checks ─────────────────────────────────────────────────────────────────────
def test_counting_evaluation_is_the_multifront_evaluation():
    model, _ = TM.smoke_encoder()
    r = TT.train(TT.ARMS["MAPPO_CF_T"], model, CFG, "MF1", 2, budget=96 * 2, hp=dict(TINY, n_evals=1), select_bundles=4)
    bundles = B.fixed_bundles("select", "MF1", P.FRESH + 2, 16, CFG)
    rows = EV.evaluate(r["actor"], bundles, r["bank"], CFG)
    rows2, goal = TC.evaluate_counting(r["actor"], bundles, r["bank"], CFG)
    assert _json(rows) == _json(rows2), "the counting pass plays differently from mf_evaluate"
    assert len(goal) == len(bundles) and all(np.shape(g) == (A, len(TC.COUNTS)) for g in goal)
    s = TC.goal_summary(goal)
    assert set(s) == {"DMZ", "LAN", "User", "Admin"} and sum(v["ticks"] for v in s.values()) > 0
    for v in s.values():
        if v["ticks"]:
            assert all(0.0 <= v[k] <= 1.0 for k in ("proposed_best", "executed_best", "engaged"))
            assert v["score_executed"] <= v["score_best"] + 1e-12 and v["executed_best"] <= 1.0
    el = [q for row in rows for q in row["streams"] if q["p1"] > 0]
    lost = sum(1 - q["protected"] for q in el)
    missed = sum(g[ag][0] - g[ag][5] for g in goal for ag in range(A))
    assert missed <= lost + 1e-9, "more unengaged goal ticks of unexposed attacks than goals reached"


def test_teacher_cell_and_its_checks():
    root = tmp("teacher_cell")
    d = CL.design_of({"budget": 192, "hp": CL.TINY_HP, "select_bundles": 4, "score_bundles": 8, "enc_home": str(TM.SMOKE)})
    c = ("MAPPO_CF_T", "MF1", 0)
    out = TC.run_cell(*c, "cpu", root, d)
    assert TC.cell_status(*c, root, d, require_actor=True) == "complete"
    assert TC.cell_status(*c, root, d, encoder_here=False) == "complete"
    assert out["score_bundles"] == {"split": "select", "uniform_seed": P.FRESH, "n": 8}
    assert out["teacher"]["weight"] == TT.TEACHER_WEIGHT and out["protocol_sha256"] == TC.protocol_sha()
    rp = TC.cell_dir(*c, root) / "result.json"
    keep = paths.read_json(rp)
    for change, why in ((lambda r: r["goal_answers"]["LAN"].update(ticks=r["goal_answers"]["LAN"]["ticks"] + 1),
                         "goal answers"),
                        (lambda r: r.update(arm="MAPPO_CF"), "another cell or design"),
                        (lambda r: r["score"]["P1"].update(value=r["score"]["P1"]["value"] + 0.1), "stored score")):
        r = paths.read_json(rp)
        change(r)
        paths.write_json(rp, r)
        st = TC.cell_status(*c, root, d)
        assert why in st, st
        paths.write_json(rp, keep)
    gz = TC.cell_dir(*c, root) / "goal_rows.json.gz"
    raw = gz.read_bytes()
    MC.write_gz(gz, [[[0.0] * len(TC.COUNTS)] * A] * 8)
    assert "goal_rows.json.gz changed" in TC.cell_status(*c, root, d)
    gz.write_bytes(raw)
    assert TC.cell_status(*c, root, d) == "complete"
    other = TC.cell_dir("MAPPO_CF", "MF1", 0, root)
    shutil.copytree(TC.cell_dir(*c, root), other)
    assert "another cell" in TC.cell_status("MAPPO_CF", "MF1", 0, root, d), "a teacher cell passed as the base arm"
    assert CL.cell_status("MAPPO_CF", "MF1", 0, root, d) != "complete", "a teacher cell passed as a pilot-1 cell"
    shutil.rmtree(root)


def test_teacher_reads_no_held_out_runs():
    model, _ = TM.smoke_encoder()

    def work():
        r = TT.train(TT.ARMS["MAPPO_CF_T"], model, CFG, "MF1", 0, budget=96, hp=dict(TINY, n_evals=1), select_bundles=4)
        TC.evaluate_counting(r["actor"], B.fixed_bundles("select", "MF1", P.FRESH, 8, CFG), r["bank"], CFG)
    TP.guarded(work)


# ── rule, protocol and identity ──────────────────────────────────────────────────────────────────────────
def test_teacher_rule_on_known_answers():
    pairs = [(f, s) for f in P.PILOT_FOLDS for s in P.DEV_SEEDS]

    def scores(dp1_m, e1_m, dp1_i=0.0, e1_i=1.0):
        out = {}
        for k, p in enumerate(pairs):
            out[("MAPPO_CF",) + p] = {"P1": 0.40, "E1": 11.0}
            out[("MAPPO_CF_T",) + p] = {"P1": 0.40 + dp1_m[k], "E1": 11.0 * e1_m}
            out[("IPPO",) + p] = {"P1": 0.38, "E1": 10.0}
            out[("IPPO_T",) + p] = {"P1": 0.38 + dp1_i, "E1": 10.0 * e1_i}
        return out
    ok = [0.03, 0.03, 0.03, 0.03, -0.01, 0.01]                     # mean +0.020, 5 of 6 positive
    d = TC.decide_teacher(scores(ok, 0.99), pairs)
    assert d["teacher_helps_eemarl"] and d["main_run_recommended"] and d["learners"]["MAPPO_CF"]["pairs_positive"] == 5
    assert not d["learners"]["IPPO"]["qualifies"]
    assert not TC.decide_teacher(scores(ok, 0.989), pairs)["teacher_helps_eemarl"], "E1 bar"
    low = [0.03, 0.03, 0.03, 0.03, -0.01, 0.0099]                  # mean just under +0.02
    assert not TC.decide_teacher(scores(low, 1.0), pairs)["teacher_helps_eemarl"], "dP1 bar"
    few = [0.10, 0.10, 0.10, -0.01, -0.01, -0.01]                  # mean +0.045, 3 of 6 positive
    assert not TC.decide_teacher(scores(few, 1.0), pairs)["teacher_helps_eemarl"], "pairs bar"
    d = TC.decide_teacher(scores([0.0] * 6, 1.0, 0.05, 1.0), pairs)
    assert d["learners"]["IPPO"]["qualifies"] and not d["teacher_helps_eemarl"], "an IPPO gain recommends nothing"
    g = d["mappo_cf_minus_ippo"]
    assert abs(g["without_teacher"]["mean_P1"] - 0.02) < 1e-12 and abs(g["with_teacher"]["mean_P1"] + 0.03) < 1e-12


def test_teacher_protocol_matches_the_code():
    p = paths.read_json(TC.PROTOCOL)
    pl = p["pilot"]
    assert p["teacher"]["weight"] == TT.TEACHER_WEIGHT and p["teacher"]["rule"] == TT.TEACHER_RULE
    assert pl["arms"] == list(TT.PILOT_ARMS) and pl["folds"] == list(P.PILOT_FOLDS) and pl["seeds"] == list(P.DEV_SEEDS)
    assert pl["score_bundles"] == CL.SCORE_BUNDLES and pl["select_bundles"] == B.SELECT_BUNDLES
    assert pl["budget_ticks"] == PT.BUDGET and pl["checkpoint_rule"] == PT.CHECKPOINT_RULE
    assert p["decision"]["rule"] == TC.RULE and p["decision"]["primary"] == TC.PRIMARY
    assert [list(x) for x in TC.LEARNERS] == p["decision"]["learners"]
    assert all(TT.ARMS[n].teacher == (TT.TEACHER_WEIGHT if n.endswith("_T") else 0.0) for n in TT.PILOT_ARMS)


def test_teacher_identity():
    model, rec = TM.smoke_encoder()
    sha = rec["checkpoint_sha256"]
    ids = {n: TT.run_identity(a, "MF1", 0, 96, TINY, CFG, 4, sha) for n, a in TT.ARMS.items()}
    assert len(set(ids.values())) == len(ids)
    base = {n: PT.run_identity(PT.ARMS[n], "MF1", 0, 96, TINY, CFG, 4, sha, None) for n in ("MAPPO_CF", "IPPO")}
    assert not set(ids.values()) & set(base.values()), "a teacher-pilot cell shares a pilot-1 identity"
    heavier = TT.TArm("MAPPO_CF_T", "MAPPO_CF", 2.0)
    assert TT.run_identity(heavier, "MF1", 0, 96, TINY, CFG, 4, sha) != ids["MAPPO_CF_T"]
    for bad in (("X", "MAPPO_CF_G", 1.0), ("X", "MAPPO_CF", -1.0), ("X", "nope", 1.0)):
        try:
            TT.TArm(*bad)
            raise AssertionError(f"accepted {bad}")
        except ValueError:
            pass
    TT.teacher_identity()
    orig = TT._disk_identity
    TT._disk_identity = lambda: "changed"
    try:
        TT.teacher_identity()
        raise AssertionError("a changed file was not noticed")
    except RuntimeError:
        pass
    finally:
        TT._disk_identity = orig


if __name__ == "__main__":
    for n in sys.argv[1:] or [n for n in dir() if n.startswith("test_")]:
        globals()[n]()
        print("PASS", n)
