"""Is 'which response engages the coming goal command' in the history? DEVELOPMENT data only.
Ridge probes h -> response score (one per response), fitted on the fold's TRAINING runs, scored on its SELECT runs'
goal commands; compared with what the development actors (seed 100) actually executed there.
usage: respprobe.py MFDIR P1DIR fold"""
import sys, collections
sys.path.insert(0, sys.argv[2]); sys.path.insert(0, sys.argv[1])
import p1_common as P                      # first: sys.path as the P1 study sets it
import numpy as np, torch
torch.set_num_threads(1)
import goal_probe as GP
import mf_train as T, mf_encoders as X, mf_bundles as B, mf_adapter as D
from mf_actor import decide
from mf_common import A, E, EV0, WORLD, M, cells
from eemarl.fusion.reliability import RecentError
fold, SEED = sys.argv[3], 100
import os
DEV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dev_actors")   # written by dev_actors.py
cfg, _ = cells.config()
model, _ = X.load(fold, SEED, "cpu")
bank = M.HistoryBank(model, cells.data.W, "cpu")
env = D.Env(cfg, WORLD)
ZN = {1: "DMZ", 2: "LAN", 3: "User"}


def rows(split):
    H, R, G, Z, F, K = [], [], [], [], [], []
    for run in GP.split_runs(fold, split):
        sp = P.spec_of(run, cfg)
        h, g, _ = GP.run_rows(bank, sp)
        first = np.flatnonzero(g)
        for t in range(sp.horizon):
            z = int(sp.positions[t])
            if z not in E.ZONE_AGENT:
                continue
            H.append(h[t]); G.append(bool(g[t])); Z.append(z); F.append(bool(len(first)) and t == first[0]); K.append(sp.target)
            R.append([cfg.efficacy * env.score(sp.commands[t], a) for a in range(E.N_ACTIONS)])
    return np.array(H), np.array(R), np.array(G), np.array(Z), np.array(F), np.array(K)


Htr, Rtr, Gtr, *_ = rows("train")
Hse, Rse, Gse, Zse, Fse, Kse = rows("select")
mu, sd = Htr.mean(0), Htr.std(0) + 1e-6
Xtr = np.c_[(Htr - mu) / sd, np.ones(len(Htr))]
Xse = np.c_[(Hse - mu) / sd, np.ones(len(Hse))]
W = np.linalg.solve(Xtr.T @ Xtr + 1.0 * np.eye(Xtr.shape[1]), Xtr.T @ Rtr)       # ridge, one column per response
pick = (Xse @ W).argmax(1)
const = int(Rtr[Gtr].mean(0).argmax())                                           # best single response on training goal commands
best = Rse.max(1)
got = Rse[np.arange(len(Rse)), pick]
print(f"{fold}: training commands {len(Htr)}, select commands {len(Hse)}; constant response on goal commands = {const}")
for zname, z in (("DMZ", 1), ("LAN", 2), ("User", 3)):
    for lab, m in (("goal commands", Gse & (Zse == z)), ("  first goal cmd", Fse & (Zse == z))):
        if m.sum():
            print(f"  {zname:4s} {lab:16s} n {m.sum():3d}: score of probe's pick {got[m].mean():.3f}, constant {Rse[m, const].mean():.3f}, best {best[m].mean():.3f}")

# what the development actors executed at counted goal commands (not redirected) of the select bundles
bundles = B.fixed_bundles("select", fold, SEED, B.SELECT_BUNDLES, cfg)
for arm in ("IPPO", "MAPPO_CF"):
    actor, *_ = T.build(T.ARMS[arm], model, SEED, "cpu", T.HP)
    actor.load_state_dict(torch.load(f"{DEV}/{arm}_{fold}_s{SEED}.pt", weights_only=False)["actor"]); actor.eval()
    rf = RecentError.from_actor(actor)
    acc = collections.defaultdict(list)
    with torch.no_grad():
        envs = [D.FrontAdapter(cfg, WORLD, rf).reset(b, [bank.table(s) for s in b.specs]) for b in bundles]
        live = [k for k, e in enumerate(envs) if not e.done]
        while live:
            n = len(live); L = [envs[k] for k in live]
            base, f, _ = actor.encode(*EV0.actor_tensors(L, "cpu"))
            order = torch.as_tensor(np.array([e.speaking_order() for e in L], np.int64))
            act, _, _ = decide(actor, base.reshape(n, A, -1), f.reshape(n, A, -1), order)
            for e, a in zip(L, act.numpy()):
                burned = {s.key: s.burned for s in e.env.streams}
                _, _, info, _ = e.step(a)
                by = {s.key: s for s in e.env.streams}
                for r in info["streams"]:
                    s = by[r["s"]]; sp = s.spec; t = r["t"]
                    if r["followed"] or not sp.p1 or burned[s.key] or not (sp.goal_cmd[t] and int(sp.positions[t]) == sp.target):
                        continue
                    sc = [cfg.efficacy * e.env.score(sp.commands[t], x) for x in range(E.N_ACTIONS)]
                    acc[ZN[sp.target]].append((sc[r["d"]], max(sc), float(r["engaged"])))
            live = [k for k in live if not envs[k].done]
    for z in ("DMZ", "LAN", "User"):
        v = np.array(acc[z])
        print(f"  {arm:8s} {z:4s} unexposed goal commands {len(v):4d}: score of executed response {v[:, 0].mean():.3f} (best {v[:, 1].mean():.3f}), engaged {v[:, 2].mean():.3f}")
