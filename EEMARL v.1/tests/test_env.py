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
    def test_invalid_action_is_rejected_before_state_changes(self):
        for action in ([1.9,0,0,0], [True,False,False,False], ['1','0','0','0'],
                       [float('nan'),0,0,0], [-1,0,0,0], [6,0,0,0], [1,2]):
            e=self.env()
            for f in (e.arbitrate, e.step):
                with self.assertRaises(ValueError): f(action)
            self.assertEqual(e.t,0)
            self.assertEqual(e.st['denied_requests'],0)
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


class ResponseClassesAndCounters(unittest.TestCase):
    """Fix 2026-12-06: response classes are declared re-uses of D1.0 payoff columns, not new effects."""
    def env(self):
        return EEMARLEnv(H.cfg()).reset(H.specs(H.P.runs(H.fold0(),'train')[:1],11)[0])
    def test_response_classes_inherit_declared_columns(self):
        from eemarl.envs.env import E
        from eemarl.envs.rules import ACTIONS, INHERITED_COLUMN
        self.assertEqual(tuple(INHERITED_COLUMN[a] for a in ACTIONS), tuple(E.ACTIONS))
        e=self.env()
        for labs in e.spec.commands[:10]:
            for a in range(1,6):
                self.assertEqual(e.response_score(labs,a), E.command_payoff(labs,a,e.cfg.aggregation))
        for word in ('banner','sandbox','paced','filesystem','leak'):
            self.assertFalse(any(word in a for a in ACTIONS), word)     # no name promises an unsimulated effect
    def test_lure_and_high_ids_follow_names(self):
        e=self.env(); self.assertEqual(e.lures,frozenset({3,4})); self.assertEqual(e.high,frozenset({2,5}))
    def test_denials_counted_in_episode_stats(self):
        e=self.env(); n=0
        while not e.done:
            _,_,i=e.step([2,5,2,5]); n+=i['denied']
        st=e.episode_stats()
        self.assertEqual(st['denied_requests'],n); self.assertEqual(n,2*st['length'])
        self.assertEqual(st['budget_binding_steps'],st['length']); self.assertEqual(st['capacity_violations'],0)
    def test_deterministic_given_spec(self):
        a=self.env(); b=self.env(); t=0
        while not a.done:
            j=[(3,5,2,4),(2,5,2,5),(0,1,4,2)][t%3]; t+=1
            ra=a.step(j); rb=b.step(j)
            self.assertEqual(ra[:2],rb[:2])
            for k in ra[2]:
                np.testing.assert_array_equal(np.asarray(ra[2][k]),np.asarray(rb[2][k]),err_msg=k)
        self.assertEqual(a.episode_stats(),b.episode_stats())
