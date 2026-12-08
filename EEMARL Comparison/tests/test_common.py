# -*- coding: utf-8 -*-
"""Shared comparator machinery: EEMARL untouched, same budget/checks/episodes/selection as EEMARL, sealed test,
identity and freeze checks."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from common import core
from adapted_lin import lin


class EEMARLUntouched(unittest.TestCase):
    def test_comparator_code_is_outside_eemarl_identity(self):
        self.assertFalse(core.HERE.resolve().is_relative_to(core.paths.ROOT.resolve()))
        before = core.eemarl_identity()
        core.code_identity(lin)                              # hashing our own code does not touch EEMARL
        self.assertEqual(before, core.eemarl_identity())

    def test_runner_is_outside_method_identity(self):
        """Registering a method in the runner must not change the identity of methods already frozen; this holds
        because the runner only calls run_cell with core's defaults."""
        import inspect
        import run_comparison
        self.assertEqual(core.COMMON_FILES, ("common/core.py",))
        self.assertIn("core.run_cell(m, core.cells.fold_by_id(fold_id), seed)\n", inspect.getsource(run_comparison._job))

    def test_results_go_to_this_folder(self):
        d = core.cell_dir(lin, "f", 0)
        self.assertTrue(d.resolve().is_relative_to(core.HERE.resolve()))
        self.assertFalse(d.resolve().is_relative_to(core.paths.ROOT.resolve()))


class SameAsEEMARL(unittest.TestCase):
    def test_budget_and_check_points(self):
        achieved, checks = core.budget()
        self.assertEqual(achieved, 1_998_848)
        self.assertEqual(checks, [int(round(488 * k / 10)) * 4096 for k in range(1, 11)])

    def test_selection_rule_matches_trainer(self):
        a = {"E1": 2.0, "P1": 0.5}
        b = {"E1": 2.0, "P1": None}
        self.assertEqual(core.select_key(a), core.trainer._key(a))
        self.assertEqual(core.select_key(b), core.trainer._key(b))
        ctx = core.make_context(core.cells.folds()[0], 0, env_steps=3 * 4096, repeats=1)
        with patch.object(ctx, "validate", side_effect=[{"E1": 1.0, "P1": 0.2, "exposed": 0, "cost": 0},
                                                        {"E1": 1.0, "P1": 0.2, "exposed": 0, "cost": 0},
                                                        {"E1": 1.5, "P1": 0.1, "exposed": 0, "cost": 0}]):
            ctx.check(1, None, "first")
            ctx.check(2, None, "tie")                         # tie: the earliest is kept
            self.assertEqual(ctx.best["payload"], "first")
            ctx.check(3, None, "better")
        self.assertEqual(ctx.best["payload"], "better")

    def test_same_episodes_and_sealed_future(self):
        f = core.cells.folds()[0]
        ctx = core.make_context(f, 3, repeats=2)
        va, _ = core.cells.eval_specs(f, "val", 3, 2, ctx.cfg)
        self.assertEqual(core.paths.fingerprint(ctx.val_specs), core.paths.fingerprint(va))
        self.assertEqual(ctx.train_runs, list(core.cells.P.runs(f, "train")))
        env = ctx.env()
        env.reset(ctx.pool().next())
        from eemarl.envs.env import LeakageError
        with self.assertRaises(LeakageError):
            env.peek_next_command()
        with self.assertRaises(LeakageError):
            env.peek_next_zone()

    def test_batch_size_invariance(self):
        f = core.cells.folds()[0]
        cfg, rules = core.cells.config()
        va, _ = core.cells.eval_specs(f, "val", 0, 2, cfg)
        pol = lin.Policy(np.random.default_rng(1).normal(size=(lin.N_STATES, core.E.N_ACTIONS)), lin.Mapper())
        r1, _ = core.EV.evaluate(None, va, None, cfg, core.MAX_STEPS, rules, policy=pol, batch=1)
        r2, _ = core.EV.evaluate(None, va, None, cfg, core.MAX_STEPS, rules, policy=pol, batch=len(va))
        self.assertEqual(core.paths.fingerprint(r1), core.paths.fingerprint(r2))


class CellsAndFreeze(unittest.TestCase):
    STEPS = 3 * 4096

    def test_cell_sealed_identity_and_tamper(self):
        f = core.cells.folds()[0]
        with tempfile.TemporaryDirectory() as d:
            rec = core.run_cell(lin, f, 0, out=Path(d), env_steps=self.STEPS, repeats=2)
            self.assertTrue(core.cell_complete(lin, f, 0, out=Path(d), env_steps=self.STEPS, repeats=2))
            self.assertEqual(rec["eemarl_code_identity"], core.eemarl_identity())
            self.assertEqual(rec["env_steps_achieved"], self.STEPS)
            self.assertGreater(rec["val_trace_steps_replayed"], 0)   # EEMARL's replay_check passed
            te, _ = core.cells.eval_specs(f, "test", 0, 2, core.cells.config()[0])
            self.assertEqual(rec["test_specs_sha256"], core.paths.fingerprint(te))
            self.assertFalse(core.cell_complete(lin, f, 0, out=Path(d), env_steps=2 * 4096, repeats=2))
            with patch.object(lin, "VERSION", "other"):
                self.assertFalse(core.cell_complete(lin, f, 0, out=Path(d), env_steps=self.STEPS, repeats=2))
            st = core.cell_dir(lin, f["fold"], 0, Path(d)) / "sealed_test.json"
            st.write_bytes(st.read_bytes() + b" ")
            self.assertFalse(core.cell_complete(lin, f, 0, out=Path(d), env_steps=self.STEPS, repeats=2))

    def test_production_requires_matching_freeze(self):
        with tempfile.TemporaryDirectory() as d:
            fz = Path(d) / "FREEZE.json"
            with patch.object(core, "FREEZE", fz):
                with self.assertRaises(SystemExit):
                    core.require_freeze(lin)                  # not frozen
                core.freeze_method(lin, "2026-12-09")
                core.require_freeze(lin)                      # frozen, same code: passes
                with self.assertRaises(SystemExit):
                    core.freeze_method(lin, "2026-12-10")     # never re-frozen
                with patch.object(lin, "VERSION", "changed"):
                    with self.assertRaises(SystemExit):
                        core.require_freeze(lin)
                bad = core.paths.read_json(fz)
                bad["eemarl_code_identity"] = "x"
                core.paths.write_json(fz, bad)
                with self.assertRaises(SystemExit):
                    core.require_freeze(lin)


if __name__ == "__main__":
    unittest.main()
