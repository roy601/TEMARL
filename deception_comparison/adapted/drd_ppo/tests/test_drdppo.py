# -*- coding: utf-8 -*-
import inspect
import subprocess
import sys
import unittest
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "deception_comparison" / "track_a_our_env"))
sys.path.insert(0, str(REPO / "deception_comparison" / "d1_2"))

import drdppo_adapter as D
import common as CM


class TestDRDPPO(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        CM.load_world("camlds")
        cls.E = CM.E

    def _env(self):
        import run_d1
        import run_d12 as RD
        cfg, ms = RD.config("camlds")
        fold = RD.world_folds("camlds")[0]
        spec = run_d1.specs(run_d1.P.runs(fold, "train")[:1], 123, 1, cfg)[0]
        env = self.E.CommandEngagementEnv(cfg, ms)
        env.reset(spec)
        return env, cfg

    def test_published_hyperparameters(self):
        self.assertEqual(D.PAPER_HP["lr"], 0.005)
        self.assertEqual(D.PAPER_HP["gamma"], 0.9)
        self.assertEqual(D.PAPER_HP["clip"], 0.2)
        self.assertEqual(D.PAPER_HP["hidden"], 32)
        self.assertEqual((D.PAPER_HP["cost_high"], D.PAPER_HP["cost_low"]), (0.5, 0.1))
        self.assertEqual(D.PAPER_HP["R1"], 1.0)
        self.assertEqual(D.PAPER_HP["entropy_coef"], 0.0)          # Eq. 17 has no entropy term

    def test_unpublished_settings_are_temarls(self):
        """Adapted-baseline rule: every unpublished PPO detail equals TEMARL's MAPPO value."""
        sys.path.insert(0, str(REPO / "camlds_real_full_arch"))
        import mappo_cmd as M
        hp = D.ASSUMED_HP
        self.assertEqual(hp["gae_lambda"], M.HP["gae_lambda"])
        self.assertEqual(hp["epochs"], M.HP["ppo_epochs"])
        self.assertEqual(M.HP["n_minibatch"], 1)
        self.assertEqual(hp["n_envs"], M.HP["n_envs"])
        self.assertEqual(hp["rollout_len"], M.HP["rollout_len"])
        self.assertNotIn("entropy_coef", hp)                           # published (0), not borrowed
        self.assertEqual(hp["max_grad_norm"], M.HP["max_grad_norm"])
        self.assertEqual(M.HP["critic_hidden"], 128)

    def test_joint_actions_obey_capacity(self):
        a = D.joint_actions(self.E, 2)
        self.assertEqual(a.shape, (171, self.E.N_AGENTS))
        self.assertTrue(((a != self.E.NULL).sum(1) <= 2).all())
        self.assertEqual(len({tuple(x) for x in a}), 171)

    def test_every_decoy_has_a_paper_cost(self):
        c = D.action_costs(self.E)
        self.assertEqual(c[self.E.NULL], 0.0)
        np.testing.assert_allclose(sorted(set(c[1:].tolist())), [0.1, 0.5])
        self.assertEqual(set(D.HIGH) | set(D.LOW), set(self.E.ACTIONS) - {"null_response"})

    def test_reward_is_plus_minus_r1_minus_cost(self):
        c = D.action_costs(self.E)
        A = self.E.ACTIONS
        joint = np.asarray([A.index("decoy_network_resource"), A.index("decoy_file"), 0, 0])
        self.assertAlmostEqual(D.drd_reward({"engaged": True}, joint, c), 1.0 - 0.6, places=6)
        self.assertAlmostEqual(D.drd_reward({"engaged": False}, joint, c), -1.0 - 0.6, places=6)
        self.assertAlmostEqual(D.drd_reward({"engaged": False}, np.zeros(4, np.int64), c), -1.0)

    def test_state_is_temarls_local_observations_plus_counts(self):
        env, cfg = self._env()
        enc = D.StateEncoder(self.E, cfg.k_capacity)
        env.step([self.E.ACTIONS.index("decoy_file"), 0, 0, 0])
        s = enc(env)
        self.assertEqual(s.shape, (enc.dim,))
        np.testing.assert_array_equal(s[:-2], env.local_obs().ravel())
        np.testing.assert_allclose(s[-2:], [0.0, 0.5])            # one low-interaction decoy, K = 2

    def test_policy_is_greedy_and_legal(self):
        env, cfg = self._env()
        enc = D.StateEncoder(self.E, cfg.k_capacity)
        torch.manual_seed(0)
        actor, _ = D.make_nets(enc.dim, 171)
        pol = D.DRDPPOPolicy(self.E, actor.state_dict(), cfg.k_capacity)
        a1, a2 = pol(env), pol(env)
        self.assertEqual(a1, a2)
        self.assertLessEqual(sum(x != self.E.NULL for x in a1), 2)

    def test_actor_has_one_hidden_layer_of_32(self):
        actor, _ = D.make_nets(10, 171)
        lin = [m for m in actor if isinstance(m, torch.nn.Linear)]
        self.assertEqual([(m.in_features, m.out_features) for m in lin], [(10, 32), (32, 171)])

    def test_no_clairvoyant_or_hidden_information(self):
        src = inspect.getsource(D)
        for name in ("peek_next_command", "peek_next_zone", "PAYOFF", ".global_state(", ".burned", ".progress",
                     "history_window", "test_inputs"):
            self.assertNotIn(name, src)

    def test_training_budget_matches_temarl(self):
        hp = D.ASSUMED_HP
        self.assertEqual((2_000_000 // (hp["n_envs"] * hp["rollout_len"])) * hp["n_envs"] * hp["rollout_len"],
                         1_998_848)


class CellChecks(unittest.TestCase):
    """compare() accepts only a sealed, full-budget v1.0 cell (synthetic rows; no test data read)."""

    def test_cell_identity_and_seal(self):
        import hashlib, json, tempfile
        import run_drdppo as R
        old = R.OUT
        R.OUT = Path(tempfile.mkdtemp(prefix="drd_cellcheck_"))
        try:
            dest = R.cell_dir("camlds", "F", 3)
            dest.mkdir(parents=True)
            blob = json.dumps({"test": [{"run": "r", "scenario": "s", "horizon": 5, "p1": 1.0}]},
                              sort_keys=True).encode()
            (dest / "sealed_test.json").write_bytes(blob)
            rec = {"version": D.VERSION, "world": "camlds", "fold": "F", "seed": 3, "env_steps": R.ENV_STEPS,
                   "paper_hp": D.PAPER_HP, "assumed_hp": D.ASSUMED_HP, "eval_repeats": R.RD.REPEATS,
                   "test_seed": R.RD.TEST_SEED + 3, "sealed_test_sha256": hashlib.sha256(blob).hexdigest()}
            R.write_json(dest / "result.json", rec)
            self.assertEqual(len(R._drd_rows("camlds", "F", 3)), 1)           # JSON round trip still equal
            R.write_json(dest / "result.json", {**rec, "env_steps": 500})
            with self.assertRaises(RuntimeError):
                R._drd_rows("camlds", "F", 3)                                  # short smoke-size budget
            R.write_json(dest / "result.json", {**rec, "sealed_test_sha256": "0" * 64})
            with self.assertRaises(RuntimeError):
                R._drd_rows("camlds", "F", 3)                                  # tampered test output
        finally:
            R.OUT = old


class CasinoLimit(unittest.TestCase):
    def test_casinolimit_smoke_in_its_own_process(self):
        code = ("import sys; sys.path.insert(0, r'%s'); import run_drdppo as R; R.smoke('casinolimit')") % HERE
        r = subprocess.run([sys.executable, "-W", "ignore", "-c", code], capture_output=True, text=True)
        self.assertIn("SMOKE PASS (casinolimit)", r.stdout, r.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
