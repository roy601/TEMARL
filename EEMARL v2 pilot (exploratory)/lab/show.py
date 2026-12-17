import json,glob,os
from collections import defaultdict
import numpy as np
LAB=os.path.dirname(os.path.abspath(__file__)); REPO="c:/Users/User/thesis_project_pev_V2/thesis_project_pev/thesis_project/EEMARL v.1/results_standalone/cells"
R=[json.load(open(f)) for f in glob.glob(LAB+"/out/*.json")]
R=[r for r in R if r["steps"]>=500000]
def base(arm,f):      # real full runs (2M steps, 10 seeds), validation
    v=[]
    for s in range(10):
        p=f"{REPO}/{arm}/{f}/s{s}/counterfactual_val.json"
        if os.path.exists(p):
            d=json.load(open(p))["summaries"]["dynamic"]; v.append([d["E1"],d["P1"],d["cost"],d["reward"]])
    return np.mean(v,0)
print("%-26s %-18s s %-7s | val E1   P1   cost  rew  lures | imitation only E1/P1 | train greedy E1/P1 | REAL 2M run same fold E1/P1"%("fold","arm","variant"))
for r in sorted(R,key=lambda r:(r["variant"],r["fold"],r["arm"],r["seed"])):
    v=r["val"]; c0=r["curve"][0]; b=base(r["arm"],r["fold"])
    print("%-26s %-18s %d %-7s | %5.2f %.3f %5.2f %5.2f %4.1f | %5.2f %.2f%s | %5.2f %.3f | %5.2f %.3f"%(r["fold"],r["arm"],r["seed"],r["variant"],v["E1"],v["P1"],v["cost"],v["reward"],v["lures"],c0["E1"],c0["P1"]," (u0)" if c0["u"]==0 else "     ",r["train_greedy"]["E1"],r["train_greedy"]["P1"],b[0],b[1]))
