# -*- coding: utf-8 -*-
"""Tests for the protocol 1.3 Kuwano comparison (prediction_kuwano/kuwano_eemarl.py).

No real test target is ever joined with a real prediction here: the alignment tests read point identities only
(run, position, exec_index), and scoring / opening run on synthetic predictions, logits and targets.
"""
import json
import tempfile
import unittest
import zlib
from pathlib import Path

import numpy as np

from common.core import cells
from prediction_kuwano import kuwano_eemarl as K

LID = K.labels()
NT = len(LID)
INV = {i: t for t, i in LID.items()}


def _rng(*parts):
    return np.random.default_rng(zlib.crc32("/".join(map(str, parts)).encode()))


class FakeSource:
    """Encoder stand-in: random validation logits on the REAL validation targets (validation only); test logits from
    a function, or a refusal that proves a stage never reads them."""

    def __init__(self, n_points, test=None):
        self.n_points, self.test, self.test_reads, self._val = n_points, test, 0, {}

    def sealed_record(self, a, f, s):
        return {"n_test_windows": self.n_points[f["fold"]], "sha256": f"fake-{a}-{f['fold']}-{s}"}

    def validation(self, a, f, s):
        if f["fold"] not in self._val:
            self._val[f["fold"]] = np.asarray(K._registry().data.fold_data(f)["val"][2], np.float64)
        y = self._val[f["fold"]]
        return _rng("val", a, f["fold"], s).normal(-2.0, 1.5, y.shape) + 3.0 * y, y

    def test_logits(self, a, f, s):
        self.test_reads += 1
        if self.test is None:
            raise AssertionError("a test logit was read")
        return self.test(a, f, s)


class FakeYu:
    """Adapted Yu stand-in: validation records and Dirichlet test probabilities; counts test reads."""

    def __init__(self, n_points, frozen=True):
        self.n_points, self.frozen, self.test_reads = n_points, frozen, 0

    def require_freeze(self):
        if not self.frozen:
            raise SystemExit("refusing: adapted Yu is not frozen")
        return {"fake": True}

    def record(self, u, f, s):
        return {"sealed_test_sha256": f"yu-{u}-{f['fold']}-{s}", "threshold": 0.1,
                "validation": {"micro_f1": 0.5 + 0.01 * s}}

    def probs(self, u, f, s):
        self.test_reads += 1
        return _rng("yu", u, f["fold"], s).dirichlet(np.ones(NT), size=self.n_points[f["fold"]])


def synthetic_kuwano(kpts, seed=0):
    rng, out = np.random.default_rng(seed), {}
    for key, pts in kpts.items():
        out[key] = [{"run": r, "pos": p, "exec_index": e,
                     "predicted": [INV[i] for i in sorted(rng.choice(NT, size=int(rng.integers(0, 4)), replace=False))],
                     "top10": [INV[int(i)] for i in rng.permutation(NT)[:10]]} for r, p, e in pts]
    return out


def synthetic_targets(n_points, seed=1):
    rng, out = np.random.default_rng(seed), {}
    for f, n in n_points.items():
        y = np.zeros((n, NT))
        for i in range(n):
            y[i, rng.choice(NT, size=int(rng.integers(1, 3)), replace=False)] = 1.0
        out[f] = y
    return out


class Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folds = cells.folds()
        cls.kpts = K.kuwano_points()
        cls.n_points = {f["fold"]: len(K.fold_points(f)) for f in cls.folds}


class Integrity(Fixture):
    def test_pinned_inputs_unchanged(self):
        self.assertEqual(K.check_pinned(), K.PINNED)

    def test_every_kuwano_point_is_an_eemarl_test_window(self):
        a = K.check_alignment(self.folds, self.kpts)
        self.assertEqual(a["points_per_condition"], {"scenario": 331, "variant": 790})
        self.assertEqual(sum(self.n_points.values()), 1121)

    def test_a_shifted_point_is_refused(self):
        bad = dict(self.kpts)
        key = (K.PRIMARY_COMPARATOR, self.folds[0]["fold"])
        bad[key] = list(reversed(bad[key]))
        with self.assertRaises(SystemExit):
            K.check_alignment(self.folds, bad)

    def test_protocol_constants_come_from_protocol_1_0(self):
        self.assertEqual(K.GRID, (0.1, 0.2, 0.3, 0.4, 0.5))
        self.assertEqual(K.SEEDS, tuple(range(10)))
        self.assertEqual(K.PRIMARY_COMPARATOR, "K-A-val@W16")
        self.assertEqual(len(K.HOLM), 5)
        self.assertEqual(K.N_VARIANT_FOLDS, 29)


