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
        self.assertIn("cross_fitted", sens)                               # None when runs are too short
        for kind in ("in_sample",) + REL.CORRUPTIONS:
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

    def test_small_bins_are_shrunk_and_empty_bins_fall_back_to_state(self):
        from eemarl.fusion import reliability as REL
        bins = torch.tensor([4] + [0] * 20)
        q = torch.tensor([1.0] + [0.5] * 20, dtype=torch.float64)
        sc, n, se = REL.bin_scores(bins, q)
        mean = (1.0 + 10.0) / 21
        self.assertAlmostEqual(float(sc[4]), (1.0 + REL.SHRINK_K * mean) / (1 + REL.SHRINK_K), places=12)
        self.assertLess(float(sc[4]), 0.6)                                 # one window can no longer give 1.0
        self.assertAlmostEqual(float(sc[0]), (10.0 + REL.SHRINK_K * mean) / (20 + REL.SHRINK_K), places=12)
        for b in (1, 2, 3):
            self.assertEqual(float(sc[b]), 0.0)                            # unsupported (empty) bin: state only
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
        g = list(REL._halves(["a"] * 27, 16))                    # centred gap: 5 | 16 left out | 6
        self.assertEqual(g, [True] * 5 + [None] * 16 + [False] * 6)
        self.assertEqual(list(REL._halves(["a"] * 17, 16)), [None] * 16 + [False])   # too short: no first part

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
            probe = H.paths.read_json(cells.cell_dir("allpos_MAPPO", f["fold"], 0, out) / "counterfactual_val.json")["history_probe"]
        self.assertEqual(probe["mean_history_weight_zero"], 0.0)          # same state, zero history: state only
        self.assertGreater(probe["decisions"], 0)
        self.assertTrue(0.0 <= st["borrowed_history"]["matched_coverage"] <= 1.0)
        self.assertEqual(st["state_only"]["mean_history_weight"], 0.0)
        self.assertGreater(st["borrowed_history"]["matched_steps"], 0)
        self.assertTrue(0.0 <= st["own_history"]["mean_history_weight"] <= 1.0)
        for k in ("borrowed_history", "state_only"):
            self.assertTrue(0.0 <= st[k]["decision_changed_share"] <= 1.0)


