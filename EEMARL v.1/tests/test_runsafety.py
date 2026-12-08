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
        for kind in ("in_sample", "cross_fitted") + REL.CORRUPTIONS:
            self.assertIn("mean_reliability", sens[kind])
            self.assertTrue(0.0 <= sens[kind]["mean_reliability"] <= 1.0)
        self.assertEqual(sum(sens["bin_counts"]), sens["n_windows"])

    def test_corruptions_change_history_but_keep_shapes(self):
        from eemarl.encoders import registry
        from eemarl.fusion import reliability as REL
        d = registry.data.fold_data(self.fold)
        x, m = np.asarray(d["val"][0])[:50], np.asarray(d["val"][1])[:50]
        rng = np.random.default_rng(0)
        for kind in REL.CORRUPTIONS:
            xc, mc = REL._corrupt(x, m, kind, rng, d["train"][:2])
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


class ReliabilityReview2(unittest.TestCase):
    """External review of bc1c7795a (2026-12-08): small bins, other-run donors, cross-fitting, actor level,
    end-to-end encoder test scoring, stale records."""

    def test_small_bins_are_shrunk_and_empty_bins_get_the_pooled_mean(self):
        from eemarl.fusion import reliability as REL
        bins = torch.tensor([4] + [0] * 20)
        q = torch.tensor([1.0] + [0.5] * 20, dtype=torch.float64)
        sc, n, se = REL.bin_scores(bins, q)
        mean = (1.0 + 10.0) / 21
        self.assertAlmostEqual(float(sc[4]), (1.0 + REL.SHRINK_K * mean) / (1 + REL.SHRINK_K), places=12)
        self.assertLess(float(sc[4]), 0.6)                                 # one window can no longer give 1.0
        self.assertAlmostEqual(float(sc[0]), (10.0 + REL.SHRINK_K * mean) / (20 + REL.SHRINK_K), places=12)
        for b in (1, 2, 3):
            self.assertAlmostEqual(float(sc[b]), mean, places=12)          # empty bin = pooled mean
        self.assertEqual([int(c) for c in n], [20, 0, 0, 0, 1])
        self.assertTrue(torch.isnan(se[4]) and float(se[0]) == 0.0)        # uncertainty: one window has none

    def test_other_run_history_comes_only_from_donors(self):
        from eemarl.fusion import reliability as REL
        x = np.zeros((6, 4, 3), np.float32); m = np.ones((6, 4), np.float32)
        dx = np.full((5, 4, 3), 7.0, np.float32); dm = np.ones((5, 4), np.float32)
        xc, mc = REL._corrupt(x, m, "other_run_history", np.random.default_rng(0), (dx, dm))
        self.assertTrue((xc == 7.0).all() and xc.shape == x.shape)

    def test_halves_split_every_run(self):
        from eemarl.fusion import reliability as REL
        h = REL._halves(["a"] * 5 + ["b"] * 4)
        self.assertEqual(list(h), [True, True, False, False, False, True, True, False, False])

    def test_encoder_record_has_cross_fitted_and_donor_conditions(self):
        sens = H.smoke_encoder("allpos")[1]["reliability_validation"]
        self.assertIn("cross_fitted", sens)
        self.assertIsNotNone(sens["other_run_history"])
        self.assertEqual(sens["shrink_k"], 10.0)

    def test_encoder_test_scoring_end_to_end(self):
        """Real sealed logits -> test targets -> metrics -> rendered table (no mock)."""
        from eemarl.comparisons import report
        from eemarl.encoders import sealed
        f = H.fold0()
        H.smoke_encoder("allpos")
        sr = sealed.seal("allpos", f, 0, "cpu", out_root=H.SMOKE / "encoders")
        res = report.encoder_test_results(H.SMOKE, folds=[f], seeds=[0], archs=["allpos"])
        g = res["allpos"]
        self.assertEqual(len(g), 2)                                        # all folds + the fold's own family
        allg = next(v for k, v in g.items() if k.startswith("all_"))
        self.assertEqual(allg["n_windows_per_seed"], sr["n_test_windows"])
        for k in ("micro_f1", "macro_f1", "exact_set_accuracy", "precision_at_1"):
            self.assertTrue(0.0 <= allg[k]["mean"] <= 1.0)
        self.assertIn("Transformer", report.render_encoder_test(res))

    def test_stale_encoder_records_are_not_averaged(self):
        from eemarl.comparisons import report
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            rp = root / "encoders" / "allpos" / "F" / "s0" / "encoder_record.json"
            paths.write_json(rp, {"fold": "F", "seed": 0, "validation": {"micro_f1": 1.0}})
            with patch.object(report.paths, "RESULTS", root):
                recs, stale = report._encoder_records("allpos")
            self.assertEqual((recs, stale), ([], 1))

    def test_actor_level_fallback_from_real_counterfactual_traces(self):
        """A tiny real history cell + its validation counterfactuals: zero history must give history weight 0,
        and decision changes are counted only at identical observations."""
        from eemarl import cells
        from eemarl.comparisons import report
        from eemarl.marl import trainer
        f = H.fold0()
        hp = H.tiny_hp()
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            cells.run_cell("allpos_MAPPO", f, 0, "cpu", out=out, env_steps=hp["n_envs"] * hp["rollout_len"] * 2,
                           repeats=1, hp=hp, enc_root=H.SMOKE / "encoders", test=False)
            cells.run_counterfactuals("allpos_MAPPO", f, 0, "val", (0, 0, 0, 0), "cpu", out=out,
                                      enc_root=H.SMOKE / "encoders", repeats=1)
            st = report.fallback_stats(cells.cell_dir("allpos_MAPPO", f["fold"], 0, out))
        self.assertEqual(st["state_only"]["mean_history_weight"], 0.0)
        self.assertGreater(st["borrowed_history"]["matched_steps"], 0)
        self.assertTrue(0.0 <= st["own_history"]["mean_history_weight"] <= 1.0)
        for k in ("borrowed_history", "state_only"):
            self.assertTrue(0.0 <= st[k]["decision_changed_share"] <= 1.0)
