# -*- coding: utf-8 -*-
"""Adapted Hawkeyes in TEMARL's environment (draft for protocol D1.2; see DESIGN.md, HA1-HA10).

Revised 2026-11-30 after an independent code review (before any freeze): no future information in the
gate (HA5), directed zone links as Hawkeyes' Eq. 5 (HA4), the second honeypot never wasted on the first
one's zone (HA1), the shared world loader that verifies the pinned environment (common.py), checkpoint
selection on validation P1 where it exists (HA7). Nothing here builds or reads a test spec.

    python deception_comparison/track_a_our_env/hawkeyes/hawkeyes_d12.py smoke --steps 4000
    python deception_comparison/track_a_our_env/hawkeyes/hawkeyes_d12.py smoke --world casinolimit --steps 4000
"""
from __future__ import annotations

import argparse
import copy
import importlib.util
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common as CM  # noqa: E402

REBUILD = CM.REPO / "reproductions" / "hawkeyes2025"


def _load_rebuild():
    """The Hawkeyes rebuild's run.py, under its own name (it imports hawk_env from its folder)."""
    sys.path.insert(0, str(REBUILD))
    spec = importlib.util.spec_from_file_location("hawkeyes_rebuild_run", REBUILD / "run.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["hawkeyes_rebuild_run"] = mod
    spec.loader.exec_module(mod)
    return mod


HR = _load_rebuild()                          # ActorCritic, LR, GAMMA, VALUE_COEF (Hawkeyes decisions 14-15)


def E():
    if CM.E is None:
        raise RuntimeError("call common.load_world first")
    return CM.E


# ----------------------------------------------------------------------------- actions (HA1)
def n_types():
    return E().N_ACTIONS - 1                  # decoy types 1..5 (0 = no decoy)


def n_actions():
    return len(E().AGENT_ZONE) * n_types()    # 4 zones x 5 types = 20


def decode(a: int):
    """Action -> (zone index, decoy type)."""
    zi, k = divmod(int(a), n_types())
    return zi, k + 1


def joint_action(choices) -> np.ndarray:
    """The honeypot choices (None = idle) -> one decoy per zone. The masks guarantee different zones."""
    acts = np.zeros(E().N_AGENTS, np.int64)
    for a in choices:
        if a is None:
            continue
        zi, d = decode(a)
        assert acts[zi] == E().NULL, "two honeypots in one zone (the mask should prevent it)"
        acts[zi] = d
    return acts


# ----------------------------------------------------------------------------- state (HA2)
def state(env) -> np.ndarray:
    """Compromise alerts over the positions: Hawkeyes' M_com with FNR = FPR = 0."""
    return env.compromised.astype(np.float32).copy()


# ----------------------------------------------------------------------------- gate (HA3-HA5)
class Topology:
    """Entry zones and DIRECTED zone links (a -> b when b follows a), from the fold's TRAINING runs only."""

    def __init__(self, train_runs):
        self.links, first = set(), Counter()
        zones = set(E().AGENT_ZONE)
        for r in train_runs:
            seq = [E().POS_ID[z] for z in r["positions"]]
            for a, b in zip(seq, seq[1:]):
                if a != b:
                    self.links.add((a, b))
            defended = [p for p in seq if p in zones]
            if defended:
                first[defended[0]] += 1
        self.init_zones = sorted(first) or list(E().AGENT_ZONE)

    def groups(self, zones):
        return sorted(E().AGENT_ZONE.index(z) for z in zones if z in E().AGENT_ZONE)


def allowed_groups(env, topo: Topology, gated: bool = True):
    """Hawkeyes' gate (Eq. 5): 'init' with no alert; 'crit' when an alerted position has a directed edge
    into the critical zone (or is the critical zone itself, HA4); otherwise every group ('low')."""
    every = list(range(len(E().AGENT_ZONE)))
    if not gated:
        return every, "none"
    alerted = [p for p in range(E().N_POS) if env.compromised[p] > 0]
    if not alerted:
        return topo.groups(topo.init_zones) or every, "init"
    tgt = int(env.target)
    if tgt in E().AGENT_ZONE and any(p == tgt or (p, tgt) in topo.links for p in alerted):    # HA5
        crit = {tgt} | {z for z in E().AGENT_ZONE if (z, tgt) in topo.links}
        return topo.groups(crit), "crit"
    return every, "low"


def action_mask(groups) -> torch.Tensor:
    m = torch.zeros(n_actions(), dtype=torch.bool)
    for g in groups:
        m[g * n_types():(g + 1) * n_types()] = True
    return m


# ----------------------------------------------------------------------------- agents
class Agents:
    """D = 2 independent A2C actor-critics with a shared reward (Hawkeyes decisions 14-15). The second
    honeypot may not choose the first one's zone; if no other allowed zone exists it stays idle (HA1)."""

    def __init__(self, n_in: int):
        self.nets = [HR.ActorCritic(n_in, n_actions()) for _ in range(2)]
        self.opts = [torch.optim.Adam(n.parameters(), lr=HR.LR) for n in self.nets]

    def act(self, x, mask, greedy=False, gen=None):
        """Returns (choices, masks): choices[d] is an action or None (idle); masks[d] the mask used."""
        xt = torch.as_tensor(x).unsqueeze(0)
        choices, masks = [], []
        m = mask.clone()
        for d, net in enumerate(self.nets):
            if d == 1 and choices[0] is not None:
                z = decode(choices[0])[0]
                m = m.clone()
                m[z * n_types():(z + 1) * n_types()] = False
            if not bool(m.any()):
                choices.append(None), masks.append(m)
                continue
            with torch.no_grad():
                logits, _ = net(xt, m.unsqueeze(0))
            p = torch.softmax(logits[0], -1)
            choices.append(int(torch.argmax(p)) if greedy else int(torch.multinomial(p, 1, generator=gen)))
            masks.append(m)
        return choices, masks

    def update(self, xs, masks, acts, rewards):
        """Monte-Carlo returns from per-step rewards (HA6); each agent is trained only on its non-idle steps."""
        G, g = [], 0.0
        for r in reversed(rewards):
            g = r + HR.GAMMA * g
            G.append(g)
        G = torch.tensor(G[::-1], dtype=torch.float32)
        X = torch.as_tensor(np.stack(xs))
        for d, (net, opt) in enumerate(zip(self.nets, self.opts)):
            keep = [t for t in range(len(acts)) if acts[t][d] is not None]
            if not keep:
                continue
            M = torch.stack([masks[t][d] for t in keep])
            logits, v = net(X[keep], M)
            a = torch.tensor([acts[t][d] for t in keep]).unsqueeze(1)
            logp = torch.log_softmax(logits, -1).gather(1, a).squeeze(1)
            adv = G[keep] - v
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
    """Greedy evaluation policy, callable as policy(env). Counts the steps on which a honeypot was idle."""

    def __init__(self, agents: Agents, topo: Topology, gated: bool = True):
        self.agents, self.topo, self.gated = agents, topo, gated
        self.steps = self.idle_steps = 0

    def __call__(self, env):
        groups, _ = allowed_groups(env, self.topo, self.gated)
        choices, _ = self.agents.act(state(env), action_mask(groups), greedy=True)
        self.steps += 1
        self.idle_steps += any(c is None for c in choices)
        return joint_action(choices)


def selection_key(s: dict):
    """HA7: validation P1 (Hawkeyes' objective) where the fold has protection episodes, then E1."""
    return (s["P1"] if s["P1"] is not None else -1.0, s["E1"]) if CM.WORLD == "camlds" else (s["E1"],)


def train(train_runs, val_specs, cfg, seed, env_steps, max_steps, gated=True, n_evals=10, verbose=False):
    """HA6-HA7: A2C on the replay pool; the checkpoint with the best validation key is kept."""
    if not val_specs:
        raise ValueError("no validation specs")
    env_mod = E()
    CM.seed_all(seed)
    topo = Topology(train_runs)
    agents = Agents(env_mod.N_POS)
    gen = torch.Generator().manual_seed(seed)
    pool = env_mod.ReplayPool(train_runs, seed=900_000 + seed, meta=env_mod.scenario_metadata(cfg.goals))
    env = env_mod.CommandEngagementEnv(cfg, max_steps)
    marks = [int(round(env_steps * k / n_evals)) for k in range(1, n_evals + 1)]
    best = {"key": None, "state": None, "step": 0, "summary": None}
    curve, steps, episodes, nxt, t0 = [], 0, 0, 0, time.time()
    while steps < env_steps:
        env.reset(pool.next())
        xs, ms, acts, rews = [], [], [], []
        while not env.done:
            groups, _ = allowed_groups(env, topo, gated)
            x = state(env)
            choices, masks = agents.act(x, action_mask(groups), gen=gen)
            r, _, _ = env.step(joint_action(choices))
            xs.append(x), ms.append(masks), acts.append(choices), rews.append(float(r))
            steps += 1
        agents.update(xs, ms, acts, rews)
        episodes += 1
        while nxt < len(marks) and steps >= marks[nxt]:
            pol = HawkeyesPolicy(agents, topo, gated)
            s = CM.summary(CM.evaluate(pol, val_specs, cfg, max_steps))
            key = selection_key(s)
            curve.append({"step": steps, "val_E1": s["E1"], "val_P1": s["P1"],
                          "idle_share": pol.idle_steps / max(pol.steps, 1)})
            if best["key"] is None or key > best["key"]:
                best = {"key": key, "state": agents.state_dict(), "step": steps, "summary": s}
            if verbose:
                print(f"  step {steps:>9,}  episodes {episodes:>6}  val E1 {s['E1']:.3f}  val P1 {s['P1']}  "
                      f"idle {curve[-1]['idle_share']:.2f}", flush=True)
            nxt += 1
    agents.load_state_dict(best["state"])
    return {"agents": agents, "topology": topo, "curve": curve, "best_step": best["step"],
            "best_val": best["summary"], "episodes": episodes, "seconds": time.time() - t0,
            "init_zones": [env_mod.POSITIONS[z] for z in topo.init_zones],
            "links": sorted((env_mod.POSITIONS[a], env_mod.POSITIONS[b]) for a, b in topo.links)}


def smoke(world, steps, fold_index, seed):
    """Training and validation runs of one fold. No test spec is built."""
    CM.load_world(world)
    name, cfg, tr, va, ms = CM.world_data(fold_index, seed, repeats=2)
    res = train(tr, va, cfg, seed, steps, ms, n_evals=3, verbose=True)
    print(f"{world} fold {name} seed {seed}: {res['episodes']} episodes in {res['seconds']:.0f} s; best validation "
          f"{res['best_val']} at step {res['best_step']}; init zones {res['init_zones']}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["smoke"])
    ap.add_argument("--world", choices=["camlds", "casinolimit"], default="camlds")
    ap.add_argument("--steps", type=int, default=4000)
    ap.add_argument("--fold", type=int, default=0)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    smoke(a.world, a.steps, a.fold, a.seed)
