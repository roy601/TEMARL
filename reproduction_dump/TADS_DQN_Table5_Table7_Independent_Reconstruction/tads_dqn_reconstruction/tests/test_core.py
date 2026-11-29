import unittest
import numpy as np
import torch
from tads.env import Environment,REAL
from tads.dqn import DQN
from tads.baselines import select
from run import T5,T7,flags,summarize
class Core(unittest.TestCase):
    def test_action_counts(self):
        e=Environment(1); self.assertEqual(len(e.actions()),10); self.assertEqual(len(e.actions(True)),75)
        for a in e.actions(True): np.testing.assert_array_equal((e.propose(a)==REAL).sum(axis=0),[2]*5)
    def test_conservation(self):
        e=Environment(1); _,_,_,c=e.step(e.actions()[0]); self.assertEqual(c['total'],c['real']+c['decoy']+c['closed'])
    def test_reproducibility(self):
        a,b=Environment(42),Environment(42); np.testing.assert_array_equal(a.state,b.state); np.testing.assert_array_equal(a.offered,b.offered)
    def test_methods(self):
        e=Environment(1)
        for m in set(T5)-{'TADS-DQN'}: self.assertIn(select(m,e,np.random.default_rng(1)),e.actions())
        self.assertEqual(len(T7),7); self.assertFalse(flags('no_per')[2])
    def test_train(self):
        torch.set_num_threads(1); a=DQN(10); result=a.train(10,2,60); self.assertGreater(result['gradient_updates'],0); self.assertTrue(np.isfinite(result['last_loss']))
    def test_stats(self):
        r=summarize([dict(asr=10,decision_ms=1,switch_proxy_pct=2),dict(asr=20,decision_ms=3,switch_proxy_pct=4)]); self.assertEqual(r['mean_asr'],15); self.assertEqual(r['range_asr'],10)
if __name__=='__main__': unittest.main()
