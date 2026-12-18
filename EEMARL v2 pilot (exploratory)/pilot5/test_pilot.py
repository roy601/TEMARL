"""Tests for pilot 5 (2026-12-18). Run:  python test_pilot.py   (any folder; about 1-2 minutes on CPU)."""
import copy
import gzip
import json
from functools import partial
from tempfile import TemporaryDirectory
from unittest.mock import patch
import shutil
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import torch

import pilot as PL                     # sets sys.path for EEMARL v.1 and changes the folder to it
import curriculum as CUR
import partner as PT
from eemarl import arms, cells
from eemarl.envs.env import E
from eemarl.envs.rules import PRIMARY
from eemarl.marl import trainer

TINY = dict(trainer.HP, n_envs=4, rollout_len=8, n_evals=4, ppo_epochs=1)
STEPS = 4 * 8 * 4                       # 4 updates


def _train(spec=None, resume=None, stop=None):
    arm = arms.get("NoHistory_MAPPO")
    cfg, rules = cells.config()
    fold = cells.fold_by_id("3_ssh_apt")
    va, _ = cells.eval_specs(fold, "val", 0, 2, cfg)
    original = trainer.VecEnv
    if spec is not None:
        n, _ = trainer.budget(STEPS, TINY)
        trainer.VecEnv = CUR.factory(dict(CUR.CONDITIONS[spec], ramp=CUR.RAMP, n_updates=n, rollout_len=TINY["rollout_len"]))
    try:
        return trainer.train(arm, None, cfg, cells.P.runs(fold, "train"), va, 0, STEPS, cells.data.W, cells.MAX_STEPS,
                             rules, "cpu", TINY, resume_path=resume, stop_after_update=stop)
    finally:
        trainer.VecEnv = original


def test_factor_schedule():
    assert CUR.factor(1, 250) == 0.0
    assert abs(CUR.factor(126, 250) - 1.0) < 1e-12 and CUR.factor(250, 250) == 1.0
    f = [CUR.factor(u, 250) for u in range(1, 251)]
    assert all(b >= a for a, b in zip(f, f[1:]))


def test_curriculum_parts():
    cfg, rules = cells.config()
    fold = cells.fold_by_id("3_ssh_apt")
    pool = E.ReplayPool(cells.P.runs(fold, "train"), seed=1, meta=E.scenario_metadata(cfg.goals))
    base = None
    for cond, (cost_on, exp_on) in {"neither": (False, False), "cost": (True, False),
                                    "exposure": (False, True), "both": (True, True)}.items():
        bank = trainer.M.HistoryBank(None, cells.data.W, "cpu", h_zero=True)
        spec = dict(CUR.CONDITIONS[cond], ramp=0.5, n_updates=4, rollout_len=2)
        v = CUR.CurriculumVecEnv(2, cfg, rules, trainer.EpisodeSource(pool, bank, borrow_share=0.0, seed=2), 64, None, spec=spec)
        base = v.base_costs
        e = v.envs[0]
        assert np.allclose(e.costs, 0 * base if cost_on else base), cond
        assert e.rules.dead_end_exposure == (0.0 if exp_on else PRIMARY.dead_end_exposure), cond
        for _ in range(2 * 3):                       # through update 3: factor (3-1)/2 = 1
            v.step(np.zeros((2, E.N_AGENTS), np.int64))
        v.step(np.zeros((2, E.N_AGENTS), np.int64))
        assert np.allclose(e.costs, base) and e.rules.dead_end_exposure == PRIMARY.dead_end_exposure, cond


def test_neither_equals_v1_training():
    a, b = _train(None), _train("neither")
    strip = lambda c: [{k: v for k, v in x.items() if k != "seconds"} for x in c]
    assert json.dumps(strip(a["curve"]), sort_keys=True, default=str) == json.dumps(strip(b["curve"]), sort_keys=True, default=str)
    sa, sb = a["actor"].state_dict(), b["actor"].state_dict()
    assert all(torch.equal(sa[k], sb[k]) for k in sa)
    assert trainer.VecEnv is not None and trainer.VecEnv.__name__ == "VecEnv"     # restored


def test_both_changes_training_and_restores():
    a, b = _train("neither"), _train("both")
    sa, sb = a["actor"].state_dict(), b["actor"].state_dict()
    assert not all(torch.equal(sa[k], sb[k]) for k in sa)
    assert trainer.VecEnv.__name__ == "VecEnv"


