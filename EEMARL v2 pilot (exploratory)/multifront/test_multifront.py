# -*- coding: utf-8 -*-
"""Checks of the multi-front pilot. Every check compares the code with an independent computation or a hand-made
case. Run all: `python multifront.py selftest` (or one: `python test_multifront.py test_folds`)."""
from __future__ import annotations

import copy
import pickle
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import torch

import mf_actor as ACT
import mf_adapter as D
import mf_bundles as B
import mf_encoders as X
import mf_evaluate as EV
import mf_folds as MF
import mf_rollout as R
import mf_train as T
from mf_common import A, AC, AD, E, H_DIM, HERE, M, N_SLOTS, NA, S, WORLD, cells, paths, trainer

SMOKE = paths.RESULTS / "multifront_smoke"
CFG, _ = cells.config()
TINY = dict(T.HP, n_envs=6, rollout_len=16, ppo_epochs=2, n_evals=2)


def smoke_encoder(fold="MF1", seed=0):
    """A real but barely trained encoder (record says SMOKE ONLY); shared by the checks."""
    from pool import single_writer
    import time
    for _ in range(600):
        try:
            with single_writer(SMOKE / f"lock_{fold}_{seed}"):
                X.ensure(fold, seed, "cpu", SMOKE, max_updates=64)
            break
        except RuntimeError as ex:
            if "Another training process" not in str(ex):
                raise
            time.sleep(0.2)
    return X.load(fold, seed, "cpu", SMOKE)


def make_vec(n=5, arm="MAPPO_CF", seed=0, noisy=True, bias=0.0):
    model, _ = smoke_encoder()
    actor, critic, *_ = T.build(T.ARMS[arm], model, seed, "cpu", TINY)
    if noisy:                                        # an actor that really reacts to announcements
        g = torch.Generator().manual_seed(9)
        with torch.no_grad():
            for p in (actor.listen[-1].weight, actor.head.inner[-1].weight):
                p.add_(0.5 * torch.randn(p.shape, generator=g))
            for p in critic.parameters():
                p.add_(0.05 * torch.randn(p.shape, generator=g))
    bank = M.HistoryBank(model, cells.data.W, "cpu")
    from eemarl.fusion.reliability import RecentError
    src = B.TrainBundles("MF1", seed, CFG, bank, 0.2)
    return actor, critic, bank, R.VecFronts(n, CFG, src, RecentError.from_actor(actor))


# ── data ─────────────────────────────────────────────────────────────────────────────────────────────────
def test_folds():
    seen = []
    for f in MF.FOLDS:
        p = MF.parts(MF.fold_index(f))
        s = {k: [r for ids in g.values() for r in ids] for k, g in p.items()}
        assert not (set(s["train"]) & set(s["select"]) or set(s["train"]) & set(s["eval"])
                    or set(s["select"]) & set(s["eval"])), f
        assert all(len(g[z]) >= 1 for g in p.values() for z in (1, 2, 3)), "a target zone is missing"
        assert len(p["train"][2]) >= 3 and len(p["train"][3]) >= 3
        seen += s["eval"]
        enc = MF.encoder_fold(f)
        used = {r["run"] for r in enc["_steps"]}
        assert not used & set(s["eval"]) and set(enc["val_runs"]) == set(s["select"]) and enc["test_runs"] == []
        assert set(s["train"]) | {"4", "5"} == set(enc["train_runs"]) and used == set(enc["train_runs"]) | set(enc["val_runs"])
    usable = [r for ids in MF.groups().values() for r in ids]
    assert sorted(seen) == sorted(usable) and len(usable) == 32, "every usable run is evaluated exactly once"
    meta = E.scenario_metadata(MF.GOALS)
    for z, ids in MF.groups().items():
        for r in ids:
            run = MF.all_runs()[r]
            assert meta[run["scenario"]]["target"] == z and meta[run["scenario"]]["p1"]
            assert any(g and p == E.POSITIONS[z] for g, p in zip(run["goal"], run["positions"])), "goal never in target zone"


