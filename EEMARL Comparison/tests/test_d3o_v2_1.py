# -*- coding: utf-8 -*-
"""Adapted D3O-IIoT 2.1: the next-state max uses executable decisions only (numerically), equals version 2.0
exactly when every decision is executable, the replay stores the mask with its transition, everything else is
version 2.0, version 2.0's frozen identity is untouched, training is deterministic, a full cell runs, and
Family 7 refuses to open the test with the superseded version."""
import copy
import tempfile
import unittest
from pathlib import Path

import numpy as np
import torch

import family7 as F7
from common import core
from common.core import paths
from adapted_d3o import d3o as V20
from adapted_d3o import d3o_v2_1 as V21


def _nets(seed=1):
    torch.manual_seed(seed)
    online = V20.DuelingDQN()
    target = copy.deepcopy(online)
    with torch.no_grad():
        for p in target.parameters():
            p.add_(0.1)
    return online, target


class NextStateMax(unittest.TestCase):
    def test_masked_target_numerically(self):
        online, target = _nets()
        s, s2 = torch.rand(4, 22), torch.rand(4, 22)
        a = torch.tensor([0, 1, 4, 4])
        r = torch.tensor([0.5, -0.1, 0.7, 0.0])
        d = torch.tensor([0.0, 0.0, 0.0, 1.0])
        m2 = torch.ones(4, 5, dtype=torch.bool)
        m2[2] = False
        m2[2, V20.NO_OP] = True                                             # row 2: only no-op at s2
        m2[3] = m2[2]
        q2 = target(s2).detach()
        want_q2 = q2.max(1).values.clone()
        want_q2[2:] = q2[2:, V20.NO_OP]
        y = r + 0.99 * (1 - d) * want_q2
        o0 = copy.deepcopy(online)
        want = float(((o0(s).gather(1, a[:, None]).squeeze(1) - y) ** 2).mean())
        opt = torch.optim.Adam(online.parameters(), lr=1e-4, eps=1e-5, foreach=True)
        self.assertAlmostEqual(V21.td_update(online, target, opt, (s, a, r, s2, d, m2)), want, places=5)

    def test_unexecutable_values_no_longer_inflate_the_target(self):
        _, target = _nets()
        with torch.no_grad():                                               # make honeypot the largest value
            target.advantage[-1].bias[0] += 50.0
        s2 = torch.rand(8, 22)
        q2 = target(s2).detach()
        self.assertTrue(bool((q2.argmax(1) == 0).all()))
        only_noop = torch.zeros(8, 5, dtype=torch.bool)
        only_noop[:, V20.NO_OP] = True
        v20 = q2.max(1).values                                              # what version 2.0 bootstrapped
        v21 = q2.masked_fill(~only_noop, float("-inf")).max(1).values
        torch.testing.assert_close(v21, q2[:, V20.NO_OP])
        self.assertTrue(bool((v20 > v21 + 40).all()))

    def test_equals_version_2_0_when_all_executable(self):
        a_on, a_tg = _nets(3)
        b_on, b_tg = copy.deepcopy(a_on), copy.deepcopy(a_tg)
        s, s2 = torch.rand(6, 22), torch.rand(6, 22)
        a = torch.tensor([0, 1, 2, 3, 4, 0])
        r = torch.rand(6)
        d = torch.tensor([0.0, 0, 1, 0, 0, 0])
        oa = torch.optim.Adam(a_on.parameters(), lr=1e-4, eps=1e-5, foreach=True)
        ob = torch.optim.Adam(b_on.parameters(), lr=1e-4, eps=1e-5, foreach=True)
        la = V20.td_update(a_on, a_tg, oa, (s, a, r, s2, d))
        lb = V21.td_update(b_on, b_tg, ob, (s, a, r, s2, d, torch.ones(6, 5, dtype=torch.bool)))
        self.assertEqual(la, lb)
        for p, q in zip(list(a_on.parameters()) + list(a_tg.parameters()),
                        list(b_on.parameters()) + list(b_tg.parameters())):
            torch.testing.assert_close(p, q, rtol=0, atol=0)

    def test_no_executable_decision_is_an_error(self):
        online, target = _nets()
        opt = torch.optim.Adam(online.parameters(), lr=1e-4)
        batch = (torch.rand(2, 22), torch.tensor([0, 4]), torch.zeros(2), torch.rand(2, 22), torch.zeros(2),
                 torch.zeros(2, 5, dtype=torch.bool))
        with self.assertRaises(RuntimeError):
            V21.td_update(online, target, opt, batch)
        with self.assertRaises(RuntimeError):
            V21.executable_mask(np.asarray([0, 1]))                         # no-op missing


