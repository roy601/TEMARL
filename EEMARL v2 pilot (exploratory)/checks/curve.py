import sys,json; sys.path.insert(0,'.'); sys.path.insert(0,sys.argv[1])
import numpy as np
from pathlib import Path
from collections import defaultdict
import dp
from eemarl import cells
P=cells.P
kw=dict(w_e=1,w_d=1,w_x=5,w_c=1,w_ch=1,g=0.99)
opt={i:dp.solve(dp.SPEC[i],**kw) for i in dp.SPEC}
C=Path("results_standalone/cells")
arms=["allpos_MAPPO","allpos_IPPO","gru_MAPPO","gru_IPPO","lstm_MAPPO","lstm_IPPO","NoHistory_MAPPO","NoHistory_IPPO","allpos_concat_MAPPO"]
print("TRAINING vs VALIDATION vs best possible on the same runs (29 known-variant folds; val E1/P1 of the selected checkpoint)")
for arm in arms:
    by=defaultdict(list)
    for f in cells.folds():
        if f["fold"] in("S2","S3","S6"): continue
        otr=np.mean([opt[r["id"]][1] for r in P.runs(f,"train")]); ov=np.mean([opt[r["id"]][1:3] for r in P.runs(f,"val")],0)
        for s in range(10):
            p=C/arm/f["fold"]/f"s{s}"/"result.json"
            if not p.exists(): continue
            r=json.loads(p.read_text()); c=r["curve"]; d=r["diagnostics_last"]
            by[f["fold"][0]].append([c[-1]["train_E1"],otr,r["best_validation"]["E1"],ov[0],r["best_validation"]["P1"],ov[1],r["best_update"],d["entropy"],d["explained_variance"],c[0]["val_E1"],c[4]["val_E1"],c[-1]["val_E1"]])
    for k,v in sorted(by.items()):
        m=np.nanmean(v,0)
        print(f"{arm:20s} S{k} n={len(v):3d} trainE1 {m[0]:5.2f} (best possible {m[1]:5.2f}) | valE1 {m[2]:5.2f} ({m[3]:5.2f}) valP1 {m[4]:.3f} ({m[5]:.3f}) | best_upd {m[6]:.0f} entropy {m[7]:.3f} expl.var {m[8]:.2f} | val curve first/mid/last {m[9]:.2f}/{m[10]:.2f}/{m[11]:.2f}")
