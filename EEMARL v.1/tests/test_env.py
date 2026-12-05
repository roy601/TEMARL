import copy
import unittest
from dataclasses import replace
import numpy as np
import helpers as H
from eemarl.envs.rules import PRIMARY
from eemarl.envs.env import EEMARLEnv

class ResponseEnvironment(unittest.TestCase):
    def env(self):
        return EEMARLEnv(H.cfg()).reset(H.specs(H.P.runs(H.fold0(),'train')[:1],11)[0])
    def test_fixed_honeypots(self):
        e=self.env()
        while not e.done:
            e.step([0,0,0,0]); self.assertEqual(e.honeypots_present,(True,)*4)
    def test_hard_budget_rotates_without_future(self):
        e=self.env()
        for t in range(4):
            e.t=t
            a=e.arbitrate([2,5,2,5])
            self.assertEqual(sum(x in (2,5) for x in a),2)
            self.assertEqual(set(np.flatnonzero(a)),{t,(t+1)%4})
    def test_low_responses_do_not_consume_budget(self):
        e=self.env(); np.testing.assert_array_equal(e.arbitrate([1,3,4,1]),[1,3,4,1])
    def test_proposed_executed_and_cost(self):
        e=self.env(); _,_,i=e.step([2,5,2,5])
        self.assertEqual(i['denied'],2); self.assertEqual(i['n_high'],2)
        self.assertEqual(i['proposed'],[2,5,2,5]); self.assertAlmostEqual(i['r_cost'],-1)
    def test_ordinary_response_has_probability(self):
        e=self.env(); self.assertEqual(e.response_score((0,),0),.05)
    def test_raw_replay_is_not_mutated(self):
        e=self.env(); s=copy.deepcopy(e.spec)
        while not e.done: e.step([3,2,4,5])
        self.assertEqual(s.commands,e.spec.commands)
        np.testing.assert_array_equal(s.positions,e.spec.positions)
    def test_reward_components_and_determinism(self):
        a=self.env(); b=self.env()
        while not a.done:
            r,d,i=a.step([3,2,4,5]); r2,d2,i2=b.step([3,2,4,5])
            self.assertEqual((r,d),(r2,d2))
            self.assertAlmostEqual(r,sum(i[k] for k in ('r_engage','r_depth','r_expose','r_chain','r_cost')))
    def test_unlimited_only_changes_arbitration(self):
        e=self.env(); e.rules=replace(PRIMARY,capacity='unlimited')
        np.testing.assert_array_equal(e.arbitrate([2,5,2,5]),[2,5,2,5])
