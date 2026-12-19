# -*- coding: utf-8 -*-
"""Tests of the concurrent coordination pilot (deterministic fixtures; temporary folders only).

Run:  python -m unittest test_coordination -v      (from this folder)
History tests use a small SMOKE encoder for S2 seed 0 (trained once, cached in v.1's git-ignored
results_standalone/smoke/concurrent_training/); production cells always use the adopted encoders.
"""
from __future__ import annotations

import contextlib
import copy
import gzip
import io
import json
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
import torch  # noqa: E402

import common as C  # noqa: E402
import adapter as AD  # noqa: E402
import actor as AC  # noqa: E402
import analysis as AN  # noqa: E402
import bundles as B  # noqa: E402
import cell as CL  # noqa: E402
import evaluate as EV  # noqa: E402
import pilot  # noqa: E402
import pool as PL  # noqa: E402
import train as TR  # noqa: E402
from eemarl import device as DEV  # noqa: E402
from eemarl.encoders import registry  # noqa: E402
from eemarl.envs.env import action_costs  # noqa: E402

DEV.configure("cpu", 2)
S, E, M = C.S, C.E, C.M
CFG, _ = C.cells.config()
FOLD = C.cells.fold_by_id("S2")
_ENC = {}


def smoke_encoder():
    if "m" not in _ENC:
        root = pilot.ensure_smoke_encoder("S2", 0)
        _ENC["root"] = root
        _ENC["m"], _ = registry.load("allpos", CL.pilot_fold("S2"), 0, "cpu", out_root=root)
    return _ENC["m"], _ENC["root"]


def history_actor(seed=0):
    torch.manual_seed(seed)
    a = AC.TwoStreamGatedActor(True)
    a.configure_reliability(smoke_encoder()[0])
    return a


def val_specs(repeats=1, seed=0):
    return {b.key["run_a"]: b.specs[0] for b in B.validation_bundles(FOLD, seed, repeats, 1, CFG)} | \
           {b.key["run_b"]: b.specs[1] for b in B.validation_bundles(FOLD, seed, repeats, 1, CFG)}


def bundle(a, b, offsets=(0, 0), key=None):
    return B.Bundle((a, b), tuple(offsets), key or {"run_a": a.run_id, "run_b": b.run_id})


def pattern(T):
    return np.array([(T + i) % E.N_ACTIONS for i in range(E.N_AGENTS)], np.int64)


def inputs(ad):
    return (ad.local.copy(), ad.h.copy(), ad.mask.copy(), ad.sighted.copy(), ad.recent.copy())


def tiny_design(enc_root=None, **kw):
    d = {"budget": 300, "hp": dict(CL.TINY_HP), "select_repeats": 1, "final_repeats": 1,
         "enc_root": str(enc_root) if enc_root else None}
    d.update(kw)
    return CL.design_of(d)


class Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="coord_test_"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


# ── world and observation ───────────────────────────────────────────────────────────────────────────────

