# -*- coding: utf-8 -*-
"""Step 1: why attacks reach their goal. No training, no evaluation run.

For every trained multi-front actor of one (fold, seed) (the 8 arms; result.json + actor.pt of the opened
multi-front study, read only) and for the privileged rule `JointAll(current_goal)` (it sees the current command and
whether it is a goal command: an upper reference, not a policy), on FRESH select bundles (120, uniforms of cell
seed + 5000). Every command of every eligible attack stream is classified:

  exposures          engaged (u_burn < beta (1 - rho)) or dead end (an engaged lure without a partner, u_dead)
  goal commands      a goal command
                       redirected_away   recorded in its target zone, moved out of it by a lure handoff (cannot count)
                       redirected_into_target   recorded elsewhere, moved INTO its target zone (counts like any other)
                       engaged           engaged in its target zone (it does not count)
                       missed            not engaged in its target zone: with goal_steps 1 the attacker has won
  cause of a miss    already_exposed     the stream was exposed before this tick (it can never be engaged again)
                     ordinary            the honeypot answered ordinary (_high_denied: it asked for a high response
                                         and the budget gave the slot to another zone)
                     wrong_response      a response with a higher engagement score existed (_best_would_engage: with
                                         the same draw the best one would have engaged it)
                     best_response_unlucky   a best-scoring response was used and the engagement draw failed
Every lost eligible stream has exactly one miss (the command that ended it); test_p1.py checks the counts.
"""
from __future__ import annotations

from p1_common import FRESH, MF_RESULTS, RESULTS, A, E, M, cells, code_identity, paths  # first: sys.path

import collections  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import torch  # noqa: E402

import heuristics as H  # noqa: E402  frozen reference rules (read only)
import mf_adapter as D  # noqa: E402
import mf_bundles as B  # noqa: E402
import mf_cell as MC  # noqa: E402
import mf_encoders as X  # noqa: E402
import mf_evaluate as EV  # noqa: E402
import mf_train as MT  # noqa: E402
from eemarl.fusion.reliability import RecentError  # noqa: E402
from mf_actor import AnnounceActor, decide  # noqa: E402
from mf_common import EV0, WORLD  # noqa: E402

OUT = RESULTS / "diagnosis"
BUNDLES = 120
RULE = "rule_current_goal"
CATASTROPHE = {"arm_below": 0.1, "rule_at_least": 0.5}


def first_goals(env):
    """stream key -> index of its first goal command that counts in its recorded zone."""
    out = {}
    for s in env.streams:
        idx = [t for t in range(s.spec.horizon) if s.spec.goal_cmd[t] and int(s.spec.positions[t]) == s.spec.target]
        if idx:
            out[s.key] = idx[0]
    return out


def new_tally():
    return {"goal_commands": collections.Counter(), "misses": collections.Counter(), "exposures": collections.Counter(),
            "exposed_before_first_goal": 0, "miss_ticks": [], "per_run": collections.defaultdict(list)}


def classify(env, info, burned_before, out, first_goal, beta, efficacy):
    """One tick of one bundle (after env.step). Eligible streams only."""
    by = {s.key: s for s in env.streams}
    for r in info["streams"]:
        s = by[r["s"]]
        sp, t = s.spec, r["t"]
        if not sp.p1:
            continue
        sc = [env.score(sp.commands[t], a) for a in range(6)]
        u = sp.u[:, t]
        if r["exposed"]:
            rho = efficacy * sc[r["d"]] if r["ag"] is not None else 0.0
            engaged_exposure = r["engaged"] and u[E.U_BURN] < beta * (1.0 - rho)
            out["exposures"]["engaged" if engaged_exposure else "dead_end"] += 1
            out["exposed_before_first_goal"] += int(first_goal.get(s.key, 10 ** 9) > t)
        if not sp.goal_cmd[t]:
            continue
        g, recorded_here = out["goal_commands"], int(sp.positions[t]) == sp.target
        if r["nz"] != sp.target:                     # where it runs now it cannot count (the simulator's rule)
            g["redirected_away"] += int(recorded_here)
            continue
        g["redirected_into_target"] += int(not recorded_here)
        if r["engaged"]:
            g["engaged"] += 1
            continue
        g["missed"] += 1
        d, best = r["d"], max(sc)
        if burned_before[s.key]:
            why = "already_exposed"
        elif d == 0:
            why = "ordinary" + ("_high_denied" if info["proposed"][r["ag"]] != info["executed"][r["ag"]] else "")
        elif sc[d] < best - 1e-9:
            why = "wrong_response" + ("_best_would_engage" if u[E.U_ENGAGE] < efficacy * best else "_best_also_fails")
        else:
            why = "best_response_unlucky"
        out["misses"][why] += 1
        out["miss_ticks"].append(int(t))