def test_resume_with_curriculum(tmp=Path(PL.HERE / "results_test_resume")):
    shutil.rmtree(tmp, ignore_errors=True)
    full = _train("both")
    try:
        _train("both", resume=tmp / "state.pkl", stop=2)
        raise AssertionError("expected an interruption")
    except trainer.Interrupted:
        pass
    resumed = _train("both", resume=tmp / "state.pkl")
    sa, sb = full["actor"].state_dict(), resumed["actor"].state_dict()
    assert all(torch.equal(sa[k], sb[k]) for k in sa), "resumed curriculum run differs"
    shutil.rmtree(tmp, ignore_errors=True)


class _FakeEnv:
    """Zone of the current command fixed; arbitrate drops the high response of agent `blocked` (if given)."""
    def __init__(self, zone, horizon=10, blocked=None):
        self.pending = -1
        self.t = 0
        self.blocked = blocked
        self.spec = types.SimpleNamespace(positions=[zone] * horizon, horizon=horizon)

    def arbitrate(self, a):
        a = np.array(a, copy=True)
        if self.blocked is not None and int(a[self.blocked]) in PT.HIGH:
            a[self.blocked] = 0
        return a


def test_partner_interventions():
    zone = next(iter(E.ZONE_AGENT))
    z = E.ZONE_AGENT[zone]
    others = [i for i in range(E.N_AGENTS) if i != z]
    q, q2 = others[0], others[1]
    env = _FakeEnv(zone)
    out = PT.PartnerRemoved()(0, env, np.array([5] * E.N_AGENTS))
    assert out[z] == 5 and all(out[i] == 0 for i in others)
    # Meter counts EXECUTED actions: q2's high is dropped by the budget, so only q counts
    env = _FakeEnv(zone, blocked=q2)
    m = PT.Meter()
    m.begin(0, env)
    for t in range(10):
        env.t = t
        act = np.zeros(E.N_AGENTS, np.int64)
        act[z] = 3
        act[q2] = 2                                   # proposed every tick, never executed
        if t in (2, 5, 7):
            act[q] = 5
        m(0, env, act)
    s = m.summary()
    assert m.rec[0]["ticks"] == 3 and abs(m.rate(0) - 0.3) < 1e-12 and m.favourite(0) == (q, 5), m.rec
    assert abs(s["partner_high_given_lure"] - 0.3) < 1e-12 and s["partner_agent_ticks_per_step"] == 0.3

    # Normal run with TWO partners in some ticks: rate 0.4, agent-ticks 0.6 per step, two classes
    env = _FakeEnv(zone)
    m = PT.Meter()
    m.begin(0, env)
    for t in range(10):
        env.t = t
        act = np.zeros(E.N_AGENTS, np.int64)
        act[z] = 3
        if t in (1, 4):
            act[q], act[q2] = 5, 2                    # two partners
        if t in (6, 8):
            act[q] = 5
        m(0, env, act)
    sm = m.summary()
    assert abs(m.rate(0) - 0.4) < 1e-12 and abs(sm["partner_agent_ticks_per_step"] - 0.6) < 1e-12
    assert sm["class_mix"] == {"2": 2 / 6, "5": 4 / 6}
    assert sm["set_mix"] == {f"{q}:5": 0.5, f"{q}:5|{q2}:2": 0.5} or sm["set_mix"] == {f"{q}:5": 0.5, f"{q2}:2|{q}:5": 0.5}

    # RateMatched copies the recorded partner sets: rate, agent-ticks, agent mix, class mix and partner cost match
    env = _FakeEnv(zone, horizon=20000)
    rm = PT.Meter(PT.RateMatched(m, 11))
    rm.begin(0, env)
    for t in range(20000):
        env.t = t
        act = np.zeros(E.N_AGENTS, np.int64)
        act[z] = 3
        act[others[2]] = 2                            # the policy's own partner choice is removed
        o = rm(0, env, act)
        assert int(o[others[2]]) == 0 and int(o[q]) in (0, 5) and int(o[q2]) in (0, 2)
    r = rm.summary()
    assert abs(rm.rate(0) - 0.4) < 0.02, rm.rate(0)
    assert abs(r["partner_agent_ticks_per_step"] - 0.6) < 0.03, r
    assert abs(r["class_mix"]["2"] - 1 / 3) < 0.02 and abs(r["partner_cost_per_step"] - 0.3) < 0.015, r
    assert r["replaced_partner_agents"] == 0

    # A recorded partner that is the zone agent now is replaced by a free non-zone agent, and counted
    env = _FakeEnv(zone)
    m2 = PT.Meter()
    m2.begin(0, env)
    env.spec.positions = [z2 for z2 in E.ZONE_AGENT if E.ZONE_AGENT[z2] == q] * 10   # attacker in q's zone
    act = np.zeros(E.N_AGENTS, np.int64)
    act[z] = 5
    m2(0, env, act)                                   # z is a partner here
    env = _FakeEnv(zone)
    rr = PT.RateMatched(m2, 3)
    rr.begin(0, env)
    assert z not in rr.p[0] and rr.p[0]["all"] == 1.0           # context never seen: episode-wide fallback
    o = rr(0, env, np.zeros(E.N_AGENTS, np.int64))
    st = rr.episode_stats(0)
    assert int(o[z]) == 0 and sum(int(o[i]) == 5 for i in others) == 1
    assert st["replaced_partner_agents"] == 1 and st["fallback_ticks"] == 1

    # Stratified by zone context: partner support recorded only while the attacker was in zone A is given only
    # in zone A (at the same rate), never in zone B. The episode-wide control spreads it over both.
    zA, zB = list(E.ZONE_AGENT)[:2]
    aA, aB = E.ZONE_AGENT[zA], E.ZONE_AGENT[zB]
    q3 = next(i for i in range(E.N_AGENTS) if i not in (aA, aB))
    env = _FakeEnv(zA, horizon=20)
    env.spec.positions = [zA] * 10 + [zB] * 10
    m3 = PT.Meter()
    m3.begin(0, env)
    for t in range(20):
        env.t = t
        act = np.zeros(E.N_AGENTS, np.int64)
        if t < 10 and t % 2 == 0:
            act[q3] = 2                                # partner high in half of the zone-A ticks
        m3(0, env, act)
    for strat, rate_a, rate_b in ((True, 0.5, 0.0), (False, 0.25, 0.25)):
        env = _FakeEnv(zA, horizon=40000)
        env.spec.positions = [zA] * 20000 + [zB] * 20000
        c = PT.Meter(PT.RateMatched(m3, 5, stratify=strat))
        c.begin(0, env)
        hits = {zA: 0, zB: 0}
        for t in range(40000):
            env.t = t
            o = c(0, env, np.zeros(E.N_AGENTS, np.int64))
            hits[env.spec.positions[t]] += int(o[q3]) == 2
        assert abs(hits[zA] / 20000 - rate_a) < 0.015 and abs(hits[zB] / 20000 - rate_b) < 0.015, (strat, hits)
        sm = c.summary()
        assert abs(sm["partner_high_rate"] - sm["expected_partner_high_rate"]) < 0.01, sm


