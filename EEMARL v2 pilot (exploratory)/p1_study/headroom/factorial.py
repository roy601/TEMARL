"""Which part of team coordination carries P1 in the multi-front world? Privileged hand rules (current command and
its goal flag known), one part switched at a time. DEVELOPMENT data only. usage: factorial.py MFDIR fold split n"""
import sys, json, itertools
sys.path.insert(0, sys.argv[1])
import numpy as np
import mf_common as C, mf_bundles as B, mf_adapter as D
from mf_common import WORLD, cells
import heuristics as H
fold, split, nb = sys.argv[2], sys.argv[3], int(sys.argv[4])
assert split in ("train", "select")
cfg, _ = cells.config()
B.PURPOSE.setdefault("train", 74_000_000)   # this scratch process only: uniforms for training-run bundles
bundles = B.fixed_bundles(split, fold, 100, nb, cfg)
env = D.Env(cfg, WORLD)
out = {}
for slot, denied, partner in itertools.product(H.SLOT, H.DENIED, H.PARTNER):
    rule = H.Joint(env, "current_goal", slot, denied, partner)
    rows, ticks, binding = [], 0, 0
    for b in bundles:
        env.reset(b.specs, b.offsets)
        while not env.done:
            env.step(rule(env.view()))
        rows += env.stream_stats(); ticks += env.st["ticks"]; binding += env.st["budget_binding_ticks"]
    el = [q for q in rows if q["p1"]]
    out[f"{slot}/{denied}/{partner}"] = {"P1": float(np.mean([q["protected"] for q in el])), "E1": float(np.mean([q["dwell"] for q in rows])),
        "dead_end_exposures_per_stream": float(np.mean([q["dead_end_exposures"] for q in rows])), "budget_binding_share": binding / ticks}
for k, v in out.items():
    print(f"{fold} {split} {k:26s} P1 {v['P1']:.3f} E1 {v['E1']:.2f} dead-end exp/stream {v['dead_end_exposures_per_stream']:.3f} K binds {v['budget_binding_share']:.3f}")
json.dump(out, open(f"factorial_{fold}_{split}.json", "w"), indent=1)
