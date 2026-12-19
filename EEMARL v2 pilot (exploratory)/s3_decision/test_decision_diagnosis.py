"""Regression tests for S3 diagnosis; frozen simulator, temporary outputs only."""
import copy
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import decision_diagnosis as D
import torch
import numpy as np

D.DEV.configure('cpu', 1)


class DiagnosisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import actor
        import pilot
        from eemarl.encoders import registry
        cls.fold = D.CL.pilot_fold('S2')
        root = pilot.ensure_smoke_encoder('S2', 0)
        cls.encoder, _ = registry.load('allpos', cls.fold, 0, 'cpu', out_root=root)
        torch.manual_seed(0)
        cls.actor = actor.build_actor('gmu')
        cls.actor.configure_reliability(cls.encoder)
        # Force the frozen actor to propose ordinary responses so N_fail examples are guaranteed.
        with torch.no_grad():
            cls.actor.head[-1].weight.zero_()
            cls.actor.head[-1].bias.zero_()
            cls.actor.head[-1].bias[0] = 2
        cls.actor.eval()
        cls.bank = D.C.M.HistoryBank(cls.encoder, D.C.cells.data.W, 'cpu')
        cls.cfg, _ = D.C.cells.config()
        cls.bundles = D.CL.final_bundles(cls.fold, 0, 1)[:1]
        cls.rows, cls.traces = D.AR.diag_evaluate(cls.actor, cls.bundles, cls.bank, cls.cfg,
                                                 device='cpu', setting=D.SETTING)

    def test_normal_replay_and_all_six_alternatives(self):
        events, rows = D.analyse(self.actor, self.bank, self.bundles, self.rows, self.traces, self.cfg)
        self.assertTrue(events)
        self.assertEqual(rows, self.rows)
        D.validate_decisions(events, self.traces, rows)
        wrong = copy.deepcopy(events)
        wrong[0]["N_fail"] = not wrong[0]["N_fail"]
        with self.assertRaisesRegex(RuntimeError, "disagrees"):
            D.validate_decisions(wrong, self.traces, rows)
        for event in events:
            self.assertEqual(len(event['alternatives']), 6 if event['N_fail'] else 0)
            if event['N_fail']:
                self.assertEqual(event['alternatives'][0]['outcome'], event['normal_outcome'])
            self.assertEqual(event['prediction']['actual_labels'],
                             list(self.bundles[0].specs[event['slot']].commands[event['command']]))
            self.assertTrue(all(np.isfinite(event[k]).all() for k in (
                'probabilities', 'zero_target_history_probabilities', 'zero_all_history_probabilities')))
            self.assertGreaterEqual(event['history_reliability'], 0)

    def test_report_and_verify_command(self):
        events, _ = D.analyse(self.actor, self.bank, self.bundles, self.rows, self.traces, self.cfg)
        data = [(arm, seed, events) for arm in D.ARMS for seed in D.SEEDS]
        with tempfile.TemporaryDirectory() as td, patch.object(D, "checked_cells", return_value=data):
            root = Path(td)
            for arm in D.ARMS:
                for seed in D.SEEDS:
                    D.cell_dir(root, arm, seed).mkdir(parents=True)
            D.report(root)
            self.assertEqual(D.main(["verify", "--root", str(root)]), 0)
            (root / "SUMMARY.md").write_text("edited", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "differs"):
                D.main(["verify", "--root", str(root)])
            self.assertEqual((root / "SUMMARY.md").read_text(), "edited")

    def test_snapshot_isolation_and_original_budget(self):
        b = self.bundles[0]
        env = D.AR.DiagAdapter(self.cfg).reset(b, [self.bank.table(s) for s in b.specs])
        active = env.env.active()[0]
        slot = 0
        while not env.done and D.AR.ArbitratedEnv.next_command(env.env.streams[slot])[0] not in D.AR.E.ZONE_AGENT:
            env.step(np.zeros(4, dtype=np.int64))
        self.assertFalse(env.done)
        before = copy.deepcopy(env)
        branches, outcomes = D.alternatives(self.actor, env, np.array([2, 2, 2, 2]), slot, 'cpu')
        self.assertEqual(env.env.T, before.env.T)
        self.assertTrue(np.array_equal(env.local, before.local))
        self.assertTrue(any(x['denied'] for x in outcomes if x['action'] in D.AR.HIGH))
        for branch in branches:
            self.assertTrue(branch.done)
            self.assertLessEqual(branch.env.st['high_executed'], branch.env.st['ticks'])

    def test_changed_reference_is_refused(self):
        rows = copy.deepcopy(self.rows)
        rows[0]['streams'][0]['dwell'] += 1
        with self.assertRaisesRegex(RuntimeError, 'differs'):
            D.analyse(self.actor, self.bank, self.bundles, rows, self.traces, self.cfg)

    def test_missing_or_duplicated_selection_is_refused(self):
        traces = copy.deepcopy(self.traces)
        c = next(c for c in traces[0]['cmds'] if c[D.AR.COL['threat']])
        c[D.AR.COL['T']] += 999
        with self.assertRaisesRegex(RuntimeError, 'missed|differs'):
            D.analyse(self.actor, self.bank, self.bundles, self.rows, traces, self.cfg)

    def test_code_change_is_refused(self):
        with patch.object(D.C.paths, 'sha_lf', return_value='other'):
            with self.assertRaisesRegex(RuntimeError, 'changed'):
                D.code_hash()


if __name__ == '__main__':
    unittest.main(verbosity=2)
