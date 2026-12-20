"""Cross-fold isolation, new lifecycle, corruption and exact resume regression tests."""
import contextlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import run_transfer as P
import pilot as CT
P.DEV.configure('cpu',1)

class TransferTests(unittest.TestCase):
    def test_exact_40_unique_cells_balanced(self):
        jobs=P.plan();self.assertEqual(len(jobs),40);self.assertEqual(len(set(jobs)),40)
        for f in P.FOLDS:
            self.assertEqual(sum(x[0]==f for x in jobs),20)
            fold=P.CL.pilot_fold(f)
            self.assertFalse(fold['test_runs'])
            self.assertFalse(set(fold['train_runs']) & set(fold['val_runs']))

    def test_context_restores_even_on_error_and_changes_identity(self):
        old=(P.EP.FOLD,P.EP.ENCODER_HOME,P.G.GR.code_identity)
        with P.fold_context('S2'):
            a=P.G.GR.code_identity()
            with P.fold_context('S6'): self.assertNotEqual(a,P.G.GR.code_identity())
            self.assertEqual(a,P.G.GR.code_identity())
        try:
            with P.fold_context('S6'): raise ValueError('intentional')
        except ValueError: pass
        self.assertEqual(old,(P.EP.FOLD,P.EP.ENCODER_HOME,P.G.GR.code_identity))
        with self.assertRaises(ValueError):
            with P.fold_context('S3'): pass

    def test_new_roots_and_real_paths_match_reused_lifecycle(self):
        for f,c,a,s in P.plan():
            with P.fold_context(f):
                self.assertEqual(P.dest(Path('r'),f,c,a,s),P.G.dest(Path('r')/f,c,a,s))
        self.assertNotEqual(P.ENCODER_HOME,P.EP.ENCODER_HOME)

    def test_empty_verify_fails_not_false_pass(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises((OSError,RuntimeError)): P.report(Path(td),verify=True)

    def test_locks_reject_changed_source_encoder_or_stack(self):
        with tempfile.TemporaryDirectory() as td, patch.object(P,'manifest',return_value={'S2/s0':'one'}), patch.object(P,'encoder_stack_record',return_value={'stack':{'device':'cpu'}}):
            root=Path(td);P.lock(root,{'device':'cpu'},True)
            with self.assertRaises(RuntimeError): P.lock(root,{'device':'cuda'})
            with patch.object(P,'manifest',return_value={'S2/s0':'two'}):
                with self.assertRaises(RuntimeError): P.lock(root,{'device':'cpu'})

    def test_complete_fold_cells_and_corruption(self):
        # Real encoder and trainer; both folds and learners, both penalty conditions.
        for f in P.FOLDS:
            enc=CT.ensure_smoke_encoder(f,0)
            d=P.CL.design_of(dict(budget=400,hp=dict(P.CL.TINY_HP),select_repeats=1,final_repeats=1,enc_root=str(enc)))
            with tempfile.TemporaryDirectory() as td:
                root=Path(td)
                for c in P.CONDITIONS:
                    for a in P.ARMS:
                        r=P.run_cell(f,c,a,0,'cpu',root,d)
                        self.assertEqual(r['fold'],f)
                        self.assertEqual(r['goal_loss_source']['fold'],f)
                        self.assertEqual(P.status(f,c,a,0,root,d,P.CL.run_stack('cpu')),'complete')
                        self.assertEqual(r['training_goal_totals']['penalty'],P.G.GR.CONDITIONS[c]*r['training_goal_totals']['goal_losses'])
                        path=P.dest(root,f,c,a,0)/'actor.pt'
                        original=path.read_bytes();path.write_bytes(b'corrupt')
                        self.assertNotEqual(P.status(f,c,a,0,root,d,P.CL.run_stack('cpu')),'complete')
                        path.write_bytes(original)
                        path=P.dest(root,f,c,a,0)/'training_goal_ledger.json.gz'
                        path.write_bytes(b'corrupt')
                        self.assertNotEqual(P.status(f,c,a,0,root,d,P.CL.run_stack('cpu')),'complete')

    def test_actual_spawned_workers_use_matching_fold_and_resume(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            P.C.paths.write_json(root/'RUN_LOCK.json',{'source':P.source(),'stack':P.CL.run_stack('cpu')})
            jobs=[]
            for f in P.FOLDS:
                enc=CT.ensure_smoke_encoder(f,0)
                d=P.CL.design_of(dict(budget=400,hp=dict(P.CL.TINY_HP),select_repeats=1,final_repeats=1,enc_root=str(enc)))
                jobs.append((f,'goal_loss','allpos_MAPPO',0,'cpu',str(root),d))
            messages=[]
            for expected in ('done','skip'):
                tally=P.PL.run_jobs(jobs,'run_transfer:job',2,lambda k,m:messages.append((k,m)),status_every=30,extra_paths=[str(P.HERE)])
                self.assertEqual(tally['failed'],0,messages)
                self.assertEqual(tally[expected],2,messages)

    def test_encoder_manifest_rejects_missing_or_wrong_training_result(self):
        import hashlib
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); weight=root/'encoders_trained/variants/allpos/S2/s0/encoder.pt'
            weight.parent.mkdir(parents=True);weight.write_bytes(b'fixture')
            sha=hashlib.sha256(weight.read_bytes()).hexdigest()
            record=root/'encoders/allpos/S2/s0/encoder_record.json'
            P.C.paths.write_json(record,dict(checkpoint=str(weight),checkpoint_sha256=sha,
                update_cap=P.C.cells.R.ENCODER_BUDGET['allpos'],test_used=False,training_identity='fixture'))
            tr=weight.parent/'train_result.json'
            with patch.multiple(P,FOLDS=('S2',),SEEDS=(0,),ENCODER_HOME=root), patch.object(P.CL,'encoder_sha',return_value=sha), patch.object(P.C.paths,'execution_code_identity',return_value={'fixture':True}):
                with self.assertRaises(OSError):P.manifest()
                P.C.paths.write_json(tr,dict(checkpoint_sha256=sha,identity='fixture',execution_code={'fixture':True}))
                self.assertEqual(P.manifest()['S2/s0']['checkpoint'],sha)
                P.C.paths.write_json(tr,dict(checkpoint_sha256=sha,identity='wrong',execution_code={'fixture':True}))
                with self.assertRaises(RuntimeError):P.manifest()

    def test_report_verifier_rejects_stale_or_tampered_summary(self):
        records={}
        for f,c,a,s in P.plan():
            records[f,c,a,s]={'final':{P.G.SETTING:{m:{'value':s} for m in P.G.METRICS}},
                'training_goal_totals':dict(goal_losses=1,penalty=5,base_reward=10,shaped_reward=5)}
        with tempfile.TemporaryDirectory() as td, patch.object(P,'checked',return_value=records):
            root=Path(td);P.C.paths.write_json(root/'RUN_LOCK.json',{'fixture':True})
            with contextlib.redirect_stdout(__import__('io').StringIO()):
                P.report(root);P.report(root,verify=True)
            (root/'SUMMARY.md').write_text('modified',encoding='utf-8')
            with self.assertRaises(RuntimeError):P.report(root,verify=True)

    def test_report_preserves_fold_seed_pairing(self):
        records={}
        for f,c,a,s in P.plan():
            value=s+(10 if f=='S6' else 0)+(1 if c=='goal_loss' else 0)
            records[f,c,a,s]={'final':{P.G.SETTING:{m:{'value':value} for m in P.G.METRICS}},
                'training_goal_totals':dict(goal_losses=1,penalty=5,base_reward=10,shaped_reward=5)}
        data,text=P.render(records)
        self.assertEqual(len(data['methods']),8)
        for v in data['paired'].values():self.assertEqual(v['P1'],[1]*5)
        self.assertEqual(data['methods']['S6/control/allpos_MAPPO']['E1'],12)
        self.assertIn('not an untouched final test',text)

if __name__=='__main__':unittest.main()
