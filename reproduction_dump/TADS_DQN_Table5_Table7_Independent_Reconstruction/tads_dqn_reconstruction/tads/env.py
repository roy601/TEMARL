"""Offline defensive service-role simulation; no network or packet generation."""
import numpy as np
CLOSED, DECOY, REAL = 0, 1, 2

class Environment:
    def __init__(self, seed, steps=200, period=10):
        self.rng = np.random.default_rng(seed)
        self.steps, self.period = steps, period
        self.reset()
    def reset(self):
        self.state = np.zeros((5,5), dtype=np.int64)
        for j in range(5):
            order = self.rng.permutation(5)
            self.state[order[:2],j] = REAL
            self.state[order[2:4],j] = DECOY
        self.t = 0
        # Exogenous synthetic workload, shared by methods with the same seed.
        self.offered = self.rng.integers(0, 10001, size=(self.steps, 2, 5))
        self.traffic = self.load()
        return self.obs()
    def load(self):
        out = np.zeros((5,5), dtype=np.int64)
        if self.t < self.steps:
            out[[0,3],:] = self.offered[self.t]
        return out
    def obs(self):
        # 25 scalar roles, rather than 75 bits; Appendix A1 is ambiguous.
        return self.state.flatten().astype(np.float32)/2
    def trigger(self, dual=True):
        return self.t % self.period == 0 or (dual and np.any((self.state==REAL)&(self.traffic>=4000)))
    def actions(self, full=False):
        flat=self.state.ravel(); load=self.traffic.ravel()
        if full: return [(i,k) for i in range(25) for k in range(3)]
        # Assumed five hottest locations, two alternate roles each.
        indices=np.argsort(-load,kind='stable')[:5]
        return [(int(i),k) for i in indices for k in range(3) if k!=flat[i]]
    def propose(self, action):
        old=self.state; new=old.copy()
        if action is None: return new
        i,k=action; h,j=divmod(i,5); prior=new[h,j]
        if prior==k: return new
        # Preserve number of real replicas per service via role swap.
        if (prior==REAL)!=(k==REAL):
            candidates=np.flatnonzero(new[:,j]==k)
            if not len(candidates): return new
            if prior==REAL: other=min(candidates,key=lambda q:(self.traffic[q,j],q))
            else: other=max(candidates,key=lambda q:(self.traffic[q,j],-q))
            new[other,j]=prior
        new[h,j]=k
        return new
    def score(self,new,cost=True):
        indicator=np.choose(new,[0,1,-1]); intensity=np.minimum(self.traffic/4000,1)
        return float(.7*np.sum(intensity*indicator)-(.3 if cost else 0)*np.count_nonzero(new!=self.state))
    def step(self,action,cost=True):
        new=self.propose(action); reward=self.score(new,cost)
        switches=int(np.count_nonzero(new!=self.state)); active_added=int(np.count_nonzero((new!=CLOSED)&(self.state==CLOSED)))
        # Count synthetic offered units, not real packets. Closed units are not hits.
        counts={name:int(self.traffic[new==code].sum()) for name,code in [('closed',CLOSED),('decoy',DECOY),('real',REAL)]}
        counts.update(total=int(self.traffic.sum()),switches=switches,active_added=active_added,reward=reward)
        self.state=new; self.t+=1; self.traffic=self.load()
        return self.obs(),reward,self.t>=self.steps,counts
