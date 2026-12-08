# -*- coding: utf-8 -*-
"""Adapted DRD-PPO: the paper's settings, PPO clip and critic loss numerically, the joint action set and
arbitration, reward and costs, state without future access, first decision before command 0, determinism,
budget, selection and a full cell."""
import tempfile
import unittest
from collections import Counter
from dataclasses import replace
from pathlib import Path

import numpy as np
import torch

from common import core
from adapted_drdppo import drdppo as D

E = core.E


def _random_policy(seed=0):
    torch.manual_seed(seed)
    enc = D.StateEncoder(2)
    actor = D.make_actor(enc.dim, len(D.joint_actions()))
    with torch.no_grad():
        for p in actor.parameters():
            p.normal_(0, 0.5)                               # spread the logits so many joint actions occur
    return D.Policy(D._state(actor), 2)


class PaperSettings(unittest.TestCase):
    def test_paper_values(self):
        for k, v in {"lr": 0.005, "gamma": 0.9, "clip": 0.2, "hidden": 32, "R1": 1.0, "cost_high": 0.5,
                     "cost_low": 0.1, "entropy_coef": 0.0, "max_high": 2, "f_needs_h": True}.items():
            self.assertEqual(D.HP[k], v, k)

    def test_borrowed_values_are_eemarls(self):
        for k in ("gae_lambda", "ppo_epochs", "n_minibatch", "n_envs", "rollout_len", "max_grad_norm"):
            self.assertEqual(D.HP[k], core.trainer.HP[k], k)
        self.assertEqual(D.HP["n_envs"] * D.HP["rollout_len"], 4096)

    def test_actor_shape(self):
        enc = D.StateEncoder(2)
        self.assertEqual(enc.dim, 4 * E.LOCAL_DIM + 2)
        actor = D.make_actor(enc.dim, 897)
        lin = [m for m in actor if isinstance(m, torch.nn.Linear)]
        self.assertEqual([(m.in_features, m.out_features) for m in lin], [(enc.dim, 32), (32, 897)])


class ActionsAndArbitration(unittest.TestCase):
    def test_joint_action_set(self):
        A = D.joint_actions()
        self.assertEqual(A.shape, (897, E.N_AGENTS))
        self.assertEqual(len({tuple(a) for a in A}), 897)
        n_high = Counter(int(sum(x in D.HIGH for x in a)) for a in A)
        self.assertEqual(dict(n_high), {0: 1, 1: 512, 2: 384})
        self.assertEqual(A[0].tolist(), [0, 0, 0, 0])                 # the only vector without a high class
        self.assertEqual(len(D.joint_actions(f_needs_h=False)), 1152)  # Eq. 10 alone
        for a in A:                                                    # Eq. 12: no F without an H
            if any(x in D.LOW for x in a):
                self.assertTrue(any(x in D.HIGH for x in a))
        self.assertEqual(set(D.HIGH), {2, 5})
        self.assertEqual(set(D.LOW), {1, 3, 4})

    def test_arbitration_never_denies(self):
        cfg, rules = core.cells.config()
        env = core.EEMARLEnv(cfg, core.MAX_STEPS, rules)
        env.reset(core.cells.eval_specs(core.cells.folds()[0], "val", 0, 1, cfg)[0][0])
        for t in range(E.N_AGENTS):                          # every rotation of the arbitration order
            env.t = t
            for a in D.joint_actions():
                np.testing.assert_array_equal(env.arbitrate(a), a)

    def test_costs_and_reward(self):
        cfg, rules = core.cells.config()
        c = D.paper_costs()
        np.testing.assert_array_equal(c, core.EEMARLEnv(cfg, core.MAX_STEPS, rules).costs)
        self.assertAlmostEqual(D.drd_reward({"engaged": True, "executed": [2, 5, 1, 0]}, c), 1.0 - 1.1)
        self.assertAlmostEqual(D.drd_reward({"engaged": False, "executed": [0, 3, 4, 0]}, c), -1.0 - 0.2)
        self.assertAlmostEqual(D.drd_reward({"engaged": False, "executed": [0, 0, 0, 0]}, c), -1.0)
        env = core.EEMARLEnv(cfg, core.MAX_STEPS, rules)    # the cost term equals EEMARL's executed cost
        env.reset(core.cells.eval_specs(core.cells.folds()[0], "val", 0, 1, cfg)[0][0])
        _, _, info = env.step([2, 1, 5, 3])
        self.assertAlmostEqual(D.drd_reward(info, c), (1.0 if info["engaged"] else -1.0) + info["r_cost"])


