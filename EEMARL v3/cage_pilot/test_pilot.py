"""PC1-only selftests. No original trained encoder needed for these fixtures."""
import dataclasses
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import torch
from torch import nn

from cage_common import A, CFG, C, H, MF, NT, S, Source, identity, jobs
from environment import D, GLOBAL, MSGS, NA, History, Mission
from learning import Learners, aggregate, cf_credit, checked_load, collect, gae, torch_save, update
from bundles import Bundle


class FixtureEncoder(nn.Module):
    def history(self,x,mask):
        w=torch.arange(1,x.shape[-1]+1,dtype=x.dtype,device=x.device)
        v=((x*w).sum(-1)*mask).sum(-1)/(100*mask.sum(-1).clamp_min(1))
        return v[:,None].repeat(1,H)


def fixture():
    cfg=dataclasses.replace(C.cells.config()[0],beta=0.)
    original=Source('MF1',10,cfg).next()
    scoring=Mission(History(FixtureEncoder()),cfg).env
    lab=max(range(NT),key=lambda t:scoring.score((t,),3))
    if scoring.score((lab,),3)<=0: raise AssertionError('Fixture needs a lure-compatible technique')
    specs=[]
    for i,old in enumerate(original.specs):
        n=8
        u=np.ones((C.E.N_U,n));u[C.E.U_ENGAGE]=0.;u[C.E.U_WIRE]=0.
        specs.append(dataclasses.replace(old,run_id=f'fixture_{i}',commands=tuple((lab,) for _ in range(n)),
            positions=np.full(n,C.E.AGENT_ZONE[0],np.int64),entry=C.E.AGENT_ZONE[0],
            target=C.E.AGENT_ZONE[1],goal_cmd=np.zeros(n,bool),p1=True,u=u))
    return cfg,Bundle(tuple(specs),(0,0,0),{'fixture':True})


