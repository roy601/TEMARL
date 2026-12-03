# -*- coding: utf-8 -*-
"""D3O-IIoT adapted to TEMARL's frozen deception environment (CAM-LDS D1.0 and CasinoLimit CL-D1.0).

This keeps the paper's single-agent Dueling-DQN, five high-level decisions, experience replay, target
network, epsilon schedule, optimizer, multi-objective reward weights and action costs, and the
time-to-live of each deception mechanism (Eq. 23, Alg. 1 l. 17), kept by the defender's controller so the
shared environment stays unchanged. It does not claim to reproduce the paper's IIoT experiment. See
README.md and PROTOCOL.md for every adaptation.

v1.0 (2026-12-03, never run) -> v1.1 (review): the 22 inputs use only what TEMARL's agents can observe
together (no exposure flag, no goal progress, no compromise of undefended positions, no Internet vs
Firewall distinction); mechanism TTLs added; CasinoLimit supported.
"""
from __future__ import annotations

import copy
import random
from collections import deque
from dataclasses import dataclass

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F


VERSION = "1.1"
PAPER_ACTIONS = ("honeypot", "ip_shuffle", "fake_telemetry", "isolation", "no_op")
NO_OP = PAPER_ACTIONS.index("no_op")
ACTION_COST = np.asarray([0.05, 0.03, 0.02, 0.08, 0.001], np.float32)      # paper Eq. 8
# Paper Eq. 23 and Sec. "Deception mechanism dynamics": honeypot 25, IP shuffling 18, fake telemetry 22,
# isolation permanent. One time step = one attacker command here.
TTL = (25.0, 18.0, 22.0, np.inf, 0.0)
TTL_NORM = 25.0

# Paper: alpha, beta, gamma, delta.  Here gamma_reward is named explicitly so
# it cannot be confused with the (unreported) temporal discount factor.
REWARD_WEIGHTS = {"mitigation": 0.70, "engagement": 0.20,
                  "false_positive": 0.06, "cost": 0.04}

HP = {
    "lr": 1e-4,                 # paper, Sec. Dueling DQN / training setup
    "discount": 0.99,           # not reported by D3O; TEMARL D1.0 value
    "batch_size": 64,           # paper
    "replay_capacity": 150_000, # paper
    "target_tau": 0.001,        # paper
    "epsilon_start": 1.0,       # paper Algorithm 1
    "epsilon_min": 0.08,        # paper
    "epsilon_decay": 0.995,     # paper; applied after each episode
    "grad_clip": 1.0,           # paper
    "tmax_engagement": 25.0,    # paper Eq. 6
}

TACTIC_PHASE = {
    # D3O's five attacker phases: idle, reconnaissance, access, lateral, impact.
    "reconnaissance": 1, "resource-development": 1,
    "initial-access": 2, "execution": 2, "persistence": 2,
    "privilege-escalation": 2, "defense-evasion": 2, "credential-access": 2,
    "discovery": 3, "lateral-movement": 3, "collection": 3,
    "command-and-control": 3,
    "exfiltration": 4, "impact": 4,
}

STATE_SCHEMA = (
    "attacker_seen_in_defended_zone_one_hot[4] + undefended_position[1]",
    "attack_phase_one_hot[5]", "active_mechanism_histogram_over_TEMARL_actions[6]",
    "last_command_engaged", "lure_pending", "compromised_fraction_of_defended_zones",
    "capacity_load", "normalised_step", "mean_remaining_ttl",
)


def _slug(x: str) -> str:
    return x.strip().lower().replace("&", "and").replace("_", "-").replace(" ", "-")


def label_phases(E) -> np.ndarray:
    """Map each frozen CAM-LDS technique label to one of D3O's four attack
    phases; phase 0 is reserved for the pre-command idle state."""
    out = []
    for token in E.LABELS:
        info = E.TECHNIQUES[token]
        tactic = info.get("tactic") if isinstance(info, dict) else None
        if tactic is None:
            from vocab_v2 import tactic_of
            tactic = tactic_of(info["id"])
        key = _slug(tactic)
        if key not in TACTIC_PHASE:
            raise ValueError(f"{token}: unsupported ATT&CK tactic {tactic!r}")
        out.append(TACTIC_PHASE[key])
    return np.asarray(out, np.int64)


