# -*- coding: utf-8 -*-
"""Adapted D3O-IIoT (Wushishi et al. 2026, Sci. Rep. 16:2389, DOI 10.1038/s41598-025-33426-4) inside EEMARL
2.0-response.

Kept from the paper: one single-agent Dueling DQN (22-128-64 shared, 64-32-1 value, 64-32-5 advantage; 15,558
parameters; Eqs. 9-13) choosing one of five deception decisions (honeypot, IP shuffle, fake telemetry, isolation,
no-op); uniform experience replay of 150,000 with minibatch 64 and one update per step once the buffer holds 64
(Alg. 1 l. 19-23); squared TD loss with a soft-updated target network, tau 0.001 (Eqs. 14-15); Adam lr 1e-4,
gradient clipping 1.0; epsilon-greedy from 1.0, times 0.995 after each episode, floor 0.08 (Eq. 17, Alg. 1 l. 28);
reward 0.70 A + 0.20 D - 0.06 F - 0.04 C with the paper's action costs (Eqs. 4-8); mechanism time-to-live
25 / 18 / 22 steps, isolation permanent, no-op keeps what is active (Eq. 23, Alg. 1 l. 17), held by D3O's own
controller; greedy deployment (Alg. 1 l. 30).

Adapted (REGISTER.md gives the reasons; ADDENDUM_1.1 declares the mapping): honeypot -> `low_network`, IP shuffle
-> `high_environment`, fake telemetry -> `lure_file`, isolation -> `lure_credential` (an access-redirection
proxy, not true isolation), no-op -> `ordinary`; `high_persona` unused. A decision is issued in the zone where the
attacker was last seen (the declared entry zone before command 0); an active mechanism is re-issued each step and
passes EEMARL's arbitration each step. Where that zone has no honeypot (zone 0) only no-op is executable. The first
decision is made before command 0 (no forced no-op). The 22 inputs are features EEMARL's actors can observe
together plus D3O's own TTL record. A = the command was engaged; D = engaged commands so far / 25; F = 0 (every
command is an attack). The risk gate (Eq. 3) is always open. Discount 0.99 and Adam eps 1e-5 are EEMARL's (the
paper gives neither).
"""
from __future__ import annotations

import copy
import random

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from common.core import E, trainer
from eemarl import device as DEV
from eemarl.envs.rules import ACTIONS

NAME = "d3o_iiot"
VERSION = "2.0"                    # 2.0: EEMARL 2.0-response port (D1.0 versions 1.0/1.1 not reused)
CODE_FILES = ("adapted_d3o/d3o.py",)

PAPER_ACTIONS = ("honeypot", "ip_shuffle", "fake_telemetry", "isolation", "no_op")
NO_OP = PAPER_ACTIONS.index("no_op")
ACTION_COST = np.asarray([0.05, 0.03, 0.02, 0.08, 0.001], np.float64)          # Eq. 8
TTL = (25.0, 18.0, 22.0, np.inf, 0.0)                                         # Eq. 23 (isolation permanent)
TTL_NORM = 25.0
EEMARL_CLASS = ("low_network", "high_environment", "lure_file", "lure_credential", "ordinary")   # addendum 1.1
CLASS_OF = np.asarray([ACTIONS.index(c) for c in EEMARL_CLASS], np.int64)

HP = {
    # D3O-IIoT (Eqs. 4-8, 14-17, 23; Alg. 1; setup text p. 9)
    "lr": 1e-4, "batch_size": 64, "replay_capacity": 150_000, "target_tau": 0.001, "epsilon_start": 1.0,
    "epsilon_min": 0.08, "epsilon_decay": 0.995, "grad_clip": 1.0, "tmax_engagement": 25.0,
    "w_mitigation": 0.70, "w_engagement": 0.20, "w_false_positive": 0.06, "w_cost": 0.04,
    "action_cost": ACTION_COST.tolist(), "ttl": [25, 18, 22, "permanent", 0],
    "action_map": list(EEMARL_CLASS),
    # EEMARL's settings where the paper is silent
    "discount": 0.99, "adam_eps": 1e-5,
}
if HP["discount"] != trainer.HP["gamma"]:
    raise RuntimeError("the discount must be EEMARL's (trainer.HP['gamma'])")