TOL = json.loads(PL.CRITERIA.read_text())["partner_intervention"]["usage_tolerance"]


def _usage(agent_class_ticks, steps=100, ctx=None, inner=None):
    """A synthetic per-episode record list: agent_class_ticks = list of partner sets, one per partner tick."""
    rec = {"steps": steps, "ticks": 0, "agent_ticks": 0, "cost": 0.0, "use": {}, "set_use": {},
           "ctx_steps": {"0": steps} if ctx is None else ctx[0], "ctx_ticks": {}, "lure_steps": 0, "lure_with": 0,
           "other_steps": steps, "other_with": 0, "episode": 0}
    for st in agent_class_ticks:
        rec["ticks"] += 1
        rec["set_use"][PT._set_key(st)] = rec["set_use"].get(PT._set_key(st), 0) + 1
        for i, c in st:
            rec["use"][f"{i}:{c}"] = rec["use"].get(f"{i}:{c}", 0) + 1
            rec["agent_ticks"] += 1
            rec["cost"] += PT.COST[c]
    rec["ctx_ticks"] = {"0": rec["ticks"]} if ctx is None else ctx[1]
    if inner is not None:
        rec["inner"] = dict({"injected_agent_ticks": rec["agent_ticks"], "replaced_partner_agents": 0,
                             "fallback_ticks": 0, "expected_partner_high_ticks": float(rec["ticks"]),
                             "expected_partner_agent_ticks": float(rec["agent_ticks"]), "stratified": True}, **inner)
    return PT.usage_summary([rec])