class TestAdapterWorld(unittest.TestCase):
    def test_adapter_does_not_change_the_world(self):
        """The adapter's episode equals sim 0.2's own run_episode for the same policy (tick pattern and a
        heuristic joint rule), in the primary and a sensitivity setting."""
        import heuristics as H
        sp = val_specs()
        runs = sorted(sp)
        for setting in ("primary_K1_dead0", "K2_dead0.4"):
            cr = S.SETTINGS[setting]
            for offs in ((0, 0), (0, 3), (5, 0)):
                bnd = bundle(sp[runs[0]], sp[runs[1]], offs)
                env = S.ConcurrentEnv(CFG, cr)
                st_ref, streams_ref = S.run_episode(env, bnd.specs, offs, lambda v: pattern(v["tick"]))
                ad = AD.Adapter(CFG, cr).reset(bnd)
                while not ad.done:
                    ad.step(pattern(ad.env.T))
                self.assertEqual(ad.env.st, st_ref)
                self.assertEqual(ad.env.stream_stats(), streams_ref)
                env2 = S.ConcurrentEnv(CFG, cr)
                st2, s2 = S.run_episode(env2, bnd.specs, offs, H.Joint(env2, "allowed", "priority", "cheap", "provide"))
                ad2 = AD.Adapter(CFG, cr).reset(bnd)
                pol = H.Joint(ad2.env, "allowed", "priority", "cheap", "provide")
                while not ad2.done:
                    ad2.step(pol(ad2.env.view()))
                self.assertEqual(ad2.env.st, st2)
                self.assertEqual(ad2.env.stream_stats(), s2)

    def test_counters_match_simulator_and_rows_validate(self):
        sp = val_specs()
        runs = sorted(sp)
        bnd = B.validation_bundles(FOLD, 0, 1, B.FINAL_SEED, CFG)
        rows = EV.evaluate(None, bnd, None, CFG, policy=lambda ad: pattern(ad.env.T), setting="primary_K1_dead0")
        keys = [b.key for b in bnd]
        self.assertIsNone(CL.check_rows(rows, keys, "primary_K1_dead0"))
        for r in rows:
            self.assertEqual(r["grants"] + r["denials"], r["high_requests"])
            self.assertEqual(r["denials"], r["env_denied_requests"])
            self.assertEqual(r["useful_high"] + r["idle_high"], r["env_high_executed"])
            self.assertTrue(all(s["completed"] == 1.0 for s in r["streams"]))
        bad = copy.deepcopy(rows)
        bad[3]["streams"][0]["completed"] = 0.0
        self.assertIn("unfinished", CL.check_rows(bad, keys, "primary_K1_dead0"))
        bad = copy.deepcopy(rows)
        bad[1]["denials"] += 1
        self.assertIn("inconsistent", CL.check_rows(bad, keys, "primary_K1_dead0"))
        self.assertIsNotNone(CL.check_rows(rows[:-1], keys, "primary_K1_dead0"))
        bad = copy.deepcopy(rows)
        bad[0]["streams"][0]["protected"] = 1 - bad[0]["streams"][0]["protected"]
        self.assertIn("protection", CL.check_rows(bad, keys, "primary_K1_dead0", bnd, CFG.goal_steps))

    def test_grant_denial_and_occupancy_are_from_the_previous_tick(self):
        sp = val_specs()
        runs = sorted(sp)
        ad = AD.Adapter(CFG).reset(bundle(sp[runs[0]], sp[runs[1]], (0, 2)))
        T = ad.env.T
        order = [(T + j) % 4 for j in range(4)]
        acts = np.array([2, 5, 0, 1], np.int64)                  # agents 0 and 1 request high, K = 1
        before_zones = {k: s.zone for k, s in ad._active()}
        r, done, info, n = ad.step(acts)
        first = [i for i in order if acts[i] in S.HIGH][0]
        other = 1 - first
        self.assertEqual(ad.local[first, AD.L_GRANTED], 1.0)
        self.assertEqual(ad.local[other, AD.L_DENIED], 1.0)
        self.assertEqual(ad.local[other, AD.L_GRANTED], 0.0)
        self.assertEqual(ad.local[2, AD.L_GRANTED] + ad.local[2, AD.L_DENIED], 0.0)
        self.assertEqual(info["denied"], 1)
        occ = np.zeros(E.N_POS, np.float32)
        for k, s in ad._active():
            occ[s.zone] += 0.5
        np.testing.assert_array_equal(ad.local[0, AD.L_OCC:AD.L_OCC + E.N_POS], occ)
        np.testing.assert_array_equal(ad.local[0, AD.L_OCC:AD.L_OCC + E.N_POS], ad.local[3, AD.L_OCC:AD.L_OCC + E.N_POS])
        self.assertTrue(before_zones)

    def test_masks_and_reset_clear_everything(self):
        sp = val_specs()
        runs = sorted(sp)
        b1 = bundle(sp[runs[0]], sp[runs[1]], (0, 6))
        b2 = bundle(sp[runs[1]], sp[runs[2]], (3, 0))
        tables = [np.random.default_rng(k).random((s.horizon + 1, C.H_DIM)).astype(np.float32) for k, s in
                  enumerate(b1.specs)]
        ad = AD.Adapter(CFG).reset(b1, tables)
        self.assertEqual(ad.mask.tolist(), [1.0, 0.0])            # stream 2 starts at tick 6
        self.assertTrue((ad.h[1] == 0).all())
        while not ad.done:
            ad.step(pattern(ad.env.T))
            for k, s in enumerate(ad.env.streams):
                if s.done or s.offset > ad.env.T:
                    if not ad.done:
                        self.assertEqual(ad.mask[k], 0.0)
                        self.assertTrue((ad.h[k] == 0).all())
                        self.assertTrue((ad.sighted[:, k] == 0).all())
        ad.reset(b2)
        fresh = AD.Adapter(CFG).reset(b2)
        for x, y in zip(inputs(ad), inputs(fresh)):
            np.testing.assert_array_equal(x, y)
        np.testing.assert_array_equal(ad.glob, fresh.glob)
        self.assertEqual(ad.ct, fresh.ct)

    def test_budget_and_handoff_limits_hold_every_tick(self):
        """Random joint actions: executed high responses <= K and handoffs per partner zone <= capacity, every
        tick, in all four settings."""
        sp = val_specs(repeats=1)
        runs = sorted(sp)
        rng = np.random.default_rng(5)
        for name, cr in S.SETTINGS.items():
            for offs in ((0, 0), (0, 2), (4, 0)):
                ad = AD.Adapter(CFG, cr).reset(bundle(sp[runs[0]], sp[runs[2]], offs))
                while not ad.done:
                    acts = rng.integers(0, E.N_ACTIONS, E.N_AGENTS)
                    _, _, info, _ = ad.step(acts)
                    self.assertLessEqual(sum(int(a) in S.HIGH for a in info["executed"]), cr.k, name)
                    wired = [r["wired"] for r in info["streams"] if r["wired"] >= 0]
                    for z in set(wired):
                        self.assertLessEqual(wired.count(z), cr.partner_capacity)
                        self.assertIn(int(info["executed"][E.ZONE_AGENT[z]]), S.HIGH)

    def test_p1_and_joint_protection_counting(self):
        """P1 counts eligible streams only; protected = ended without the goal; joint = all eligible protected."""
        def row(*streams):
            base = {k: 0 for k in AD.COUNTERS}
            base.update({f"env_{k}": 0.0 for k in AD.ENV_FIELDS})
            base["ticks"] = base["env_ticks"] = 1
            base["streams"] = [dict({k: 0.0 for k in AD.STREAM_FIELDS}, run=f"r{i}", completed=1.0, **st)
                               for i, st in enumerate(streams)]
            return base
        rows = [row({"p1": 1.0, "protected": 1.0, "dwell": 2.0}, {"p1": 1.0, "protected": 0.0}),
                row({"p1": 0.0, "protected": 1.0}, {"p1": 1.0, "protected": 1.0, "dwell": 4.0}),
                row({"p1": 0.0, "protected": 0.0}, {"p1": 0.0, "protected": 1.0})]
        s = EV.summarise(rows)
        self.assertEqual((s["P1"]["num"], s["P1"]["den"]), (2.0, 3.0))
        self.assertEqual((s["joint_protection"]["num"], s["joint_protection"]["den"]), (1.0, 2.0))
        self.assertEqual((s["E1"]["num"], s["E1"]["den"]), (6.0, 6.0))
        # in the world: protected exactly when the stream ended without reaching its goal
        sp = val_specs(repeats=2)
        runs = sorted(sp)
        for acts in (np.zeros(4, np.int64), np.full(4, 2, np.int64)):
            ad = AD.Adapter(CFG).reset(bundle(sp[runs[0]], sp[runs[1]], (0, 1)))
            while not ad.done:
                ad.step(acts)
            for st, stream in zip(ad.env.stream_stats(), ad.env.streams):
                self.assertEqual(st["protected"], float(stream.done and not stream.objective))
                self.assertEqual(st["completed"], 1.0)

    def test_inputs_are_validated(self):
        sp = val_specs()
        runs = sorted(sp)
        ad = AD.Adapter(CFG)
        with self.assertRaises(ValueError):
            ad.reset(B.Bundle((sp[runs[0]], sp[runs[0]]), (0, 1)))          # same run twice
        with self.assertRaises(ValueError):
            ad.reset(B.Bundle((sp[runs[0]], sp[runs[1]]), (1, 2)))          # no offset 0
        with self.assertRaises(ValueError):
            ad.reset(bundle(sp[runs[0]], sp[runs[1]]), tables=[np.zeros((3, 64), np.float32)] * 2)   # short table
        with self.assertRaises(ValueError):
            ad.reset(B.Bundle((sp[runs[0]], sp[runs[1]], sp[runs[2]]), (0, 0, 0)))      # three streams
        ad.reset(bundle(sp[runs[0]], sp[runs[1]]))
        with self.assertRaises(ValueError):
            ad.step(np.array([0, 1, 2, 9]))