TACTIC_PHASE = {                   # D3O's attacker phases: 0 idle, 1 recon, 2 access, 3 lateral, 4 impact
    "reconnaissance": 1, "resource-development": 1,
    "initial-access": 2, "execution": 2, "persistence": 2, "privilege-escalation": 2, "defense-evasion": 2,
    "credential-access": 2,
    "discovery": 3, "lateral-movement": 3, "collection": 3, "command-and-control": 3,
    "exfiltration": 4, "impact": 4,
}


def _slug(name: str) -> str:
    return name.strip().lower().replace("&", "and").replace("_", "-").replace(" ", "-")


def label_phases() -> np.ndarray:
    """D3O phase (1-4) of each of the 81 technique labels; 0 is reserved for idle (no command seen yet)."""
    out = []
    for t in E.LABELS:
        k = _slug(E.TECHNIQUES[t]["tactic"])
        if k not in TACTIC_PHASE:
            raise ValueError(f"{t}: tactic {E.TECHNIQUES[t]['tactic']!r} has no D3O phase")
        out.append(TACTIC_PHASE[k])
    return np.asarray(out, np.int64)


class Controller:
    """D3O's own record of active mechanisms, one per defended zone (Eq. 23, Alg. 1 l. 17). A decision other than
    no-op starts its mechanism (with its TTL) in the zone where the attacker was last seen, replacing the one there;
    no-op keeps what is active. Nothing here reads hidden environment state."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.mech = np.full(E.N_AGENTS, NO_OP, np.int64)
        self.ttl = np.zeros(E.N_AGENTS, np.float64)

    def act(self, env, a: int) -> list:
        if a != NO_OP:
            ag = E.ZONE_AGENT.get(int(env.zone))
            if ag is None:
                raise RuntimeError("a mechanism was requested where the last-seen zone has no honeypot")
            self.mech[ag] = int(a)
            self.ttl[ag] = TTL[int(a)]
        return self.joint()

    def joint(self) -> list:
        """Every active mechanism, re-issued this step as its EEMARL class; `ordinary` elsewhere."""
        return [int(CLASS_OF[m]) if t > 0 else E.NULL for m, t in zip(self.mech, self.ttl)]

    def tick(self):
        """After the environment step: every finite TTL decreases by one; expired mechanisms end."""
        self.ttl = np.maximum(0.0, self.ttl - 1.0)
        self.mech[self.ttl <= 0] = NO_OP


def available(env) -> np.ndarray:
    """All five decisions where the last-seen zone has a honeypot; only no-op where it has none (zone 0). Before
    command 0 the last-seen zone is the declared entry zone. Never reads the next command or zone."""
    if E.ZONE_AGENT.get(int(env.zone)) is None:
        return np.asarray([NO_OP], np.int64)
    return np.arange(len(PAPER_ACTIONS), dtype=np.int64)


class State22:
    """22 declared, past-only inputs in [0, 1]: what EEMARL's four actors observe together, plus D3O's own TTLs.
    0-4   zone where the attacker was last seen (defended zones 1-3 by agent, or undefended); before command 0 the
          declared entry zone, as in EEMARL's local observations
    5-9   D3O phase of the last observed command (deepest of its labels); idle before command 0
    10-15 active mechanisms per EEMARL class (controller record) / 4
    16    a response engaged the last command      17  a lure points at a zone
    18    share of defended zones compromised      19  high-response load / K
    20    step / horizon                           21  mean remaining TTL (capped at 25) / 25
    Never read: the exposure flag, goal progress, compromise of undefended positions, the next command or zone."""

    def __init__(self):
        if E.N_AGENTS != 4 or E.N_ACTIONS != 6:
            raise ValueError("D3O adapter expects EEMARL's 4 zone agents and 6 response classes")
        self.phase = label_phases()

    def __call__(self, env, ctrl: Controller) -> np.ndarray:
        x = np.zeros(22, np.float32)
        ag = E.ZONE_AGENT.get(int(env.zone))
        x[ag if ag is not None else 4] = 1.0
        p = int(self.phase[list(env.cur_cmd)].max()) if env.cur_cmd else 0
        x[5 + p] = 1.0
        x[10:16] = np.bincount(ctrl.joint(), minlength=E.N_ACTIONS) / float(E.N_AGENTS)
        x[16] = float(np.any(env.my_engaged))
        x[17] = float(env.pending >= 0)
        x[18] = float(np.mean([env.compromised[z] for z in E.AGENT_ZONE]))
        x[19] = min(1.0, env.load / max(1.0, float(env.cfg.k_capacity)))
        x[20] = min(1.0, env.t / max(1.0, float(env.max_steps)))
        x[21] = float(np.mean(np.minimum(ctrl.ttl, TTL_NORM) / TTL_NORM))
        if not np.isfinite(x).all() or x.min() < 0 or x.max() > 1:
            raise RuntimeError("D3O state is not finite and in [0, 1]")
        return x


class DuelingDQN(nn.Module):
    """Eqs. 9-13: 22-128-64 shared (ReLU), value 64-32-1, advantage 64-32-5, mean-subtracted advantages."""

    def __init__(self):
        super().__init__()
        self.shared = nn.Sequential(nn.Linear(22, 128), nn.ReLU(), nn.Linear(128, 64), nn.ReLU())
        self.value = nn.Sequential(nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 1))
        self.advantage = nn.Sequential(nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, len(PAPER_ACTIONS)))

    def forward(self, x):
        h = self.shared(x)
        v, a = self.value(h), self.advantage(h)
        return v + a - a.mean(dim=-1, keepdim=True)


def parameter_count(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


class ReplayBuffer:
    """Uniform replay with the paper's capacity (oldest transitions overwritten)."""

    def __init__(self, capacity: int, dim: int = 22):
        self.s = np.empty((capacity, dim), np.float32)
        self.a = np.empty(capacity, np.int64)
        self.r = np.empty(capacity, np.float32)
        self.s2 = np.empty((capacity, dim), np.float32)
        self.d = np.empty(capacity, np.float32)
        self.capacity, self.n, self.i = int(capacity), 0, 0

    def __len__(self):
        return self.n

    def add(self, s, a, r, s2, d):
        i = self.i
        self.s[i], self.a[i], self.r[i], self.s2[i], self.d[i] = s, a, r, s2, d
        self.i = (i + 1) % self.capacity
        self.n = min(self.n + 1, self.capacity)

    def sample(self, n: int, rng: np.random.Generator):
        ix = rng.integers(self.n, size=n)
        return (torch.from_numpy(self.s[ix]), torch.from_numpy(self.a[ix]), torch.from_numpy(self.r[ix]),
                torch.from_numpy(self.s2[ix]), torch.from_numpy(self.d[ix]))


