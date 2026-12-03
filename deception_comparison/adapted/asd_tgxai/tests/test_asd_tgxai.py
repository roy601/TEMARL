# -*- coding: utf-8 -*-
import sys
import inspect
import unittest
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "deception_comparison" / "track_a_our_env"))
sys.path.insert(0, str(REPO / "deception_comparison" / "d1_2"))

import asd_tgxai_adapter as A
import common as CM


class TestASDTGXAI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        CM.load_world("camlds")
        cls.E = CM.E

    def test_paper_hyperparameters(self):
        self.assertEqual(A.PAPER_HP["population"], 50)
        self.assertAlmostEqual(A.PAPER_HP["q_alpha"], 0.3)
        self.assertAlmostEqual(A.PAPER_HP["q_gamma"], 0.92)
        self.assertAlmostEqual(A.PAPER_HP["epsilon_decay"], 0.97)
        self.assertAlmostEqual(A.PAPER_HP["de_factor"], 0.6)
        self.assertAlmostEqual(A.PAPER_HP["de_crossover"], 0.75)

    def test_predictor_shape_and_xai(self):
        E = self.E
        m = A.TGXAINet(len(E.LABELS), E.N_AGENTS)
        x = torch.zeros(2, 16, len(E.LABELS))
        mask = torch.ones(2, 16)
        z = torch.tensor([0, -1])
        adj = torch.eye(E.N_AGENTS)
        self.assertEqual(tuple(m(x, mask, z, adj).shape), (2, len(E.LABELS)))
        self.assertEqual(tuple(m.explanation(x, mask, z, adj).shape), tuple(x.shape))

    def test_joint_actions_obey_capacity(self):
        actions = A.all_joint_actions(self.E)
        self.assertEqual(actions.shape, (171, self.E.N_AGENTS))
        self.assertTrue(((actions != self.E.NULL).sum(1) <= 2).all())
        self.assertEqual(len({tuple(x) for x in actions}), 171)

    def test_capacity_repair(self):
        x = np.full((1, self.E.N_AGENTS), self.E.N_ACTIONS - 1, np.float32)
        y = A.enforce_capacity(self.E, x)
        self.assertLessEqual(int((y[0] != self.E.NULL).sum()), 2)

    def test_normalized_adjacency_is_finite_and_symmetric(self):
        a = A.normalized_adjacency(np.asarray([[0, 1], [0, 0]], np.float32))
        self.assertTrue(np.isfinite(a).all())
        np.testing.assert_allclose(a, a.T)

    def test_adapter_never_calls_clairvoyant_environment_api(self):
        source = inspect.getsource(A)
        self.assertNotIn("peek_next_command", source)
        self.assertNotIn("peek_next_zone", source)
        self.assertNotIn("test_inputs", source)


if __name__ == "__main__":
    unittest.main()

