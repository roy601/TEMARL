# -*- coding: utf-8 -*-
import sys
import unittest
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import d3o_adapter as D  # noqa: E402


class Architecture(unittest.TestCase):
    def test_exact_paper_shape_and_count(self):
        m = D.DuelingDQN()
        self.assertEqual(D.parameter_count(m), 15_558)
        self.assertEqual(tuple(m(torch.zeros(3, 22)).shape), (3, 5))

    def test_dueling_aggregation_is_identifiable(self):
        q = D.DuelingDQN()(torch.zeros(2, 22))
        self.assertTrue(torch.isfinite(q).all())


class Adapter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(HERE))
        import run_d3o as R
        cls.R = R
        cls.E, _ = R.load_camlds()

    def test_state_is_22_normalized_and_past_only(self):
        import run_d1
        cfg, max_steps = self.R.RD.config("camlds")
        fold = self.R.RD.world_folds("camlds")[0]
        spec = run_d1.specs(run_d1.P.runs(fold, "train")[:1], 123, 1, cfg)[0]
        env = self.E.CommandEngagementEnv(cfg, max_steps).reset(spec)
        make = D.State22(self.E)
        before = make(env)
        self.assertEqual(before.shape, (22,))
        self.assertTrue(np.all((before >= 0) & (before <= 1)))
        self.assertEqual(int(np.argmax(before[6:11])), 0)  # idle before any command
        env.step([self.E.NULL] * self.E.N_AGENTS)
        after = make(env)
        self.assertFalse(np.array_equal(before, after))

    def test_fixed_action_mapping_and_no_future_zone(self):
        ids = D.temarl_action_map(self.E)
        names = tuple(self.E.ACTIONS[i] for i in ids)
        self.assertEqual(names, ("decoy_network_resource", "decoy_environment", "decoy_file",
                                 "decoy_credential", "null_response"))
        class Env:
            cur_cmd = ()
            zone = self.E.AGENT_ZONE[0]
        self.assertEqual(D.joint_action(self.E, Env, 0), [self.E.NULL] * self.E.N_AGENTS)
        Env.cur_cmd = (0,)
        acts = D.joint_action(self.E, Env, 0)
        self.assertEqual(sum(a != self.E.NULL for a in acts), 1)
        self.assertEqual(acts[0], ids[0])

    def test_reward_equation(self):
        class Env:
            dwell = 5
        r, c = D.d3o_reward(Env, {"engaged": True}, 0)
        expected = .70 + .20 * (5 / 25) - .04 * .05
        self.assertAlmostEqual(r, expected, places=7)
        self.assertEqual(c["F"], 0.0)


if __name__ == "__main__":
    unittest.main()

