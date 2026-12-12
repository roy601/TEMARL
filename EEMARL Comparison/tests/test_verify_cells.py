# -*- coding: utf-8 -*-
"""verify_cells: an intact cell passes; a changed, missing or unlisted artifact is caught; adapted Yu's checkpoint
is checked where present (absent allowed unless required). Only file hashes are computed."""
import shutil
import tempfile
import unittest
from pathlib import Path

import verify_cells as V
from adapted_lin import lin as L
from common import core
from common.core import paths

FOLD = core.cells.folds()[0]
STEPS = 4096


class DeceptionCell(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        core.run_cell(L, FOLD, 0, out=cls.tmp, env_steps=STEPS, repeats=2)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _copy(self):
        out = Path(tempfile.mkdtemp(dir=self.tmp))
        shutil.copytree(core.cell_dir(L, FOLD["fold"], 0, self.tmp), core.cell_dir(L, FOLD["fold"], 0, out))
        return out, core.cell_dir(L, FOLD["fold"], 0, out)

    def test_every_recorded_artifact_is_mapped(self):
        dest = core.cell_dir(L, FOLD["fold"], 0, self.tmp)
        rec = paths.read_json(dest / "result.json")
        self.assertGreater(len(rec["hashes"]), 2)
        for key, sha in rec["hashes"].items():
            self.assertEqual(paths.sha_file(V.artifact_path(dest, key)), sha, key)
        with self.assertRaises(ValueError):
            V.artifact_path(dest, "something_else")

    def test_changed_and_missing_artifacts_are_caught(self):
        b = {"env_steps": STEPS, "repeats": 2}
        probs, n = V.check_cell(L, FOLD, 0, self.tmp, **b)
        self.assertEqual(probs, [])
        self.assertEqual(n, 1 + len(paths.read_json(core.cell_dir(L, FOLD["fold"], 0, self.tmp)
                                                    / "result.json")["hashes"]))
        out, dest = self._copy()
        npy = sorted(dest.glob("*.npy"))[0]
        npy.write_bytes(npy.read_bytes() + b"x")                       # a corrupted parameter file
        (dest / "traces" / "val_dynamic.npz").unlink()                 # a missing trace
        probs, _ = V.check_cell(L, FOLD, 0, out, **b)
        self.assertIn(f"changed {npy.name}", probs)
        self.assertIn("missing traces/val_dynamic.npz", probs)
        self.assertFalse(any("cell_complete" in p for p in probs))      # identity itself still fine
        (dest / "sealed_test.json").write_bytes(b"{}")                 # sealed file replaced
        probs, _ = V.check_cell(L, FOLD, 0, out, **b)
        self.assertTrue(any("cell_complete" in p for p in probs))
        (dest / "result.json").unlink()
        self.assertEqual(V.check_cell(L, FOLD, 0, out, **b)[0], ["result.json missing"])

    def test_method_summary(self):
        r = V.check_method(L, [FOLD], [0, 1], self.tmp, env_steps=STEPS, repeats=2)
        self.assertEqual(r["cells"], 2)
        self.assertIn(f"{FOLD['fold']}/s1", r["bad"])                      # never run here
        self.assertEqual(r["bad"][f"{FOLD['fold']}/s1"], ["result.json missing"])


class YuCell(unittest.TestCase):
    def test_checkpoint_rules(self):
        from prediction_yu import yu
        src = yu.cell_dir("LSTM", FOLD["fold"], 0)
        if not (src / "record.json").exists():
            self.skipTest("adapted Yu results are not in this checkout")
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            dest = yu.cell_dir("LSTM", FOLD["fold"], 0, out)
            dest.mkdir(parents=True)
            for name in ("record.json", "sealed_test_probs.npy"):
                shutil.copy2(src / name, dest / name)
            (dest / "model.pt").unlink(missing_ok=True)
            self.assertEqual(V.check_yu_cell("LSTM", FOLD, 0, out), ([], "absent"))
            r = V.check_yu([FOLD], [0], units=["LSTM"], out=out, require_checkpoints=True)
            self.assertIn("model.pt absent (required here)", r["bad"][f"LSTM/{FOLD['fold']}/s0"])
            (dest / "model.pt").write_bytes(b"not the trained model")
            self.assertEqual(V.check_yu_cell("LSTM", FOLD, 0, out), (["changed model.pt"], "changed"))
            rec = paths.read_json(dest / "record.json")
            rec["checkpoint_sha256"] = paths.sha_file(dest / "model.pt")   # a matching checkpoint
            paths.write_json(dest / "record.json", rec)
            self.assertEqual(V.check_yu_cell("LSTM", FOLD, 0, out)[1], "equal")


if __name__ == "__main__":
    unittest.main()