class Scoring(unittest.TestCase):
    def test_kuwano_decisions_and_ranking(self):
        top = [INV[i] for i in range(10, 20)]
        dec, rs = K.kuwano_matrices([{"predicted": [INV[3], INV[5]], "top10": top}], LID)
        self.assertEqual(set(np.flatnonzero(dec[0])), {3, 5})
        self.assertEqual(rs[0, 10], 10.0)
        self.assertEqual(rs[0, 19], 1.0)
        self.assertEqual(rs[0, 0], 0.0)
        y = np.zeros((1, NT))
        y[0, 10] = y[0, 3] = 1.0
        m = K.metrics_from(dec, rs, y, 0.5)
        self.assertEqual(m["precision_at_1"], 1.0)
        self.assertAlmostEqual(m["micro_f1"], 0.5)          # 1 tp, 1 fp, 1 fn


class EndToEnd(Fixture):
    def test_identical_decisions_give_zero_differences(self):
        kw = synthetic_kuwano(self.kpts)
        ys = synthetic_targets(self.n_points)
        ka = {f: K.kuwano_matrices(kw[(K.PRIMARY_COMPARATOR, f)], LID)[0] for f in self.n_points}
        thr = {a: {f: [0.3] * 10 for f in self.n_points} for a in K.ARCHS}
        sc = K.score(self.folds, thr, kw, lambda a, f, s: np.where(ka[f["fold"]] > 0, 6.0, -6.0),
                     lambda f: ys[f["fold"]], LID)
        res = K.analyse(sc)
        for c in res["holm_family"]:
            if c["b"] == K.PRIMARY_COMPARATOR:
                self.assertEqual(c["mean_diff"], 0.0)
                self.assertEqual(c["outcome"], "no difference shown")
                self.assertEqual(c["n_folds"], 29)
        self.assertEqual(len(res["scenario_family"]), 3)
        self.assertIn("Holm family", K.render(res | {"thresholds": K.threshold_summary(thr)}, "synthetic"))

    def test_dry_run_reads_no_test_file(self):
        src = FakeSource(self.n_points)
        orig = (K.test_targets, K.kuwano_predictions)
        K.test_targets = K.kuwano_predictions = lambda *a, **k: (_ for _ in ()).throw(AssertionError("test read"))
        try:
            with tempfile.TemporaryDirectory() as d:
                fy = FakeYu(self.n_points)
                res = K.dry_run(out=Path(d), source=src, folds=self.folds, yu_source=fy)
                self.assertTrue((Path(d) / "KUWANO_val" / "REPORT.md").exists())
        finally:
            K.test_targets, K.kuwano_predictions = orig
        self.assertEqual(src.test_reads, 0)
        self.assertEqual(res["sealed_encoder_outputs_checked"], 960)
        self.assertEqual(len(res["holm_pipeline_check"]), 5)
        self.assertEqual(len(res["holm_pipeline_check_yu"]), 3)
        self.assertEqual(res["yu_cells_complete"], 960)
        self.assertEqual(fy.test_reads, 0)

    def test_opening_guards_and_runs_once(self):
        ys = synthetic_targets(self.n_points)
        src = FakeSource(self.n_points, test=lambda a, f, s: _rng("test", a, f["fold"], s).normal(
            -2.0, 2.0, (self.n_points[f["fold"]], NT)))
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            eem = d / "eemarl"
            fy = FakeYu(self.n_points, frozen=False)
            kw = dict(out=d, eemarl_out=eem, source=src, folds=self.folds, yu_source=fy,
                      kuwano_loader=lambda: synthetic_kuwano(self.kpts), targets_of=lambda f: ys[f["fold"]])
            with self.assertRaisesRegex(SystemExit, "not frozen"):
                K.open_test(freeze_path=d / "missing.json", **kw)
            fz = d / "FREEZE.json"
            K.freeze("2026-12-10", path=fz)
            with self.assertRaises(SystemExit):
                K.freeze("2026-12-10", path=fz)               # never overwritten
            with self.assertRaisesRegex(SystemExit, "not opened yet"):
                K.open_test(freeze_path=fz, **kw)
            self.assertEqual(src.test_reads, 0)
            (eem / "OPENED").mkdir(parents=True)
            (eem / "OPENED" / "OPENED.json").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "Yu is not frozen"):
                K.open_test(freeze_path=fz, **kw)
            self.assertEqual(src.test_reads + fy.test_reads, 0)
            fy.frozen = True
            report = K.open_test(freeze_path=fz, **kw)
            self.assertTrue(report.exists())
            self.assertEqual(src.test_reads, 960)
            self.assertEqual(fy.test_reads, 960)
            text = report.read_text(encoding="utf-8")
            self.assertIn("Holm family", text)
            self.assertIn("Family Y", text)
            self.assertIn("adapted Yu LSTM-seq2seq", text)
            with self.assertRaisesRegex(SystemExit, "already opened"):
                K.open_test(freeze_path=fz, **kw)

    def test_a_changed_frozen_file_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            fz = Path(d) / "FREEZE.json"
            K.freeze("2026-12-10", path=fz)
            rec = json.loads(fz.read_text(encoding="utf-8"))
            rec["files"]["prediction_kuwano/kuwano_eemarl.py"] = "0" * 64
            fz.write_text(json.dumps(rec), encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "changed since the freeze"):
                K.require_freeze(fz)


if __name__ == "__main__":
    unittest.main()