def _close_bundle(ad, out, rows):
    rows.append(ad.row())
    for q in ad.env.stream_stats():
        if q["p1"]:
            out["per_run"][q["run"]].append(q["protected"])


@torch.no_grad()
def play_actor(actor, bundles, bank, cfg):
    """Greedy play (as mf_evaluate.evaluate, one bundle batch) with the classification. -> (tally, rows)."""
    actor.eval()
    rf = RecentError.from_actor(actor) if actor.needs_recent else None
    out, rows = new_tally(), []
    envs = [D.FrontAdapter(cfg, WORLD, rf).reset(b, [bank.table(s) for s in b.specs]) for b in bundles]
    firsts = [first_goals(e.env) for e in envs]
    live = [k for k, e in enumerate(envs) if not e.done]
    while live:
        L = [envs[k] for k in live]
        n = len(L)
        base, f, _ = actor.encode(*EV0.actor_tensors(L, "cpu"))
        order = torch.as_tensor(np.array([e.speaking_order() for e in L], np.int64))
        act, _, _ = decide(actor, base.reshape(n, A, -1), f.reshape(n, A, -1), order)
        for k, e, a in zip(live, L, act.numpy()):
            before = {s.key: s.burned for s in e.env.streams}
            _, _, info, _ = e.step(a)
            classify(e.env, info, before, out, firsts[k], cfg.beta, cfg.efficacy)
        live = [k for k in live if not envs[k].done]
    for e in envs:
        _close_bundle(e, out, rows)
    return out, rows


def play_rule(bundles, bank, cfg):
    out, rows = new_tally(), []
    for b in bundles:
        ad = D.FrontAdapter(cfg, WORLD, None).reset(b, [bank.table(s) for s in b.specs])
        rule, fg = H.JointAll(ad.env, "current_goal"), first_goals(ad.env)
        while not ad.done:
            before = {s.key: s.burned for s in ad.env.streams}
            _, _, info, _ = ad.step(rule(ad.env.view()))
            classify(ad.env, info, before, out, fg, cfg.beta, cfg.efficacy)
        _close_bundle(ad, out, rows)
    return out, rows


def finish(out, rows):
    s = EV.summarise(rows)
    m = out["misses"]
    lost = sum(m.values())
    return {"E1": EV.value(s, "E1"), "P1": EV.value(s, "P1"), "eligible_streams": s["eligible_streams"],
            "lost_streams": lost, "goal_commands": dict(out["goal_commands"]), "misses": dict(m),
            "miss_shares": {k: v / lost for k, v in sorted(m.items())} if lost else {},
            "exposures": dict(out["exposures"]), "exposed_before_first_goal": out["exposed_before_first_goal"],
            "median_miss_command": float(np.median(out["miss_ticks"])) if out["miss_ticks"] else None,
            "per_run_P1": {r: float(np.mean(v)) for r, v in sorted(out["per_run"].items())},
            "per_run_bundles": {r: len(v) for r, v in sorted(out["per_run"].items())}}


def load_actor(arm, fold, seed, model, mf_root=MF_RESULTS, mf_design=None):
    """The trained multi-front actor of a cell, checked against its result.json."""
    st = MC.cell_status(arm, fold, seed, mf_root, mf_design, require_actor=True)
    if st != "complete":
        raise RuntimeError(f"multifront cell {arm}/{fold}/s{seed} is {st}")
    dest = MC.cell_dir(arm, fold, seed, mf_root)
    r = paths.read_json(dest / "result.json")
    actor = AnnounceActor(True, MT.ARMS[arm].listens)
    actor.configure_reliability(model)
    actor.load_state_dict(torch.load(dest / "actor.pt", map_location="cpu", weights_only=True))
    return actor, r


def diagnose_pair(fold, seed, arms=tuple(MT.ARMS), mf_root=MF_RESULTS, mf_design=None, out_root=OUT, n=BUNDLES):
    """Every arm of one (fold, seed) and the privileged rule, on the same fresh select bundles."""
    d = MC.design_of(mf_design)
    cfg, _ = cells.config()
    model, rec = X.load(fold, seed, "cpu", d["enc_home"])
    bank = M.HistoryBank(model, cells.data.W, "cpu")
    bundles = B.fixed_bundles("select", fold, int(seed) + FRESH, n, cfg)
    res, cellref = {}, {}
    for arm in arms:
        actor, r = load_actor(arm, fold, seed, model, mf_root, mf_design)
        if r["encoder_checkpoint_sha256"] != rec["checkpoint_sha256"]:
            raise RuntimeError(f"{arm}/{fold}/s{seed}: the encoder here is not the one the actor was trained with")
        res[arm] = finish(*play_actor(actor, bundles, bank, cfg))
        cellref[arm] = {"identity_sha256": r["identity_sha256"], "actor_pt_sha256": r["actor_pt_sha256"]}
    res[RULE] = finish(*play_rule(bundles, bank, cfg))
    out = {"fold": fold, "seed": int(seed), "bundles": {"split": "select", "uniform_seed": int(seed) + FRESH, "n": n},
           "results": res, "cells": cellref, "encoder_checkpoint_sha256": rec["checkpoint_sha256"],
           "code": code_identity()}
    paths.write_json(Path(out_root) / f"{fold}_s{int(seed)}.json", out)
    return out


