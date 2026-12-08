import unittest
import torch
import helpers as H
from eemarl.fusion.gmu import GatedActor, E
from eemarl.fusion.reliability import confidence, calibrate

class ReliabilityTests(unittest.TestCase):
    def actor(self):
        a=GatedActor(True)
        a.configure_reliability(H.smoke_encoder()[0])
        return a

    def test_zero_reliability_is_exact_state_fallback(self):
        a=self.actor(); a.reliability_scores.zero_()
        s=torch.rand(8,E.LOCAL_DIM)
        expected=a.head(a.trunk.branch_state(s))
        for h in (torch.randn(8,64), torch.zeros(8,64), torch.full((8,64),float('nan'))):
            out,g=a(s,h,True,recent=torch.ones(8))
            self.assertTrue(torch.equal(out,expected))
            self.assertTrue(torch.equal(g,torch.ones_like(g)))

    def test_reliability_caps_history_weight(self):
        a=self.actor(); s=torch.rand(8,E.LOCAL_DIM); h=torch.randn(8,64)
        for r in (0.,0.2,0.8,1.):
            a.reliability_scores.fill_(r)
            _,g=a(s,h,True,recent=torch.ones(8))
            self.assertTrue(bool(((1-g)<=r+1e-6).all()))
            _,g=a(s,h,True,recent=torch.full((8,),0.5))                  # the recent-error factor caps further
            self.assertTrue(bool(((1-g)<=0.5*r+1e-6).all()))

    def test_history_actor_refuses_to_run_without_recent_factor(self):
        a=self.actor(); s=torch.rand(8,E.LOCAL_DIM); h=torch.randn(8,64)
        with self.assertRaises(RuntimeError):
            a(s,h)

    def test_no_history_cannot_use_reliability(self):
        a=GatedActor(False); s=torch.rand(8,E.LOCAL_DIM)
        self.assertTrue(torch.equal(a(s,torch.zeros(8,64)),a(s,torch.randn(8,64))))

    def test_easy_negatives_do_not_inflate_confidence(self):
        p=torch.tensor([[0.5,0.001],[0.99,0.001]])
        self.assertEqual(float(confidence(p)[0]),0.)
        self.assertGreater(float(confidence(p)[1]),0.9)

    def test_calibration_uses_supplied_validation_targets(self):
        class Model:
            head=torch.nn.Linear(2,2)
            def history(self,x,m): return x
        m=Model()
        with torch.no_grad(): m.head.weight.zero_(); m.head.bias.fill_(4.)
        x=torch.ones(4,2); mask=torch.ones(4,1)
        calibrate(m,(x,mask,torch.ones(4,2)),'cpu')
        self.assertEqual(float(m.reliability_scores.max()),1.)
        calibrate(m,(x,mask,torch.zeros(4,2)),'cpu')
        self.assertEqual(float(m.reliability_scores.max()),0.)
