import dataclasses,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import run_service as Q
from service_world import Network,WorldRules
from test_rn_world import fixture,Scorer

class ServiceTests(unittest.TestCase):
    def make(self,aware=True):
        cfg,b=fixture();e=Network(Q.R.RuleBank(),cfg,rules=dataclasses.replace(WorldRules.default(),service_aware=aware));e.reset(b);e.scorer=Scorer()
        s=e.ss[0];s.stage=1;s.owner=1;s.trap_left=6;e._request(s,1,2)
        return e,s

    def test_low_service_needs_preparation_and_pays_host_cost(self):
        e,s=self.make()
        for tick in range(2):
            before=e.cost;e.step(np.array([0,2,0,1]))
            self.assertAlmostEqual(e.cost-before,e.costs[2]+e.costs[5])
            self.assertEqual(bool(e.endpoint(1)),tick==1)
        self.assertEqual(e.endpoint(1)[0]['service'],1)

    def test_low_profile_reserves_k_and_survives_arrival(self):
        e,s=self.make()
        for _ in range(2):e.step(np.array([0,2,0,1]))
        e.step(np.array([0,3,0,0]));self.assertEqual(e.last[3],1);self.assertIsNotNone(s.follow)
        for _ in range(3):
            if e.handoffs_done:break
            e.step(np.array([2,3,2,0]))
        self.assertEqual(s.stage,2);self.assertEqual(e.receiver_profile(3),1)
        a=Q.policy(e,'service_aware');self.assertEqual(a[3],1)
        before=e.cost;e.step(a)
        self.assertGreaterEqual(e.cost-before,e.costs[5])

    def test_low_collector_offer_cannot_bypass_k(self):
        e,s=self.make();e.step(np.array([2,2,2,1]))
        self.assertEqual(e.last[3],0);self.assertFalse(e.endpoint(1))

    def test_source_packet_uses_only_previous_observation(self):
        e,s=self.make();e.labels[1,0]=1
        e.step(np.array([0,3,0,5]))
        # Explicitly refresh using the snapshotted prior observation, not spec command labels.
        e._request(s,1,2)
        self.assertEqual(e.requests[s.spec.run_id]['context'],(0,))
        before=Q.policy(e,'service_aware')
        s.spec=dataclasses.replace(s.spec,u=1-s.spec.u,goal_cmd=~s.spec.goal_cmd,commands=tuple((1,) for _ in s.spec.commands))
        np.testing.assert_array_equal(before,Q.policy(e,'service_aware'))

    def test_ack_is_bound_to_visible_preparation_request(self):
        e,s=self.make();e.requests[s.spec.run_id]['context']=(0,)
        other=e.ss[1];other.offset=0;other.stage=1;other.owner=1;other.trap_left=6
        e._request(other,1,2);e.requests[other.spec.run_id]['context']=(1,)
        offered=e.collector_offer(3)[0]
        e.step(np.array([0,2,0,1]));self.assertEqual(e.collector_offer(3)[0],offered)
        e.step(np.array([0,2,0,1]))
        self.assertEqual(set(e.leases),{offered})
        self.assertEqual(e.leases[offered]['service'],1)

    def test_profile_selection_has_no_command_or_draw_argument(self):
        class Scorer:
            def response_score(self,lab,j):return 1. if j==(4 if 7 in lab else 5) else 0.
        self.assertEqual(Q.choose(Scorer(),(7,)),4);self.assertEqual(Q.choose(Scorer(),()),5)

    def test_primary_matches_current_chain_and_fixed_lure(self):
        bs=Q.C.bundles('S6',10,Q.C.CFG['select_repeats'])
        for kind,name in [('current','protocol'),('fixed_4','fixed_4')]:
            saved=Q.R.load_rows(Q.PARENT/'rows/S6/s10'/(name+'.json.gz'))
            Q.C.assert_same(Q.play(kind,Q.PRIMARY,bs[:2]),saved[:2],'primary exact')

    def test_exposure_sensitivity_changes_both_methods_equally(self):
        for setting,params in Q.SETTINGS.items():
            es=[Q.environment(k,setting) for k in Q.POLICIES]
            for e in es:
                self.assertAlmostEqual(e.cfg.beta*e.rules.beta_scale,params['beta'])
                self.assertEqual(e.rules.failed_scale,params['failed_scale'])
                np.testing.assert_array_equal(e.costs,es[0].costs)

    def test_exposure_extremes_affect_actual_failures_for_both_methods(self):
        for aware in (False,True):
            for beta,scale,burned in ((.1,1.,False),(.2,.5,False),(.4,1.,True)):
                e,s=self.make(aware);s.stage=2;s.owner=3
                e.rules=dataclasses.replace(e.rules,beta_scale=beta/e.cfg.beta,failed_scale=scale)
                u=s.spec.u.copy();u[Q.C.E.U_ENGAGE,:]=.95;u[Q.C.E.U_BURN,:]=.15
                s.spec=dataclasses.replace(s.spec,u=u)
                e.step(np.zeros(4,dtype=int));self.assertEqual(s.burned,burned)

    def test_full_cell_run_verify_and_report(self):
        with tempfile.TemporaryDirectory() as td,patch.object(Q,'OUT',Path(td)),patch.object(Q.C,'pairs',lambda:[('S6',10)]),patch.dict(Q.SETTINGS,{Q.PRIMARY:Q.SETTINGS[Q.PRIMARY]},clear=True):
            Q.run();Q.run(True)
            proof=Q.C.read(Path(td)/'VERIFY.json')
            with patch.dict(Q.C.CFG,folds=['S6'],seeds=[10]),patch.object(Q,'identity',lambda:proof['identity']),patch.object(Q,'inputs',lambda:None):
                Q.report();self.assertTrue((Path(td)/'SUMMARY.md').exists())

if __name__=='__main__':unittest.main()