# ── bundles ─────────────────────────────────────────────────────────────────────────────────────────────

class TestBundles(unittest.TestCase):
    def test_validation_bundles(self):
        vb = B.validation_bundles(FOLD, 0, 3, B.FINAL_SEED, CFG)
        val = {r["id"] for r in C.cells.P.runs(FOLD, "val")}
        self.assertEqual(len(vb), 3 * 17 * 3)
        self.assertEqual(B.schedules()[:3], [(0, 0), (0, 1), (1, 0)])
        for b in vb:
            self.assertEqual({sp.run_id for sp in b.specs} <= val, True)
            self.assertNotEqual(b.specs[0].run_id, b.specs[1].run_id)
            self.assertEqual(min(b.offsets), 0)
        offs = collections_counter([b.offsets for b in vb])
        for (x, y), n in offs.items():
            self.assertEqual(n, offs[(y, x)])                     # symmetric
        # the same run + repeat has the same uniforms in every pair and in another fold
        by = {}
        for f in ("S2", "S3"):
            for b in B.validation_bundles(C.cells.fold_by_id(f), 0, 2, B.FINAL_SEED, CFG):
                for sp, k in zip(b.specs, (b.key["repeat"],) * 2):
                    by.setdefault((sp.run_id, k), []).append(sp.u)
        for us in by.values():
            for u in us[1:]:
                np.testing.assert_array_equal(us[0], u)
        a = B.validation_bundles(FOLD, 0, 1, B.FINAL_SEED, CFG)[0].specs[0].u
        b = B.validation_bundles(FOLD, 1, 1, B.FINAL_SEED, CFG)[0].specs[0].u
        self.assertFalse(np.array_equal(a, b))                    # another cell seed: other draws

    def test_training_bundles_same_sequence_for_every_arm_and_no_partner_history(self):
        tr = C.cells.P.runs(FOLD, "train")
        ids = {r["id"] for r in tr}
        bank0 = M.HistoryBank(None, C.cells.data.W, "cpu", h_zero=True)
        bank1 = M.HistoryBank(smoke_encoder()[0], C.cells.data.W, "cpu")
        src0 = B.TrainBundles(tr, 3, CFG, bank0, 0.0)
        src1 = B.TrainBundles(tr, 3, CFG, bank1, 0.9)
        own = {}
        for _ in range(60):
            b0, t0, bor0 = src0.next()
            b1, t1, bor1 = src1.next()
            self.assertEqual(b0.key, b1.key)
            for x, y in zip(b0.specs, b1.specs):
                np.testing.assert_array_equal(x.u, y.u)
            self.assertFalse(any(bor0))
            self.assertTrue({sp.run_id for sp in b1.specs} <= ids)
            self.assertNotEqual(b1.specs[0].run_id, b1.specs[1].run_id)
            self.assertEqual(min(b1.offsets), 0)
            self.assertLessEqual(max(b1.offsets), B.MAX_OFFSET)
            for sp in b1.specs:
                own[sp.run_id] = bank1.table(sp)
            for k, (tb, bor) in enumerate(zip(t1, bor1)):
                partner_tabs = [bank1.table(sp) for sp in b1.specs]
                if bor:
                    self.assertFalse(any(tb is p or (tb.shape == p.shape and np.array_equal(tb, p))
                                         for p in partner_tabs))
                else:
                    self.assertIs(tb, partner_tabs[k])
        self.assertGreater(src1.borrowed, 0)
        self.assertEqual(src0.borrowed, 0)


def collections_counter(xs):
    import collections
    return collections.Counter(xs)


# ── leakage ─────────────────────────────────────────────────────────────────────────────────────────────

