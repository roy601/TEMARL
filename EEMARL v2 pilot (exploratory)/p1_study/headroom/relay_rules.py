"""Privileged hand rules on DEVELOPMENT data (a fold's training or select runs; never its evaluation runs).
How much P1 does deliberate lure relaying (lure now + a partner zone high now -> the NEXT command, a goal command,
is redirected out of the target zone) add, and how much of that needs a second honeypot (the partner)?
usage: relay_rules.py MFDIR fold split n_bundles"""
import sys, json, collections
sys.path.insert(0, sys.argv[1])
import numpy as np
import mf_common as C, mf_bundles as B, mf_adapter as D
from mf_common import WORLD, cells, E
import heuristics as H
from sim import HIGH, LURES

fold, split, nb = sys.argv[2], sys.argv[3], int(sys.argv[4])
assert split in ("train", "select")
cfg, _ = cells.config()
bundles = B.fixed_bundles(split, fold, 100, nb, cfg)
ADMIN = E.ZONE_AGENT[4]


def zone_now(s):
    return s.pending if s.pending >= 0 else int(s.spec.positions[s.t])


def counted(s, t, z=None):
    if t >= s.spec.horizon:
        return False
    z = int(s.spec.positions[t]) if z is None else z
    return bool(s.spec.goal_cmd[t]) and z == s.spec.target


class Relay:
    """base rule + relay. tau: lowest lure score used. provide: may make an idle honeypot the partner.
    know: 'next' (privileged: the next command is a counted goal command)."""

    def __init__(self, env, base, tau=0.5, provide=True, on_goal=False):
        self.env, self.base, self.tau, self.provide, self.on_goal = env, base, tau, provide, on_goal
        self.n = collections.Counter()

    def __call__(self, view):
        env, K = self.env, env_k
        a = self.base(view).copy()
        act = [s for s in env._stream_order(env.active())]
        zone = {s.key: zone_now(s) for s in act}
        by_ag = collections.defaultdict(list)
        for s in act:
            ag = E.ZONE_AGENT.get(zone[s.key])
            if ag is not None:
                by_ag[ag].append(s)
        goal_ag = {ag for ag, ss in by_ag.items() if any(counted(s, s.t, zone[s.key]) for s in ss)}
        cap = collections.Counter()
        for s in act:
            ag = E.ZONE_AGENT.get(zone[s.key])
            if ag is None or s.burned or not counted(s, s.t + 1):
                continue
            now_goal = counted(s, s.t, zone[s.key])
            if now_goal and not self.on_goal:
                continue
            if not now_goal and ag in goal_ag:          # this honeypot must answer another attack's goal command
                continue
            lab = s.spec.commands[s.t]
            sc = [env.score(lab, x) for x in range(6)]
            lure = max(LURES, key=lambda x: (sc[x], -x))
            if sc[lure] < self.tau or (now_goal and sc[lure] < max(sc) - 0.1):
                continue
            self.n["candidates"] += 1
            highs = [i for i in range(E.N_AGENTS) if int(a[i]) in HIGH]
            partners = [i for i in highs if i != ag and E.AGENT_ZONE[i] != s.spec.target and cap[i] < 1]
            if not partners:
                if not self.provide:
                    self.n["no_partner"] += 1
                    continue
                idle = [i for i in ([ADMIN] + list(range(E.N_AGENTS))) if i != ag and i not in by_ag
                        and E.AGENT_ZONE[i] != s.spec.target and int(a[i]) not in HIGH]
                if not idle or len(highs) >= K:
                    self.n["no_slot_or_idle"] += 1
                    continue
                p = idle[0]
                nxt = s.spec.commands[s.t + 1]
                a[p] = 2 if env.score(nxt, 2) >= env.score(nxt, 5) else 5
                partners = [p]
                self.n["partner_provided"] += 1
            cap[partners[0]] += 1
            a[ag] = lure
            self.n["relays"] += 1
        return a


def play(rule):
    rows, g = [], collections.Counter()
    for b in bundles:
        env.reset(b.specs, b.offsets)
        if hasattr(rule, "begin"):
            rule.begin()
        while not env.done:
            pre = {s.key: (s.t, zone_now(s)) for s in env.active()}
            _, _, info = env.step(rule(env.view()))
            by = {s.key: s for s in env.streams}
            for r in info["streams"]:
                s = by[r["s"]]
                if not s.spec.p1 or not bool(s.spec.goal_cmd[r["t"]]) or int(s.spec.positions[r["t"]]) != s.spec.target:
                    continue
                if r["followed"] and r["nz"] != s.spec.target:
                    g["redirected_away"] += 1
                elif r["followed"]:
                    g["redirected_INTO_target"] += 1
                elif r["engaged"]:
                    g["engaged"] += 1
                else:
                    g["missed"] += 1
        rows += env.stream_stats()
    el = [q for q in rows if q["p1"]]
    return {"P1": float(np.mean([q["protected"] for q in el])), "E1": float(np.mean([q["dwell"] for q in rows])),
            "exposed": float(np.mean([q["exposed"] for q in el])), "dead_end_exposures": float(np.mean([q["dead_end_exposures"] for q in rows])),
            "goal_commands": dict(g), "streams": len(el)}


env = D.Env(cfg, WORLD)
env_k = env.crules.k
base = lambda: H.JointAll(env, "current_goal")
res = {}
res["independent(current_goal)"] = play(H.Independent(env, "current_goal"))
res["joint(current_goal)"] = play(base())
for tau in (0.3, 0.5, 0.7):
    r = Relay(env, base(), tau=tau, provide=True)
    res[f"joint+relay tau{tau}"] = dict(play(r), counts=dict(r.n))
r = Relay(env, base(), tau=0.5, provide=True, on_goal=True)
res["joint+relay tau0.5 also on goal cmds"] = dict(play(r), counts=dict(r.n))
r = Relay(env, base(), tau=0.5, provide=False)
res["joint+relay tau0.5 NO partner provision"] = dict(play(r), counts=dict(r.n))
json.dump(res, open(f"rules_{fold}_{split}.json", "w"), indent=1)
for k, v in res.items():
    print(f"{fold} {split:6s} {k:42s} P1 {v['P1']:.3f}  E1 {v['E1']:.2f}  exposed {v['exposed']:.3f}  {v['goal_commands']}  {v.get('counts', '')}")
