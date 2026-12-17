import sys; sys.path.insert(0,'.')
import numpy as np, itertools
from eemarl import cells
from eemarl.envs.env import EEMARLEnv, E
cfg,rules=cells.config(); P=cells.P
runs={}
for f in cells.folds():
    for s in("train","val","test"):
        for r in P.runs(f,s): runs.setdefault(r["id"],r)
env=EEMARLEnv(cfg,64,rules)
tr={}
for k,r in runs.items():
    L=[]
    for c,p in zip(r["commands"],r["positions"]):
        ag=E.ZONE_AGENT.get(E.POS_ID[p]); sc=[env.response_score(c,a) for a in range(6)]
        hi=max(sc[2],sc[5]); lo=max(sc[1],sc[3],sc[4])
        need_high=ag is not None and hi>lo+1e-9
        need_lure=ag is not None and not need_high and max(sc[3],sc[4])>sc[1]+1e-9     # lure is the only good cheap answer -> wants a partner with a high response
        L.append((ag,need_high,need_lure,tuple(a for a in range(6) if sc[a]>=max(sc)-1e-9)))
    tr[k]=L
sc_of={k:runs[k]["scenario"] for k in runs}
def stats(groups,rng,n=40,maxoff=8):
    both=diff=clash_same=0; tot=0; over={1:0,2:0}; needs=[]
    for g in groups:
        for _ in range(n):
            off=[0]+[int(rng.integers(0,maxoff+1)) for _ in g[1:]]
            T=max(o+len(tr[k]) for o,k in zip(off,g))
            for t in range(T):
                act=[tr[k][t-o] for o,k in zip(off,g) if 0<=t-o<len(tr[k]) and tr[k][t-o][0] is not None]
                if not act: continue
                tot+=1
                z={a[0] for a in act}
                both+=len(act)>=2; diff+=len(z)>=2
                for zz in z:
                    s=[set(a[3]) for a in act if a[0]==zz]
                    if len(s)>=2 and not set.intersection(*s): clash_same+=1; break
                # slots wanted: one per zone needing a high response; lure needs one high in ANOTHER zone
                hz={a[0] for a in act if a[1]}; lz={a[0] for a in act if a[2]}
                slots=len(hz)
                if lz and not (hz-lz if len(lz)==1 else hz): slots+=1
                needs.append(slots)
                for K in(1,2): over[K]+=slots>K
    return dict(ticks=tot,two_or_more_active=both/tot,different_zones=diff/tot,same_zone_conflict=clash_same/tot,over_K1=over[1]/tot,over_K2=over[2]/tot)
rng=np.random.default_rng(0)
ids=[k for k in runs if sc_of[k] in("S1","S3","S6")]
show=lambda n,g:print(f"{n:58s}",{k:(round(v,3) if k!="ticks" else v) for k,v in stats(g,rng).items()})
show("one attack (today)",[(k,) for k in ids])
for s in("S1","S3","S6"): show(f"path A: two copies of the same attack, {s}",[(k,k) for k in ids if sc_of[k]==s])
show("path A: two copies, all",[(k,k) for k in ids])
by={s:[k for k in ids if sc_of[k]==s] for s in("S1","S3","S6")}
show("same scenario, two different runs, all",[tuple(rng.choice(by[s],2,replace=False)) for s in by for _ in range(30)])
for a,b in itertools.combinations(("S1","S3","S6"),2):
    show(f"path D: two attacks from different scenarios {a}+{b}",[(str(rng.choice(by[a])),str(rng.choice(by[b]))) for _ in range(60)])
show("path D: three attacks S1+S3+S6",[tuple(str(rng.choice(by[s])) for s in("S1","S3","S6")) for _ in range(60)])
