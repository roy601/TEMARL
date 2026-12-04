# -*- coding: utf-8 -*-
"""Hawkeyes (Do Hoang et al., Computer Networks 276 (2026) 111982) adapted to TEMARL's frozen deception
environment (CAM-LDS D1.0 and CasinoLimit CL-D1.0). See ADAPTATION_REGISTER.md for every component.

Kept from the paper (as rebuilt in reproductions/hawkeyes2025/, decisions 9-19): D = 2 honeypot agents, one
A2C actor-critic each (trunk 2048-1024-512-64, ReLU, softmax actor, linear critic, PyTorch default init), a
shared reward, Adam 1e-3, discount 0.99, value-loss weight 0.5, no entropy term, no gradient clipping, one
update at the end of every episode with Monte-Carlo returns; state = the network monitor's compromise alerts;
greedy evaluation (most probable allowed action). Reward: +1 when the attacker is trapped by a honeypot, -1
when the critical asset falls (Eq. 11).

Two arms:
  ungated (primary)  Hawkeyes' own MARL variant without the high-level gate (paper Scenario 2). Same
                     information as TEMARL's agents; no target-zone knowledge.
  gated   (side)     Hawkeyes' full HMARL with the gate of Eq. 5. The gate needs the critical asset, so this
                     arm is told the scenario's target zone, which TEMARL is never told. CAM-LDS only (no
                     target zone exists in CasinoLimit). Reported descriptively, never as the main result.
"""
from __future__ import annotations

import importlib.util
import random
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import torch

VERSION = "1.0"
ARMS = ("ungated", "gated")

PAPER_HP = {                 # Table 1 and Algorithm 1 (rebuild decisions 14-16)
    "n_honeypots": 2,
    "trunk": [2048, 1024, 512, 64],
    "lr": 1e-3,
    "gamma": 0.99,
    "value_coef": 0.5,
    "entropy_coef": 0.0,     # none listed
    "grad_clip": None,       # none listed
    "update": "end of every episode, Monte-Carlo returns",
    "evaluation": "greedy (most probable allowed action)",
    "reward_trap": 1.0,      # Eq. 11: attacker trapped
    "reward_loss": -1.0,     # Eq. 11: critical asset compromised
}

REBUILD = Path(__file__).resolve().parents[3] / "reproductions" / "hawkeyes2025"


