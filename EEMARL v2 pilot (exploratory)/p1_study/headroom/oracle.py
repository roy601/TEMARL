"""On top of a development actor (seed 100): PRIVILEGED overrides at goal commands, DEVELOPMENT data (select split).
  none    : the actor alone
  answer  : at every unexposed goal command in its target zone, that honeypot executes the best response
  yield   : answer + if the best response is high and other zones already hold all K high slots without a goal
            command of their own, one of them answers ordinary (team slot hand-over)
Also: at DMZ goal commands of the actor alone, how often were both slots held by other zones?
usage: oracle.py MFDIR fold arm"""
import sys, collections
sys.path.insert(0, sys.argv[1])
import numpy as np, torch
torch.set_num_threads(1)
import mf_common as C, mf_train as T, mf_encoders as X, mf_bundles as B, mf_adapter as D
from mf_actor import decide
from mf_common import A, E, EV0, WORLD, M, cells
from eemarl.fusion.reliability import RecentError
from sim import HIGH
fold, arm, SEED = sys.argv[2], sys.argv[3], 100
import os
DEV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dev_actors")   # written by dev_actors.py
cfg, _ = cells.config()
model, _ = X.load(fold, SEED, "cpu")
bank = M.HistoryBank(model, cells.data.W, "cpu")
bundles = B.fixed_bundles("select", fold, SEED, B.SELECT_BUNDLES, cfg)
actor, *_ = T.build(T.ARMS[arm], model, SEED, "cpu", T.HP)
actor.load_state_dict(torch.load(f"{DEV}/{arm}_{fold}_s{SEED}.pt", weights_only=False)["actor"]); actor.eval()
rf = RecentError.from_actor(actor)
K = WORLD.k


def goal_now(env):
    """agent -> list of streams whose CURRENT command is an unexposed, not redirected goal command in the target."""
    out = collections.defaultdict(list)
    for s in env.active():
        if s.pending < 0 and not s.burned and s.spec.p1:
            z = int(s.spec.positions[s.t])
            if bool(s.spec.goal_cmd[s.t]) and z == s.spec.target and z in E.ZONE_AGENT:
                out[E.ZONE_AGENT[z]].append(s)
    return out


def run(mode):
    ct = collections.Counter()
    with torch.no_grad():
        envs = [D.FrontAdapter(cfg, WORLD, rf).reset(b, [bank.table(s) for s in b.specs]) for b in bundles]
        live = [k for k, e in enumerate(envs) if not e.done]
        while live:
            n = len(live); L = [envs[k] for k in live]
            base, f, _ = actor.encode(*EV0.actor_tensors(L, "cpu"))
            order = torch.as_tensor(np.array([e.speaking_order() for e in L], np.int64))
            act, _, _ = decide(actor, base.reshape(n, A, -1), f.reshape(n, A, -1), order)
            for e, a in zip(L, act.numpy()):
                a = a.copy()
                g = goal_now(e.env)
                for ag, ss in g.items():
                    sc = [e.env.score(ss[0].spec.commands[ss[0].t], x) for x in range(E.N_ACTIONS)]
                    b = int(np.argmax(sc))
                    others_high = [j for j in range(A) if j != ag and int(a[j]) in HIGH]
                    if E.AGENT_ZONE[ag] == 1:
                        ct["dmz_goal"] += 1
                        ct["dmz_goal_slots_full_by_others"] += int(len(others_high) >= K)
                        ct["dmz_goal_best_is_high"] += int(b in HIGH)
                        ct["dmz_goal_actor_best"] += int(sc[int(a[ag])] >= max(sc) - 1e-9)
                    if mode in ("answer", "yield"):
                        a[ag] = b
                        if mode == "yield" and b in HIGH and len(others_high) >= K:
                            free = [j for j in others_high if j not in g]
                            if free:
                                a[free[-1]] = 0
                                ct["yields"] += 1
                _, _, info, _ = e.step(a)
                ct["denied"] += info["denied"]
            live = [k for k in live if not envs[k].done]
    rows = [q for e in envs for q in e.env.stream_stats()]
    el = [q for q in rows if q["p1"]]
    return np.mean([q["protected"] for q in el]), np.mean([q["dwell"] for q in rows]), ct


for mode in ("none", "answer", "yield"):
    p1, e1, ct = run(mode)
    extra = ""
    if mode == "none":
        d = ct["dmz_goal"]
        extra = (f" | DMZ goal cmds {d}: actor chose best {ct['dmz_goal_actor_best'] / d:.2f}, best is high {ct['dmz_goal_best_is_high'] / d:.2f}, "
                 f"both slots held by other zones {ct['dmz_goal_slots_full_by_others'] / d:.2f}")
    print(f"{fold} {arm:8s} {mode:6s} P1 {p1:.3f} E1 {e1:.2f} denied {ct['denied']} yields {ct['yields']}{extra}", flush=True)