class TestLeakage(unittest.TestCase):
    def _mutated(self, sp, t0):
        """Same run ID, but commands, positions, goal flags and uniforms from index t0 on are changed."""
        cmds = list(sp.commands)
        for t in range(t0, len(cmds)):
            cmds[t] = (int((max(cmds[t]) + 7) % E.NT),)
        pos = sp.positions.copy()
        pos[t0:] = np.where(pos[t0:] == 1, 2, 1)
        goal = sp.goal_cmd.copy()
        goal[t0:] = ~goal[t0:]
        u = sp.u.copy()
        u[:, t0:] = 1.0 - u[:, t0:]
        return replace(sp, commands=tuple(cmds), positions=pos, goal_cmd=goal, u=u)

    def test_future_and_current_commands_never_reach_the_actor(self):
        """Two worlds identical up to command t0 of stream 2 (and different from it on: commands, zones, goal
        flags, uniforms). Every actor input and the actor's logits are identical at every decision taken before
        command t0 is executed, i.e. also at the decision that acts ON command t0."""
        enc, _ = smoke_encoder()
        sp = val_specs()
        runs = sorted(sp)
        a, b = sp[runs[0]], sp[runs[1]]
        actor = history_actor()
        recent_fn = __import__("eemarl.fusion.reliability", fromlist=["RecentError"]).RecentError.from_actor(actor)
        for t0 in (0, 4, 9):
            b2 = self._mutated(b, t0)
            bank_a = M.HistoryBank(enc, C.cells.data.W, "cpu")
            bank_b = M.HistoryBank(enc, C.cells.data.W, "cpu")
            x = AD.Adapter(CFG, recent_fn=recent_fn).reset(bundle(a, b, (0, 2)), [bank_a.table(a), bank_a.table(b)])
            y = AD.Adapter(CFG, recent_fn=recent_fn).reset(bundle(a, b2, (0, 2)), [bank_b.table(a), bank_b.table(b2)])
            checked = 0
            while not x.done and x.env.streams[1].t <= t0:
                for p, q in zip(inputs(x), inputs(y)):
                    np.testing.assert_array_equal(p, q)
                np.testing.assert_array_equal(x.critic_input(False), y.critic_input(False))
                np.testing.assert_array_equal(x.glob, y.glob)
                Lx = EV.actor_tensors([x], "cpu")
                Ly = EV.actor_tensors([y], "cpu")
                with torch.no_grad():
                    self.assertTrue(torch.equal(actor(*Lx[:4], recent=Lx[4]), actor(*Ly[:4], recent=Ly[4])))
                checked += 1
                act = pattern(x.env.T)
                x.step(act)
                y.step(act)
            self.assertGreater(checked, t0)

    def test_critic_cannot_see_unobserved_stream_length(self):
        a, b = list(val_specs().values())[:2]
        short = replace(b, commands=b.commands[:-1], u=b.u[:, :-1], positions=b.positions[:-1],
                        goal_cmd=b.goal_cmd[:-1])
        x = AD.Adapter(CFG).reset(bundle(a, b, (0, 2)))
        y = AD.Adapter(CFG).reset(bundle(a, short, (0, 2)))
        for _ in range(4):
            for centralised in (True, False):
                np.testing.assert_array_equal(x.critic_input(centralised), y.critic_input(centralised))
            x.step(pattern(x.env.T))
            y.step(pattern(y.env.T))

    def test_each_slot_has_its_own_stream_history(self):
        enc, _ = smoke_encoder()
        sp = val_specs()
        runs = sorted(sp)
        a, b = sp[runs[0]], sp[runs[2]]
        bank = M.HistoryBank(enc, C.cells.data.W, "cpu")
        ta, tb = bank.table(a), bank.table(b)
        ad = AD.Adapter(CFG).reset(bundle(a, b, (0, 5)), [ta, tb])
        seen_diff = False
        while not ad.done:
            sa, sb = ad.env.streams
            if ad.mask[0]:
                np.testing.assert_array_equal(ad.h[0], C.decision_history(ta, sa.t))
            if ad.mask[1]:
                np.testing.assert_array_equal(ad.h[1], C.decision_history(tb, sb.t))
            if ad.mask[0] and ad.mask[1] and sa.t != sb.t and np.abs(ad.h[0] - ad.h[1]).sum() > 0:
                seen_diff = True
            ad.step(pattern(ad.env.T))
        self.assertTrue(seen_diff)

    def test_mappo_and_ippo_actors_get_identical_inputs(self):
        """Actor inputs do not depend on the learner; the critic inputs differ and never enter the actor."""
        sp = val_specs()
        runs = sorted(sp)
        bnd = bundle(sp[runs[0]], sp[runs[1]], (0, 1))
        x, y = AD.Adapter(CFG).reset(bnd), AD.Adapter(CFG).reset(bnd)
        while not x.done:
            for p, q in zip(inputs(x), inputs(y)):
                np.testing.assert_array_equal(p, q)
            self.assertEqual(x.critic_input(True).shape, (4, 362))
            self.assertEqual(y.critic_input(False).shape, (4, 238))
            x.step(pattern(x.env.T))
            y.step(pattern(y.env.T))
        import inspect
        params = list(inspect.signature(AC.TwoStreamGatedActor.forward).parameters)
        self.assertEqual(params, ["self", "local", "h", "mask", "sighted", "recent", "return_gate"])


# ── actor ───────────────────────────────────────────────────────────────────────────────────────────────

