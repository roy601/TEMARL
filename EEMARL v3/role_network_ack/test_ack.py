import dataclasses,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import run_ack as Q
from ack_world import Network,WorldRules
from test_rn_world import fixture,Scorer

class AckTests(unittest.TestCase):
    def make(self,**kw):
        cfg,b=fixture();e=Network(Q.R.RuleBank(),cfg,rules=dataclasses.replace(WorldRules.default(),**kw));e.reset(b);e.scorer=Scorer()
        s=e.ss[0];s.stage=1;s.owner=1;s.trap_left=6;e._request(s,1,2)
        return e,s

    def prepared(self,**kw):
        e,s=self.make(**kw);e.last[3]=5;e.run[3]=3;e.step(np.array([0,2,0,5]));return e,s

    def test_no_ack_before_receiver_is_ready(self):
        e,s=self.make();e.step(np.array([0,3,0,5]));self.assertIsNone(s.follow)
        self.assertEqual(e.leases,{})
        e.step(np.array([0,2,0,5]));self.assertTrue(e.endpoint(1))

    def test_receiver_lease_holds_service_and_capacity_until_arrival(self):
        e,s=self.prepared();e.step(np.array([0,3,0,0]));self.assertIsNotNone(s.follow)
        self.assertEqual(e.last[3],5);self.assertEqual(e.trace[-1]['proposed'][3],0)
        self.assertGreater(e.trace[-1]['cost'],0)
        for _ in range(3):
            if e.handoffs_done:break
            e.step(np.array([2,3,2,0]))
            self.assertLessEqual(sum(x in (2,5) for x in e.last),Q.C.CFG['k'])
        self.assertEqual(e.handoffs_done,1);self.assertEqual(s.stage,2)

    def test_budget_denial_never_generates_ack(self):
        e,s=self.make();e.last[:]=2;e.last[3]=5;e.run[:]=4
        # tick zero grants high to agents 0/1, not Admin.
        e.step(np.array([2,2,2,5]));self.assertEqual(e.last[3],0);self.assertFalse(e.endpoint(1))

    def test_endpoint_visibility_and_message_mute(self):
        e,s=self.prepared();self.assertTrue(e.endpoint(1));self.assertTrue(e.endpoint(3));self.assertEqual(e.endpoint(0),[])
        for packet in e.endpoint(1):self.assertEqual(set(packet),{'run','source','dest','role','until'})
        e.messages=False;self.assertEqual(e.endpoint(1),[])

    def test_lease_timeout_releases_reservation(self):
        e,s=self.prepared(ack_ttl=1);e.requests={}
        e.step(np.zeros(4,dtype=int));e.step(np.zeros(4,dtype=int))
        self.assertEqual(e.leases,{})

    def test_failed_route_releases_committed_lease(self):
        e,s=self.prepared();e.step(np.array([0,3,0,0]));self.assertIsNotNone(s.follow)
        e.rules=dataclasses.replace(e.rules,blocked_edges=(tuple(s.follow['path'][:2]),))
        # Remove the request to prevent a fresh independent acknowledgement after the abort.
        e.requests={};e.step(np.array([0,2,0,0]))
        self.assertEqual(e.handoffs_done,0);self.assertEqual(e.leases,{})

    def test_fixed_rules_do_not_get_source_policy_rewritten(self):
        e,s=self.prepared()
        np.testing.assert_array_equal(Q.policy(e,'fixed_3'),np.full(4,3))

    def test_acknowledgements_ignore_future_commands_and_draws(self):
        e,s=self.prepared();before=e.endpoint(1)
        s.spec=dataclasses.replace(s.spec,u=1-s.spec.u,goal_cmd=~s.spec.goal_cmd)
        self.assertEqual(before,e.endpoint(1))

    def test_shadow_does_not_mutate_leases(self):
        e,s=self.prepared();before=dict(e.leases[s.spec.run_id]);shadow=e.clone()
        shadow.leases[s.spec.run_id]['until']=900
        self.assertEqual(e.leases[s.spec.run_id],before)

    def test_occupied_receiver_cannot_ack(self):
        e,s=self.make();other=e.ss[1];other.offset=0;other.stage=2;other.owner=3
        e.last[3]=5;e.run[3]=4;e.step(np.array([0,2,0,5]));self.assertFalse(e.endpoint(1))

    def test_no_ack_replays_saved_parent_exactly(self):
        bs=Q.C.bundles('S6',10,Q.C.CFG['select_repeats']);rows=Q.R.load_rows(Q.PARENT/'audit_rows/S6/s10/protocol.json.gz')
        Q.C.assert_same(Q.play('protocol_no_ack',bs[:2]),rows[:2],'legacy replay')

    def test_same_draws_noop_and_ack_audit_pipeline(self):
        with tempfile.TemporaryDirectory() as td,patch.object(Q,'OUT',Path(td)),patch.object(Q.C,'pairs',lambda:[('S6',10)]):
            # Report needs every declared fold/seed, so validate the run/replay path on one full saved cell.
            Q.run();Q.run(True)
            proof=Q.C.read(Path(td)/'VERIFY.json');self.assertTrue(proof['passed']);self.assertGreater(proof['episodes'],0)
            with patch.dict(Q.C.CFG,folds=['S6'],seeds=[10]),patch.object(Q,'identity',lambda:proof['identity']),patch.object(Q,'parent_check',lambda:None):
                Q.report()
                self.assertTrue((Path(td)/'AUDIT.md').exists())
                self.assertIn('Dead ends',(Path(td)/'AUDIT.md').read_text())

if __name__=='__main__':unittest.main()