class RecentErrorFactor(unittest.TestCase):
    """Recent-error-aware fallback (2026-12-08): only already-observed commands, defined episode start, the same
    factor in training, evaluation and after checkpoint reload."""

    @classmethod
    def setUpClass(cls):
        from eemarl.fusion import gmu
        from eemarl.fusion.reliability import RecentError
        cls.enc = H.smoke_encoder("allpos")[0]
        cls.actor = gmu.GatedActor(True)
        cls.actor.configure_reliability(cls.enc)
        cls.rf = RecentError.from_actor(cls.actor)
        f = H.fold0()
        cls.spec = H.specs(H.P.runs(f, "val"), H.R.VAL_SEED, 1)[0]
        import eemarl.marl.trainer as TRN
        cls.bank = TRN.M.HistoryBank(cls.enc, H.R.data.W, "cpu")
        cls.table = cls.bank.table(cls.spec)

    def test_uses_only_observed_commands(self):
        col = self.rf.column(self.table, self.spec.commands, self.spec.horizon)
        for t in range(2, min(8, self.spec.horizon)):
            cmds = list(self.spec.commands)
            cmds[t:] = [(0,)] * (len(cmds) - t)                       # change command t and everything after
            tab = np.array(self.table, copy=True)
            tab[t:] = 0.123                                          # and history rows t, t+1, ...
            col2 = self.rf.column(tab, cmds, self.spec.horizon)
            self.assertTrue(np.array_equal(col[:t + 1], col2[:t + 1]), t)

    def test_episode_start_rule(self):
        from eemarl.fusion import reliability as REL
        col = self.rf.column(self.table, self.spec.commands, self.spec.horizon)
        self.assertAlmostEqual(float(col[0]), self.rf.prior, places=6)   # nothing observed
        self.assertAlmostEqual(float(col[1]), self.rf.prior, places=6)   # one command, nothing scorable yet
        self.assertTrue(((col >= 0) & (col <= 1)).all())
        self.assertEqual(REL.RECENT_M, 3)

    def test_checkpoint_reload_gives_the_same_factor(self):
        from eemarl.fusion import gmu
        from eemarl.fusion.reliability import RecentError
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.pt"
            torch.save(self.actor.state_dict(), p)
            new = gmu.GatedActor(True)
            new.load_state_dict(torch.load(p, map_location="cpu"))
        r2 = RecentError.from_actor(new)
        self.assertTrue(np.array_equal(self.rf.W, r2.W) and np.array_equal(self.rf.b, r2.b))
        self.assertEqual(self.rf.prior, r2.prior)
        self.assertTrue(new.needs_recent)

    def test_training_and_evaluation_feed_the_same_factor(self):
        from eemarl.marl import evaluate as EV
        from eemarl.marl import trainer as TRN
        from eemarl.envs.rules import PRIMARY

        class OneSpec:
            def __init__(s, sp, tb): s.sp, s.tb = sp, tb
            def next(s): return s.sp, s.tb, False
        vec = TRN.VecEnv(1, H.cfg(), PRIMARY, OneSpec(self.spec, self.table), 64, self.rf)
        col = self.rf.column(self.table, self.spec.commands, self.spec.horizon)
        seen_train = []
        while True:
            seen_train.append((vec.envs[0].t, float(vec.rcur[0])))
            _, d, _ = vec.step(np.zeros((1, 4), np.int64))
            if d[0]:
                break
        for t, r in seen_train:
            self.assertEqual(r, float(col[t]))
        seen_eval = []
        orig = type(self.actor).forward

        def spy(m, local, h, return_gate=False, recent=None):
            seen_eval.append(float(recent[0]))
            return orig(m, local, h, return_gate=return_gate, recent=recent)
        type(self.actor).forward = spy
        try:
            EV.evaluate(self.actor, [self.spec], [self.table], H.cfg())
        finally:
            type(self.actor).forward = orig
        n = len(seen_eval) // 4
        evals = [seen_eval[4 * i] for i in range(n)]
        self.assertEqual(evals, [float(col[t]) for t in range(n)])

    def test_borrowed_history_is_scored_against_this_runs_commands(self):
        f = H.fold0()
        donor = H.specs(H.P.runs(f, "train"), 0, 1)[0]
        dtab = self.bank.table(donor)
        own = self.rf.column(self.table, self.spec.commands, self.spec.horizon)
        bor = self.rf.column(dtab, self.spec.commands, self.spec.horizon)
        self.assertEqual(len(own), len(bor))
        self.assertTrue(((bor >= 0) & (bor <= 1)).all())


