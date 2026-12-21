# -*- coding: utf-8 -*-
"""Which advantage gives PPO the best policy gradient in the three-attack world? (before the protocol is locked)

Engineering check on TRAINING runs only. It compares gradient estimators at the SAME policy; it does not compare
trained arms and reads neither select nor evaluation runs for any number it reports.

  python audit_credit.py path  --fold MF1 --seed 0 --updates 60 --at 5 20 60    one training path (actor trained
        with GAE and the central critic; a central and a local critic both learn from the same rollouts), saved
        at the chosen updates
  python audit_credit.py grade --fold MF1 --seed 0 --at 20 --rollouts 40       gradients of every estimator on
        the same independent rollouts of that saved policy
  python audit_credit.py table                                                  all graded snapshots

For each estimator, g_k is the first PPO gradient of rollout k (advantage normalised per batch, as in training).
  repeat   mean cosine between gradients of different rollouts = share of one gradient that is signal
  agree    cosine between the estimator's mean gradient and the mean gradient of the unbiased reference
           (lambda = 1, full returns to the end of the bundle), corrected for the noise left in both means
  useful   agree x sqrt(repeat): expected cosine between ONE batch gradient and the true direction (higher is
           better; this is what a PPO update gets)
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch

import mf_bundles as B
import mf_encoders as X
import mf_train as T
from eemarl.fusion.reliability import RecentError
from mf_adapter import CENTRAL_CRITIC_DIM, LOCAL_CRITIC_DIM
from mf_common import A, AD, H_DIM, HERE, M, N_SLOTS, cells, paths, trainer
from mf_rollout import VecFronts, advantages, collect, update_inputs

OUT = X.HOME / "audit"                               # snapshots (weights, stay on this computer)
GRADES = HERE / "audit"                              # graded numbers (kept with the code)
_H = AD.GLOBAL2_DIM
_I = _H + N_SLOTS * H_DIM
_L = _I + A
_M = _L + AD.LOCAL2_DIM - A


def local_rows(c):
    """The local critic's row, cut out of a central row (which contains it)."""
    return np.concatenate([c[..., _I:_L], c[..., _L:_M], c[..., _H:_I], c[..., _M:]], -1)


def as_local(b, cf):
    return dict(b, critic=local_rows(b["critic"])), dict(cf, row=[None if r is None else local_rows(r) for r in cf["row"]])


def setup(fold, seed, hp, stream):
    model, _ = X.load(fold, seed, "cpu")
    cfg, _ = cells.config()
    actor, critic, opt_a, opt_c, vn = T.build(T.ARMS["MAPPO"], model, seed, "cpu", hp)
    torch.manual_seed(seed + 77)
    local = M.Critic(LOCAL_CRITIC_DIM)
    opt_l = torch.optim.Adam(local.parameters(), lr=hp["lr"], eps=1e-5)
    bank = M.HistoryBank(model, cells.data.W, "cpu")
    source = B.TrainBundles(fold, stream, cfg, bank, trainer.BORROWED_SHARE)
    vec = VecFronts(hp["n_envs"], cfg, source, RecentError.from_actor(actor))
    return actor, critic, opt_a, opt_c, vn, local, opt_l, M.ValueNorm(), vec


def fit_critic(critic, opt, vn, b, ret, old, hp):
    """The critic half of mf_train.ppo_update."""
    N = ret.size
    R = torch.as_tensor(ret.reshape(N))
    trainer.update_value_scale(critic, opt, vn, R)
    v_old = torch.as_tensor(np.asarray(vn.normalize(old.reshape(N)), np.float32))
    target = torch.as_tensor(np.asarray(vn.normalize(R.numpy()), np.float32))
    C = torch.as_tensor(b["critic"][:-1].reshape(N, -1))
    for _ in range(hp["ppo_epochs"]):
        v = critic(C)
        vc = v_old + torch.clamp(v - v_old, -hp["clip"], hp["clip"])
        h = lambda x: torch.nn.functional.huber_loss(x, target, delta=hp["huber_delta"], reduction="none")
        loss = torch.max(h(v), h(vc)).mean()
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(critic.parameters(), hp["max_grad_norm"])
        opt.step()


def snap_path(fold, seed, upd):
    return OUT / f"{fold}_s{seed}_u{upd}.pt"


def path(a):
    hp = dict(T.HP)
    actor, critic, opt_a, opt_c, vn, local, opt_l, vl, vec = setup(a.fold, a.seed, hp, a.seed)
    torch.manual_seed(T.ROLLOUT_SEED + a.seed)
    OUT.mkdir(parents=True, exist_ok=True)
    budget, t0 = T.BUDGET, time.time()
    for upd in range(1, max(a.at) + 1):
        ticks = (upd - 1) * hp["n_envs"] * hp["rollout_len"]
        vec.set_cost_factor(T.progress(ticks, budget))
        b, cf, fin, _ = collect(actor, vec, hp["rollout_len"], True, False, "cpu")
        if upd in a.at:
            torch.save({"actor": actor.state_dict(), "central": critic.state_dict(), "local": local.state_dict(),
                        "vn": vars(vn), "vl": vars(vl), "cost": T.progress(ticks, budget)}, snap_path(a.fold, a.seed, upd))
            e1 = np.mean([s["dwell"] for r in fin for s in r["streams"]])
            p1 = np.mean([s["protected"] for r in fin for s in r["streams"]])
            print(f"{a.fold} s{a.seed} saved update {upd}: training E1 {e1:.2f} P1 {p1:.2f} ({time.time() - t0:.0f}s)", flush=True)
        bl, _ = as_local(b, cf)
        _, ret_l, old_l, _ = advantages("gae", bl, cf, local, vl, hp, "cpu")
        adv, ret, old, _ = advantages("gae", b, cf, critic, vn, hp, "cpu")
        T.ppo_update(actor, critic, opt_a, opt_c, vn, b, adv, ret, old, hp,
                     T.entropy_coefficient(ticks, budget, hp["entropy_coef"]), "cpu")
        fit_critic(local, opt_l, vl, bl, ret_l, old_l, hp)


