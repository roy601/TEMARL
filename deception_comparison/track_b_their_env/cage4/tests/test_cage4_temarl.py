# -*- coding: utf-8 -*-
"""Rules of TEMARL in CAGE 4 (DESIGN.md CG1-CG10). Run with the CAGE 4 reproduction's venv:

    reproductions/cage4/external/venv/Scripts/python.exe -m unittest discover \
        -s deception_comparison/track_b_their_env/cage4/tests
"""
import importlib.util
import random
import sys
import unittest
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cage4_temarl as G  # noqa: E402

REPRO = G.REPO / "reproductions" / "cage4"


def first_valid(env, agent):
    return next(i for i, ok in enumerate(env.action_mask(agent)) if ok)


class TheirCodeUnchanged(unittest.TestCase):
    def test_pinned_clone(self):
        sys.path.insert(0, str(REPRO))
        import fetch
        self.assertEqual(fetch.check(), [])

    def test_official_scoring_identical(self):                       # CG9
        spec = importlib.util.spec_from_file_location("cage4_repro_run", REPRO / "run.py")
        rr = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rr)

        class A:
            def __init__(self, env, name):
                self.env, self.name = env, name

            def get_action(self, obs, space):
                return first_valid(self.env, self.name)

        env1 = G.make_env(100, 25)
        ours = G.official_episode(env1, lambda env, a, obs, hist: first_valid(env, a),
                                  G.Histories(None, False), 25)
        env2 = G.make_env(100, 25)
        theirs = rr.episode(env2, {a: A(env2, a) for a in G.AGENTS})
        self.assertEqual(ours, theirs)


class History(unittest.TestCase):
    def test_window_is_past_only(self):                              # CG3
        seq = [np.full(3, i, np.float32) for i in range(6)]
        x, m = G.window(seq, 4, 3)
        self.assertEqual(int(m.sum()), 4)
        np.testing.assert_array_equal(x[-1], seq[3])

    def test_encoder_causal_and_padding(self):                       # CG4
        torch.manual_seed(0)
        enc = G.ObsEncoder(10).eval()
        x = (torch.rand(1, G.W, 10) > 0.5).float()
        m = torch.ones(1, G.W)
        m[0, :4] = 0.0
        x[0, :4] = 0.0
        a = enc.states(x, m)
        x2 = x.clone()
        x2[0, 12] = 1 - x2[0, 12]
        torch.testing.assert_close(enc.states(x2, m)[0, 4:12], a[0, 4:12])
        self.assertFalse(bool(torch.isnan(a).any()))


class Policy(unittest.TestCase):
    def test_masked_actions_never_sampled(self):                     # CG1
        actor = G.Actor(5, 7)
        mask = torch.tensor([[False, True, False, False, True, False, False]])
        d = actor.dist(torch.randn(1, 5), mask)
        picks = {int(d.sample()) for _ in range(300)}
        self.assertTrue(picks <= {1, 4})

    def test_evaluation_seeds_blocked(self):                         # CG9
        with self.assertRaises(PermissionError):
            G.evaluate(None, None, False, [0], 1, 5)

    def test_same_seed_same_training(self):
        a = G.train(2, 2 * G.HP["n_envs"] * 10, {"small": None, "big": None}, False, steps=10, n_evals=1, val_episodes=1)
        b = G.train(2, 2 * G.HP["n_envs"] * 10, {"small": None, "big": None}, False, steps=10, n_evals=1, val_episodes=1)
        self.assertEqual(a["curve"], b["curve"])


if __name__ == "__main__":
    unittest.main()
