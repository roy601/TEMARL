"""Goal-loss event semantics, reward isolation, numerical equivalence and real cell lifecycle tests."""
import contextlib
import copy
import io
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
import numpy as np
import torch
import run_goal_loss as P
import adapter as AD
import bundles as B
import pilot as CT

GR,EP,C=P.GR,P.EP,P.C
P.DEV.configure('cpu',1)


def spec(name,n=2,goals=None,target=1,p1=True,engage=.5,burn=.999):
    u=np.full((C.E.N_U,n),.999)
    u[C.E.U_ENGAGE]=engage
    u[C.E.U_BURN]=burn
    return C.E.EpisodeSpec(run_id=name,scenario='hand',commands=tuple((78,) for _ in range(n)),u=u,
        entry=target,target=target,goal_mask=np.zeros(C.E.NT,bool),positions=np.full(n,target,np.int64),
        goal_cmd=np.asarray(goals if goals is not None else [True]*n,bool),p1=p1)


def bundle(*specs):
    return B.Bundle(tuple(specs),tuple(0 for _ in specs),{'hand':[s.run_id for s in specs]})


class GoalLossTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg,_=C.cells.config()
        cls.enc_root=CT.ensure_smoke_encoder('S3',0)
        cls.encoder,cls.rec=EP.registry.load('allpos',P.CL.pilot_fold('S3'),0,'cpu',out_root=cls.enc_root)
        cls.design=P.CL.design_of(dict(budget=400,hp=dict(P.CL.TINY_HP),select_repeats=1,final_repeats=1,enc_root=str(cls.enc_root)))

    def test_once_per_stream_while_other_stream_continues_and_reset(self):
        b=bundle(spec('a',goals=[True,False]),spec('b',n=3,goals=[False,False,True],target=2))
        with GR.binding('goal_loss'):
            shaped=GR.GoalLossAdapter(self.cfg).reset(b)
            original=AD.Adapter(self.cfg).reset(b)
            deductions=[]
            while not shaped.done:
                rb,db,ib,nb=original.step(np.zeros(4,np.int64))
                rs,ds,is_,ns=shaped.step(np.zeros(4,np.int64))
                deductions.append(rb-rs)
                self.assertEqual((db,ib,nb),(ds,is_,ns))
                for field in ('local','h','mask','sighted','recent','glob'):
                    np.testing.assert_array_equal(getattr(original,field),getattr(shaped,field))
            self.assertEqual(deductions,[5.,0.,5.])
            self.assertEqual(shaped.lifetime_events,2)
            self.assertEqual(shaped.row(),original.row())
            self.assertIsNone(GR.validate_ledger([shaped.ledger()],'goal_loss',expected_ticks=3))
            shaped.reset(b)
            shaped.step(np.zeros(4,np.int64))
            self.assertEqual(shaped.lifetime_events,3)  # a new bundle can lose the same slot again
            self.assertEqual(shaped.lifetime_penalty,15.)

    def test_simultaneous_losses_and_ineligible_stream(self):
        with GR.binding('goal_loss'):
            for eligible,expected in ((True,10.),(False,5.)):
                b=bundle(spec('a',n=1),spec('b',n=1,target=2,p1=eligible))
                a=GR.GoalLossAdapter(self.cfg).reset(b)
                ref=AD.Adapter(self.cfg).reset(b)
                rb,*_=ref.step(np.zeros(4,np.int64))
                r,*_=a.step(np.zeros(4,np.int64))
                self.assertAlmostEqual(rb-r,expected)
                self.assertEqual(a.lifetime_penalty,expected)

    def test_no_penalty_for_horizon_exposure_or_engaged_goal(self):
        cases=[(spec('horizon',n=1,goals=[False]),np.zeros(4,np.int64)),
               (spec('exposure',n=1,goals=[False],engage=.01,burn=0.),np.zeros(4,np.int64)),
               (spec('protected',n=1),np.array([2,0,0,0]))]
        with GR.binding('goal_loss'):
            for sp,acts in cases:
                a=GR.GoalLossAdapter(self.cfg).reset(bundle(sp))
                ref=AD.Adapter(self.cfg).reset(bundle(sp))
                self.assertEqual(a.step(acts),ref.step(acts))
                self.assertEqual(a.lifetime_events,0)
                self.assertEqual(a.lifetime_penalty,0.)

    def test_evaluation_does_not_use_training_penalty_adapter(self):
        bundles=P.CL.final_bundles(P.CL.pilot_fold('S3'),0,1)[:3]
        policy=lambda ad: np.zeros(4,np.int64)
        expected=EP.EV.evaluate(None,bundles,None,self.cfg,device='cpu',policy=policy,setting=P.SETTING)
        with GR.binding('goal_loss'):
            self.assertIs(EP.EV.Adapter,AD.Adapter)
            actual=EP.EV.evaluate(None,bundles,None,self.cfg,device='cpu',policy=policy,setting=P.SETTING)
            traced,traces=EP.AR.diag_evaluate(None,bundles,None,self.cfg,device='cpu',policy=policy,setting=P.SETTING)
        self.assertEqual(actual,expected)
        self.assertEqual(traced,expected)
        import stage0_cell as SC
        self.assertIsNone(SC.check_traces(traces,traced,bundles,self.cfg))

    def test_zero_penalty_matches_old_trainers_numerically(self):
        for arm in P.ARMS:
            args=(C.arms.get(arm),self.encoder,self.cfg,P.CL.pilot_fold('S3'),0,400,'cpu',self.design['hp'])
            ctx=P.CI.binding('local_global') if arm=='allpos_MAPPO' else contextlib.nullcontext()
            with ctx:
                original=EP.T.train(*args,condition='schedule',select_repeats=1)
            with GR.binding('control'):
                zero=EP.T.train(*args,condition='schedule',select_repeats=1)
            for name in ('actor','critic'):
                for k,tensor in original[name].state_dict().items():
                    self.assertTrue(torch.equal(tensor,zero[name].state_dict()[k]),(arm,name,k))
            self.assertEqual(original['diagnostics'],zero['diagnostics'])
            self.assertEqual(original['best_validation'],zero['best_validation'])
            self.assertEqual(original['best_update'],zero['best_update'])
            self.assertEqual(sum(r['penalty'] for r in zero['goal_loss_ledger']),0.)

    def test_complete_cells_resume_ledgers_report_and_recovery(self):
        with tempfile.TemporaryDirectory() as td,contextlib.redirect_stdout(io.StringIO()):
            root=Path(td)
            records={}
            for c in P.CONDITIONS:
                for arm in P.ARMS:
                    plain=P.run_cell(c,arm,0,'cpu',root/'plain',self.design)
                    with self.assertRaises(EP.T.Interrupted):
                        P.run_cell(c,arm,0,'cpu',root/'cut',self.design,stop_after_update=1)
                    resumed=P.run_cell(c,arm,0,'cpu',root/'cut',self.design)
                    for k in ('actor_pt_sha256','final','exploration_hashes','goal_ledger_sha256','training_goal_totals'):
                        self.assertEqual(plain[k],resumed[k],(c,arm,k))
                    self.assertEqual(P.status(c,arm,0,root/'plain',self.design,P.CL.run_stack('cpu'),True),'complete')
                    self.assertEqual(plain['training_goal_totals']['penalty'],GR.CONDITIONS[c]*plain['training_goal_totals']['goal_losses'])
                    records[c,arm]=plain
            stack=P.CL.run_stack('cpu')
            with patch.object(P,'SEEDS',(0,)):
                P.locks(root/'plain',stack,{},True)
                data,text=P.make_report(root/'plain',{},True,self.design)
                self.assertEqual(len(data['paired']['allpos_MAPPO']['P1']),1)
                P.C.paths.write_json(root/'plain'/'summary.json',data)
                (root/'plain'/'SUMMARY.md').write_text(text,encoding='utf-8')
                real_status=P.status
                def tiny_status(c,a,s,root,design=None,stack=None,require_actor=False):
                    return real_status(c,a,s,root,self.design,stack,require_actor)
                with patch.object(P,'status',side_effect=tiny_status),patch.object(P,'controls_checked',return_value={}):
                    self.assertEqual(P.main(['verify','--root',str(root/'plain'),'--require-actor']),0)
                    (root/'plain'/'SUMMARY.md').write_text('edited',encoding='utf-8')
                    with self.assertRaisesRegex(RuntimeError,'stale'):
                        P.main(['verify','--root',str(root/'plain')])
                f=P.dest(root/'plain','goal_loss',P.ARMS[0],0)/'training_goal_ledger.json.gz'
                f.write_bytes(b'bad')
                self.assertIn('ledger',P.status('goal_loss',P.ARMS[0],0,root/'plain',self.design,stack,True))
                with self.assertRaisesRegex(RuntimeError,'Incomplete'):
                    P.checked(root/'plain',True,self.design)
                P.run_cell('goal_loss',P.ARMS[0],0,'cpu',root/'plain',self.design)
                self.assertEqual(P.status('goal_loss',P.ARMS[0],0,root/'plain',self.design,stack,True),'complete')
                actor=P.dest(root/'plain','control',P.ARMS[0],0)/'actor.pt'
                actor.unlink()
                self.assertIn('actor.pt',P.status('control',P.ARMS[0],0,root/'plain',self.design,stack,True))

    def test_resume_cross_reward_refused_and_binding_restored(self):
        old=(EP.T.Adapter,EP.T.critic_dim,EP.T.run_identity,EP.T.train)
        args=(C.arms.get(P.ARMS[0]),self.encoder,self.cfg,P.CL.pilot_fold('S3'),0,400,'cpu',self.design['hp'])
        with tempfile.TemporaryDirectory() as td:
            state=Path(td)/'state.pkl'
            with GR.binding('control'),self.assertRaises(EP.T.Interrupted):
                EP.T.train(*args,condition='schedule',resume_path=state,stop_after_update=1,select_repeats=1)
            with GR.binding('goal_loss'),self.assertRaisesRegex(RuntimeError,'another'):
                EP.T.train(*args,condition='schedule',resume_path=state,select_repeats=1)
        self.assertEqual(old,(EP.T.Adapter,EP.T.critic_dim,EP.T.run_identity,EP.T.train))
        self.assertIsNone(GR._CONTEXT)

    def test_persistent_spawned_worker_runs_and_skips_both_rewards(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            P.locks(root,P.CL.run_stack('cpu'),{},True)
            jobs=[(c,a,0,'cpu',str(root),self.design) for c,a in (('control',P.ARMS[0]),('goal_loss',P.ARMS[1]))]
            for expected in ('done','skip'):
                messages=[]
                tally=P.PL.run_jobs(jobs,'run_goal_loss:job',1,lambda k,m:messages.append((k,m)),extra_paths=[str(P.HERE)])
                self.assertEqual(tally[expected],2,messages)
                self.assertEqual(tally['failed'],0,messages)

    def test_empty_wrong_stack_encoder_and_source_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            with patch.object(P,'controls_checked',return_value={}):
                with self.assertRaisesRegex(RuntimeError,'0 complete'):
                    P.main(['verify','--root',str(root)])
            stack=P.CL.run_stack('cpu')
            P.locks(root,stack,{},True)
            f=root/'RUN_LOCK.json'
            good=C.paths.read_json(f)
            bad=copy.deepcopy(good)
            bad['stack']['torch_threads']=99
            C.paths.write_json(f,bad)
            with self.assertRaisesRegex(RuntimeError,'differs'):
                P.locks(root,stack,{})
            with patch.object(C.paths,'sha_lf',return_value='changed'):
                with self.assertRaisesRegex(RuntimeError,'changed'):
                    GR.code_identity()
        with tempfile.TemporaryDirectory() as td,patch.object(P,'controls_checked',return_value={}), \
                patch.object(C.paths,'read_json',return_value={'stack':{'different':True}}),patch.object(P.DEV,'preflight'), \
                patch.object(EP,'fresh_encoder') as enc:
            with self.assertRaisesRegex(RuntimeError,'same PC 2'):
                P.preflight(Path(td),'cpu')
            enc.assert_not_called()
        controls={(c,a,0):{'encoder_checkpoint_sha256':'expected'} for c in EP.CONDITIONS for a in P.ARMS}
        with tempfile.TemporaryDirectory() as td,patch.object(P,'SEEDS',(0,)), \
                patch.object(P,'controls_checked',return_value=controls), \
                patch.object(C.paths,'read_json',return_value={'stack':P.CL.run_stack('cpu')}), \
                patch.object(P.DEV,'preflight'),patch.object(EP,'encoder_stack'), \
                patch.object(EP,'fresh_encoder',return_value=(None,{'checkpoint_sha256':'wrong'})):
            with self.assertRaisesRegex(RuntimeError,'Encoder .* differs'):
                P.preflight(Path(td),'cpu')

    def test_ledger_detects_wrong_penalty_counts_and_reward(self):
        valid=[dict(ticks=3,goal_losses=2,**{'lambda':5.},penalty=10.,base_reward=4.,shaped_reward=-6.,ppo_reward=-6.)]
        self.assertIsNone(GR.validate_ledger(valid,'goal_loss',3,1))
        for k,v in (('penalty',5.),('shaped_reward',-1.),('goal_losses',-1),('ticks',0)):
            bad=copy.deepcopy(valid)
            bad[0][k]=v
            self.assertIsNotNone(GR.validate_ledger(bad,'goal_loss',3,1))
        self.assertIsNone(GR.validate_ppo_reward(valid,[{'team_reward_sum_by_proposal':[-24.,0,0,0,0,0]}]))
        self.assertIsNotNone(GR.validate_ppo_reward(valid,[{'team_reward_sum_by_proposal':[0.,0,0,0,0,0]}]))


if __name__=='__main__':
    unittest.main(verbosity=2)
