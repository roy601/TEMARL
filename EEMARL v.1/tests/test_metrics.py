# -*- coding: utf-8 -*-
"""Metric formulas (METRIC_SPEC.md) on a hand-built trace whose every value was worked out by hand, plus
recomputation and tamper detection on a real traced evaluation."""
import unittest
from types import SimpleNamespace

import numpy as np

import helpers as H
from eemarl.envs.env import E, action_costs
from eemarl.envs.rules import PRIMARY
from eemarl.marl import evaluate as EV
from eemarl.metrics import compute as MC
from eemarl.metrics import trace as TR

D, D2 = 1, 2                     # decoy types used below (every type pays off for every label in D1.0)
COSTS = action_costs(PRIMARY)


def _info(t, zone_prev, zone, act, before, engaged, labels=(7,), objective=False, term=0):
    act = np.asarray(act, np.int64)
    return {"t": t, "recorded_zone": zone, "zone_prev": zone_prev, "zone": zone, "followed": False,
            "n_active": int((act != 0).sum()), "phi": 1.0, "rho": 0.5, "engaged": engaged, "exposed": False,
            "lure": False, "wired": -1, "dead_end": False, "dead_end_exposed": False, "chain": False,
            "goal_cmd": False, "in_target": False, "progress": 0, "objective": objective,
            "new_technique": False, "r_engage": float(engaged), "r_depth": 0.0, "r_expose": 0.0,
            "r_chain": 0.0, "r_cost": -float(COSTS[act].sum()), "termination": term,
            "decoys_before": np.asarray(before, np.int64), "labels": labels}


class _Env:
    def __init__(self, length, objective, exposed=False):
        self.s = {"length": length, "protected": not objective, "exposed": exposed, "dwell": 0, "depth": 0,
                  "episode_reward": 0.0, "cost": 0.0}

    def episode_stats(self):
        return self.s


def hand_trace():
    """Episode 0 (run A, 6 steps, horizon 6, no objective); episode 1 (run B, objective reached at t = 2,
    horizon 6); episode 2 (run C, not P1-eligible, 1 step)."""
    tb = TR.TraceBuilder({"k_capacity": 2, "rules": PRIMARY.to_dict()}, E.AGENT_ZONE)
    spec = lambda run, p1: SimpleNamespace(run_id=run, scenario="s", p1=p1, target=4, entry=0, horizon=6)
    z = np.uint64(0)
    tb.add_episode(0, spec("A", True), {})
    steps = [  # t, zone_prev, zone, act, before, engaged, labels
        (0, 0, 1, [D, 0, 0, 0], [0, 0, 0, 0], True, (7,)),
        (1, 1, 2, [D, 0, 0, 0], [D, 0, 0, 0], False, (8,)),
        (2, 2, 2, [0, D, 0, 0], [D, 0, 0, 0], True, (7,)),
        (3, 2, 3, [0, D, D, 0], [0, D, 0, 0], True, (9,)),
        (4, 3, 3, [0, D, D2, 0], [0, D, D, 0], False, (9,)),
        (5, 3, 4, [0, 0, D2, D], [0, D, D2, 0], True, (7, 9)),
    ]
    for t, zp, zn, a, b, e, lab in steps:
        tb.add_step(0, _info(t, zp, zn, a, b, e, lab), a, z, z, z, None)
    tb.finish_episode(0, _Env(6, False))
    tb.add_episode(1, spec("B", True), {})
    for t, a, b in ((0, [0, 0, 0, 0], [0, 0, 0, 0]), (1, [0, 0, 0, 0], [0, 0, 0, 0]),
                    (2, [0, 0, 0, 0], [0, 0, 0, 0])):
        tb.add_step(1, _info(t, 1, 1, a, b, False, objective=(t == 2), term=1 if t == 2 else 0), a, z, z, z, None)
    tb.finish_episode(1, _Env(3, True, exposed=True))
    tb.add_episode(2, spec("C", False), {})
    tb.add_step(2, _info(0, 0, 1, [D, 0, 0, 0], [0, 0, 0, 0], True), [D, 0, 0, 0], z, z, z, None)
    tb.add_step(2, _info(1, 1, 5, [D, 0, 0, 0], [D, 0, 0, 0], False), [D, 0, 0, 0], z, z, z, None)  # undefended
    tb.finish_episode(2, _Env(2, False))
    return tb.arrays()