class TestActor(unittest.TestCase):
    def _batch(self, n=32, seed=0):
        g = torch.Generator().manual_seed(seed)
        local = (torch.rand(n, AD.LOCAL2_DIM, generator=g) > 0.7).float()
        enc, _ = smoke_encoder()
        sp = val_specs()
        tab = M.HistoryBank(enc, C.cells.data.W, "cpu").table(sp[sorted(sp)[0]])
        idx = torch.randint(1, len(tab), (n, 2), generator=g)
        h = torch.as_tensor(tab)[idx]
        recent = torch.rand(n, 2, generator=g)
        return local, h, recent

    def test_one_active_stream_is_the_v1_formula(self):
        local, h, recent = self._batch()
        for use_history in (True, False):
            actor = history_actor() if use_history else AC.TwoStreamGatedActor(False)
            mask = torch.tensor([[1.0, 0.0]]).repeat(len(local), 1)
            sighted = torch.stack([local[:, AD.L_SIGHTED], torch.zeros(len(local))], 1)
            with torch.no_grad():
                got = actor(local, h, mask, sighted, recent=recent)
                tr = actor.trunk
                if use_history:
                    r, clean = actor.slot_reliability(h[:, :1], recent[:, :1])
                    r = r[:, 0]
                    fused, _, _ = tr(torch.cat([local, clean[:, 0]], -1), entropy=1 - r)
                    f = r * fused + (1 - r) * tr.branch_state(local)
                else:
                    f, _, _ = tr(torch.cat([local, torch.zeros_like(h[:, 0])], -1))
                want = actor.head(f)
            self.assertTrue(torch.allclose(got, want, atol=1e-6), (got - want).abs().max())

    def test_slot_order_and_masked_slots_do_not_matter(self):
        local, h, recent = self._batch(seed=1)
        n = len(local)
        sighted = (torch.rand(n, 2) > 0.5).float()
        for actor in (history_actor(), AC.TwoStreamGatedActor(False)):
            mask = torch.ones(n, 2)
            with torch.no_grad():
                a = actor(local, h, mask, sighted, recent=recent)
                b = actor(local, h.flip(1), mask, sighted.flip(1), recent=recent.flip(1))
                self.assertTrue(torch.allclose(a, b, atol=1e-6))
                m1 = torch.tensor([[1.0, 0.0]]).repeat(n, 1)
                c = actor(local, h, m1, sighted, recent=recent)
                h2 = h.clone()
                h2[:, 1] = torch.randn_like(h2[:, 1]) * 5
                d = actor(local, h2, m1, sighted * torch.tensor([1.0, 0.0]) + torch.tensor([0.0, 1.0]), recent=recent)
                self.assertTrue(torch.equal(c, d))               # an inactive slot changes nothing

    def test_history_actor_needs_recent_and_nohistory_ignores_h(self):
        local, h, recent = self._batch(seed=2)
        mask, sig = torch.ones(len(local), 2), torch.zeros(len(local), 2)
        with self.assertRaises(RuntimeError):
            history_actor()(local, h, mask, sig)
        nh = AC.TwoStreamGatedActor(False)
        with torch.no_grad():
            self.assertTrue(torch.equal(nh(local, h, mask, sig), nh(local, h * 0 + 3.0, mask, sig)))
        with self.assertRaises(ValueError):
            AC.build_actor("concat")


# ── optimisation ────────────────────────────────────────────────────────────────────────────────────────

class TestOptimisation(unittest.TestCase):
    def test_gae_hand_example_with_terminal(self):
        r = np.array([[1.0], [0.0], [2.0]], np.float32)
        d = np.array([[0.0], [1.0], [0.0]], np.float32)
        v = np.array([[[0.5]], [[0.2]], [[0.1]]], np.float32)
        last = np.array([[0.3]], np.float32)
        g, lam = 0.9, 0.8
        d2 = 2.0 + g * 0.3 - 0.1
        d1 = 0.0 - 0.2                                           # terminal: no bootstrap, no carry
        d0 = 1.0 + g * 0.2 - 0.5
        want = np.array([d0 + g * lam * d1, d1, d2])
        adv, ret = M.compute_gae(r, d, v, last, g, lam)
        np.testing.assert_allclose(adv[:, 0, 0], want, rtol=1e-6)
        np.testing.assert_allclose(ret, adv + v, rtol=1e-6)

    def test_value_scale_update_keeps_raw_predictions(self):
        torch.manual_seed(0)
        critic = M.Critic(AD.critic_dim(True))
        opt = torch.optim.Adam(critic.parameters(), lr=1e-3)
        vn = M.ValueNorm()
        x = torch.randn(16, AD.critic_dim(True))
        vn.update(torch.randn(100) * 3 + 2)
        before = vn.denormalize(critic(x).detach().double())
        TR.trainer.update_value_scale(critic, opt, vn, torch.randn(100) * 10 - 4)
        after = vn.denormalize(critic(x).detach().double())
        self.assertTrue(torch.allclose(before, after, atol=1e-5))

    def test_rollout_inputs_equal_update_inputs(self):
        """The rows the rollout gives the actor are the rows the PPO update rebuilds from the buffers."""
        actor = history_actor()
        from eemarl.fusion.reliability import RecentError
        bank = M.HistoryBank(smoke_encoder()[0], C.cells.data.W, "cpu")
        src = B.TrainBundles(C.cells.P.runs(FOLD, "train"), 0, CFG, bank, 0.2)
        vec = TR.VecBundles(3, CFG, S.PRIMARY_RULES, src, RecentError.from_actor(actor))
        A_ = E.N_AGENTS
        for _ in range(12):
            L, H, Mk, Sg, R = EV.actor_tensors(vec.envs, "cpu")
            Lb = torch.as_tensor(vec.local.reshape(-1, AD.LOCAL2_DIM))
            Hb = torch.as_tensor(np.repeat(vec.h, A_, 0))
            Mb = torch.as_tensor(np.repeat(vec.mask, A_, 0))
            Sb = torch.as_tensor(vec.sighted.reshape(-1, 2))
            Rb = torch.as_tensor(np.repeat(vec.recent, A_, 0))
            with torch.no_grad():
                self.assertTrue(torch.equal(actor(L, H, Mk, Sg, recent=R), actor(Lb, Hb, Mb, Sb, recent=Rb)))
            vec.step(np.stack([pattern(e.env.T) for e in vec.envs]))

    def test_budget_ramp_and_proposed_actions(self):
        hp = dict(CL.TINY_HP, n_evals=3)
        arm = C.arms.get("NoHistory_MAPPO")
        res = TR.train(arm, None, CFG, FOLD, 0, 500, "cpu", hp, select_repeats=1)
        dg = res["diagnostics"]
        self.assertGreaterEqual(res["commands_achieved"], 500)
        self.assertLess(dg[-2]["commands"], 500)                 # stops at the first update that reaches the budget
        self.assertEqual(sum(x["commands_this_update"] for x in dg), res["commands_achieved"])
        self.assertEqual(res["ticks"], res["n_updates"] * hp["n_envs"] * hp["rollout_len"])
        self.assertEqual(dg[0]["cost_factor"], 0.0)
        self.assertEqual([x["cost_factor"] for x in dg],
                         [TR.cost_factor(x["commands"] - x["commands_this_update"], 500) for x in dg])
        self.assertEqual(dg[-1]["cost_factor"], 1.0)
        sel = [c for c in res["curve"] if c["selectable"]]
        self.assertEqual(res["curve"][0]["update"], 0)
        self.assertFalse(res["curve"][0]["selectable"])
        self.assertTrue(1 <= len(sel) <= 3)
        self.assertEqual(sel[-1]["update"], res["n_updates"])
        best = max(sel, key=lambda c: (c["val_E1"], c["val_P1"] if c["val_P1"] is not None else -1))
        self.assertEqual(res["best_update"], min(c["update"] for c in sel
                                                 if (c["val_E1"], c["val_P1"]) == (best["val_E1"], best["val_P1"])))
        # denied high requests: proposed (PPO) actions contain more high than executed ones
        hi = sorted(S.HIGH)
        prop = sum(sum(x["proposed_freq"][i] for i in hi) for x in dg)
        exe = sum(sum(x["executed_freq"][i] for i in hi) for x in dg)
        self.assertGreater(sum(x["denied"] for x in dg), 0)
        self.assertGreater(prop, exe)
        # evaluation uses full costs
        ad = AD.Adapter(CFG)
        np.testing.assert_array_equal(ad.env.costs, action_costs(ad.env.rules))
        self.assertGreater(res["parameter_change"]["actor_final_vs_init_l2"], 0)
        self.assertGreater(res["parameter_change"]["gate_selected_vs_init_l2"], 0)     # the gate is trained
        self.assertTrue(all(np.isfinite([x["loss_pi"], x["loss_v"], x["entropy"]]).all() for x in dg))


