"""Goal-command structure of the multi-front runs (data description only; no policy, no result)."""
import sys, collections
sys.path.insert(0, sys.argv[1])
import numpy as np
import mf_common as C, mf_folds as MF
from mf_common import E, cells
cfg, _ = cells.config()
meta = E.scenario_metadata(cfg.goals)
runs = MF.all_runs()
rows = []
for rid, r in sorted(runs.items()):
    sp = E.make_spec(r, np.random.default_rng(0), meta)
    pos = np.asarray(sp.positions); g = np.asarray(sp.goal_cmd, bool)
    counted = [t for t in range(sp.horizon) if g[t] and pos[t] == sp.target]
    if not sp.p1 or not counted:
        continue
    blocks, prev = [], None
    for t in counted:
        if prev is not None and t == prev + 1: blocks[-1] += 1
        else: blocks.append(1)
        prev = t
    first = counted[0]
    in_target_before = int(np.sum(pos[:first] == sp.target))
    zones_before = sorted(set(int(z) for z in pos[:first]))
    rows.append((rid, sp.scenario, sp.target, sp.horizon, len(counted), first, blocks, in_target_before, zones_before))
print("run scenario target horizon n_goal first_goal blocks(consecutive) cmds_in_target_before_first zones_before")
for x in rows: print(*x)
n = np.array([x[4] for x in rows]); print("\nruns", len(rows), "goal commands per run: median", np.median(n), "mean %.1f" % n.mean(), "min", n.min(), "max", n.max())
print("share of goal commands whose previous command is also a counted goal: %.2f" % (sum(sum(b - 1 for b in x[6]) for x in rows) / n.sum()))
print("first goal index median", np.median([x[5] for x in rows]), "; commands before first goal spent in target zone (median)", np.median([x[7] for x in rows]))
