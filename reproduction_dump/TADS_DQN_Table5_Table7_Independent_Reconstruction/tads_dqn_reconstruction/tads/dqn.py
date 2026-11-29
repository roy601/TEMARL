import numpy as np
import torch
from torch import nn
from .env import Environment

def network(n):
    return nn.Sequential(nn.Linear(25,256),nn.ReLU(),nn.Linear(256,128),nn.ReLU(),nn.Linear(128,n))

class DQN:
    def __init__(self,seed,full=False,per=True):
        torch.manual_seed(seed); self.rng=np.random.default_rng(seed); self.full=full; self.per=per
        self.model=network(75 if full else 10); self.target=network(75 if full else 10); self.target.load_state_dict(self.model.state_dict())
        self.opt=torch.optim.Adam(self.model.parameters(),lr=1e-4)
        self.buffer=[]; self.prior=np.zeros(10000); self.pos=0; self.updates=0
    def choose(self,obs,eps=0):
        if self.rng.random()<eps: return int(self.rng.integers(75 if self.full else 10))
        with torch.no_grad(): return int(self.model(torch.from_numpy(obs)).argmax().item())
    def remember(self,transition):
        p=max(1.,float(self.prior[:len(self.buffer)].max(initial=0)))
        if len(self.buffer)<10000: self.buffer.append(transition)
        else: self.buffer[self.pos]=transition
        self.prior[self.pos]=p; self.pos=(self.pos+1)%10000
    def learn(self,beta):
        n=len(self.buffer)
        if n<32: return None
        probs=self.prior[:n]**.6 if self.per else np.ones(n); probs/=probs.sum()
        ids=self.rng.choice(n,32,p=probs,replace=True)
        s,a,r,ns,d=zip(*(self.buffer[i] for i in ids))
        s,ns=torch.from_numpy(np.stack(s)),torch.from_numpy(np.stack(ns)); a=torch.tensor(a); r=torch.tensor(r,dtype=torch.float32); d=torch.tensor(d,dtype=torch.float32)
        with torch.no_grad(): y=r+.99*(1-d)*self.target(ns).max(1).values
        td=y-self.model(s).gather(1,a[:,None]).squeeze(1)
        w=(n*probs[ids])**(-beta) if self.per else np.ones(32); w/=w.max()
        loss=(torch.tensor(w,dtype=torch.float32)*td.square()).mean(); self.opt.zero_grad(); loss.backward(); self.opt.step()
        self.prior[ids]=td.detach().abs().numpy()+1e-6
        self.updates+=1
        if self.updates%100==0: self.target.load_state_dict(self.model.state_dict())
        return float(loss.detach())
    def train(self,seed,epochs,steps,dual=True,cost=True):
        count=0; last=None
        for ep in range(epochs):
            env=Environment(seed+ep,steps)
            while env.t<steps:
                if not env.trigger(dual): env.step(None,cost); continue
                obs=env.obs(); a=self.choose(obs,max(.01,1-.99*count/5000)); ns,r,done,_=env.step(env.actions(self.full)[a],cost)
                # Accumulate skipped rewards and use next decision state (approximate decision-level MDP).
                while not done and not env.trigger(dual):
                    ns,rr,done,_=env.step(None,cost); r+=rr
                self.remember((obs,a,r,ns,done)); last=self.learn(min(1,.4+.6*(ep+1)/epochs)); count+=1
        return {'decisions':count,'gradient_updates':self.updates,'last_loss':last}
