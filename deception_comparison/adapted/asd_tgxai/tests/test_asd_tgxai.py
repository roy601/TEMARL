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

    def _selector(self, seed=0, model=None):
        """Q-table and predictor weights are fixed, so two selectors differ only in what a test changes."""
        E = self.E
        actions = A.all_joint_actions(E)
        q = np.random.default_rng(1).normal(size=(A.N_Q_STATES, len(actions))).astype(np.float32)
        if model is None:
            torch.manual_seed(0)
            model = A.TGXAINet(len(E.LABELS), E.N_AGENTS)
        return A.ASREFSelector(E, actions, q, np.eye(E.N_AGENTS, dtype=np.float32),
                               A.phase_of_labels(E), model, seed)

    def _env(self):
        import run_d1
        import run_d12 as RD
        cfg, ms = RD.config("camlds")
        fold = RD.world_folds("camlds")[0]
        spec = run_d1.specs(run_d1.P.runs(fold, "train")[:1], 123, 1, cfg)[0]
        env = self.E.CommandEngagementEnv(cfg, ms)
        env.reset(spec)
        return env

    def test_no_knowledge_of_the_payoff_table(self):
        """Changing the environment's hidden payoff table must not change ASREF's choice."""
        env = self._env()
        env.step([self.E.NULL] * self.E.N_AGENTS)
        a = self._selector(); a.reset_rng("k")
        first = a.choose(env)[0]
        saved = self.E.PAYOFF.copy()
        try:
            self.E.PAYOFF[:] = np.random.default_rng(5).random(saved.shape)
            b = self._selector(model=a.cache.model); b.reset_rng("k")   # same predictor and Q-table
            self.assertEqual(first, b.choose(env)[0])
        finally:
            self.E.PAYOFF[:] = saved
        self.assertNotIn("PAYOFF", inspect.getsource(A))

    def test_swarm_persists_within_an_episode_and_resets_between(self):
        env = self._env()
        sel = self._selector(); sel.reset_rng("ep1")
        sel.choose(env)
        pop1 = sel.pop.copy()
        env.step([self.E.NULL] * self.E.N_AGENTS)
        sel.choose(env)
        self.assertIsNotNone(sel.pop)
        self.assertFalse(np.array_equal(pop1, sel.pop))       # moved, not re-drawn from scratch
        sel.reset_rng("ep2")
        self.assertIsNone(sel.pop)

    def test_diversity_maintenance_makes_personal_bests_distinct(self):
        """v1.2: a collapsed swarm (all personal bests equal) is re-spread over distinct legal configurations."""
        env = self._env()
        sel = self._selector(); sel.reset_rng("d")
        sel.choose(env)
        sel.pbest[:] = sel.pbest[0]
        sel.pop[:] = sel.pbest[0]
        kept = sel.pbest[0].copy()
        self.assertEqual(sel.diversify(), A.PAPER_HP["population"] - 1)
        codes = sel.pbest @ sel.radix
        self.assertEqual(len(np.unique(codes)), A.PAPER_HP["population"])
        self.assertTrue((sel.code_to_id[codes] >= 0).all())              # all legal (K = 2)
        np.testing.assert_array_equal(sel.pbest[0], kept)                # the first holder is kept
        self.assertEqual(sel.diversify(), 0)                             # nothing left to redraw

    def test_swarm_does_not_collapse_over_a_long_episode(self):
        """v1.1's failure: over a long episode the swarm became one configuration. v1.2 keeps searching."""
        env = self._env()
        sel = self._selector(); sel.reset_rng("long")
        sel.q[:] = 0.0
        sel.q[:, 7] = 10.0                     # one dominant configuration: v1.1's swarm collapses onto it
        distinct = []
        while not env.done:
            sel.choose(env)
            distinct.append(len(np.unique(sel.pbest @ sel.radix)))
            env.step([self.E.NULL] * self.E.N_AGENTS)
        # measured on this episode: v1.1 median 6, last 2 (of 50); v1.2 median 28, last 28
        self.assertGreaterEqual(int(np.median(distinct)), 20)
        self.assertGreaterEqual(distinct[-1], 20)

    def test_global_best_is_deployed_and_legal(self):
        env = self._env()
        sel = self._selector(); sel.reset_rng("x")
        aid, joint, state, _ = sel.choose(env)
        self.assertTrue(np.array_equal(sel.actions[aid], joint))
        self.assertLessEqual(int((joint != self.E.NULL).sum()), 2)
        pb = sel.code_to_id[sel.pbest @ sel.radix]
        fit = sel.fitness(sel.pbest, pb, state)
        self.assertEqual(aid, int(pb[int(np.argmax(fit))]))

    def test_predictor_windows_match_decision_time_inputs(self):
        """The predictor is trained on exactly what env.history_window gives at decision time."""
        env = self._env()
        X, M, Z, Y = A.predictor_windows(self.E, [env.spec], A.ADAPTED_HP["window"])
        self.assertEqual(len(X), env.spec.horizon)
        for t in range(min(6, env.spec.horizon - 1)):
            x, m = env.history_window(A.ADAPTED_HP["window"])
            np.testing.assert_array_equal(X[t], x)
            np.testing.assert_array_equal(M[t], m)
            if t > 0:
                self.assertEqual(Z[t], A.observed_zone(self.E, env))
            env.step([self.E.NULL] * self.E.N_AGENTS)

    def test_adapter_never_calls_clairvoyant_environment_api(self):
        source = inspect.getsource(A)
        self.assertNotIn("peek_next_command", source)
        self.assertNotIn("peek_next_zone", source)
        self.assertNotIn("test_inputs", source)


class CasinoLimit(unittest.TestCase):
    def test_casinolimit_smoke_in_its_own_process(self):
        import subprocess
        code = ("import sys; sys.path.insert(0, r'%s'); import run_asd_tgxai as R; R.smoke('casinolimit')") % HERE
        r = subprocess.run([sys.executable, "-W", "ignore", "-c", code], capture_output=True, text=True)
        self.assertIn("SMOKE PASS (casinolimit)", r.stdout, r.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()