def _load_rebuild():
    """The rebuild's run.py under its own name: ActorCritic and Table 1 constants, unchanged."""
    if "hawkeyes_rebuild_run" in sys.modules:
        return sys.modules["hawkeyes_rebuild_run"]
    sys.path.insert(0, str(REBUILD))
    spec = importlib.util.spec_from_file_location("hawkeyes_rebuild_run", REBUILD / "run.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["hawkeyes_rebuild_run"] = mod
    spec.loader.exec_module(mod)
    return mod


HR = _load_rebuild()
if (HR.LR, HR.GAMMA, HR.VALUE_COEF) != (PAPER_HP["lr"], PAPER_HP["gamma"], PAPER_HP["value_coef"]):
    raise RuntimeError("the Hawkeyes rebuild's Table 1 constants changed")


# ----------------------------------------------------------------------------- actions
def n_types(E):
    return E.N_ACTIONS - 1                    # decoy types 1..5 (0 = no decoy)


def n_actions(E):
    return E.N_AGENTS * n_types(E)            # 4 zones x 5 types = 20


def decode(E, a: int):
    """Action -> (zone index, decoy type)."""
    zi, k = divmod(int(a), n_types(E))
    return zi, k + 1


def joint_action(E, choices) -> np.ndarray:
    """Honeypot choices (None = idle) -> one decoy per zone; the masks guarantee different zones."""
    acts = np.zeros(E.N_AGENTS, np.int64)
    for a in choices:
        if a is None:
            continue
        zi, d = decode(E, a)
        if acts[zi] != E.NULL:
            raise RuntimeError("two honeypots in one zone (the mask should prevent it)")
        acts[zi] = d
    return acts


# ----------------------------------------------------------------------------- state
def state(E, env) -> np.ndarray:
    """Compromise alerts of the four defended zones (Hawkeyes' M_com, FNR = FPR = 0). Restricted to the defended
    zones because TEMARL's agents see only those (local_obs O_MYCOMP); Internet and Firewall are not given."""
    return np.asarray([env.compromised[z] for z in E.AGENT_ZONE], np.float32)


# ----------------------------------------------------------------------------- reward
def reward(env, info) -> float:
    """Eq. 11 per attacker command: +1 when a honeypot trapped (engaged) it, -1 at the step the critical asset
    falls (the attacker reaches its objective). In this environment a trap does not end the episode."""
    r = PAPER_HP["reward_trap"] if info["engaged"] else 0.0
    if env.done and env.objective:
        r += PAPER_HP["reward_loss"]
    return r


# ----------------------------------------------------------------------------- gate (gated arm only)
class Topology:
    """Entry zones and DIRECTED zone links (a -> b when b follows a), from the fold's TRAINING runs only."""

    def __init__(self, E, train_runs):
        self.E = E
        self.links, first = set(), Counter()
        zones = set(E.AGENT_ZONE)
        for r in train_runs:
            seq = [E.POS_ID[z] for z in r["positions"]]
            for a, b in zip(seq, seq[1:]):
                if a != b:
                    self.links.add((a, b))
            defended = [p for p in seq if p in zones]
            if defended:
                first[defended[0]] += 1
        self.init_zones = sorted(first) or list(E.AGENT_ZONE)

    def groups(self, zones):
        return sorted(self.E.AGENT_ZONE.index(z) for z in zones if z in self.E.AGENT_ZONE)


def allowed_groups(E, env, topo, arm):
    """ungated: every zone. gated: Hawkeyes' Eq. 5 -- 'init' with no alert; 'crit' when an alerted defended
    zone has a directed link into the critical zone (or is it); otherwise every zone. The critical zone is
    the scenario's target (the declared extra knowledge of this arm)."""
    every = list(range(E.N_AGENTS))
    if arm == "ungated":
        return every
    alerted = [z for z in E.AGENT_ZONE if env.compromised[z] > 0]
    if not alerted:
        return topo.groups(topo.init_zones) or every
    tgt = int(env.target)
    if tgt in E.AGENT_ZONE and any(p == tgt or (p, tgt) in topo.links for p in alerted):
        return topo.groups({tgt} | {z for z in E.AGENT_ZONE if (z, tgt) in topo.links}) or every
    return every


def action_mask(E, groups) -> torch.Tensor:
    m = torch.zeros(n_actions(E), dtype=torch.bool)
    k = n_types(E)
    for g in groups:
        m[g * k:(g + 1) * k] = True
    return m


# ----------------------------------------------------------------------------- agents
class Agents:
    """D = 2 independent A2C actor-critics, shared reward. The second honeypot may not choose the first one's
    zone (a zone holds one decoy); if no other allowed zone exists it is idle that step and not trained on it."""

    def __init__(self, E, n_in: int, device: str = "cpu"):
        self.E, self.device = E, torch.device(device)
        self.nets = [HR.ActorCritic(n_in, n_actions(E)).to(self.device) for _ in range(PAPER_HP["n_honeypots"])]
        self.opts = [torch.optim.Adam(n.parameters(), lr=PAPER_HP["lr"]) for n in self.nets]
        self._probs = {}         # (agent, state, mask) -> probabilities; valid until the weights change

    def _p(self, d, x, m):
        """Action probabilities. The state is four 0/1 alerts, so inputs repeat; the forward pass is
        deterministic, so the cache returns exactly what the network would. Cleared whenever weights change."""
        key = (d, x.tobytes(), m.numpy().tobytes())
        p = self._probs.get(key)
        if p is None:
            with torch.no_grad():
                logits, _ = self.nets[d](torch.as_tensor(x, device=self.device).unsqueeze(0),
                                         m.to(self.device).unsqueeze(0))
            p = self._probs[key] = torch.softmax(logits[0], -1).cpu()     # sampling stays on the CPU generator
        return p

    def act(self, x, mask, greedy=False, gen=None):
        k = n_types(self.E)
        choices, masks, m = [], [], mask
        for d, net in enumerate(self.nets):
            if d > 0 and choices[-1] is not None:
                z = decode(self.E, choices[-1])[0]
                m = m.clone()
                m[z * k:(z + 1) * k] = False
            if not bool(m.any()):
                choices.append(None), masks.append(m)
                continue
            p = self._p(d, x, m)
            choices.append(int(torch.argmax(p)) if greedy else int(torch.multinomial(p, 1, generator=gen)))
            masks.append(m)
        return choices, masks

    def update(self, xs, masks, acts, rewards):
        """Monte-Carlo returns G_t = r_t + gamma G_{t+1}; loss = -sum log pi (G - V) + 0.5 sum (G - V)^2."""
        G, g = [], 0.0
        for r in reversed(rewards):
            g = r + PAPER_HP["gamma"] * g
            G.append(g)
        self._probs.clear()
        G = torch.tensor(G[::-1], dtype=torch.float32, device=self.device)
        X = torch.as_tensor(np.stack(xs), device=self.device)
        for d, (net, opt) in enumerate(zip(self.nets, self.opts)):
            keep = [t for t in range(len(acts)) if acts[t][d] is not None]
            if not keep:
                continue
            M = torch.stack([masks[t][d] for t in keep]).to(self.device)
            logits, v = net(X[keep], M)
            a = torch.tensor([acts[t][d] for t in keep], device=self.device).unsqueeze(1)
            logp = torch.log_softmax(logits, -1).gather(1, a).squeeze(1)
            adv = G[keep] - v
            loss = -(logp * adv.detach()).sum() + PAPER_HP["value_coef"] * (adv ** 2).sum()
            opt.zero_grad()
            loss.backward()
            opt.step()

    def state_dict(self):
        return [{k: v.detach().cpu().clone() for k, v in n.state_dict().items()} for n in self.nets]

    def load_state_dict(self, sd):
        self._probs.clear()
        for n, s in zip(self.nets, sd):
            n.load_state_dict(s)


class HawkeyesPolicy:
    """Greedy evaluation policy, callable as policy(env). Counts the steps on which a honeypot was idle."""

    def __init__(self, E, agents: Agents, topo, arm: str):
        self.E, self.agents, self.topo, self.arm = E, agents, topo, arm
        self.steps = self.idle_steps = 0

    def __call__(self, env):
        groups = allowed_groups(self.E, env, self.topo, self.arm)
        choices, _ = self.agents.act(state(self.E, env), action_mask(self.E, groups), greedy=True)
        self.steps += 1
        self.idle_steps += any(c is None for c in choices)
        return joint_action(self.E, choices)


def make_policy(E, nets_state, train_runs, arm, device="cpu"):
    agents = Agents(E, E.N_AGENTS, device)
    agents.load_state_dict(nets_state)
    return HawkeyesPolicy(E, agents, Topology(E, train_runs), arm)


def selection_key(world, s):
    """Checkpoint rule (Hawkeyes' objective is protection): CAM-LDS validation P1, then E1 (folds without a
    protection episode use E1 only); CasinoLimit validation E1 (no P1 exists)."""
    if world == "camlds":
        return (s["P1"] if s["P1"] is not None else -1.0, s["E1"])
    return (s["E1"],)


def _seed_all(s):
    random.seed(s)
    np.random.seed(s % 2 ** 32)
    torch.manual_seed(s)


def train(E, evaluate, summary, world, train_runs, val_specs, cfg, seed, env_steps, max_steps, arm,
          n_checks=10, verbose=False, device="cpu"):
    """One episode = one replayed training run; update after every episode. Validation at ten evenly spaced step
    marks; the checkpoint with the best selection key is kept (first maximum wins). Test data never read."""
    if arm not in ARMS:
        raise ValueError(arm)
    if arm == "gated" and world != "camlds":
        raise ValueError("the gated arm needs a target zone; CasinoLimit has none")
    _seed_all(seed)
    topo = Topology(E, train_runs)
    agents = Agents(E, E.N_AGENTS, device)
    gen = torch.Generator().manual_seed(seed)
    pool = E.ReplayPool(train_runs, seed=900_000 + seed, meta=E.scenario_metadata(cfg.goals))
    env = E.CommandEngagementEnv(cfg, max_steps)
    marks = [int(round(env_steps * c / n_checks)) for c in range(1, n_checks + 1)]
    best = {"key": None, "state": None, "step": 0, "summary": None}
    curve, recent, steps, episodes, nxt = [], [], 0, 0, 0
    while steps < env_steps:
        env.reset(pool.next())
        xs, ms, acts, rews = [], [], [], []
        while not env.done:
            x = state(E, env)
            choices, masks = agents.act(x, action_mask(E, allowed_groups(E, env, topo, arm)), gen=gen)
            _, _, info = env.step(joint_action(E, choices))
            xs.append(x), ms.append(masks), acts.append(choices), rews.append(reward(env, info))
            steps += 1
        agents.update(xs, ms, acts, rews)
        recent.append(env.dwell)
        episodes += 1
        while nxt < len(marks) and steps >= marks[nxt]:
            pol = HawkeyesPolicy(E, agents, topo, arm)
            s = summary(evaluate(pol, val_specs, cfg, max_steps))
            key = selection_key(world, s)
            curve.append({"step": steps, "episodes": episodes, "val_E1": s["E1"], "val_P1": s["P1"],
                          "idle_share": pol.idle_steps / max(pol.steps, 1),
                          "train_dwell": float(np.mean(recent[-400:]))})
            if best["key"] is None or key > best["key"]:
                best = {"key": key, "state": agents.state_dict(), "step": steps, "summary": s}
            if verbose:
                print(f"  step {steps:>9,}  episodes {episodes:>7,}  val E1 {s['E1']:.3f}  val P1 {s['P1']}  "
                      f"idle {curve[-1]['idle_share']:.2f}", flush=True)
            nxt += 1
    return {"state": best["state"], "best_step": best["step"], "best_val": best["summary"], "curve": curve,
            "episodes": episodes, "init_zones": [E.POSITIONS[z] for z in topo.init_zones],
            "links": sorted([E.POSITIONS[a], E.POSITIONS[b]] for a, b in topo.links)}
