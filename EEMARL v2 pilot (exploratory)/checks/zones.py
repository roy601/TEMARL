import sys; sys.path.insert(0,'.')
import numpy as np
from collections import Counter
from eemarl import cells
from eemarl.envs.env import EEMARLEnv
from eemarl.envs.env import E
cfg,rules=cells.config(); P=cells.P
runs={}
for f in cells.folds():
    for s in("train","val","test"):
        for r in P.runs(f,s): runs.setdefault(r["id"],r)
env=EEMARLEnv(cfg,64,rules)
ab={"Internet":".","Firewall":"f"}
print("positions:",E.POSITIONS,"agents",[E.POSITIONS[z] for z in E.AGENT_ZONE])
for rid,r in sorted(runs.items()):
    sp=cells.R.specs([r],1,1,cfg)[0]
    z="".join(ab.get(p,p[0]) for p in r["positions"])
    best="".join(str(int(np.argmax([env.response_score(c,a) for a in range(6)]))) for c in r["commands"])
    bv=[max(env.response_score(c,a) for a in range(6)) for c in r["commands"]]
    g="".join("G" if (sp.goal_cmd[i] and sp.positions[i]==sp.target) else ("g" if sp.goal_cmd[i] else "-") for i in range(sp.horizon))
    d=[i for i,p in enumerate(r["positions"]) if E.POS_ID[p] in E.ZONE_AGENT]
    print(f"{rid:30s} T={sp.horizon:2d} tgt={E.POSITIONS[sp.target]:6s} p1={int(sp.p1)} defended={len(d)} meanbest={np.mean(bv):.2f}\n    zone {z}\n    best {best}\n    goal {g}")
