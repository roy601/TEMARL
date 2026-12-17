"""Deployable planner reference: plans on the TRAINING runs only, matches the commands seen so far, never reads the future."""
import sys; sys.path.insert(0,'.'); sys.path.insert(0,sys.argv[1])
import numpy as np
from collections import defaultdict
import dp
from eemarl import cells
from eemarl.envs.env import EEMARLEnv, E, run_episode
cfg,rules=cells.config(); P=cells.P; AG=4; HIGH=(2,5); LURE=(3,4)
env0=dp.env0; COST=env0.costs
def plan(sp,L=0.,g=0.99):
    """value tables V[t][b][p] and a function Q(t,p,joint) for an unexposed attacker"""
    r,pol=dp.solve(sp,w_e=1,w_d=1,w_x=5,w_c=1,w_ch=1,L=L,g=g,return_policy=True)
    return pol
class Run:
    def __init__(s,r,L):
        s.sp=cells.R.specs([r],1,1,cfg)[0]; s.cmds=[frozenset(c) for c in r["commands"]]; s.L=L; s._tables()
    def _tables(s):
        sp=s.sp; T=sp.horizon; beta=cfg.beta; g=.99; seen=set(); s.new=[]
        for c in sp.commands: s.new.append(bool(set(c)-seen)); seen|=set(c)
        s.sc=[[env0.response_score(c,a) for a in range(6)] for c in sp.commands]
        s.V=np.zeros((T+1,2,AG+1)); tgt=E.ZONE_AGENT.get(sp.target)
        s.pol=dp.solve(sp,w_e=1,w_d=1,w_x=5,w_c=1,w_ch=1,L=s.L,g=g,return_policy=True)[1]
        for t in range(T-1,-1,-1):
            for b in(0,1):
                for p in range(-1,AG):
                    d,q,ag=s.pol[(t,b,p)]; a=np.zeros(AG,int)
                    if ag is not None: a[ag]=d
                    if q is not None: a[q]=2
                    s.V[t,b,p]=s.Q(t,b,p,a)
    def Q(s,t,b,p,a):
        sp=s.sp; beta=cfg.beta; g=.99; tgt=E.ZONE_AGENT.get(sp.target)
        ag=p if p>=0 else E.ZONE_AGENT.get(int(sp.positions[t])); c=float(COST[a].sum())
        istgt=(ag==tgt) if p>=0 else int(sp.positions[t])==sp.target
        goal=bool(sp.goal_cmd[t]) and istgt
        d=int(a[ag]) if ag is not None else 0; rho=s.sc[t][d] if (ag is not None and not b) else 0.
        miss=-s.L if goal else g*s.V[t+1,b,-1]
        if rho<=0: return miss-c
        rw=1+float(s.new[t])+(1. if (p>=0 and d in HIGH) else 0.); pb=beta*(1-rho)
        if d in LURE:
            par=[i for i in range(AG) if i!=ag and int(a[i]) in HIGH]
            if par: ok=np.mean([s.V[t+1,0,q] for q in par]); pe=pb
            else: ok=s.V[t+1,0,-1]; pe=1-(1-pb)*(1-rules.dead_end_exposure)
        else: ok=s.V[t+1,0,-1]; pe=pb
        return rho*(rw+pe*(-5+g*s.V[t+1,1,-1])+(1-pe)*g*ok)+(1-rho)*miss-c
class Planner:
    def __init__(s,fold,L=0.,sharp=1.5): s.R=[Run(r,L) for r in P.runs(fold,"train")]; s.sharp=sharp
    def begin(s,env): s.h=[]
    def __call__(s,env):
        if env.t>0: s.h.append(frozenset(env.cur_cmd))
        p=E.ZONE_AGENT[env.pending] if env.pending>=0 else -1; b=0; H=[]
        for R in s.R:
            T=R.sp.horizon
            for pos in range(T):
                if not s.h:
                    if pos==0: H.append((R,0,1.0))
                    continue
                if pos==0: continue
                m=0
                while m<16 and m<len(s.h) and pos-1-m>=0 and R.cmds[pos-1-m]==s.h[-1-m]: m+=1
                if m: H.append((R,pos,np.exp(s.sharp*(m-0.25*abs(pos-env.t)*0))))
        if not H: return np.zeros(AG,int)
        w=np.array([x[2] for x in H]); keep=w>w.max()*1e-4; H=[h for h,k in zip(H,keep) if k]; w=w[keep]/w[keep].sum()
        cand={(0,0,0,0)}
        for R,pos,_ in H:
            d,q,ag=R.pol[(pos,b,p)]; a=[0]*AG
            if ag is not None: a[ag]=d
            if q is not None: a[q]=2
            cand.add(tuple(a))
        cl=list(cand)
        for x in cl:
            for y in cl:
                z=tuple(i if i else j for i,j in zip(x,y))
                if sum(v in HIGH for v in z)<=2: cand.add(z)
        best=max(sorted(cand),key=lambda a:sum(wi*R.Q(pos,b,p,np.array(a)) for (R,pos,_),wi in zip(H,w)))
        return np.array(best)
if __name__=="__main__":
    for L in(0.,10.,20.):
        by=defaultdict(list)
        for f in cells.folds():
            if f["fold"] in("S2","S3","S6"): continue
            sp,_=cells.eval_specs(f,"val",0,40,cfg); pl=Planner(f,L); env=EEMARLEnv(cfg,64,rules)
            for x in sp:
                r=run_episode(env,x,pl); by["S"+f["fold"][0]].append((r["dwell"],r["protected"],r["episode_reward"],r["cost"],r["exposed"],r["lure_engagements"]))
        for k,v in sorted(by.items()): print("L",L,k,len(v),dict(zip(("E1","P1","reward","cost","exposed","lures"),np.round(np.mean(v,0),3))),flush=True)
        print("L",L,"ALL 29 folds",dict(zip(("E1","P1","reward","cost","exposed","lures"),np.round(np.mean([x for v in by.values() for x in v],0),3))),flush=True)