class PilotTests(unittest.TestCase):
    def setUp(self):
        self.cfg,self.bundle=fixture()
        self.e=Mission(History(FixtureEncoder()),self.cfg);self.e.reset(self.bundle)

    def test_exact_design(self):
        self.assertEqual(len(jobs()),24)
        self.assertEqual(len(set(jobs())),24)
        self.assertEqual(CFG['k'],1)
        self.assertEqual(CFG['ticks']%(CFG['n_envs']*CFG['rollout']),0)

    def test_dimensions_and_global_boundary(self):
        self.assertEqual(self.e.local().shape,(A,D))
        self.assertEqual(self.e.global_state().shape,(GLOBAL,))
        local=self.e.critic_inputs(False).copy()
        central=self.e.critic_inputs(True).copy()
        self.e.env.streams[0].burned=True
        np.testing.assert_array_equal(local,self.e.critic_inputs(False))
        self.assertFalse(np.array_equal(central,self.e.critic_inputs(True)))

    def test_other_private_state_never_enters_actor(self):
        before=self.e.local()[0].copy()
        self.e.ready[1]=3
        self.e.logs[1]['other']=[(1,)]
        self.e.labels[1,1]=1
        np.testing.assert_array_equal(before,self.e.local()[0])

    def test_future_command_and_uniforms_never_enter_actor(self):
        before=self.e.local().copy()
        central_before=self.e.global_state().copy()
        s=self.e.env.streams[0]
        commands=list(s.spec.commands);commands[-1]=((commands[-1][0]+1)%NT,)
        s.spec=dataclasses.replace(s.spec,commands=tuple(commands),u=1-s.spec.u)
        np.testing.assert_array_equal(before,self.e.local())
        np.testing.assert_array_equal(central_before,self.e.global_state())

    def test_own_history_only(self):
        self.e.step(np.full(A,MSGS,np.int64))
        self.assertTrue(self.e.logs[0])
        for i in range(1,A): self.assertFalse(self.e.logs[i])
        self.assertTrue(self.e.labels[0].any())
        self.assertFalse(self.e.labels[1:].any())

    def test_preparation_has_real_delay_and_expires(self):
        self.e.step(np.array([2*MSGS,0,0,0]))
        self.assertEqual(self.e.unprepared,1)
        self.assertEqual(self.e.env.st['high_executed'],0)
        self.e.step(np.array([6*MSGS,0,0,0]))
        self.assertEqual(self.e.ready[0],CFG['ready_ticks'])
        self.e.step(np.array([2*MSGS,0,0,0]))
        self.assertEqual(self.e.env.st['high_executed'],1)
        for _ in range(CFG['ready_ticks']-1): self.e.step(np.zeros(A,np.int64))
        self.assertEqual(self.e.ready[0],0)

    def test_messages_arrive_only_after_step_on_links(self):
        self.assertFalse(self.e.inbox.any())
        self.e.step(np.array([3,0,0,0]))
        self.assertEqual(self.e.inbox[1,0,3],1)
        self.assertEqual(self.e.inbox[2,0].sum(),0)
        self.assertEqual(self.e.inbox[0,0].sum(),0)
        self.assertAlmostEqual(self.e.extra_cost,CFG['message_cost'])

    def test_k1_applies_to_every_policy(self):
        self.e.ready[:]=3
        self.e.step(np.full(A,2*MSGS,np.int64))
        self.assertEqual(self.e.env.st['high_executed'],1)
        self.assertEqual(self.e.env.st['denied_requests'],3)

    def test_handoffs_require_allowed_link(self):
        for receiver,expected in ((1,True),(2,False)):
            e=Mission(History(FixtureEncoder()),self.cfg);e.reset(self.bundle)
            e.ready[receiver]=3
            a=np.zeros(A,np.int64);a[0]=3*MSGS;a[receiver]=2*MSGS
            e.step(a)
            self.assertEqual(any(s.pending>=0 for s in e.env.streams),expected)

    def test_counterfactual_snapshot_and_draws_preserved(self):
        before=self.e.local().copy()
        shadow=self.e.clone()
        for a,b in zip(self.e.env.streams,shadow.env.streams):
            np.testing.assert_array_equal(a.spec.u,b.spec.u)
        shadow.step(np.full(A,MSGS,np.int64))
        self.assertEqual(self.e.env.T,0)
        np.testing.assert_array_equal(before,self.e.local())
        self.assertFalse(self.e.logs[0])

    def test_original_simulator_regression_when_new_effects_disabled(self):
        old_links=S.LINKS
        old_penalty=CFG['service_penalty']
        try:
            S.LINKS=frozenset((i,j) for i in range(A) for j in range(A) if i!=j)
            CFG['service_penalty']=0.
            self.e.ready[:]=CFG['ready_ticks']
            original=C.S.ConcurrentEnv(self.cfg,C.S.ConcurrentRules(k=1,dead_end_exposure=.4))
            original.reset(self.bundle.specs,self.bundle.offsets)
            for responses in ([2,3,1,5],[3,2,4,1],[1,1,1,1],[4,5,2,1]):
                reward,done,info=self.e.step(np.asarray(responses,np.int64)*MSGS)
                ref,ref_done,ref_info=original.step(responses)
                self.assertEqual(reward,ref)
                self.assertEqual(done,ref_done)
                self.assertEqual(info,ref_info)
        finally:
            S.LINKS=old_links
            CFG['service_penalty']=old_penalty

    def test_actor_initialization_matched_across_arms(self):
        reference=Learners('MAPPO',10,'cpu')
        for arm in CFG['arms']:
            other=Learners(arm,10,'cpu')
            for k,v in reference.actors.state_dict().items():
                self.assertTrue(torch.equal(v,other.actors.state_dict()[k]))

    def test_independent_parameters_and_optimizers(self):
        n=Learners('independent_IPPO',10,'cpu')
        for i in range(A):
            for j in range(i):
                self.assertFalse({p.data_ptr() for p in n.actors[i].parameters()} &
                                 {p.data_ptr() for p in n.actors[j].parameters()})
                self.assertFalse({p.data_ptr() for p in n.critics[i].parameters()} &
                                 {p.data_ptr() for p in n.critics[j].parameters()})
                self.assertIsNot(n.oa[i],n.oa[j]);self.assertIsNot(n.oc[i],n.oc[j])
        x=np.stack([self.e.local()])
        with torch.no_grad():
            before=n.actors[0](n.tensor(x[:,0])).clone()
            x[:,1:]+=5
            self.assertTrue(torch.equal(before,n.actors[0](n.tensor(x[:,0]))))

    def test_gae_hand_computation_and_terminal_bootstrap(self):
        r=np.array([[1.],[2.]])
        done=np.array([[0.],[1.]])
        v=np.zeros((2,1,A));vn=np.zeros_like(v);vn[-1]=999
        adv,ret=gae(r,done,v,vn,.5,1.)
        np.testing.assert_allclose(adv,np.full((2,1,A),2.))
        np.testing.assert_array_equal(adv,ret)

    def test_truncation_keeps_bootstrap_and_cf_masks_by_hand(self):
        adv,_=gae(np.array([[1.]]),np.array([[0.]]),np.zeros((1,1,A)),
                  np.full((1,1,A),4.),.5,.95)
        np.testing.assert_allclose(adv,3.)
        ordinary=cf_credit([5.],[[3.]*A],[0],[[0]*A],np.full((1,A),4.),np.full((1,A),2.),.5)
        np.testing.assert_allclose(ordinary,3.)
        terminal=cf_credit([5.],[[3.]*A],[1],[[0]*A],np.full((1,A),999.),np.full((1,A),2.),.5)
        np.testing.assert_allclose(terminal,1.)

    def test_checkpoint_corruption_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'weights.pt';torch_save(p,{'x':torch.tensor([1.])})
            self.assertEqual(checked_load(p)['x'].item(),1)
            p.write_bytes(p.read_bytes()+b'corrupt')
            with self.assertRaises(RuntimeError): checked_load(p)

    def test_training_source_does_not_use_select_or_eval(self):
        parts=MF.parts(MF.fold_index('MF1'))
        allowed={r for v in parts['train'].values() for r in v}
        denied={r for split in ('select','eval') for v in parts[split].values() for r in v}
        self.assertFalse(allowed & denied)
        source=Source('MF1',10,self.cfg)
        for _ in range(20):
            self.assertTrue({s.run_id for s in source.next().specs}<=allowed)

    def test_finite_ppo_update_for_all_arms_and_credit_accounting(self):
        old={k:CFG[k] for k in ('epochs','minibatch')}
        CFG.update(epochs=1,minibatch=8)
        class FixedSource:
            def next(inner): return self.bundle
        try:
            for arm in CFG['arms']:
                n=Learners(arm,10,'cpu')
                e=Mission(History(FixtureEncoder()),self.cfg);e.reset(self.bundle)
                before={k:v.clone() for k,v in n.actors.state_dict().items()}
                b,commands,branches=collect(n,[e],FixedSource(),3)
                self.assertEqual(branches,12 if n.cf else 0)
                self.assertEqual(commands,9)
                diagnostics=update(n,b)
                self.assertTrue(np.isfinite(list(diagnostics.values())).all())
                self.assertTrue(any(not torch.equal(v,n.actors.state_dict()[k]) for k,v in before.items()))
        finally: CFG.update(old)


if __name__=='__main__': unittest.main()
