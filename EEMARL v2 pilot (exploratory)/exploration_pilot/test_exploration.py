import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import torch
import run_exploration as P
import exploration_train as T
from eemarl import device as DEV
import pilot as CT

DEV.configure('cpu', 1)


class ExplorationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = CT.ensure_smoke_encoder('S3', 0)
        cls.encoder, _ = P.registry.load('allpos', P.CL.pilot_fold('S3'), 0, 'cpu', out_root=root)
        cls.design = P.CL.design_of(dict(budget=400, hp=dict(P.CL.TINY_HP), select_repeats=1,
                                        final_repeats=1, enc_root=str(root)))
        cls.cfg, _ = P.C.cells.config()
        cls.fold = P.CL.pilot_fold('S3')

    def test_fresh_encoder_design_and_training_stage(self):
        self.assertEqual(P.production_design()['enc_root'], str(P.ENCODER_RECORDS))
        self.assertEqual(P.CL.pilot_fold('S3')['test_runs'], [])
        calls = []
        ready = set()
        def load(seed, device):
            if seed not in ready:
                raise FileNotFoundError('new encoder missing')
            return None, {'updates_completed': 512, 'best_update': 448}
        def adopt(arch, fold, seed, device, **kw):
            self.assertEqual(arch, 'allpos')
            self.assertEqual(fold['fold'], 'S3')
            self.assertEqual(fold['test_runs'], [])
            self.assertEqual(kw['out_root'], P.ENCODER_RECORDS)
            self.assertEqual(kw['train_root'], P.ENCODER_TRAINED)
            self.assertNotIn('max_updates', kw)  # use the original full protocol budget and patience
            ready.add(seed)
            calls.append(seed)
            return {'updates_completed': 512, 'best_update': 448}
        with tempfile.TemporaryDirectory() as td, patch.object(P, 'ENCODER_HOME', Path(td)/'encoder_home'), \
                patch.object(P, 'fresh_encoder', side_effect=load), \
                patch.object(P.registry, 'adopt', side_effect=adopt):
            P.train_encoders('cpu', Path(td)/'run')
            self.assertEqual(calls, list(P.SEEDS))
            P.train_encoders('cpu', Path(td)/'run')
            self.assertEqual(calls, list(P.SEEDS))
            self.assertEqual(P.C.paths.read_json(Path(td)/'encoder_home'/'STACK.json')['stack'], P.CL.run_stack('cpu'))

    def test_smoke_encoder_is_rejected_for_fresh_production(self):
        record = {'update_cap': 128, 'test_used': False}
        with patch.object(P.C.paths, 'read_json', return_value=record):
            with self.assertRaisesRegex(RuntimeError, 'full-protocol'):
                P.fresh_encoder(0, 'cpu')

    def test_schedule_known_values(self):
        self.assertEqual(T.entropy_coefficient('baseline', 0, 1000), .01)
        for n, value in ((0, .05), (250, .03), (500, .01), (1500, .01)):
            self.assertAlmostEqual(T.entropy_coefficient('schedule', n, 1000), value)
        with self.assertRaises(ValueError):
            T.entropy_coefficient('other', 0, 1000)
        self.assertEqual(len(P.plan()), 20)
        self.assertEqual(len(set(P.plan())), 20)

    def test_baseline_matches_original_training(self):
        from common import trainer
        original = P.CL.TR
        args = (P.C.arms.get('allpos_MAPPO'), self.encoder, self.cfg, self.fold, 0, 400, 'cpu', self.design['hp'])
        before = original.train(*args, select_repeats=1)
        after = T.train(*args, select_repeats=1, condition='baseline')
        for name in ('actor', 'critic'):
            for k, tensor in before[name].state_dict().items():
                self.assertTrue(torch.equal(tensor, after[name].state_dict()[k]), (name, k))
        for key in ('commands_achieved', 'best_update', 'best_validation', 'untrained_validation'):
            self.assertEqual(before[key], after[key])
        self.assertEqual(before['history_augmentation'], after['history_augmentation'])
        for x, y in zip(before['diagnostics'], after['diagnostics']):
            self.assertEqual(x['proposed_freq'], y['proposed_freq'])
            self.assertEqual(x['loss_pi'], y['loss_pi'])
            self.assertEqual(x['loss_v'], y['loss_v'])

    def test_four_cells_resume_and_validation(self):
        from eemarl import paths
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            records = {}
            for c in P.CONDITIONS:
                for arm in P.ARMS:
                    plain = P.run_cell(c, arm, 0, 'cpu', root/'plain', self.design)
                    with self.assertRaises(T.Interrupted):
                        P.run_cell(c, arm, 0, 'cpu', root/'cut', self.design, stop_after_update=1)
                    resumed = P.run_cell(c, arm, 0, 'cpu', root/'cut', self.design)
                    self.assertEqual(plain['actor_pt_sha256'], resumed['actor_pt_sha256'])
                    self.assertEqual(plain['final'], resumed['final'])
                    for name in plain['exploration_hashes']:
                        self.assertEqual(plain['exploration_hashes'][name], resumed['exploration_hashes'][name])
                    self.assertEqual(P.status(c, arm, 0, root/'plain', self.design, require_actor=True), 'complete')
                    records[c, arm] = plain
            self.assertNotEqual(records['baseline', P.ARMS[0]]['identity_sha256'], records['schedule', P.ARMS[0]]['identity_sha256'])
            self.assertNotEqual(records['baseline', P.ARMS[0]]['actor_pt_sha256'], records['schedule', P.ARMS[0]]['actor_pt_sha256'])
            # Recompute a real report and verify it, using the tiny development design in the validator.
            def valid_tiny(c, a, s, root, design=None, **kw):
                return real_status(c, a, s, root, self.design, **kw)
            real_status = P.status
            with patch.object(P, 'SEEDS', (0,)), patch.object(P, 'status', side_effect=valid_tiny):
                stack = P.CL.run_stack('cpu')
                paths.write_json(root/'plain'/'RUN_STACK.json', {'stack': stack})
                paths.write_json(root/'plain'/'PROTOCOL_LOCK.json', {'protocol': paths.read_json(P.PROTOCOL),
                    'protocol_sha': paths.sha_lf(P.PROTOCOL)})
                self.assertEqual(P.main(['report','--root',str(root/'plain')]),0)
                self.assertEqual(P.main(['verify','--root',str(root/'plain'),'--require-actor']),0)
                (root/'plain'/'SUMMARY.md').write_text('edited',encoding='utf-8')
                with self.assertRaisesRegex(RuntimeError,'stale'):
                    P.main(['verify','--root',str(root/'plain')])
            # Diagnostics tampering and missing actors are detected.
            f=P.dest(root/'plain','schedule',P.ARMS[0],0)/'training_diagnostics.json.gz'
            f.write_bytes(b'bad')
            self.assertIn('changed',P.status('schedule',P.ARMS[0],0,root/'plain',self.design))
            actor=P.dest(root/'plain','baseline',P.ARMS[0],0)/'actor.pt'
            actor.unlink()
            self.assertIn('actor.pt',P.status('baseline',P.ARMS[0],0,root/'plain',self.design,require_actor=True))

    def test_spawned_worker_entry_and_skip(self):
        with tempfile.TemporaryDirectory() as td:
            P.locks(td, 'cpu', write=True)
            jobs = [(c, arm, 0, 'cpu', td, self.design) for c, arm in
                    (('baseline', 'allpos_MAPPO'), ('schedule', 'allpos_IPPO'))]
            for expected in ('done', 'skip'):
                messages = []
                tally = P.PL.run_jobs(jobs, 'run_exploration:job', 2,
                    lambda k, m: messages.append((k, m)), extra_paths=[str(P.HERE)])
                self.assertEqual(tally[expected], 2, messages)
                self.assertEqual(tally['failed'], 0, messages)

    def test_resume_from_other_condition_is_refused(self):
        args = (P.C.arms.get('allpos_MAPPO'), self.encoder, self.cfg, self.fold, 0, 400, 'cpu', self.design['hp'])
        with tempfile.TemporaryDirectory() as td:
            state = Path(td)/'state.pkl'
            with self.assertRaises(T.Interrupted):
                T.train(*args, resume_path=state, stop_after_update=1, select_repeats=1, condition='baseline')
            with self.assertRaisesRegex(RuntimeError, 'another cell'):
                T.train(*args, resume_path=state, select_repeats=1, condition='schedule')

    def test_lock_refuses_stack_or_protocol_change(self):
        with tempfile.TemporaryDirectory() as td:
            P.locks(td,'cpu',write=True)
            f=Path(td)/'RUN_STACK.json'
            value=P.C.paths.read_json(f)
            value['stack']['torch_threads']=99
            P.C.paths.write_json(f,value)
            with self.assertRaisesRegex(RuntimeError,'differs'):
                P.locks(td,'cpu')
            f.unlink()
            f = Path(td)/'PROTOCOL_LOCK.json'
            value = P.C.paths.read_json(f)
            value['protocol']['schedule'] = 'changed'
            P.C.paths.write_json(f,value)
            with self.assertRaisesRegex(RuntimeError,'differs'):
                P.locks(td,'cpu')

    def test_source_change_is_refused(self):
        with patch.object(T.paths,'sha_lf',return_value='changed'):
            with self.assertRaisesRegex(RuntimeError,'changed'):
                T.exploration_identity()


if __name__=='__main__':
    unittest.main(verbosity=2)
