# -*- coding: utf-8 -*-
"""Family 7 pipeline on VALIDATION traces only (no test file is read): 24 contrasts with Holm, identical inputs
give a zero contrast, hash / replay / same-episode checks reject foreign traces, and the test opening refuses
before EEMARL's own opening and after its own."""
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np

import family7 as F7
from common import core
from common.core import TR, cells, paths

FOLDS = cells.folds()[:2]
SEEDS = [0, 1]
SOURCE = {"allpos_MAPPO": "adapted_lin.lin", "lstm_MAPPO": "adapted_drdppo.drdppo",
          "gru_MAPPO": "adapted_d3o.d3o", "allpos_IPPO": "adapted_asd.asd", "lstm_IPPO": "adapted_lin.lin",
          "gru_IPPO": "adapted_drdppo.drdppo", "NoHistory_IPPO": "adapted_d3o.d3o",
          "NoHistory_MAPPO": "adapted_asd.asd"}


def _fake_eemarl(root: Path, swap=None):
    """EEMARL-shaped cells whose validation traces are copies of the baselines' validation traces."""
    import importlib
    for arm, mod in SOURCE.items():
        m = importlib.import_module(mod)
        for f in FOLDS:
            for s in SEEDS:
                src_seed = swap.get((arm, f["fold"], s), s) if swap else s
                src = core.cell_dir(m, f["fold"], src_seed) / "traces" / "val_dynamic.npz"
                d = cells.cell_dir(arm, f["fold"], s, root)
                tr = TR.load(src)
                if src_seed != s:                                  # a foreign episode set, relabelled
                    tr["header"] = dict(tr["header"], seed=s)
                sha = TR.save(tr, d / "traces" / "val_dynamic.npz")
                paths.write_json(d / "result.json", {"hashes": {"trace_val_dynamic": sha}})


class Family7(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        _fake_eemarl(cls.tmp / "eemarl")
        cls.res = F7.dry_run(cls.tmp / "eemarl", folds=FOLDS, seeds=SEEDS, dest=cls.tmp / "f7")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_family_and_holm(self):
        fam = self.res["family7"]
        self.assertEqual(len(fam), 24)
        self.assertEqual({(c["a"], c["b"], c["metric"]) for c in fam},
                         {(a, F7.label(m), o) for a in F7.CONFIRMATORY for m in F7.methods() for o in ("E1", "P1")})
        for c in fam:
            if c["p"] is not None:
                self.assertGreaterEqual(c["p_holm"], c["p"] - 1e-15)
            self.assertEqual(c["a_better"] + c["b_better"] + c["ties"], c["n_runs"])
        self.assertEqual(len(self.res["descriptive_vs_other_arms"]), 5 * 4)
        self.assertTrue((self.tmp / "f7" / "REPORT.md").exists())

    def test_identical_inputs_give_zero(self):
        c = next(x for x in self.res["family7"]
                 if (x["a"], x["b"], x["metric"]) == ("allpos_MAPPO", "adapted_lin2026", "E1"))
        self.assertEqual(c["mean_diff"], 0.0)
        self.assertEqual(c["ties"], c["n_runs"])
        self.assertEqual(c["verdict"], "no difference shown")
        self.assertGreater(c["n_runs"], 0)

    def test_checks_counted(self):
        ck = self.res["checks"]
        self.assertEqual(ck["traces"], len(FOLDS) * len(SEEDS) * (len(SOURCE) + 4))
        self.assertGreater(ck["steps_replayed"], 0)
        self.assertEqual(ck["sealed_e1_checked"], 0)                   # validation: no sealed file is opened

    def test_required_runs(self):
        rows, _ = F7.collect("val", FOLDS[:1], [0], self.tmp / "eemarl")
        with self.assertRaises(RuntimeError):
            F7.analyse(rows, require_runs=29)

    def test_foreign_or_tampered_trace_is_rejected(self):
        root = self.tmp / "bad"
        _fake_eemarl(root, swap={("gru_MAPPO", FOLDS[0]["fold"], 0): 1})     # another seed's episodes
        with self.assertRaises((AssertionError, RuntimeError)):
            F7.collect("val", FOLDS[:1], [0], root)
        rec = cells.cell_dir("lstm_MAPPO", FOLDS[0]["fold"], 0, self.tmp / "eemarl") / "result.json"
        good = paths.read_json(rec)
        paths.write_json(rec, {"hashes": {"trace_val_dynamic": "0" * 64}})
        try:
            with self.assertRaises(RuntimeError):
                F7.collect("val", FOLDS[:1], [0], self.tmp / "eemarl")
        finally:
            paths.write_json(rec, good)

    def test_opening_refuses_before_eemarl_and_after_itself(self):
        out = self.tmp / "open"
        with self.assertRaises(SystemExit) as cm:
            F7.open_test(self.tmp / "eemarl", out)
        self.assertIn("EEMARL's own test is not opened", str(cm.exception))
        self.assertFalse((out / "FAMILY7").exists())                   # nothing written, nothing read
        paths.write_json(out / "FAMILY7" / "OPENED.json", {"opened": "x"})
        with self.assertRaises(SystemExit) as cm:
            F7.open_test(self.tmp / "eemarl", out)
        self.assertIn("already opened", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