def test_match_report_rejects_mismatches():
    normal = _usage([((1, 2),)] * 20)                                     # rate 0.2, agent 1, class 2
    same = _usage([((1, 2),)] * 21, inner={})
    assert PT.match_report(normal, same, TOL)["status"] == "matched"
    four = _usage([((1, 2),)] * 80, inner={})                             # fourfold support
    r = PT.match_report(normal, four, TOL)
    assert r["status"] == "unmatched" and any("partner_high_rate_abs" in x for x in r["reasons"])
    assert PT.match_report(normal, _usage([((0, 5),)] * 20, inner={}), TOL)["status"] == "unmatched"   # other agent+class
    r = PT.match_report(normal, _usage([((0, 2),)] * 20, inner={}), TOL)
    assert r["status"] == "unmatched" and any("agent_mix_tv" in x for x in r["reasons"])
    r = PT.match_report(normal, _usage([((1, 5),)] * 20, inner={}), TOL)
    assert any("class_mix_tv" in x for x in r["reasons"])
    for n in (17, 23):                                                   # 15% shortfall / surplus, both rejected
        r = PT.match_report(normal, _usage([((1, 2),)] * n, inner={}), TOL)
        assert r["status"] == "unmatched" and any("agent_ticks_per_step_rel" in x for x in r["reasons"]), (n, r)
    two = _usage([((1, 2), (3, 2))] * 10, inner={})                       # same agent-ticks, other joint sets
    r = PT.match_report(_usage([((1, 2),), ((3, 2),)] * 10), two, TOL)
    assert r["status"] == "unmatched" and any("set_mix_tv" in x for x in r["reasons"]), r
    r = PT.match_report(normal, _usage([((1, 2),)] * 20, inner={"fallback_ticks": 9}), TOL)
    assert r["status"] == "unmatched" and any("fallback_or_replacement_share" in x for x in r["reasons"])
    r = PT.match_report(normal, _usage([((1, 2),)] * 20, inner={"replaced_partner_agents": 9}), TOL)
    assert r["status"] == "unmatched"
    r = PT.match_report(normal, _usage([], inner={}), TOL)                # no support in the control: undefined
    assert r["status"] == "unmatched" and any("undefined" in x for x in r["reasons"])
    assert PT.match_report(_usage([]), _usage([], inner={}), TOL)["status"] == "not applicable"
    r = PT.match_report(normal, _usage([((1, 2),)] * 20), TOL)            # no expected usage recorded
    assert r["status"] == "unmatched" and any("achieved_vs_expected_rate_abs: undefined" in x for x in r["reasons"])
    ctx_n = _usage([((1, 2),)] * 20, ctx=({"0": 50, "2": 50}, {"0": 20}))
    ctx_c = _usage([((1, 2),)] * 20, ctx=({"0": 50, "2": 50}, {"0": 10, "2": 10}), inner={})
    r = PT.match_report(ctx_n, ctx_c, TOL)                               # same totals, other contexts
    assert r["status"] == "unmatched" and any("context_rate_abs" in x for x in r["reasons"]), r
    try:
        PT.match_report(normal, same, {k: v for k, v in TOL.items() if k != "set_mix_tv"})
        raise AssertionError("missing tolerance accepted")
    except ValueError:
        pass


def test_row_files_are_deterministic(tmp=Path(PL.HERE / "results_test_bytes")):
    import time
    shutil.rmtree(tmp, ignore_errors=True)
    rows = [{"a": 1, "b": [1.5, 2]}]
    h1 = PL._write_rows(tmp / "x.json.gz", rows)
    time.sleep(1.1)
    h2 = PL._write_rows(tmp / "y.json.gz", rows)
    assert h1 == h2 and PL.read_rows(tmp / "y.json.gz") == rows
    shutil.rmtree(tmp, ignore_errors=True)


def test_criteria_lock(tmp=Path(PL.HERE / "results_test_criteria")):
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir()
    crit = json.loads(PL.CRITERIA.read_text())
    crit["status"] = "DRAFT test fixture"
    f = tmp / "c.json"
    f.write_text(json.dumps(crit))
    try:
        PL.lock_criteria(tmp, f)
        raise AssertionError("a draft was accepted")
    except SystemExit:
        pass
    assert not (tmp / "CRITERIA_LOCK.json").exists()
    crit["status"] = "CONFIRMED by test"
    f.write_text(json.dumps(crit))
    PL.lock_criteria(tmp, f)
    PL.lock_criteria(tmp, f)                          # same file: fine
    crit["curriculum"]["min_P1_diff"] = 0.0           # changed after the first run
    f.write_text(json.dumps(crit))
    try:
        PL.lock_criteria(tmp, f)
        raise AssertionError("changed criteria were accepted")
    except SystemExit:
        pass
    shutil.rmtree(tmp, ignore_errors=True)


