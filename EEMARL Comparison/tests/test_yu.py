# -*- coding: utf-8 -*-
"""Tests for adapted Yu 2022 (prediction_yu/yu.py). Training and validation windows only; no test target is read."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import torch

from common.core import cells
from prediction_yu import yu as Y


class Model(unittest.TestCase):
    def setUp(self):
        torch.manual_seed(0)
        self.x = (torch.rand(4, 16, 81) < 0.05).float()
        self.m = torch.ones(4, 16)
        self.m[:, :6] = 0.0
        self.x[:, :6] = 0.0

    def test_output_is_a_distribution_for_every_unit(self):
        for u in Y.UNITS:
            p = torch.exp(Y.Seq2SeqAttention(u).eval()(self.x, self.m))
            self.assertEqual(tuple(p.shape), (4, 81))
            self.assertTrue(torch.allclose(p.sum(1), torch.ones(4), atol=1e-5))

    def test_left_padding_is_ignored(self):
        for u in Y.UNITS:
            net = Y.Seq2SeqAttention(u).eval()
            noisy = self.x.clone()
            noisy[:, :6] = 1.0                                    # garbage under the mask
            self.assertTrue(torch.allclose(net(self.x, self.m), net(noisy, self.m), atol=1e-6))

    def test_paper_settings(self):
        net = Y.Seq2SeqAttention("LSTM")
        self.assertEqual(net.enc.hidden_size, 64)                # Sec. 4.1
        self.assertEqual(Y.PRIMARY_UNIT, "LSTM")                 # Table 4
        self.assertEqual(Y.HP["output_length"], 1)

    def test_loss_is_cross_entropy_to_the_uniform_target_set(self):
        net = Y.Seq2SeqAttention("GRU").eval()
        y = torch.zeros(4, 81)
        y[:, [3, 7]] = 1.0
        lp = net(self.x, self.m)
        self.assertAlmostEqual(float(net.loss(self.x, self.m, y)), float(-(lp[:, [3, 7]].mean(1)).mean()), places=5)


class Decisions(unittest.TestCase):
    def test_argmax_always_and_threshold(self):
        p = np.full((2, 81), 0.001)
        p[0, 5], p[0, 9] = 0.6, 0.1
        p[1, 2] = 0.04
        d = Y.decide(p, 0.05)
        self.assertEqual(set(np.flatnonzero(d[0])), {5, 9})
        self.assertEqual(set(np.flatnonzero(d[1])), {2})          # below threshold, but the arg-max
        self.assertEqual(set(np.flatnonzero(Y.decide(p, 0.5)[0])), {5})

    def test_threshold_ties_take_the_smallest(self):
        p = np.full((1, 81), 0.001)
        p[0, 4] = 0.9
        y = np.zeros((1, 81))
        y[0, 4] = 1.0
        self.assertEqual(Y.select_threshold(p, y), min(Y.DECISION_GRID))


class Cell(unittest.TestCase):
    def test_short_cell_end_to_end(self):
        f = cells.folds()[0]
        with tempfile.TemporaryDirectory() as d:
            rec = Y.run_cell("RNN", f, 0, out=Path(d), cap=128)
            self.assertTrue(Y.cell_complete("RNN", f, 0, out=Path(d), cap=128))
            self.assertFalse(Y.cell_complete("RNN", f, 1, out=Path(d), cap=128))
            self.assertIn(rec["threshold"], Y.DECISION_GRID)
            self.assertFalse(rec["sealed_test_read"])
            self.assertEqual(rec["n_test_windows"], len(Y._registry().data.fold_data(f)["test_inputs"][0]))
            again = Y.run_cell("RNN", f, 0, out=Path(d) / "b", cap=128)
            self.assertEqual(again["sealed_test_sha256"], rec["sealed_test_sha256"])   # deterministic

    def test_freeze_refuses_overwrite_and_detects_changes(self):
        with tempfile.TemporaryDirectory() as d:
            fz = Path(d) / "F.json"
            Y.freeze("2026-12-10", path=fz)
            with self.assertRaises(SystemExit):
                Y.freeze("2026-12-10", path=fz)
            Y.require_freeze(fz)
            rec = json.loads(fz.read_text(encoding="utf-8"))
            rec["code"]["prediction_yu/yu.py"] = "0" * 64
            fz.write_text(json.dumps(rec), encoding="utf-8")
            with self.assertRaises(SystemExit):
                Y.require_freeze(fz)


if __name__ == "__main__":
    unittest.main()
