"""Where are eligible attacks lost, per target zone, and in which zone did the exposure happen?
DEVELOPMENT data only (select split, dev seed 100, the scratch development actors). usage: attrib.py MFDIR fold"""
import sys, json, collections
sys.path.insert(0, sys.argv[1])
import numpy as np, torch
torch.set_num_threads(1)
import mf_common as C, mf_train as T, mf_encoders as X, mf_bundles as B, mf_adapter as D
from mf_actor import decide
from mf_common import A, E, EV0, WORLD, M, cells
import heuristics as H
from eemarl.fusion.reliability import RecentError
fold = sys.argv[2]; SEED = 100
import os
DEV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dev_actors")   # written by dev_actors.py
cfg, _ = cells.config()
model, _ = X.load(fold, SEED, "cpu")
bank = M.HistoryBank(model, cells.data.W, "cpu")
bundles = B.fixed_bundles("select", fold, SEED, B.SELECT_BUNDLES, cfg)
ZN = {1: "DMZ", 2: "LAN", 3: "User", 4: "Admin", 0: "outside"}


def new():
    return collections.defaultdict(collections.Counter)


def track(env, info, rec):
    by = {s.key: s for s in env.streams}
    for r in info["streams"]:
        s = by[r["s"]]
        if r["exposed"] and s.spec.p1:
            rec[s.key] = ("same" if r["nz"] == s.spec.target else ("after_redirect" if r["followed"] else "upstream"), "dead_end" if (r["engaged"] and r["d"] in (3, 4) and not (s.spec.u[E.U_BURN, r["t"]] < cfg.beta * (1 - cfg.efficacy * env.score(s.spec.commands[r["t"]], r["d"])))) or not r["engaged"] else "engaged", r["t"])
        if s.spec.p1 and r["engaged"] and r["nz"] != s.spec.target and r["ag"] is not None:
            rec.setdefault(("transit_engaged", s.key), 0)
            rec[("transit_engaged", s.key)] += 1


def summarise(env, rec, out):
    for q in env.stream_stats():
        if not q["p1"]:
            continue
        sp = next(s.spec for s in env.streams if s.key == q["run"])
        z = ZN[sp.target]
        o = out[z]
        o["streams"] += 1
        o["protected"] += int(q["protected"])
        o["E1"] += q["dwell"]
        o["transit_engaged"] += rec.get(("transit_engaged", q["run"]), 0)
        if not q["protected"]:
            e = rec.get(q["run"])
            o["lost:" + ("unexposed" if e is None else f"exposed_{e[0]}_{e[1]}")] += 1


def roll_actor(arm):
    actor, *_ = T.build(T.ARMS[arm], model, SEED, "cpu", T.HP)
    actor.load_state_dict(torch.load(f"{DEV}/{arm}_{fold}_s{SEED}.pt", weights_only=False)["actor"]); actor.eval()
    rf = RecentError.from_actor(actor)
    out = new()
    with torch.no_grad():
        envs = [D.FrontAdapter(cfg, WORLD, rf).reset(b, [bank.table(s) for s in b.specs]) for b in bundles]
        recs = [dict() for _ in envs]
        live = [k for k, e in enumerate(envs) if not e.done]
        while live:
            n = len(live); L = [envs[k] for k in live]
            base, f, _ = actor.encode(*EV0.actor_tensors(L, "cpu"))
            order = torch.as_tensor(np.array([e.speaking_order() for e in L], np.int64))
            act, _, _ = decide(actor, base.reshape(n, A, -1), f.reshape(n, A, -1), order)
            for k, e, a in zip(live, L, act.numpy()):
                _, _, info, _ = e.step(a)
                track(e.env, info, recs[k])
            live = [k for k in live if not envs[k].done]
        for e, rec in zip(envs, recs):
            summarise(e.env, rec, out)
    return out


def roll_rule(rule_fn):
    env = D.Env(cfg, WORLD); rule = rule_fn(env); out = new()
    for b in bundles:
        env.reset(b.specs, b.offsets); rec = {}
        while not env.done:
            _, _, info = env.step(rule(env.view()))
            track(env, info, rec)
        summarise(env, rec, out)
    return out


def transit_stealth(env):
    """PRIVILEGED: as joint(current_goal), but a zone whose every current command belongs to an attack in TRANSIT
    (target elsewhere) answers ordinary, unless it is a lure partner for another zone."""
    base = H.JointAll(env, "current_goal")
    def rule(view):
        a = base(view).copy()
        per = collections.defaultdict(list)
        for s in env.active():
            z = s.pending if s.pending >= 0 else int(s.spec.positions[s.t])
            if z in E.ZONE_AGENT:
                per[E.ZONE_AGENT[z]].append(s)
        lure = any(int(x) in (3, 4) for x in a)
        for i, ss in per.items():
            if all(s.spec.target != E.AGENT_ZONE[i] and s.pending < 0 for s in ss) and not (lure and int(a[i]) in (2, 5)):
                a[i] = 0
        return a
    return rule


res = {"IPPO": roll_actor("IPPO"), "MAPPO_CF": roll_actor("MAPPO_CF"),
       "rule joint(current_goal)": roll_rule(lambda env: H.JointAll(env, "current_goal")),
       "rule joint + upstream stealth": roll_rule(transit_stealth)}
for k, out in res.items():
    tot = sum(o["streams"] for o in out.values()); pro = sum(o["protected"] for o in out.values()); e1 = sum(o["E1"] for o in out.values())
    print(f"\n{fold} {k}: P1 {pro / tot:.3f} (eligible streams {tot}), mean E1 of eligible streams {e1 / tot:.2f}")
    for z, o in sorted(out.items()):
        lost = {kk[5:]: v for kk, v in o.items() if kk.startswith("lost:")}
        print(f"   target {z:5s} n {o['streams']:3d} P1 {o['protected'] / o['streams']:.3f} E1 {o['E1'] / o['streams']:.2f} "
              f"engaged transit cmds/stream {o['transit_engaged'] / o['streams']:.2f}  lost: {lost}")
json.dump({k: {z: dict(o) for z, o in v.items()} for k, v in res.items()}, open(f"attrib_{fold}.json", "w"), indent=1)