class PPOMaths(unittest.TestCase):
    def test_clipped_surrogate(self):
        old = torch.zeros(4)
        new = torch.log(torch.tensor([1.5, 1.5, 0.5, 0.5]))
        adv = torch.tensor([1.0, -1.0, 1.0, -1.0])
        # per sample: min(r A, clip(r) A) = 1.2, -1.5, 0.5, -0.8
        self.assertAlmostEqual(float(D.actor_loss(new, old, adv)), -(1.2 - 1.5 + 0.5 - 0.8) / 4, places=6)

    def test_critic_loss_is_squared(self):
        self.assertAlmostEqual(float(D.critic_loss(torch.tensor([1.0, -1.0]), torch.tensor([3.0, 0.0]))),
                               (4.0 + 1.0) / 2)

    def test_gae(self):
        r = np.array([[1.0], [-1.0], [0.5]], np.float32)
        d = np.array([[0.0], [1.0], [0.0]], np.float32)
        v = np.array([[0.2], [0.4], [-0.3]], np.float32)
        last = np.array([0.7], np.float32)
        g, lam = 0.9, 0.95
        d2 = 0.5 + g * 0.7 - (-0.3)
        d1 = -1.0 - 0.4                                     # episode ends: no bootstrap, no carry
        d0 = 1.0 + g * 0.4 - 0.2
        want = np.array([[d0 + g * lam * d1], [d1], [d2]])
        adv, ret = D.gae(r, d, v, last)
        np.testing.assert_allclose(adv, want, atol=1e-6)
        np.testing.assert_allclose(ret, want + v, atol=1e-6)


class StateAndInformation(unittest.TestCase):
    def setUp(self):
        self.cfg, self.rules = core.cells.config()
        self.spec = core.cells.eval_specs(core.cells.folds()[0], "val", 0, 1, self.cfg)[0][0]

    def test_counts_are_the_executed_configuration(self):
        enc = D.StateEncoder(2)
        env = core.EEMARLEnv(self.cfg, core.MAX_STEPS, self.rules).reset(self.spec)
        x0 = enc(env)
        self.assertEqual((env.t, x0[-2], x0[-1]), (0, 0.0, 0.0))     # first decision, before command 0
        env.step([2, 1, 5, 3])
        x1 = enc(env)
        self.assertEqual((x1[-2], x1[-1]), (1.0, 1.0))                # 2 high / K, 2 low / K
        local = env.local_obs()
        np.testing.assert_array_equal(x1[:-2], local.reshape(-1))

    def test_policy_reads_only_the_past(self):
        pol = _random_policy(3)
        env = core.EEMARLEnv(self.cfg, core.MAX_STEPS, self.rules).reset(self.spec)
        env.future_sealed = True
        decisions = []
        while not env.done:
            decisions.append(pol(env))
            env.step(decisions[-1])
        t = len(decisions) // 2
        cmds = list(self.spec.commands)
        cmds[t:] = [(0,)] * (len(cmds) - t)
        env2 = core.EEMARLEnv(self.cfg, core.MAX_STEPS, self.rules).reset(replace(self.spec, commands=tuple(cmds)))
        env2.future_sealed = True
        for k in range(t + 1):
            self.assertEqual(pol(env2), decisions[k])
            env2.step(decisions[k])
        self.assertGreater(len({tuple(a) for a in decisions}), 1)

    def test_batch_size_invariance(self):
        f = core.cells.folds()[0]
        va, _ = core.cells.eval_specs(f, "val", 0, 2, self.cfg)
        pol = _random_policy(4)
        r1, _ = core.EV.evaluate(None, va, None, self.cfg, core.MAX_STEPS, self.rules, policy=pol, batch=1)
        r2, _ = core.EV.evaluate(None, va, None, self.cfg, core.MAX_STEPS, self.rules, policy=pol, batch=len(va))
        self.assertEqual(core.paths.fingerprint(r1), core.paths.fingerprint(r2))


class Training(unittest.TestCase):
    STEPS = 3 * 4096

    def _train(self, seed=0):
        ctx = core.make_context(core.cells.folds()[0], seed, env_steps=self.STEPS, repeats=1)
        return D.train(ctx), ctx

    def test_deterministic_budget_selection_no_denials(self):
        a, ctx = self._train()
        b, _ = self._train()
        for k in a["params"]:
            np.testing.assert_array_equal(a["params"][k], b["params"][k])
        self.assertEqual(a["extra"]["env_steps_taken"], ctx.env_steps)
        self.assertEqual(a["extra"]["updates"], 3)
        self.assertEqual([c["env_steps"] for c in a["curve"]], ctx.checks)
        self.assertIn(a["best_step"], ctx.checks)
        self.assertEqual(a["extra"]["denied_requests"], 0)
        self.assertGreater(a["extra"]["episodes_finished"], 0)
        c, _ = self._train(seed=1)
        self.assertFalse(np.array_equal(a["params"]["actor_final_flat"], c["params"]["actor_final_flat"]))

    def test_parameters_move(self):
        torch.manual_seed(0)
        enc = D.StateEncoder(2)
        init = torch.cat([p.reshape(-1) for p in D.make_actor(enc.dim, len(D.joint_actions())).parameters()]).detach().numpy()
        res, _ = self._train()
        self.assertGreater(np.abs(res["params"]["actor_final_flat"] - init).max(), 1e-3)

    def test_full_cell(self):
        f = core.cells.folds()[0]
        with tempfile.TemporaryDirectory() as d:
            rec = core.run_cell(D, f, 0, out=Path(d), env_steps=self.STEPS, repeats=2)
            self.assertTrue(core.cell_complete(D, f, 0, out=Path(d), env_steps=self.STEPS, repeats=2))
            self.assertEqual(rec["method"], "adapted_drdppo")
            self.assertGreater(rec["val_trace_steps_replayed"], 0)
            self.assertTrue((Path(d) / "drdppo" / "cells" / f["fold"] / "s0" / "sealed_test.json").exists())


if __name__ == "__main__":
    unittest.main()
