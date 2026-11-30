# -*- coding: utf-8 -*-
"""QMIX rules (DESIGN.md QA1-QA7). Training and validation runs only.

    python -m unittest discover -s deception_comparison/track_a_our_env/qmix/tests
"""
import inspect
import sys
import unittest
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import qmix_d12 as Q  # noqa: E402

CM = Q.CM
E = CM.load_world("camlds")
NAME, CFG, TRAIN, VAL, MS = CM.world_data(0, 0, repeats=1)


class Settings(unittest.TestCase):
    def test_pymarl_values(self):                                  # QA1
        want = {"gamma": 0.99, "batch_size": 32, "buffer_size": 5000, "lr": 0.0005, "optim_alpha": 0.99,
                "optim_eps": 0.00001, "grad_norm_clip": 10, "rnn_hidden_dim": 64, "epsilon_finish": 0.05,
                "epsilon_anneal_time": 50000, "target_update_interval": 200, "double_q": True,
                "mixing_embed_dim": 32, "hypernet_embed": 64}
        for k, v in want.items():
            self.assertEqual(Q.HP[k], v, k)


class Modules(unittest.TestCase):
    def test_mixer_is_monotonic(self):                              # QMIX's defining property
        mix = Q.QMixer(4, E.GLOBAL_DIM)
        qs = torch.randn(5, 1, 4, requires_grad=True)
        s = torch.randn(5, 1, E.GLOBAL_DIM)
        mix(qs, s).sum().backward()
        self.assertTrue(bool((qs.grad >= 0).all()))

    def test_inputs(self):                                          # QA2
        x = Q.agent_inputs(np.zeros((E.N_AGENTS, E.LOCAL_DIM), np.float32), np.array([0, 1, 2, 5]),
                           E.N_AGENTS, E.N_ACTIONS)
        self.assertEqual(x.shape, (E.N_AGENTS, E.LOCAL_DIM + E.N_ACTIONS + E.N_AGENTS))
        self.assertEqual(x[3, E.LOCAL_DIM + 5], 1.0)
        np.testing.assert_array_equal(x[:, -E.N_AGENTS:], np.eye(E.N_AGENTS))

    def test_padding_marks_last_step_terminal(self):                # QA5, QA6
        ep = lambda L: {"inputs": np.zeros((L + 1, 4, 3), np.float32), "states": np.zeros((L + 1, 2), np.float32),
                        "actions": np.zeros((L, 4), np.int64), "rewards": np.ones(L, np.float32)}
        X, S, A, R, TERM, MASK = Q.pad_batch([ep(3), ep(5)])
        self.assertEqual(tuple(MASK.sum(1).tolist()), (3.0, 5.0))
        self.assertEqual(TERM[0, 2].item(), 1.0)
        self.assertEqual(TERM[1, 4].item(), 1.0)
        self.assertEqual(TERM.sum().item(), 2.0)

    def test_buffer_is_bounded_and_float16(self):
        b = Q.Buffer(3)
        for i in range(5):
            b.add({"inputs": np.full((2, 1, 1), i, np.float32), "actions": np.zeros((1, 1), np.int64)})
        self.assertEqual(len(b.eps), 3)
        self.assertEqual(b.eps[0]["inputs"].dtype, np.float16)


class Learning(unittest.TestCase):
    def test_same_seed_same_training(self):
        a = Q.train(TRAIN, VAL, CFG, 1, 1500, MS, n_evals=2)
        b = Q.train(TRAIN, VAL, CFG, 1, 1500, MS, n_evals=2)
        self.assertEqual(a["curve"], b["curve"])

    def test_greedy_policy_runs_an_episode(self):
        agent = Q.RNNAgent(E.LOCAL_DIM + E.N_ACTIONS + E.N_AGENTS, E.N_ACTIONS)
        rows = CM.evaluate(Q.QmixPolicy(agent), VAL, CFG, MS)
        self.assertEqual(len(rows), len(VAL))
        self.assertTrue(all("dwell" in r for r in rows))

    def test_train_has_no_test_input(self):
        self.assertNotIn("test", " ".join(inspect.signature(Q.train).parameters))


if __name__ == "__main__":
    unittest.main()
