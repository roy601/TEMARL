# -*- coding: utf-8 -*-
"""Adapted Hawkeyes in TEMARL's environment (draft for protocol D1.2; see DESIGN.md, HA1-HA9).

Nothing here builds or reads a test spec. Stage `smoke` trains on one fold's TRAINING runs and
selects on its VALIDATION runs only.

    python deception_comparison/track_a_our_env/hawkeyes/hawkeyes_d12.py smoke --steps 4000
"""
from __future__ import annotations

import argparse
import copy
import importlib.util
import random
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
REBUILD = REPO / "reproductions" / "hawkeyes2025"


def _load_rebuild():
    """The Hawkeyes rebuild's run.py, loaded under its own name (it imports hawk_env from its folder)."""
    sys.path.insert(0, str(REBUILD))
    spec = importlib.util.spec_from_file_location("hawkeyes_rebuild_run", REBUILD / "run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


HR = _load_rebuild()                          # ActorCritic, LR, GAMMA, VALUE_COEF (decisions 14-15)
E = None                                      # env_cmd of the loaded world (CAM-LDS or CasinoLimit)
WORLD = None


def load_world(name: str = "camlds"):
    """Register the world's env_cmd. CasinoLimit must run in its own process (cl_world enforces it)."""
    global E, WORLD
    if name == "camlds":
        sys.path.insert(0, str(REPO / "camlds_real_full_arch"))
        import run_d1  # noqa: F401  (sets paths; loads the pinned env_cmd unchanged)
    elif name == "casinolimit":
        sys.path.insert(0, str(REPO / "casinolimit_d1"))
        import cl_world  # noqa: F401
    else:
        raise ValueError(name)
    E = sys.modules["env_cmd"]
    WORLD = name
    return E


# ----------------------------------------------------------------------------- actions (HA1)
def n_types():
    return E.N_ACTIONS - 1                    # decoy types 1..5 (0 = no decoy)


def n_actions():
    return len(E.AGENT_ZONE) * n_types()      # 4 zones x 5 types = 20


def decode(a: int):
    """Action -> (agent/zone index, decoy type)."""
    zi, k = divmod(int(a), n_types())
    return zi, k + 1


def joint_action(choices) -> np.ndarray:
    """The 2 honeypot choices -> one decoy per zone. Same zone: the first agent's decoy (HA1)."""
    acts = np.zeros(E.N_AGENTS, np.int64)
    for a in choices:
        zi, d = decode(a)
        if acts[zi] == E.NULL:
            acts[zi] = d
    return acts


# ----------------------------------------------------------------------------- state (HA2)
def state(env) -> np.ndarray:
    """Compromise alerts over the positions: Hawkeyes' M_com with FNR = FPR = 0."""
    return env.compromised.astype(np.float32).copy()


# ----------------------------------------------------------------------------- gate (HA3-HA5)
class Topology:
    """Entry zones and zone links, from the fold's TRAINING runs only."""

    def __init__(self, train_runs):
        self.links, first = set(), Counter()
        zones = set(E.AGENT_ZONE)
        for r in train_runs:
            seq = [E.POS_ID[z] for z in r["positions"]]
            for a, b in zip(seq, seq[1:]):
                if a != b:
                    self.links |= {(a, b), (b, a)}
            defended = [p for p in seq if p in zones]
            if defended:
                first[defended[0]] += 1
        self.init_zones = sorted(first) or list(E.AGENT_ZONE)

    def groups(self, zones):
        return sorted(E.AGENT_ZONE.index(z) for z in zones if z in E.AGENT_ZONE)


def allowed_groups(env, topo: Topology, gated: bool = True):
    """Hawkeyes' gate (Eq. 5): 'init' with no alert, 'crit' when an alerted position reaches the
    critical asset, else every group. Returns (group indices, state name)."""
    every = list(range(len(E.AGENT_ZONE)))
    if not gated:
        return every, "none"
    alerted = [p for p in range(E.N_POS) if env.compromised[p] > 0]
    if not alerted:
        return topo.groups(topo.init_zones) or every, "init"
    tgt = int(env.target)
    has_target = tgt in E.AGENT_ZONE and bool(env.spec.p1)          # HA5
    if has_target and any(p == tgt or (p, tgt) in topo.links for p in alerted):
        crit = {tgt} | {z for z in E.AGENT_ZONE if (z, tgt) in topo.links}
        return topo.groups(crit), "crit"
    return every, "low"


def action_mask(groups) -> torch.Tensor:
    m = torch.zeros(n_actions(), dtype=torch.bool)
    for g in groups:
        m[g * n_types():(g + 1) * n_types()] = True
    return m


# ----------------------------------------------------------------------------- agents
class Agents:
    """D = 2 independent A2C actor-critics with a shared reward (decisions 14-15)."""

    def __init__(self, n_in: int):
        self.nets = [HR.ActorCritic(n_in, n_actions()) for _ in range(2)]
        self.opts = [torch.optim.Adam(n.parameters(), lr=HR.LR) for n in self.nets]

    def act(self, x, mask, greedy=False, gen=None):
        xt = torch.as_tensor(x).unsqueeze(0)
        out = []
        for net in self.nets:
            with torch.no_grad():
                logits, _ = net(xt, mask.unsqueeze(0))
            p = torch.softmax(logits[0], -1)
            out.append(int(torch.argmax(p)) if greedy else int(torch.multinomial(p, 1, generator=gen)))
        return out

    def update(self, xs, masks, acts, rewards):
        """Monte-Carlo returns from per-step rewards (HA6); loss as the rebuild's update."""
        G, g = [], 0.0
        for r in reversed(rewards):
            g = r + HR.GAMMA * g
            G.append(g)
        G = torch.tensor(G[::-1], dtype=torch.float32)
        X, M = torch.as_tensor(np.stack(xs)), torch.stack(masks)
        for d, (net, opt) in enumerate(zip(self.nets, self.opts)):
            logits, v = net(X, M)
            a = torch.tensor([c[d] for c in acts]).unsqueeze(1)
            logp = torch.log_softmax(logits, -1).gather(1, a).squeeze(1)
            adv = G - v
            loss = -(logp * adv.detach()).sum() + HR.VALUE_COEF * (adv ** 2).sum()
            opt.zero_grad()
            loss.backward()
            opt.step()

    def state_dict(self):
        return [copy.deepcopy(n.state_dict()) for n in self.nets]

    def load_state_dict(self, sd):
        for n, s in zip(self.nets, sd):
            n.load_state_dict(s)


class HawkeyesPolicy:
    """Greedy evaluation policy, callable as baselines_cmd policies are: policy(env) -> joint action."""

    def __init__(self, agents: Agents, topo: Topology, gated: bool = True):
        self.agents, self.topo, self.gated = agents, topo, gated

    def __call__(self, env):
        groups, _ = allowed_groups(env, self.topo, self.gated)
        return joint_action(self.agents.act(state(env), action_mask(groups), greedy=True))


def seed_all(s):
    random.seed(s)
    np.random.seed(s % 2 ** 32)
    torch.manual_seed(s)


def evaluate(policy, specs, cfg, max_steps):
    """Per-episode stats (as D1.0's evaluation), one row per spec."""
    env = E.CommandEngagementEnv(cfg, max_steps)
    return [E.run_episode(env, s, policy) for s in specs]


def summary(rows):
    e1 = float(np.mean([r["dwell"] for r in rows])) if rows else float("nan")
    p = [r["protected"] for r in rows if r.get("p1", 0) > 0]
    return {"E1": e1, "P1": float(np.mean(p)) if p else None, "episodes": len(rows)}


def train(train_runs, val_specs, cfg, seed, env_steps, max_steps, gated=True, n_evals=10, verbose=False):
    """HA6-HA7: A2C on the replay pool; the checkpoint with the best validation E1 is kept."""
    seed_all(seed)
    topo = Topology(train_runs)
    agents = Agents(E.N_POS)
    gen = torch.Generator().manual_seed(seed)
    pool = E.ReplayPool(train_runs, seed=900_000 + seed, meta=E.scenario_metadata(cfg.goals))
    env = E.CommandEngagementEnv(cfg, max_steps)
    marks = [int(round(env_steps * k / n_evals)) for k in range(1, n_evals + 1)]
    best = {"val_E1": -float("inf"), "state": None, "step": 0}
    curve, steps, episodes, nxt, t0 = [], 0, 0, 0, time.time()
    while steps < env_steps:
        env.reset(pool.next())
        xs, ms, acts, rews = [], [], [], []
        while not env.done:
            groups, _ = allowed_groups(env, topo, gated)
            m = action_mask(groups)
            x = state(env)
            a = agents.act(x, m, gen=gen)
            r, _, _ = env.step(joint_action(a))
            xs.append(x), ms.append(m), acts.append(a), rews.append(float(r))
            steps += 1
        agents.update(xs, ms, acts, rews)
        episodes += 1
        while nxt < len(marks) and steps >= marks[nxt]:
            s = summary(evaluate(HawkeyesPolicy(agents, topo, gated), val_specs, cfg, max_steps))
            curve.append({"step": steps, "val_E1": s["E1"], "val_P1": s["P1"]})
            if s["E1"] > best["val_E1"]:
                best = {"val_E1": s["E1"], "state": agents.state_dict(), "step": steps}
            if verbose:
                print(f"  step {steps:>9,}  episodes {episodes:>6}  val E1 {s['E1']:.3f}  val P1 {s['P1']}", flush=True)
            nxt += 1
    agents.load_state_dict(best["state"])
    return {"agents": agents, "topology": topo, "curve": curve, "best_step": best["step"],
            "best_val_E1": best["val_E1"], "episodes": episodes, "seconds": time.time() - t0,
            "init_zones": [E.POSITIONS[z] for z in topo.init_zones], "links": sorted(topo.links)}


def smoke(steps: int, fold_index: int, seed: int):
    """Training and validation runs of one fold. No test spec is built."""
    load_world("camlds")
    import run_d1 as R
    fold = R.P.data.folds()[fold_index]
    cfg, _ = R.setting(None)
    va = R.specs(R.P.runs(fold, "val"), R.VAL_SEED + seed, 20, cfg)
    res = train(R.P.runs(fold, "train"), va, cfg, seed, steps, 64, verbose=True)
    print(f"fold {fold['fold']} seed {seed}: {res['episodes']} episodes in {res['seconds']:.0f} s; "
          f"best validation E1 {res['best_val_E1']:.3f} at step {res['best_step']}; "
          f"init zones {res['init_zones']}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["smoke"])
    ap.add_argument("--steps", type=int, default=4000)
    ap.add_argument("--fold", type=int, default=0)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    smoke(a.steps, a.fold, a.seed)