class Controller:
    """The defender's own record of active deception mechanisms, one per defended zone (TEMARL agent).

    Paper Eq. 23 / Alg. 1 l. 17: a mechanism stays active for its TTL, then expires; isolation is
    permanent; no-op keeps the current state. A new mechanism in a zone replaces the one there (a TEMARL
    agent holds one decoy at a time). Nothing here reads the environment's hidden state."""

    def __init__(self, E):
        self.E = E
        self.amap = temarl_action_map(E)
        self.reset()

    def reset(self):
        self.decoy = np.full(self.E.N_AGENTS, self.E.NULL, np.int64)
        self.ttl = np.zeros(self.E.N_AGENTS, np.float64)

    def act(self, env, paper_action: int) -> list:
        """Deploy `paper_action` in the last observed defended zone, then return the joint action of
        every active mechanism. No decoy before the first command, none at an undefended position."""
        E = self.E
        if paper_action != NO_OP and env.cur_cmd:
            ag = E.ZONE_AGENT.get(env.zone)
            if ag is not None:
                self.decoy[ag] = self.amap[int(paper_action)]
                self.ttl[ag] = TTL[int(paper_action)]
        return [int(d) if t > 0 else E.NULL for d, t in zip(self.decoy, self.ttl)]

    def tick(self):
        """After the environment step: every finite TTL decreases by one (Eq. 23)."""
        self.ttl = np.maximum(0.0, self.ttl - 1.0)
        self.decoy[self.ttl <= 0] = self.E.NULL


class State22:
    """Declared, past-only 22 features, all observable by TEMARL's agents together (their local
    observations and command history) or kept by D3O's own controller. Never read: the exposure flag,
    the attacker's goal progress, the compromise of undefended positions, the next command or zone."""

    def __init__(self, E):
        if E.N_AGENTS != 4 or E.N_ACTIONS != 6:
            raise ValueError("D3O adapter expects TEMARL's 4 zone agents and 6 actions")
        self.E = E
        self.phase = label_phases(E)

    def __call__(self, env, ctrl: Controller) -> np.ndarray:
        E = self.E
        x = np.zeros(22, np.float32)
        if env.cur_cmd:                                              # 0:5 where the last command ran
            ag = E.ZONE_AGENT.get(env.zone)
            x[ag if ag is not None else 4] = 1.0
        p = 0 if not env.cur_cmd else int(self.phase[list(env.cur_cmd)].max())
        x[5 + p] = 1.0                                               # 5:10 attack phase
        active = np.where(ctrl.ttl > 0, ctrl.decoy, E.NULL)
        x[10:16] = np.bincount(active, minlength=E.N_ACTIONS) / float(E.N_AGENTS)
        x[16] = float(np.any(env.my_engaged))                        # an agent's decoy engaged the last command
        x[17] = float(env.pending >= 0)                              # a lure points at a zone (O_WIRED)
        x[18] = float(np.mean([env.compromised[z] for z in E.AGENT_ZONE]))   # each agent's O_MYCOMP
        x[19] = min(1.0, env.load / max(1.0, float(env.cfg.k_capacity)))    # O_LOAD
        x[20] = min(1.0, env.t / max(1.0, float(env.max_steps)))            # O_STEP
        x[21] = float(np.mean(np.minimum(ctrl.ttl, TTL_NORM) / TTL_NORM))   # D3O's own TTL counters
        if not np.isfinite(x).all() or x.min() < 0 or x.max() > 1:
            raise RuntimeError("D3O state is not finite and normalized to [0,1]")
        return x


def temarl_action_map(E) -> tuple[int, ...]:
    """Fixed semantic adapter, declared before results.

    D3O mechanism -> TEMARL D3FEND action
      honeypot       -> decoy_network_resource
      IP shuffle     -> decoy_environment
      fake telemetry -> decoy_file
      isolation      -> decoy_credential (access-redirection proxy; not true isolation)
      no-op          -> null_response
    """
    wanted = ("decoy_network_resource", "decoy_environment", "decoy_file",
              "decoy_credential", "null_response")
    return tuple(E.ACTIONS.index(a) for a in wanted)


def available_actions(E, env) -> np.ndarray:
    """The first command and undefended positions have no observable defended
    zone, so only no-op is executable.  This never peeks at the next zone."""
    if not env.cur_cmd or E.ZONE_AGENT.get(env.zone) is None:
        return np.asarray([NO_OP], np.int64)
    return np.arange(len(PAPER_ACTIONS), dtype=np.int64)


