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
        env = self.E.CommandEngagementEnv(cfg, max_steps)
        env.reset(spec)
        make, ctrl = D.State22(self.E), D.Controller(self.E)
        before = make(env, ctrl)
        self.assertEqual(before.shape, (22,))
        self.assertTrue(np.all((before >= 0) & (before <= 1)))
        self.assertEqual(int(np.argmax(before[5:10])), 0)  # idle before any command
        self.assertEqual(before[0:5].sum(), 0)              # nothing seen yet
        env.step([self.E.NULL] * self.E.N_AGENTS)
        after = make(env, ctrl)
        self.assertFalse(np.array_equal(before, after))
        self.assertEqual(after[0:5].sum(), 1)

    def test_state_ignores_hidden_environment_state(self):
        """Exposure, goal progress and undefended-position compromise must not change the input."""
        import run_d1
        cfg, max_steps = self.R.RD.config("camlds")
        fold = self.R.RD.world_folds("camlds")[0]
        spec = run_d1.specs(run_d1.P.runs(fold, "train")[:1], 123, 1, cfg)[0]
        env = self.E.CommandEngagementEnv(cfg, max_steps)
        env.reset(spec)
        env.step([self.E.NULL] * self.E.N_AGENTS)
        make, ctrl = D.State22(self.E), D.Controller(self.E)
        x = make(env, ctrl)
        env.burned = not env.burned
        env.progress = env.progress + 1
        for z in range(self.E.N_POS):
            if z not in self.E.AGENT_ZONE:
                env.compromised[z] = 1.0 - env.compromised[z]
        self.assertTrue(np.array_equal(x, make(env, ctrl)))

    def test_internet_and_firewall_look_the_same(self):
        undefended = [z for z in range(self.E.N_POS) if z not in self.E.AGENT_ZONE]
        make, ctrl = D.State22(self.E), D.Controller(self.E)
        import run_d1
        cfg, max_steps = self.R.RD.config("camlds")
        fold = self.R.RD.world_folds("camlds")[0]
        spec = run_d1.specs(run_d1.P.runs(fold, "train")[:1], 123, 1, cfg)[0]
        env = self.E.CommandEngagementEnv(cfg, max_steps)
        env.reset(spec)
        env.step([self.E.NULL] * self.E.N_AGENTS)
        xs = []
        for z in undefended:
            env.zone = z
            xs.append(make(env, ctrl))
        self.assertTrue(all(np.array_equal(xs[0], x) for x in xs))

    def test_ttl_persistence(self):
        """Eq. 23: honeypot 25 steps, IP shuffle 18, fake telemetry 22, isolation permanent; no-op keeps."""
        E = self.E
        c = D.Controller(E)
        class Env:
            cur_cmd = (0,)
            zone = E.AGENT_ZONE[0]
        acts = c.act(Env, 0)                                  # honeypot in agent 0's zone
        self.assertEqual(acts[0], D.temarl_action_map(E)[0])
        for _ in range(24):
            c.tick()
            self.assertEqual(c.act(Env, D.NO_OP)[0], D.temarl_action_map(E)[0])
        c.tick()
        self.assertEqual(c.act(Env, D.NO_OP)[0], E.NULL)      # expired after 25 steps
        Env.zone = E.AGENT_ZONE[1]
        c.act(Env, 3)                                         # isolation: permanent
        for _ in range(500):
            c.tick()
        self.assertEqual(c.act(Env, D.NO_OP)[1], D.temarl_action_map(E)[3])
        class Start:
            cur_cmd = ()
            zone = E.AGENT_ZONE[2]
        self.assertEqual(D.Controller(E).act(Start, 0), [E.NULL] * E.N_AGENTS)

    def test_policy_resets_ttl_each_episode(self):
        pol = D.D3OPolicy(self.E, D.DuelingDQN().state_dict())
        pol.ctrl.ttl[:] = 5
        pol.begin(None)
        self.assertTrue(np.all(pol.ctrl.ttl == 0))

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


class CasinoLimit(unittest.TestCase):
    def test_casinolimit_smoke_in_its_own_process(self):
        import subprocess
        code = ("import sys; sys.path.insert(0, r'%s'); import run_d3o as R; R.smoke('casinolimit')") % HERE
        r = subprocess.run([sys.executable, "-W", "ignore", "-c", code], capture_output=True, text=True)
        self.assertIn("SMOKE PASS (casinolimit)", r.stdout, r.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
