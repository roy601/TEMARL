"""Is teamwork worth anything with concurrent attacks? No training. Both rules know the next command (so prediction is not the issue);
LOCAL: every zone agent picks its own best response alone; the shared budget then cuts requests by the rotating rule.
TEAM : the four responses are chosen together under the same budget."""
import sys; sys.path.insert(0,'.'); sys.path.insert(0,sys.argv[1]); SC=sys.argv[1]; sys.argv=[sys.argv[0],SC]
import itertools, numpy as np
import qmdp as Q
from eemarl import cells
from eemarl.envs.env import E
cfg,rules=cells.config(); AG=4; HIGH=(2,5); LURE=(3,4); beta=cfg.beta; COST=Q.COST
runs=Q.dp.runs; sc={k:runs[k]["scenario"] for k in runs}
TAB={k:Q.Run(runs[k],0.) for k in runs if sc[k] in("S1","S3","S6")}
def qn(R,t,b,p,a): return R.Q(t,b,p,a)+float(COST[a].sum())
def episode(ids,offs,U,K,team):
    st=[dict(R=TAB[k],t=0,b=0,p=-1,done=False,e=0,goal=False,x=0) for k in ids]; tick=0; cost=0.; denied=0; rew=0.
    while not all(s["done"] for s in st):
        act=[s for s,o in zip(st,offs) if tick>=o and not s["done"]]
        z=[(s["p"] if s["p"]>=0 else E.ZONE_AGENT.get(int(s["R"].sp.positions[s["t"]]))) for s in act]
        zones=sorted({g for g in z if g is not None}); a=np.zeros(AG,int)
        if zones:
            if team:
                best=None; others=[g for g in range(AG) if g not in zones]
                for c in itertools.product(range(6),repeat=len(zones)):
                    for par in [None]+others:
                        v=np.zeros(AG,int); v[zones]=c
                        if par is not None: v[par]=2
                        if sum(int(x) in HIGH for x in v)>K: continue
                        q=sum(qn(s["R"],s["t"],s["b"],s["p"],v) for s in act)-COST[v].sum()
                        if best is None or q>best[0]+1e-9: best=(q,v)
                a=best[1]
            else:
                for g in zones:
                    mine=[s for s,gg in zip(act,z) if gg==g]; b=None
                    for c in range(6):
                        v=np.zeros(AG,int); v[g]=c; q=sum(qn(s["R"],s["t"],s["b"],s["p"],v) for s in mine)-COST[v].sum()
                        if b is None or q>b[0]+1e-9: b=(q,c)
                    a[g]=b[1]
        order=[(tick+j)%AG for j in range(AG)]; req=[i for i in order if int(a[i]) in HIGH]
        for i in req[K:]: a[i]=0; denied+=1
        cost+=COST[a].sum(); rew-=COST[a].sum()
        for s,g in zip(act,z):
            R=s["R"]; t=s["t"]; u=U[id(s["R"])][:,t] if False else s.setdefault("u",None)
            u=s["u"] if s["u"] is not None else None
            if u is None: s["u"]=U[ids.index(R.sp.run_id) if ids.count(R.sp.run_id)==1 else st.index(s)]
            u=s["u"][:,t]; d=int(a[g]) if g is not None else 0
            rho=R.sc[t][d] if (g is not None and not s["b"]) else 0.; eng=u[0]<rho; exp=False; w=-1
            if eng:
                exp=u[1]<beta*(1-rho)
                if d in LURE:
                    par=[i for i in range(AG) if i!=g and int(a[i]) in HIGH]
                    if par: w=par[min(int(u[3]*len(par)),len(par)-1)]
                    elif u[2]<rules.dead_end_exposure: exp=True
                rew+=1+float(R.new[t])+(1. if s["p"]>=0 and d in HIGH else 0.)
            if exp: s["b"]=1; w=-1; rew-=5; s["x"]=1
            tgt=E.ZONE_AGENT.get(R.sp.target)
            if not eng and bool(R.sp.goal_cmd[t]) and g is not None and g==tgt: s["goal"]=True
            s["e"]+=int(eng); s["p"]=w; s["t"]+=1
            if s["goal"] or s["t"]>=R.sp.horizon: s["done"]=True
        tick+=1
    return np.mean([s["e"] for s in st]),np.mean([not s["goal"] for s in st]),rew/len(st),cost/len(st),denied
def compare(name,groups,K,n=6,seed=0):
    rng=np.random.default_rng(seed); A=[];B=[]
    for g in groups:
        for _ in range(n):
            off=[0]+[int(rng.integers(0,9)) for _ in g[1:]]; U=[rng.random((4,64)) for _ in g]
            A.append(episode(list(g),off,U,K,False)); B.append(episode(list(g),off,U,K,True))
    A,B=np.mean(A,0),np.mean(B,0)
    print(f"{name:46s} K={K} | LOCAL E1 {A[0]:5.2f} P1 {A[1]:.3f} rew {A[2]:5.2f} denied {A[4]:.1f} | TEAM E1 {B[0]:5.2f} P1 {B[1]:.3f} rew {B[2]:5.2f} | gain E1 {B[0]-A[0]:+.2f} P1 {B[1]-A[1]:+.3f} reward {B[2]-A[2]:+.2f}",flush=True)
rng=np.random.default_rng(1); by={s:sorted(k for k in TAB if sc[k]==s) for s in("S1","S3","S6")}
one=[(k,) for s in by for k in by[s]]
compare("one attack (today)",one,2,10); compare("one attack",one,1,10)
for s in by: compare(f"same attack twice ({s})",[(k,k) for k in by[s]][:6],2); compare(f"same attack twice ({s})",[(k,k) for k in by[s]][:6],1)
for a,b in itertools.combinations(("S1","S3","S6"),2):
    G=[(str(rng.choice(by[a])),str(rng.choice(by[b]))) for _ in range(24)]
    for K in(2,1): compare(f"two different scenarios {a}+{b}",G,K)
G=[tuple(str(rng.choice(by[s])) for s in("S1","S3","S6")) for _ in range(24)]
for K in(2,1): compare("three different scenarios",G,K)
