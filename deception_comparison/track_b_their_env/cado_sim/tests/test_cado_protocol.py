# -*- coding: utf-8 -*-
"""Protocol IDEA03-CADO 1.0 machinery: freeze check, runner, statistics, dry run, single opening.
The end-to-end rehearsal runs in a temporary folder with tiny budgets, and its "evaluation" episodes are
unused seeds 200-202: CADO's seeds 0-29 are never played here.

    deception_comparison/track_b_their_env/cado_sim/venv/Scripts/python.exe -m unittest discover \
        -s deception_comparison/track_b_their_env/cado_sim/tests
"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cado_temarl as C  # noqa: E402
import evaluate_cado as EV  # noqa: E402
import run_cado as RC  # noqa: E402
import spec_cado as SP  # noqa: E402


class Statistics(unittest.TestCase):
    def test_holm(self):
        self.assertEqual([round(p, 6) for p in EV.holm([0.01, 0.04, 0.03])], [0.03, 0.06, 0.06])

    def test_verdict_rule(self):
        self.assertEqual(EV.verdict(0.01, 0.05, 0.01, "CADO"), "TEMARL outperforms CADO")
        self.assertEqual(EV.verdict(-0.05, -0.01, 0.01, "CADO"), "CADO outperforms TEMARL")
        self.assertEqual(EV.verdict(0.01, 0.05, 0.20, "CADO"), "no difference shown")
        self.assertEqual(EV.verdict(-0.01, 0.05, 0.01, "CADO"), "no difference shown")

    def test_family_on_known_numbers(self):
        a = np.linspace(1.0, 2.0, 30)
        rows = EV.family({"TEMARL": a.copy(), "CADO": a}, [("TEMARL", "CADO")])
        self.assertEqual(rows[0]["verdict"], "no difference shown")        # identical: p = 1
        rows = EV.family({"TEMARL": a + np.linspace(0.1, 0.6, 30), "CADO": a}, [("TEMARL", "CADO")])
        self.assertAlmostEqual(rows[0]["mean"], 0.35)
        self.assertEqual(rows[0]["verdict"], "TEMARL outperforms CADO")
        rows = EV.family({"TEMARL": a - np.linspace(0.1, 0.6, 30), "CADO": a}, [("TEMARL", "CADO")])
        self.assertEqual(rows[0]["verdict"], "CADO outperforms TEMARL")
        noisy = a + np.tile([0.3, -0.3], 15)
        self.assertEqual(EV.family({"TEMARL": noisy, "CADO": a}, [("TEMARL", "CADO")])[0]["verdict"],
                         "no difference shown")

    def test_seed_units(self):
        rows = [{"seed": 0, "utility": 1.0}, {"seed": 0, "utility": 3.0}, {"seed": 1, "utility": 5.0}]
        np.testing.assert_array_equal(EV.seed_units(rows, "utility", [0, 1]), [2.0, 5.0])


class Guards(unittest.TestCase):
    def test_not_frozen_yet(self):
        if SP.SPEC.exists():
            self.skipTest("protocol frozen")
        self.assertTrue(SP.check())
        with self.assertRaises(SystemExit):
            RC.run_cell("nohistory", 0, env_steps=10)
        with self.assertRaises(SystemExit):
            EV.open_test()


class FreezeRecord(unittest.TestCase):
    """spec_cado: copy into a separate frozen folder; any change, missing file or version change fails."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.saved_root = SP.FROZEN_ROOT
        SP.FROZEN_ROOT = self.tmp / "frozen" / "idea03_cado_1.0"
        self.saved_run = SP.subprocess.run

        class Done:                                             # pretend the draft files are committed
            stdout = ""
        SP.subprocess.run = lambda *a, **k: Done()

    def tearDown(self):
        SP.FROZEN_ROOT, SP.subprocess.run = self.saved_root, self.saved_run
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_freeze_copies_and_checks(self):
        SP.freeze("2099-01-01")
        root = SP.FROZEN_ROOT
        self.assertTrue(all((root / f).exists() for f in SP.OWN_FILES))
        self.assertEqual(SP.check(root), [])
        with self.assertRaises(SystemExit):
            SP.freeze("2099-01-02")                              # never twice
        (root / "run_cado.py").write_text((root / "run_cado.py").read_text(encoding="utf-8") + "\n# edit\n",
                                          encoding="utf-8")
        self.assertTrue(any("run_cado.py changed" in p for p in SP.check(root)))

    def test_version_and_file_set_changes_fail(self):
        SP.freeze("2099-01-01")
        root = SP.FROZEN_ROOT
        spec = json.loads((root / "SPEC_CADO.json").read_text(encoding="utf-8"))
        spec["versions"]["numpy"] = "0.0.0"
        spec["files"].pop("DESIGN.md")
        (root / "SPEC_CADO.json").write_text(json.dumps(spec), encoding="utf-8")
        problems = SP.check(root)
        self.assertTrue(any("numpy" in p for p in problems))
        self.assertTrue(any("set of pinned files" in p for p in problems))

    def test_draft_folder_is_not_frozen(self):
        if (SP.HERE / "SPEC_CADO.json").exists():
            self.skipTest("this is a frozen copy")              # frozen/NOTES.md, 2026-11-30
        self.assertTrue(SP.check())                              # the draft has no SPEC_CADO.json