class BorrowedHistoryTraining(unittest.TestCase):
    """Borrowed-history training episodes (2026-12-08): another training run's table in a fixed share of the
    training episodes, so the actor practises low-cap decisions; deterministic; never the episode's own run;
    no draws for NoHistory; identical history and recent factor to the borrowed-history evaluation."""

    class Pool:
        def __init__(s, runs):
            s.k, s.runs = 0, runs

        def next(s):
            s.k += 1
            return type("Spec", (), {"run_id": f"r{s.k % s.runs}"})()

    class Bank:
        def tables(s, specs):
            return [np.full((3, 64), int(sp.run_id[1:]), np.float32) for sp in specs]

    def _draw(self, share, seed=5, n=2000, runs=7):
        from eemarl.marl import trainer as TRN
        src = TRN.EpisodeSource(self.Pool(runs), self.Bank(), 256, share, seed)
        return src, [src.next() for _ in range(n)]

    def test_share_and_donors_from_other_runs(self):
        from eemarl.marl import trainer as TRN
        self.assertEqual(TRN.BORROWED_SHARE, 0.2)
        src, eps = self._draw(0.2)
        frac = float(np.mean([b for _, _, b in eps]))
        self.assertTrue(0.16 < frac < 0.24, frac)
        for sp, tb, b in eps:
            self.assertEqual(int(tb[0, 0]) != int(sp.run_id[1:]), b)      # borrowed <=> another run's table
        self.assertEqual((src.started, src.borrowed), (len(eps), sum(b for _, _, b in eps)))

    def test_deterministic_and_no_draws_without_share(self):
        _, a = self._draw(0.2)
        _, b = self._draw(0.2)
        self.assertEqual([x[2] for x in a], [x[2] for x in b])
        src, z = self._draw(0.0)
        self.assertFalse(any(x[2] for x in z))
        self.assertEqual(src.rng.bit_generator.state, np.random.default_rng(5).bit_generator.state)
        with self.assertRaises(ValueError):
            self._draw(1.0)

    def test_single_run_chunk_keeps_own_history(self):
        _, eps = self._draw(0.5, runs=1)
        self.assertFalse(any(x[2] for x in eps))

    def test_training_matches_borrowed_evaluation(self):
        """A borrowed table shorter than the episode: training (VecEnv) and evaluation (h_mode="shuffled") feed
        the same h row and the same recent-error factor at every decision."""
        from eemarl.fusion import gmu
        from eemarl.fusion.reliability import RecentError
        from eemarl.marl import evaluate as EV
        from eemarl.marl import trainer as TRN
        from eemarl.envs.rules import PRIMARY
        from eemarl.envs.env import decision_history
        enc = H.smoke_encoder("allpos")[0]
        actor = gmu.GatedActor(True)
        actor.configure_reliability(enc)
        rf = RecentError.from_actor(actor)
        f = H.fold0()
        spec = max(H.specs(H.P.runs(f, "val"), H.R.VAL_SEED, 1), key=lambda s: s.horizon)
        bank = TRN.M.HistoryBank(enc, H.R.data.W, "cpu")
        dtab = bank.table(H.specs(H.P.runs(f, "train"), 0, 1)[0])[:4]           # shorter than the episode
        self.assertLess(len(dtab), spec.horizon)

        class OneSpec:
            def next(s): return spec, dtab, True
        vec = TRN.VecEnv(1, H.cfg(), PRIMARY, OneSpec(), 64, rf)
        train_seen = []
        while True:
            t = vec.envs[0].t
            train_seen.append((vec.hcur[0].copy(), float(vec.rcur[0])))
            np.testing.assert_array_equal(vec.hcur[0], decision_history(dtab, min(t, len(dtab) - 1)))
            _, d, _ = vec.step(np.zeros((1, 4), np.int64))
            if d[0]:
                break
        eval_seen = []
        orig = type(actor).forward

        def spy(m, local, h, return_gate=False, recent=None):
            eval_seen.append((h[0].detach().cpu().numpy().copy(), float(recent[0])))
            return orig(m, local, h, return_gate=return_gate, recent=recent)
        type(actor).forward = spy
        try:
            EV.evaluate(actor, [spec], [bank.table(spec)], H.cfg(), h_mode="shuffled", donor_tables=[dtab])
        finally:
            type(actor).forward = orig
        ev = eval_seen[::4]                                                 # one call per agent per decision
        n = min(len(ev), len(train_seen))
        self.assertGreater(n, len(dtab))
        for (ht, rt), (he, re_) in zip(train_seen[:n], ev[:n]):
            np.testing.assert_array_equal(ht, he)
            self.assertEqual(rt, re_)

    def test_cells_record_the_augmentation(self):
        with_h = H.tiny_train("allpos_MAPPO")["history_augmentation"]
        self.assertEqual(with_h["borrowed_share_declared"], 0.2)
        self.assertGreater(with_h["borrowed_episodes"], 0)
        self.assertLess(with_h["borrowed_episodes"], with_h["episodes_started"])
        no_h = H.tiny_train("NoHistory_MAPPO")["history_augmentation"]
        self.assertEqual((no_h["borrowed_share_declared"], no_h["borrowed_episodes"]), (0.0, 0))
