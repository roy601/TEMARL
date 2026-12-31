"""Boundary checks and negative controls executed on the lab machine."""
import unittest
from bc import (A,D,E,H,LOCAL,CFG,PAIRS,teach,validate_samples,choose,gate_checks,logits,soften,
                Learners,runs,torch,np,SPEC)
from warm import coefficient,branches_by_action
from test_role import network,DummyEncoder
import audit


def row(u=0,e=5.,p=.25,c=.5):
    return dict(update=u,E1=e,P1=p,depth=6.,cost_per_engaged=c)


class WarmChecks(unittest.TestCase):
    def test_guard_and_tie(self):
        self.assertEqual(choose([row(),row(1,8,.229),row(2,9,c=.501),row(3)])['update'],0)
        self.assertEqual(choose([row(),row(2,6,.23),row(1,6,.23)])['update'],1)
        with self.assertRaises(ValueError):choose([row(1)])

    def test_relative_gate_both_sides(self):
        for k in ('E1','P1','depth','cost_per_engaged'):
            for sign in (-1,1):
                for delta,expected in [(.02,True),(.0201,False)]:
                    x=row();x[k]*=1+sign*delta
                    self.assertEqual(bool(gate_checks(x,row())[k]),expected)
        with self.assertRaises(ValueError):gate_checks(row(e=0),row())

    def test_schedule(self):
        self.assertEqual(SPEC['warmup'],10)
        self.assertEqual([coefficient(i,128) for i in (0,16,32,127)],[1.,.5,0.,0.])

    def test_train_only_and_six_pairs(self):
        self.assertEqual(len(set(PAIRS)),6)
        for f in CFG['folds']:
            self.assertFalse({r['id'] for r in runs(f,'train')}&{r['id'] for r in runs(f,'val')})
            with self.assertRaises(ValueError):runs(f,'test')

    def test_saved_local_tensor_reconstructs_labels_and_peer_invariance(self):
        env,_=network();xs=[];ys=[]
        while not env.done:
            x=env.local();y=teach(x,env.scorer)
            for i in range(A):
                changed=x.copy();changed[np.arange(A)!=i]=0
                self.assertEqual(teach(changed,env.scorer)[i],y[i])
            xs.append(x);ys.append(y);env.step(y)
        x,y=np.stack(xs),np.stack(ys)
        validate_samples(x,y,env.scorer)
        y[0,0]=(y[0,0]+1)%6
        with self.assertRaises(RuntimeError):validate_samples(x,y,env.scorer)

    def test_all_arms_are_bit_identical_at_clone_start(self):
        import tempfile
        from pathlib import Path
        from warm import start_actor
        from bc import pair,torch_save,identity
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);x=DummyEncoder()
            teach_net=Learners('v1_IPPO',0,'cpu',x)
            soften(teach_net.actors[0])
            torch_save(pair('S3',0,root)/'actor.pt',dict(actor=teach_net.actors.state_dict(),
                code=identity(),fold='S3',seed=0,encoder='example'))
            for a in CFG['arms']:
                net=Learners(a,0,'cpu',x)
                start=start_actor(net,'S3',0,dict(checkpoint_sha256='example'),root)
                self.assertTrue(all(not v.requires_grad for v in start.parameters()))
                self.assertTrue(all(torch.equal(t,net.actors.state_dict()[k]) for k,t in teach_net.actors.state_dict().items()))
                self.assertNotEqual(next(start.parameters()).data_ptr(),next(net.actors.parameters()).data_ptr())

    def test_actor_scale_preserves_order(self):
        a=Learners('v1_IPPO',0,'cpu',DummyEncoder()).actors[0]
        x=torch.randn(16,D);x[:,-1]=1
        before=logits(a,x).detach();soften(a);after=logits(a,x).detach()
        torch.testing.assert_close(after,.125*before,rtol=1e-5,atol=1e-7)
        self.assertTrue(torch.equal(before.argmax(1),after.argmax(1)))

    def test_credit_separated_for_ordinary_and_high(self):
        d=branches_by_action(dict(act=np.array([0,2,2]),immediate=np.array([0.,1.,-1.]),
                                  bootstrap=np.array([0.,2.,3.])))
        self.assertEqual(d['2']['immediate']['mean_abs'],1.)
        self.assertEqual(d['2']['bootstrap']['mean'],2.5)
        self.assertEqual(d['0']['bootstrap']['mean'],0.)
        self.assertIsNone(d['5']['bootstrap'])
