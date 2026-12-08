"""Run-safety checks added 2026-12-08: one device/software stack per results folder, validated command filters,
sealed encoder test logits, deterministic reliability calibration and the wrong-history sensitivity record."""
import argparse
import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import torch

import helpers as H
from eemarl import device as DV
from eemarl import paths


def _runner():
    spec = importlib.util.spec_from_file_location("run_eemarl_t", paths.ROOT / "scripts" / "run_eemarl.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class StackLock(unittest.TestCase):
    def test_needs_repeat_check_then_pins_and_refuses_another_stack(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            with self.assertRaises(SystemExit):                          # no repeat-check yet
                DV.lock_stack(out, "cpu", "rl", paths.write_json, paths.read_json)
            paths.write_json(out / "REPEATABILITY.json", {"pass": True, "stack": DV.stack("cpu")})
            DV.lock_stack(out, "cpu", "encoders", paths.write_json, paths.read_json)
            self.assertTrue((out / "RUN_STACK.json").exists())
            DV.lock_stack(out, "cpu", "rl", paths.write_json, paths.read_json)          # same stack: fine
            other = dict(DV.stack("cpu"), torch="0.0.0")
            with patch.object(DV, "stack", return_value=other):
                with self.assertRaises(SystemExit):
                    DV.lock_stack(out, "cpu", "rl", paths.write_json, paths.read_json)

    def test_repeat_check_on_another_stack_is_not_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            paths.write_json(out / "REPEATABILITY.json", {"pass": True, "stack": dict(DV.stack("cpu"), device="cuda")})
            with self.assertRaises(SystemExit):
                DV.lock_stack(out, "cpu", "encoders", paths.write_json, paths.read_json)
            paths.write_json(out / "REPEATABILITY.json", {"pass": False, "stack": DV.stack("cpu")})
            with self.assertRaises(SystemExit):
                DV.lock_stack(out, "cpu", "encoders", paths.write_json, paths.read_json)


class Filters(unittest.TestCase):
    def ns(self, **kw):
        base = dict(stage="rl", arms=None, folds=None, seeds=list(range(10)))
        base.update(kw)
        return argparse.Namespace(**base)

    def test_unknown_names_are_errors_not_ignored(self):
        R = _runner()
        fid = H.fold0()["fold"]
        names, fs = R._selected(self.ns(arms=["lstm_MAPPO"], folds=[fid]))
        self.assertEqual((names, [f["fold"] for f in fs]), (["lstm_MAPPO"], [fid]))
        for bad in (dict(arms=["LSTM_MAPPO"]), dict(folds=["no_such_fold"]), dict(seeds=[10])):
            with self.assertRaises(SystemExit):
                R._selected(self.ns(**bad))
        with self.assertRaises(SystemExit):                              # references have no arms
            R._selected(self.ns(stage="references", arms=["allpos_MAPPO"]), need_arms=False)


class EncoderSealAndReliability(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from eemarl.encoders import sealed
        cls.model, cls.rec = H.smoke_encoder("allpos")
        cls.fold = H.fold0()
        cls.seal = sealed.seal("allpos", cls.fold, 0, "cpu", out_root=H.SMOKE / "encoders")

    def test_test_logits_are_sealed_and_tamper_checked(self):
        from eemarl.encoders import registry, sealed
        root = H.SMOKE / "encoders"
        lg = sealed.logits("allpos", self.fold["fold"], 0, root)
        self.assertEqual(len(lg), self.seal["n_test_windows"])
        self.assertEqual(self.seal["checkpoint_sha256"], self.rec["checkpoint_sha256"])
        path = registry.record_path("allpos", self.fold["fold"], 0, root).parent / "sealed_test_logits.npy"
        with tempfile.TemporaryDirectory() as d:
            keep = Path(d) / "keep.npy"
            shutil.copy(path, keep)
            try:
                np.save(path, lg + 1.0)
                self.assertFalse(sealed.ok("allpos", self.fold["fold"], 0, root))
                with self.assertRaises(RuntimeError):
                    sealed.logits("allpos", self.fold["fold"], 0, root)
            finally:
                shutil.copy(keep, path)
        self.assertTrue(sealed.ok("allpos", self.fold["fold"], 0, root))
        self.assertFalse(self.rec["test_used"])

    def test_sealing_refuses_before_the_record_exists(self):
        from eemarl.encoders import sealed
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(RuntimeError):
                sealed.seal("allpos", self.fold, 0, "cpu", out_root=Path(d))

    def test_calibration_is_repeatable_and_recorded_with_counts(self):
        from eemarl.encoders import registry
        from eemarl.fusion import reliability as REL
        val = registry.data.fold_data(self.fold)["val"]
        REL.calibrate(self.model, val, "cpu")
        a = self.model.reliability_scores.clone()
        REL.calibrate(self.model, val, "cpu")
        self.assertTrue(torch.equal(a, self.model.reliability_scores))
        self.assertEqual(int(self.model.reliability_counts.sum()), len(val[0]))

    def test_sensitivity_record_has_every_wrong_history(self):
        from eemarl.fusion import reliability as REL
        sens = self.rec["reliability_validation"]
        for kind in ("recorded",) + REL.CORRUPTIONS:
            self.assertIn("mean_reliability", sens[kind])
            self.assertTrue(0.0 <= sens[kind]["mean_reliability"] <= 1.0)
        self.assertEqual(sum(sens["bin_counts"]), sens["n_windows"])

    def test_corruptions_change_history_but_keep_shapes(self):
        from eemarl.encoders import registry
        from eemarl.fusion import reliability as REL
        x, m, _ = registry.data.fold_data(self.fold)["val"]
        x, m = np.asarray(x)[:50], np.asarray(m)[:50]
        rng = np.random.default_rng(0)
        for kind in REL.CORRUPTIONS:
            xc, mc = REL._corrupt(x, m, kind, rng)
            self.assertEqual((xc.shape, mc.shape), (x.shape, m.shape))
            self.assertFalse(np.array_equal(xc, x) and np.array_equal(mc, m), kind)


class DeterministicMode(unittest.TestCase):
    def test_configure_turns_on_deterministic_algorithms(self):
        before = torch.are_deterministic_algorithms_enabled()
        try:
            DV.configure("cpu")
            self.assertTrue(torch.are_deterministic_algorithms_enabled())
        finally:
            torch.use_deterministic_algorithms(before)