def test_verify_fails_on_missing_cells(tmp=Path(PL.HERE / "results_test_verify")):
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir()
    assert PL.main(["verify", "--root", str(tmp), "--only-block", "A"]) == 1
    P, st, n, _ = PL.status_report("A", tmp)
    assert n.get("missing", 0) == len(P) == 120
    shutil.rmtree(tmp, ignore_errors=True)


def test_stack_lock(tmp=Path(PL.HERE / "results_test_lock")):
    shutil.rmtree(tmp, ignore_errors=True)
    PL.lock_stack("cpu", tmp)
    PL.lock_stack("cpu", tmp)                         # same stack: fine
    lock = tmp / "RUN_STACK.json"
    d = json.loads(lock.read_text())
    d["stack"]["torch"] = "0.0"
    lock.write_text(json.dumps(d))
    try:
        PL.lock_stack("cpu", tmp)
        raise AssertionError("a different stack was accepted")
    except SystemExit:
        pass
    shutil.rmtree(tmp, ignore_errors=True)


def test_repeat_labels():
    cfg, _ = cells.config()
    fold = cells.fold_by_id("3_ssh_apt")
    sp, lab = PL.fresh_specs(cells.P.runs(fold, "val"), 0, 200, cfg, PL.FRESH_SEED)
    assert [x["repeat"] for x in lab] == list(range(200)) * len(cells.P.runs(fold, "val"))
    assert len({(x["run"], x["repeat"]) for x in lab}) == len(lab)


def test_identity_and_completion():
    ids = {c: PL.expected_identity(c, "NoHistory_MAPPO", "3_ssh_apt", 0) for c in CUR.CONDITIONS}
    assert len(set(ids.values())) == 4
    assert PL.expected_identity("both", "NoHistory_MAPPO", "3_ssh_apt", 1) != ids["both"]
    root = PL.HERE / "results_smoke"
    hp = dict(trainer.HP, n_envs=4, rollout_len=8, n_evals=2, ppo_epochs=1)
    kw = dict(root=root, env_steps=64, hp=hp, select_repeats=2, repeats=3)
    if not PL.complete("both", "NoHistory_MAPPO", "3_ssh_apt", 0, **kw):
        PL.run_cell("both", "NoHistory_MAPPO", "3_ssh_apt", 0, "cpu", **kw)
    assert PL.complete("both", "NoHistory_MAPPO", "3_ssh_apt", 0, **kw)
    assert not PL.complete("cost", "NoHistory_MAPPO", "3_ssh_apt", 0, **kw)          # other condition
    assert not PL.complete("both", "NoHistory_MAPPO", "3_ssh_apt", 0, root=root, env_steps=64, hp=hp)  # other design
    d = PL.cell_dir("both", "NoHistory_MAPPO", "3_ssh_apt", 0, root)
    f = d / "rows_val_normal.json.gz"
    keep = f.read_bytes()
    rows = json.loads(gzip.decompress(keep))
    assert sorted({(r["run"], r["repeat"]) for r in rows}) == sorted((r["run"], r["repeat"]) for r in rows)
    rows[0]["dwell"] += 1
    f.write_bytes(gzip.compress(json.dumps(rows).encode()))
    assert not PL.complete("both", "NoHistory_MAPPO", "3_ssh_apt", 0, **kw)          # tampered rows
    f.write_bytes(keep)
    assert PL.complete("both", "NoHistory_MAPPO", "3_ssh_apt", 0, **kw)
    # a cell from another device/software stack is not complete against the lock
    res = json.loads((d / "result.json").read_text())
    assert PL.complete("both", "NoHistory_MAPPO", "3_ssh_apt", 0, stack=res["stack"], **kw)
    assert not PL.complete("both", "NoHistory_MAPPO", "3_ssh_apt", 0, stack=dict(res["stack"], torch="0.0"), **kw)
    # result.json must list exactly the four episode files
    keep_res = (d / "result.json").read_text()
    del res["hashes"]["rows_train_greedy"]
    (d / "result.json").write_text(json.dumps(res))
    assert PL.cell_status("both", "NoHistory_MAPPO", "3_ssh_apt", 0, **kw).startswith("invalid: not exactly")
    (d / "result.json").write_text(keep_res)
    # same_outputs compares decoded rows and tensors
    assert PL.same_outputs(d, d) == (True, True)