# ── cells, resume, verify ───────────────────────────────────────────────────────────────────────────────

class TestCells(Tmp):
    def test_fold_contents_and_encoder_contract(self):
        fold = CL.pilot_fold("S2")
        self.assertEqual(fold["test_runs"], [])
        self.assertFalse(set(FOLD["test_runs"]) & {x["run"] for x in fold["_steps"]})
        val = C.cells.data.fold_data(fold)
        self.assertTrue(val["val_owners"])
        self.assertEqual(val["test_owners"], [])
        with patch.object(C.cells, "fold_by_id", return_value=dict(FOLD, test_runs=FOLD["train_runs"])):
            with self.assertRaisesRegex(ValueError, "overlap"):
                CL.pilot_fold("S2")
        arm = C.arms.get("NoHistory_IPPO")
        args = (arm, 0, 300, CL.TINY_HP, CFG, S.PRIMARY_RULES, fold, 1, None, 8)
        original = TR.run_identity(*args)
        runs = C.cells.P.runs
        def other(f, split):
            rr = runs(f, split)
            rr[0]["commands"][0] = (9, 10, 11)
            return rr
        with patch.object(C.cells.P, "runs", side_effect=other):
            self.assertNotEqual(TR.run_identity(*args), original)
        _, enc = smoke_encoder()
        record = registry.record_path("allpos", "S2", 0, enc)
        wrong = json.loads(record.read_bytes())
        wrong["training_identity"] = "another training dataset"
        mismatched = self.tmp / "encoder_record.json"
        C.paths.write_json(mismatched, wrong)
        with patch.object(registry, "record_path", return_value=mismatched):
            with self.assertRaisesRegex(ValueError, "training windows"):
                CL.encoder_sha(C.arms.get("allpos_MAPPO"), "S2", 0, enc)
        with patch.object(registry, "record_path", return_value=record):
            with self.assertRaisesRegex(ValueError, "full-budget"):
                CL.encoder_sha(C.arms.get("allpos_MAPPO"), "S2", 0)
            with self.assertRaisesRegex(ValueError, "another cell"):
                CL.encoder_sha(C.arms.get("allpos_MAPPO"), "S2", 1, enc)

    def test_loaded_numerical_code_must_match_disk(self):
        with patch.object(C, "_disk_code_identity", return_value="changed"):
            with self.assertRaisesRegex(RuntimeError, "changed"):
                C.code_identity()

    def test_damaged_resume_is_recovered(self):
        arm, d = "NoHistory_IPPO", tiny_design()
        with self.assertRaises(TR.Interrupted):
            CL.run_cell(arm, "S2", 0, root=self.tmp, design=d, stop_after_update=1)
        state = CL.cell_dir(arm, "S2", 0, self.tmp) / "resume" / "state.pkl"
        state.write_bytes(b"truncated")
        CL.run_cell(arm, "S2", 0, root=self.tmp, design=d)
        self.assertEqual(CL.cell_status(arm, "S2", 0, self.tmp, d, require_actor=True), "complete")

    def test_exclusive_writer_and_duplicate_jobs(self):
        path = self.tmp / "run.lock"
        with PL.single_writer(path):
            with self.assertRaisesRegex(RuntimeError, "Another training process"):
                with PL.single_writer(path):
                    self.fail("overlapping writer")
        with PL.single_writer(path):
            self.assertTrue(path.exists())
        with self.assertRaises(SystemExit):
            pilot.main(["plan", "--root", str(self.tmp), "--seeds", "0", "0"])

    def test_resume_equals_uninterrupted_history_and_nohistory(self):
        _, root = smoke_encoder()
        d = tiny_design(root)
        for arm in ("allpos_IPPO", "NoHistory_MAPPO"):
            CL.run_cell(arm, "S2", 0, "cpu", self.tmp / "plain", d)
            with self.assertRaises(TR.Interrupted):
                CL.run_cell(arm, "S2", 0, "cpu", self.tmp / "cut", d, stop_after_update=1)
            self.assertTrue((CL.cell_dir(arm, "S2", 0, self.tmp / "cut") / "resume" / "state.pkl").exists())
            CL.run_cell(arm, "S2", 0, "cpu", self.tmp / "cut", d)
            r1 = C.paths.read_json(CL.cell_dir(arm, "S2", 0, self.tmp / "plain") / "result.json")
            r2 = C.paths.read_json(CL.cell_dir(arm, "S2", 0, self.tmp / "cut") / "result.json")
            self.assertTrue(CL.close(pilot._strip_timing(r1), pilot._strip_timing(r2), tol=0.0))
            self.assertEqual(r1["actor_pt_sha256"], r2["actor_pt_sha256"])
            self.assertFalse((CL.cell_dir(arm, "S2", 0, self.tmp / "cut") / "resume" / "state.pkl").exists())

    def test_resume_state_of_another_configuration_is_refused(self):
        d = tiny_design()
        with self.assertRaises(TR.Interrupted):
            CL.run_cell("NoHistory_IPPO", "S2", 0, "cpu", self.tmp, d, stop_after_update=1)
        state = CL.cell_dir("NoHistory_IPPO", "S2", 0, self.tmp) / "resume" / "state.pkl"
        hp = dict(CL.TINY_HP, n_evals=2)
        with self.assertRaises(RuntimeError):
            TR.train(C.arms.get("NoHistory_IPPO"), None, CFG, FOLD, 0, 400, "cpu", hp, resume_path=state,
                     select_repeats=1)

    def test_heartbeat_write_failure_does_not_stop_a_cell(self):
        blocked = self.tmp / "blocked.json"
        blocked.mkdir()                                    # a folder where the file should be: every write fails
        with contextlib.redirect_stderr(io.StringIO()) as err:
            with self.assertRaises(OSError):
                PL.write_heartbeat(blocked, phase="x")
            self.assertFalse(PL.try_write_heartbeat(blocked, phase="x"))
        self.assertIn("WARNING", err.getvalue())
        self.assertTrue(PL.try_write_heartbeat(self.tmp / "ok.json", phase="x"))

        def held(*a, **k):
            raise PermissionError("file held by another program")
        with patch.object(PL, "write_heartbeat", held), contextlib.redirect_stderr(io.StringIO()):
            kind, msg = pilot._job(("NoHistory_IPPO", "S2", 0, "cpu", str(self.tmp), tiny_design()))
        self.assertEqual(kind, "done", msg)

    def test_status_catches_corrupt_stale_and_missing_and_job_repairs(self):
        d = tiny_design()
        arm, root = "NoHistory_IPPO", self.tmp
        CL.run_cell(arm, "S2", 0, "cpu", root, d)
        dest = CL.cell_dir(arm, "S2", 0, root)
        self.assertEqual(CL.cell_status(arm, "S2", 0, root, d, require_actor=True), "complete")
        # stale: another design (budget) -> identity differs
        self.assertIn("identity", CL.cell_status(arm, "S2", 0, root, dict(d, budget=301)))
        # device mixing
        self.assertIn("stack", CL.cell_status(arm, "S2", 0, root, d, stack={"device": "cuda"}))
        # edited summary with valid hashes
        r = C.paths.read_json(dest / "result.json")
        keep = json.dumps(r)
        r["final"]["primary_K1_dead0"]["E1"]["value"] += 0.5
        C.paths.write_json(dest / "result.json", r)
        self.assertIn("differs from its bundle rows", CL.cell_status(arm, "S2", 0, root, d))
        (dest / "result.json").write_text(keep, encoding="utf-8")
        r = json.loads(keep)
        r["best_update"] = 0
        C.paths.write_json(dest / "result.json", r)
        self.assertIn("checkpoint", CL.cell_status(arm, "S2", 0, root, d))
        (dest / "result.json").write_text(keep)
        # rows file changed
        p = dest / "rows_K2_dead0.json.gz"
        raw = p.read_bytes()
        p.write_bytes(raw[:-3])
        self.assertIn("missing or changed", CL.cell_status(arm, "S2", 0, root, d))
        p.write_bytes(raw)
        # malformed result.json
        (dest / "result.json").write_text("[1, 2]", encoding="utf-8")
        self.assertIn("must contain an object", CL.cell_status(arm, "S2", 0, root, d))
        (dest / "result.json").write_text("{not json", encoding="utf-8")
        self.assertIn("cannot be read", CL.cell_status(arm, "S2", 0, root, d))
        (dest / "result.json").write_text(keep, encoding="utf-8")
        # missing actor -> the job re-runs the cell (repair)
        (dest / "actor.pt").unlink()
        self.assertIn("actor.pt", CL.cell_status(arm, "S2", 0, root, d, require_actor=True))
        kind, msg = pilot._job((arm, "S2", 0, "cpu", str(root), d))
        self.assertEqual(kind, "done", msg)
        self.assertIn("re-run", msg)
        self.assertEqual(CL.cell_status(arm, "S2", 0, root, d, require_actor=True), "complete")
        self.assertEqual(pilot._job((arm, "S2", 0, "cpu", str(root), d))[0], "skip")
        hb = json.loads(pilot.heartbeat_path(root, CL.cell_name(arm, "S2", 0)).read_text())
        self.assertEqual(hb["phase"], "done")
        self.assertIn("pid", hb)

    def test_criteria_and_stack_locks(self):
        orig = pilot.CRITERIA
        try:
            crit = json.loads(orig.read_text(encoding="utf-8"))
            crit["status"] = "DRAFT (test fixture)"
            draft = self.tmp / "CRITERIA.json"
            draft.write_text(json.dumps(crit), encoding="utf-8")
            pilot.CRITERIA = draft
            with self.assertRaises(SystemExit):
                pilot.lock_criteria(self.tmp / "r")
            self.assertIsNone(pilot.lock_criteria(self.tmp / "r", allow_draft=True))
            crit["status"] = "CONFIRMED (test)"
            draft.write_text(json.dumps(crit), encoding="utf-8")
            pilot.lock_criteria(self.tmp / "r")
            self.assertTrue((self.tmp / "r" / "CRITERIA_LOCK.json").exists())
            pilot.lock_criteria(self.tmp / "r")
            lock = self.tmp / "r" / "CRITERIA_LOCK.json"
            original = lock.read_bytes()
            bad = json.loads(original)
            bad["criteria"]["contrasts"]["min_pairs_same_sign"] = 1
            C.paths.write_json(lock, bad)
            with self.assertRaisesRegex(ValueError, "criteria lock"):
                AN.criteria(lock.parent, draft)
            with self.assertRaises(SystemExit):
                pilot.lock_criteria(lock.parent)
            lock.write_bytes(original)
            crit["contrasts"]["min_pairs_same_sign"] = 8
            draft.write_text(json.dumps(crit), encoding="utf-8")
            with self.assertRaises(SystemExit):
                pilot.lock_criteria(self.tmp / "r")
        finally:
            pilot.CRITERIA = orig
        pilot.lock_stack("cpu", self.tmp / "s")
        lock = self.tmp / "s" / "RUN_STACK.json"
        st = json.loads(lock.read_text())
        st["stack"]["device"] = "cuda"
        lock.write_text(json.dumps(st))
        with self.assertRaises(SystemExit):
            pilot.lock_stack("cpu", self.tmp / "s")

    def test_production_folder_refuses_development_options(self):
        with self.assertRaises(SystemExit):
            pilot.main(["plan", "--tiny"])
        with self.assertRaises(SystemExit):
            pilot.main(["run", "--budget", "10", "--allow-draft"])


