import json,sys
import numpy as np
from pathlib import Path
from collections import defaultdict
C=Path("results_standalone/cells")
def load(arm,split_prim=True):
    D=defaultdict(dict)
    for p in (C/arm).glob("*/s*/result.json"):
        f=p.parts[-3]
        if f in("S2","S3","S6"): continue
        r=json.loads(p.read_text()); D[f][r["seed"]]=r
    return D
a=load("allpos_MAPPO"); b=load("allpos_IPPO")
# 1) what could choosing the checkpoint by P1 give at most? (same saved checks, biased upward)
for arm in("allpos_MAPPO","allpos_IPPO","NoHistory_MAPPO","allpos_concat_MAPPO"):
    D=load(arm); cur=[];alt=[];altE=[];curE=[];hi=[]
    for f,S in D.items():
        for s,r in S.items():
            c=r["curve"]; m=max(x["val_E1"] for x in c); ok=[x for x in c if x["val_E1"]>=0.95*m]; k=max(ok,key=lambda x:(x["val_P1"] or 0,x["val_E1"]))
            cur.append(r["best_validation"]["P1"]);curE.append(r["best_validation"]["E1"]);alt.append(k["val_P1"]);altE.append(k["val_E1"]);hi.append(max(x["val_P1"] for x in c))
    print(arm,"now E1 %.3f P1 %.3f | P1-aware choice (E1>=95%%) E1 %.3f P1 %.3f | highest P1 of any check %.3f"%tuple(map(np.mean,(curE,cur,altE,alt,hi))))
# 2) how noisy is one validation P1 number, and how many folds x seeds does a pilot need?
d=[];w=[]
for f in a:
    x=[a[f][s]["best_validation"]["P1"]-b[f][s]["best_validation"]["P1"] for s in a[f]]; d.append(np.mean(x)); w.append(np.std(x,ddof=1))
print("paired P1 difference: sd across seeds inside a fold %.3f, sd across folds %.3f"%(np.mean(w),np.std(d,ddof=1)))
for nf,ns in((2,2),(6,2),(6,3),(9,3),(29,10)):
    se=np.sqrt(np.std(d,ddof=1)**2/nf+np.mean(w)**2/(nf*ns)); print(f"{nf} folds x {ns} seeds: smallest P1 change detectable (80% power) ~ {2.8*se:.3f}")
e=[]; we=[]
for f in a:
    x=[a[f][s]["best_validation"]["E1"]-b[f][s]["best_validation"]["E1"] for s in a[f]]; e.append(np.mean(x)); we.append(np.std(x,ddof=1))
for nf,ns in((2,2),(6,3),(29,10)):
    se=np.sqrt(np.std(e,ddof=1)**2/nf+np.mean(we)**2/(nf*ns)); print(f"{nf} folds x {ns} seeds: smallest E1 change detectable ~ {2.8*se:.2f}")