def _smoke_cell():
    root = PL.HERE / "results_smoke"
    hp = dict(trainer.HP, n_envs=4, rollout_len=8, n_evals=2, ppo_epochs=1)
    kw = dict(root=root, env_steps=64, hp=hp, select_repeats=2, repeats=3)
    if not PL.complete("both", "NoHistory_MAPPO", "3_ssh_apt", 0, **kw):
        PL.run_cell("both", "NoHistory_MAPPO", "3_ssh_apt", 0, "cpu", **kw)
    return PL.cell_dir("both", "NoHistory_MAPPO", "3_ssh_apt", 0, root), kw


def test_summary_decisions(tmp=Path(PL.HERE / "results_test_summary")):
    """Exercise report decisions with deterministic, known inputs for all 270 cells."""
    un = _usage([((1, 2),)] * 20)
    matched = _usage([((1, 2),)] * 20, inner={})
    base = {"val_fresh": {part: {} for part in PL.PARTS}}
    base["val_fresh"]["partner_usage"] = {
        "normal": un, "partner_removed": _usage([]),
        "rate_matched": matched, "rate_matched_episode": matched,
    }
    unmatched = dict(matched, partner_high_rate=un["partner_high_rate"] - 0.1,
                     expected_partner_high_rate=un["partner_high_rate"] - 0.1)
    E1 = {("neither", PL.MAIN_ARM): 5.0, ("cost", PL.MAIN_ARM): 5.0, ("exposure", PL.MAIN_ARM): 5.0,
          ("both", PL.MAIN_ARM): 6.0, ("both", "allpos_IPPO"): 5.0}
    P1 = {("neither", PL.MAIN_ARM): 0.10, ("both", PL.MAIN_ARM): 0.30, ("both", "allpos_IPPO"): 0.30}

    def partner(c, arm, s):
        """(usage of the zone-stratified control, E1 gap, chains higher) per group and seed."""
        if (c, arm) == ("both", PL.MAIN_ARM):
            return (matched if s < 4 else unmatched), 2.0, True          # 8 of 10 cells pass at matched usage
        if (c, arm) == ("neither", PL.MAIN_ARM):
            return (matched if s < 2 else unmatched), (2.0 if s < 4 else 0.0), True   # 4 pass + 4 gap unmatched
        return matched, 0.0, False

    shutil.rmtree(tmp, ignore_errors=True)
    P = PL.plan()
    for _, c, arm, f, s in P:
        r = copy.deepcopy(base)
        r.update(condition=c, arm=arm, fold=f, seed=s, scenario="S" + f[0])
        e1, p1 = E1.get((c, arm), 4.0), P1.get((c, arm), 0.2)
        use, gap, chains = partner(c, arm, s)
        for part in PL.PARTS:
            r["val_fresh"][part].update(E1=e1, P1=p1, cost=1.0, lure_chains=1.0)
        r["val_fresh"]["rate_matched"].update(E1=e1 - gap, lure_chains=0.5 if chains else 1.0)
        r["val_fresh"]["partner_usage"]["rate_matched"] = use
        d = PL.cell_dir(c, arm, f, s, tmp)
        d.mkdir(parents=True)
        (d / "result.json").write_text(json.dumps(r))
    real = PL.status_report
    PL.status_report = lambda only_block=None, root=None, require_actor=False: (
        P, {(c, a, f, s): "complete" for _, c, a, f, s in P}, {"complete": len(P)}, 0)
    try:
        out = PL.summary(tmp)
    finally:
        PL.status_report = real
    d = out["decisions"]
    assert d["curriculum"] == "PASS", d
    assert d["MAPPO vs IPPO E1 (descriptive)"].startswith("mean +1.000; MAPPO higher in 6/6 folds, lower in 0; consistent sign"), d
    assert "no consistent sign" in d["MAPPO vs IPPO P1 (descriptive)"], d
    assert d[f"partner intervention both/{PL.MAIN_ARM}"].startswith(
        "zone-stratified partner intervention lowered E1/P1 at matched realised usage in 8/10 cells"), d
    assert d[f"partner intervention neither/{PL.MAIN_ARM}"].startswith(
        "partner intervention lowered E1/P1, but usage was not matched in 4 of those cells"), d
    assert d[f"partner intervention cost/{PL.MAIN_ARM}"] == "not shown", d
    v = out["partner_tests_S3"][f"both/{PL.MAIN_ARM}"]
    assert (v["cells_usage_matched"], v["cells_usage_unmatched"], v["cells"]) == (8, 2, 10)
    assert v["unmatched_reasons"] == {"partner_high_rate_abs": 2}, v["unmatched_reasons"]
    c = out["contrasts"][f"both - neither ({PL.MAIN_ARM}) P1"]
    assert c["pairs"] == 30 and abs(c["mean_diff"] - 0.2) < 1e-12 and c["folds_better"] == 6
    assert "NOT locked" in out["criteria_source"]
    assert (tmp / "SUMMARY.md").exists()
    for f in list(PL.FOLDS):                     # curriculum gain below the threshold -> FAIL
        for s in PL.SEEDS:
            p = PL.cell_dir("both", PL.MAIN_ARM, f, s, tmp) / "result.json"
            r = json.loads(p.read_text())
            r["val_fresh"]["normal"]["P1"] = 0.15
            p.write_text(json.dumps(r))
    PL.status_report = lambda only_block=None, root=None, require_actor=False: (
        P, {(c, a, f, s): "complete" for _, c, a, f, s in P}, {"complete": len(P)}, 0)
    try:
        assert PL.summary(tmp)["decisions"]["curriculum"] == "FAIL"
    finally:
        PL.status_report = real
    shutil.rmtree(tmp, ignore_errors=True)


