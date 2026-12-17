import json,glob,os
import numpy as np
from collections import defaultdict
LAB=os.path.dirname(os.path.abspath(__file__)); REPO="c:/Users/User/thesis_project_pev_V2/thesis_project_pev/thesis_project/EEMARL v.1/results_standalone/cells"
R=[json.load(open(f)) for f in glob.glob(LAB+"/out/*.json")]; R=[r for r in R if r["steps"]>=500000]
G=defaultdict(list)
for r in R:
    q=json.load(open(f"{REPO}/{r['arm']}/{r['fold']}/s{r['seed']}/result.json"))["best_validation"]
    b=max(r["curve"],key=lambda c:(c["E1"],c["P1"])); v=r["val"]
    G[(r["variant"],r["arm"],r["seed"])].append([b["E1"],b["P1"],q["E1"],q["P1"],v["E1"],v["P1"],v["cost"],v["lures"],r["curve"][0]["E1"],r["curve"][0]["P1"],r["train_greedy"]["E1"],r["train_greedy"]["P1"]])
print("SAME fold, seed and official random draws (20 repeats): pilot vs the real finished run | pilot on 200 fresh draws")
for k,v in sorted(G.items()):
    m=np.mean(v,0); print("%-8s %-16s s%d folds %d | pilot E1 %5.2f P1 %.3f  vs real run E1 %5.2f P1 %.3f | 200 draws: E1 %5.2f P1 %.3f cost %.1f lures %.1f | first check E1 %.2f P1 %.2f | on training attacks E1 %.2f P1 %.2f"%(*k,len(v),*m))
