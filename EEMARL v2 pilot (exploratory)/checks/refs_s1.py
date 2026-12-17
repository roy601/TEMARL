import sys,json; sys.path.insert(0,'.'); sys.path.insert(0,sys.argv[1])
import numpy as np
import qmdp as Q, dp
from eemarl import cells
from eemarl.envs import gate as G
from eemarl.envs.env import EEMARLEnv, run_episode
cfg,rules=cells.config(); P=cells.P; R=cells.R
F=["3_ssh_apt","3_vnc_puppet","1_cron_pam","1_autostart_localaccount","6_macro_binary","6_plugin"]
FJ=json.load(open("results_standalone/gate/fixed_joints.json"))
kw=dict(w_e=1,w_d=1,w_x=5,w_c=1,w_ch=1,g=.99)
class Ideal:
    def __init__(s): s.p={}
    def __call__(s,env):
        k=env.spec.run_id
        if k not in s.p: s.p[k]=dp.DPPolicy(dp.solve(dp.SPEC[k],return_policy=True,**kw)[1])
        return s.p[k](env)
env=EEMARLEnv(cfg,64,rules); out={}
for f in F:
    fold=cells.fold_by_id(f); run=P.runs(fold,"val"); j=FJ[f]
    S200=R.specs(run,55_000_001,200,cfg); S0=cells.eval_specs(fold,"val",0,20,cfg)[0]; S1=cells.eval_specs(fold,"val",1,20,cfg)[0]
    pols={"ideal":Ideal(),"planner(training attacks only)":Q.Planner(fold,0.),"fixed chosen for E1":G.FixedJointPolicy(j["E1"]),"fixed chosen for P1":G.FixedJointPolicy(j["P1"])}
    for n,p in pols.items():
        row=[]
        for sp in(S200,S0,S1):
            r=[run_episode(env,x,p) for x in sp]; row+= [np.mean([q["dwell"] for q in r]),np.mean([q["protected"] for q in r])]
        out.setdefault(n,{})[f]=row; print("%-26s %-32s | 200 tapes E1 %5.2f P1 %.3f | official s0 %5.2f %.2f | official s1 %5.2f %.2f"%(f,n,*row),flush=True)
for n in out: print("MEAN 6 folds %-32s"%n,np.round(np.mean(list(out[n].values()),0),3))
json.dump(out,open(sys.argv[1]+"/refs_s1.json","w"))