def test_integrity_tampering(tmp=Path(PL.HERE / "results_test_tamper")):
    """Each tampering is re-hashed into result.json, so the hash check passes and the deeper checks must catch it."""
    src, kw = _smoke_cell()
    status = lambda **extra: PL.cell_status("both", "NoHistory_MAPPO", "3_ssh_apt", 0, **dict(kw, root=tmp, **extra))
    dest = PL.cell_dir("both", "NoHistory_MAPPO", "3_ssh_apt", 0, tmp)

    def fresh():
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.copytree(src, dest)
        return json.loads((dest / "result.json").read_text())

    def put(name, rows, res):
        res["hashes"][name] = PL._write_rows(dest / f"{name}.json.gz", rows)
        (dest / "result.json").write_text(json.dumps(res))

    res = fresh()
    assert status() == "complete"
    res["val_fresh"]["normal"]["E1"] = 999999.0                       # aggregate only
    (dest / "result.json").write_text(json.dumps(res))
    assert status() == "invalid: stored val_fresh.normal differs from its episode rows", status()
    res = fresh()
    res["val_fresh"]["partner_usage"]["rate_matched"]["partner_high_rate"] = 0.5
    (dest / "result.json").write_text(json.dumps(res))
    assert "partner_usage.rate_matched differs" in status()
    res = fresh()
    res["train_greedy"]["P1"] = -1.0
    (dest / "result.json").write_text(json.dumps(res))
    assert "train_greedy differs" in status()

    cases = {
        "episode contents": lambda rows: rows[0].update(dwell=rows[0]["dwell"] + 1),
        "duplicated repeat": lambda rows: rows[1].update(repeat=rows[0]["repeat"]),
        "missing repeat": lambda rows: rows.pop(),
        "wrong run": lambda rows: rows[0].update(run="not_a_run"),
        "non-finite": lambda rows: rows[0].update(cost=None),
        "out of range": lambda rows: rows[0].update(protected=2.0),
        "missing field": lambda rows: rows[0].pop("depth"),
    }
    for name, fn in cases.items():
        res = fresh()
        rows = PL.read_rows(dest / "rows_val_normal.json.gz")
        fn(rows)
        put("rows_val_normal", rows, res)
        st = status()
        assert st.startswith("invalid:") and "rows_val_normal" in st or "differs" in st, (name, st)
    res = fresh()                                                     # training rows checked against training runs
    rows = PL.read_rows(dest / "rows_train_greedy.json.gz")
    rows[0]["run"] = PL.read_rows(dest / "rows_val_normal.json.gz")[0]["run"]
    put("rows_train_greedy", rows, res)
    assert "rows_train_greedy" in status()
    res = fresh()                                                     # usage record of another episode
    recs = PL.read_rows(dest / "usage_val_rate_matched.json.gz")
    recs[0], recs[1] = recs[1], recs[0]
    put("usage_val_rate_matched", recs, res)
    assert "does not belong to episode" in status(), status()
    res = fresh()                                                     # truncated file
    raw = (dest / "rows_val_normal.json.gz").read_bytes()[:40]
    (dest / "rows_val_normal.json.gz").write_bytes(raw)
    res["hashes"]["rows_val_normal"] = PL.paths.sha_file(dest / "rows_val_normal.json.gz")
    (dest / "result.json").write_text(json.dumps(res))
    assert "cannot be decoded" in status(), status()
    res = fresh()                                                     # result.json of another cell
    res["seed"] = 1
    (dest / "result.json").write_text(json.dumps(res))
    assert "another cell" in status()
    res = fresh()                                                     # result.json not readable
    (dest / "result.json").write_text("{ truncated")
    assert status().startswith("invalid: result.json cannot be read")
    for malformed in ([], None, "unexpected"):
        (dest / "result.json").write_text(json.dumps(malformed))
        assert status() == "invalid: result.json must contain an object"
    res = fresh()
    res["hashes"] = None
    (dest / "result.json").write_text(json.dumps(res))
    assert status().startswith("invalid:")
    res = fresh()                                                     # actor required
    assert status(require_actor=True) == "complete"
    (dest / "actor.pt").unlink()
    assert status() == "complete" and status(require_actor=True) == "invalid: actor.pt missing or changed"
    shutil.rmtree(tmp, ignore_errors=True)


