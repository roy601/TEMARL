# -*- coding: utf-8 -*-
"""Wang 2020 descriptive arm rules (DESIGN.md WA1-WA7). Training and validation runs only.

    python -m unittest discover -s deception_comparison/track_a_our_env/wang2020/tests
"""
import inspect
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import wang_d12 as WD  # noqa: E402

CM = WD.CM
E = CM.load_world("camlds")
NAME, CFG, TRAIN, VAL, MS = CM.world_data(0, 0, repeats=1)
WD.build_actions()


class Rules(unittest.TestCase):
    def test_action_space(self):                                    # WA2
        self.assertEqual(len(WD.ACTIONS), 150)
        for k in range(150):
            j = WD.joint_action(k)
            self.assertEqual(int((j != E.NULL).sum()), 2)           # always two decoys, two zones

    def test_state_bitmask(self):                                   # WA1
        env = E.CommandEngagementEnv(CFG, MS).reset(VAL[0])
        self.assertEqual(WD.state_index(env), 0)
        env.compromised[1] = env.compromised[3] = 1.0
        self.assertEqual(WD.state_index(env), 0b1010)

    def test_rebuild_update_reused(self):                           # WA3: Eq. 15 first rate 1/2
        Q, N = [[0.0] * 3], [[0] * 3]
        self.assertEqual(WD.W.q_update(Q, N, 0, 1, 1.0, 0, True, WD.GAMMA), 0.5)
        self.assertEqual((WD.GAMMA, WD.EPSILON), (0.9, 0.1))

    def test_same_seed_same_training(self):
        a = WD.train(TRAIN, VAL, CFG, 2, 2000, MS, n_evals=2)
        b = WD.train(TRAIN, VAL, CFG, 2, 2000, MS, n_evals=2)
        self.assertEqual(a["curve"], b["curve"])

    def test_train_has_no_test_input(self):
        self.assertNotIn("test", " ".join(inspect.signature(WD.train).parameters))


if __name__ == "__main__":
    unittest.main()
