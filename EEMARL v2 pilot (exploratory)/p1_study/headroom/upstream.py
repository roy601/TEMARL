"""Upper bound of the one cross-honeypot P1 channel: honeypots engaging attacks IN TRANSIT to another zone's target.
PRIVILEGED rules, DEVELOPMENT data only (training or select runs). usage: upstream.py MFDIR fold split n"""
import sys, collections
sys.path.insert(0, sys.argv[1])
import numpy as np
import mf_common as C, mf_bundles as B, mf_adapter as D
from mf_common import WORLD, cells, E
import heuristics as H
fold, split, nb = sys.argv[2], sys.argv[3], int(sys.argv[4])
assert split in ("train", "select")
cfg, _ = cells.config()
B.PURPOSE.setdefault("train", 74_000_000)   # this scratch process only: uniforms for training-run bundles
bundles = B.fixed_bundles(split, fold, 100, nb, cfg)
env = D.Env(cfg, WORLD)


def rule_with(theta):
    """joint(current_goal); a zone whose every current command is an attack in transit (not redirected, target
    elsewhere) answers its chosen response only if that response's score >= theta, else ordinary. theta None: base."""
    base = H.JointAll(env, "current_goal")
    def rule(view):
        a = base(view).copy()
        if theta is None:
            return a
        per = collections.defaultdict(list)
        for s in env.active():
            z = s.pending if s.pending >= 0 else int(s.spec.positions[s.t])
            if z in E.ZONE_AGENT:
                per[E.ZONE_AGENT[z]].append(s)
        lure = any(int(x) in (3, 4) for x in a)
        for i, ss in per.items():
            if lure and int(a[i]) in (2, 5):
                continue
            if all(s.spec.target != E.AGENT_ZONE[i] and s.pending < 0 for s in ss):
                if any(env.score(s.spec.commands[s.t], int(a[i])) < theta for s in ss):
                    a[i] = 0
        return a
    return rule


def play(rule):
    rows = []
    for b in bundles:
        env.reset(b.specs, b.offsets)
        while not env.done:
            env.step(rule(env.view()))
        rows += env.stream_stats()
    el = [q for q in rows if q["p1"]]
    lan = [q for q in el if q["run"].startswith("3_")]
    return np.mean([q["protected"] for q in el]), np.mean([q["dwell"] for q in rows]), np.mean([q["protected"] for q in lan]) if lan else float("nan"), len(el)


b0 = play(rule_with(None))
print(f"{fold} {split:6s} base joint(current_goal)       P1 {b0[0]:.3f} E1 {b0[1]:.2f} LAN-attack P1 {b0[2]:.3f} (eligible {b0[3]})")
for th in (2.0, 0.9, 0.8, 0.7, 0.5):
    r = play(rule_with(th))
    name = "no transit engagement" if th > 1 else f"transit engaged only if score>={th}"
    print(f"{fold} {split:6s} {name:30s} P1 {r[0]:.3f} ({r[0] - b0[0]:+.3f}) E1 {r[1]:.2f} ({r[1] - b0[1]:+.2f}) LAN-attack P1 {r[2]:.3f}")