def test_worker_repairs_incomplete_cells():
    """Exercise the production skip/retry path with a small real CPU cell."""
    budget = dict(env_steps=64, hp=dict(TINY, n_evals=2), repeats=3, select_repeats=2)
    with TemporaryDirectory() as folder:
        root = Path(folder)
        stack = PL.lock_stack("cpu", root)
        args = ("both", "NoHistory_MAPPO", "3_ssh_apt", 0)
        job = ("A", *args, "cpu", folder)
        dest = PL.cell_dir(*args, root)
        with patch.object(PL, "cell_status", partial(PL.cell_status, **budget)), patch.object(
                PL, "run_cell", partial(PL.run_cell, **budget)):
            assert PL._job(job)[0] == "done"
            (dest / "actor.pt").unlink()
            assert PL._job(job)[0] == "done"
            assert PL.cell_status(*args, root, stack=stack, require_actor=True) == "complete"
            (dest / "result.json").write_text("[]")
            assert PL._job(job)[0] == "done"
            assert PL._job(job)[0] == "skip"


def test_resume_state_of_other_stack_is_discarded(tmp=Path(PL.HERE / "results_test_resume_stack")):
    shutil.rmtree(tmp, ignore_errors=True)
    hp = dict(trainer.HP, n_envs=4, rollout_len=8, n_evals=2, ppo_epochs=1)
    kw = dict(root=tmp, env_steps=4 * 32, hp=hp, select_repeats=2, repeats=3)
    try:
        PL.run_cell("both", "NoHistory_MAPPO", "3_ssh_apt", 0, "cpu", stop_after_update=2, **kw)
        raise AssertionError("expected an interruption")
    except trainer.Interrupted:
        pass
    d = PL.cell_dir("both", "NoHistory_MAPPO", "3_ssh_apt", 0, tmp) / "resume"
    assert (d / "state.pkl").exists()
    seen = {}
    original = trainer.train

    def probe(*a, **k):
        seen["resume_exists"] = Path(k["resume_path"]).exists()
        raise KeyboardInterrupt

    for marker_stack, expect in ((None, True), ("torch", False)):
        m = json.loads((d / "pilot_identity.json").read_text())
        if marker_stack:
            m["stack"][marker_stack] = "0.0"
            (d / "pilot_identity.json").write_text(json.dumps(m))
        trainer.train = probe
        try:
            PL.run_cell("both", "NoHistory_MAPPO", "3_ssh_apt", 0, "cpu", **kw)
        except KeyboardInterrupt:
            pass
        finally:
            trainer.train = original
        assert seen["resume_exists"] is expect, (marker_stack, seen)
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("PASS", name, flush=True)
