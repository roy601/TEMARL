# -*- coding: utf-8 -*-
"""Why v1.2: does ASREF's swarm find the best configuration under its OWN fitness?

Trains one short controller (fold 0, seed 0, 300k steps; validation runs choose the Q-table), then replays
the fold's TRAINING runs and, at every decision, compares the deployed configuration with the best of all
171 legal configurations under the same fitness F = Q(s, p) - resource cost. This measures the optimiser
only; it never reads test data and never compares E1 between versions.

    python checks/swarm_diagnostic.py --world camlds
    python checks/swarm_diagnostic.py --world casinolimit     (CasinoLimit needs its own process)
"""
import argparse
import sys
import time
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import run_asd_tgxai as R  # noqa: E402
import asd_tgxai_adapter as A  # noqa: E402

STEPS, N_EPISODES = 300_000, 400


def measure(E, res, specs, cfg, ms, diversity):
    A.ADAPTED_HP["asref_diversity"] = diversity
    hp = A.ADAPTED_HP
    model = A.TGXAINet(len(E.LABELS), E.N_AGENTS, hp["window"], hp["width"], hp["heads"],
                       hp["transformer_layers"])
    model.load_state_dict(res.predictor_state)
    model.eval()
    sel = A.ASREFSelector(E, A.all_joint_actions(E), res.q_table, res.adjacency, A.phase_of_labels(E),
                          model, 0)
    env = E.CommandEngagementEnv(cfg, ms)
    found, regret, distinct, secs = [], [], [], 0.0
    for spec in specs:
        env.reset(spec)
        sel.reset_rng(f"diag:{spec.run_id}:{spec.horizon}")
        while not env.done:
            t0 = time.perf_counter()
            aid, joint, state, _ = sel.choose(env)
            secs += time.perf_counter() - t0
            allfit = sel.fitness(sel.actions, np.arange(len(sel.actions)), state)
            found.append(allfit[aid] >= allfit.max() - 1e-9)
            regret.append(float(allfit.max() - allfit[aid]))
            distinct.append(len(np.unique(sel.pbest @ sel.radix)))
            env.step(joint.tolist())
    n = len(found)
    return {"decisions": n, "best_found": float(np.mean(found)), "mean_regret": float(np.mean(regret)),
            "median_distinct_pbest": float(np.median(distinct)), "ms_per_decision": 1000 * secs / n}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", choices=R.WORLDS, required=True)
    a = ap.parse_args()
    torch.set_num_threads(4)
    E, folds = R.load_world(a.world)
    cfg, ms = R.RD.config(a.world)
    fold = folds[0]
    runs = R.train_runs(a.world, fold)
    val = R.RD.specs(a.world, fold, "val", 0, cfg)
    res = A.train(E, R.CM.evaluate, R.CM.summary, R.one_spec_per_run(a.world, runs, cfg), runs, val, cfg,
                  0, STEPS, ms, n_checks=5)
    train_specs = R.one_spec_per_run(a.world, runs, cfg)[:N_EPISODES]
    lines = [f"ASREF optimiser check, {a.world}, fold {fold['fold']}, seed 0, {STEPS:,}-step controller",
             f"Replayed {len(train_specs)} training runs; F = Q(s,p) - resource cost over all 171 configurations.",
             "No test data read; E1 is not compared between versions.", ""]
    for label, div in (("v1.1 (no diversity maintenance)", False), ("v1.2 (duplicates redrawn)", True)):
        m = measure(E, res, train_specs, cfg, ms, div)
        lines.append(f"{label:34s} best found {m['best_found']:.3f}  mean regret {m['mean_regret']:.4f}  "
                     f"median distinct personal bests {m['median_distinct_pbest']:.0f}/50  "
                     f"{m['ms_per_decision']:.2f} ms/decision  ({m['decisions']} decisions)")
    A.ADAPTED_HP["asref_diversity"] = True
    text = "\n".join(lines) + "\n"
    print(text)
    (Path(__file__).parent / f"SWARM_DIAGNOSTIC_{a.world}.txt").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
