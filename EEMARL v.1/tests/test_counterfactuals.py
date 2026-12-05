import unittest
import numpy as np
import helpers as H
from eemarl.counterfactuals import interventions as C
from eemarl.envs.env import EEMARLEnv
class ResponseControls(unittest.TestCase):
    def test_no_placement_interventions(self):
        self.assertFalse(any('zone' in x or 'placement' in x for x in C.CONDITIONS))
    def test_random_control_reproducible(self):
        env=EEMARLEnv(H.cfg()).reset(H.specs(H.P.runs(H.fold0(),'train')[:1],3)[0])
        a=C.RandomResponse(); b=C.RandomResponse(); a.begin(0,env); b.begin(0,env)
        for _ in range(20): np.testing.assert_array_equal(a(0,env,None),b(0,env,None))
    def test_conditions_have_estimands(self): self.assertEqual(set(C.CONDITIONS),set(C.ESTIMANDS))
