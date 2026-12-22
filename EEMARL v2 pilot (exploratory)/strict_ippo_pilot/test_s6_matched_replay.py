"""Checks for step attribution and episode pairing."""
import unittest

import run_s6_matched_replay as replay


class ReplayTests(unittest.TestCase):
    def test_local_budget_failure_differs_from_denial_elsewhere(self):
        zone = replay.E.AGENT_ZONE[0]
        info = dict(t=2, zone=zone, proposed=[2, 0, 0, 0], executed=[0, 0, 0, 0],
                    denied=1, engaged=False, objective=True, rho=0.1)
        row = replay.opportunity(info, False)
        self.assertEqual(row["failure"], "local budget denial")
        self.assertEqual(row["denied_elsewhere"], 0)
        info.update(proposed=[0, 2, 0, 0])
        row = replay.opportunity(info, False)
        self.assertEqual(row["failure"], "ordinary")
        self.assertEqual(row["denied_elsewhere"], 1)

    def test_exposure_precedence_and_success_after_denial(self):
        zone = replay.E.AGENT_ZONE[0]
        info = dict(t=2, zone=zone, proposed=[2, 0, 0, 0], executed=[0, 0, 0, 0],
                    denied=1, engaged=False, objective=True, rho=0.1)
        row = replay.opportunity(info, True)
        self.assertEqual(row["failure"], "already exposed")
        self.assertTrue(row["denied_here"])
        info.update(engaged=True, objective=False)
        self.assertIsNone(replay.opportunity(info, False)["failure"])

    def test_high_and_lure_failure_remain_distinct(self):
        zone = replay.E.AGENT_ZONE[0]
        for action, failure in ((2, "high failed"), (4, "lure failed")):
            info = dict(t=2, zone=zone, proposed=[action, 0, 0, 0], executed=[action, 0, 0, 0],
                        denied=0, engaged=False, objective=True, rho=0.1)
            self.assertEqual(replay.opportunity(info, False)["failure"], failure)

    def test_pairs_require_matching_identity_and_ignore_ineligible_rows(self):
        a = dict(run="same", repeat=0, p1=1, protected=0)
        b = dict(a, protected=1)
        result = dict(learners={"MAPPO": {"episodes": [a, dict(a, repeat=1, p1=0)]},
                                "IPPO": {"episodes": [b, dict(b, repeat=1, p1=0)]}})
        self.assertEqual(replay.paired(result), {(False, True): 1})
        b["repeat"] = 2
        with self.assertRaisesRegex(ValueError, "Paired episode"):
            replay.paired(result)
