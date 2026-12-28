"""PC2-only acceptance tests: physical dependency, no metric gifts and v1 reuse."""
import dataclasses
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import torch
from torch import nn
from role_common import A,H,NT,HP,CFG,E,M,T,Source,cells,build_actor,runs,plan,assert_same
from world import Bank,Network,LOCAL,GDIM,D
from learning import Learners,collect,update,cf_credit,torch_save,checked_load
from audit import actions,metric_checks,GATE_REFERENCES
import topology as TOPO


class DummyEncoder(nn.Module):
    def __init__(self):
        super().__init__();self.head=nn.Linear(H,NT)
        nn.init.zeros_(self.head.weight);nn.init.zeros_(self.head.bias)
        self.reliability_scores=torch.ones(5);self.reliability_prior=.5
        for p in self.parameters():p.requires_grad_(False)
    def history(self,x,m):
        v=(x.sum(-1)*m).sum(-1)/(100*m.sum(-1).clamp_min(1))
        return v[:,None].repeat(1,H)


class Scorer:
    def response_score(self,lab,d):
        return ([0.,0.,0.,0.,0.,.9] if 1 in lab else [0.,.1,.9,.9,.9,.9])[d]


def fixture():
    cfg=dataclasses.replace(cells.config()[0],beta=0.)
    raw=Source('S3',0,cfg).next();specs=[]
    for i,s in enumerate(raw[0]):
        n=12;u=np.ones((E.N_U,n));u[E.U_ENGAGE]=.2;u[E.U_BURN]=.999
        commands=tuple((1,) if t==10 else (0,) for t in range(n))
        goal=np.zeros(n,bool);goal[10]=True
        specs.append(dataclasses.replace(s,run_id=f'fixture_{i}',commands=commands,
            positions=np.full(n,E.AGENT_ZONE[1],np.int64),entry=E.AGENT_ZONE[1],target=E.AGENT_ZONE[1],
            goal_cmd=goal,u=u,p1=True))
    return cfg,(tuple(specs),(0,20))


def network(handoffs=True,messages=True):
    cfg,b=fixture();e=Network(Bank(DummyEncoder()),cfg,handoffs,messages);e.reset(b);e.scorer=Scorer()
    return e,b


