"""Tiny temporary all-eight-combination execution; no study outputs or protocol encoders."""
import copy
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from concurrent.futures import ProcessPoolExecutor
import torch
from common import C, ARCHS, CFG, fold, cell_dir, bundles, RuleBank, identity
from train import train_cell, verify_cell
from rn_learning import checked_load


def worker_fixture(seed):
    from evaluation import evaluate
    C.setup()
    return evaluate(None, RuleBank(), bundles('4', seed, repeats=1), rule='fixed_4')[0]['trace_sha256']


def fixture_encoder(arch):
    if arch == 'no_history':
        return None, None
    torch.manual_seed(123)
    model = C.registry.variants.build_variant(arch, C.cells.data.W)
    model.reliability_scores = torch.full((5,), .5)
    model.reliability_prior = .5
    model.eval().requires_grad_(False)
    return model, dict(checkpoint_sha256='SMOKE:' + arch, source='SMOKE fixture; never a study encoder')


class PipelineSmoke(unittest.TestCase):
    def test_windows_worker_imports_and_matched_rule_replay(self):
        expected = [worker_fixture(s) for s in (10, 11)]
        with ProcessPoolExecutor(max_workers=2) as pool:
            actual = list(pool.map(worker_fixture, (10, 11)))
        self.assertEqual(expected, actual)

    def test_three_encoder_registry_fit_load_hash_and_no_test_windows(self):
        C.setup(); device = os.environ.get('DIAGNOSTIC_TEST_DEVICE', 'cpu')
        C.paths.RESULTS.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='diag_encoder_smoke_', dir=C.paths.RESULTS) as temp:
            root = Path(temp)
            for arch in ARCHS:
                if arch == 'no_history':
                    continue
                rec = C.registry.adopt(arch, fold('4', True), 10, device, train_missing=True,
                    out_root=root / 'records', train_root=root / 'trained', max_updates=2)
                model, loaded = C.registry.load(arch, fold('4', True), 10, 'cpu', out_root=root / 'records')
                self.assertEqual(rec['checkpoint_sha256'], loaded['checkpoint_sha256'])
                self.assertFalse(rec['test_used'])
                self.assertIn('SMOKE', rec['source'])
                self.assertTrue(all(not p.requires_grad for p in model.parameters()))

    def test_all_eight_train_save_and_exact_replay_on_selected_device(self):
        C.setup(); device = os.environ.get('DIAGNOSTIC_TEST_DEVICE', 'cpu')
        with tempfile.TemporaryDirectory(prefix='camlds_diag_smoke_') as temp:
            root = Path(temp)
            opts = dict(updates=2, n_envs=1, rollout=4, evaluate_every=1, conditions=CFG['diagnostic_conditions'])
            for arch in ARCHS:
                fixture = fixture_encoder(arch)
                for learner in CFG['learners']:
                    key = ('4', 10, arch, learner)
                    train_cell(key, device, root=root, opts=opts, supplied=fixture)
                    verify_cell(key, device, root=root, opts=opts, supplied=fixture)
                    p = cell_dir(key, root) / 'selected_primary.json.gz'
                    original = p.read_bytes(); p.write_bytes(original + b'bad')
                    with self.assertRaises(RuntimeError):
                        verify_cell(key, device, root, opts, fixture, rerun=False)
                    p.write_bytes(original)
            # Render the actual eight smoke cells and reject changed weights after replay proof.
            # Temporary report scope only; production configuration is never written or changed.
            import run_diagnostic as runner
            keys = [('4', 10, arch, learner) for arch in ARCHS for learner in CFG['learners']]
            frozen_identity = identity()
            with patch.object(runner, 'OUT', root), patch.object(runner, 'plan', lambda: keys), \
                 patch.object(runner, 'identity', lambda: frozen_identity), \
                 patch.object(runner, 'cell_dir', lambda key: cell_dir(key, root)), \
                 patch.dict(CFG, scenarios=['4'], seeds=[10]):
                runner.rules_job(('4', 10), device)
                runner.rules_job(('4', 10), device, rerun=True)
                C.write(root / 'VERIFY.json', dict(identity=frozen_identity, passed=True,
                    full_replay=True, cells=len(keys), hashes=runner.artifact_hashes()))
                runner.report()
                self.assertIn('NA', (root / 'SUMMARY.md').read_text())
                self.assertEqual(len(C.read(root / 'summary.json')['cells']), 8)
                model_path = cell_dir(keys[-1], root) / 'final.pt'
                model_path.write_bytes(model_path.read_bytes() + b'corruption')
                with self.assertRaises(RuntimeError):
                    runner.report()

    def test_interruption_resume_equals_uninterrupted(self):
        C.setup(); device = os.environ.get('DIAGNOSTIC_TEST_DEVICE', 'cpu')
        with tempfile.TemporaryDirectory(prefix='camlds_diag_resume_') as temp:
            a, b = Path(temp) / 'a', Path(temp) / 'b'
            opts = dict(updates=2, n_envs=1, rollout=4, evaluate_every=1, conditions=['primary'])
            for name in CFG['learners']:
                key = ('4', 10, 'no_history', name)
                train_cell(key, device, a, opts, (None, None))
                train_cell(key, device, b, opts, (None, None), stop_after=1)
                train_cell(key, device, b, opts, (None, None))
                ra = verify_cell(key, device, a, opts, (None, None))
                rb = verify_cell(key, device, b, opts, (None, None))
                for field in ('curve', 'summaries', 'diagnostics', 'training_run_counts'):
                    C.assert_same(ra[field], rb[field], 'resume ' + field)
                wa = checked_load(cell_dir(key, a) / 'final.pt')['net']
                wb = checked_load(cell_dir(key, b) / 'final.pt')['net']
                for kind in ('actors', 'critics'):
                    for k, v in wa[kind].items():
                        torch.testing.assert_close(v, wb[kind][k], rtol=0, atol=0)
