"""Tests for pilot 5 (2026-12-18). Run:  python test_pilot.py   (any folder; about 1-2 minutes on CPU)."""
import copy
import gzip
import json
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
    assert m.ticks[0] == 3 and abs(m.rate(0) - 0.3) < 1e-12 and m.favourite(0) == (q, 5), (m.ticks, m.use)
    assert abs(s["partner_high_given_lure"] - 0.3) < 1e-12
    # RateMatched: same agent and class, per-tick rate 0.3, independent of the zone action
    env = _FakeEnv(zone, horizon=20000)
    rm = PT.Meter(PT.RateMatched(m, 11))
    rm.begin(0, env)
    for t in range(20000):
        env.t = t
        act = np.zeros(E.N_AGENTS, np.int64)
        act[z] = 3
        act[q2] = 2                                   # the policy's own partner choice is removed
        o = rm(0, env, act)
        assert all(int(o[i]) not in PT.HIGH for i in others if i != q) and int(o[q]) in (0, 5)
    assert abs(rm.rate(0) - 0.3) < 0.02, rm.rate(0)
    assert rm.favourite(0) == (q, 5)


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


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("PASS", name, flush=True)
