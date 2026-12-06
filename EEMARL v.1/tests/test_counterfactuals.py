import unittest
import numpy as np
import helpers as H
from eemarl.counterfactuals import interventions as C
from eemarl.envs.env import EEMARLEnv
class ResponseControls(unittest.TestCase):
    def test_no_placement_interventions(self):
        self.assertFalse(any('zone' in x or 'placement' in x for x in C.CONDITIONS))
    def test_random_control_reproducible(self):
        env=EEMARLEnv(H.cfg()).reset(H.specs(H.P.runs(H.fold0(),'train')[:1],3)[0])
        a=C.RandomResponse(); b=C.RandomResponse(); a.begin(0,env); b.begin(0,env)
        for _ in range(20): np.testing.assert_array_equal(a(0,env,None),b(0,env,None))
    def test_conditions_have_estimands(self): self.assertEqual(set(C.CONDITIONS),set(C.ESTIMANDS))


class CounterfactualIntegrity(unittest.TestCase):
    """Fix 2026-12-06: restored checks removed in the response revision."""
    def test_random_draws_identical_across_arms(self):
        specs=H.specs(H.P.runs(H.fold0(),'train')[:2],3)
        e1=EEMARLEnv(H.cfg()).reset(specs[0]); e2=EEMARLEnv(H.cfg()).reset(specs[1])
        a=C.RandomResponse(); b=C.RandomResponse(); a.begin(5,e1); b.begin(5,e2)   # different episode states
        for _ in range(30):
            np.testing.assert_array_equal(a(5,e1,np.array([1,1,1,1])),b(5,e2,np.array([0,0,0,0])))
    def test_counterfactual_run_reproduces_and_never_overwrites_the_cell_trace(self):
        import tempfile
        from pathlib import Path
        from eemarl import cells
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)
            cells.run_cell("NoHistory_MAPPO",H.fold0(),0,"cpu",out=out,env_steps=256,repeats=2,hp=H.tiny_hp(),test=False)
            dest=cells.cell_dir("NoHistory_MAPPO",H.fold0()["fold"],0,out)
            before=H.paths.sha_file(dest/"traces"/"val_dynamic.npz")
            ident=H.paths.read_json(dest/"result.json")["run_identity_sha256"]   # spec 3: data/env fingerprint saved
            self.assertRegex(ident,r"^[0-9a-f]{64}$")
            res=cells.run_counterfactuals("NoHistory_MAPPO",H.fold0(),0,"val",[1,2,0,0],"cpu",out=out)
            self.assertEqual(H.paths.sha_file(dest/"traces"/"val_dynamic.npz"),before)
            self.assertNotIn("history_zero",res["conditions"])
            self.assertEqual(H.paths.read_json(dest/"counterfactual_val.json")["trace_sha256"]["dynamic"],before)
            rec=H.paths.read_json(dest/"result.json"); rec["hashes"]["trace_val_dynamic"]="0"*64
            H.paths.write_json(dest/"result.json",rec)
            with self.assertRaises(RuntimeError):
                cells.run_counterfactuals("NoHistory_MAPPO",H.fold0(),0,"val",[1,2,0,0],"cpu",out=out)

class CellManifest(unittest.TestCase):
    """Fix 2026-12-06: spec 9 asks for a full-cell manifest, one row per expected cell."""
    def test_manifest_lists_every_expected_cell_and_counts_none_without_artifacts(self):
        import tempfile
        from pathlib import Path
        from eemarl import arms, cells
        from eemarl.comparisons import analysis as AN
        with tempfile.TemporaryDirectory() as d:
            rows=AN.cell_manifest(Path(d))
        self.assertEqual(len(rows),len(arms.MAIN+arms.DIAGNOSTIC)*len(cells.folds())*10)
        self.assertEqual(len({(r["arm"],r["fold"],r["seed"]) for r in rows}),len(rows))
        self.assertFalse(any(r["complete"] for r in rows))