def test_schedules_use_recorded_zones_only():
    tri = B.triples("train", "MF2")
    for runs in tri[:: len(tri) // 6]:
        z = [B.zone_codes(r) for r in runs]
        got = B.aligned_schedules(runs)

        def overlap(off):                            # direct count, tick by tick
            three = two = 0
            for t in range(120):
                n = len({q[t - o] for q, o in zip(z, off) if 0 <= t - o < len(q)} & {1, 2, 3, 4})
                three, two = three + (n >= 3), two + (n >= 2)
            return three, two
        grid = [(a, b, c) for a in range(21) for b in range(21) for c in range(21) if min(a, b, c) == 0]
        assert len(grid) == 1261
        val = {o: overlap(o) for o in grid[::7] + list(got)}
        best3 = max(v[0] for v in val.values())
        kept = [val[o] for o in got]
        assert min(k[0] for k in kept) >= 0.9 * best3
        assert min(k[1] for k in kept) >= 0.9 * max(k[1] for k in kept)
        changed = [dict(r, commands=[(0,)] * len(r["commands"]), goal=[False] * len(r["goal"])) for r in runs]
        assert B.aligned_schedules(changed) == got, "schedules may not depend on commands or goals"


class Bank:
    """Marks every history table with its run, so that a wrong table is visible."""
    model = None

    def table(self, sp):
        v = np.zeros((sp.horizon + 1, H_DIM), np.float32)
        v[1:] = (B.run_code(sp.run_id) % 997) + 1.0
        return v


def test_training_bundles():
    fold = "MF3"
    p = MF.parts(MF.fold_index(fold))["train"]
    train = {r for ids in p.values() for r in ids}
    a, b = B.TrainBundles(fold, 4, CFG, Bank(), 0.2), B.TrainBundles(fold, 4, CFG, Bank(), 0.2)
    c = B.TrainBundles(fold, 5, CFG, Bank(), 0.2)
    n_bor, orders, differ = 0, set(), 0
    for _ in range(300):
        x, tb, bor = a.next()
        y, _, bor2 = b.next()
        w, _, _ = c.next()
        assert x.key == y.key and bor == bor2 and all(np.array_equal(s.u, q.u) for s, q in zip(x.specs, y.specs))
        differ += x.key != w.key
        ids = [s.run_id for s in x.specs]
        assert len(set(ids)) == 3 and set(ids) <= train
        zones = [s.target for s in x.specs]
        assert sorted(zones) == [1, 2, 3]
        orders.add(tuple(zones))
        back = {s.target: o for s, o in zip(x.specs, x.offsets)}
        runs = [MF.all_runs()[next(s.run_id for s in x.specs if s.target == z)] for z in (1, 2, 3)]
        assert tuple(back[z] for z in (1, 2, 3)) in B.aligned_schedules(runs)
        for s, t, f in zip(x.specs, tb, bor):
            own = (B.run_code(s.run_id) % 997) + 1.0
            others = [(B.run_code(i) % 997) + 1.0 for i in ids]
            assert (t[1, 0] == own) if not f else (t[1, 0] not in others), "partner history or wrong table"
            n_bor += f
    assert len(orders) == 6 and differ > 290 and 0.13 < n_bor / 900 < 0.27


def test_fixed_bundles():
    for split in ("select", "eval"):
        ids = {r for v in MF.parts(MF.fold_index("MF5"))[split].values() for r in v}
        x, y = (B.fixed_bundles(split, "MF5", 2, 120, CFG) for _ in range(2))
        z = B.fixed_bundles(split, "MF5", 3, 120, CFG)
        assert len(x) == 120 and [b.key for b in x] == [b.key for b in y]
        assert all(np.array_equal(p.u, q.u) for b, c in zip(x, y) for p, q in zip(b.specs, c.specs))
        assert not any(np.array_equal(b.specs[0].u, c.specs[0].u) for b, c in zip(x, z)), "seeds share draws"
        assert {i for b in x for i in b.key["runs"]} == ids
        assert all(tuple(b.offsets) in B.aligned_schedules([MF.all_runs()[i] for i in b.key["runs"]]) for b in x)
    s = B.fixed_bundles("eval", "MF5", 2, 120, CFG, "staggered")
    assert max(max(b.offsets) for b in s) <= 8 and min(min(b.offsets) for b in s) == 0
    assert len({b.offsets for b in s}) > 60
    a, b = B.fixed_bundles("select", "MF1", 0, 120, CFG), B.fixed_bundles("eval", "MF5", 0, 120, CFG)
    assert not any(np.array_equal(p.specs[0].u, q.specs[0].u) for p in a[:20] for q in b[:20])


# ── world ────────────────────────────────────────────────────────────────────────────────────────────────
def test_adapter_is_the_frozen_simulator():
    """Same rewards, outcomes and arrays as the frozen simulator and adapter driven by the same responses."""
    rng = np.random.default_rng(3)
    bank = Bank()
    lost = 0
    for b in B.fixed_bundles("select", "MF1", 1, 40, CFG):
        tables = [bank.table(s) for s in b.specs]
        x, y = D.FrontAdapter(CFG), AD.Adapter(CFG, WORLD)
        raw = S.ConcurrentEnv(CFG, WORLD)
        x.reset(b, tables), y.reset(b, tables), raw.reset(b.specs, b.offsets)
        while not x.done:
            a = np.where(rng.random(4) < 0.4, rng.choice([2, 5]), rng.integers(0, 6, 4))
            before = [s.objective for s in raw.streams]
            assert x.executed(a.tolist()) == raw.arbitrate(a).tolist()
            r1, d1, _, n1 = x.step(a)
            r2, d2, _, n2 = y.step(a)
            r3, d3, _ = raw.step(a)
            new = sum(s.objective and not q for s, q in zip(raw.streams, before))
            lost += new
            assert r2 == r3 and abs(r1 - (r3 - 5.0 * new)) < 1e-12 and d1 == d2 == d3 and n1 == n2
            for k in ("local", "h", "mask", "sighted", "recent", "glob"):
                assert np.array_equal(getattr(x, k), getattr(y, k)), k
            assert np.array_equal(x.critic_input(False), y.critic_input(False))
            c = x.critic_input(True)
            assert c.shape == (4, D.CENTRAL_CRITIC_DIM) and np.array_equal(c[:, :AD.critic_dim(True)], y.critic_input(True))
            assert np.array_equal(c[:, AD.critic_dim(True):AD.critic_dim(True) + AD.LOCAL2_DIM - 4], x.local[:, 4:])
        rx, ry = x.row(), y.row()
        assert rx == ry and rx["env_reward"] == raw.st["reward"], "the training penalty may not reach the metrics"
    assert lost > 30


def test_speaking_order():
    rng = np.random.default_rng(5)
    b = B.fixed_bundles("select", "MF2", 1, 20, CFG)
    moved = 0
    for q in b:
        x = D.FrontAdapter(CFG)
        x.reset(q, [None] * 3)
        while not x.done:
            o, T_ = x.speaking_order(), x.env.T
            assert sorted(o) == [0, 1, 2, 3]
            seen = {AD.E.ZONE_AGENT.get(s.zone) for s in x.env.active()} | \
                   {AD.E.ZONE_AGENT.get(s.pending) for s in x.env.active() if s.pending >= 0}
            busy = [i in seen for i in o]
            assert busy == sorted(busy, reverse=True), "a quiet zone spoke before an attacked one"
            for group in ([i for i in o if i in seen], [i for i in o if i not in seen]):
                assert group == sorted(group, key=lambda i: (i - T_) % 4)
            moved += o != [0, 1, 2, 3]
            x.step(rng.integers(0, 6, 4))
    assert moved > 100


def test_future_commands_never_reach_the_actor():
    runs = B.triples("select", "MF1")[0]
    model, _ = smoke_encoder()
    rng = np.random.default_rng(0)
    base = [B.keyed_spec(r, 1, 0, 0, CFG) for r in runs]
    from dataclasses import replace
    cut = 6
    other = [replace(s, commands=s.commands[:cut] + tuple((1,) for _ in s.commands[cut:])) for s in base]
    out = []
    for specs in (base, other):
        bank = M.HistoryBank(model, cells.data.W, "cpu")
        x = D.FrontAdapter(CFG)
        x.reset(B.Bundle(tuple(specs), (0, 0, 0)), [bank.table(s) for s in specs])
        log = []
        for t in range(cut + 1):
            log.append((x.local.copy(), x.h.copy(), x.mask.copy(), x.sighted.copy(), x.speaking_order()))
            if t < cut:
                x.step(np.zeros(4, int))
        out.append(log)
    for p, q in zip(*out):
        assert all(np.array_equal(i, j) for i, j in zip(p[:4], q[:4])) and p[4] == q[4]


# ── actor ────────────────────────────────────────────────────────────────────────────────────────────────
def test_untrained_actor_is_the_old_actor():
    model, _ = smoke_encoder()
    torch.manual_seed(0)
    new = ACT.AnnounceActor()
    new.configure_reliability(model)
    old = AC.TwoStreamGatedActor(True)
    sd = {k.replace("head.inner.", "head."): v for k, v in new.state_dict().items() if not k.startswith("listen.")}
    old.load_state_dict(sd)
    n = 50
    x = (torch.randn(n, AD.LOCAL2_DIM), torch.randn(n, 3, H_DIM), (torch.rand(n, 3) > .4).float(), (torch.rand(n, 3) > .5).float())
    rec, heard = torch.rand(n, 3), torch.rand(n, ACT.ANN_DIM)
    a, ga = old(*x, recent=rec, return_gate=True)
    base, f, gb = new.encode(*x, rec)
    assert torch.equal(a, base) and torch.equal(ga, gb) and torch.equal(new(*x, recent=rec, heard=heard), a)
    torch.nn.init.normal_(new.listen[-1].weight)
    y1, y2 = new(*x, recent=rec, heard=heard), new(*x, recent=rec, heard=torch.zeros_like(heard))
    assert not torch.allclose(y1, y2)
    new.listens = False
    assert torch.equal(new(*x, recent=rec, heard=heard), y2), "the silent arm still hears something"


def _slow_decide(actor, base, f, order, u, forced=None):
    """One tick, one honeypot at a time, plain Python. forced: {honeypot: response}."""
    said, act = {}, {}
    for i in order:
        w = torch.zeros(A, 1 + NA)
        for j, r in said.items():
            w[j, 0], w[j, 1 + r] = 1.0, 1.0
        p = torch.softmax(actor.respond(base[i:i + 1], f[i:i + 1], w.reshape(1, -1)), -1)[0]
        c, r = 0.0, NA - 1
        for k in range(NA - 1):
            c += float(p[k])
            if float(u[i]) < c:
                r = k
                break
        act[i] = said[i] = forced[i] if forced and i in forced else r
    return [act[i] for i in range(A)]


def test_announcements_and_counterfactual_responses():
    for listens in (True, False):
        actor, _, _, vec = make_vec(8)
        actor.listens = listens
        rng = np.random.default_rng(1)
        checked = changed = 0
        for _ in range(12):
            n = len(vec.envs)
            L = EV.EV0.actor_tensors(vec.envs, "cpu")
            with torch.no_grad():
                base, f, _ = actor.encode(*L)
            base, f = base.reshape(n, A, -1), f.reshape(n, A, -1)
            order, u = torch.as_tensor(vec.orders()), torch.rand(n, A)
            act, logits, heard = ACT.decide(actor, base, f, order, u)
            for e in range(n):
                assert act[e].tolist() == _slow_decide(actor, base[e], f[e], order[e].tolist(), u[e])
                said = set()
                for i in order[e].tolist():
                    w = heard[e, i].reshape(A, 1 + NA)
                    assert {j for j in range(A) if w[j, 0]} == said and float(w[i].abs().sum()) == 0
                    assert all(w[j, 1 + int(act[e, j])] == 1 and w[j].sum() == 2 for j in said)
                    said.add(i)
            te, ti, joint = ACT.counterfactuals(actor, base, f, order, u, act, heard)
            assert sorted(zip(te.tolist(), ti.tolist())) == [(e, i) for e in range(n) for i in range(A) if act[e, i]]
            for e, i, j in zip(te.tolist(), ti.tolist(), joint.tolist()):
                o = order[e].tolist()
                early = {k: int(act[e, k]) for k in o[:o.index(i)]}
                want = _slow_decide(actor, base[e], f[e], o, u[e], {**early, i: 0})
                assert j == want
                later = o[o.index(i) + 1:]
                diff = any(j[k] != int(act[e, k]) for k in later)
                assert listens or not diff, "a silent honeypot reacted"
                checked, changed = checked + 1, changed + diff
            vec.step(act.numpy())
        assert checked > 200 and (changed > 20) == listens, (checked, changed)


# ── credit ───────────────────────────────────────────────────────────────────────────────────────────────
def test_credit_equals_direct_recomputation():
    """Every counterfactual credit of a rollout, recomputed from deep copies of the bundles taken before the tick."""
    for arm in ("MAPPO_CF", "IPPO_CF", "MAPPO_CF_silent"):
        actor, critic, bank, vec = make_vec(6, arm)
        central = T.ARMS[arm].centralised
        vn = M.ValueNorm()
        vn.update(torch.randn(500) * 3 + 4)
        hp = dict(TINY)
        vec.set_cost_factor(0.7)
        saved, real_step = [], vec.step

        def spy(a):
            saved.append(copy.deepcopy(vec.envs))
            return real_step(a)
        vec.step = spy
        torch.manual_seed(5)
        b, cf, _, _ = R.collect(actor, vec, 60, central, True, "cpu")
        c, ret, v, info = R.advantages("cf", b, cf, critic, vn, hp, "cpu")
        val = lambda row: float(vn.denormalize(critic(torch.as_tensor(row)[None]).detach().double().numpy())[0])
        used = {"same": 0, "value": 0, "done": 0}
        assert (c[b["act"] == 0] == 0).all(), "credit for the ordinary response must be zero"
        listed = {(t, e, i): k for k, (t, e, i) in enumerate(cf["at"])}
        assert set(listed) == set(zip(*np.nonzero(b["act"])))
        asked = {k for k, _ in cf["row_at"]}
        for (t, e, i), k in listed.items():
            if k not in asked and k % 6:              # all branches with a value part, every 6th other one
                continue
            env = saved[t][e]
            x = EV.EV0.actor_tensors([env], "cpu")
            with torch.no_grad():
                base, f, _ = actor.encode(*x)
            o = env.speaking_order()
            early = {k: int(b["act"][t, e, k]) for k in o[:o.index(i)]}
            alt = np.array(cf["joint"][listed[t, e, i]])      # responses of the other branch: checked elsewhere
            fa, fb = copy.deepcopy(env), copy.deepcopy(env)
            ra, da, _, _ = fa.step(b["act"][t, e])
            rb, db, _, _ = fb.step(alt)
            assert all(alt[k] == q for k, q in early.items()) and alt[i] == 0
            want = ra - rb
            if D.attack_state(fa.env) != D.attack_state(fb.env):
                want += hp["gamma"] * ((0 if da else val(fa.critic_input(central)[i])) - (0 if db else val(fb.critic_input(central)[i])))
                used["value"] += 1
                used["done"] += da != db
            else:
                used["same"] += 1
            assert abs(want - c[t, e, i]) < 2e-4, (arm, t, e, i, want, c[t, e, i])
            assert (k in asked) == (D.attack_state(fa.env) != D.attack_state(fb.env))
            assert abs(ra - b["rew"][t, e]) < 1e-6
        assert min(used["same"], used["value"]) > 5, used


def test_branch_leaves_the_bundle_untouched():
    actor, _, _, vec = make_vec(3)
    for e in vec.envs:
        for _ in range(4):
            before = pickle.dumps({k: v for k, v in e.__dict__.items() if k not in ("tables", "rc", "recent_fn")})
            other = vec.shadow.shadow_from(e)
            other.step(np.array([3, 2, 5, 2]))
            after = pickle.dumps({k: v for k, v in e.__dict__.items() if k not in ("tables", "rc", "recent_fn")})
            assert before == after, "a counterfactual branch changed the real bundle"
            e.step(np.array([4, 0, 2, 5]))
            if e.done:
                break


def test_gae_td_and_masks():
    """Hand-made rollout: two ticks before and one after a bundle end."""
    hp = dict(TINY, gamma=0.9, gae_lambda=0.5)
    v = np.array([1.0, 2.0, 3.0, 4.0])

    class Critic(torch.nn.Module):
        def forward(self, x):
            return x[:, 0]
    b = {"critic": np.repeat(v[:, None, None], A, 1).astype(np.float32), "rew": np.array([[1.0], [2.0], [-1.0]], np.float32),
         "done": np.array([[0.0], [1.0], [0.0]], np.float32)}
    vn = M.ValueNorm()
    d0, d1, d2 = 1 + .9 * 2 - 1, 2 - 2, -1 + .9 * 4 - 3
    td, ret, _, _ = R.advantages("td", b, {"at": [], "row": []}, Critic(), vn, hp, "cpu")
    gae, _, _, _ = R.advantages("gae", b, {"at": [], "row": []}, Critic(), vn, hp, "cpu")
    assert np.allclose(td[:, 0, 0], [d0, d1, d2]) and np.allclose(gae[:, 0, 0], [d0 + .45 * d1, d1, d2])
    assert np.allclose(ret[:, 0, 0], gae[:, 0, 0] + v[:3])


# ── training loop ────────────────────────────────────────────────────────────────────────────────────────
def test_every_arm_starts_from_the_same_policy_and_draws():
    model, _ = smoke_encoder()
    logs, done = {}, {}
    for name, arm in T.ARMS.items():
        first = {}
        orig = T.collect

        def keep(*a, **k):
            out = orig(*a, **k)
            first.setdefault("b", {q: out[0][q].copy() for q in ("act", "rew", "done", "local", "logp", "heard")})
            return out
        T.collect = keep
        try:
            r = T.train(arm, model, CFG, "MF1", 3, budget=96, hp=dict(TINY, n_evals=1), select_bundles=4)
        finally:
            T.collect = orig
        logs[name], done[name] = first["b"], r["n_updates"]
        assert r["ticks"] == 96 * r["n_updates"] and r["diagnostics"][0]["cost_factor"] == 0
    ref = logs["IPPO"]
    for name, b in logs.items():
        for k in ("act", "rew", "done", "local", "logp"):
            assert np.array_equal(b[k], ref[k]), (name, k)
        assert np.array_equal(b["heard"], ref["heard"]) == (name != "MAPPO_CF_silent")
    assert not logs["MAPPO_CF_silent"]["heard"].any() and ref["heard"].any()
    assert {n: done[n] for n in T.ARMS} == {n: (3 if n == "IPPO_long" else 1) for n in T.ARMS}, "wrong training length"


def test_update_sees_the_rollout_inputs():
    """Log-probabilities recomputed from the stored inputs equal the ones used when acting."""
    for arm in ("MAPPO_CF", "MAPPO_CF_silent"):
        actor, critic, _, vec = make_vec(6, arm)
        b, cf, _, _ = R.collect(actor, vec, 12, True, True, "cpu")
        n = b["act"].size
        with torch.no_grad():
            lp = torch.log_softmax(actor(*R.update_inputs(b, slice(0, 12), "cpu"), heard=torch.as_tensor(b["heard"].reshape(n, -1))), -1)
        got = lp.gather(-1, torch.as_tensor(b["act"].reshape(n, 1)))[:, 0].numpy()
        assert np.allclose(got, b["logp"].reshape(n), atol=2e-6)


def test_ppo_update_moves_towards_credited_responses():
    """With credit only for one response, its probability must rise and the critic must fit the returns."""
    actor, critic, _, vec = make_vec(8, noisy=False)
    hp = dict(TINY, ppo_epochs=8)
    oa, oc = (torch.optim.Adam(m.parameters(), lr=5e-4, eps=1e-5) for m in (actor, critic))
    b, cf, _, _ = R.collect(actor, vec, 32, True, False, "cpu")
    vn = M.ValueNorm()
    _, ret, old, _ = R.advantages("gae", b, cf, critic, vn, hp, "cpu")
    adv = (b["act"] == 3).astype(np.float32)
    p = lambda: float(torch.softmax(actor(*R.update_inputs(b, slice(0, 32), "cpu"), heard=torch.as_tensor(b["heard"].reshape(adv.size, -1))), -1)[:, 3].mean())
    before, first = p(), None
    for _ in range(6):
        d = T.ppo_update(actor, critic, oa, oc, vn, b, adv, ret, old, hp, 0.0, "cpu")
        first = first or d["loss_v"]
    assert p() > before + 0.02 and d["loss_v"] < first


def test_schedules_of_cost_entropy_and_checks():
    assert [T.progress(x, 100) for x in (0, 25, 50, 100)] == [0, .5, 1, 1]
    assert np.allclose([T.entropy_coefficient(x, 100, .01) for x in (0, 25, 50, 100)], [.05, .03, .01, .01])
    assert T.n_updates_of(T.BUDGET, T.HP) == 170 and T.eval_updates(170, 10) == [17 * k for k in range(1, 11)]
    for bad in (100, 4097):
        try:
            T.n_updates_of(bad, T.HP)
            raise AssertionError("accepted a broken budget")
        except ValueError:
            pass


def test_resume_equals_uninterrupted():
    model, _ = smoke_encoder()
    tmp = SMOKE / "resume_test"
    shutil.rmtree(tmp, ignore_errors=True)
    for name in ("MAPPO_CF", "IPPO"):
        kw = dict(cfg=CFG, fold_id="MF1", seed=1, budget=96 * 4, hp=TINY, select_bundles=4)
        full = T.train(T.ARMS[name], model, resume_path=tmp / name / "a.pkl", **kw)
        try:
            T.train(T.ARMS[name], model, resume_path=tmp / name / "b.pkl", stop_after_update=2, **kw)
            raise AssertionError("did not stop")
        except T.Interrupted:
            pass
        rest = T.train(T.ARMS[name], model, resume_path=tmp / name / "b.pkl", **kw)
        a, b = full["actor"].state_dict(), rest["actor"].state_dict()
        assert all(torch.equal(a[k], b[k]) for k in a) and full["curve"] == rest["curve"]
        a, b = full["critic"].state_dict(), rest["critic"].state_dict()
        assert all(torch.equal(a[k], b[k]) for k in a)
        try:
            T.train(T.ARMS["MAPPO"], model, resume_path=tmp / name / "b.pkl", **kw)
            raise AssertionError("accepted another arm's resume state")
        except RuntimeError as ex:
            assert "another cell" in str(ex)
    shutil.rmtree(tmp)


def test_a_separate_playing_copy_changes_nothing():
    """On a GPU a CPU copy of the actor plays the bundles. Forced here: same numbers as one shared actor."""
    model, _ = smoke_encoder()
    orig = T.rollout_copy
    for name in ("MAPPO_CF", "MAPPO_CF_silent", "IPPO"):
        kw = dict(cfg=CFG, fold_id="MF1", seed=1, budget=96 * 4, hp=TINY, select_bundles=4)
        one, copies = T.train(T.ARMS[name], model, **kw), []
        T.rollout_copy = lambda actor, device: copies.append(copy.deepcopy(actor)) or copies[-1]
        try:
            two = T.train(T.ARMS[name], model, **kw)
        finally:
            T.rollout_copy = orig
        assert len(copies) == 1 and copies[0] is not two["actor"] and one["curve"] == two["curve"]
        for net in ("actor", "critic"):
            a, b = one[net].state_dict(), two[net].state_dict()
            assert all(torch.equal(a[k], b[k]) for k in a), (name, net)


def test_training_never_touches_held_out_runs():
    held = {r for ids in MF.parts(0)["eval"].values() for r in ids}
    real = MF.all_runs()

    class Guard(dict):
        def __getitem__(self, k):
            assert k not in held, f"held-out run {k} was read"
            return super().__getitem__(k)

        def values(self):
            raise AssertionError("all runs were read")
    model, _ = smoke_encoder()
    MF.groups(), MF.encoder_fold("MF1")
    orig, MF.all_runs = MF.all_runs, lambda: Guard(real)
    try:
        T.train(T.ARMS["MAPPO_CF"], model, CFG, "MF1", 0, budget=96, hp=dict(TINY, n_evals=1), select_bundles=4)
    finally:
        MF.all_runs = orig


def test_evaluation_is_greedy_full_cost_and_deterministic():
    actor, _, bank, vec = make_vec(2)
    b = B.fixed_bundles("select", "MF1", 0, 24, CFG)
    x, y = EV.evaluate(actor, b, bank, CFG), EV.evaluate(actor, b, bank, CFG)
    assert x == y and len(x) == 24
    s = EV.summarise(x)
    st = [q for r in x for q in r["streams"]]
    assert len(st) == 72 and abs(EV.value(s, "E1") - np.mean([q["dwell"] for q in st])) < 1e-12
    assert abs(EV.value(s, "P1") - np.mean([q["protected"] for q in st])) < 1e-12
    one = EV.evaluate(actor, b[:1], bank, CFG)[0]     # by hand: one bundle, slow sequential argmax
    e = D.FrontAdapter(CFG, recent_fn=vec.envs[0].recent_fn).reset(b[0], [bank.table(q) for q in b[0].specs])
    while not e.done:
        with torch.no_grad():
            base, f, _ = actor.encode(*EV.EV0.actor_tensors([e], "cpu"))
        said, act = torch.zeros(A, 1 + NA), [0] * 4
        for i in e.speaking_order():
            act[i] = int(actor.respond(base[i:i + 1], f[i:i + 1], said.reshape(1, -1)).argmax())
            said[i, 0], said[i, 1 + act[i]] = 1, 1
        e.step(np.array(act))
    assert e.row() == one
    m = EV.evaluate(actor, b, bank, CFG, muted=True)
    assert m != x and actor.listens


def test_two_attack_mode_equals_the_earlier_pilot():
    """In its own process with two streams: the shared modules, the local+global critic row, the goal-loss reward
    and the base logits of this code equal the earlier pilots' classes."""
    r = subprocess.run([sys.executable, str(HERE / "regression_two_attacks.py")], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=600)
    assert r.returncode == 0 and "REGRESSION PASS" in r.stdout, r.stdout[-2000:] + r.stderr[-3000:]


# ── cells, sealed evaluation, decision ───────────────────────────────────────────────────────────────────
def _tiny_design():
    import mf_cell as CL
    return CL.design_of({"budget": 128, "hp": CL.TINY_HP, "select_bundles": 4, "final_bundles": 10, "sensitivity_bundles": 10,
                         "enc_home": str(SMOKE)})


def test_changed_files_are_noticed():
    import mf_cell as CL
    smoke_encoder()
    root, d, c = SMOKE / "status_test", _tiny_design(), ("MAPPO_CF", "MF1", 0)
    shutil.rmtree(root, ignore_errors=True)
    CL.run_cell(*c, "cpu", root, d)
    st = lambda **k: CL.cell_status(*c, root, k.pop("design", d), require_actor=True, **k)
    dest = CL.cell_dir(*c, root)
    assert st() == "complete" and st(encoder_here=False) == "complete", st()
    assert st(design=dict(d, budget=192)).startswith("invalid") and st(stack={"device": "x"}).startswith("invalid")
    assert CL.cell_status("IPPO", "MF1", 0, root, d) == "missing"

    def broken(path, change, text):
        old = path.read_bytes()
        path.write_bytes(change(old))
        got = (st() if "heldout" not in str(path) else CL.heldout_status(*c, root, d))
        path.write_bytes(old)
        assert got.startswith("invalid") and text in got, (path.name, got)
    import json

    def edit(fn):
        def go(raw):
            r = json.loads(raw)
            fn(r)
            return json.dumps(r).encode()
        return go
    broken(dest / "actor.pt", lambda b: b[:-9] + b"123456789", "actor.pt")
    broken(dest / "diagnostics.json.gz", lambda b: b + b"x", "diagnostics")
    broken(dest / "result.json", lambda b: b[:200], "malformed")
    broken(dest / "result.json", edit(lambda r: r.update(best_update=r["curve"][1]["update"] if r["best_update"] != r["curve"][1]["update"] else r["curve"][2]["update"])), "checkpoint")
    broken(dest / "result.json", edit(lambda r: r.update(arm="IPPO")), "another cell")
    broken(dest / "result.json", edit(lambda r: r.update(identity_sha256="0" * 64)), "identity")
    try:
        CL.evaluate_cell(*c, "cpu", root, d)
        raise AssertionError("evaluated sealed runs")
    except RuntimeError as ex:
        assert "sealed" in str(ex)
    paths.write_json(root / CL.OPENED, {"test": True})
    CL.evaluate_cell(*c, "cpu", root, d)
    assert CL.heldout_status(*c, root, d) == "complete", CL.heldout_status(*c, root, d)
    h = CL.cell_dir(*c, root, "heldout")
    broken(h / "rows_primary.json.gz", lambda b: b + b"x", "changed")
    broken(h / "eval.json", edit(lambda r: r["final"]["primary"]["P1"].update(value=0.9)), "summary differs")
    rows = CL.unpack(CL.read_gz(h / "rows_primary.json.gz"))
    b = CL.heldout_bundles("MF1", 0, "primary", d)
    assert CL.check_rows(rows, b, WORLD) is None
    for k, v in (("protected", 1 - rows[3]["streams"][1]["protected"]), ("dwell", 99.0), ("horizon", 1.0)):
        bad = copy.deepcopy(rows)
        bad[3]["streams"][1][k] = v
        assert CL.check_rows(bad, b, WORLD), k
    assert CL.check_rows(rows[:-1], b, WORLD) and CL.check_rows(rows[1:] + rows[:1], b, WORLD)
    held = {r for v in MF.parts(0)["eval"].values() for r in v}
    assert {q["run"] for r in rows for q in r["streams"]} == held
    shutil.rmtree(root)


def _fake(means, noise=0.02):
    """Held-out summaries with exactly known fold means of P1 and E1 per arm, plus seed noise that averages to zero."""
    rng = np.random.default_rng(0)
    ev = {}
    for a, (p1, e1) in means.items():
        for k, f in enumerate(MF.FOLDS):
            x, y = rng.normal(0, noise, 10), rng.normal(0, 10 * noise, 10)
            for s in range(10):
                ev[a, f, s] = {"final": {"primary": {"P1": {"value": np.broadcast_to(p1, 5)[k] + (x - x.mean())[s]},
                                                     "E1": {"value": np.broadcast_to(e1, 5)[k] + (y - y.mean())[s]}}}}
    return ev


def test_decision_rule_on_known_answers():
    import analysis as AN
    crit = paths.read_json(HERE / "CRITERIA.json")
    say = crit["conclusions"]
    eng, pro = "engagement (E1)", "protection (P1)"
    line = lambda claim, *keys: " ".join(say[k].format(claim=claim) for k in keys)
    full = ("passes_with_critic", "beats_long_ippo")
    base = {"IPPO": (.40, 10.0), "MAPPO": (.40, 10.0), "IPPO_CF": (.41, 10.6), "MAPPO_TD": (.38, 9.9), "IPPO_TD": (.39, 9.9),
            "MAPPO_CF": (.46, 11.0), "MAPPO_CF_silent": (.42, 10.5), "IPPO_long": (.42, 10.4)}
    assert set(base) == set(T.ARMS) == set(paths.read_json(HERE / "PROTOCOL.json")["arms"])

    def run(noise=.02, crit=crit, **k):
        d = AN.decide(_fake({**base, **k}, noise), crit, MF.FOLDS, range(10))
        return {e["metric"]: e for e in d["endpoints"]}, d["conclusion"]
    verdicts = lambda e: [a["decision"] for a in e["attribution"]]
    d, text = run()
    assert d["E1"]["pass"] and d["P1"]["pass"] and abs(d["E1"]["mean"] - 1) < 1e-9 and abs(d["P1"]["mean"] - .06) < 1e-9
    assert verdicts(d["E1"]) == verdicts(d["P1"]) == ["PASS"] * 6
    assert text == line(eng, *full) + " " + line(pro, *full)

    d, text = run(MAPPO_CF=(.42, 11.0))               # P1 gain too small: only the engagement claim is left
    assert d["E1"]["pass"] and d["P1"]["checks"] == {"difference_at_least_minimum": False, "holm_p_below_0.05": True,
                                                     "folds_same_direction": True, "other_metric_kept": True}
    assert set(verdicts(d["P1"])) == {"not decided (this endpoint failed)"}
    assert text == line(eng, *full) + " " + line(pro, "endpoint_fails")
    d, text = run(MAPPO_CF=(.46, 10.4))               # and the other way round
    assert not d["E1"]["pass"] and d["P1"]["pass"] and text.startswith(line(eng, "endpoint_fails"))
    d, text = run(MAPPO_CF=(.42, 10.4))
    assert not d["E1"]["pass"] and not d["P1"]["pass"] and text == say["nothing_passes"]

    d, _ = run(MAPPO_CF=([.7, .7, .7, .39, .39], [13, 13, 13, 9.9, 9.9]))
    for m, e in d.items():
        assert e["folds_positive"] == 3 and not e["pass"] and [k for k, v in e["checks"].items() if not v] == ["folds_same_direction"], m
    for p1, ok in ((.379, False), (.381, True)):      # guard of E1: P1 at most 0.02 lower
        d, _ = run(MAPPO_CF=(p1, 11.0))
        assert d["E1"]["checks"]["other_metric_kept"] == d["E1"]["pass"] == ok
    for e1, ok in ((9.49, False), (9.51, True)):      # guard of P1: E1 at most 5% lower
        d, _ = run(MAPPO_CF=(.46, e1))
        assert d["P1"]["checks"]["other_metric_kept"] == d["P1"]["pass"] == ok

    d, text = run(IPPO_CF=(.46, 11.0))                # the local critic does as well
    assert verdicts(d["E1"]) == verdicts(d["P1"]) == ["FAIL"] + ["PASS"] * 5
    assert text == " ".join(line(m, "passes_critic_not_shown", "beats_long_ippo") for m in (eng, pro))
    d, text = run(IPPO_long=(.41, 11.0))              # longer training is enough for IPPO on E1
    assert text == line(eng, "passes_with_critic", "long_ippo_not_beaten") + " " + line(pro, *full)
    d, _ = run(IPPO_CF=([.30, .30, .30, .47, .47], 10.6))
    assert d["P1"]["attribution"][0]["p_holm"] < .05 and verdicts(d["P1"])[0] == "FAIL" and verdicts(d["E1"])[0] == "PASS"
    d, text = run(noise=.5)
    assert not d["P1"]["checks"]["holm_p_below_0.05"] and not d["P1"]["pass"]
    d, _ = run(MAPPO_CF=([.46, .50, .46, .46, .50], 11.0))
    assert abs(d["P1"]["mean"] - .076) < 1e-9 and abs(d["P1"]["mean_folds_not_seen_in_development"] - .06) < 1e-9
    one = copy.deepcopy(crit)                         # a single endpoint: Holm changes nothing
    one["primary"]["endpoints"] = one["primary"]["endpoints"][1:]
    d, text = run(crit=one)
    assert list(d) == ["P1"] and d["P1"]["p_holm"] == d["P1"]["p_two_sided"] and text == line(pro, *full)
    assert np.allclose(AN.holm([.01, .04, .03, None, .005]), [.04, .09, .09, 1.0, .025])


def test_interval_equals_the_textbook_formula():
    import analysis as AN
    from scipy import stats
    rng = np.random.default_rng(1)
    z = rng.normal(size=10)
    z = (z - z.mean()) / z.std(ddof=1)
    d = {f: list(m + 2.0 * rng.permutation(z)) for f, m in zip("abcde", (1, 2, 3, 4, 5))}
    p = AN.paired(d)                                  # equal variances: the pooled two-way answer with 45 df
    h = stats.t.ppf(.975, 45) * 2.0 / np.sqrt(50)
    assert abs(p["mean"] - 3) < 1e-9 and abs(p["low"] - (3 - h)) < 1e-9 and abs(p["high"] - (3 + h)) < 1e-9
    cover = sum(q["low"] < 0 < q["high"] for q in (AN.paired({f: list(rng.normal(size=10)) for f in "abcde"}) for _ in range(2000)))
    assert .935 < cover / 2000 < .965, cover / 2000


def test_command_line_guards_and_a_real_run_with_workers():
    import json

    import mf_cell as CL
    smoke_encoder(seed=0), smoke_encoder(seed=1)
    root = SMOKE / "cli_test"
    shutil.rmtree(root, ignore_errors=True)

    def cli(*a, ok=True):
        r = subprocess.run([sys.executable, str(HERE / "multifront.py"), *map(str, a)], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=600)
        assert (r.returncode == 0) == ok, (a, r.stdout[-1500:], r.stderr[-1500:])
        return r.stdout + r.stderr
    if str(paths.read_json(HERE / "CRITERIA.json")["status"]).startswith("DRAFT"):
        there = CL.RESULTS.exists()
        assert "DRAFT" in cli("run", "--seeds", 0, ok=False) and CL.RESULTS.exists() == there
    assert "need their own --root" in cli("run", "--allow-draft", ok=False)
    dev = ("--root", root, "--arms", "IPPO", "MAPPO_CF", "--folds", "MF1", "--seeds", 0, 1, "--design", json.dumps(_tiny_design()))
    assert "study owner" in cli("open-heldout", *dev, ok=False)
    assert "refused" in cli("open-heldout", *dev, "--confirm-open", "SEALED-RUNS", ok=False)
    out = cli("run", *dev[:-3], 0, *dev[-2:], "--allow-draft")
    assert "'done': 2" in out, out[-1500:]            # one seed first, then the rest
    assert "refused: every planned" in cli("open-heldout", *dev, "--confirm-open", "SEALED-RUNS", ok=False)
    out = cli("run", *dev, "--allow-draft", "--workers", 2)
    assert "'done': 2" in out and "'skip': 2" in out, out[-1500:]
    assert "'skip': 4" in cli("run", *dev, "--allow-draft", "--workers", 2)
    assert "VERIFY PASS" in cli("verify", *dev)
    out = cli("open-heldout", *dev, "--confirm-open", "SEALED-RUNS", "--workers", 2)
    assert "held-out summary" in out and "MAPPO_CF - IPPO" in out
    assert "VERIFY PASS" in cli("verify", *dev)
    shutil.rmtree(root)


if __name__ == "__main__":
    import time
    for name in sys.argv[1:]:
        t = time.time()
        globals()[name]()
        print("PASS", name, f"{time.time() - t:.1f}s")
