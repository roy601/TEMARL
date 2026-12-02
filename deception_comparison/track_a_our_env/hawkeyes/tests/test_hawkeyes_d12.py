# -*- coding: utf-8 -*-
"""Rules of the adapted Hawkeyes (DESIGN.md HA1-HA10), revised after the 2026-11-30 code review.
Training and validation runs only. CasinoLimit is checked in its own process (cl_world requires it).

    python -m unittest discover -s deception_comparison/track_a_our_env/hawkeyes/tests
"""
import dataclasses
import inspect
import subprocess
import sys
import unittest
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import hawkeyes_d12 as H  # noqa: E402

CM = H.CM
E = CM.load_world("camlds")
NAME, CFG, TRAIN, VAL, MS = CM.world_data(0, 0, repeats=1)
META = E.scenario_metadata(CFG.goals)


def spec_of(scenario):
    run = next((r for r in TRAIN if r["scenario"] == scenario), TRAIN[0])
    return E.make_spec(run, np.random.default_rng(0), META)


class Actions(unittest.TestCase):
    def test_space(self):                                            # HA1
        self.assertEqual((H.n_types(), H.n_actions()), (5, 20))
        self.assertEqual(H.decode(0), (0, 1))
        self.assertEqual(H.decode(19), (3, 5))

    def test_second_honeypot_never_shares_the_first_zone(self):     # review finding 2
        ag = H.Agents(E.N_POS)
        gen = torch.Generator().manual_seed(0)
        for groups in ([0, 1, 2, 3], [1, 3], [2]):
            for _ in range(100):
                ch, _ = ag.act(np.zeros(E.N_POS, np.float32), H.action_mask(groups), gen=gen)
                j = H.joint_action(ch)
                if len(groups) > 1:
                    self.assertEqual(int((j != E.NULL).sum()), 2)    # two working decoys
                    self.assertNotEqual(H.decode(ch[0])[0], H.decode(ch[1])[0])
                else:
                    self.assertIsNone(ch[1])                         # one allowed zone: second idle
                    self.assertEqual(int((j != E.NULL).sum()), 1)

    def test_idle_agent_not_trained_on_that_step(self):
        ag = H.Agents(E.N_POS)
        before = [p.clone() for p in ag.nets[1].parameters()]
        m = H.action_mask([2])
        ag.update([np.zeros(E.N_POS, np.float32)] * 3, [[m, m]] * 3, [[10, None]] * 3, [1.0, 0.0, 1.0])
        self.assertTrue(all(torch.equal(a, b) for a, b in zip(before, ag.nets[1].parameters())))


class Gate(unittest.TestCase):
    def setUp(self):
        self.topo = H.Topology(TRAIN)
        self.env = E.CommandEngagementEnv(CFG, MS)

    def test_links_are_directed_and_from_training_runs(self):      # review finding 3, HA3-HA4
        t1 = H.Topology(TRAIN[:1])
        self.assertTrue(t1.links <= self.topo.links)
        seq = [E.POS_ID[z] for z in TRAIN[0]["positions"]]
        for a, b in zip(seq, seq[1:]):
            if a != b:
                self.assertIn((a, b), t1.links)

    def test_init_with_no_alert(self):
        self.env.reset(spec_of("S1"))
        g, name = H.allowed_groups(self.env, self.topo)
        self.assertEqual((g, name), (self.topo.groups(self.topo.init_zones), "init"))

    def test_crit_uses_only_edges_into_the_target(self):
        self.env.reset(spec_of("S1"))
        tgt = self.env.target
        self.env.compromised[tgt] = 1.0
        g, name = H.allowed_groups(self.env, self.topo)
        self.assertEqual(name, "crit")
        want = {tgt} | {z for z in E.AGENT_ZONE if (z, tgt) in self.topo.links}
        self.assertEqual(g, self.topo.groups(want))

    def test_gate_reads_no_future(self):                           # review finding 1, HA5
        self.env.reset(spec_of("S1"))
        self.env.compromised[self.env.target] = 1.0
        g1 = H.allowed_groups(self.env, self.topo)
        self.env.spec = dataclasses.replace(self.env.spec, p1=False, goal_cmd=np.zeros_like(self.env.spec.goal_cmd))
        self.assertEqual(H.allowed_groups(self.env, self.topo), g1)   # whether the run reaches its goal: unused

    def test_no_crit_for_an_undefended_target(self):
        self.env.reset(spec_of("S1"))
        self.env.target = E.POS_ID["Firewall"]                       # as S4
        self.env.compromised[:] = 1.0
        self.assertEqual(H.allowed_groups(self.env, self.topo)[1], "low")

    def test_ungated(self):
        self.env.reset(spec_of("S1"))
        self.assertEqual(H.allowed_groups(self.env, self.topo, gated=False)[0], [0, 1, 2, 3])


class Learning(unittest.TestCase):
    def test_state_is_the_alerts_only(self):                       # HA2
        env = E.CommandEngagementEnv(CFG, MS).reset(spec_of("S1"))
        env.compromised[2] = 1.0
        np.testing.assert_array_equal(H.state(env), env.compromised)

    def test_selection_prefers_p1_on_camlds(self):                 # HA7
        self.assertGreater(H.selection_key({"P1": 0.8, "E1": 1.0}), H.selection_key({"P1": 0.5, "E1": 9.0}))
        self.assertGreater(H.selection_key({"P1": None, "E1": 3.0}), H.selection_key({"P1": None, "E1": 2.0}))

    def test_same_seed_same_training(self):
        a = H.train(TRAIN, VAL, CFG, 3, 300, MS, n_evals=2)
        b = H.train(TRAIN, VAL, CFG, 3, 300, MS, n_evals=2)
        self.assertEqual(a["curve"], b["curve"])

    def test_guards(self):
        with self.assertRaises(ValueError):
            H.train(TRAIN, [], CFG, 0, 10, MS)
        self.assertNotIn("test", " ".join(inspect.signature(H.train).parameters))


class CasinoLimit(unittest.TestCase):
    def test_runs_in_its_own_process(self):
        code = ("import sys; sys.path.insert(0, r'%s'); import hawkeyes_d12 as H; CM = H.CM; "
                "CM.load_world('casinolimit'); n, cfg, tr, va, ms = CM.world_data(0, 0, repeats=1); "
                "r = H.train(tr, va, cfg, 0, 600, ms, n_evals=1); "
                "assert r['best_val']['P1'] is None; print('CL OK', r['init_zones'])") % HERE
        out = subprocess.run([sys.executable, "-W", "ignore", "-c", code], capture_output=True, text=True)
        self.assertIn("CL OK", out.stdout, out.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
