"""Environment-only tests for the mission overlay."""
import unittest

import test_sim as fixtures
from mission_env import Action, LinkCase, MissionEnv, ZONES
from sim import ConcurrentEnv, E


class MissionTests(unittest.TestCase):
    def setUp(self):
        base = fixtures.specs(fixtures.RUNS[0], 1, 10)[0]
        positions = [E.AGENT_ZONE[0]] * 3
        self.specs = [fixtures._spec(base, positions, [False] * 3, run) for run in ("a", "b")]
        self.offsets = (0, 0)
        self.empty = [Action()] * len(ZONES)

    def outcome(self, incident, busy, votes):
        env = MissionEnv(fixtures.CFG)
        case = LinkCase(0, ZONES[0], ZONES[1], incident, busy)
        obs = env.reset(self.specs, self.offsets, [case])
        self.assertEqual(tuple(row["zone"] for row in obs), ZONES)
        self.assertEqual(obs[0]["link"]["incident"], incident)
        self.assertIsNone(obs[0]["link"]["service_in_use"])
        self.assertIsNone(obs[1]["link"]["incident"])
        self.assertIsNone(obs[2]["link"])
        self.assertFalse(any(row["seen"] for row in obs))
        signals = self.empty.copy()
        signals[:2] = [Action(send=incident), Action(send=busy)]
        obs, _, _, info = env.step(signals)
        self.assertIsNone(info["mission"])
        self.assertEqual(obs[0]["link"]["message"], busy)
        self.assertEqual(obs[1]["link"]["message"], incident)
        self.assertFalse(obs[1]["seen"])
        actions = self.empty.copy()
        actions[:2] = [Action(vote=votes[0]), Action(vote=votes[1])]
        _, _, _, info = env.step(actions)
        env.step(self.empty)
        self.assertEqual(env.summary()["cases_resolved"], 1)
        return info["mission"]

    def test_two_endpoints_needed_and_busy_service_has_cost(self):
        unilateral = self.outcome(True, False, (True, False))
        jointly = self.outcome(True, False, (True, True))
        busy = self.outcome(True, True, (True, True))
        self.assertTrue(unilateral["missed"])
        self.assertTrue(jointly["contained"])
        self.assertEqual(jointly["penalty"], 0)
        self.assertTrue(busy["outage"])
        self.assertGreater(busy["penalty"], unilateral["penalty"])

    def test_local_votes_can_use_complementary_private_facts(self):
        penalties = []
        for incident, busy in ((False, False), (False, True), (True, False), (True, True)):
            penalties.append(self.outcome(incident, busy, (incident, not busy))["penalty"])
        self.assertEqual(penalties, [0, 0, 0, 2])

    def test_original_stream_metrics_and_rewards_match_when_no_cases(self):
        env = MissionEnv(fixtures.CFG)
        baseline = ConcurrentEnv(fixtures.CFG).reset(self.specs, self.offsets)
        env.reset(self.specs, self.offsets)
        while not baseline.done:
            _, reward, done, info = env.step(self.empty)
            other_reward, other_done, other_info = baseline.step([0] * len(ZONES))
            self.assertEqual((reward, done, info["replay"]), (other_reward, other_done, other_info))
        self.assertEqual(env.summary()["streams"], baseline.stream_stats())

    def test_overlapping_cases_are_rejected(self):
        env = MissionEnv(fixtures.CFG)
        cases = [LinkCase(t, ZONES[0], ZONES[1], True, False) for t in (0, 1)]
        with self.assertRaisesRegex(ValueError, "overlap"):
            env.reset(self.specs, self.offsets, cases)


if __name__ == "__main__":
    unittest.main()
