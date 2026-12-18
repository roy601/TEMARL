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
    def __init__(self, zone, horizon=10):
        self.pending = -1
        self.t = 0
        self.spec = types.SimpleNamespace(positions=[zone] * horizon, horizon=horizon)


def test_partner_interventions():
    zone = next(iter(E.ZONE_AGENT))
    z = E.ZONE_AGENT[zone]
    env = _FakeEnv(zone)
    a = np.array([5] * E.N_AGENTS)
    out = PT.PartnerRemoved()(0, env, a)
    assert out[z] == 5 and all(out[i] == 0 for i in range(E.N_AGENTS) if i != z)
    rec = PT.Recorder()
    rec.begin(0, env)
    q = next(i for i in range(E.N_AGENTS) if i != z)
    for t in range(10):
        env.t = t
        act = np.zeros(E.N_AGENTS, np.int64)
        act[z] = 3
        if t in (2, 5, 7):
            act[q] = 2
        rec(0, env, act)
    s = rec.summary()
    assert rec.ticks[0] == 3 and abs(s["partner_high_given_lure"] - 0.3) < 1e-12
    rt = PT.RandomTiming(rec, 11)
    rt.begin(0, env)
    placed = 0
    for t in range(10):
        env.t = t
        act = np.zeros(E.N_AGENTS, np.int64)
        act[z] = 3
        act[(q + 1) % E.N_AGENTS if (q + 1) % E.N_AGENTS != z else (q + 2) % E.N_AGENTS] = 5
        o = rt(0, env, act)
        placed += sum(int(o[i]) in PT.HIGH for i in range(E.N_AGENTS) if i != z)
        assert all(int(o[i]) not in PT.HIGH or i == q or i == z for i in range(E.N_AGENTS))
    assert placed == 3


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