def estimators(b, cf, critic, vn, local, vl, hp):
    """name -> advantage array, all from the same rollout."""
    out = {}
    bl, cl = as_local(b, cf)
    for tag, bb, cc, net, v in (("central", b, cf, critic, vn), ("local", bl, cl, local, vl)):
        gae, _, val, _ = advantages("gae", bb, cc, net, v, hp, "cpu")
        td, _, _, _ = advantages("td", bb, cc, net, v, hp, "cpu")
        c, _, _, _ = advantages("cf", bb, cc, net, v, hp, "cpu")
        out[f"gae {tag}"], out[f"td {tag}"], out[f"cf {tag}"] = gae, td, c
        for lam in (0.5, 0.8):                       # counterfactual first step + lambda tail of later TD errors
            tail = np.zeros_like(td)                 # discounted later TD errors of the same bundle
            for t in reversed(range(len(td) - 1)):
                tail[t] = hp["gamma"] * lam * (1 - b["done"][t])[:, None] * (td[t + 1] + tail[t + 1])
            out[f"cf+tail{lam} {tag}"] = c + tail
    out["reference lambda=1"] = advantages("gae", b, cf, critic, vn, dict(hp, gae_lambda=1.0), "cpu")[0]
    return out


def grade(a):
    hp = dict(T.HP, rollout_len=a.ticks)
    for upd in a.at:
        t0 = time.time()
        actor, critic, _, _, vn, local, _, vl, vec = setup(a.fold, a.seed, hp, 10_000 + a.seed)
        s = torch.load(snap_path(a.fold, a.seed, upd), weights_only=False)
        actor.load_state_dict(s["actor"])
        critic.load_state_dict(s["central"])
        local.load_state_dict(s["local"])
        vn.__dict__.update(s["vn"])
        vl.__dict__.update(s["vl"])
        vec.set_cost_factor(s["cost"])
        torch.manual_seed(123)
        collect(actor, vec, 40, True, False, "cpu")               # leave the common start of all bundles
        G, params = {}, [p for p in actor.parameters() if p.requires_grad]
        for _ in range(a.rollouts):
            b, cf, _, _ = collect(actor, vec, hp["rollout_len"], True, True, "cpu")
            est = estimators(b, cf, critic, vn, local, vl, hp)
            n = est["gae central"].size
            x = update_inputs(b, slice(0, hp["rollout_len"]), "cpu")
            lp = torch.log_softmax(actor(*x, heard=torch.as_tensor(b["heard"].reshape(n, -1))), -1)
            lp = lp.gather(-1, torch.as_tensor(b["act"].reshape(n, 1))).squeeze(-1)
            for k, name in enumerate(est):
                v = torch.as_tensor(est[name].reshape(n).astype(np.float32))
                v = (v - v.mean()) / (v.std() + 1e-8)
                g = torch.autograd.grad((lp * v).mean(), params, retain_graph=k + 1 < len(est))
                G.setdefault(name, []).append(torch.cat([q.reshape(-1) for q in g]).numpy())
        res = score({k: np.stack(v) for k, v in G.items()})
        paths.write_json(GRADES / f"grade_{a.fold}_s{a.seed}_u{upd}.json", {"rollouts": a.rollouts, "ticks": a.ticks, "res": res})
        print(f"{a.fold} s{a.seed} u{upd} graded ({time.time() - t0:.0f}s)", flush=True)


def score(G):
    """repeat / agree / useful per estimator, from unbiased inner products (pairs of different rollouts only)."""
    n = len(next(iter(G.values())))
    ref = G["reference lambda=1"]

    def cross(x, y):                                 # estimate of <E x, E y> without the same-rollout noise term
        S = x @ y.T
        return (S.sum() - np.trace(S)) / (n * (n - 1))
    out = {}
    rr = cross(ref, ref)
    for k, g in G.items():
        gg, power = cross(g, g), float((g * g).sum(1).mean())
        rep = gg / power
        agree = cross(g, ref) / np.sqrt(gg * rr) if gg > 0 and rr > 0 else None
        out[k] = {"repeat": float(rep), "agree": None if agree is None else float(agree),
                  "useful": None if agree is None else float(cross(g, ref) / np.sqrt(power * rr))}
    return out


def table(a):
    files = sorted(GRADES.glob("grade_*.json"), key=lambda f: (f.stem.split("_")[1], int(f.stem.split("_u")[1])))
    data = {f.stem[6:]: json.loads(f.read_text())["res"] for f in files}
    names = list(next(iter(data.values())))
    print("snapshots:", ", ".join(data))
    for m in ("useful", "repeat", "agree"):
        print(f"\n{m}")
        for k in names:
            v = [d[k][m] for d in data.values()]
            print(f"  {k:22s} " + " ".join("   -  " if x is None else f"{x:6.3f}" for x in v)
                  + f"   mean {np.mean([x for x in v if x is not None]):.3f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("path", "grade", "table"))
    ap.add_argument("--fold", default="MF1")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--at", type=int, nargs="+", default=[5, 20, 60])
    ap.add_argument("--rollouts", type=int, default=40)
    ap.add_argument("--ticks", type=int, default=T.HP["rollout_len"])
    ap.add_argument("--threads", type=int, default=2)
    args = ap.parse_args()
    torch.set_num_threads(args.threads)
    {"path": path, "grade": grade, "table": table}[args.cmd](args)
