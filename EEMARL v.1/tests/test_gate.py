# -*- coding: utf-8 -*-
"""Validation gate (fixes of 2026-12-06): genuine local vs coordinated privileged references, coordination events
reported, the fixed reference's P1 from its P1-fitted joint, unique runs keep their own scenario, and every hard
criterion EG1-EG4 is required."""
import copy
import unittest
from collections import Counter
from unittest.mock import patch

import numpy as np

import helpers as H
from eemarl.envs import gate as G
from eemarl.envs.env import EEMARLEnv
from eemarl.envs.rules import PRIMARY


class Logger:
    """Wraps a reference policy and records every joint action it returns, with the env's pending handoff."""
    def __init__(self, inner):
        self.inner, self.log = inner, []

    def __call__(self, env):
        a = np.asarray(self.inner(env), int)
        self.log.append((a.copy(), env.pending))
        return a


def _specs(n_runs=12, repeats=3):
    return H.specs(H.P.runs(H.fold0(), "train")[:n_runs], G.GATE_SEED, repeats)


class TestReferences(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.specs = _specs()
        cls.local, cls.coord = Logger(G.B.ClairvoyantLocalPolicy(H.cfg())), Logger(G.B.ClairvoyantCoordPolicy(H.cfg()))
        cls.s_local = G._summ(G._rows(cls.local, cls.specs, H.cfg(), PRIMARY))
        cls.s_coord = G._summ(G._rows(cls.coord, cls.specs, H.cfg(), PRIMARY))

    def test_local_reference_acts_only_in_one_zone_and_never_holds_a_receiver(self):
        for a, _ in self.local.log:
            self.assertLessEqual(int(np.count_nonzero(a)), 1)
        self.assertEqual(self.s_local["lure_chains"], 0.0)

    def test_coordinated_reference_holds_a_receiver_for_each_lure(self):
        lures = 0
        for a, pending in self.coord.log:
            self.assertLessEqual(sum(int(x) in G.HIGH_IDS for x in a), 2)            # within K: never denied
            if pending < 0 and any(int(x) in G.LURE_IDS for x in a):
                lures += 1
                self.assertEqual(sum(int(x) in G.HIGH_IDS for x in a), 1)
        self.assertGreater(lures, 0)
        self.assertEqual(self.s_coord["denied_requests"], 0.0)

    def test_coordination_changes_the_lure_outcomes(self):
        self.assertGreater(self.s_coord["lure_chains"], 0.0)
        self.assertEqual(self.s_coord["dead_ends"], 0.0)
        self.assertGreater(self.s_local["dead_ends"], 0.0)

    def test_budget_denials_are_counted_for_references(self):
        s = G._summ(G._rows(G.B.FixedJointPolicy([2, 5, 2, 5]), self.specs[:6], H.cfg(), PRIMARY))
        self.assertGreater(s["denied_requests"], 0.0)
        self.assertEqual(s["budget_binding_share"], 1.0)


class TestGateAggregation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fold = H.fold0()
        cls.joints = {"E1": [1, 1, 1, 1], "P1": [3, 5, 2, 4]}
        with patch.object(G, "fit_fixed", return_value=copy.deepcopy(cls.joints)):
            cls.f = G.gate_fold(cls.fold, H.cfg(), PRIMARY, repeats=2)

    def test_fixed_p1_comes_from_the_p1_joint(self):
        for run in H.P.runs(self.fold, "val"):
            rs = H.R.specs([run], G.GATE_SEED, 2, H.cfg())
            e1 = G._summ(G._rows(G.B.FixedJointPolicy(self.joints["E1"]), rs, H.cfg(), PRIMARY))
            p1 = G._summ(G._rows(G.B.FixedJointPolicy(self.joints["P1"]), rs, H.cfg(), PRIMARY))
            got = self.f["per_run"][run["id"]]["fixed"]
            self.assertEqual(got["E1"], e1["E1"])
            self.assertEqual(got["P1"], p1["P1"])

    def test_unique_run_keeps_its_own_scenario(self):
        other = copy.deepcopy(self.f)
        other["fold"], other["scenarios"] = "other", ["ZZ"]          # a second fold reusing the same runs
        c = G.criteria([self.f, other])
        want = Counter(m["scenario"] for m in self.f["run_meta"].values())
        self.assertEqual(c["reported"]["scenario_units"], dict(want))
        self.assertEqual(c["unique_validation_runs"], len(self.f["run_meta"]))
        self.assertEqual(c["validation_slots"], 2 * len(self.f["val_runs"]))

    def test_coordination_events_are_reported(self):
        c = G.criteria([self.f])
        ev = c["reported"]["coordination_events"]
        self.assertEqual(set(ev), {"random", "fixed", "clairvoyant", "clairvoyant_local"})
        for ref in ev.values():
            self.assertEqual(set(ref), {"lure_engagements", "lure_chains", "dead_ends", "denied_requests",
                                        "budget_binding_share"})

    def test_pass_requires_every_hard_criterion(self):
        c = G.criteria([self.f])
        self.assertEqual(c["pass"], all(v["pass"] for k, v in c.items() if k.startswith("EG")))
        self.assertEqual({k for k in c if k.startswith("EG")},
                         {"EG1_protection_measurable", "EG2_actions_change_outcomes", "EG3_headroom",
                          "EG4_room_above_random"})


def _unit(clair_e1, fixed_e1, scenario="S1"):
    m = lambda e1, p1: {"E1": e1, "P1": p1, "goal_reached": 1 - p1, "cost": 1.0, "multi_decoy_share": 0.0,  # noqa
                        "lure_chains": 0.0, "dead_ends": 0.0, "lure_engagements": 0.0, "denied_requests": 0.0,
                        "budget_binding_share": 0.0}
    refs = {"none": m(0.0, 0.0), "random": m(1.0, 0.1), "fixed": m(fixed_e1, 0.3), "greedy": m(2.0, 0.2),
            "planner": m(2.5, 0.25), "clairvoyant": m(clair_e1, 0.6), "clairvoyant_local": m(clair_e1 - 1, 0.5)}
    return {"refs": refs, "scenarios": [scenario],
            "recorded": {"defended_zones_visited_per_run": 1.0, "zone_change_rate": 0.0, "p1_eligible_runs": 1}}


class TestHardCriteria(unittest.TestCase):
    def test_no_headroom_fails_the_gate(self):
        units = [_unit(10.0 + i, 10.0 + i) for i in range(6)]           # clairvoyant == fixed on E1
        c = G._criteria_unique(units)
        self.assertTrue(c["EG2_actions_change_outcomes"]["pass"])
        self.assertFalse(c["EG3_headroom"]["pass"])
        self.assertFalse(c["pass"])

    def test_headroom_on_both_outcomes_passes(self):
        units = [_unit(12.0 + i, 8.0 + i) for i in range(6)]
        c = G._criteria_unique(units)
        self.assertTrue(c["EG3_headroom"]["pass"])
        self.assertTrue(c["pass"])


if __name__ == "__main__":
    unittest.main()


class TestBatchInvariance(unittest.TestCase):
    """Fix 2026-12-06 (external review): the random reference shared one generator across the episodes of an
    evaluation batch, so its actions changed with the batch size. Every reference and the random-response
    control must give the same proposed and executed actions and the same episodes for any batch size."""

    @classmethod
    def setUpClass(cls):
        from eemarl import cells
        from eemarl.marl import evaluate as EV
        cls.cells, cls.EV = cells, EV
        cls.cfg, cls.rules = cells.config()
        runs = H.P.runs(H.fold0(), "train")[:6]
        cls.specs = H.specs(runs, 123, 3)                       # 18 episodes of different lengths
        cls.labels = [{"run": s.run_id, "repeat": i} for i, s in enumerate(cls.specs)]

    def _run(self, batch, **kw):
        rows, tr = self.EV.evaluate(kw.pop("actor", None), self.specs, None, self.cfg, 64, self.rules,
                                    labels=self.labels, header={}, trace=True, batch=batch, **kw)
        return rows, tr

    def _same(self, a, b):
        (ra, ta), (rb, tb) = a, b
        np.testing.assert_array_equal(ta["proposed"], tb["proposed"])
        np.testing.assert_array_equal(ta["act"], tb["act"])
        self.assertEqual(ra, rb)

    def test_every_reference_is_batch_invariant(self):
        planner = G.TransitionPlanner(H.P.runs(H.fold0(), "train"), self.cfg)
        pols = {"none": lambda: G.B.NullPolicy(), "random": lambda: G.B.RandomPolicy(700_000),
                "best_fixed": lambda: G.B.FixedJointPolicy([3, 5, 2, 4]), "greedy": lambda: G.B.ReactivePolicy(self.cfg),
                "planner": lambda: planner, "clairvoyant": lambda: G.B.ClairvoyantCoordPolicy(self.cfg),
                "clairvoyant_local": lambda: G.B.ClairvoyantLocalPolicy(self.cfg)}
        self.assertEqual(set(pols), set(self.cells.REFERENCES))
        for name, make in pols.items():
            fut = name in self.cells.NONDEPLOYABLE
            with self.subTest(reference=name):
                one = self._run(1, policy=make(), allow_future=fut)
                for b in (4, 128):
                    self._same(one, self._run(b, policy=make(), allow_future=fut))

    def test_random_reference_draws_are_its_own_per_episode(self):
        one = self._run(1, policy=G.B.RandomPolicy(700_000))
        solo = self.EV.evaluate(None, self.specs[5:6], None, self.cfg, 64, self.rules, policy=G.B.RandomPolicy(700_000),
                                labels=self.labels[5:6], header={}, trace=True)[1]
        sel = one[1]["ep"] == 5
        np.testing.assert_array_equal(one[1]["proposed"][sel], solo["proposed"])

    def test_random_response_control_is_batch_invariant(self):
        from eemarl.counterfactuals import interventions as CF
        from eemarl.fusion.gmu import build_actor
        import torch
        torch.manual_seed(0)
        actor = build_actor("gmu_no_history")
        one = self._run(1, actor=actor, intervention=CF.RandomResponse())
        for b in (4, 128):
            self._same(one, self._run(b, actor=actor, intervention=CF.RandomResponse()))
