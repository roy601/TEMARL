import copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import torch
import run_communication as P
M=P.M
import pilot as CT
P.DEV.configure('cpu',1)
class CommunicationTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.cfg,_=P.C.cells.config();cls.bundle=P.CL.final_bundles(P.CL.pilot_fold('S2'),0,1)[0]
 def test_exact_balanced_forty_cells(self):
  self.assertEqual(len(P.plan()),40);self.assertEqual(len(set(P.plan())),40)
 def test_delayed_messages_reset_no_echo_and_critic_isolation(self):
  for mode in P.MODES:
   with M.binding('S2',mode):
    ad=M.MessageEvaluation(self.cfg).reset(self.bundle);self.assertTrue(np.all(ad.local[:,M.L:]==0))
    before=ad.local[:,:M.L].copy();ad.step(np.zeros(4,np.int64))
    payload=ad.local[:,M.L:].reshape(4,4,M.L)
    for i in range(4):
     for j in range(4):np.testing.assert_array_equal(payload[i,j],np.zeros(M.L) if i==j else before[j if mode=='peer' else i])
    for centralised in (True,False):
     original=ad.critic_input(centralised).copy();ad.local[:,M.L:]+=100
     np.testing.assert_array_equal(ad.critic_input(centralised),original)
     ad.local[:,M.L:]-=100
    ad.reset(self.bundle);self.assertTrue(np.all(ad.local[:,M.L:]==0))
 def test_skipped_idle_ticks_clear_stale_messages(self):
  from dataclasses import replace
  import bundles as B
  sp=self.bundle.specs[0]
  short=replace(sp,commands=sp.commands[:1],positions=sp.positions[:1],goal_cmd=sp.goal_cmd[:1],u=sp.u[:,:1])
  bundle=B.Bundle((short,self.bundle.specs[1]),(0,5),{})
  with M.binding('S2','peer'):
   ad=M.MessageEvaluation(self.cfg).reset(bundle);ad.step(np.zeros(4,np.int64))
   self.assertEqual(ad.env.T,5);self.assertTrue(np.all(ad.local[:,M.L:]==0))
 def test_actor_initial_equivalence_capacity_and_two_step_gradient(self):
  local=torch.randn(4,M.WIDTH);h=torch.zeros(4,2,P.C.H_DIM);mask=torch.ones(4,2);sighted=torch.zeros(4,2)
  torch.manual_seed(7);base=M.ACT.TwoStreamGatedActor(True)
  torch.manual_seed(7);actor=M.MessageActor()
  self.assertTrue(torch.equal(base(local[:,:M.L],h,mask,sighted),actor(local,h,mask,sighted)))
  with M.binding('S2','self'):
   torch.manual_seed(8);one=M.MessageActor();rng=torch.get_rng_state()
  with M.binding('S2','peer'):
   torch.manual_seed(8);two=M.MessageActor();self.assertTrue(torch.equal(rng,torch.get_rng_state()))
  self.assertEqual(sum(p.numel() for p in one.parameters()),sum(p.numel() for p in two.parameters()))
  for k,v in one.state_dict().items():self.assertTrue(torch.equal(v,two.state_dict()[k]))
  opt=torch.optim.SGD(actor.parameters(),lr=.1)
  for step in range(2):
   opt.zero_grad();actor(local,h,mask,sighted).square().sum().backward()
   if step==0:self.assertEqual(float(actor.message_branch[0].weight.grad.abs().sum()),0)
   else:self.assertGreater(float(actor.message_branch[0].weight.grad.abs().sum()),0)
   opt.step()
 def test_binding_restores_and_hidden_future_cannot_change_payload(self):
  old=(P.EP.FOLD,P.EP.T.Adapter,P.EP.EV.Adapter,M.MODE)
  with M.binding('S2','peer'):
   ad=M.MessageEvaluation(self.cfg).reset(self.bundle);ad.step(np.zeros(4,np.int64));before=ad.local.copy()
   for s in ad.env.streams:s.burned=not s.burned;s.progress+=1
   ad._build();np.testing.assert_array_equal(ad.local,before)
  self.assertEqual(old,(P.EP.FOLD,P.EP.T.Adapter,P.EP.EV.Adapter,M.MODE))
 def test_rollout_input_frozen_during_repeated_actor_updates(self):
  with M.binding('S2','peer'):
   ad=M.MessageEvaluation(self.cfg).reset(self.bundle);ad.step(np.zeros(4,np.int64))
   local=torch.as_tensor(ad.local.copy());saved=local.clone()
   actor=M.MessageActor();opt=torch.optim.SGD(actor.parameters(),lr=.01)
   h=torch.zeros(4,2,P.C.H_DIM);mask=torch.ones(4,2);seen=torch.zeros(4,2)
   for _ in range(3):opt.zero_grad();actor(local,h,mask,seen).sum().backward();opt.step();self.assertTrue(torch.equal(local,saved))
 def test_spawned_real_cells_skip_corruption_report(self):
  enc=CT.ensure_smoke_encoder('S2',0);d=P.CL.design_of(dict(budget=400,hp=dict(P.CL.TINY_HP),select_repeats=1,final_repeats=1,enc_root=str(enc)))
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);source=M.source();stack=P.CL.run_stack('cpu');P.C.paths.write_json(root/'RUN_LOCK.json',dict(source=source,stack=stack))
   jobs=[('S2',mode,'allpos_MAPPO',0,'cpu',str(root),d) for mode in P.MODES];messages=[]
   for outcome in ('done','skip'):
    tally=P.PL.run_jobs(jobs,'run_communication:job',2,lambda k,m:messages.append((k,m)),extra_paths=[str(P.HERE)],status_every=30)
    self.assertEqual(tally['failed'],0,messages);self.assertEqual(tally[outcome],2,messages)
   for mode in P.MODES:
    p=P.dest(root,'S2',mode,'allpos_MAPPO',0);f=p/'actor.pt';data=f.read_bytes();f.write_bytes(b'corrupt')
    self.assertNotEqual(P.status('S2',mode,'allpos_MAPPO',0,root,d,stack),'complete');f.write_bytes(data)
   with patch.object(P,'FOLDS',('S2',)),patch.object(P,'SEEDS',(0,)),patch.object(P,'ARMS',('allpos_MAPPO',)):
    P.report(root,d=d,check_lock=False);P.report(root,True,d=d,check_lock=False)
    (root/'SUMMARY.md').write_text('changed')
    with self.assertRaises(RuntimeError):P.report(root,True,d=d,check_lock=False)
 def test_message_channel_does_not_change_simulator_or_evaluation_reward(self):
  for mode in P.MODES:
   with M.binding('S2',mode):
    ad=M.MessageEvaluation(self.cfg).reset(self.bundle);base=M.AD.Adapter(self.cfg).reset(self.bundle)
    while not ad.done:
     actions=np.array([2,3,0,5],np.int64)
     self.assertEqual(ad.step(actions),base.step(actions))
    self.assertEqual(ad.row(),base.row())
 def test_empty_run_cannot_verify(self):
  with tempfile.TemporaryDirectory() as td:
   with self.assertRaises(OSError):P.report(Path(td),True)
if __name__=='__main__':unittest.main()
