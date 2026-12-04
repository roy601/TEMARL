# -*- coding: utf-8 -*-
"""Development pilot (training and VALIDATION runs only; never test): does the learner train at all?
Prints a random K=2 policy's validation E1, the validation curve with policy entropy, and the most used
configurations. Used once before v1.0 was fixed (README "Development note").

    python checks/pilot.py camlds 409600
    python checks/pilot.py casinolimit 409600
"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import run_drdppo as R, drdppo_adapter as D, numpy as np, torch
world, steps = sys.argv[1], int(sys.argv[2])
torch.set_num_threads(1)
E, folds = R.load_world(world)
cfg, ms = R.RD.config(world)
fi = int(sys.argv[3]) if len(sys.argv) > 3 else next(i for i, f in enumerate(folds) if world == "casinolimit" or f.get("family") == "variant_held_out")
fold = folds[fi]
val = R.RD.specs(world, fold, "val", 0, cfg)
class Rand:
    def __init__(s): s.A = D.joint_actions(E, 2); s.r = np.random.default_rng(0)
    def __call__(s, env): return s.A[s.r.integers(len(s.A))].tolist()
print(fold["fold"], "val episodes", len(val), "random E1", R.CM.summary(R.CM.evaluate(Rand(), val, cfg, ms)))
t0 = time.time()
res = D.train(E, R.CM.evaluate, R.CM.summary, R.train_runs(world, fold), val, cfg, 0, steps, ms, n_checks=10)
print(f"{steps} steps in {time.time()-t0:.0f}s")
for c in res.curve: print(c)
pol = D.DRDPPOPolicy(E, res.actor_state, 2)
env = E.CommandEngagementEnv(cfg, ms); from collections import Counter; cnt = Counter()
for s in val[:40]:
    env.reset(s)
    while not env.done:
        a = pol(env); cnt[tuple(a)] += 1; env.step(a)
print("most used configs", cnt.most_common(5), "actions", E.ACTIONS)
