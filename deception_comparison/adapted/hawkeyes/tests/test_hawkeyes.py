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

import common as CM
CM.load_world("camlds")
import hawkeyes_adapter as D


def _env(seed=123):
    import run_d1
    import run_d12 as RD
    cfg, ms = RD.config("camlds")
    fold = RD.world_folds("camlds")[0]
    tr = run_d1.P.runs(fold, "train")
    spec = run_d1.specs(tr[:1], seed, 1, cfg)[0]
    env = CM.E.CommandEngagementEnv(cfg, ms)
    env.reset(spec)
    return env, cfg, ms, tr, fold


class TestHawkeyes(unittest.TestCase):
    E = CM.E

    def test_published_hyperparameters(self):
        hp = D.PAPER_HP
        self.assertEqual((hp["lr"], hp["gamma"], hp["value_coef"]), (1e-3, 0.99, 0.5))
        self.assertEqual((hp["entropy_coef"], hp["grad_clip"]), (0.0, None))
        self.assertEqual((hp["reward_trap"], hp["reward_loss"]), (1.0, -1.0))
        self.assertEqual(hp["n_honeypots"], 2)

    def test_network_is_the_rebuilds(self):
        a = D.Agents(self.E, self.E.N_AGENTS)
        self.assertEqual(len(a.nets), 2)
        lin = [m for m in a.nets[0].modules() if isinstance(m, torch.nn.Linear)]
        self.assertEqual([(m.in_features, m.out_features) for m in lin],
                         [(4, 2048), (2048, 1024), (1024, 512), (512, 64), (64, 20), (64, 1)])

    def test_actions_zone_times_type(self):
        self.assertEqual(D.n_actions(self.E), 20)
        seen = {D.decode(self.E, a) for a in range(20)}
        self.assertEqual(len(seen), 20)
        self.assertTrue(all(1 <= t <= 5 for _, t in seen))

    def test_two_honeypots_never_share_a_zone(self):
        env, *_ = _env()
        torch.manual_seed(0)
        a = D.Agents(self.E, self.E.N_AGENTS)
        g = torch.Generator().manual_seed(1)
        mask = D.action_mask(self.E, list(range(4)))
        for _ in range(200):
            ch, _ = a.act(D.state(self.E, env), mask, gen=g)
            self.assertNotEqual(D.decode(self.E, ch[0])[0], D.decode(self.E, ch[1])[0])
            self.assertLessEqual(int((D.joint_action(self.E, ch) != self.E.NULL).sum()), 2)
        one = D.action_mask(self.E, [0])                                # only one zone allowed: second is idle
        ch, _ = a.act(D.state(self.E, env), one, gen=g)
        self.assertIsNone(ch[1])

    def test_state_is_defended_zone_alerts_only(self):
        env, *_ = _env()
        for _ in range(6):
            env.step([0, 0, 0, 0])
        s = D.state(self.E, env)
        self.assertEqual(s.shape, (4,))
        np.testing.assert_array_equal(s, env.local_obs()[:, self.E.O_MYCOMP])    # what TEMARL's agents see

    def test_reward_eq11(self):
        env, *_ = _env()
        env.done, env.objective = False, False
        self.assertEqual(D.reward(env, {"engaged": True}), 1.0)
        self.assertEqual(D.reward(env, {"engaged": False}), 0.0)
        env.done, env.objective = True, True
        self.assertEqual(D.reward(env, {"engaged": False}), -1.0)
        env.done, env.objective = True, False
        self.assertEqual(D.reward(env, {"engaged": False}), 0.0)

    def test_ungated_never_reads_the_target(self):
        env, cfg, ms, tr, _ = _env()
        topo = D.Topology(self.E, tr)
        env.compromised[:] = 1.0
        env.target = "not a zone"                       # any use of the target would fail
        self.assertEqual(D.allowed_groups(self.E, env, topo, "ungated"), [0, 1, 2, 3])
        with self.assertRaises(Exception):
            D.allowed_groups(self.E, env, topo, "gated")

    def test_gated_arm_is_camlds_only(self):
        with self.assertRaises(ValueError):
            D.train(None, None, None, "casinolimit", [], [], None, 0, 10, 10, "gated")

    def test_cache_gives_identical_training(self):
        """The probability cache changes speed only: training with and without it is bit-identical."""
        import run_d12 as RD
        env, cfg, ms, tr, fold = _env()
        va = RD.specs("camlds", fold, "val", 0, cfg)[:2]

        def run():
            r = D.train(self.E, CM.evaluate, CM.summary, "camlds", tr[:5], va, cfg, 0, 400, ms, "ungated",
                        n_checks=2)
            return r["state"], r["curve"]

        s1, c1 = run()
        orig = D.Agents._p

        def nocache(self, d, x, m):
            with torch.no_grad():
                logits, _ = self.nets[d](torch.as_tensor(x).unsqueeze(0), m.unsqueeze(0))
            return torch.softmax(logits[0], -1)

        D.Agents._p = nocache
        try:
            s2, c2 = run()
        finally:
            D.Agents._p = orig
        self.assertEqual(c1, c2)
        for a, b in zip(s1, s2):
            for k in a:
                self.assertTrue(torch.equal(a[k], b[k]), k)

    def test_no_clairvoyant_or_hidden_information(self):
        src = inspect.getsource(D)
        for name in ("peek_next_command", "peek_next_zone", "PAYOFF", ".global_state(", ".burned", ".progress",
                     "history_window", "test_inputs", "goal_cmd", "env.spec"):
            self.assertNotIn(name, src)

    def test_selection_key(self):
        self.assertGreater(D.selection_key("camlds", {"P1": 0.5, "E1": 1.0}),
                           D.selection_key("camlds", {"P1": 0.4, "E1": 9.0}))
        self.assertEqual(D.selection_key("casinolimit", {"P1": None, "E1": 3.0}), (3.0,))