class TestHandTrace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tr = hand_trace()
        cls.rows = MC.episode_counts(cls.tr)
        cls.A = cls.rows[0]
        cls.m = MC.run_metrics(cls.rows)

    def test_deception_counts(self):
        a = self.A
        self.assertEqual((a["engaged"], a["eligible"], a["covered"], a["decoy_steps"]), (4, 6, 5, 9))
        self.assertAlmostEqual(self.m["command_hit_rate"]["A"], 4 / 6)
        self.assertEqual(self.m["decoy_hit_rate"]["A"], 1.0)          # share of attacks with an engagement
        self.assertEqual(self.m["decoy_hit_rate"]["B"], 0.0)
        self.assertAlmostEqual(self.m["coverage_all_commands"]["C"], 1 / 2)   # undefended command = uncovered
        self.assertAlmostEqual(self.m["coverage"]["C"], 1.0)                  # eligible commands only
        self.assertAlmostEqual(self.m["decoy_efficiency"]["A"], 4 / 9)
        self.assertAlmostEqual(self.m["coverage"]["A"], 5 / 6)
        self.assertAlmostEqual(self.m["E1"]["A"], 4.0)
        self.assertEqual(self.m["exposure_rate"]["B"], 1.0)

    def test_protection_and_p1_eligibility(self):
        self.assertEqual(self.m["P1"]["A"], 1.0)
        self.assertEqual(self.m["P1"]["B"], 0.0)
        self.assertNotIn("C", self.m["P1"])                       # not P1-eligible: no value, not 0
        self.assertAlmostEqual(self.m["time_to_target"]["A"], 1.0)    # censored at the horizon
        self.assertAlmostEqual(self.m["time_to_target"]["B"], 3 / 6)  # objective at step index 2 -> 3 commands

    def test_depth(self):
        a = self.A
        self.assertEqual(a["distinct_techniques"], 2)             # {7, 9}; label 8 was not engaged
        self.assertEqual(a["longest_engagement"], 2)              # engaged = 1 0 1 1 0 1
        self.assertEqual(a["lure_chains"], 0)

    def test_placement_events(self):
        a = self.A
        self.assertEqual((a["changes"], a["transitions"]), (4, 5))
        self.assertEqual((a["activations"], a["deactivations"], a["reallocations"]), (4, 2, 2))
        self.assertEqual((a["type_switches"], a["switch_eligible"]), (1, 5))
        self.assertAlmostEqual(self.m["change_rate"]["A"], 4 / 5)
        self.assertAlmostEqual(self.m["capacity_use"]["A"], 9 / 12)
        self.assertAlmostEqual(self.m["type_switch_rate"]["A"], 1 / 5)
        self.assertAlmostEqual(self.m["reallocations_per_100"]["A"], 100 * 2 / 6)
        self.assertEqual(self.m["over_capacity_share"]["A"], 0.0)

    def test_response_time(self):
        a = self.A                                                # entries at t = 0, 1, 3, 5; delays 0, 1, 0, 0
        self.assertEqual((a["response_events"], a["response_sum"], a["response_n"], a["response_censored"]),
                         (4, 1.0, 4, 0))
        self.assertAlmostEqual(self.m["response_time"]["A"], 0.25)

    def test_windows(self):
        a = self.A
        self.assertEqual((a["realloc_eligible_H3"], a["realloc_success_H3"]), (1, 1))   # t = 5 has no window
        self.assertEqual(a["realloc_any_engagement_H3"], 1)
        self.assertEqual((a["realloc_eligible_H1"], a["realloc_success_H1"]), (2, 2))
        self.assertEqual(a["realloc_eligible_H5"], 0)
        self.assertNotIn("A", self.m["successful_reallocation_H5"])  # zero denominator -> missing, never 0
        self.assertEqual((a["newplace_eligible_H3"], a["newplace_success_H3"]), (3, 3))
        self.assertEqual((a["changes_eligible_H3"], a["changes_unproductive_H3"]), (2, 0))

    def test_placement_kinds(self):
        a = self.A
        self.assertEqual((a["E1_anticipatory"], a["E1_reactive"], a["E1_lure"]), (3, 1, 0))
        self.assertEqual((a["dsteps_anticipatory"], a["arrivals_anticipatory"], a["dengaged_anticipatory"]),
                         (4, 3, 3))
        self.assertEqual((a["dsteps_reactive"], a["arrivals_reactive"], a["dengaged_reactive"]), (5, 2, 1))
        self.assertAlmostEqual(self.m["anticipatory_engagement_share"]["A"], 3 / 4)
        self.assertAlmostEqual(self.m["reactive_yield"]["A"], 1 / 5)

    def test_cost_normalisation(self):
        a = self.A
        expected = sum(float(COSTS[np.asarray(s, np.int64)].sum()) for s in
                       ([D, 0, 0, 0], [D, 0, 0, 0], [0, D, 0, 0], [0, D, D, 0], [0, D, D2, 0], [0, 0, D2, D]))
        self.assertAlmostEqual(a["cost"], expected)
        self.assertAlmostEqual(a["cost_max_horizon"], 2 * PRIMARY.cost_high * 6)     # K = 2, high type
        self.assertAlmostEqual(self.m["normalised_cost"]["A"], expected / (2 * PRIMARY.cost_high * 6))
        self.assertAlmostEqual(self.m["cost_share_of_max_spend"]["A"], expected / (4 * PRIMARY.cost_high * 6))

    def test_pooled_ratio_over_episodes_of_one_run(self):
        rows = [dict(self.A), dict(self.A, engaged=0, eligible=2)]
        m = MC.run_metrics(rows, ["command_hit_rate", "E1"])
        self.assertAlmostEqual(m["command_hit_rate"]["A"], 4 / 8)  # sum / sum, not mean of ratios
        self.assertAlmostEqual(m["E1"]["A"], 2.0)

    def test_derived_fields_follow_from_raw(self):
        for k, v in TR.derive(self.tr).items():
            np.testing.assert_array_equal(v, self.tr[k])

    def test_gate_summary(self):
        rows = [{"gate_n": 4, "gate_sum": 2.0, "gate_sq": 1.25, "gate_agent_sum": [0.5, 0.5, 0.5, 0.5],
                 "gate_lo_units": 0, "gate_hi_units": 64, "gate_hist": np.histogram(
                     [0.25, 0.75, 0.25, 0.75], bins=MC.GATE_BINS, range=(0, 1))[0].tolist()}]
        g = MC.gate_summary(rows)
        self.assertAlmostEqual(g["mean_g"], 0.5)
        self.assertAlmostEqual(g["std_g"], 0.25)
        self.assertAlmostEqual(g["history_weight_mean"], 0.5)
        self.assertAlmostEqual(g["saturated_above_0.95"], 64 / (64 * 4))
        self.assertFalse(MC.gate_summary([{"x": 1}])["available"])


