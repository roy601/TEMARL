# -*- coding: utf-8 -*-
"""Placement interventions (correction prompt Section 7.3): each changes exactly what its estimand says,
uses matched random draws across arms, and the 'dynamic' condition changes nothing."""
import unittest

import numpy as np

import helpers as H
from eemarl.counterfactuals import interventions as CF
from eemarl.envs.env import E
from eemarl.envs.rules import PRIMARY
from eemarl.marl import evaluate as EV

B = H.paths.load_gate_module().B


class Recorder:
    """Wraps an intervention; records (proposal, output, last observed zone, lure target) at every step."""

    def __init__(self, inner):
        self.inner, self.log = inner, []

    def begin(self, k, env):
        self.inner.begin(k, env)

    def __call__(self, k, env, a):
        out = np.asarray(self.inner(k, env, a), np.int64)
        self.log.append((k, np.asarray(a, np.int64).copy(), out.copy(), env.zone, env.pending))
        return out


class Varying:
    """A deterministic proposal that changes over time (so redraw timing can be tested)."""

    def __call__(self, env):
        t = env.t
        return np.array([1 + t % 5, 0 if t % 3 else 4, 3 if t % 2 else 0, 0], np.int64)


class TestInterventions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = H.cfg()
        cls.specs = H.specs(H.P.runs(H.fold0(), "val"), H.R.VAL_SEED, 3)

    def run_with(self, intervention, policy=None, rules=PRIMARY, trace=False):
        rec = Recorder(intervention)
        rows, tr = EV.evaluate(None, self.specs, None, self.cfg, rules=rules, policy=policy or Varying(),
                               intervention=rec, trace=trace,
                               header={"k_capacity": 2, "rules": rules.to_dict()} if trace else None)
        return rec.log, rows, tr

    def test_dynamic_changes_nothing(self):
        log, rows, _ = self.run_with(CF.Intervention())
        base, _ = EV.evaluate(None, self.specs, None, self.cfg, policy=Varying())
        self.assertEqual(rows, base)
        self.assertTrue(all((a == o).all() for _, a, o, _, _ in log))

    def test_random_matched_keeps_count_and_change_timing(self):
        log, _, _ = self.run_with(CF.RandomMatched())
        prev = {}
        for k, a, o, _, _ in log:
            self.assertEqual(int((a != 0).sum()), int((o != 0).sum()))
            if k in prev and (a == prev[k][0]).all():
                np.testing.assert_array_equal(o, prev[k][1])      # no redraw unless the proposal changed
            prev[k] = (a, o)

    def test_zone_knockout_keeps_types(self):
        log, _, _ = self.run_with(CF.ZoneKnockout())
        for _, a, o, _, _ in log:
            self.assertEqual(sorted(a[a != 0]), sorted(o[o != 0]))
        self.assertTrue(any((a != o).any() for _, a, o, _, _ in log))

    def test_type_knockout_keeps_zones(self):
        log, _, _ = self.run_with(CF.TypeKnockout())
        for _, a, o, _, _ in log:
            np.testing.assert_array_equal(a != 0, o != 0)
        self.assertTrue(any((a != o).any() for _, a, o, _, _ in log))

    def test_reactive_knockout(self):
        log, _, _ = self.run_with(CF.ReactiveKnockout())
        for _, a, o, zone, _ in log:
            ag = E.ZONE_AGENT.get(zone)
            for i in range(E.N_AGENTS):
                self.assertEqual(o[i], 0 if i == ag else a[i])

    def test_anticipatory_knockout(self):
        log, _, _ = self.run_with(CF.AnticipatoryKnockout())
        for _, a, o, zone, pending in log:
            for i, z in enumerate(E.AGENT_ZONE):
                self.assertEqual(o[i], a[i] if z in (zone, pending) else 0)

    def test_zone_frozen(self):
        zf = CF.ZoneFrozen([1, 3], {1: 2, 3: 5})
        log, _, _ = self.run_with(zf)
        for _, a, o, _, _ in log:
            self.assertEqual(o[0], 0)
            self.assertEqual(o[2], 0)
            self.assertEqual(o[1], a[1] if a[1] else 2)
            self.assertEqual(o[3], a[3] if a[3] else 5)

    def test_zone_frozen_from_trace_uses_most_covered_zones(self):
        act = np.array([[0, 3, 0, 1], [0, 3, 0, 1], [2, 4, 0, 0], [0, 4, 0, 1]], np.int8)
        zf = CF.zone_frozen_from_trace({"act": act})
        self.assertEqual(zf.agents, [1, 3])
        self.assertEqual(zf.default, {1: 3, 3: 1})               # ties -> lower type

    def test_random_draws_identical_across_arms(self):
        a, _, _ = self.run_with(CF.RandomMatched())
        b, _, _ = self.run_with(CF.RandomMatched())               # a fresh instance, as for another arm
        for x, y in zip(a, b):
            np.testing.assert_array_equal(x[2], y[2])
        self.assertNotIn("arm", CF.RandomMatched.draw.__code__.co_varnames)

    def test_knockout_lure_disables_redirection_only(self):
        from dataclasses import replace
        lures = B.FixedJointPolicy((3, 4, 3, 1))
        _, _, on = self.run_with(CF.Intervention(), lures, PRIMARY, trace=True)
        _, _, off = self.run_with(CF.Intervention(), lures, replace(PRIMARY, lure_redirect=False), trace=True)
        self.assertGreater(int(on["lure"].sum()), 0)
        self.assertGreater(int((on["wired"] >= 0).sum() + on["dead_end"].sum()), 0)
        self.assertEqual(int((off["wired"] >= 0).sum()), 0)
        self.assertEqual(int(off["dead_end"].sum()), 0)
        self.assertEqual(int(off["chain"].sum()), 0)

    def test_counterfactual_run_reproduces_and_never_overwrites_the_cell_trace(self):
        import tempfile
        from pathlib import Path
        from eemarl import cells
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            cells.run_cell("NoHistory_MAPPO", H.fold0(), 0, "cpu", out=out, env_steps=256, repeats=2,
                           hp=H.tiny_hp(), test=False)
            dest = cells.cell_dir("NoHistory_MAPPO", H.fold0()["fold"], 0, out)
            before = H.paths.sha_file(dest / "traces" / "val_dynamic.npz")
            res = cells.run_counterfactuals("NoHistory_MAPPO", H.fold0(), 0, "val", [1, 2, 0, 0], "cpu", out=out)
            self.assertEqual(H.paths.sha_file(dest / "traces" / "val_dynamic.npz"), before)
            self.assertNotIn("history_zero", res["conditions"])            # NoHistory has no h to remove
            saved = H.paths.read_json(dest / "counterfactual_val.json")
            self.assertEqual(saved["trace_sha256"]["dynamic"], before)
            rec = H.paths.read_json(dest / "result.json")
            rec["hashes"]["trace_val_dynamic"] = "0" * 64
            H.paths.write_json(dest / "result.json", rec)
            with self.assertRaises(RuntimeError):
                cells.run_counterfactuals("NoHistory_MAPPO", H.fold0(), 0, "val", [1, 2, 0, 0], "cpu", out=out)

    def test_every_condition_has_an_estimand(self):
        self.assertEqual(set(CF.CONDITIONS), set(CF.ESTIMANDS))
        ids = [c.cid for c in (CF.RandomMatched, CF.ZoneKnockout, CF.TypeKnockout, CF.ReactiveKnockout,
                               CF.AnticipatoryKnockout, CF.ZoneFrozen)]
        self.assertEqual(len(ids), len(set(ids)))                 # distinct random streams per condition


if __name__ == "__main__":
    unittest.main()
