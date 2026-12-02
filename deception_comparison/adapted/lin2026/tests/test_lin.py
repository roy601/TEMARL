# -*- coding: utf-8 -*-
"""Adapted Lin et al. 2026. Run: python -m unittest discover -s deception_comparison/adapted/lin2026/tests"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import lin_adapter as L  # noqa: E402


class Reward(unittest.TestCase):
    def test_algorithm_1_cases(self):
        self.assertEqual(L.lin_reward(3, 5, engaged=True, exposed=True), (-5.0, True))       # disconnection
        self.assertEqual(L.lin_reward(3, 5, engaged=False, exposed=False), (0.0, False))     # honeypot not involved
        self.assertEqual(L.lin_reward(3, L.TERMINAL, True, False), (float(L.N_TACTICS + 1), True))
        self.assertEqual(L.lin_reward(3, 5, True, False), (5.0, False))                       # index(t') + 1
        self.assertEqual(L.lin_reward(5, 5, True, False), (1.0, False))                       # sustain
        self.assertEqual(L.lin_reward(6, 2, True, False), (1.0, False))

    def test_bellman_update_and_terminal(self):
        a = L.LinAgent(6, np.random.default_rng(0))
        a.Q[2] = [0, 4, 0, 0, 0, 0]
        a.update(1, 3, 1.0, 2, terminal=False)
        self.assertAlmostEqual(a.Q[1, 3], 1e-4 * (1.0 + 0.9 * 4))
        a.update(1, 4, 2.0, 2, terminal=True)                                                 # no bootstrap
        self.assertAlmostEqual(a.Q[1, 4], 1e-4 * 2.0)

    def test_greedy_ties_choose_no_decoy(self):
        self.assertEqual(L.LinAgent(6, np.random.default_rng(0)).act(0, eps=0.0), 0)


class InEnvironment(unittest.TestCase):
    def test_camlds_mapping_and_tiny_cell(self):
        sys.path.insert(0, str(HERE))
        import run_lin as R
        import common as CM
        CM.load_world("camlds")
        tac = L.label_tactics(CM.E)
        self.assertEqual(len(tac), len(CM.E.LABELS))
        m = L.Mapper(CM.E)
        self.assertEqual(m.state(()), L.START)
        self.assertEqual(m.state((0, 1)), 1 + max(tac[0], tac[1]))
        class Env:                                   # no decoy before the first command
            cur_cmd, zone = (), CM.E.AGENT_ZONE[0]
        self.assertEqual(L.joint_action(CM.E, Env, 3), [CM.E.NULL] * CM.E.N_AGENTS)
        Env.cur_cmd = (0,)
        self.assertEqual(L.joint_action(CM.E, Env, 3)[0], 3)
        out = Path(tempfile.mkdtemp())
        R.run_cell("camlds", 0, 0, env_steps=2000, out=out, test=False)
        self.assertTrue(any(out.rglob("result.json")))

    def test_casinolimit_cell_in_its_own_process(self):
        code = ("import sys, tempfile; from pathlib import Path; sys.path.insert(0, r'%s');"
                "import run_lin as R; R.run_cell('casinolimit', 0, 0, env_steps=2000, out=Path(tempfile.mkdtemp()),"
                " test=False); print('CL OK')") % HERE
        r = subprocess.run([sys.executable, "-W", "ignore", "-c", code], capture_output=True, text=True)
        self.assertIn("CL OK", r.stdout, r.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