class TestEntryPoint(Tmp):
    def test_real_cli_run_with_workers_then_summary_and_verify(self):
        """The normal entry point (`pilot.py run` with persistent spawned workers), then summary and verify; an
        edited summary or SUMMARY.md makes verify fail (unreproducible analysis)."""
        _, enc = smoke_encoder()
        pilot.ensure_smoke_encoder("S2", 1)
        dev = ["--root", str(self.tmp), "--tiny", "--budget", "300", "--select-repeats", "1", "--final-repeats", "1",
               "--folds", "S2", "--seeds", "0", "1", "--enc-root", str(enc), "--allow-draft"]
        self.assertEqual(pilot.main(["run", "--workers", "3", "--status-every", "2"] + dev), 0)
        logs = list((self.tmp / "logs").glob("run_*.log"))
        self.assertEqual(len(logs), 1)
        text = logs[0].read_text(encoding="utf-8")
        self.assertEqual(text.count("\n") >= 9, True)
        self.assertIn("run finished: {'done': 8}", text)
        self.assertEqual(pilot.main(["run", "--workers", "1"] + dev), 0)        # everything skipped
        alltext = "".join(p.read_text(encoding="utf-8") for p in (self.tmp / "logs").glob("run_*.log"))
        self.assertIn("run finished: {'skip': 8}", alltext)
        self.assertEqual(pilot.main(["verify"] + dev), 1)                       # no summary yet
        self.assertEqual(pilot.main(["summary"] + dev), 0)
        self.assertEqual(pilot.main(["verify"] + dev), 0)
        s = json.loads((self.tmp / "summary.json").read_text())
        self.assertEqual(s["data"]["distinct_pairs"], 3)
        self.assertIsNone(s["engineering"]["pass"])
        self.assertEqual(s["settings"]["K2_dead0"]["contrasts"]["MAPPO - IPPO | Transformer"]["P1"]["verdict"],
                         "descriptive")
        lock = self.tmp / "RUN_STACK.json"
        raw = lock.read_bytes()
        altered = json.loads(raw)
        altered["stack"]["torch_threads"] += 1
        C.paths.write_json(lock, altered)
        with self.assertRaisesRegex(RuntimeError, "stack"):
            pilot.main(["summary"] + dev)
        lock.write_bytes(raw)
        self.assertIn("MAPPO - IPPO | Transformer", s["settings"]["primary_K1_dead0"]["contrasts"])
        s["settings"]["primary_K1_dead0"]["arms"]["allpos_MAPPO"]["E1"]["mean"] += 1.0
        (self.tmp / "summary.json").write_text(json.dumps(s))
        self.assertEqual(pilot.main(["verify"] + dev), 1)
        self.assertEqual(pilot.main(["summary"] + dev), 0)
        md = self.tmp / "SUMMARY.md"
        md.write_text(md.read_text(encoding="utf-8") + "edited\n", encoding="utf-8")
        self.assertEqual(pilot.main(["verify"] + dev), 1)


