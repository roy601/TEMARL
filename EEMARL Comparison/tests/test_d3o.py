# -*- coding: utf-8 -*-
"""Adapted D3O-IIoT: the paper's settings, architecture, dueling aggregation, TD update and soft target update
numerically, reward and costs, mechanism TTLs, action mapping and masking, first decision before command 0, state
without future access, per-episode controllers under batched evaluation, determinism, budget and a full cell."""
import copy
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np
import torch

from common import core
from adapted_d3o import d3o as D

E = core.E


def _random_policy(seed=0):
    torch.manual_seed(seed)
    net = D.DuelingDQN()
    with torch.no_grad():
        for p in net.parameters():
            p.normal_(0, 0.7)
    return D.Policy(D._state(net))


def _env(defended_entry=None):
    cfg, rules = core.cells.config()
    spec = core.cells.eval_specs(core.cells.folds()[0], "val", 0, 1, cfg)[0][0]
    env = core.EEMARLEnv(cfg, core.MAX_STEPS, rules).reset(spec)
    env.future_sealed = True
    if defended_entry is not None:
        env.zone = defended_entry
    return env, spec, cfg, rules


class PaperSettings(unittest.TestCase):
    def test_values(self):
        want = {"lr": 1e-4, "batch_size": 64, "replay_capacity": 150_000, "target_tau": 0.001,
                "epsilon_start": 1.0, "epsilon_min": 0.08, "epsilon_decay": 0.995, "grad_clip": 1.0,
                "tmax_engagement": 25.0, "w_mitigation": 0.70, "w_engagement": 0.20, "w_false_positive": 0.06,
                "w_cost": 0.04}
        for k, v in want.items():
            self.assertEqual(D.HP[k], v, k)
        np.testing.assert_array_equal(D.ACTION_COST, [0.05, 0.03, 0.02, 0.08, 0.001])
        self.assertEqual(D.TTL[:3], (25.0, 18.0, 22.0))
        self.assertTrue(np.isinf(D.TTL[3]))
        self.assertEqual(D.HP["discount"], core.trainer.HP["gamma"])       # not in the paper: EEMARL's

    def test_architecture_and_dueling(self):
        net = D.DuelingDQN()
        self.assertEqual(D.parameter_count(net), 15_558)                    # stated in the paper
        x = torch.rand(3, 22)
        h = net.shared(x)
        v, a = net.value(h), net.advantage(h)
        torch.testing.assert_close(net(x), v + a - a.mean(1, keepdim=True))

    def test_td_update_and_soft_target(self):
        torch.manual_seed(1)
        online = D.DuelingDQN()
        target = copy.deepcopy(online)
        with torch.no_grad():
            for p in target.parameters():
                p.add_(0.1)
        t_before = [p.detach().clone() for p in target.parameters()]
        o_before = copy.deepcopy(online)
        s, s2 = torch.rand(4, 22), torch.rand(4, 22)
        a = torch.tensor([0, 1, 4, 2])
        r = torch.tensor([0.5, -0.1, 0.7, 0.0])
        d = torch.tensor([0.0, 1.0, 0.0, 0.0])
        y = r + 0.99 * (1 - d) * target(s2).max(1).values
        want = float(((o_before(s).gather(1, a[:, None]).squeeze(1) - y) ** 2).mean())
        opt = torch.optim.Adam(online.parameters(), lr=1e-4, eps=1e-5, foreach=True)
        self.assertAlmostEqual(D.td_update(online, target, opt, (s, a, r, s2, d)), want, places=5)
        for tb, tp, op in zip(t_before, target.parameters(), online.parameters()):
            torch.testing.assert_close(tp, 0.999 * tb + 0.001 * op)

    def test_reward(self):
        env, *_ = _env()
        env.dwell = 5
        self.assertAlmostEqual(D.d3o_reward(env, {"engaged": True}, 0), 0.7 + 0.2 * 0.2 - 0.04 * 0.05)
        env.dwell = 40
        self.assertAlmostEqual(D.d3o_reward(env, {"engaged": False}, 4), 0.2 - 0.04 * 0.001)