class Tests(unittest.TestCase):
    def test_plan_and_original_hyperparameters(self):
        self.assertEqual(len(plan()),24)
        self.assertEqual(HP,T.HP)
        self.assertEqual(E.N_ACTIONS,6)

    def test_original_gate_thresholds_and_references_are_unchanged(self):
        self.assertEqual(CFG['gate'],{'E1':.5,'P1':.03,'depth':.5,'cost_per_engaged_relative':.05})
        self.assertEqual(GATE_REFERENCES,('fixed_1','fixed_2','fixed_3','fixed_4','fixed_5',
                                       'local_greedy','no_handoffs','no_requests'))
        base={'E1':0.,'P1':0.,'depth':0.,'cost_per_engaged':1.}
        candidate={'E1':.5,'P1':.03,'depth':.5,'cost_per_engaged':.95}
        self.assertTrue(all(metric_checks(candidate,base).values()))
        self.assertFalse(metric_checks(dict(candidate,E1=.491),base)['E1'])
        self.assertFalse(metric_checks(dict(candidate,cost_per_engaged=.956),base)['cost_per_engaged'])

    def test_protocol_sleeps_when_locally_idle_for_all_matched_ablation_rules(self):
        e,_=network()
        for kind in ('protocol','no_handoffs','no_requests'):
            np.testing.assert_array_equal(actions(e.local(),kind,e.scorer),np.zeros(A,np.int64))

    def test_trap_selects_lure_from_past_local_labels_only(self):
        e,_=network();x=e.local();x[1,E.O_MYCOMP]=1;x[1,E.O_TECH]=1
        class FileCompatible:
            def response_score(inner,lab,d):return .9 if d==4 and 0 in lab else 0.
        self.assertEqual(actions(x,'protocol',FileCompatible())[1],4)
        before=actions(x,'protocol',FileCompatible())[1]
        x[0,E.O_TECH:E.O_TECH+NT]=1
        self.assertEqual(actions(x,'protocol',FileCompatible())[1],before)

    def test_collection_offer_does_not_require_second_payload_success(self):
        e,_=network()
        class MissLure(Scorer):
            def response_score(inner,lab,d):return 0. if d in (3,4) else super().response_score(lab,d)
        e.scorer=MissLure()
        for _ in range(2):e.step(np.array([0,2,0,0],np.int64))
        self.assertEqual(e.ss[0].stage,1)
        self.assertEqual(e.requests[e.ss[0].spec.run_id]['role'],2)
        self.assertEqual(e.local()[3,E.O_WIRED],1.)
        before=e.ss[0].engaged
        e.step(np.array([0,3,0,5],np.int64))
        self.assertEqual(e.ss[0].engaged,before)
        self.assertEqual(e.requests[e.ss[0].spec.run_id]['until'],e.tick-1+CFG['request_ttl'])
        self.assertFalse(e.trace[-1]['transfers'])  # cold receiver still cannot accept
        e.step(np.array([0,3,0,5],np.int64))
        self.assertEqual(e.ss[0].stage,2)
        self.assertEqual(e.ss[0].owner,3)

    def test_received_trap_handoff_advertises_collection_without_payload_success(self):
        e,_=network()
        e.requests[e.ss[0].spec.run_id]={'source':1,'dest':2,'role':1,'until':3}
        e.last[2]=2
        class MissTrap(Scorer):
            def response_score(inner,lab,d):return 0. if d==2 else super().response_score(lab,d)
        e.scorer=MissTrap();e.step(np.array([0,3,2,0],np.int64))
        self.assertEqual(e.ss[0].stage,1)
        self.assertEqual(e.ss[0].owner,2)
        self.assertFalse(e.trace[-1]['streams'][0]['engaged'])
        self.assertEqual(e.requests[e.ss[0].spec.run_id]['role'],2)

    def test_expired_trap_withdraws_offer_before_next_actor_input(self):
        e,_=network();s=e.ss[0];s.stage=1;s.owner=1;s.trap_left=1
        e._request(s,1,2)
        e.step(np.array([0,3,0,0],np.int64))
        self.assertEqual(s.trap_left,0)
        self.assertNotIn(s.spec.run_id,e.requests)
        self.assertEqual(e.local()[3,E.O_WIRED],0.)

    def test_completed_trap_withdraws_offer_before_next_actor_input(self):
        e,_=network();s=e.ss[0];s.t=s.spec.horizon-1;s.stage=1;s.owner=1;s.trap_left=6
        e._request(s,1,2);e.step(np.array([0,3,0,0],np.int64))
        self.assertTrue(s.done);self.assertNotIn(s.spec.run_id,e.requests)

    def test_legacy_offer_mode_retains_old_payload_dependency(self):
        e,_=network();e.legacy_offers=True
        for _ in range(2):e.step(np.array([0,2,0,0],np.int64))
        self.assertEqual(e.ss[0].stage,1)
        self.assertNotIn(e.ss[0].spec.run_id,e.requests)
        e.step(np.array([0,3,0,0],np.int64))
        self.assertEqual(e.requests[e.ss[0].spec.run_id]['role'],2)

    def test_offer_observation_does_not_read_upcoming_recorded_zone(self):
        e,_=network();s=e.ss[0];s.stage=1;s.owner=1;s.trap_left=3;e._request(s,1,2)
        before=e.local().copy();positions=s.spec.positions.copy();positions[0]=E.AGENT_ZONE[3]
        s.spec=dataclasses.replace(s.spec,positions=positions)
        np.testing.assert_array_equal(before,e.local())

    def test_closed_offer_does_not_displace_live_collector_at_unchanged_k(self):
        e,_=network();live,closed=e.ss
        live.stage=2;live.owner=1;e.last[1]=5
        closed.offset=0;closed.stage=1;closed.owner=2;closed.trap_left=1;closed.t=closed.spec.horizon-1
        e.requests[closed.spec.run_id]={'source':2,'dest':3,'role':2,'until':3}
        e.step(np.array([0,5,3,5],np.int64))
        self.assertTrue(closed.done)
        a=actions(e.local(),'protocol',e.scorer)
        self.assertEqual(a[3],0)
        self.assertEqual(a[1],5)
        e.step(a)
        self.assertEqual(e.last[1],5)
        self.assertEqual(live.stage,2)

    def test_original_shared_actor_and_critic_classes(self):
        model=DummyEncoder();n=Learners('v1_IPPO',0,'cpu',model)
        self.assertEqual(len(n.actors),1);self.assertEqual(len(n.critics),1)
        self.assertEqual(len(n.oa),1);self.assertEqual(len(n.oc),1)
        self.assertIs(type(n.actors[0]),type(build_actor('gmu')))
        self.assertIs(type(n.critics[0]),M.Critic)
        self.assertIs(type(n.vnorm),M.ValueNorm)
        self.assertEqual(LOCAL+H,M.critic_dim(False))

    def test_actor_initialization_parity(self):
        model=DummyEncoder();ref=Learners('v1_MAPPO',1,'cpu',model).actors.state_dict()
        for arm in CFG['arms']:
            other=Learners(arm,1,'cpu',model).actors.state_dict()
            self.assertTrue(all(torch.equal(v,other[k]) for k,v in ref.items()))

    def test_global_and_local_information_boundary(self):
        e,_=network();x=e.local().copy();own=e.critic_inputs(False).copy();g=e.critic_inputs(True).copy()
        e.ss[0].burned=True;e.ss[0].progress=1
        np.testing.assert_array_equal(x,e.local());np.testing.assert_array_equal(own,e.critic_inputs(False))
        self.assertFalse(np.array_equal(g,e.critic_inputs(True)))
        self.assertEqual(e.global_state(e.local()).shape,(GDIM,))

    def test_other_zone_logs_never_enter_actor(self):
        e,_=network();before=e.local()[0].copy()
        e.logs[1]['private']=[(0,),(1,)];e.labels[1,1]=1
        np.testing.assert_array_equal(before,e.local()[0])

    def test_future_commands_and_random_draws_never_enter_inputs(self):
        e,_=network();before=e.local().copy();g=e.global_state(before).copy()
        s=e.ss[0];commands=list(s.spec.commands);commands[-1]=(2,)
        s.spec=dataclasses.replace(s.spec,commands=tuple(commands),u=1-s.spec.u)
        np.testing.assert_array_equal(before,e.local());np.testing.assert_array_equal(g,e.global_state(e.local()))

    def test_physical_collection_requires_two_distinct_agents(self):
        e,_=network()
        for _ in range(7):e.step(actions(e.local(),'protocol',e.scorer))
        self.assertEqual(e.ss[0].stage,2)
        self.assertTrue(e.ss[0].path)
        self.assertNotEqual(e.ss[0].path[-1][0],e.ss[0].path[-1][1])
        self.assertEqual(e.ss[0].owner,3)
        self.assertEqual(e.events[-1]['executed_node'],'admin_collect')
        self.assertTrue(e.events[-1]['virtual'])

    def test_broken_handoff_cannot_enter_collection(self):
        e,_=network(handoffs=False)
        while not e.done:e.step(actions(e.local(),'protocol',e.scorer))
        self.assertEqual(e.summary()['collection_commands'],0)
        self.assertEqual(e.summary()['handoffs'],0)

    def test_source_alone_or_receiver_alone_cannot_collect(self):
        for source,receiver in ((3,0),(0,5)):
            e,_=network()
            while not e.done:
                a=np.zeros(A,np.int64);a[1]=source;a[3]=receiver;e.step(a)
            self.assertEqual(e.collection_commands,0)

    def test_no_free_metric_for_notifications_or_preparation(self):
        e,_=network()
        reward,_,_=e.step(np.array([0,2,0,5],np.int64))
        self.assertEqual(sum(s.engaged for s in e.ss),0)
        self.assertFalse(any(s.depth for s in e.ss))
        self.assertLess(reward,0)

    def test_routing_changes_real_goal_execution(self):
        full,_=network();broken,_=network(handoffs=False)
        for e in (full,broken):
            while not e.done:e.step(actions(e.local(),'protocol',e.scorer))
        self.assertTrue(full.summary()['P1']>broken.summary()['P1'])
        self.assertTrue(full.collection_commands>0)
        self.assertTrue(all(event['index']<12 for event in full.events))
        self.assertEqual(len(full.events),sum(s.t for s in full.ss))

    def test_high_capacity_applies_to_all_arms(self):
        e,_=network();e.step(np.full(A,5,np.int64))
        self.assertEqual(sum(a in (2,5) for a in e.last),CFG['k'])
        self.assertEqual(e.denials,A-CFG['k'])

    def test_both_streams_execute_in_same_joint_tick(self):
        e,b=network();e.reset((b[0],(0,0)))
        _,_,info=e.step(np.zeros(A,np.int64))
        self.assertEqual(len(info['streams']),2)
        self.assertEqual([s.t for s in e.ss],[1,1])
        self.assertEqual({r['index'] for r in info['streams']},{0})

    def test_one_trap_capacity_per_zone_with_concurrent_streams(self):
        e,b=network();e.reset((b[0],(0,0)))
        a=np.array([0,2,0,0],np.int64)
        e.step(a);e.step(a)
        self.assertEqual(sum(s.stage==1 and s.owner==1 for s in e.ss),1)

    def test_invalid_action_cannot_bypass_budget(self):
        e,_=network()
        for a in (np.full(A,6),np.full(A,-1),np.full(A,2.5)):
            with self.assertRaises(ValueError):e.step(a)
        self.assertEqual(e.tick,0)

    def test_snapshot_preserves_draws_and_does_not_mutate_parent(self):
        e,_=network();shadow=e.clone();before=e.local().copy()
        for a,b in zip(e.ss,shadow.ss):np.testing.assert_array_equal(a.spec.u,b.spec.u)
        shadow.step(np.ones(A,np.int64))
        self.assertEqual(e.tick,0);np.testing.assert_array_equal(before,e.local())
        self.assertFalse(e.logs[1])
        shadow.ss[0].depth.add(2);shadow.ss[0].path.append((1,3,0))
        self.assertFalse(e.ss[0].depth);self.assertFalse(e.ss[0].path)

    def test_exact_replay_names_first_corrupt_field(self):
        assert_same([{'cost':8.6}],[{'cost':8.6}])
        with self.assertRaisesRegex(RuntimeError,r'replay\[0\]\.cost'):
            assert_same([{'cost':8.8}],[{'cost':8.6}])

    def test_trace_covers_idle_ticks_and_does_not_alias_live_state(self):
        e,_=network()
        while not e.done:e.step(actions(e.local(),'protocol',e.scorer))
        row=e.summary()
        self.assertEqual(len(row['trace_steps']),e.ticks)
        self.assertTrue(any(not t['streams'] for t in row['trace_steps']))
        self.assertFalse(e.trace[0]['state_after'][0]['done'])
        self.assertEqual(TOPO.host('unknown',-1),'gw_Internet')

    def test_handoff_notifications_are_delayed_endpoint_local(self):
        e,_=network()
        for _ in range(4):e.step(actions(e.local(),'protocol',e.scorer))
        self.assertTrue(e.requests)
        self.assertGreater(e.local()[3,E.O_WIRED],0)
        self.assertEqual(e.local()[0,E.O_WIRED],0)
        e.messages=False
        self.assertEqual(e.local()[3,E.O_WIRED],0)

    def test_topology_and_physical_paths(self):
        self.assertEqual(len(TOPO.NODES),29)
        for node in TOPO.NODES:
            p=TOPO.route('gw_Internet',node)
            self.assertEqual(p[-1],node)
            self.assertTrue(all(b in TOPO.ADJ[a] for a,b in zip(p,p[1:])))

    def test_original_gae_and_counterfactual_credit_hand_calculation(self):
        rewards=np.array([[1.],[2.]])
        done=np.array([[0.],[1.]]);v=np.zeros((2,1,A));last=np.full((1,A),999.)
        adv,ret=M.compute_gae(rewards,done,v,last,.5,1.)
        np.testing.assert_allclose(adv,2.);np.testing.assert_allclose(ret,2.)
        out=cf_credit([5.],[[3.]*A],[0],[[0]*A],np.full((1,A),4.),np.full((1,A),2.),.5)
        np.testing.assert_allclose(out,3.)

    def test_all_arms_use_original_ppo_primitives(self):
        old=HP.copy();HP.update(ppo_epochs=1,n_minibatch=1)
        try:
            for arm in CFG['arms']:
                e,b=network();model=e.bank.model;n=Learners(arm,0,'cpu',model)
                class Fixed:
                    def next(inner):return b
                data,commands,branches=collect(n,[e],Fixed(),4)
                with patch.object(M,'compute_gae',wraps=M.compute_gae) as g, \
                     patch.object(M,'clipped_policy_loss',wraps=M.clipped_policy_loss) as p, \
                     patch.object(T,'update_value_scale',wraps=T.update_value_scale) as scale:
                    result=update(n,data)
                    self.assertTrue(g.called and p.called and scale.called)
                self.assertTrue(np.isfinite([v for v in result.values() if v is not None]).all())
                self.assertEqual(branches,16 if arm.endswith('_CF') else 0)
                self.assertGreater(n.vnorm.debias,0)
        finally:HP.clear();HP.update(old)

    def test_resume_integrity_rejects_corrupt_weights(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'actor.pt';torch_save(p,{'ok':True});self.assertTrue(checked_load(p)['ok'])
            p.write_bytes(p.read_bytes()+b'bad')
            with self.assertRaises(RuntimeError):checked_load(p)

    def test_training_split_disjointness(self):
        for f in CFG['folds']:
            train={r['id'] for r in runs(f,'train')};val={r['id'] for r in runs(f,'val')}
            self.assertFalse(train&val)
            source=Source(f,0)
            for _ in range(10):self.assertTrue({s.run_id for s in source.next()[0]}<=train)


if __name__=='__main__':unittest.main()
