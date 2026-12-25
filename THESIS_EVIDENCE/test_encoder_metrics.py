"""Small hand-counted regression cases; does not read sealed test logits."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pc1_encoder_metrics as M


class MetricTests(unittest.TestCase):
    def test_hand_counted_multilabel(self):
        y = np.array([[1, 0, 1], [0, 1, 0]], dtype=bool)
        p = np.array([[1, 1, 0], [0, 1, 0]], dtype=bool)
        r = M.prf(y, p)  # TP=2, FP=1, FN=1
        self.assertAlmostEqual(r['micro_f1'], 2/3)
        self.assertAlmostEqual(r['hamming_loss'], 2/6)
        tm = M.TM(p.astype(float), y.astype(float), .3)
        for k in ('micro_precision', 'micro_recall', 'micro_f1'):
            self.assertAlmostEqual(r[k], tm[k])

    def test_stable_sigmoid_and_invalid_logits(self):
        with np.errstate(over='raise'):
            np.testing.assert_array_equal(M.sig([-10000, 0, 10000]), [0, .5, 1])
        with self.assertRaises(ValueError):
            M.sig([float('nan')])

    def test_ece_known_case_and_perfect(self):
        self.assertAlmostEqual(M.ece(np.array([1, 0]), np.array([.8, .2])), .2)
        self.assertEqual(M.ece(np.array([1, 0]), np.array([1., 0.])), 0)

    def test_calibration_hand_counted(self):
        y = np.zeros((20, 2), bool); y[:10, 0] = True             # label 0: 10 positives; label 1: none
        q = np.zeros((20, 2)); q[:10, 0] = .8; q[10:, 0] = .2; q[:, 1] = .05
        c, per = M.calibration(y, q)
        self.assertAlmostEqual(c['brier_pos'], .04)                # (1 - .8)^2
        self.assertAlmostEqual(c['brier_neg'], (10 * .04 + 20 * .0025) / 30)
        self.assertAlmostEqual(c['mean_q_pos'], .8)
        self.assertAlmostEqual(c['candidate_share'], .5)           # only label 0 entries have q >= 0.1
        self.assertAlmostEqual(c['ece_candidates'], .2)            # bins .8 (rate 1) and .2 (rate 0)
        self.assertEqual(c['classwise_labels'], 1)                 # label 1 has fewer than MIN_POS positives
        self.assertAlmostEqual(c['classwise_ece_mean'], .2)
        self.assertEqual(set(per), {0})
        r = M.reliability(y, q)
        self.assertEqual(r[0].sum(), 40)
        self.assertEqual(r[2].sum(), 10)
        with self.assertRaises(ValueError):
            M.calibration(np.zeros((2, 2), bool), np.zeros((2, 2)))

    def test_invalid_seed_requests(self):
        for seeds in ([], [0, 0]):
            with self.assertRaises(ValueError):
                M.main(seeds=seeds)

    def test_saved_checks_and_report_reconstruction(self):
        saved = json.loads((M.OUT/'encoder_extra.json').read_text(encoding='utf-8'))
        checks = saved['_check_against_table_1T']
        self.assertEqual(len(checks), 6)
        for c in checks:
            self.assertTrue(c['match'])
            self.assertAlmostEqual(c['table_1T'], c['recomputed'], places=6)
            self.assertEqual(c['recomputed'], saved[c['encoder']][c['family']]['micro_f1']['mean'])
        self.assertEqual(sum(saved['_examples']['category_counts'].values()), 790)
        for g in saved['_unseen_labels'].values():
            self.assertAlmostEqual(g['share'], g['never_in_training']/g['test_positives'])
        with tempfile.TemporaryDirectory() as tmp, patch.object(M, 'OUT', Path(tmp)):
            M.write_md(saved)
            self.assertTrue((Path(tmp)/'ENCODER_EXTRA.md').is_file())


if __name__ == '__main__':
    unittest.main()