class Rehearsal(unittest.TestCase):
    """Train -> seal -> dry run -> open, in a temporary folder, on unused seeds (200-202) only."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.saved = (RC.OUT, RC.SEEDS, C.EVAL_SEEDS, C.pretrain_encoder, SP.check, EV.OPENED, EV.DRY, EV.RESULTS)
        RC.OUT, RC.SEEDS = self.tmp / "results", range(1)
        C.EVAL_SEEDS = [200, 201, 202]                   # unused seeds stand in for CADO's 0-29
        orig = C.pretrain_encoder
        C.pretrain_encoder = lambda seed: orig(seed, n_episodes=6, max_updates=143)
        SP.check = lambda: []
        EV.OPENED, EV.DRY = RC.OUT / "TEST_OPENED.json", RC.OUT / "DRY_RUN_VALIDATION.json"
        EV.RESULTS = self.tmp / "out_test"
        self._spec = SP.SPEC
        SP.SPEC = self.tmp / "SPEC_CADO.json"
        SP.SPEC.write_text("{}", encoding="utf-8")

    def tearDown(self):
        (RC.OUT, RC.SEEDS, C.EVAL_SEEDS, C.pretrain_encoder, SP.check, EV.OPENED, EV.DRY, EV.RESULTS) = self.saved
        SP.SPEC = self._spec
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_end_to_end(self):
        for arm in RC.ARMS:
            RC.run_cell(arm, 0, env_steps=3840, out=RC.OUT)
            res = json.loads((RC.cell_dir(arm, 0) / "result.json").read_text(encoding="utf-8"))
            self.assertNotIn("primary", res)                                # nothing of the test in result.json
            self.assertEqual(res["episodes_sealed"]["primary"], 3 * 12)
        EV.dry_run()
        self.assertTrue(json.loads(EV.DRY.read_text(encoding="utf-8"))["pass"])
        EV.open_test()
        self.assertTrue(EV.OPENED.exists())
        with self.assertRaises(SystemExit):
            EV.open_test()                                                  # never twice
        out = json.loads((EV.RESULTS / "IDEA03_CADO_RESULTS.json").read_text(encoding="utf-8"))
        self.assertEqual(set(out["families"]), {"P (primary)", "R", "H (history)"})

    def test_guards_around_cells_and_opening(self):
        with self.assertRaises(SystemExit):
            RC.run_cell("temarl", 99, env_steps=10, out=RC.OUT)            # outside the 20 cells
        d = RC.cell_dir("nohistory", 0)
        d.mkdir(parents=True)
        (d / "sealed_test.json").write_text("{}", encoding="utf-8")      # played but not finished
        with self.assertRaises(SystemExit):
            RC.run_cell("nohistory", 0, env_steps=10, out=RC.OUT)
        shutil.rmtree(d)
        for arm in RC.ARMS:
            RC.run_cell(arm, 0, env_steps=3840, out=RC.OUT)
        EV.dry_run()
        res = RC.cell_dir("temarl", 0) / "result.json"
        res.write_text(res.read_text(encoding="utf-8").replace('"seed": 0', '"seed": 0 '), encoding="utf-8")
        with self.assertRaises(SystemExit):
            EV.open_test()                                                  # changed after the dry run
        self.assertFalse(EV.OPENED.exists())                                # the opening was not used up


if __name__ == "__main__":
    unittest.main()
