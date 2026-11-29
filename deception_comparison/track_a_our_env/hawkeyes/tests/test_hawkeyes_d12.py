# -*- coding: utf-8 -*-
"""Rules of the adapted Hawkeyes (DESIGN.md HA1-HA9). Training and validation runs only.

    python -m unittest discover -s deception_comparison/track_a_our_env/hawkeyes/tests
"""
import sys
import unittest
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hawkeyes_d12 as H  # noqa: E402

E = H.load_world("camlds")
import run_d1 as R  # noqa: E402

FOLD = R.P.data.folds()[0]
CFG, _ = R.setting(None)
TRAIN = R.P.runs(FOLD, "train")
META = E.scenario_metadata(CFG.goals)


def spec_of(scenario):
    run = next(r for r in TRAIN if r["scenario"] == scenario) if any(r["scenario"] == scenario for r in TRAIN) else TRAIN[0]
    return E.make_spec(run, np.random.default_rng(0), META)


class Actions(unittest.TestCase):
    def test_space(self):                                        # HA1
        self.assertEqual(H.n_types(), 5)
        self.assertEqual(H.n_actions(), 20)
        self.assertEqual(H.decode(0), (0, 1))
        self.assertEqual(H.decode(19), (3, 5))

    def test_joint_action_at_most_two_decoys(self):
        for a in range(20):
            for b in range(20):
                j = H.joint_action([a, b])
                self.assertLessEqual(int((j != E.NULL).sum()), 2)
                self.assertEqual(j[H.decode(a)[0]], H.decode(a)[1])      # first agent always placed

    def test_same_zone_first_wins(self):
        j = H.joint_action([2, 4])                                       # zone 0, types 3 and 5
        self.assertEqual(list(j), [3, 0, 0, 0])


class Gate(unittest.TestCase):
    def setUp(self):
        self.topo = H.Topology(TRAIN)
        self.env = E.CommandEngagementEnv(CFG, 64)

    def test_topology_from_training_runs_only(self):              # HA3-HA4
        t2 = H.Topology(TRAIN[:1])
        self.assertTrue(t2.links <= self.topo.links)
        self.assertTrue(all((b, a) in self.topo.links for a, b in self.topo.links))
        self.assertTrue(self.topo.init_zones)

    def test_init_with_no_alert(self):
        self.env.reset(spec_of("S1"))
        g, name = H.allowed_groups(self.env, self.topo)
        self.assertEqual(name, "init")
        self.assertEqual(g, self.topo.groups(self.topo.init_zones))

    def test_crit_when_target_alerted(self):
        self.env.reset(spec_of("S1"))
        self.env.compromised[self.env.target] = 1.0
        g, name = H.allowed_groups(self.env, self.topo)
        self.assertEqual(name, "crit")
        self.assertIn(E.AGENT_ZONE.index(self.env.target), g)

    def test_no_crit_without_a_defended_target(self):             # HA5
        self.env.reset(spec_of("S1"))
        self.env.spec = E.EpisodeSpec(**{**self.env.spec.__dict__, "p1": False})
        self.env.compromised[:] = 1.0
        self.assertEqual(H.allowed_groups(self.env, self.topo)[1], "low")

    def test_ungated_allows_everything(self):
        self.env.reset(spec_of("S1"))
        self.assertEqual(H.allowed_groups(self.env, self.topo, gated=False)[0], [0, 1, 2, 3])
        self.assertTrue(bool(H.action_mask([0, 1, 2, 3]).all()))


class StateAndLearning(unittest.TestCase):
    def test_state_is_the_alerts_only(self):                      # HA2
        env = E.CommandEngagementEnv(CFG, 64).reset(spec_of("S1"))
        env.compromised[2] = 1.0
        np.testing.assert_array_equal(H.state(env), env.compromised)
        self.assertEqual(H.state(env).shape, (E.N_POS,))

    def test_masked_actions_never_chosen(self):
        ag = H.Agents(E.N_POS)
        m = H.action_mask([1])
        gen = torch.Generator().manual_seed(0)
        for _ in range(200):
            for a in ag.act(np.zeros(E.N_POS, np.float32), m, gen=gen):
                self.assertEqual(H.decode(a)[0], 1)

    def test_same_seed_same_training(self):                       # reproducibility
        va = R.specs(R.P.runs(FOLD, "val"), R.VAL_SEED, 2, CFG)
        a = H.train(TRAIN, va, CFG, 3, 300, 64, n_evals=2)
        b = H.train(TRAIN, va, CFG, 3, 300, 64, n_evals=2)
        self.assertEqual(a["curve"], b["curve"])

    def test_train_has_no_test_input(self):                       # rule 2 of the README
        import inspect
        self.assertNotIn("test", " ".join(inspect.signature(H.train).parameters))


if __name__ == "__main__":
    unittest.main()