def d3o_reward(env, info: dict, a: int) -> float:
    """Eq. 4 after the step: A = this command was engaged (Eq. 5: the attacker trapped / confused / contained);
    D = engaged commands so far / t_max 25, capped at 1 (Eq. 6); F = 0 (Eq. 7: no benign traffic here);
    C = the paper's cost of the decision taken (Eq. 8)."""
    A = float(info["engaged"])
    D = min(1.0, float(env.dwell) / HP["tmax_engagement"])
    return (HP["w_mitigation"] * A + HP["w_engagement"] * D - HP["w_false_positive"] * 0.0
            - HP["w_cost"] * float(ACTION_COST[int(a)]))


def td_update(online, target, opt, batch):
    """Eqs. 14-15: squared TD error against the target network's max (masked at an episode end), gradient
    clipping 1.0, then the soft target update."""
    s, a, r, s2, d = batch
    with torch.no_grad():
        y = r + HP["discount"] * (1.0 - d) * target(s2).max(dim=1).values
    q = online(s).gather(1, a[:, None]).squeeze(1)
    loss = F.mse_loss(q, y)
    opt.zero_grad(set_to_none=True)
    loss.backward()
    nn.utils.clip_grad_norm_(online.parameters(), HP["grad_clip"])
    opt.step()
    with torch.no_grad():                                 # Eq. 15, all tensors at once
        tps = list(target.parameters())
        torch._foreach_mul_(tps, 1.0 - HP["target_tau"])
        torch._foreach_add_(tps, list(online.parameters()), alpha=HP["target_tau"])
    return float(loss)


def greedy(model, x: np.ndarray, allowed: np.ndarray) -> int:
    if len(allowed) == 1:
        return int(allowed[0])
    with torch.no_grad():
        q = model(torch.from_numpy(x).unsqueeze(0))[0]
    return int(allowed[int(torch.argmax(q[torch.from_numpy(allowed)]))])


def _state(m: nn.Module) -> dict:
    return {k: v.detach().cpu().clone() for k, v in m.state_dict().items()}