class MappingAndController(unittest.TestCase):
    def test_mapping(self):
        from eemarl.envs.rules import ACTIONS
        self.assertEqual([ACTIONS[i] for i in D.CLASS_OF],
                         ["low_network", "high_environment", "lure_file", "lure_credential", "ordinary"])
        self.assertNotIn(ACTIONS.index("high_persona"), D.CLASS_OF)

    def test_ttls(self):
        env, *_ = _env(defended_entry=2)
        c = D.Controller()
        ag = E.ZONE_AGENT[2]
        active = []
        joint = c.act(env, 0)                                               # honeypot, TTL 25
        for _ in range(30):
            active.append(joint[ag] == D.CLASS_OF[0])
            c.tick()
            joint = c.act(env, D.NO_OP)                                     # no-op keeps what is active
        self.assertEqual(sum(active), 25)
        c.act(env, 3)                                                       # isolation: permanent
        for _ in range(500):
            c.tick()
        self.assertEqual(c.joint()[ag], D.CLASS_OF[3])
        c.act(env, 1)                                                       # a new mechanism replaces it
        self.assertEqual(c.joint()[ag], D.CLASS_OF[1])
        self.assertEqual(sum(x != E.NULL for x in c.joint()), 1)

    def test_mask_and_first_decision(self):
        env, *_ = _env(defended_entry=0)
        np.testing.assert_array_equal(D.available(env), [D.NO_OP])          # zone 0 has no honeypot
        with self.assertRaises(RuntimeError):
            D.Controller().act(env, 0)
        env.zone = 3                                                        # declared entry in a defended zone
        self.assertEqual((env.t, len(D.available(env))), (0, 5))            # all five before command 0
        self.assertEqual(D.Controller().act(env, 1)[E.ZONE_AGENT[3]], D.CLASS_OF[1])

    def test_arbitration_still_applies(self):
        env, *_ = _env()
        c = D.Controller()
        for z in (1, 2, 3):                                                 # IP shuffle (high) in three zones
            env.zone = z
            c.act(env, 1)
        _, _, info = env.step(c.joint())
        self.assertEqual(sum(x == D.CLASS_OF[1] for x in info["proposed"]), 3)
        self.assertEqual(info["denied"], 1)                                 # K = 2


class StateAndInformation(unittest.TestCase):
    def test_state_at_reset(self):
        env, *_ = _env(defended_entry=2)
        x = D.State22()(env, D.Controller())
        self.assertEqual(x.shape, (22,))
        self.assertEqual(x[E.ZONE_AGENT[2]], 1.0)                           # entry zone, as EEMARL actors see
        self.assertEqual(x[5], 1.0)                                         # idle phase
        self.assertTrue((x >= 0).all() and (x <= 1).all())

    def test_policy_reads_only_the_past(self):
        pol = _random_policy(3)
        env, spec, cfg, rules = _env()
        pol.begin(env)
        decisions = []
        while not env.done:
            decisions.append(pol(env))
            env.step(decisions[-1])
        t = len(decisions) // 2
        cmds = list(spec.commands)
        cmds[t:] = [(0,)] * (len(cmds) - t)
        env2 = core.EEMARLEnv(cfg, core.MAX_STEPS, rules).reset(replace(spec, commands=tuple(cmds)))
        env2.future_sealed = True
        pol.begin(env2)
        for k in range(t + 1):
            self.assertEqual(pol(env2), decisions[k])
            env2.step(decisions[k])

    def test_batch_size_invariance(self):
        cfg, rules = core.cells.config()
        va, _ = core.cells.eval_specs(core.cells.folds()[0], "val", 0, 2, cfg)
        pol = _random_policy(4)
        r1, _ = core.EV.evaluate(None, va, None, cfg, core.MAX_STEPS, rules, policy=pol, batch=1)
        r2, _ = core.EV.evaluate(None, va, None, cfg, core.MAX_STEPS, rules, policy=pol, batch=len(va))
        self.assertEqual(core.paths.fingerprint(r1), core.paths.fingerprint(r2))


class Training(unittest.TestCase):
    STEPS = 4096

    def _train(self, seed=0):
        ctx = core.make_context(core.cells.folds()[0], seed, env_steps=self.STEPS, repeats=1)
        return D.train(ctx), ctx

    def test_deterministic_budget_selection_epsilon(self):
        a, ctx = self._train()
        b, _ = self._train()
        for k in a["params"]:
            np.testing.assert_array_equal(a["params"][k], b["params"][k])
        x = a["extra"]
        self.assertEqual(x["env_steps_taken"], ctx.env_steps)
        self.assertEqual(x["updates"], ctx.env_steps - D.HP["batch_size"] + 1)   # one update per step from 64
        self.assertEqual([c["env_steps"] for c in a["curve"]], ctx.checks)
        self.assertIn(a["best_step"], ctx.checks)
        self.assertAlmostEqual(x["epsilon_final"], max(0.08, 0.995 ** a["episodes"]))
        self.assertGreater(x["forced_noop_decisions"], 0)
        c, _ = self._train(seed=1)
        self.assertFalse(np.array_equal(a["params"]["q_final_flat"], c["params"]["q_final_flat"]))

    def test_full_cell(self):
        f = core.cells.folds()[0]
        with tempfile.TemporaryDirectory() as d:
            rec = core.run_cell(D, f, 0, out=Path(d), env_steps=self.STEPS, repeats=2)
            self.assertTrue(core.cell_complete(D, f, 0, out=Path(d), env_steps=self.STEPS, repeats=2))
            self.assertEqual(rec["method"], "adapted_d3o_iiot")
            self.assertGreater(rec["val_trace_steps_replayed"], 0)


if __name__ == "__main__":
    unittest.main()
