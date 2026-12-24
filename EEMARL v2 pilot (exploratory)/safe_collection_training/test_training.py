import copy
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import torch
import core as C

SMALL=dict(C.HP,budget=32,envs=2,rollout=4,epochs=1,minibatches=1,checks=2,select_bundles=2,eval_bundles=2)

def smoke(device):
    for arm in C.ARMS:
        with tempfile.TemporaryDirectory() as temp:
            a,b=Path(temp)/'direct',Path(temp)/'resumed';a.mkdir();b.mkdir()
            ident=dict(arm=arm,test='resume',device=device)
            direct=C.train(arm,0,0,device,SMALL,a,ident)
            assert C.train(arm,0,0,device,SMALL,b,ident,stop_updates=1) is None
            resumed=C.train(arm,0,0,device,SMALL,b,ident)
            for key in ('rows','summary','curves','steps','commands','selected_steps'):
                assert direct[key]==resumed[key],f'{arm} resume differs at {key}'
            x=torch.load(a/'actor.pt',map_location='cpu',weights_only=False)['actors']
            y=torch.load(b/'actor.pt',map_location='cpu',weights_only=False)['actors']
            assert all(torch.equal(x[k],y[k]) for k in x),'actor tensors differ'
    print(f'SMOKE PASS on {device}: both learners trained, evaluated and resumed identically',flush=True)

class TrainingTests(unittest.TestCase):
    def env(self):
        runs,_=C.corpus()
        ids=[r for r in runs if len(runs[r]['commands'])>=8][:3]
        return C.Mission([runs[r] for r in ids],0,C.WORLD)

    def test_same_initial_actors_and_exact_same_local_inputs(self):
        labels=C.vocabulary();a=C.Learner('MAPPO',0,labels,'cpu',SMALL);b=C.Learner('independent_IPPO',0,labels,'cpu',SMALL)
        self.assertTrue(all(torch.equal(v,b.actors.state_dict()[k]) for k,v in a.actors.state_dict().items()))
        x,central=a.features([self.env()]);y,ind=b.features([self.env()])
        self.assertTrue(torch.equal(x,y));self.assertTrue(torch.equal(ind,y))
        self.assertEqual(central.shape[-1]-ind.shape[-1],24)
        for i in range(4):self.assertTrue(torch.equal(a.actors[i](x[:,i]),b.actors[i](y[:,i])))

    def test_hidden_remote_state_does_not_reach_ippo_or_actor(self):
        labels=C.vocabulary();a=C.Learner('MAPPO',0,labels,'cpu',SMALL);b=C.Learner('independent_IPPO',0,labels,'cpu',SMALL)
        env=self.env();x,c=a.features([env]);_,local=b.features([env])
        env.streams[0]['exposed']=True;env.streams[0]['index']+=1
        xx,cc=a.features([env]);_,ll=b.features([env])
        self.assertTrue(torch.equal(x,xx));self.assertTrue(torch.equal(local,ll));self.assertFalse(torch.equal(c,cc))
        for i in range(4):self.assertTrue(torch.equal(a.actors[i](x[:,i]),a.actors[i](xx[:,i])))

    def test_future_labels_and_peer_history_do_not_leak(self):
        labels=C.vocabulary();env=self.env();l=C.Learner('independent_IPPO',0,labels,'cpu',SMALL)
        x,c=l.features([env])
        env.runs[0]['commands'][-1]['labels']=(labels[-1],)
        xx,cc=l.features([env])
        self.assertTrue(torch.equal(x,xx));self.assertTrue(torch.equal(c,cc))
        env.history[1].append((labels[0],))
        y,local=l.features([env])
        self.assertTrue(torch.equal(x[:,0],y[:,0]))
        self.assertTrue(torch.equal(c[:,0],local[:,0]))
        self.assertFalse(torch.equal(x[:,1],y[:,1]))

    def test_disjoint_actors_critics_optimizers_and_update(self):
        l=C.Learner('independent_IPPO',1,C.vocabulary(),'cpu',SMALL)
        for modules in (l.actors,l.critics):
            sets=[{p.data_ptr() for p in n.parameters()} for n in modules]
            self.assertTrue(all(not sets[i]&sets[j] for i in range(4) for j in range(i)))
        before=copy.deepcopy(l.state())
        l.ao[0].zero_grad();l.actors[0](l.features([self.env()])[0][:,0]).sum().backward();l.ao[0].step()
        for i in range(1,4):
            self.assertTrue(all(torch.equal(v,before['actors'][f'{i}.{k}']) for k,v in l.actors[i].state_dict().items()))
            self.assertEqual(l.ao[i].state_dict()['state'],{})
        self.assertTrue(all(torch.equal(v,before['critics'][k]) for k,v in l.critics.state_dict().items()))

    def test_gae_terminal_and_bootstrap(self):
        r=torch.tensor([[1.],[2.]]);d=torch.tensor([[0.],[1.]]);v=torch.zeros(2,1,4)
        a,ret=C.gae(r,d,v,torch.ones(1,4)*100,.5,1)
        self.assertTrue(torch.equal(ret,torch.ones_like(ret)*2))
        d.zero_();a,ret=C.gae(r,d,v,torch.ones(1,4)*4,.5,1)
        self.assertTrue(torch.equal(ret[1],torch.ones(1,4)*4))

    def test_proposed_actions_survive_environment_arbitration(self):
        e=self.env();acts=[C.Action(2)]*4
        _,_,_,info=e.step(acts)
        self.assertEqual([a.response for a in acts],[2]*4)
        self.assertEqual(sum(x in (2,5) for x in info['executed']),1)

    def test_no_messages_no_cf_and_disjoint_attack_splits(self):
        self.assertFalse(C.WORLD.messages);self.assertEqual(C.WORLD.k,1)
        for f in range(5):
            _,parts=C.split_data(f)
            self.assertFalse(set(parts['train'])&set(parts['select']))
            self.assertFalse(set(parts['train'])&set(parts['eval']))

    def test_training_resume_both_arms(self):smoke('cpu')

    def test_invalid_budget_and_empty_verifier(self):
        import pilot as P
        with self.assertRaises(ValueError):P.design(dict(SMALL,budget=33))
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(FileNotFoundError):P.verify(Path(temp))

    def test_complete_cell_and_corrupt_weight_detection(self):
        import pilot as P
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);d=P.design(SMALL);st=P.stack('cpu')
            P.cell(str(root),'independent_IPPO',0,0,d,st)
            P.validate(root,'independent_IPPO',0,0,d,st,True)
            path=P.folder(root,'independent_IPPO',0,0)/'actor.pt'
            with path.open('ab') as file:file.write(b'corrupt')
            with self.assertRaises(ValueError):P.validate(root,'independent_IPPO',0,0,d,st)

if __name__=='__main__':unittest.main()
