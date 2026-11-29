# -*- coding: utf-8 -*-
"""The report's rules, on made-up numbers only (no result file is read).

    python -m unittest discover -s reproductions/hawkeyes2025/tests
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import report_hawk as R  # noqa: E402
import run  # noqa: E402


def s(mean, lo, hi):
    return {"mean": mean, "lo": lo, "hi": hi}


class Rules(unittest.TestCase):
    def test_every_tolerance_text_is_known(self):
        known = {R.RULE_CI, R.RULE_ABOVE85, R.RULE_BELOW75, R.RULE_NEAR100}
        for t in R.read_targets():
            if not t["tolerance"].upper().startswith("NOT ATTEMPTED"):
                self.assertIn(t["tolerance"], known, t["id"])

    def test_every_attempted_target_has_a_source(self):
        ids = {t["id"] for t in R.read_targets() if not t["tolerance"].upper().startswith("NOT ATTEMPTED")}
        self.assertEqual(ids, set(R.SOURCE))

    def test_source_jobs_exist_in_the_job_list(self):
        names = {run.job_name(j) for j in run.job_list()}
        for tid, (sc, rd, me, po, fnr, _) in R.SOURCE.items():
            self.assertIn(R.job_name(sc, rd, me, po, fnr, 0), names, tid)

    def test_ci_rule(self):
        self.assertEqual(R.verdict(R.RULE_CI, "50", s(49, 48, 50.5)), "MATCH")
        self.assertEqual(R.verdict(R.RULE_CI, "50", s(48.1, 47.5, 48.7)), "CLOSE")
        self.assertEqual(R.verdict(R.RULE_CI, "50", s(47.9, 47.5, 48.3)), "NO MATCH")
        self.assertEqual(R.verdict(R.RULE_CI, "100", s(100, 100, 100)), "MATCH")   # zero spread

    def test_above85(self):
        self.assertEqual(R.verdict(R.RULE_ABOVE85, ">85", s(87, 85.5, 88.5)), "MATCH")
        self.assertEqual(R.verdict(R.RULE_ABOVE85, ">85", s(86, 84, 88)), "CLOSE")
        self.assertEqual(R.verdict(R.RULE_ABOVE85, ">85", s(83, 82, 84)), "NO MATCH")

    def test_below75_needs_both(self):
        self.assertEqual(R.verdict(R.RULE_BELOW75, "<75", s(60, 58, 62), s(40, 38, 42)), "MATCH")
        self.assertEqual(R.verdict(R.RULE_BELOW75, "<75", s(74, 72, 76), s(40, 38, 42)), "CLOSE")
        self.assertEqual(R.verdict(R.RULE_BELOW75, "<75", s(78, 77, 79), s(40, 38, 42)), "NO MATCH")

    def test_near100(self):
        self.assertEqual(R.verdict(R.RULE_NEAR100, "~100", s(97, 96, 98)), "MATCH")
        self.assertEqual(R.verdict(R.RULE_NEAR100, "~100", s(96, 95, 97)), "CLOSE")
        self.assertEqual(R.verdict(R.RULE_NEAR100, "~100", s(90, 89, 91)), "NO MATCH")

    def test_unknown_rule_refused(self):
        with self.assertRaises(SystemExit):
            R.verdict("MATCH if close", "1", s(1, 1, 1))

    def test_mean_ci(self):
        m = R.mean_ci([float(v) for v in range(10)])
        self.assertAlmostEqual(m["mean"], 4.5)
        self.assertAlmostEqual(m["hi"] - m["mean"], R.T975_DF9 * 3.0276503540974917 / 10 ** 0.5)

    def test_paper_verdict(self):
        rows = [{"primary": True, "id": "a", "verdict": "MATCH"}, {"primary": True, "id": "b", "verdict": "CLOSE"},
                {"primary": False, "id": "c", "verdict": "NO MATCH"}]
        self.assertTrue(R.paper_verdict(rows).startswith("partially replicated; primary targets not MATCH: b"))
        self.assertTrue(R.paper_verdict(rows[:1]).startswith("replicated"))
        self.assertTrue(R.paper_verdict([dict(rows[1], verdict="NO MATCH")]).startswith("not replicated"))


if __name__ == "__main__":
    unittest.main()