class Replay(unittest.TestCase):
    def test_mask_stays_with_its_transition_and_sampling_is_unchanged(self):
        b20, b21 = V20.ReplayBuffer(5), V21.ReplayBuffer(5)
        masks = []
        for k in range(8):                                                  # wraps around
            s, s2 = np.full(22, k, np.float32), np.full(22, k + 0.5, np.float32)
            m = V21.executable_mask(np.asarray([V20.NO_OP]) if k % 3 == 0 else np.arange(5))
            masks.append(m)
            b20.add(s, k % 5, float(k), s2, 0.0)
            b21.add(s, k % 5, float(k), s2, 0.0, m)
        for i in range(5):
            k = int(b21.r[i])
            np.testing.assert_array_equal(b21.m2[i], masks[k])
        x20 = b20.sample(16, np.random.default_rng(7))
        x21 = b21.sample(16, np.random.default_rng(7))
        for u, v in zip(x20, x21[:5]):
            torch.testing.assert_close(u, v, rtol=0, atol=0)
        for i in range(16):
            np.testing.assert_array_equal(x21[5][i].numpy(), masks[int(x21[2][i])])


class OnlyTheFixChanged(unittest.TestCase):
    def test_everything_else_is_version_2_0(self):
        for name in ("DuelingDQN", "State22", "Controller", "Policy", "available", "d3o_reward", "greedy"):
            self.assertIs(getattr(V21, name), getattr(V20, name), name)
        self.assertEqual({k: v for k, v in V21.HP.items() if k != "next_state_max"}, V20.HP)
        self.assertEqual((V21.NAME, V21.VERSION), ("d3o_iiot_v2_1", "2.1"))
        self.assertNotEqual(core.cell_dir(V21, "f", 0), core.cell_dir(V20, "f", 0))   # 2.0 cells never touched

    def test_version_2_0_freeze_is_untouched(self):
        fz = paths.read_json(core.FREEZE)["methods"]["d3o_iiot"]
        self.assertEqual((fz["version"], fz["code_identity"]), ("2.0", core.code_identity(V20)))


class Training(unittest.TestCase):
    STEPS = 4096

    def _train(self, seed=0):
        ctx = core.make_context(core.cells.folds()[0], seed, env_steps=self.STEPS, repeats=1)
        return V21.train(ctx), ctx

    def test_deterministic_and_masks_used(self):
        a, ctx = self._train()
        b, _ = self._train()
        for k in a["params"]:
            np.testing.assert_array_equal(a["params"][k], b["params"][k])
        x = a["extra"]
        self.assertEqual(x["env_steps_taken"], ctx.env_steps)
        self.assertEqual(x["updates"], ctx.env_steps - V21.HP["batch_size"] + 1)
        self.assertGreater(x["forced_noop_decisions"], 0)
        self.assertGreater(x["masked_next_states"], 0)
        c = V20.train(core.make_context(core.cells.folds()[0], 0, env_steps=self.STEPS, repeats=1))
        self.assertFalse(np.array_equal(a["params"]["q_final_flat"], c["params"]["q_final_flat"]))

    def test_full_cell(self):
        f = core.cells.folds()[0]
        with tempfile.TemporaryDirectory() as d:
            rec = core.run_cell(V21, f, 0, out=Path(d), env_steps=self.STEPS, repeats=2)
            self.assertTrue(core.cell_complete(V21, f, 0, out=Path(d), env_steps=self.STEPS, repeats=2))
            self.assertEqual((rec["method"], rec["version"]), ("adapted_d3o_iiot_v2_1", "2.1"))
            self.assertGreater(rec["val_trace_steps_replayed"], 0)


class Family7Guard(unittest.TestCase):
    def test_superseded_version_cannot_open_the_test(self):
        self.assertEqual(F7.SUPERSEDED["adapted_d3o.d3o"], "adapted_d3o.d3o_v2_1")
        with tempfile.TemporaryDirectory() as d:
            paths.write_json(Path(d) / "OPENED" / "OPENED.json", {"opened": "fake, for this test only"})
            with self.assertRaises(SystemExit) as cm:
                F7._require_ready(Path(d), Path(d) / "comparators", [V20])
            self.assertIn("superseded", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