def joint_action(E, env, paper_action: int) -> list[int]:
    """One decision without persistence (used by tests): the mapped decoy in the last observed defended
    zone. D3O does not choose a zone, so the location rule is borrowed from TEMARL's reactive baseline.
    It never inspects the next recorded zone. Training and evaluation use Controller (with TTLs)."""
    c = Controller(E)
    return c.act(env, paper_action)


class DuelingDQN(nn.Module):
    """Exact paper topology: 22-128-64 shared, 64-32-1 value stream,
    64-32-5 advantage stream (15,558 trainable parameters)."""

    def __init__(self):
        super().__init__()
        self.shared = nn.Sequential(nn.Linear(22, 128), nn.ReLU(),
                                    nn.Linear(128, 64), nn.ReLU())
        self.value = nn.Sequential(nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 1))
        self.advantage = nn.Sequential(nn.Linear(64, 32), nn.ReLU(), nn.Linear(32, 5))

    def forward(self, x):
        h = self.shared(x)
        v = self.value(h)
        a = self.advantage(h)
        return v + a - a.mean(dim=-1, keepdim=True)


def parameter_count(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


class ReplayBuffer:
    """Preallocated uniform replay buffer matching the paper's capacity."""

    def __init__(self, capacity: int, state_dim: int = 22):
        self.capacity = int(capacity)
        self.s = np.empty((capacity, state_dim), np.float32)
        self.a = np.empty(capacity, np.int64)
        self.r = np.empty(capacity, np.float32)
        self.s2 = np.empty((capacity, state_dim), np.float32)
        self.done = np.empty(capacity, np.float32)
        self.n = 0
        self.i = 0

    def __len__(self):
        return self.n

    def add(self, s, a, r, s2, done):
        i = self.i
        self.s[i], self.a[i], self.r[i], self.s2[i], self.done[i] = s, a, r, s2, done
        self.i = (i + 1) % self.capacity
        self.n = min(self.n + 1, self.capacity)

    def sample(self, n: int, rng: np.random.Generator, device):
        ix = rng.integers(self.n, size=n)
        return (torch.as_tensor(self.s[ix], device=device),
                torch.as_tensor(self.a[ix], device=device),
                torch.as_tensor(self.r[ix], device=device),
                torch.as_tensor(self.s2[ix], device=device),
                torch.as_tensor(self.done[ix], device=device))


def d3o_reward(env, info: dict, paper_action: int) -> tuple[float, dict]:
    """Paper Eq. 4 on events available in unchanged CAM-LDS.

    A_t = current command engaged/mitigated; D_t = cumulative engaged commands
    divided by paper t_max=25; F_t=0 because CAM-LDS contains attack executions
    and no benign traffic; C_t is the paper's action cost.
    """
    mitigation = float(info["engaged"])
    engagement = min(1.0, float(env.dwell) / HP["tmax_engagement"])
    false_positive = 0.0
    cost = float(ACTION_COST[int(paper_action)])
    w = REWARD_WEIGHTS
    reward = (w["mitigation"] * mitigation + w["engagement"] * engagement
              - w["false_positive"] * false_positive - w["cost"] * cost)
    return float(reward), {"A": mitigation, "D": engagement, "F": false_positive, "C": cost}


@dataclass
class TrainResult:
    state_dict: dict
    best_step: int
    best_val: dict
    curve: list
    episodes: int
    updates: int
    epsilon: float


class D3OPolicy:
    """Deployment (Alg. 1 l. 30): greedy action, with the same controller (TTLs) as in training.
    E.run_episode calls begin() at reset, then the policy once before every step."""

    def __init__(self, E, state_dict: dict, device="cpu"):
        self.E = E
        self.device = torch.device(device)
        self.model = DuelingDQN().to(self.device)
        self.model.load_state_dict(state_dict)
        self.model.eval()
        self.state = State22(E)
        self.ctrl = Controller(E)
        self.started = False

    def begin(self, env):
        self.ctrl.reset()
        self.started = False

    @torch.no_grad()
    def __call__(self, env):
        if self.started:
            self.ctrl.tick()                       # one environment step has happened since the last call
        self.started = True
        allowed = available_actions(self.E, env)
        if len(allowed) == 1:
            a = int(allowed[0])
        else:
            q = self.model(torch.as_tensor(self.state(env, self.ctrl), device=self.device).unsqueeze(0))[0]
            qi = torch.as_tensor(allowed, dtype=torch.long, device=q.device)
            a = int(allowed[torch.argmax(q[qi]).item()])
        return self.ctrl.act(env, a)


def _seed_all(seed: int):
    random.seed(seed)
    np.random.seed(seed % (2 ** 32))
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def _cpu_state(model: nn.Module) -> dict:
    return {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}


def train(E, evaluate, summary, train_runs, val_specs, cfg, seed: int,
          env_steps: int, max_steps: int, device="cpu", n_checks: int = 10) -> TrainResult:
    """Train D3O for TEMARL's matched environment-step budget.

    D3O's paper budget was 200 x 200 <= 40,000 steps.  The default runner uses
    TEMARL's 2,000,000 steps because the requested comparison matches effort;
    this difference is recorded in every cell.
    """
    _seed_all(seed)
    device = torch.device(device)
    rng = np.random.default_rng(seed)
    online = DuelingDQN().to(device)
    target = copy.deepcopy(online).to(device).eval()
    if parameter_count(online) != 15_558:
        raise RuntimeError(f"D3O architecture has {parameter_count(online)} parameters, expected 15558")
    opt = torch.optim.Adam(online.parameters(), lr=HP["lr"])
    replay = ReplayBuffer(HP["replay_capacity"])
    state = State22(E)
    ctrl = Controller(E)
    pool = E.ReplayPool(train_runs, seed=900_000 + seed,
                        meta=E.scenario_metadata(cfg.goals))
    env = E.CommandEngagementEnv(cfg, max_steps)
    checks = sorted({max(1, int(round(env_steps * k / n_checks))) for k in range(1, n_checks + 1)})
    next_check = 0
    epsilon = HP["epsilon_start"]
    steps = episodes = updates = 0
    curve, reward_window = [], deque(maxlen=1000)
    best = {"E1": -np.inf, "state": None, "step": 0, "summary": None}

    while steps < env_steps:
        env.reset(pool.next())
        ctrl.reset()
        episodes += 1
        s = state(env, ctrl)
        while not env.done and steps < env_steps:
            allowed = available_actions(E, env)
            if rng.random() < epsilon:
                a = int(allowed[int(rng.integers(len(allowed)))])
            else:
                with torch.no_grad():
                    q = online(torch.as_tensor(s, device=device).unsqueeze(0))[0]
                qi = torch.as_tensor(allowed, dtype=torch.long, device=q.device)
                a = int(allowed[torch.argmax(q[qi]).item()])
            _, done, info = env.step(ctrl.act(env, a))
            ctrl.tick()                                          # Alg. 1 l. 17: update TTLs
            s2 = state(env, ctrl)
            reward, _ = d3o_reward(env, info, a)
            replay.add(s, a, reward, s2, done)
            reward_window.append(reward)
            steps += 1

            if len(replay) >= HP["batch_size"]:
                bs, ba, br, bs2, bd = replay.sample(HP["batch_size"], rng, device)
                with torch.no_grad():
                    y = br + HP["discount"] * (1.0 - bd) * target(bs2).max(dim=1).values
                q = online(bs).gather(1, ba[:, None]).squeeze(1)
                loss = F.mse_loss(q, y)
                opt.zero_grad(set_to_none=True)
                loss.backward()
                nn.utils.clip_grad_norm_(online.parameters(), HP["grad_clip"])
                opt.step()
                with torch.no_grad():
                    for tp, p in zip(target.parameters(), online.parameters()):
                        tp.mul_(1.0 - HP["target_tau"]).add_(p, alpha=HP["target_tau"])
                updates += 1

            s = s2
            while next_check < len(checks) and steps >= checks[next_check]:
                pol = D3OPolicy(E, _cpu_state(online), device=device)
                sm = summary(evaluate(pol, val_specs, cfg, max_steps))
                row = {"step": steps, "val_E1": sm["E1"], "val_P1": sm["P1"],
                       "episodes": episodes, "updates": updates, "epsilon": epsilon,
                       "mean_recent_reward": float(np.mean(reward_window)) if reward_window else None}
                curve.append(row)
                if sm["E1"] > best["E1"]:
                    best = {"E1": sm["E1"], "state": _cpu_state(online),
                            "step": steps, "summary": sm}
                next_check += 1
        epsilon = max(HP["epsilon_min"], HP["epsilon_decay"] * epsilon)  # paper Alg. 1 line 28

    if best["state"] is None:
        raise RuntimeError("training completed without a validation checkpoint")
    return TrainResult(best["state"], best["step"], best["summary"], curve,
                       episodes, updates, float(epsilon))

