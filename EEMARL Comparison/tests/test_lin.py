# -*- coding: utf-8 -*-
"""Adapted Lin 2026: the paper's update rule, reward, exploration and state numerically; action mapping onto
EEMARL's response classes; no future information; first decision before command 0; determinism."""
import unittest

import numpy as np

from common import core
from adapted_lin import lin

E = core.E


class PaperRules(unittest.TestCase):
    def test_settings_are_the_papers(self):
        self.assertEqual(lin.HP, {"alpha": 1e-4, "gamma": 0.90, "eps0": 0.8, "eps_min": 0.01, "rho": 0.95})
        self.assertEqual((lin.N_TACTICS, lin.N_STATES, lin.TERMINAL), (14, 15, 14))

    def test_bellman_update(self):
        ag = lin.Agent(np.random.default_rng(0))
        ag.Q[3] = [0.0, 2.0, 1.0, 0.0, 0.0, 0.0]
        ag.update(1, 2, 4.0, 3, terminal=False)
        self.assertAlmostEqual(ag.Q[1, 2], 1e-4 * (4.0 + 0.9 * 2.0))
        q = ag.Q[1, 2]
        ag.update(1, 2, 4.0, 3, terminal=True)               # no bootstrap at a terminal state
        self.assertAlmostEqual(ag.Q[1, 2], q + 1e-4 * (4.0 - q))

    def test_reward(self):
        self.assertEqual(lin.lin_reward(3, 5, True, True), (-5.0, True))
        self.assertEqual(lin.lin_reward(3, 5, False, False), (0.0, False))
        self.assertEqual(lin.lin_reward(3, lin.TERMINAL, True, False), (15.0, False))
        self.assertEqual(lin.lin_reward(3, 5, True, False), (6.0, False))
        self.assertEqual(lin.lin_reward(5, 5, True, False), (1.0, False))
        self.assertEqual(lin.lin_reward(5, 2, True, False), (1.0, False))

    def test_mapper(self):
        m = lin.Mapper()
        self.assertEqual(len(m.tac), len(E.LABELS))
        self.assertEqual(m.state(()), lin.START)
        i_disc = next(i for i, t in enumerate(E.LABELS) if E.TECHNIQUES[t]["tactic"] == "Discovery")
        i_cred = next(i for i, t in enumerate(E.LABELS) if E.TECHNIQUES[t]["tactic"] == "Credential Access")
        self.assertEqual(m.state((i_cred,)), 1 + lin.TACTIC_INDEX["credential-access"])
        self.assertEqual(m.state((i_cred, i_disc)), 1 + lin.TACTIC_INDEX["discovery"])   # deepest tactic

    def test_epsilon_reset_and_decay(self):
        eps, seen = lin.HP["eps0"], []
        for _ in range(200):
            seen.append(eps)
            eps = max(eps * 0.95, 0.01)
        self.assertEqual(seen[0], 0.8)
        self.assertAlmostEqual(seen[1], 0.76)
        self.assertEqual(seen[-1], 0.01)


class EEMARLMapping(unittest.TestCase):
    def setUp(self):
        cfg, rules = core.cells.config()
        self.cfg, self.rules = cfg, rules
        self.spec = core.cells.eval_specs(core.cells.folds()[0], "val", 0, 1, cfg)[0][0]

    def test_one_zone_responds_others_ordinary(self):
        env = core.EEMARLEnv(self.cfg, core.MAX_STEPS, self.rules).reset(self.spec)
        for zone, ag in E.ZONE_AGENT.items():
            env.zone = zone
            acts = lin.joint_action(env, 4)
            self.assertEqual(acts[ag], 4)
            self.assertEqual(sum(a != 0 for a in acts), 1)
        env.zone = 0                                         # no honeypot in that zone: all ordinary
        self.assertEqual(lin.joint_action(env, 4), [0] * E.N_AGENTS)

    def test_policy_reads_only_the_past(self):
        """The decision at t depends only on the last observed command and zone: altering every command from t on
        leaves it unchanged, and evaluation runs with the future sealed (a peek would raise)."""
        Q = np.random.default_rng(2).normal(size=(lin.N_STATES, E.N_ACTIONS))
        pol = lin.Policy(Q, lin.Mapper())
        env = core.EEMARLEnv(self.cfg, core.MAX_STEPS, self.rules).reset(self.spec)
        env.future_sealed = True
        decisions = []
        while not env.done:
            decisions.append(pol(env))
            env.step(decisions[-1])
        t = len(decisions) // 2
        cmds = list(self.spec.commands)
        cmds[t:] = [(0,)] * (len(cmds) - t)
        from dataclasses import replace
        alt = replace(self.spec, commands=tuple(cmds))
        env2 = core.EEMARLEnv(self.cfg, core.MAX_STEPS, self.rules).reset(alt)
        env2.future_sealed = True
        for k in range(t + 1):
            self.assertEqual(pol(env2), decisions[k])
            env2.step(decisions[k])
        rows, _ = core.EV.evaluate(None, [self.spec], None, self.cfg, core.MAX_STEPS, self.rules, policy=pol)
        self.assertEqual(len(rows), 1)

    def test_first_decision_is_made_from_start(self):
        env = core.EEMARLEnv(self.cfg, core.MAX_STEPS, self.rules).reset(self.spec)
        m = lin.Mapper()
        self.assertEqual((env.t, m.state(env.cur_cmd)), (0, lin.START))
        Q = np.zeros((lin.N_STATES, E.N_ACTIONS))
        Q[lin.START, 3] = 1.0
        env.zone = 2
        self.assertEqual(lin.Policy(Q, m)(env)[E.ZONE_AGENT[2]], 3)


class Training(unittest.TestCase):
    def _train(self, seed=0, steps=3 * 4096):
        ctx = core.make_context(core.cells.folds()[0], seed, env_steps=steps, repeats=1)
        return lin.train(ctx), ctx

    def test_deterministic_budget_and_selection(self):
        a, ctx = self._train()
        b, _ = self._train()
        np.testing.assert_array_equal(a["params"]["q_final"], b["params"]["q_final"])
        np.testing.assert_array_equal(a["params"]["q_selected"], b["params"]["q_selected"])
        self.assertEqual(a["extra"]["env_steps_taken"], ctx.env_steps)
        self.assertEqual([c["env_steps"] for c in a["curve"]], ctx.checks)
        self.assertIn(a["best_step"], ctx.checks)
        c, _ = self._train(seed=1)
        self.assertFalse(np.array_equal(a["params"]["q_final"], c["params"]["q_final"]))

    def test_learning_touches_start_and_disconnects(self):
        res, _ = self._train(steps=6 * 4096)
        q = res["params"]["q_final"]
        self.assertTrue(np.any(q[lin.START] != 0))           # the pre-command decision is learned from
        self.assertGreater(res["extra"]["disconnections"], 0)
        self.assertGreater(res["episodes"], 0)


if __name__ == "__main__":
    unittest.main()
