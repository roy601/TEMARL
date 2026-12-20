import contextlib,copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import torch
import run_selection as P
import pilot as CT
P.DEV.configure('cpu',1)

class SelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.enc=CT.ensure_smoke_encoder('S6',0)
        cls.d=P.CL.design_of(dict(budget=400,hp=dict(P.CL.TINY_HP),select_repeats=1,final_repeats=1,enc_root=str(cls.enc)))
    def test_ten_training_cells_no_twenty_separate_trainings(self):
        self.assertEqual(len(P.plan()),10);self.assertEqual(len(set(P.plan())),10)
    def test_floor_ties_and_excludes_untrained(self):
        def c(u,e,p):return {'update':u,'summary':{'E1':{'value':e},'P1':{'value':p}}}
        bank=[c(1,10,.2),c(2,9.49,.9),c(3,9.5,.5),c(4,9.5,.5)]
        a,b,f=P.choose(bank);self.assertEqual((a['update'],b['update'],f),(1,3,9.5))
        self.assertEqual(P.choose(list(reversed(bank)))[1]['update'],3)
        with self.assertRaises(ValueError):P.choose([c(0,100,1)])
        with self.assertRaises(ValueError):P.choose([c(1,10,.2),c(1,10,.2)])
    def test_bank_recording_does_not_change_ppo_or_rng(self):
        cfg,_=P.C.cells.config()
        encoder,_=P.EP.registry.load('allpos',P.CL.pilot_fold('S6'),0,'cpu',out_root=self.enc)
        for name in P.ARMS:
            args=(P.C.arms.get(name),encoder,cfg,P.CL.pilot_fold('S6'),0,400,'cpu',self.d['hp'])
            old=(P.ORIGINAL_T.Adapter,P.ORIGINAL_T.critic_dim)
            with P.G.GR.binding('goal_loss'):
                try:
                    P.ORIGINAL_T.Adapter,P.ORIGINAL_T.critic_dim=P.ST.Adapter,P.ST.critic_dim
                    original=P.ORIGINAL_T.train(*args,condition='schedule',select_repeats=1)
                    reference_rng=P.C.trainer._rng_state('cpu')
                    recorded=P.NEW_TRAIN(*args,condition='schedule',select_repeats=1)
                    recorded_rng=P.C.trainer._rng_state('cpu')
                finally:P.ORIGINAL_T.Adapter,P.ORIGINAL_T.critic_dim=old
            for part in ('actor','critic'):
                for k,t in original[part].state_dict().items():self.assertTrue(torch.equal(t,recorded[part].state_dict()[k]),(name,part,k))
            self.assertEqual(original['diagnostics'],recorded['diagnostics'])
            self.assertEqual(original['best_validation'],recorded['best_validation'])
            self.assertEqual(original['best_update'],recorded['best_update'])
            self.assertTrue(torch.equal(reference_rng['torch'],recorded_rng['torch']))
            self.assertEqual(reference_rng['python'],recorded_rng['python'])
            self.assertEqual(reference_rng['numpy'][0],recorded_rng['numpy'][0])
            P.np.testing.assert_array_equal(reference_rng['numpy'][1],recorded_rng['numpy'][1])
            self.assertEqual(reference_rng['numpy'][2:],recorded_rng['numpy'][2:])
    def test_relative_results_root_uses_invocation_directory(self):
        with patch.object(P,'preflight',return_value={}) as pre:
            self.assertEqual(P.main(['preflight','--root','relative_output','--device','cpu']),0)
            self.assertEqual(pre.call_args.args[0],(P.INVOCATION_DIR/'relative_output').resolve())
    def test_empty_verify_fails(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(OSError):P.report(Path(td),True)
    def test_actual_workers_results_corruption_and_reports(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);source=P.source();stack=P.CL.run_stack('cpu')
            P.C.paths.write_json(root/'RUN_LOCK.json',{'source':source,'stack':stack})
            jobs=[(a,0,'cpu',str(root),self.d) for a in P.ARMS];messages=[]
            for expected in ('done','skip'):
                tally=P.PL.run_jobs(jobs,'run_selection:job',2,lambda k,m:messages.append((k,m)),extra_paths=[str(P.HERE)],status_every=30)
                self.assertEqual(tally['failed'],0,messages);self.assertEqual(tally[expected],2,messages)
            for a in P.ARMS:
                self.assertEqual(P.status(a,0,root,self.d,stack),'complete')
                m=P.C.paths.read_json(P.dest(root,a,0)/'selection.json');f=P.dest(root,a,0)/m['candidates'][0]['path']
                blob=f.read_bytes();f.write_bytes(b'corrupt')
                self.assertNotEqual(P.status(a,0,root,self.d,stack),'complete');f.write_bytes(blob)
                f=P.dest(root,a,0)/'p1_actor.pt';blob=f.read_bytes();f.unlink()
                self.assertNotEqual(P.status(a,0,root,self.d,stack),'complete');f.write_bytes(blob)
                f=P.dest(root,a,0)/'p1_rows_primary_K1_dead0.json.gz';blob=f.read_bytes();f.write_bytes(b'corrupt')
                self.assertNotEqual(P.status(a,0,root,self.d,stack),'complete');f.write_bytes(blob)
            with patch.object(P,'SEEDS',(0,)),patch.object(P,'source',return_value=source),contextlib.redirect_stdout(__import__('io').StringIO()):
                P.report(root,d=self.d,check_lock=False);P.report(root,True,d=self.d,check_lock=False)
                (root/'SUMMARY.md').write_text('changed',encoding='utf-8')
                with self.assertRaises(RuntimeError):P.report(root,True,d=self.d,check_lock=False)
    def test_new_run_lock_rejects_encoder_or_stack_changes(self):
        with tempfile.TemporaryDirectory() as td,patch.object(P.PT,'encoder_stack_record',return_value={'stack':{'device':'cpu'}}),patch.object(P,'encoder_manifest',return_value={'0':'first'}):
            root=Path(td);P.lock(root,{'device':'cpu'},True)
            with self.assertRaises(RuntimeError):P.lock(root,{'device':'cuda'})
            with patch.object(P,'encoder_manifest',return_value={'0':'other'}):
                with self.assertRaises(RuntimeError):P.lock(root,{'device':'cpu'})
if __name__=='__main__':unittest.main()
