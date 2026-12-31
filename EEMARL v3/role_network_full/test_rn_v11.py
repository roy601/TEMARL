"""Causal checks for service persistence, quality risk and physical transport."""
import dataclasses
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
from test_rn_world import network, trap_at_lan, Scorer
from rn_world import WorldRules
from rn_common import A, H
import rn_topology as TOPO
import rn_rules as RR

class ServiceAndTransport(unittest.TestCase):
    def rules(self, **kw):
        return dataclasses.replace(WorldRules.default(), **kw)

    def test_switching_service_preserves_collection_and_charges_service(self):
        e, _ = network(rules=self.rules(topology_active=False))
        s=e.ss[0]; s.stage=2; s.owner=3
        class OnlyLow(Scorer):
            def response_score(self, lab, d): return .9 if d == 1 else 0.
        e.scorer=OnlyLow()
        for response in (1, 3, 4, 5, 0):
            if response == 5:
                e.last[3]=5;e.run[3]=3
            previous=e.cost
            e.step(np.array([0,0,0,response]))
            self.assertEqual(s.stage,2); self.assertEqual(s.owner,3)
            self.assertAlmostEqual(e.cost-previous,max(e.costs[5],e.costs[response]))
            self.assertEqual(e.events[-1]['engaged'], response == 1)

    def test_collection_reserves_capacity_even_with_low_service(self):
        e,_=network(rules=self.rules())
        s=e.ss[0];s.stage=2;s.owner=3
        e.step(np.array([2,2,2,1]))
        self.assertEqual(sum(x in (2,5) for x in e.last[:3]),1)
        self.assertEqual(s.stage,2)
        self.assertEqual(e.denials,2)

    def test_stochastic_miss_is_not_zero_quality(self):
        for draw, burned in ((.019, True),(.021,False)):
            e,_=network(rules=self.rules(topology_active=False), engage=.95,burn=draw)
            s=e.ss[0]; s.stage=2;s.owner=3;e.last[3]=5;e.run[3]=3
            e.step(np.array([0,0,0,5]))
            self.assertEqual(s.burned,burned)
            self.assertFalse(e.events[-1]['engaged'])

    def test_incompatible_service_retains_detection_risk(self):
        e,_=network(rules=self.rules(),engage=.95,burn=.19)
        s=e.ss[0];s.stage=2;s.owner=3
        e.step(np.zeros(A,dtype=int));self.assertTrue(s.burned)

    def follow(self, **kw):
        e,_=network(rules=self.rules(**kw));s=trap_at_lan(e)
        e.step(np.array([0,3,0,5]))
        self.assertIsNotNone(s.follow)
        return e,s

    def test_route_latency_changes_arrival_without_skipping_commands(self):
        def arrive(speed):
            e,s=self.follow(edges_per_tick=speed)
            start=s.t;steps=0
            while not e.handoffs_done and steps < 6:
                e.step(np.array([0,2,0,5]));steps+=1
            self.assertEqual(s.t-start,steps);self.assertEqual(e.handoffs_done,1)
            return steps
        self.assertGreater(arrive(1),arrive(29))

    def test_disconnection_changes_handoff_outcome(self):
        e,s=self.follow(edges_per_tick=29)
        with patch.object(TOPO,'ADJ',{n:[] for n in TOPO.NODES}):
            e2,s2=self.follow(edges_per_tick=29)
        self.assertEqual(s2.follow['path'],())
        e.step(np.array([0,2,0,5]));e2.step(np.array([0,2,0,5]))
        self.assertEqual(e.handoffs_done,1);self.assertEqual(e2.handoffs_done,0)
        self.assertEqual(e2.counts['dead_ends'],1)
        for env in (e,e2):
            while not env.done:
                env.step(np.array([0,0,0,5]))
        self.assertNotEqual(e.summary()['E1'],e2.summary()['E1'])
        self.assertNotEqual(e.summary()['P1'],e2.summary()['P1'])

    def test_shared_directed_link_capacity_limits_transit(self):
        e,s=self.follow(edges_per_tick=1,link_capacity=1)
        other=e.ss[1];other.offset=0;other.stage=1;other.owner=1;other.trap_left=6
        other.follow=dict(s.follow)
        e.step(np.array([0,2,0,5]))
        self.assertEqual(sorted(x['moved'] for x in e.trace[-1]['network']),[0,1])
        self.assertNotEqual(s.follow['position'],other.follow['position'])

    def test_shadow_does_not_mutate_transport(self):
        e,s=self.follow();before=dict(s.follow);shadow=e.clone()
        shadow.step(np.array([0,2,0,5]))
        self.assertEqual(s.follow,before);self.assertNotEqual(shadow.ss[0].follow,s.follow)

    def test_rules_ignore_history_and_reliability(self):
        e,_=network();x=e.local();changed=x.copy();changed[:,-H-1:]=.725
        for kind in RR.RULES+RR.DIAGNOSTICS:
            np.testing.assert_array_equal(RR.actions(x,kind,e.scorer),RR.actions(changed,kind,e.scorer))

    def test_invalid_transport_settings(self):
        for kw in ({'link_capacity':0},{'edges_per_tick':0},{'blocked_edges':(('absent','gw_LAN'),)}):
            with self.assertRaises(ValueError): self.rules(**kw)

    def test_larger_link_capacity_allows_both_transfer_hops(self):
        e,s=self.follow(edges_per_tick=1,link_capacity=2)
        other=e.ss[1];other.offset=0;other.stage=1;other.owner=1;other.trap_left=6
        other.follow=dict(s.follow)
        e.step(np.array([0,2,0,5]))
        self.assertEqual([x['moved'] for x in e.trace[-1]['network']],[1,1])

    def test_cut_during_transit_is_effective(self):
        e,s=self.follow(edges_per_tick=1)
        edge=tuple(s.follow['path'][:2])
        e.rules=self.rules(edges_per_tick=1,blocked_edges=(edge,))
        e.step(np.array([0,2,0,5]))
        self.assertEqual(e.handoffs_done,0)
        self.assertTrue(e.trace[-1]['network'][0]['blocked'])

    def test_encoder_free_audit_and_exact_replay(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(RR,'OUT',Path(folder)), \
             patch.dict(RR.CFG,folds=['S3'],seeds=[10],select_repeats=1), \
             patch.object(RR,'pairs',lambda:[('S3',10)]), \
             patch.object(RR,'encoder',side_effect=AssertionError('Audit must not load encoders')):
            initial=RR.run()
            self.assertEqual(initial,RR.run(rerun=True))
            self.assertTrue((Path(folder)/'AUDIT_VERIFY.json').exists())

if __name__=='__main__': unittest.main()
