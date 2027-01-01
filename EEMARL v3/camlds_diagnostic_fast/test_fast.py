import copy
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import torch
import runtime as F
from common import C, CFG, cell_dir
from train import train_cell, verify_cell
from rn_learning import checked_load
from test_smoke import fixture_encoder


def worker_check(dummy):
    return (F.INSTALLED and F.Bank.features is F.cached_features
            and isinstance(C.registry.T._batches, F.ResidentBatches)
            and torch.get_num_threads() == int(os.environ.get('PILOT_THREADS', '1'))
            and torch.are_deterministic_algorithms_enabled()
            and not torch.backends.cuda.matmul.allow_tf32 and not torch.backends.cudnn.allow_tf32)


def worker_verify(args):
    key, device, root, opts = args
    # Deliberately no setup call here, just like the production verify_job.
    return verify_cell(key, device, Path(root), opts, (None, None))['identity']


class FastTests(unittest.TestCase):
    def test_fresh_verification_worker_matches_saved_training_stack(self):
        C.setup(); device = os.environ.get('FAST_TEST_DEVICE', 'cpu')
        with tempfile.TemporaryDirectory(prefix='diag_verification_worker_') as temp:
            root = Path(temp)
            key = ('4', 10, 'no_history', 'independent_IPPO')
            opts = dict(updates=1, n_envs=1, rollout=4, evaluate_every=1, conditions=['primary'])
            train_cell(key, device, root, opts, (None, None))
            expected = C.read(cell_dir(key, root) / 'result.json')['identity']
            with ProcessPoolExecutor(max_workers=1, initializer=F.install) as pool:
                actual = pool.submit(worker_verify, (key, device, str(root), opts)).result()
            self.assertEqual(expected, actual)

    def setUp(self):
        C.setup()
        self.device = os.environ.get('FAST_TEST_DEVICE', 'cpu')
        if self.device == 'cuda' and not torch.cuda.is_available():
            self.fail('CUDA requested but unavailable')

    def test_feature_values_order_mutation_and_cache_reuse(self):
        model, _ = fixture_encoder('allpos')
        bank = F.Bank(model)
        histories = [{'run': [(0,), (1, 2), (3,)]}, {'run': [(0,), (1, 2), (3,), (2,)]},
                     {'second': [(3,), (0,)], 'first': [(1,), (2,)]}, {}]
        for logs in histories:
            h, q = F.ORIGINAL_FEATURES(bank, logs)
            hh, qq = F.cached_features(bank, logs)
            np.testing.assert_array_equal(h, hh); self.assertEqual(q, qq)
            hh[:] = 999
            hhh, qqq = F.cached_features(bank, logs)
            np.testing.assert_array_equal(h, hhh); self.assertEqual(q, qqq)
        self.assertGreaterEqual(bank._fast_hits, len(histories))
        logs = histories[0]; F.cached_features(bank, logs); logs['run'].append((9,))
        np.testing.assert_array_equal(F.ORIGINAL_FEATURES(bank, logs)[0], F.cached_features(bank, logs)[0])

    def test_batches_are_exact_including_nonmonotonic_duplicates(self):
        rng = np.random.default_rng(42)
        arrays = tuple(rng.normal(size=(20, width)).astype(np.float32) for width in (7, 3, 4))
        cache = F.ResidentBatches()
        for ix in (np.array([7, 2, 2, 19]), slice(1, 12), slice(0, 0)):
            expected = F.ORIGINAL_BATCHES(*arrays, ix, torch.device(self.device))
            actual = cache(*arrays, ix, torch.device(self.device))
            for a, b in zip(expected, actual):
                torch.testing.assert_close(a, b, rtol=0, atol=0)
        if self.device == 'cuda':
            self.assertGreater(cache.hits, 0)
            self.assertLessEqual(cache.bytes, cache.limit)
        small = F.ResidentBatches(limit=1)
        for a, b in zip(small(*arrays, np.array([1]), self.device), F.ORIGINAL_BATCHES(*arrays, np.array([1]), self.device)):
            torch.testing.assert_close(a, b, rtol=0, atol=0)
        self.assertEqual(small.bytes, 0)

    def test_encoder_updates_validation_and_best_weights_match_all_three_architectures(self):
        d = C.cells.data.fold_data(F.Q.fold('4', True))
        for arch in ('allpos', 'gru_allpos', 'lstm_allpos'):
            args = (arch, C.cells.data.W, 10, d['train'], d['val'], 4)
            with patch.object(C.registry.T, '_batches', F.ORIGINAL_BATCHES):
                before, a = C.registry.variants.train_variant(*args, device=torch.device(self.device))
            cache = F.ResidentBatches()
            with patch.object(C.registry.T, '_batches', cache):
                after, b = C.registry.variants.train_variant(*args, device=torch.device(self.device))
            C.assert_same(before.curve, after.curve, arch + ' encoder curve')
            self.assertEqual(before.best_update, after.best_update)
            for k, v in a.state_dict().items():
                torch.testing.assert_close(v, b.state_dict()[k], rtol=0, atol=0)

    def test_old_checkpoint_resumes_fast_with_exact_learning_and_full_replay(self):
        with tempfile.TemporaryDirectory(prefix='diag_fast_equivalence_') as temp:
            a, b = Path(temp) / 'baseline', Path(temp) / 'fast'
            opts = dict(updates=2, n_envs=1, rollout=4, evaluate_every=1, conditions=CFG['diagnostic_conditions'])
            for name in CFG['learners']:
                key = ('4', 10, 'allpos', name)
                fixture = fixture_encoder('allpos')
                with patch.object(F.Bank, 'features', F.ORIGINAL_FEATURES):
                    train_cell(key, self.device, a, opts, fixture)
                    train_cell(key, self.device, b, opts, fixture, stop_after=1)
                with patch.object(F.Bank, 'features', F.cached_features):
                    train_cell(key, self.device, b, opts, fixture)
                    ra = verify_cell(key, self.device, a, opts, fixture)
                    rb = verify_cell(key, self.device, b, opts, fixture)
                for k in ('curve', 'diagnostics', 'summaries', 'training_run_counts', 'identity'):
                    C.assert_same(ra[k], rb[k], name + ' ' + k)
                wa = checked_load(cell_dir(key, a) / 'final.pt')['net']
                wb = checked_load(cell_dir(key, b) / 'final.pt')['net']
                for part in ('actors', 'critics'):
                    for k, v in wa[part].items():
                        torch.testing.assert_close(v, wb[part][k], rtol=0, atol=0)

    def test_windows_workers_install_acceleration(self):
        with ProcessPoolExecutor(max_workers=2, initializer=F.install) as pool:
            self.assertTrue(all(pool.map(worker_check, range(2))))

    def test_feature_benchmark(self):
        model, _ = fixture_encoder('allpos'); bank = F.Bank(model)
        logs = {'a': [(0,), (1, 2), (3,)], 'b': [(4,), (2,), (8,)]}
        F.ORIGINAL_FEATURES(bank, logs); F.cached_features(bank, logs)
        n = 500
        start = time.perf_counter()
        for _ in range(n): F.ORIGINAL_FEATURES(bank, logs)
        baseline = time.perf_counter() - start
        start = time.perf_counter()
        for _ in range(n): F.cached_features(bank, logs)
        accelerated = time.perf_counter() - start
        print(f'FEATURE-ONLY repeated-state benchmark: {baseline:.4f}s -> {accelerated:.4f}s ({baseline / max(accelerated, 1e-9):.1f}x). Not total-run speedup.', flush=True)
