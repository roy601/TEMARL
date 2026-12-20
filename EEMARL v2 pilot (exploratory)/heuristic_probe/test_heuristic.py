"""Independent scoring examples, leakage checks, real simulator replay and artifact validation."""
import copy
import contextlib
import io
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
import torch
import run_heuristic as P
import adapter as AD
import bundles as B
import pilot as CT
from eemarl.envs.env import EEMARLEnv, action_costs
from eemarl.envs.rules import PRIMARY

P.DEV.configure('cpu', 1)


def fixed_encoder(labels):
    head = torch.nn.Linear(P.C.H_DIM, P.C.E.NT)
    with torch.no_grad():
        head.weight.zero_()
        head.bias.fill_(-20)
        head.bias[list(labels)] = 20
    return SimpleNamespace(head=head)


def tensors():
    return (torch.zeros(1, AD.LOCAL2_DIM), torch.ones(1, 2, P.C.H_DIM),
            torch.ones(1, 2), torch.tensor([[1., 0.]]))


class HeuristicTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg, _ = P.C.cells.config()
        root = CT.ensure_smoke_encoder('S3', 0)
        cls.encoder, cls.rec = P.EP.registry.load('allpos', P.EP.CL.pilot_fold('S3'), 0, 'cpu', out_root=root)
        cls.bundles = P.EP.CL.final_bundles(P.EP.CL.pilot_fold('S3'), 0, 1)[:3]

    def test_scores_match_environment_on_known_predictions(self):
        for aggregation in ('max', 'mean'):
            cfg = replace(self.cfg, aggregation=aggregation)
            env = EEMARLEnv(cfg, 64, PRIMARY)
            policy = P.PredictedResponseHeuristic(fixed_encoder([64, 78]), cfg)
            args = tensors()
            expected = np.array([cfg.efficacy * env.response_score((64, 78), a) for a in range(6)]) - action_costs(PRIMARY)
            np.testing.assert_allclose(policy(*args)[0].numpy(), expected, atol=1e-7)
            # Two streams in this zone share one response; its cost is charged ONCE.
            args[-1][:] = 1
            expected = 2 * np.array([cfg.efficacy * env.response_score((64, 78), a) for a in range(6)]) - action_costs(PRIMARY)
            np.testing.assert_allclose(policy(*args)[0].numpy(), expected, atol=1e-7)

    def test_empty_invalid_inactive_and_unsighted_fall_back(self):
        policy = P.PredictedResponseHeuristic(fixed_encoder([64]), self.cfg)
        for name in ('empty', 'nan', 'inf', 'mask', 'unsighted'):
            args = tensors()
            if name == 'empty': args[1].zero_()
            elif name == 'nan': args[1][:] = float('nan')
            elif name == 'inf': args[1][:] = float('inf')
            elif name == 'mask': args[2].zero_()
            else: args[3].zero_()
            scores = policy(*args)
            self.assertTrue(torch.isfinite(scores).all())
            self.assertEqual(scores.argmax(-1).item(), 0, name)
        policy = P.PredictedResponseHeuristic(fixed_encoder([]), self.cfg)
        self.assertEqual(policy(*tensors()).argmax(-1).item(), 0)

    def test_response_changes_with_predicted_technique(self):
        # Environment fixture: credential technique 64 vs high-environment technique 78.
        for technique, response in ((64, 3), (78, 2)):
            policy = P.PredictedResponseHeuristic(fixed_encoder([technique]), self.cfg)
            self.assertEqual(policy(*tensors()).argmax(-1).item(), response)

    def test_slot_and_batch_permutations_and_local_data(self):
        policy = P.PredictedResponseHeuristic(fixed_encoder([78]), self.cfg)
        args = tensors()
        expected = policy(*args)
        permuted = (args[0], args[1].flip(1), args[2].flip(1), args[3].flip(1))
        self.assertTrue(torch.equal(expected, policy(*permuted)))
        batched = tuple(x.repeat(3, *([1] * (x.ndim - 1))) for x in args)
        self.assertTrue(torch.equal(expected.repeat(3, 1), policy(*batched)))
        args[0].normal_()  # public local state may change; this myopic rule uses only h/mask/sighted.
        self.assertTrue(torch.equal(expected, policy(*args)))

    def test_future_and_hidden_data_cannot_change_pre_action_scores(self):
        b = self.bundles[0]
        altered = []
        for sp in b.specs:
            cmds = list(sp.commands)
            cmds[1:] = [(64,)] * (len(cmds) - 1)
            pos = sp.positions.copy()
            pos[1:] = (pos[1:] + 1) % P.C.E.N_POS
            goal = sp.goal_cmd.copy()
            goal[:] = ~goal
            altered.append(replace(sp, commands=tuple(cmds), positions=pos, goal_cmd=goal,
                                   target=(sp.target + 1) % P.C.E.N_POS, u=np.zeros_like(sp.u)))
        other = B.Bundle(tuple(altered), b.offsets, b.key)
        bank1 = P.C.M.HistoryBank(self.encoder, P.C.cells.data.W, 'cpu')
        bank2 = P.C.M.HistoryBank(self.encoder, P.C.cells.data.W, 'cpu')
        tables1 = [bank1.table(s) for s in b.specs]
        tables2 = [bank2.table(s) for s in other.specs]
        for x, y in zip(tables1, tables2):
            np.testing.assert_array_equal(x[:2], y[:2])  # history [0,t), despite different future
        ads = [AD.Adapter(self.cfg).reset(bundle, tables) for bundle, tables in ((b, tables1), (other, tables2))]
        policy = P.PredictedResponseHeuristic(self.encoder, self.cfg)
        # At t=1, positions, goal flags, next commands, target, uniforms and hidden burn differ.
        for ad in ads:
            ad.env.T = max(b.offsets) + 1
            for s in ad.env.streams:
                s.t = 1
                s.zone = 1
            ad._build()
        ads[1].env.streams[0].burned = True
        ads[1]._build()
        a, z = [P.EV.actor_tensors([ad], 'cpu') for ad in ads]
        for x, y in zip(a[:4], z[:4]):
            self.assertTrue(torch.equal(x, y))
        self.assertTrue(torch.equal(policy(*a[:4]), policy(*z[:4])))

    def test_real_replay_trace_budget_and_batch_invariance(self):
        policy = P.PredictedResponseHeuristic(self.encoder, self.cfg)
        def replay(batch):
            bank = P.C.M.HistoryBank(self.encoder, P.C.cells.data.W, 'cpu')
            return P.AR.diag_evaluate(policy, self.bundles, bank, self.cfg,
                                     device='cpu', setting=P.SETTING, batch=batch)
        rows, traces = replay(1)
        rows2, traces2 = replay(3)
        self.assertEqual(rows, rows2)
        self.assertEqual(traces, traces2)
        self.assertIsNone(P.SC.check_traces(traces, rows, self.bundles, self.cfg))
        for tr in traces:
            for tick in tr['ticks']:
                self.assertLessEqual(sum(a in P.AR.HIGH for a in tick[P.AR.TCOL['executed']]), 1)

    def test_run_resume_corruption_and_report_verification(self):
        policy = P.PredictedResponseHeuristic(self.encoder, self.cfg)
        rows, _ = P.AR.diag_evaluate(policy, self.bundles,
            P.C.M.HistoryBank(self.encoder, P.C.cells.data.W, 'cpu'), self.cfg, device='cpu', setting=P.SETTING)
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            root = Path(td)
            controls, result_root = {}, root / 'controls'
            for c in P.EP.CONDITIONS:
                for a in P.EP.ARMS:
                    path = P.EP.dest(result_root, c, a, 0)
                    sha = P.EP.CL.write_rows(path / ('rows_' + P.SETTING + '.json.gz'), rows)
                    rec = dict(identity_sha256=c+a, encoder_checkpoint_sha256=self.rec['checkpoint_sha256'],
                               hashes={'rows_' + P.SETTING: sha}, final={P.SETTING: P.EV.summarise(rows)})
                    P.C.paths.write_json(path / 'result.json', rec)
                    controls[c, a, 0] = P.C.paths.read_json(path / 'result.json')
            stack = P.EP.CL.run_stack('cpu')
            with patch.object(P.EP, 'RESULTS', result_root), patch.object(P, 'SEEDS', (0,)), \
                 patch.object(P.EP, 'fresh_encoder', return_value=(self.encoder, self.rec)) as enc, \
                 patch.object(P.EP.CL, 'final_bundles', return_value=self.bundles):
                P.run_one(0, root / 'probe', 'cpu', controls, stack)
                self.assertIsNone(P.validate(0, root / 'probe', controls, stack))
                before = enc.call_count
                P.run_one(0, root / 'probe', 'cpu', controls, stack)
                self.assertEqual(enc.call_count, before)  # verified skip, no encoder reload/evaluation
                data, text = P.build_report(root / 'probe', controls, stack)
                self.assertEqual(data['comparisons']['baseline/allpos_MAPPO']['heuristic_minus_control']['E1'], [0.])
                P.C.paths.write_json(root / 'probe' / 'summary.json', data)
                (root / 'probe' / 'SUMMARY.md').write_text(text, encoding='utf-8')
                with patch.object(P, 'inputs', return_value=(controls, stack)), contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(P.main(['run', '--device', 'cpu', '--root', str(root / 'probe')]), 0)
                    self.assertEqual(P.main(['verify', '--root', str(root / 'probe')]), 0)
                    (root / 'probe' / 'SUMMARY.md').write_text('edited', encoding='utf-8')
                    with self.assertRaisesRegex(RuntimeError, 'stale'):
                        P.main(['verify', '--root', str(root / 'probe')])
                f = root / 'probe' / 's0' / 'rows.json.gz'
                f.write_bytes(b'corrupt')
                self.assertIsNotNone(P.validate(0, root / 'probe', controls, stack))
                P.run_one(0, root / 'probe', 'cpu', controls, stack)
                self.assertIsNone(P.validate(0, root / 'probe', controls, stack))
                # A primary control changed on disk while this process kept its original snapshot.
                f = P.EP.dest(result_root, 'baseline', P.EP.ARMS[0], 0) / 'result.json'
                changed = copy.deepcopy(controls['baseline', P.EP.ARMS[0], 0])
                changed['identity_sha256'] = 'different'
                P.C.paths.write_json(f, changed)
                with self.assertRaisesRegex(RuntimeError, 'control changed'):
                    P.identity(0, controls)

    def test_stack_mismatch_stops_before_encoder_use(self):
        with patch.object(P.EP, 'checked', return_value={}), \
             patch.object(P.C.paths, 'read_json', return_value={'stack': {'device': 'another'}}), \
             patch.object(P.DEV, 'preflight'), patch.object(P.EP, 'fresh_encoder') as enc:
            with self.assertRaisesRegex(RuntimeError, 'same device/software'):
                P.inputs(True, 'cpu')
            enc.assert_not_called()

    def test_source_change_stops_before_resume(self):
        with patch.object(P.C.paths, 'sha_lf', return_value='changed'):
            with self.assertRaisesRegex(RuntimeError, 'changed'):
                P.source_guard()

    def test_wrong_encoder_is_refused_at_preflight(self):
        stack = P.EP.CL.run_stack('cpu')
        controls = {(c, a, s): {'encoder_checkpoint_sha256': 'expected'}
                    for c in P.EP.CONDITIONS for a in P.EP.ARMS for s in P.SEEDS}
        with patch.object(P.EP, 'checked', return_value=controls), \
             patch.object(P.C.paths, 'read_json', return_value={'stack': stack}), \
             patch.object(P.DEV, 'preflight'), patch.object(P.EP, 'encoder_stack'), \
             patch.object(P.EP, 'fresh_encoder', return_value=(None, {'checkpoint_sha256': 'wrong'})):
            with self.assertRaisesRegex(RuntimeError, 'encoder differs'):
                P.inputs(True, 'cpu')


if __name__ == '__main__':
    unittest.main(verbosity=2)
