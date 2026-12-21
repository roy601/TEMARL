import contextlib,copy,io,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import torch
import run_diagnosis as Q
import pilot as CT
Q.DEV.configure('cpu',1)
class DiagnosisTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.enc=CT.ensure_smoke_encoder('S3',0)
  cls.d=Q.CL.design_of(dict(budget=400,hp=dict(Q.CL.TINY_HP),select_repeats=1,final_repeats=1,enc_root=str(cls.enc)))
 def test_exact_twenty_frozen_policies(self):
  self.assertEqual(len(Q.plan()),20);self.assertEqual(len(set(Q.plan())),20)
 def test_complete_replay_alignment_corruption_report_and_no_weight_updates(self):
  with tempfile.TemporaryDirectory() as td:
   parent=Path(td)/'parent';root=Path(td)/'diagnosis';stack=Q.CL.run_stack('cpu')
   for mode in ('self','peer'):
    Q.P.run_cell('S3',mode,'allpos_MAPPO',0,'cpu',parent,self.d)
    original=Q.P.dest(parent,'S3',mode,'allpos_MAPPO',0)/'actor.pt';weight=original.read_bytes()
    r=Q.run_cell(mode,'allpos_MAPPO',0,'cpu',root,parent,self.d,stack)
    self.assertEqual(original.read_bytes(),weight)
    self.assertTrue(Q.valid(mode,'allpos_MAPPO',0,root,parent,self.d,stack))
    self.assertEqual(r['analysis']['counts']['agent_decisions'],4*r['normal']['ticks'])
    p=Q.dest(root,mode,'allpos_MAPPO',0);f=p/'messages.json.gz';blob=f.read_bytes();f.write_bytes(b'corrupt')
    self.assertFalse(Q.valid(mode,'allpos_MAPPO',0,root,parent,self.d,stack));f.write_bytes(blob)
    traces=Q.CL.read_rows(p/'traces.json.gz');decisions=Q.CL.read_rows(p/'messages.json.gz');rows=Q.CL.read_rows(p/'rows.json.gz')
    bad=copy.deepcopy(decisions);bad[0].pop()
    cfg,_=Q.C.cells.config();bundles=Q.CL.final_bundles(Q.CL.pilot_fold('S3'),0,1)
    with self.assertRaises(RuntimeError):Q.analyze(rows,traces,bad,bundles,cfg)
   Q.C.paths.write_json(root/'RUN_LOCK.json',{'stack':stack})
   with patch.object(Q,'ARMS',('allpos_MAPPO',)),patch.object(Q,'SEEDS',(0,)),contextlib.redirect_stdout(io.StringIO()):
    out,text=Q.report(root,parent,self.d,False)
    self.assertEqual(len(out['cells']),2)
 def test_normal_actions_use_canonical_module_call(self):
  class Bank:
   def table(self,sp):return np.zeros((sp.horizon+1,Q.C.H_DIM),np.float32)
  bundles=Q.CL.final_bundles(Q.CL.pilot_fold('S3'),0,1)[:3];cfg,_=Q.C.cells.config()
  with Q.M.binding('S3','peer'):
   actor=Q.M.MessageActor()
   def mark(module,args,output):
    result=output.clone();result[:,0]+=100;return result
   handle=actor.register_forward_hook(mark)
   try:
    expected=Q.EP.EV.evaluate(actor,bundles,Bank(),cfg,device='cpu',setting=Q.G.SETTING)
    rows,traces,decisions=Q.rollout(actor,bundles,Bank(),cfg,'cpu')
   finally:handle.remove()
   self.assertEqual(rows,expected)
   self.assertTrue(all(d[Q.D['normal_action']]==0 for ds in decisions for d in ds))
 def test_mismatch_identifies_first_field_without_tolerance(self):
  self.assertEqual(Q.first_difference([{'a':1.0}],[{'a':1.0000000001}]),'rows[0].a: actual=1.0, expected=1.0000000001')
  self.assertIsNone(Q.first_difference([{'a':1}],[{'a':1}]))
 def test_recent_error_factor_is_passed_to_diagnostic_adapter(self):
  class Bank:
   def table(self,sp):return np.zeros((sp.horizon+1,Q.C.H_DIM),np.float32)
  bundles=Q.CL.final_bundles(Q.CL.pilot_fold('S3'),0,1)[:1];cfg,_=Q.C.cells.config()
  with Q.M.binding('S3','peer'):
   actor=Q.M.MessageActor();actor.reliability_ready.fill_(True);actor.reliability_scores.fill_(.8)
   original=Q.M.MessageDiagnostic;seen=[]
   class CheckRecent(original):
    def __init__(ad,*args,**kwargs):
     self.assertIsNotNone(kwargs.get('recent_fn'),'Missing RecentError changes actor input during replay')
     super().__init__(*args,**kwargs);seen.append(ad)
   with patch.object(Q.M,'MessageDiagnostic',CheckRecent):Q.rollout(actor,bundles,Bank(),cfg,'cpu')
   self.assertTrue(seen)
   self.assertTrue(all(ad.recent_fn is not None for ad in seen))
 def test_reliability_enabled_inputs_match_parent_trace_exactly(self):
  class Bank:
   def table(self,sp):
    table=np.ones((sp.horizon+1,Q.C.H_DIM),np.float32);table[0]=0;return table
  bundles=Q.CL.final_bundles(Q.CL.pilot_fold('S3'),0,1)[:3];cfg,_=Q.C.cells.config()
  with Q.M.binding('S3','peer'):
   actor=Q.M.MessageActor();actor.reliability_ready.fill_(True);actor.reliability_scores.fill_(.8);actor.reliability_prior.fill_(.2)
   expected,expected_traces=Q.AR.diag_evaluate(actor,bundles,Bank(),cfg,device='cpu',setting=Q.G.SETTING)
   actual,traces,_=Q.rollout(actor,bundles,Bank(),cfg,'cpu')
   self.assertEqual([tick[Q.TCOL['inputs_sha']] for t in traces for tick in t['ticks']],
                    [tick[Q.TCOL['inputs_sha']] for t in expected_traces for tick in t['ticks']])
   self.assertEqual(actual,expected);self.assertEqual(traces,expected_traces)
 def test_empty_results_cannot_report(self):
  with tempfile.TemporaryDirectory() as td:
   with self.assertRaises(OSError):Q.report(Path(td),Q.P.RESULTS)
 def test_zero_output_projection_gives_no_payload_effect_same_state(self):
  with Q.M.binding('S3','peer'):
   actor=Q.M.MessageActor();local=torch.randn(4,Q.M.WIDTH);h=torch.zeros(4,2,Q.C.H_DIM);mask=torch.ones(4,2);seen=torch.zeros(4,2)
   full=actor(local,h,mask,seen);z=local.clone();z[:,Q.M.L:]=0
   self.assertTrue(torch.equal(full,actor(z,h,mask,seen)))
   # Receiver bias belongs in both normal and zero-input logits.
   with torch.no_grad():actor.message_branch[-1].bias.fill_(.5)
   self.assertTrue(torch.equal(actor(local,h,mask,seen),actor(z,h,mask,seen)))
 def test_same_zone_two_goal_commands_one_agent_decision(self):
  from dataclasses import replace
  import bundles as B
  original=Q.CL.final_bundles(Q.CL.pilot_fold('S3'),0,1)[0]
  specs=tuple(replace(sp,commands=sp.commands[:1],positions=np.array([1]),target=1,goal_cmd=np.array([True]),u=np.full((Q.C.E.N_U,1),.999)) for sp in original.specs)
  bundle=B.Bundle(specs,(0,0),dict(original.key,offset_a=0,offset_b=0))
  class Bank:
   def table(self,sp):return np.zeros((sp.horizon+1,Q.C.H_DIM),np.float32)
  with Q.M.binding('S3','peer'):
   actor=Q.M.MessageActor();cfg,_=Q.C.cells.config()
   rows,traces,decisions=Q.rollout(actor,[bundle],Bank(),cfg,'cpu')
   analysis,goals=Q.analyze(rows,traces,decisions,[bundle],cfg)
  self.assertEqual(analysis['counts']['goal_commands'],2)
  self.assertEqual(analysis['counts']['goal_decisions'],1)
  self.assertEqual(len(goals),2)
 def test_wrong_stack_stops_before_replay(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);Q.C.paths.write_json(root/'RUN_LOCK.json',{'stack':{'device':'cuda'}})
   with patch.object(Q.CL,'run_stack',return_value={'device':'cpu'}),patch.object(Q.DEV,'preflight',return_value='fixture'):
    with self.assertRaisesRegex(RuntimeError,'original communication training'):
     Q.preflight(root/'out',root,'cpu')
if __name__=='__main__':unittest.main()