class CellChecks(unittest.TestCase):
    """compare() accepts only a sealed, full-budget v1.0 cell of the right arm (synthetic rows; no test data)."""

    def test_cell_identity_and_seal(self):
        import hashlib, json, tempfile
        import run_hawkeyes as R
        old = R.OUT
        R.OUT = Path(tempfile.mkdtemp(prefix="hawk_cellcheck_"))
        try:
            dest = R.cell_dir("camlds", "ungated", "F", 3)
            dest.mkdir(parents=True)
            blob = json.dumps({"test": [{"run": "r", "scenario": "s", "horizon": 5, "p1": 1.0}]},
                              sort_keys=True).encode()
            (dest / "sealed_test.json").write_bytes(blob)
            rec = {"version": D.VERSION, "arm": "ungated", "world": "camlds", "fold": "F", "seed": 3,
                   "env_steps": R.ENV_STEPS, "paper_hp": D.PAPER_HP, "eval_repeats": R.RD.REPEATS,
                   "test_seed": R.RD.TEST_SEED + 3, "sealed_test_sha256": hashlib.sha256(blob).hexdigest()}
            R.write_json(dest / "result.json", rec)
            self.assertEqual(len(R._hawk_rows("camlds", "ungated", "F", 3)), 1)
            for bad in ({"env_steps": 500}, {"sealed_test_sha256": "0" * 64}, {"arm": "gated"}):
                R.write_json(dest / "result.json", {**rec, **bad})
                with self.assertRaises(RuntimeError):
                    R._hawk_rows("camlds", "ungated", "F", 3)
        finally:
            R.OUT = old


class Smoke(unittest.TestCase):
    def _smoke(self, world):
        code = ("import sys; sys.path.insert(0, r'%s'); import run_hawkeyes as R; R.smoke('%s')") % (HERE, world)
        r = subprocess.run([sys.executable, "-W", "ignore", "-c", code], capture_output=True, text=True)
        self.assertIn(f"SMOKE PASS ({world})", r.stdout, r.stderr[-2000:])

    def test_camlds_smoke(self):
        self._smoke("camlds")

    def test_casinolimit_smoke(self):
        self._smoke("casinolimit")


if __name__ == "__main__":
    unittest.main()
