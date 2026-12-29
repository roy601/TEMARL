# -*- coding: utf-8 -*-
"""EEMARL v3: replay check of the counterfactual credit's value part (development data; PLAN.md section 5.10).

Question. v3_stage4.collect adds the value part gamma*(V(s') - V(s'_cf)) of the counterfactual credit only where the
two branches' ATTACK STATE differs (mf_adapter.attack_state) and gives 0 where the `same_attacks` shortcut applies or
the attack states are equal. The critic's inputs can still differ there (the honeypot's executed-response memory, the
decoy log and burn posterior, the global state). Is the value part that the code leaves out real, and how large?

Method. One cell per (arm, fold) is trained exactly as v3_stage4.train_cell does (its own collect / advantages /
ppo_update, 0.3's values, the 0.3 cell's cost target c*, the Stage 3b start of the same computer; no checkpoint
evaluations). At updates CHECKS an instrumented copy of collect runs on 64 other training bundles x 128 ticks (own
predictor, own generator): every non-ordinary decision is replayed and both branches' critic inputs are built
(categories: shortcut / equal attack state / attack state differs). On a random sample (2%, at most 80 per category)
both branches are also played to the end 4 times with the current actor and the same random draws in both branches
(Monte Carlo): gamma*(G_real - G_cf) is the true difference that the critic's value part estimates. The check never
changes the training run (it uses its own bundles and generators); the Monte Carlo play never changes the check
rollout (--selftest).

  python v3_replay_check.py --selftest                      isolation and determinism of the Monte Carlo play
  python v3_replay_check.py --workers 4 --tag pc2           mappo_cf, ippo_cf x MF1, MF4 (seed 10) -> results/replay_check_<tag>
  python v3_replay_check.py --report --tag pc2              REPLAY_CHECK.md / .json only
  python v3_replay_check.py --tag devpc --v03-tag pc2       starts of results/stage3b_devpc, c* of results/stage4_v03_pc2
Not a study arm: nothing here enters Stage 4's or 4C's results.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

import v3_setup as V  # noqa: E402  first
import v3_stage4 as S4

VERSION = "EEMARL v3 replay check 0.1 (2026-12-29)"
HERE = Path(__file__).resolve().parent
CHECKS = (44, 170, 340)
CHECK_T = 128
CHECK_SEED = 777_000
CHECK_BUNDLE_OFFSET = 500                            # check bundles: training bundles of seed + 500
MC = {"p": 0.02, "cap": 80, "repeats": 4, "max_h": 400}
JOBS = (("mappo_cf", "MF1"), ("mappo_cf", "MF4"), ("ippo_cf", "MF1"), ("ippo_cf", "MF4"))
SEED = 10
CATS = ("shortcut", "equal_state", "differs")


def _sha_file(p):
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def code_identity():
    return V.world().paths.fingerprint({"stage4": S4.code_identity(), "replay": _sha_file(Path(__file__)),
                                        "version": VERSION})


def out_root(tag=""):
    return V.RESULTS / ("replay_check" + (f"_{tag}" if tag else ""))


def mc_return(actor, ad, feats, lam, c_target, gamma, seed, max_h=None):
    """Discounted sum of training rewards from the state after this tick (ad already stepped, feats already observed),
    the current actor sampling with its own seeded generator (the same seed in both branches: common draws)."""
    torch = S4._torch()
    gen = torch.Generator().manual_seed(int(seed))
    G, disc = 0.0, 1.0
    for _ in range(max_h or MC["max_h"]):
        if ad.done:
            break
        X, _, _ = feats.build(ad.env.view())
        with torch.no_grad():
            p = torch.softmax(actor(torch.as_tensor(np.asarray(X, np.float32))), -1)
            a = S4.sample(p, torch.rand((p.shape[0],), generator=gen)).numpy().astype(np.int64).tolist()
        r, d, info, _ = ad.step(a)
        cost, eng = float(info["cost"]), S4.engaged_of(info)
        G += disc * (r + cost + lam * c_target * eng - (1.0 + lam) * cost)
        disc *= gamma
        feats.observe(info)
        if d:
            break
    return G


def blocks(central, gdim):
    s3 = S4.S3()
    b = []
    o = gdim if central else 0
    if central:
        b.append(("global", 0, gdim))
    b += [("x.general", o, o + s3.O0), ("x.own_zone", o + s3.O0, o + s3.Z0), ("x.zones", o + s3.Z0, o + s3.S0),
          ("x.attacks", o + s3.S0, o + s3.M0), ("x.memory", o + s3.M0, o + s3.DIM)]
    return b


def check_rollout(actor, vec, T, central, lam, gen, c_target, gamma=0.99, mc=True, mc_seed=0):
    """S4.collect with every non-ordinary decision replayed and both branches' critic rows built; on a random sample
    of decisions (MC['p'], at most MC['cap'] per category) both branches are also played to the end MC['repeats'] times."""
    torch = S4._torch()
    s3, w = S4.S3(), S4.V.world()
    pick = np.random.default_rng(mc_seed)
    taken = {"shortcut": 0, "equal_state": 0, "differs": 0}
    pool = [w.MA.FrontAdapter(w.cfg, w.crules), w.MA.FrontAdapter(w.cfg, w.crules)]
    NE, A, D = len(vec.envs), s3.N_AG, s3.DIM
    rec = []                                         # one dict per non-ordinary decision
    own = []                                         # (own cost) of every decision, for the advantage comparison
    actor.eval()

    def features(k):
        X, _, teach = vec.feats[k].build(vec.envs[k].env.view())
        return X, teach

    feats_now = [features(k) for k in range(NE)]
    n_dec = 0
    for t in range(T):
        x = np.stack([feats_now[k][0] for k in range(NE)]).astype(np.float32)
        with torch.no_grad():
            lp = torch.log_softmax(actor(torch.as_tensor(x.reshape(NE * A, D))), -1)
            act = S4.sample(lp.exp(), torch.rand((NE * A,), generator=gen))
        a_all = act.numpy().reshape(NE, A).astype(np.int64)
        for k in range(NE):
            ad, a = vec.envs[k], a_all[k].tolist()
            now, arriving = ad.executed(list(a)), ad.arriving()
            pend = []
            for i in range(A):
                if a[i] == 0:
                    continue
                alt = list(a)
                alt[i] = 0
                short = bool(ad.same_attacks(now, ad.executed(alt), arriving))
                sh = vec.shadows[i].shadow_from(ad)
                r_cf, d_cf, info_cf, _ = sh.step(alt)
                team_cf = r_cf + float(info_cf["cost"]) + lam * c_target * S4.engaged_of(info_cf)
                pend.append((i, short, team_cf, w.MA.attack_state(sh.env), bool(d_cf), sh, info_cf))
            r, d, info, _ = ad.step(a)
            cost, eng = float(info["cost"]), S4.engaged_of(info)
            team = r + cost + lam * c_target * eng
            state = w.MA.attack_state(ad.env)
            oc = vec.costs[np.asarray(info["executed"], np.int64)]
            own.append(oc)
            n_dec += A
            rows_cf, mc_todo = {}, []
            for i, short, team_cf, state_cf, d_cf, sh, info_cf in pend:
                row = None
                cat = "shortcut" if short else ("equal_state" if state_cf == state else "differs")
                if not d_cf:
                    g = S4.fork(vec.feats[k])
                    g.observe(info_cf)
                    if mc and not d and taken[cat] < MC["cap"] and pick.random() < MC["p"]:
                        taken[cat] += 1
                        mc_todo.append((i, sh, S4.fork(g)))       # the branch's features before any build
                    Xc, _, _ = g.build(sh.env.view())
                    row = S4.critic_rows(sh, Xc, central)[i].astype(np.float32).copy()
                rows_cf[i] = (cat, team - team_cf, bool(d), d_cf, row, len(own) - 1)
            vec.feats[k].observe(info)
            mc_out = {}
            for i, sh, g0 in mc_todo:
                diffs = []
                for rep in range(MC["repeats"]):
                    sd = 10_000 * len(rec) + 100 * i + rep + 1_000_000 * mc_seed
                    g_real = mc_return(actor, pool[0].shadow_from(ad), S4.fork(vec.feats[k]), lam, c_target, gamma, sd)
                    g_cf = mc_return(actor, pool[1].shadow_from(sh), S4.fork(g0), lam, c_target, gamma, sd)
                    diffs.append(g_real - g_cf)
                mc_out[i] = diffs
            if d:
                vec.reset(k)
            feats_now[k] = features(k)
            nxt = S4.critic_rows(ad, feats_now[k][0], central).astype(np.float32)
            for i, (cat, gain, dd, d_cf, row, j) in rows_cf.items():
                rec.append({"cat": cat, "gain": gain, "d": dd, "d_cf": d_cf, "row_cf": row,
                            "row_real": nxt[i].copy(), "i": i, "own_at": j, "mc": mc_out.get(i)})
    return rec, np.asarray(own, np.float64), n_dec


def summarise(rec, own, n_dec, critic, vnorm, hp, lam, central, gdim):
    scale = (lambda v: np.asarray(vnorm.denormalize(v), np.float64)) if vnorm.debias > 0 else (lambda v: v)
    real = np.stack([r["row_real"] for r in rec])
    v_real = scale(S4._values(critic, real)) * np.asarray([0.0 if r["d"] else 1.0 for r in rec])
    live = [j for j, r in enumerate(rec) if r["row_cf"] is not None]
    v_cf = np.zeros(len(rec))
    if live:
        v_cf[live] = scale(S4._values(critic, np.stack([rec[j]["row_cf"] for j in live])))
    vp = hp["gamma"] * (v_real - v_cf)
    gain = np.asarray([r["gain"] for r in rec])
    cat = np.asarray([r["cat"] for r in rec])
    coded = gain + np.where(cat == "differs", vp, 0.0)
    full = gain + vp
    out = {"decisions": int(n_dec), "non_ordinary": len(rec)}
    for c in ("shortcut", "equal_state", "differs"):
        m = cat == c
        n = int(m.sum())
        e = {"n": n, "share_of_decisions": n / n_dec}
        if n:
            same_row = np.asarray([rec[j]["row_cf"] is not None and np.array_equal(rec[j]["row_cf"], rec[j]["row_real"])
                                   for j in np.flatnonzero(m)])
            e.update({"mean_abs_team_part": float(np.abs(gain[m]).mean()),
                      "max_abs_team_part": float(np.abs(gain[m]).max()),
                      "mean_abs_value_part": float(np.abs(vp[m]).mean()),
                      "p90_abs_value_part": float(np.quantile(np.abs(vp[m]), 0.9)),
                      "share_identical_critic_input": float(same_row.mean()),
                      "share_branch_done": float(np.mean([rec[j]["d_cf"] for j in np.flatnonzero(m)]))})
            diff_blocks = {}
            for name, lo, hi in blocks(central, gdim):
                dif = [rec[j]["row_cf"] is not None and not np.array_equal(rec[j]["row_cf"][lo:hi],
                                                                            rec[j]["row_real"][lo:hi])
                       for j in np.flatnonzero(m)]
                diff_blocks[name] = float(np.mean(dif))
            e["share_block_differs"] = diff_blocks
        out[c] = e
    # Monte Carlo truth on the sampled decisions: gamma x (G_real - G_cf), mean over the repeats
    out["mc"] = {}
    for c in ("shortcut", "equal_state", "differs"):
        js = [j for j in range(len(rec)) if rec[j]["cat"] == c and rec[j]["mc"] is not None]
        if len(js) < 3:
            out["mc"][c] = {"n": len(js)}
            continue
        mcd = np.asarray([np.mean(rec[j]["mc"]) for j in js]) * hp["gamma"]
        sem = np.asarray([np.std(rec[j]["mc"], ddof=1) / np.sqrt(len(rec[j]["mc"])) for j in js]) * hp["gamma"]
        cv = vp[js]
        out["mc"][c] = {"n": len(js), "corr_critic_mc": float(np.corrcoef(cv, mcd)[0, 1]) if np.std(cv) > 0 and
                        np.std(mcd) > 0 else None,
                        "slope_mc_on_critic": float(np.polyfit(cv, mcd, 1)[0]) if np.std(cv) > 0 else None,
                        "mean_mc": float(mcd.mean()), "mean_abs_mc": float(np.abs(mcd).mean()),
                        "mean_abs_critic": float(np.abs(cv).mean()), "mean_critic": float(cv.mean()),
                        "mean_sem_mc": float(sem.mean()),
                        "mean_abs_team_part": float(np.abs(gain[js]).mean()),
                        "mse_critic_vs_mc": float(np.mean((cv - mcd) ** 2)),
                        "mse_zero_vs_mc": float(np.mean(mcd ** 2))}
    # the training signal: credit of every decision (ordinary ones: 0 team credit) minus the own-cost term
    own_flat = own.reshape(-1)
    base = -(1.0 + lam) * own_flat
    c_coded, c_full = base.copy(), base.copy()
    idx = np.asarray([r["own_at"] * own.shape[1] + r["i"] for r in rec])
    c_coded[idx] += coded
    c_full[idx] += full
    nz = lambda v: (v - v.mean()) / (v.std() + 1e-8)
    out["advantage"] = {
        "corr_coded_full": float(np.corrcoef(c_coded, c_full)[0, 1]),
        "rel_rms_change_after_normalisation": float(np.sqrt(np.mean((nz(c_full) - nz(c_coded)) ** 2))),
        "share_sign_flip_where_coded_nonzero": float(np.mean(np.sign(coded[coded != 0]) != np.sign(full[coded != 0])))
        if (coded != 0).any() else None,
        "share_coded_zero_full_nonzero": float(np.mean((coded == 0) & (full != 0))),
        "corr_coded_full_non_ordinary": float(np.corrcoef(coded, full)[0, 1]),
        "mean_abs_coded_credit_non_ordinary": float(np.abs(coded).mean()),
        "mean_abs_dropped_part_non_ordinary": float(np.abs(full - coded).mean())}
    return out


def run_job(arm_name, fold, seed, tag, out_json, checks=CHECKS, v03_tag=None):
    torch = S4._torch()
    w = V.world()
    arm = S4.ARMS[arm_name]
    hp = S4.hp_of(False, arm_name)
    T, NE = hp["rollout_len"], hp["n_envs"]
    budget, per = S4.BUDGET, T * NE
    n_upd = budget // per
    vt = tag if v03_tag is None else v03_tag
    r03 = json.loads((V.RESULTS / ("stage4_v03" + (f"_{vt}" if vt else "")) / "cells" / arm_name / "w0.125" / fold /
                      f"s{seed}" / "result.json").read_text(encoding="utf-8"))
    c_target = float(r03["values"]["c_target"])
    start_root = V.RESULTS / ("stage3b" + (f"_{tag}" if tag else "")) / "cells" / "bc_team_a"
    bc, start_res, _ = S4.load_start(fold, seed, start_root)
    if start_res["weights_sha256"] != r03["start"]["weights_sha256"]:
        raise RuntimeError("the start differs from the 0.3 cell's start")
    torch.manual_seed(int(seed))
    actor = S4.warm(bc, 0.125)
    start = copy.deepcopy(actor).eval()
    for p in start.parameters():
        p.requires_grad_(False)
    gdim = w.AD.GLOBAL2_DIM
    critic = w.C.M.Critic(S4.critic_width(arm.central))
    opt_a = torch.optim.Adam(actor.parameters(), lr=hp["lr"], eps=1e-5)
    opt_c = torch.optim.Adam(critic.parameters(), lr=hp["lr"], eps=1e-5)
    vnorm = w.C.M.ValueNorm()
    gen = torch.Generator().manual_seed(S4.ROLLOUT_SEED + int(seed))
    vec = S4.Vec(NE, fold, seed, S4.fresh_predictor(fold))
    res = {"version": VERSION, "arm": arm_name, "fold": fold, "seed": seed, "c_target": c_target, "n_updates": n_upd,
           "mc": MC, "check_ticks": CHECK_T, "code": code_identity(), "checks": {}}
    lam, ticks, evs = 0.0, 0, []
    t0 = time.time()
    models = Path(out_json).parent / "models"
    for upd in range(1, n_upd + 1):
        frac = (upd - 1) / n_upd
        for o in (opt_a, opt_c):
            for g in o.param_groups:
                g["lr"] = hp["lr"] * (1.0 - frac)
        kl = S4.kl_coef_at(ticks, budget)
        critic.eval()
        b, cf, _ = S4.collect(actor, vec, T, arm.central, arm.credit == "cf", lam, gen, hp["gamma"], c_target)
        adv, ret, old, info = S4.advantages(arm.credit, b, cf, critic, vnorm, hp, lam)
        evs.append(float(1.0 - np.var(ret - old) / max(np.var(ret), 1e-12)))
        S4.ppo_update(actor, start, critic, opt_a, opt_c, vnorm, b, adv, ret, old, hp, kl, upd > S4.CRITIC_WARMUP,
                      gen)
        ticks += per
        eng, cost = float(b["engaged"].sum()), float(b["cost"].sum())
        if eng > 0:
            lam = float(np.clip(lam + S4.LAMBDA_LR * (cost / eng - c_target), 0.0, S4.LAMBDA_MAX))
        if upd in checks:
            critic.eval()
            cv = S4.Vec(NE, fold, seed + CHECK_BUNDLE_OFFSET, S4.fresh_predictor(fold))
            cg = torch.Generator().manual_seed(CHECK_SEED + int(seed) + upd)
            rec, own, n_dec = check_rollout(actor, cv, CHECK_T, arm.central, lam, cg, c_target, hp["gamma"], True,
                                            int(seed) * 1000 + upd)
            models.mkdir(parents=True, exist_ok=True)
            torch.save({"actor": actor.state_dict(), "critic": critic.state_dict(), "lam": lam},
                       models / f"{arm_name}_{fold}_s{seed}_u{upd}.pt")
            s = summarise(rec, own, n_dec, critic, vnorm, hp, lam, arm.central, gdim)
            s["explained_variance_last10"] = float(np.mean(evs[-10:]))
            s["lambda"] = lam
            res["checks"][str(upd)] = s
            res["seconds"] = time.time() - t0
            Path(out_json).write_text(json.dumps(res, indent=1), encoding="utf-8")
            print(f"{arm_name} {fold} s{seed} update {upd}: {time.time() - t0:.0f}s", flush=True)
            if upd >= max(checks):
                break
    return res


def _init_worker():
    V.load(S4.DATASET)
    S4._torch()


def _job(job):
    arm, fold, seed, tag, out, vt = job
    run_job(arm, fold, seed, tag, out, v03_tag=vt)
    return arm, fold


# ── selftest: the Monte Carlo play never changes the check rollout, and is deterministic ─────────────────────────
def selftest(tag):
    torch = S4._torch()
    start_root = V.RESULTS / ("stage3b" + (f"_{tag}" if tag else "")) / "cells" / "bc_team_a"
    bc, _, _ = S4.load_start("MF1", SEED, start_root)
    actor = S4.warm(bc, 0.125)
    w = V.world()
    keep = dict(MC)
    MC.update({"p": 0.2, "cap": 3, "repeats": 2})
    try:
        outs = []
        for mc in (False, True, True):
            vec = S4.Vec(6, "MF1", 510, S4.fresh_predictor("MF1"))
            rec, own, _ = check_rollout(actor, vec, 30, True, 0.3, torch.Generator().manual_seed(5), 0.69, 0.99, mc, 7)
            outs.append((rec, own, [w.MA.attack_state(e.env) for e in vec.envs]))
    finally:
        MC.clear()
        MC.update(keep)
    (a, oa, sa), (b, ob, sb), (c, _, _) = outs
    assert len(a) == len(b) and np.array_equal(oa, ob) and sa == sb, "the Monte Carlo play changed the check rollout"
    for x, y in zip(a, b):
        assert x["cat"] == y["cat"] and x["gain"] == y["gain"] and np.array_equal(x["row_real"], y["row_real"])
        assert (x["row_cf"] is None and y["row_cf"] is None) or np.array_equal(x["row_cf"], y["row_cf"])
    assert [r["mc"] for r in b] == [r["mc"] for r in c], "the Monte Carlo play is not deterministic"
    n = sum(r["mc"] is not None for r in b)
    assert n > 0
    rec = {"passed": True, "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "decisions": len(a), "mc_samples": n,
           "code": code_identity()}
    print(f"REPLAY SELFTEST PASS: {len(a)} decisions identical with and without the Monte Carlo play; {n} samples, "
          "deterministic")
    return rec


# ── report ───────────────────────────────────────────────────────────────────────────────────────────────────────
def report(root):
    o = {"version": VERSION, "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "jobs": {}, "problems": []}
    for arm, fold in JOBS:
        p = root / f"{arm}_{fold}_s{SEED}.json"
        if not p.exists():
            o["problems"].append(f"missing {arm} {fold}")
            continue
        r = json.loads(p.read_text(encoding="utf-8"))
        if r.get("code") != code_identity():
            o["problems"].append(f"{arm} {fold}: written with other code")
        if set(r["checks"]) != {str(u) for u in CHECKS}:
            o["problems"].append(f"{arm} {fold}: checks {sorted(r['checks'])} (incomplete)")
        o["jobs"][f"{arm} {fold}"] = r
    root.mkdir(parents=True, exist_ok=True)
    (root / "REPLAY_CHECK.json").write_text(json.dumps(o, indent=1), encoding="utf-8")
    f = lambda x, d=3: "–" if x is None else f"{x:.{d}f}"
    L = [f"# Replay check of the value part ({VERSION})", "", f"Written {o['written']}. **Development data** (training "
         "bundles only; MF1, MF4; seed 10). PLAN.md section 5.10.", "",
         "Categories of a non-ordinary decision: **shortcut** (`same_attacks`: the code gives 0 without a replay), "
         "**equal** (replayed, attack states equal: the code drops the value part), **differs** (the code uses the "
         "value part). Value part = gamma x (V(s') - V(s'_cf)) from the cell's critic; MC = gamma x (G_real - G_cf) "
         "from playing both branches to the end with the same draws (mean of 4).", "",
         "## Shares and sizes", "",
         "| Job | update | EV | shortcut share | equal share | differs share | equal: mean abs team part | "
         "shortcut: abs value part | equal: abs value part | differs: abs value part | corr(coded, full credit) |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, r in o["jobs"].items():
        for u, c in r["checks"].items():
            L.append(f"| {k} | {u} | {f(c['explained_variance_last10'])} | {f(c['shortcut']['share_of_decisions'])} | "
                     f"{f(c['equal_state']['share_of_decisions'])} | {f(c['differs']['share_of_decisions'])} | "
                     f"{f(c['equal_state'].get('mean_abs_team_part'))} | {f(c['shortcut'].get('mean_abs_value_part'))} | "
                     f"{f(c['equal_state'].get('mean_abs_value_part'))} | {f(c['differs'].get('mean_abs_value_part'))} | "
                     f"{f(c['advantage']['corr_coded_full'])} |")
    L += ["", "## Is the critic's value part real? (Monte Carlo sample)", "",
          "Smaller MSE wins: 'critic' = use the critic's value part, 'zero' = drop it (what the code does for shortcut "
          "and equal).", "",
          "| Job | update | category | n | mean abs MC | mean abs critic | corr(critic, MC) | MSE critic | MSE zero | "
          "MC noise (mean s.e.) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for k, r in o["jobs"].items():
        for u, c in r["checks"].items():
            for cat in CATS:
                m = c["mc"].get(cat, {})
                if m.get("n", 0) < 3:
                    continue
                L.append(f"| {k} | {u} | {cat} | {m['n']} | {f(m['mean_abs_mc'])} | {f(m['mean_abs_critic'])} | "
                         f"{f(m['corr_critic_mc'])} | {f(m['mse_critic_vs_mc'])} | {f(m['mse_zero_vs_mc'])} | "
                         f"{f(m['mean_sem_mc'])} |")
    L += ["", "Problems: " + ("; ".join(o["problems"]) if o["problems"] else "none")]
    (root / "REPLAY_CHECK.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return o


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--tag", default="")
    ap.add_argument("--v03-tag", default=None, help="tag of the 0.3 cells (c*, start check); default: --tag")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args(argv)
    V.load(S4.DATASET)
    S4._torch()
    root = out_root(a.tag)
    if a.selftest:
        rec = selftest(a.tag)
        root.mkdir(parents=True, exist_ok=True)
        (root / "SELFTEST.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
        return 0
    if not a.report:
        root.mkdir(parents=True, exist_ok=True)
        jobs = [(arm, fold, SEED, a.tag, str(root / f"{arm}_{fold}_s{SEED}.json"), a.v03_tag) for arm, fold in JOBS]
        t0 = time.time()
        with ProcessPoolExecutor(max_workers=max(1, min(a.workers, len(jobs))), initializer=_init_worker) as ex:
            futs = [ex.submit(_job, j) for j in jobs]
            for fu in as_completed(futs):
                arm, fold = fu.result()
                print(f"done {arm} {fold} ({time.time() - t0:.0f}s)", flush=True)
    o = report(root)
    print(f"REPLAY_CHECK report written; problems: {o['problems'] or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