class TestRealTrace(unittest.TestCase):
    """A real traced evaluation (validation runs of fold 0, reactive reference policy)."""

    @classmethod
    def setUpClass(cls):
        f = H.fold0()
        cls.cfg = H.cfg()
        cls.specs = H.specs(H.P.runs(f, "val"), H.R.VAL_SEED, 4)
        B = H.paths.load_gate_module().B
        hdr = {"k_capacity": cls.cfg.k_capacity, "rules": PRIMARY.to_dict()}
        cls.rows, cls.tr = EV.evaluate(None, cls.specs, None, cls.cfg, policy=B.ReactivePolicy(cls.cfg),
                                       labels=[{"repeat": i} for i in range(len(cls.specs))], header=hdr,
                                       trace=True)

    def test_e1_p1_from_trace_equal_environment_statistics(self):
        counts = MC.episode_counts(self.tr)
        self.assertEqual([c["engaged"] for c in counts], [r["dwell"] for r in self.rows])
        p1 = [c["protected"] for c in counts if c["p1_eligible"]]
        s = EV.summarise(self.rows)
        self.assertAlmostEqual(float(np.mean([c["engaged"] for c in counts])), s["E1"])
        if s["P1"] is not None:
            self.assertAlmostEqual(float(np.mean(p1)), s["P1"])

    def test_replay_reproduces_every_step(self):
        n = TR.replay_check(self.tr, self.specs, self.cfg, PRIMARY)
        self.assertEqual(n, len(self.tr["t"]))

    def test_tampered_action_is_detected(self):
        bad = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in self.tr.items()}
        last = {sl.stop - 1 for _, sl in TR.episode_slices(bad)}
        i = next(j for j in range(len(bad["t"]) // 2, len(bad["t"])) if j not in last)
        bad["act"][i, 0] = 1 if bad["act"][i, 0] == E.NULL else E.NULL   # deploy <-> withdraw (cost changes)
        with self.assertRaises(AssertionError):
            TR.replay_check(bad, self.specs, self.cfg, PRIMARY)

    def test_tampered_engagement_is_detected(self):
        bad = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in self.tr.items()}
        bad["engaged"][0] = not bad["engaged"][0]
        with self.assertRaises(AssertionError):
            TR.replay_check(bad, self.specs, self.cfg, PRIMARY)

    def test_tampered_derived_field_is_detected(self):
        bad = dict(self.tr)
        bad["covered"] = ~self.tr["covered"]
        self.assertFalse(np.array_equal(TR.derive(bad)["covered"], bad["covered"]))

    def test_saved_trace_round_trip(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "t.npz"
            TR.save(self.tr, p)
            back = TR.load(p)
        self.assertEqual(MC.run_metrics(MC.episode_counts(back)), MC.run_metrics(MC.episode_counts(self.tr)))

    def test_every_declared_metric_is_computable(self):
        m = MC.run_metrics(MC.episode_counts(self.tr))
        self.assertEqual(set(m), set(MC.METRICS))
        for name in ("E1", "decoy_hit_rate", "coverage", "change_rate", "capacity_use", "exposure_rate"):
            self.assertTrue(m[name], name)


if __name__ == "__main__":
    unittest.main()
