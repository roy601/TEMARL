import json,glob,os,numpy as np
from collections import defaultdict
LAB=os.path.dirname(os.path.abspath(__file__)); d=defaultdict(lambda:defaultdict(list))
for f in glob.glob(LAB+"/out/*.json"):
    r=json.load(open(f))
    if r["steps"]<500000: continue
    d[(r["variant"],r["arm"])][r["fold"][0]].append((r["val"]["E1"],r["val"]["P1"],r["val"]["cost"],r["val"]["depth"]))
ref=json.load(open(LAB+"/../refs.json"))
for n,x in ref.items():
    for f,row in x.items(): d[("reference",n)][f[0]].append((row[0],row[1],np.nan,np.nan))
W={"1":18/29,"3":6/29,"6":5/29}
print("weighted like the 29 test runs (S1 18, S3 6, S6 5); 200 fresh draws, validation")
for k,v in sorted(d.items()):
    if set(v)!={"1","3","6"}: continue
    m={s:np.mean(v[s],0) for s in v}; w=sum(W[s]*m[s] for s in W)
    print("%-10s %-32s n=%2d | E1 %5.2f P1 %.3f cost %5.1f depth %4.1f | S1 %5.2f/%.3f S3 %5.2f/%.3f S6 %5.2f/%.3f"%(*k,sum(len(x) for x in v.values()),*w,*m["1"][:2],*m["3"][:2],*m["6"][:2]))