class IdentityVerification(unittest.TestCase):
    """External review 2026-12-06: writing a fingerprint is not enough; a cell, a reference set or a counterfactual
    record counts only if its saved identity equals the one expected from the CURRENT configuration."""

    def test_fingerprint_is_canonical_and_sensitive(self):
        import copy
        specs = H.specs(H.P.runs(H.fold0(), "val"), 1, 2)
        a = H.paths.fingerprint({"s": specs, "x": (1, 2)})
        self.assertEqual(a, H.paths.fingerprint({"x": [1, 2], "s": copy.deepcopy(specs)}))
        changed = copy.deepcopy(specs); changed[0].u[0, 0] += 1e-12
        self.assertNotEqual(a, H.paths.fingerprint({"s": changed, "x": (1, 2)}))

    def test_cell_counts_only_with_the_current_identity(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from eemarl import cells
        from eemarl.marl import trainer
        fid = H.fold0()["fold"]
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            cells.run_cell("NoHistory_IPPO", H.fold0(), 0, "cpu", out=out, env_steps=256, repeats=2,
                           hp=H.tiny_hp(), test=True)
            with patch.object(trainer, "HP", H.tiny_hp()):          # the tiny cell's settings declared "current"
                self.assertTrue(cells.cell_complete("NoHistory_IPPO", fid, 0, out, env_steps=256, repeats=2))
                real = cells.P.runs
                with patch.object(cells.P, "runs", lambda f, split: real(f, split)[:-1] if split == "train"
                                  else real(f, split)):                # same files, different training data now
                    self.assertFalse(cells.cell_complete("NoHistory_IPPO", fid, 0, out, env_steps=256, repeats=2))
            self.assertFalse(cells.cell_complete("NoHistory_IPPO", fid, 0, out, env_steps=256, repeats=2))  # declared hp

    def test_references_count_only_with_the_gate_joint_and_current_identity(self):
        import tempfile
        from pathlib import Path
        from eemarl import cells
        fid = H.fold0()["fold"]
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            cells.run_references(H.fold0(), 0, "test", [1, 2, 0, 0], out=out, repeats=2)
            self.assertFalse(cells.references_complete(fid, 0, out, repeats=2))        # no gate joint recorded
            H.paths.write_json(out / "gate" / "fixed_joints.json", {fid: {"E1": [1, 2, 0, 0], "P1": None}})
            self.assertTrue(cells.references_complete(fid, 0, out, repeats=2))
            H.paths.write_json(out / "gate" / "fixed_joints.json", {fid: {"E1": [2, 2, 0, 0], "P1": None}})
            self.assertFalse(cells.references_complete(fid, 0, out, repeats=2))        # fitted with another joint

    def test_counterfactuals_bind_to_their_cell_and_the_gate_joint(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from eemarl import cells
        fid = H.fold0()["fold"]
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            cells.run_cell("NoHistory_MAPPO", H.fold0(), 0, "cpu", out=out, env_steps=256, repeats=2,
                           hp=H.tiny_hp(), test=True)
            cells.run_counterfactuals("NoHistory_MAPPO", H.fold0(), 0, "test", [1, 2, 0, 0], "cpu", out=out)
            H.paths.write_json(out / "gate" / "fixed_joints.json", {fid: {"E1": [1, 2, 0, 0], "P1": None}})
            with patch.object(cells, "cell_complete", return_value=True):
                self.assertTrue(cells.counterfactual_complete("NoHistory_MAPPO", fid, 0, out))
                H.paths.write_json(out / "gate" / "fixed_joints.json", {fid: {"E1": [3, 2, 0, 0], "P1": None}})
                self.assertFalse(cells.counterfactual_complete("NoHistory_MAPPO", fid, 0, out))
                H.paths.write_json(out / "gate" / "fixed_joints.json", {fid: {"E1": [1, 2, 0, 0], "P1": None}})
                dest = cells.cell_dir("NoHistory_MAPPO", fid, 0, out)
                rec = H.paths.read_json(dest / "result.json"); rec["run_identity_sha256"] = "0" * 64
                H.paths.write_json(dest / "result.json", rec)
                self.assertFalse(cells.counterfactual_complete("NoHistory_MAPPO", fid, 0, out))
            self.assertFalse(cells.counterfactual_complete("NoHistory_MAPPO", fid, 0, out))   # cell not counted