# ── summary over all (fold, seed) pairs ──────────────────────────────────────────────────────────────────
def summarise_all(out_root=OUT, write=True):
    files = sorted(Path(out_root).glob("MF*_s*.json"))
    if not files:
        raise RuntimeError(f"no diagnosis files in {out_root}")
    data = [paths.read_json(p) for p in files]
    names = list(data[0]["results"])
    agg = {}
    for a in names:
        m, gc, ex = collections.Counter(), collections.Counter(), collections.Counter()
        p1, e1, ebf = [], [], 0
        per_fold = collections.defaultdict(list)
        for x in data:
            r = x["results"][a]
            m.update(r["misses"])
            gc.update(r["goal_commands"])
            ex.update(r["exposures"])
            ebf += r["exposed_before_first_goal"]
            p1.append(r["P1"])
            e1.append(r["E1"])
            per_fold[x["fold"]].append(r["P1"])
        lost = sum(m.values())
        group = lambda *ks: sum(v for k, v in m.items() if any(k.startswith(q) for q in ks)) / lost if lost else None
        agg[a] = {"pairs": len(p1), "mean_P1": float(np.mean(p1)), "mean_E1": float(np.mean(e1)), "lost_streams": lost,
                  "share_already_exposed": group("already_exposed"), "share_best_response_unlucky": group("best_response"),
                  "share_wrong_response": group("wrong_response"), "share_ordinary": group("ordinary"),
                  "misses": dict(m), "goal_commands": dict(gc), "exposures": dict(ex), "exposed_before_first_goal": ebf,
                  "P1_by_fold": {f: float(np.mean(v)) for f, v in sorted(per_fold.items())}}
    runs = collections.defaultdict(lambda: collections.defaultdict(list))
    for x in data:
        for a in names:
            for run, v in x["results"][a]["per_run_P1"].items():
                runs[run][a].append(v)
    per_run = {run: {a: float(np.mean(v)) for a, v in sorted(d.items())} for run, d in sorted(runs.items())}
    cat = {a: sorted(run for run, d in per_run.items() if a in d and RULE in d and d[a] < CATASTROPHE["arm_below"]
                     and d[RULE] >= CATASTROPHE["rule_at_least"]) for a in names if a != RULE}
    out = {"pairs": [[x["fold"], x["seed"]] for x in data], "arms": agg, "per_run_P1": per_run,
           "catastrophic_runs": cat, "catastrophe_rule": CATASTROPHE, "bundles_per_pair": data[0]["bundles"]}
    if write:
        paths.write_json(Path(out_root) / "summary.json", out)
        (Path(out_root) / "SUMMARY.md").write_text(markdown(out), encoding="utf-8")
    return out


def markdown(s):
    f = lambda v: "-" if v is None else f"{v:.2f}"
    lines = ["# Step 1: why attacks reach their goal (select runs, fresh uniforms; no held-out run)", "",
             f"{len(s['pairs'])} (fold, seed) pairs, {s['bundles_per_pair']['n']} bundles each. Shares are of the lost "
             "eligible attacks (each lost attack has exactly one missed goal command).", "",
             "| policy | P1 | E1 | lost | already exposed | best response, unlucky | wrong response | ordinary | catastrophic runs |",
             "|---|---|---|---|---|---|---|---|---|"]
    for a, r in s["arms"].items():
        n = len(s["catastrophic_runs"].get(a, [])) if a != RULE else "-"
        lines.append(f"| {a} | {r['mean_P1']:.3f} | {r['mean_E1']:.2f} | {r['lost_streams']} | {f(r['share_already_exposed'])} "
                     f"| {f(r['share_best_response_unlucky'])} | {f(r['share_wrong_response'])} | {f(r['share_ordinary'])} | {n} |")
    lines += ["", f"`{RULE}` sees the current command and its goal flag (privileged reference, not a policy).",
              f"Catastrophic run: policy P1 < {CATASTROPHE['arm_below']} while the rule gets >= {CATASTROPHE['rule_at_least']}.", ""]
    for a, runs in s["catastrophic_runs"].items():
        if runs:
            lines.append(f"- {a}: " + ", ".join(f"{r} ({s['per_run_P1'][r][a]:.2f} vs {s['per_run_P1'][r][RULE]:.2f})" for r in runs))
    return "\n".join(lines) + "\n"
