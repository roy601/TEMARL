# -*- coding: utf-8 -*-
"""Wang et al. 2020 (IEEE Access 8:35792) tabular Q-learning in TEMARL's environment.
DESCRIPTIVE ARM ONLY (draft for D1.2; DESIGN.md WA1-WA7): its replication failed, so under D1.0's
rule D7 it enters only if the user relaxes D7 in writing.

Reuses the rebuild's Eq. 14-15 update and its random-tie greedy choice unchanged
(reproductions/wang2020/wang_env.py: q_update, greedy). Nothing here builds a test spec.

    python deception_comparison/track_a_our_env/wang2020/wang_d12.py smoke --steps 5000
"""
from __future__ import annotations

import argparse
import copy
import importlib.util
import itertools
import random
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common as CM  # noqa: E402

REBUILD = CM.REPO / "reproductions" / "wang2020" / "wang_env.py"
_spec = importlib.util.spec_from_file_location("wang_rebuild_env", REBUILD)
W = importlib.util.module_from_spec(_spec)
sys.modules["wang_rebuild_env"] = W           # its dataclass resolves the module by name
_spec.loader.exec_module(W)                # q_update (Eq. 14-15, D20), greedy (random ties, F5)

GAMMA, EPSILON = 0.9, 0.1                   # the rebuild's q_learning defaults (Wang D12)
ACTIONS = None                              # built after the world is loaded


def build_actions():
    """WA2: an unordered pair of different defended zones, and a decoy type for each: 6 x 5 x 5 = 150."""
    global ACTIONS
    E = CM.E
    pairs = list(itertools.combinations(range(len(E.AGENT_ZONE)), 2))
    types = range(1, E.N_ACTIONS)
    ACTIONS = [(a, b, ta, tb) for a, b in pairs for ta in types for tb in types]
    return ACTIONS


def joint_action(k: int) -> np.ndarray:
    a, b, ta, tb = ACTIONS[k]
    acts = np.zeros(CM.E.N_AGENTS, np.int64)
    acts[a], acts[b] = ta, tb
    return acts


def state_index(env) -> int:
    """WA1: the compromise alerts over the positions as a bitmask (Wang: alarms over locations)."""
    s = 0
    for i, v in enumerate(env.compromised):
        if v > 0:
            s |= 1 << i
    return s


class WangPolicy:
    """Greedy over the Q-table with random ties (seeded), callable as policy(env)."""

    def __init__(self, Q, seed):
        self.Q, self.rng = Q, random.Random(seed)

    def __call__(self, env):
        return joint_action(W.greedy(self.Q[state_index(env)], self.rng))


def train(train_runs, val_specs, cfg, seed, env_steps, max_steps, n_evals=10, verbose=False):
    """WA3-WA5: epsilon-greedy tabular Q-learning; the Q-table with the best validation E1 is kept."""
    E = CM.E
    build_actions()
    CM.seed_all(seed)
    rng = random.Random(seed)
    n_states = 2 ** E.N_POS
    Q = [[0.0] * len(ACTIONS) for _ in range(n_states)]
    visits = [[0] * len(ACTIONS) for _ in range(n_states)]
    pool = E.ReplayPool(train_runs, seed=900_000 + seed, meta=E.scenario_metadata(cfg.goals))
    env = E.CommandEngagementEnv(cfg, max_steps)
    marks = [int(round(env_steps * k / n_evals)) for k in range(1, n_evals + 1)]
    best = {"val_E1": -float("inf"), "Q": None, "step": 0}
    curve, steps, episodes, nxt, t0 = [], 0, 0, 0, time.time()
    while steps < env_steps:
        env.reset(pool.next())
        s = state_index(env)
        while not env.done:
            a = rng.randrange(len(ACTIONS)) if rng.random() < EPSILON else W.greedy(Q[s], rng)
            r, done, _ = env.step(joint_action(a))
            s2 = state_index(env)
            W.q_update(Q, visits, s, a, float(r), s2, done, GAMMA)
            s = s2
            steps += 1
        episodes += 1
        while nxt < len(marks) and steps >= marks[nxt]:
            sm = CM.summary(CM.evaluate(WangPolicy(Q, seed), val_specs, cfg, max_steps))
            curve.append({"step": steps, "val_E1": sm["E1"], "val_P1": sm["P1"]})
            if sm["E1"] > best["val_E1"]:
                best = {"val_E1": sm["E1"], "Q": copy.deepcopy(Q), "step": steps}
            if verbose:
                print(f"  step {steps:>9,}  episodes {episodes:>6}  val E1 {sm['E1']:.3f}  val P1 {sm['P1']}", flush=True)
            nxt += 1
    return {"Q": best["Q"], "curve": curve, "best_step": best["step"], "best_val_E1": best["val_E1"],
            "episodes": episodes, "seconds": time.time() - t0, "states_visited": sum(any(v) for v in visits)}


def smoke(world, steps, fold_index, seed):
    CM.load_world(world)
    name, cfg, tr, va, ms = CM.world_data(fold_index, seed, repeats=2)
    res = train(tr, va, cfg, seed, steps, ms, n_evals=3, verbose=True)
    print(f"{world} fold {name} seed {seed}: {res['episodes']} episodes in {res['seconds']:.0f} s; "
          f"best validation E1 {res['best_val_E1']:.3f}; states visited {res['states_visited']}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["smoke"])
    ap.add_argument("--world", choices=["camlds", "casinolimit"], default="camlds")
    ap.add_argument("--steps", type=int, default=5000)
    ap.add_argument("--fold", type=int, default=0)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    smoke(a.world, a.steps, a.fold, a.seed)
