"""Critic pilot regression tests. All outputs temporary; never a study run."""
import contextlib
import copy
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import torch
import run_critic as P
import adapter as AD
import actor as AC
import pilot as CT

P.DEV.configure('cpu', 1)
CI, EP, C = P.CI, P.EP, P.C


class CriticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.enc_root = CT.ensure_smoke_encoder('S3', 0)
        cls.encoder, cls.enc_rec = EP.registry.load('allpos', EP.CL.pilot_fold('S3'), 0, 'cpu', out_root=cls.enc_root)
        cls.design = P.CL.design_of(dict(budget=400, hp=dict(P.CL.TINY_HP), select_repeats=1,
                                        final_repeats=1, enc_root=str(cls.enc_root)))
        cls.cfg, _ = C.cells.config()
        cls.bundle = P.CL.final_bundles(P.CL.pilot_fold('S3'), 0, 1)[0]

    def test_new_critic_is_superset_of_old_local_input(self):
        ad = CI.LocalGlobalAdapter(self.cfg).reset(self.bundle)
        ad.granted[0], ad.denied[1] = 1., 1.
        ad._build()
        full = ad.critic_input(True)
        self.assertEqual(full.shape, (4, 468))
        old = AD.Adapter.critic_input(ad, True)
        np.testing.assert_array_equal(full[:, :CI.BASE_DIM], old)
        # Reconstruct the complete old IPPO critic observation from the new central critic.
        extra = full[:, CI.BASE_DIM:]
        local = np.concatenate([old[:, -AD.A:], extra[:, :AD.LOCAL2_DIM-AD.A]], 1)
        h = old[:, AD.GLOBAL2_DIM:AD.GLOBAL2_DIM + 2*C.H_DIM]
        rebuilt = np.concatenate([local, h, extra[:, -4:]], 1)
        np.testing.assert_array_equal(rebuilt, AD.Adapter.critic_input(ad, False))
        padded = CI.PaddedAdapter(self.cfg).reset(self.bundle)
        self.assertEqual(padded.critic_input(True).shape, full.shape)
        self.assertTrue((padded.critic_input(True)[:, CI.BASE_DIM:] == 0).all())

    def test_denial_and_grant_feedback_reach_only_the_new_critic_block(self):
        for field in ('denied', 'granted'):
            for cls, changes in ((CI.LocalGlobalAdapter, True), (CI.PaddedAdapter, False)):
                ad = cls(self.cfg).reset(self.bundle)
                before = ad.critic_input(True).copy()
                getattr(ad, field)[0] = 1.
                ad._build()
                after = ad.critic_input(True)
                np.testing.assert_array_equal(before[:, :CI.BASE_DIM], after[:, :CI.BASE_DIM])
                self.assertEqual(not np.array_equal(before, after), changes)

    def test_actor_observation_and_world_are_unchanged_tick_by_tick(self):
        envs = [cls(self.cfg).reset(self.bundle) for cls in (AD.Adapter, CI.LocalGlobalAdapter, CI.PaddedAdapter)]
        rng = np.random.default_rng(33)
        while not envs[0].done:
            for e in envs[1:]:
                for name in ('local', 'h', 'mask', 'sighted', 'recent', 'glob'):
                    np.testing.assert_array_equal(getattr(envs[0], name), getattr(e, name))
            acts = rng.integers(0, 6, 4)
            expected = envs[0].step(acts)
            for e in envs[1:]:
                self.assertEqual(e.step(acts), expected)
        self.assertEqual(envs[0].row(), envs[1].row())
        self.assertEqual(envs[0].row(), envs[2].row())

    def test_privileged_critic_fields_do_not_reach_actor_logits(self):
        ad = CI.LocalGlobalAdapter(self.cfg).reset(self.bundle)
        actor = AC.build_actor('gmu')
        actor.configure_reliability(self.encoder)
        actor.eval()
        before = P.EP.EV.actor_tensors([ad], 'cpu')
        critic_before = ad.critic_input(True).copy()
        ad.glob[:] = np.random.default_rng(9).normal(size=ad.glob.shape)
        after = P.EP.EV.actor_tensors([ad], 'cpu')
        self.assertFalse(np.array_equal(critic_before, ad.critic_input(True)))
        for x, y in zip(before, after):
            self.assertTrue(torch.equal(x, y))
        with torch.no_grad():
            self.assertTrue(torch.equal(actor(*before[:4], recent=before[4]), actor(*after[:4], recent=after[4])))

    def test_matching_initialisation_and_binding_restoration(self):
        original = (EP.T.Adapter, EP.T.critic_dim, EP.T.run_identity, EP.T.train)
        states = []
        for mode in P.MODES:
            torch.manual_seed(19)
            with CI.binding(mode):
                actor = EP.T.build_actor('gmu')
                critic = C.M.Critic(EP.T.critic_dim(True))
                states.append((copy.deepcopy(actor.state_dict()), copy.deepcopy(critic.state_dict()), torch.get_rng_state()))
        for x, y in zip(states[0][:2], states[1][:2]):
            for key in x:
                self.assertTrue(torch.equal(x[key], y[key]))
        self.assertTrue(torch.equal(states[0][2], states[1][2]))
        self.assertEqual(original, (EP.T.Adapter, EP.T.critic_dim, EP.T.run_identity, EP.T.train))
        with self.assertRaisesRegex(RuntimeError, 'fixture'):
            with CI.binding('local_global'):
                raise RuntimeError('fixture')
        self.assertEqual(original, (EP.T.Adapter, EP.T.critic_dim, EP.T.run_identity, EP.T.train))
        self.assertEqual(P.parameter_counts()[str(CI.FULL_DIM)], sum(p.numel() for p in C.M.Critic(CI.FULL_DIM).parameters()))

    def test_full_cells_resume_report_and_damage_checks(self):
        with tempfile.TemporaryDirectory() as td, contextlib.redirect_stdout(io.StringIO()):
            root = Path(td)
            rs = {}
            for mode in P.MODES:
                plain = P.run_cell(mode, 0, 'cpu', root/'plain', self.design)
                with self.assertRaises(EP.T.Interrupted):
                    P.run_cell(mode, 0, 'cpu', root/'cut', self.design, stop_after_update=1)
                resumed = P.run_cell(mode, 0, 'cpu', root/'cut', self.design)
                for k in ('actor_pt_sha256', 'final', 'exploration_hashes'):
                    self.assertEqual(plain[k], resumed[k], (mode, k))
                self.assertEqual(P.status(mode, 0, root/'plain', self.design, P.CL.run_stack('cpu'), True), 'complete')
                rs[mode] = plain
            self.assertEqual(rs['local_global']['untrained_validation'], rs['padded_control']['untrained_validation'])
            self.assertEqual(rs['local_global']['diagnostics_first']['proposed_count'], rs['padded_control']['diagnostics_first']['proposed_count'])
            self.assertNotEqual(rs['local_global']['identity_sha256'], rs['padded_control']['identity_sha256'])
            controls = {(P.CONDITION, a, 0): rs['padded_control'] for a in EP.ARMS}
            stack = P.CL.run_stack('cpu')
            with patch.object(P, 'SEEDS', (0,)):
                P.locks(root/'plain', stack, controls, True)
                data, text = P.make_report(root/'plain', controls, True, self.design)
                self.assertEqual(len(data['contrasts']['padded_control']['P1']), 1)
                P.C.paths.write_json(root/'plain'/'summary.json', data)
                (root/'plain'/'SUMMARY.md').write_text(text, encoding='utf-8')
                real_status = P.status
                def tiny_status(mode, seed, root, design=None, stack=None, require_actor=False):
                    return real_status(mode, seed, root, self.design, stack, require_actor)
                with patch.object(P, 'status', side_effect=tiny_status), patch.object(P, 'controls_checked', return_value=controls):
                    self.assertEqual(P.main(['verify', '--root', str(root/'plain'), '--require-actor']), 0)
                    (root/'plain'/'SUMMARY.md').write_text('edited', encoding='utf-8')
                    with self.assertRaisesRegex(RuntimeError, 'stale'):
                        P.main(['verify', '--root', str(root/'plain')])
                missing = P.dest(root/'plain', 'local_global', 0)/'actor.pt'
                missing.unlink()
                self.assertIn('actor.pt', P.status('local_global', 0, root/'plain', self.design, stack, True))
                with self.assertRaisesRegex(RuntimeError, 'Incomplete'):
                    P.checked(root/'plain', True, self.design)
                # Recover a lost actor by rerunning only the affected cell.
                P.run_cell('local_global', 0, 'cpu', root/'plain', self.design)
                self.assertEqual(P.status('local_global', 0, root/'plain', self.design, stack, True), 'complete')
                f=P.dest(root/'plain','local_global',0)/'training_diagnostics.json.gz'
                f.write_bytes(b'bad')
                self.assertIn('training_diagnostics',P.status('local_global',0,root/'plain',self.design,stack))

    def test_cross_condition_resume_refused(self):
        args = (C.arms.get(P.ARM), self.encoder, self.cfg, P.CL.pilot_fold('S3'), 0,
                400, 'cpu', self.design['hp'])
        with tempfile.TemporaryDirectory() as td:
            state = Path(td)/'state.pkl'
            with CI.binding('local_global'), self.assertRaises(EP.T.Interrupted):
                EP.T.train(*args, condition='schedule', resume_path=state, stop_after_update=1, select_repeats=1)
            with CI.binding('padded_control'), self.assertRaisesRegex(RuntimeError, 'another cell'):
                EP.T.train(*args, condition='schedule', resume_path=state, select_repeats=1)

    def test_spawned_worker_runs_skips_and_validates_cells(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            stack=P.CL.run_stack('cpu')
            P.locks(root,stack,{},True)
            jobs=[(m,0,'cpu',str(root),self.design) for m in P.MODES]
            for expected in ('done','skip'):
                messages=[]
                tally=P.PL.run_jobs(jobs,'run_critic:job',2,lambda k,m:messages.append((k,m)),extra_paths=[str(P.HERE)])
                self.assertEqual(tally[expected],2,messages)
                self.assertEqual(tally['failed'],0,messages)

    def test_empty_run_stack_protocol_controls_and_source_are_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            with patch.object(P,'controls_checked',return_value={}):
                with self.assertRaisesRegex(RuntimeError,'0 of 10'):
                    P.main(['verify','--root',str(root)])
            stack=P.CL.run_stack('cpu')
            P.locks(root,stack,{},True)
            for changed in ({'stack':dict(stack,torch_threads=99)}, {'source':{'changed':True}}, {'protocol':{}}):
                good=P.C.paths.read_json(root/'RUN_LOCK.json')
                bad=copy.deepcopy(good)
                bad.update(changed)
                P.C.paths.write_json(root/'RUN_LOCK.json',bad)
                with self.assertRaisesRegex(RuntimeError,'differ'):
                    P.locks(root,stack,{})
                P.C.paths.write_json(root/'RUN_LOCK.json',good)
            with patch.object(C.paths,'sha_lf',return_value='changed'):
                with self.assertRaisesRegex(RuntimeError,'changed'):
                    CI.code_identity()

    def test_preflight_rejects_wrong_stack_and_encoder(self):
        stack=P.CL.run_stack('cpu')
        controls={(c,a,0):{'encoder_checkpoint_sha256':'expected'}
                  for c in EP.CONDITIONS for a in EP.ARMS}
        with tempfile.TemporaryDirectory() as td, patch.object(P,'SEEDS',(0,)), \
                patch.object(P,'controls_checked',return_value=controls), \
                patch.object(P.DEV,'preflight'), patch.object(EP,'encoder_stack'), \
                patch.object(C.paths,'read_json',return_value={'stack':dict(stack,torch_threads=99)}), \
                patch.object(EP,'fresh_encoder') as enc:
            with self.assertRaisesRegex(RuntimeError,'differ'):
                P.preflight(Path(td),'cpu')
            enc.assert_not_called()
        with tempfile.TemporaryDirectory() as td, patch.object(P,'SEEDS',(0,)), \
                patch.object(P,'controls_checked',return_value=controls), \
                patch.object(P.DEV,'preflight'), patch.object(EP,'encoder_stack'), \
                patch.object(C.paths,'read_json',return_value={'stack':stack}), \
                patch.object(EP,'fresh_encoder',return_value=(None,{'checkpoint_sha256':'wrong'})):
            with self.assertRaisesRegex(RuntimeError,'Encoder .* differs'):
                P.preflight(Path(td),'cpu')


if __name__=='__main__':
    unittest.main(verbosity=2)
