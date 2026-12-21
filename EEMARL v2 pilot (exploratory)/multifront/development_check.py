# -*- coding: utf-8 -*-
"""Development check, made once before the criteria were fixed: do the main arm and IPPO learn at full length, and
does the select split leave room for a difference? Development seeds (100 and up) are never used by the pilot, and
no evaluation split of the trained fold is read.

  python development_check.py train --fold MF1 --arm IPPO --threads 3     one full-length run (12-19 min on a CPU)
  python development_check.py table --fold MF1                            per attack: the hard upper limit of P1, the
        saved actors, and a privileged hand rule that sees the current command and whether it is a goal

Curves and tables are kept in development/; the actors stay on the computer that trained them.
"""
from __future__ import annotations

import argparse

import numpy as np
import torch

import mf_bundles as B
import mf_encoders as X
import mf_evaluate as EV
import mf_folds as MF
import mf_train as T
from mf_adapter import Env
from mf_common import E, HERE, M, WORLD, cells, paths

ARMS, SEED = ("IPPO", "MAPPO_CF"), 100
OUT, ACTORS = HERE / "development", X.HOME / "development"


def train(a):
    cfg, _ = cells.config()
    X.ensure(a.fold, SEED, "cpu")
    model, rec = X.load(a.fold, SEED, "cpu")
    r = T.train(T.ARMS[a.arm], model, cfg, a.fold, SEED, encoder_sha256=rec["checkpoint_sha256"])
    ACTORS.mkdir(parents=True, exist_ok=True)
    torch.save(r["actor"].state_dict(), ACTORS / f"{a.arm}_{a.fold}.pt")
    paths.write_json(OUT / f"curve_{a.arm}_{a.fold}.json", {"arm": a.arm, "fold": a.fold, "seed": SEED, "best_update": r["best_update"],
                     "curve": [{k: c[k] for k in ("update", "val_E1", "val_P1")} for c in r["curve"]]})


def upper_limit(run, env, cfg):
    """P1 needs every goal command in the target zone engaged: at most the product of the best engagement chances."""
    sp = E.make_spec(run, np.random.default_rng(0), E.scenario_metadata(cfg.goals))
    goals = [t for t in range(sp.horizon) if sp.goal_cmd[t] and int(sp.positions[t]) == sp.target]
    return float(np.prod([min(1.0, cfg.efficacy * max(env.score(sp.commands[t], r) for r in range(6))) for t in goals])), len(goals)


def table(a):
    import heuristics as H
    cfg, _ = cells.config()
    model, _ = X.load(a.fold, SEED, "cpu")
    bank, bundles, env = M.HistoryBank(model, cells.data.W, "cpu"), B.fixed_bundles("select", a.fold, SEED, B.SELECT_BUNDLES, cfg), Env(cfg, WORLD)
    rows = {}
    for arm in ARMS:
        actor, *_ = T.build(T.ARMS[arm], model, SEED, "cpu", T.HP)
        actor.load_state_dict(torch.load(ACTORS / f"{arm}_{a.fold}.pt", weights_only=True))
        rows[arm] = EV.evaluate(actor, bundles, bank, cfg)
    rule = H.JointAll(env, "current_goal")
    rows["rule that sees the command"] = []
    for b in bundles:
        env.reset(b.specs, b.offsets)
        while not env.done:
            env.step(rule(env.view()))
        rows["rule that sees the command"].append({"streams": env.stream_stats()})
    out = {}
    for ids in MF.parts(MF.fold_index(a.fold))["select"].values():
        for rid in ids:
            top, n = upper_limit(MF.all_runs()[rid], env, cfg)
            out[rid] = {"goal_commands": n, "P1_upper_limit": top}
            for k, v in rows.items():
                s = [q for r in v for q in r["streams"] if q["run"] == rid]
                out[rid][k] = {"P1": float(np.mean([q["protected"] for q in s])), "E1": float(np.mean([q["dwell"] for q in s]))}
    paths.write_json(OUT / f"table_{a.fold}.json", out)
    print(f"{a.fold}: attack, goal commands, upper limit of P1 | P1 / E1: " + ", ".join(rows))
    for rid, r in out.items():
        print(f"  {rid[:30]:30s} {r['goal_commands']}  {r['P1_upper_limit']:.2f} | " + "   ".join(f"{r[k]['P1']:.2f} / {r[k]['E1']:4.1f}" for k in rows))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("train", "table"))
    ap.add_argument("--fold", required=True, choices=MF.FOLDS)
    ap.add_argument("--arm", choices=ARMS)
    ap.add_argument("--threads", type=int, default=1)
    args = ap.parse_args()
    torch.set_num_threads(args.threads)
    {"train": train, "table": table}[args.cmd](args)
