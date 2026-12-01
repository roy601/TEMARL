import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(ROOT)
sys.path[:0] = [ROOT, os.path.join(REPO, "kuwano_repro")]

import compare as C  # noqa: E402
import kuwano as KW  # noqa: E402


class ComparisonTests(unittest.TestCase):
    def test_pinned_inputs(self):
        C.check_inputs()

    def test_fast_scores_equal_validated_implementation(self):
        data = KW.load(os.path.join(REPO, "kuwano_repro", "data", "derived"), "11.0")
        labels = C.load_labels("camlds_real/out/vocab.json")
        for observed in (frozenset({"T1078"}), frozenset({"T1059", "T1078", "T1047"})):
            fast = C.fast_scores(observed, data, labels)
            reference, _ = KW.recommend_limit(observed, data, k=C.K, tiebreak="name")
            self.assertEqual(fast, {t: reference[t] for t in labels})

    def test_cam_sealed_points_match_frozen_truth(self):
        truth, _ = C.cam_truth()
        rows = C.read_jsonl(os.path.join(REPO, "idea01_kuwano", "sealed", "predictions.jsonl"))
        selected = [r for r in rows if r["condition"] in C.KUWANO_NAMES]
        self.assertEqual(len(selected), 3 * (790 + 331))
        for row in selected:
            key = (row["family"], row["fold"], row["run"], row["exec_index"], row["pos"])
            self.assertIn(key, truth)

    def test_label_spaces(self):
        self.assertEqual(len(C.load_labels("camlds_real/out/vocab.json")), 81)
        self.assertEqual(len(C.load_labels("casinolimit_real/out/vocab.json")), 66)


if __name__ == "__main__":
    unittest.main()