class Policy:
    """Deployment (Alg. 1 l. 30): greedy decision, the same controller (TTLs) as in training. EEMARL's evaluator
    interleaves episodes, so each episode (env) keeps its own controller; `begin` starts it at reset."""

    def __init__(self, state_dict: dict):
        self.model = DuelingDQN()
        self.model.load_state_dict(state_dict)
        self.model.eval()
        self.enc = State22()
        self.eps = {}

    def begin(self, env):
        self.eps[id(env)] = [Controller(), None]

    def __call__(self, env):
        rec = self.eps.get(id(env))
        if rec is None or env.t == 0:
            rec = self.eps[id(env)] = [Controller(), None]
        ctrl, last = rec
        if last is not None:
            if env.t != last + 1:
                raise RuntimeError("the D3O policy must be called once before every step")
            ctrl.tick()                                   # one environment step since the last decision
        rec[1] = env.t
        return ctrl.act(env, greedy(self.model, self.enc(env, ctrl), available(env)))


def _seed_all(seed: int):
    random.seed(seed)
    np.random.seed(seed % (2 ** 32))
    torch.manual_seed(seed)


def train(ctx):
    """Algorithm 1 over EEMARL's training runs for ctx.env_steps environment steps; EEMARL's selection rule at
    ctx.checks."""
    DEV.configure("cpu", 1)
    _seed_all(ctx.seed)
    rng = np.random.default_rng(ctx.seed)
    online = DuelingDQN()
    if parameter_count(online) != 15_558:
        raise RuntimeError(f"D3O has {parameter_count(online)} parameters; the paper states 15,558")
    target = copy.deepcopy(online).eval()
    opt = torch.optim.Adam(online.parameters(), lr=HP["lr"], eps=HP["adam_eps"], foreach=True)
    replay = ReplayBuffer(HP["replay_capacity"])
    enc, ctrl = State22(), Controller()
    pool, env = ctx.pool(), ctx.env()
    checks = set(ctx.checks)
    eps = HP["epsilon_start"]
    steps = episodes = updates = denied = forced = 0
    counts = np.zeros(len(PAPER_ACTIONS), np.int64)
    loss_sum, loss_n, rew_sum = 0.0, 0, 0.0
    log = []
    while steps < ctx.env_steps:
        env.reset(pool.next())                            # Alg. 1 l. 8
        ctrl.reset()
        episodes += 1
        s = enc(env, ctrl)                                # l. 9: the reset state (before command 0)
        while not env.done and steps < ctx.env_steps:
            allowed = available(env)
            forced += int(len(allowed) == 1)
            if rng.random() < eps:                        # l. 11, Eq. 16
                a = int(allowed[int(rng.integers(len(allowed)))])
            else:
                a = greedy(online, s, allowed)
            _, done, info = env.step(ctrl.act(env, a))    # l. 12
            ctrl.tick()                                   # l. 17: TTLs (Eq. 23)
            s2 = enc(env, ctrl)                           # l. 16
            r = d3o_reward(env, info, a)                  # l. 14-15
            replay.add(s, a, r, s2, float(done))          # l. 18
            steps += 1
            counts[a] += 1
            denied += info["denied"]
            rew_sum += r
            if len(replay) >= HP["batch_size"]:           # l. 19-23
                loss_sum += td_update(online, target, opt, replay.sample(HP["batch_size"], rng))
                loss_n += 1
                updates += 1
            s = s2                                        # l. 25
            if steps in checks:
                st = _state(online)
                ctx.check(steps, Policy(st), st, episodes)
                log.append([steps, episodes, updates, eps, loss_sum / max(loss_n, 1), rew_sum / steps])
                loss_sum, loss_n = 0.0, 0
        eps = max(HP["epsilon_min"], HP["epsilon_decay"] * eps)      # l. 28: after each episode

    best = ctx.best
    sel = {f"q_selected__{n.replace('.', '_')}": v.numpy() for n, v in best["payload"].items()}
    flat = torch.cat([p.detach().reshape(-1) for p in online.parameters()]).numpy()
    return {"policy": Policy(best["payload"]), "best_step": best["step"], "best_validation": best["summary"],
            "curve": ctx.curve, "episodes": episodes,
            "params": {**sel, "q_final_flat": flat},
            "extra": {"env_steps_taken": steps, "updates": updates, "epsilon_final": eps,
                      "denied_requests": int(denied), "forced_noop_decisions": int(forced),
                      "training_decisions": dict(zip(PAPER_ACTIONS, counts.tolist())),
                      "check_log_columns": ["env_steps", "episodes", "updates", "epsilon", "mean_td_loss",
                                            "mean_reward_so_far"],
                      "check_log": log}}
