# -*- coding: utf-8 -*-
"""Protocol D1.2 machinery. The rehearsals use VALIDATION runs as stand-in test runs (TEST_SPLIT = "val")
and a temporary folder, so no test episode of either dataset is played here.

    python -m unittest discover -s deception_comparison/d1_2/tests
"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import run_d12 as RD  # noqa: E402
import evaluate_d12 as EV  # noqa: E402
import spec_d12 as SP  # noqa: E402


class Design(unittest.TestCase):
    def test_arms_cells_and_families(self):
        self.assertEqual(RD.ARMS, ("hawkeyes_gated", "hawkeyes_ungated", "qmix"))
        self.assertEqual(len(RD.jobs("camlds")), 3 * 32 * 10)
        self.assertEqual(len(RD.jobs("casinolimit")), 3 * 5 * 10)
        self.assertEqual(len(EV.FAMILIES["camlds"]), 4)
        self.assertEqual({m for _, b, m in EV.FAMILIES["camlds"] if b.startswith("hawkeyes")}, {"P1"})
        self.assertEqual({m for _, _, m in EV.FAMILIES["casinolimit"]}, {"E1"})
        self.assertEqual((RD.REPEATS, RD.VAL_SEED, RD.TEST_SEED, RD.TEST_SPLIT), (20, 100000, 200000, "test"))

    def test_verdict_rule(self):
        base = {"a": "allpos", "b": "qmix"}
        self.assertEqual(EV.verdict({**base, "ci": [0.1, 0.3], "p_holm": 0.01, "mean": 0.2}), "TEMARL outperforms QMIX")
        self.assertEqual(EV.verdict({**base, "ci": [-0.3, -0.1], "p_holm": 0.01, "mean": -0.2}), "QMIX outperforms TEMARL")
        self.assertEqual(EV.verdict({**base, "ci": [0.1, 0.3], "p_holm": 0.2, "mean": 0.2}), "no difference shown")
        self.assertEqual(EV.verdict({**base, "ci": [-0.1, 0.3], "p_holm": 0.01, "mean": 0.1}), "no difference shown")

    def test_family_uses_d10_statistics(self):
        runs = {f"r{i}": float(i) for i in range(29)}
        vals = {("allpos", "E1"): {k: v + 0.5 + 0.01 * i for i, (k, v) in enumerate(runs.items())},
                ("qmix", "E1"): runs}
        c = EV.family(vals, [("allpos", "qmix", "E1")])[0]
        self.assertEqual(c["n_runs"], 29)
        self.assertEqual(c["verdict"], "TEMARL outperforms QMIX")


class Guards(unittest.TestCase):
    def test_draft_is_not_frozen(self):
        if (SP.HERE / "SPEC_D12.json").exists():
            self.skipTest("this is a frozen copy")
        self.assertTrue(SP.check())
        with self.assertRaises(SystemExit):
            RD.run_cell("camlds", "qmix", 0, 0, env_steps=10)
        with self.assertRaises(SystemExit):
            EV.open_test("camlds")


class FreezeRecord(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.saved = (SP.FROZEN_ROOT, SP.subprocess.run)
        SP.FROZEN_ROOT = self.tmp / "frozen" / "d1_2"

        class Done:
            stdout = ""
        SP.subprocess.run = lambda *a, **k: Done()

    def tearDown(self):
        SP.FROZEN_ROOT, SP.subprocess.run = self.saved
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_freeze_copies_flat_and_checks(self):
        if (SP.HERE / "SPEC_D12.json").exists():
            self.skipTest("this is a frozen copy")
        SP.freeze("2099-01-01")
        root = SP.FROZEN_ROOT
        for f in SP.OWN_FILES + list(SP.COMPARATORS):
            self.assertTrue((root / f).exists(), f)
        self.assertEqual(SP.check(root), [])
        with self.assertRaises(SystemExit):
            SP.freeze("2099-01-02")
        (root / "qmix_d12.py").write_text((root / "qmix_d12.py").read_text(encoding="utf-8") + "\n#x\n", encoding="utf-8")
        self.assertTrue(any("qmix_d12.py changed" in p for p in SP.check(root)))


class Rehearsal(unittest.TestCase):
    """CAM-LDS fold 0, seed 0, all three arms, tiny budgets; validation runs stand in for test runs."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.saved = (RD.OUT, RD.SEEDS, RD.TEST_SPLIT, RD.n_folds, SP.check, SP.SPEC, EV.temarl_opened, EV.temarl_rows,
                      EV.RESULTS)
        RD.OUT, RD.SEEDS, RD.TEST_SPLIT = self.tmp / "results", range(1), "val"
        EV.RESULTS = self.tmp / "out_test"                         # never the draft folder
        RD.n_folds = lambda world: 1
        SP.check = lambda folder=None: []
        SP.SPEC = self.tmp / "SPEC_D12.json"
        SP.SPEC.write_text("{}", encoding="utf-8")
        opened = self.tmp / "TEMARL_OPENED.json"
        opened.write_text("{}", encoding="utf-8")
        EV.temarl_opened = lambda world: opened

    def tearDown(self):
        (RD.OUT, RD.SEEDS, RD.TEST_SPLIT, RD.n_folds, SP.check, SP.SPEC, EV.temarl_opened, EV.temarl_rows,
         EV.RESULTS) = self.saved
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_end_to_end(self):
        for arm in RD.ARMS:
            RD.run_cell("camlds", arm, 0, 0, env_steps=300, out=RD.OUT)
        fold = RD.world_folds("camlds")[0]["fold"]
        res = json.loads((RD.cell_dir("camlds", "qmix", fold, 0) / "result.json").read_text(encoding="utf-8"))
        self.assertNotIn("test", res)
        self.assertEqual((res["test_seed"], res["eval_repeats"], res["test_split"]), (200000, 20, "val"))
        d = RD.cell_dir("camlds", "qmix", fold, 0)
        self.assertTrue((d / "TEST_STARTED.json").exists())
        (d / "result.json").rename(d / "result.bak")
        (d / "sealed_test.json").rename(d / "sealed.bak")
        try:
            with self.assertRaises(SystemExit):                     # test started, no result: never replayed
                RD.run_cell("camlds", "qmix", 0, 0, env_steps=300, out=RD.OUT)
        finally:
            (d / "result.bak").rename(d / "result.json")
            (d / "sealed.bak").rename(d / "sealed_test.json")
        EV.dry_run("camlds")
        self.assertTrue(json.loads(EV.marker("camlds", "DRY_RUN_VALIDATION.json").read_text(encoding="utf-8"))["pass"])
        qmix_rows = json.loads((RD.cell_dir("camlds", "qmix", fold, 0) / "sealed_test.json").read_text(encoding="utf-8"))["test"]
        EV.temarl_rows = lambda world, fid, s: [dict(r, dwell=r["dwell"] + 1.0) for r in qmix_rows]
        EV.open_test("camlds")
        m = json.loads(EV.marker("camlds", "TEST_OPENED.json").read_text(encoding="utf-8"))
        self.assertEqual(len(m["results_sha256"]), 64)
        self.assertTrue((EV.RESULTS / "D1_2_RESULTS_camlds.json").exists())
        self.assertFalse((HERE / "out_test").exists())              # nothing written into the draft
        with self.assertRaises(SystemExit):
            EV.open_test("camlds")


class TemarlMarker(unittest.TestCase):
    def test_casinolimit_marker_is_cl_d10s(self):
        p = EV.temarl_opened("casinolimit")
        self.assertEqual(p.parent.name, "results_cl")
        self.assertEqual(p.name, "TEST_OPENED.json")


class CasinoLimitCell(unittest.TestCase):
    def test_one_cell_in_its_own_process(self):
        code = (
            "import sys, tempfile; from pathlib import Path; sys.path.insert(0, r'%s');"
            "import run_d12 as RD, spec_d12 as SP; t = Path(tempfile.mkdtemp());"
            "RD.OUT = t; RD.TEST_SPLIT = 'val'; SP.check = lambda folder=None: []; SP.SPEC = t / 's.json';"
            "SP.SPEC.write_text('{}');"
            "RD.run_cell('casinolimit', 'hawkeyes_gated', 0, 0, env_steps=300, out=t); print('CL OK')") % HERE
        out = subprocess.run([sys.executable, "-W", "ignore", "-c", code], capture_output=True, text=True)
        self.assertIn("CL OK", out.stdout, out.stderr[-3000:])


if __name__ == "__main__":
    unittest.main()