# ── worker pool ─────────────────────────────────────────────────────────────────────────────────────────

class TestPool(Tmp):
    def test_many_jobs_on_persistent_workers(self):
        lines = []
        tally = PL.run_jobs([{"i": i, "sleep": 0.02} for i in range(50)], "testjobs:ok", 12,
                            lambda k, m: lines.append((k, m)), status_every=1000)
        self.assertEqual(tally["done"], 50)
        self.assertEqual(sorted(int(m.split()[1]) for k, m in lines if k == "done"), list(range(50)))

    def test_lost_worker_failing_job_and_silent_job(self):
        hb = self.tmp / "hb.json"
        jobs = [{"i": 0, "kind": "die"}, {"i": 1, "kind": "raise"}, {"i": 2, "kind": "silent", "hb": str(hb),
                                                                       "sleep": 4.0}] + \
               [{"i": i} for i in range(3, 10)]
        lines = []
        tally = PL.run_jobs(jobs, "testjobs:mixed", 3, lambda k, m: lines.append((k, m)),
                            names=[f"job{j['i']}" for j in jobs],
                            heartbeat_of=lambda i: hb if i == 2 else self.tmp / "none.json",
                            status_every=1.0, stall_seconds=1.0, poll=0.2)
        self.assertEqual(tally["failed"], 2)
        self.assertEqual(tally["done"], 8)
        fails = [m for k, m in lines if k == "failed"]
        self.assertTrue(any("job0" in m and ("worker lost" in m or "never finished" in m) for m in fails), fails)
        self.assertTrue(any("on purpose" in m for m in fails))
        self.assertTrue(any("WARNING" in m and "job2" in m for k, m in lines if k == "status"))


if __name__ == "__main__":
    unittest.main()
