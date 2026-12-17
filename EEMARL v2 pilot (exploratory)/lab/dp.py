"""Exact best-possible policy per recorded run (knows the run's commands and zones, NOT the random draws).
State = (t, burned, zone override from a handoff). Verified below against the real environment by simulation."""
import sys; sys.path.insert(0,'.')
import numpy as np
from collections import defaultdict
from eemarl import cells
from eemarl.envs.env import EEMARLEnv, E, run_episode
cfg,rules=cells.config(); P=cells.P
env0=EEMARLEnv(cfg,64,rules)
AG=E.N_AGENTS; HIGH=(2,5); LURE=(3,4); COST=env0.costs
runs={}
for f in cells.folds():
    for s in("train","val","test"):
        for r in P.runs(f,s): runs.setdefault(r["id"],r)
SPEC={k:cells.R.specs([r],1,1,cfg)[0] for k,r in runs.items()}
def solve(sp,w_e=1.,w_d=0.,w_x=0.,w_c=0.,w_ch=0.,L=0.,g=1.0,lures=True,partner_ok=True,dead=None,return_policy=False):
    """maximise sum of rewards - L*goal. Returns vector of expectations (obj,E1,P1,exposed,cost,lures,newtech)"""
    dead=rules.dead_end_exposure if dead is None else dead
    T=sp.horizon; beta=cfg.beta
    seen=set(); new=[]
    for c in sp.commands: new.append(bool(set(c)-seen)); seen|=set(c)
    score=[[env0.response_score(c,a) for a in range(6)] for c in sp.commands]
    # V[t][burned][pend] ; pend: -1 none, else agent idx ; chain flag = pend>=0
    nv=7
    V={}
    for b in(0,1):
        for p in range(-1,AG): V[(T,b,p)]=np.array([0,0,1,0,0,0,0.])   # P1=1 if never reached
    pol={}
    tgt=E.ZONE_AGENT.get(sp.target,None)
    for t in range(T-1,-1,-1):
        for b in(0,1):
            for p in range(-1,AG):
                ag=p if p>=0 else E.ZONE_AGENT.get(int(sp.positions[t]))
                zone_is_target=(ag is not None and ag==tgt) if p>=0 else (int(sp.positions[t])==sp.target)
                goal=bool(sp.goal_cmd[t]) and zone_is_target
                opts=[]
                if ag is None: opts=[(0,None)]
                else:
                    for d in range(6):
                        if d in LURE:
                            if not lures: continue
                            opts.append((d,None))
                            if partner_ok:
                                for q in range(AG):
                                    if q!=ag: opts.append((d,q))
                        else: opts.append((d,None))
                best=None
                for d,q in opts:
                    c=(COST[d] if ag is not None else 0.)+(COST[2] if q is not None else 0.)
                    rho=score[t][d] if (ag is not None and not b) else 0.
                    out=np.zeros(nv)
                    def nxt(nb,np_,eng,exp):
                        # returns value vector of this branch
                        if not eng and goal:
                            v=np.array([-L,0,0,0,0,0,0.])
                        else: v=g*V[(t+1,nb,np_)] if False else V[(t+1,nb,np_)].copy()
                        if not (not eng and goal): v=v*np.array([g,1,1,1,1,1,1])
                        r=w_e*eng+w_d*(eng and new[t])-w_x*exp+(w_ch if (eng and p>=0 and d in HIGH) else 0)
                        v=v+np.array([r,eng,0,exp,0,float(eng and d in LURE),float(eng and new[t])])
                        return v
                    pb=beta*(1-rho)
                    if rho>0:
                        if d in LURE and rules.lure_redirect:
                            if q is not None:
                                out+=rho*(pb*nxt(1,-1,1,1)+(1-pb)*nxt(0,q,1,0))
                            else:
                                pe=1-(1-pb)*(1-dead)
                                out+=rho*(pe*nxt(1,-1,1,1)+(1-pe)*nxt(0,-1,1,0))
                        else: out+=rho*(pb*nxt(1,-1,1,1)+(1-pb)*nxt(0,-1,1,0))
                    out+=(1-rho)*nxt(b,-1,0,0)
                    out[0]-=w_c*c; out[4]+=c
                    if best is None or out[0]>best[0][0]+1e-12: best=(out,(d,q,ag))
                V[(t,b,p)]=best[0]; pol[(t,b,p)]=best[1]
    r=V[(0,0,-1)]
    return (r,pol) if return_policy else r
class DPPolicy:
    def __init__(s,pol): s.pol=pol
    def __call__(s,env):
        a=np.zeros(AG,dtype=int); p=E.ZONE_AGENT[env.pending] if env.pending>=0 else -1
        d,q,ag=s.pol[(env.t,int(env.burned),p)]
        if ag is not None: a[ag]=d
        if q is not None: a[q]=2
        return a
PRIMARY29=[f["fold"] for f in cells.folds() if f["fold"] not in("S2","S3","S6")]
def table(name,ids=PRIMARY29,**kw):
    R={i:solve(SPEC[i],**kw) for i in ids}
    by=defaultdict(list)
    for i in ids: by[runs[i]["scenario"]].append(R[i])
    m=np.mean([R[i] for i in ids],0)
    s=" | ".join(f"{k}: E1 {np.mean(v,0)[1]:5.2f} P1 {np.mean(v,0)[2]:.3f}" for k,v in sorted(by.items()))
    print(f"{name:42s} ALL29 E1 {m[1]:6.2f} P1 {m[2]:.3f} exp {m[3]:.2f} cost {m[4]:5.1f} lure {m[5]:.2f} || {s}",flush=True)
    return R
if __name__=="__main__":
    # verification against the real environment
    rng_ok=[]
    for i in("3_ssh_apt","1_cron_pam","6_plugin","6_screensharing_binary"):
        for kw in(dict(w_e=0,L=1),dict(w_e=1,w_d=1,w_x=5,w_c=1,w_ch=1,L=10)):
            v,pol=solve(SPEC[i],return_policy=True,**kw)
            sp=cells.R.specs([runs[i]],99,4000,cfg); e=EEMARLEnv(cfg,64,rules)
            rr=[run_episode(e,x,DPPolicy(pol)) for x in sp]
            print("check",i,"DP E1 %.3f P1 %.3f exp %.3f cost %.2f"%(v[1],v[2],v[3],v[4]),"| sim E1 %.3f P1 %.3f exp %.3f cost %.2f"%tuple(np.mean([[r["dwell"],r["protected"],r["exposed"],r["cost"]] for r in rr],0)))
    eps=1e-6
    print("\nBEST POSSIBLE (known attack, unknown luck)")
    table("max P1 only",w_e=eps,L=1)
    table("max P1, no lures",w_e=eps,L=1,lures=False)
    table("max P1, lures without partner",w_e=eps,L=1,partner_ok=False)
    table("max P1, dead-end penalty 0",w_e=eps,L=1,partner_ok=False,dead=0.)
    table("max E1 only",w_e=1,L=0)
    print("\nREWARD-OPTIMAL under the current reward, with an added goal penalty L")
    for L in(0,1,2,5,10,20,50,100):
        table(f"current reward, L={L}",w_e=1,w_d=1,w_x=5,w_c=1,w_ch=1,L=L,g=0.99)
