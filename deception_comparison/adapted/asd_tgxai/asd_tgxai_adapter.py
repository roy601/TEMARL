# -*- coding: utf-8 -*-
"""ASD-TGXAI adapted to TEMARL's frozen deception environment (CAM-LDS D1.0 and CasinoLimit CL-D1.0).

This is an adapted baseline, not an exact reproduction.  It keeps the paper's
three-part decision logic:

  TGXAI-Net: Transformer temporal model + graph convolution threat predictor (Alg. 2)
  RL:         tabular Q-learning for online adaptation (Table 10, Appendix Eq. 15)
  ASREF:      PSO exploration + differential-evolution refinement on a swarm that persists
              over the attacker's interactions (Alg. 1, "for t = 1 to T")

Missing architecture and environment details are filled with the frozen TEMARL
definitions documented in README.md and ADAPTATION_REGISTER.md.

v1.0 (2026-12-03, never run) -> v1.1 (review): no knowledge of the environment's payoff table (the
configuration score is the learned Q-value minus resource cost); the swarm persists across the steps of an
episode; the threat predictor is trained on windows built exactly as the policy sees them, for both worlds;
capacity repair drops random extra decoys instead of always the later zones; CasinoLimit supported.

v1.1 -> v1.2 (2026-12-04): the persistent swarm collapsed to one configuration within an episode (median 1
distinct personal best of 50 on CasinoLimit), after which PSO and DE cannot move it and ASREF stops
tracking the attacker. v1.2 keeps the paper's swarm, values and one generation per interaction, and adds
standard dynamic-optimisation diversity maintenance: at each new interaction d_t, a particle whose
personal best duplicates another particle's is redrawn at random. Chosen on optimiser-quality checks
(training/validation runs only; checks/SWARM_DIAGNOSTIC.txt), never on test data.
"""
from __future__ import annotations

import copy
import hashlib
import random
from dataclasses import dataclass

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F


VERSION = "1.2"

PAPER_HP = {
    # Paper Table 10.
    "population": 50,
    "pso_inertia": 0.72,
    "pso_c1": 1.4,
    "pso_c2": 1.7,
    "de_factor": 0.60,
    "de_crossover": 0.75,
    "q_alpha": 0.30,
    "q_gamma": 0.92,
    "epsilon_decay": 0.97,
}

ADAPTED_HP = {
    # Not stated by the paper: TEMARL/CAM-LDS-compatible declarations.
    "window": 16,
    "width": 64,
    "heads": 4,
    "transformer_layers": 2,
    "gnn_layers": 2,
    "predictor_lr": 5e-4,
    "predictor_batch": 64,
    "predictor_updates": 9_152,
    "predictor_patience_checks": 16,
    "predictor_val_every": 64,
    "epsilon_start": 1.0,
    "epsilon_min": 0.05,
    "asref_generations_per_decision": 1,   # Alg. 1: one generation per observed interaction d_t
    "asref_diversity": True,               # v1.2: redraw duplicate personal bests at each new d_t
    "resource_weight": 0.01,
    "pso_initial_velocity_sd": 0.5,
}

TACTIC_PHASE = {
    "reconnaissance": 0, "resource-development": 0,
    "initial-access": 1, "execution": 1, "persistence": 1,
    "privilege-escalation": 1, "defense-evasion": 1, "credential-access": 1,
    "discovery": 2, "lateral-movement": 2, "collection": 2,
    "command-and-control": 3, "exfiltration": 4, "impact": 4,
}


def _slug(x: str) -> str:
    return x.strip().lower().replace("&", "and").replace("_", "-").replace(" ", "-")


def _seed_all(seed: int):
    random.seed(seed)
    np.random.seed(seed % (2 ** 32))
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def _cpu_state(model: nn.Module) -> dict:
    return {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}


def phase_of_labels(E) -> np.ndarray:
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


def normalized_adjacency(edges: np.ndarray) -> np.ndarray:
    """Symmetric GCN normalization, with self-loops."""
    a = np.asarray(edges, np.float32).copy()
    if a.ndim != 2 or a.shape[0] != a.shape[1]:
        raise ValueError("adjacency must be square")
    a = np.maximum(a, a.T)
    np.fill_diagonal(a, 1.0)
    deg = np.maximum(a.sum(1), 1.0)
    d = 1.0 / np.sqrt(deg)
    return (d[:, None] * a * d[None, :]).astype(np.float32)


class TGXAINet(nn.Module):
    """Paper-faithful modules with declared TEMARL-sized dimensions.

    The Transformer models the past command sequence. Two graph-convolution
    layers model relations between the four defended zones. Their representations
    are fused to predict the next command's ATT&CK technique set.
    """

    def __init__(self, n_labels: int, n_zones: int = 4, max_len: int = 16,
                 width: int = 64, heads: int = 4, layers: int = 2):
        super().__init__()
        self.n_labels, self.n_zones = int(n_labels), int(n_zones)
        self.max_len, self.width, self.heads = int(max_len), int(width), int(heads)
        self.embed = nn.Linear(n_labels, width)
        self.pos = nn.Parameter(torch.zeros(1, max_len, width))
        layer = nn.TransformerEncoderLayer(
            width, heads, dim_feedforward=4 * width, dropout=0.1,
            activation="gelu", batch_first=True, norm_first=True,
        )
        self.temporal = nn.TransformerEncoder(layer, num_layers=layers,
                                              norm=nn.LayerNorm(width))
        # Graph input = zone identity (n_zones) + current-zone flag.
        self.gcn1 = nn.Linear(n_zones + 1, width)
        self.gcn2 = nn.Linear(width, width)
        self.fusion = nn.Sequential(nn.Linear(2 * width, width), nn.GELU(),
                                    nn.LayerNorm(width))
        self.head = nn.Linear(width, n_labels)
        nn.init.normal_(self.pos, std=0.02)

    def _causal_mask(self, mask: torch.Tensor):
        """Per-sample causal mask with a safe diagonal for padded query rows."""
        length = mask.shape[1]
        real = mask > 0.5
        later = torch.triu(torch.ones(length, length, dtype=torch.bool,
                                      device=mask.device), 1)
        blocked = later[None] | ~real[:, None, :]
        eye = torch.eye(length, dtype=torch.bool, device=mask.device)[None]
        blocked = blocked & ~eye
        return blocked.repeat_interleave(self.heads, dim=0)

    def graph(self, zones: torch.Tensor, adjacency: torch.Tensor) -> torch.Tensor:
        b = zones.shape[0]
        eye = torch.eye(self.n_zones, device=zones.device).unsqueeze(0).expand(b, -1, -1)
        current = torch.zeros(b, self.n_zones, 1, device=zones.device)
        valid = zones >= 0
        if valid.any():
            current[torch.arange(b, device=zones.device)[valid], zones[valid], 0] = 1.0
        x = torch.cat([eye, current], -1)
        a = adjacency.unsqueeze(0).expand(b, -1, -1)
        h = F.gelu(self.gcn1(torch.bmm(a, x)))
        h = F.gelu(self.gcn2(torch.bmm(a, h)))
        # Global structural context plus extra emphasis on the observed zone.
        pooled = h.mean(1)
        if valid.any():
            pooled = pooled.clone()
            pooled[valid] = 0.5 * (pooled[valid] + h[torch.arange(b, device=zones.device)[valid], zones[valid]])
        return pooled

    def representation(self, x: torch.Tensor, mask: torch.Tensor,
                       zones: torch.Tensor, adjacency: torch.Tensor) -> torch.Tensor:
        if x.ndim != 3 or x.shape[1:] != (self.max_len, self.n_labels):
            raise ValueError(f"expected x (*,{self.max_len},{self.n_labels}), got {tuple(x.shape)}")
        h = self.embed(x) + self.pos
        h = self.temporal(h, mask=self._causal_mask(mask))
        # Windows are left-padded and the final position is always real.
        zt = h[:, -1]
        zg = self.graph(zones, adjacency)
        return self.fusion(torch.cat([zt, zg], -1))

    def forward(self, x, mask, zones, adjacency):
        return self.head(self.representation(x, mask, zones, adjacency))

    def explanation(self, x, mask, zones, adjacency):
        """Post-hoc gradient*input attribution; it never changes an action."""
        xin = x.detach().clone().requires_grad_(True)
        logits = self(xin, mask, zones, adjacency)
        top = logits.max(1).values.sum()
        grad = torch.autograd.grad(top, xin)[0]
        return (grad * xin).abs().detach()


def parameter_count(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


def all_joint_actions(E) -> np.ndarray:
    """Every four-zone TEMARL joint action obeying the frozen K=2 capacity."""
    import itertools
    rows = [a for a in itertools.product(range(E.N_ACTIONS), repeat=E.N_AGENTS)
            if sum(x != E.NULL for x in a) <= 2]
    arr = np.asarray(rows, np.int64)
    if len(arr) != 171:
        raise RuntimeError(f"expected 171 K=2 joint actions, found {len(arr)}")
    return arr


def action_index(actions: np.ndarray) -> dict:
    return {tuple(map(int, row)): i for i, row in enumerate(actions)}


def enforce_capacity(E, vectors: np.ndarray, rng: np.random.Generator | None = None) -> np.ndarray:
    """Round a continuous particle to decoy types and keep at most K = 2 decoys. Extra decoys are
    dropped at random (no zone is favoured); without rng the later zones are dropped (tests only)."""
    x = np.rint(vectors).astype(np.int64).clip(0, E.N_ACTIONS - 1)
    for row in x:
        live = np.flatnonzero(row != E.NULL)
        if len(live) > 2:
            drop = live[2:] if rng is None else rng.permutation(live)[2:]
            row[drop] = E.NULL
    return x


def observed_zone(E, env) -> int:
    """Zone visible from the collective local observations; no future lookup."""
    return int(E.ZONE_AGENT.get(env.zone, -1))


def predictor_input(E, env, window=16):
    x, m = env.history_window(window)
    return x, m, observed_zone(E, env)


def predictor_windows(E, specs, window: int = 16):
    """(X, M, Z, Y) exactly as the policy sees them at every decision step t of each recorded run:
    X, M = the past-only command window (env.history_window), Z = defended zone of the last command
    (-1 if none yet or undefended), Y = the next command's label set (training target only)."""
    X, M, Z, Y = [], [], [], []
    seen = set()
    for spec in specs:
        if spec.run_id in seen:                       # repeats of a run carry the same commands
            continue
        seen.add(spec.run_id)
        for t in range(spec.horizon):
            hist = spec.commands[max(0, t - window):t]
            x = np.zeros((window, len(E.LABELS)), np.float32)
            m = np.zeros(window, np.float32)
            start = window - len(hist)
            for k, c in enumerate(hist):
                x[start + k, list(c)] = 1.0
                m[start + k] = 1.0
            z = int(spec.positions[t - 1]) if t > 0 else -1
            y = np.zeros(len(E.LABELS), np.float32)
            y[list(spec.commands[t])] = 1.0
            X.append(x); M.append(m); Z.append(int(E.ZONE_AGENT.get(z, -1))); Y.append(y)
    return (np.asarray(X, np.float32), np.asarray(M, np.float32), np.asarray(Z, np.int64),
            np.asarray(Y, np.float32))


def zone_graph(E, specs) -> np.ndarray:
    """GNN edges: consecutive defended-zone movements in the fold's TRAINING runs only."""
    adj = np.zeros((E.N_AGENTS, E.N_AGENTS), np.float32)
    for spec in specs:
        agents = [E.ZONE_AGENT.get(int(z), -1) for z in spec.positions]
        for a, b in zip(agents, agents[1:]):
            if a >= 0 and b >= 0:
                adj[a, b] = adj[b, a] = 1.0
    return normalized_adjacency(adj)


def discrete_state(E, env, probs: np.ndarray, label_phase: np.ndarray) -> int:
    """Q state made only from TGXAI prediction and collectively available local signals."""
    phase_scores = np.asarray([probs[label_phase == p].max(initial=0.0) for p in range(5)])
    phase = int(np.argmax(phase_scores))
    zone = observed_zone(E, env) + 1                 # 0 = no defended zone sighted
    load = min(2, int(env.load))
    compromised = int(bool(np.any(env.compromised[[z for z in E.AGENT_ZONE]])))
    step = min(3, int(4 * env.t / max(1, env.max_steps)))
    risk = min(2, int(3 * float(probs.max(initial=0.0))))
    # Mixed-radix: 5 phases x 5 zones x 3 load x 2 compromise x 4 step x 3 risk.
    value = phase
    for item, radix in ((zone, 5), (load, 3), (compromised, 2), (step, 4), (risk, 3)):
        value = value * radix + item
    return int(value)


N_Q_STATES = 5 * 5 * 3 * 2 * 4 * 3


class ThreatCache:
    def __init__(self, E, model: TGXAINet, adjacency: np.ndarray, device="cpu"):
        self.E, self.model = E, model
        self.device = torch.device(device)
        self.adj = torch.as_tensor(adjacency, device=self.device)
        self.cache = {}
        self.model.to(self.device).eval()

    @torch.no_grad()
    def __call__(self, env) -> np.ndarray:
        # Same run/prefix has the same past commands and observed recorded zone.
        key = (env.spec.run_id, int(env.t), int(env.zone))
        if key not in self.cache:
            x, m, z = predictor_input(self.E, env, ADAPTED_HP["window"])
            logits = self.model(torch.as_tensor(x[None], device=self.device),
                                torch.as_tensor(m[None], device=self.device),
                                torch.as_tensor([z], device=self.device), self.adj)
            self.cache[key] = torch.sigmoid(logits[0]).cpu().numpy().astype(np.float32)
        return self.cache[key]


class ASREFSelector:
    """ASREF (Alg. 1): a swarm of candidate joint configurations that persists over the attacker's
    interactions in an episode. At each observed interaction d_t: re-evaluate the personal bests, one PSO
    move, one DE mutation/crossover/greedy selection, update personal and global bests; the deployed
    configuration is the global best (P* = gbest) unless Q-learning's epsilon-greedy explores.

    Fitness F(p, d_t) = Q(s_t, p) - resource cost of p: the RL value of the configuration in the state
    built from TGXAI-Net's threat prediction (the paper's "deception gain - risk - resource cost"). It uses
    no knowledge of the environment's payoff table: that must be learned, as TEMARL learns it.

    v1.2 diversity maintenance (not in the paper; standard for swarms tracking a changing objective): at
    each new interaction, a particle whose personal best duplicates another's is redrawn uniformly from the
    legal configurations no particle holds (position, personal best and velocity). Without it the swarm collapses to one
    configuration and PSO/DE can no longer move it."""

    def __init__(self, E, actions: np.ndarray, q: np.ndarray, adjacency: np.ndarray,
                 label_phase: np.ndarray, predictor: TGXAINet, seed: int, device="cpu"):
        self.E, self.actions, self.q = E, actions, q
        self.index = action_index(actions)
        radix = E.N_ACTIONS ** np.arange(E.N_AGENTS)
        self.radix = radix.astype(np.int64)
        self.code_to_id = np.full(E.N_ACTIONS ** E.N_AGENTS, -1, np.int64)
        self.code_to_id[actions @ self.radix] = np.arange(len(actions))
        self.label_phase = label_phase
        self.rng = np.random.default_rng(seed)
        self.cache = ThreatCache(E, predictor, adjacency, device)
        self.pop = None

    def reset_rng(self, key: str):
        """New episode: a fresh, reproducible swarm."""
        digest = hashlib.sha256(key.encode("utf-8")).digest()
        self.rng = np.random.default_rng(int.from_bytes(digest[:8], "little"))
        self.pop = None

    def _ids(self, vectors):
        clean = enforce_capacity(self.E, vectors, self.rng)
        ids = self.code_to_id[clean @ self.radix]
        if (ids < 0).any():
            raise RuntimeError("capacity repair produced an illegal configuration")
        return clean, ids

    def diversify(self):
        """Redraw every particle whose personal best duplicates an earlier particle's (v1.2), uniformly
        among the legal configurations no particle holds, so all personal bests become distinct."""
        codes = self.pbest @ self.radix
        _, first = np.unique(codes, return_index=True)
        dup = np.setdiff1d(np.arange(len(codes)), first)
        if len(dup):
            free = np.setdiff1d(np.arange(len(self.actions)), self.code_to_id[codes[first]])
            new = self.actions[self.rng.choice(free, size=len(dup), replace=False)]
            self.pop[dup] = new
            self.pbest[dup] = new
            self.vel[dup] = self.rng.normal(0, ADAPTED_HP["pso_initial_velocity_sd"],
                                            size=(len(dup), self.E.N_AGENTS))
        return len(dup)

    def fitness(self, configurations, ids, state):
        active = (configurations != self.E.NULL).sum(1) / 2.0
        return self.q[state, ids] - ADAPTED_HP["resource_weight"] * active

    def choose(self, env, epsilon=0.0):
        probs = self.cache(env)
        state = discrete_state(self.E, env, probs, self.label_phase)
        n, hp = PAPER_HP["population"], PAPER_HP
        if self.pop is None:                                   # Alg. 1 l. 1.1-1.4
            base = self.rng.integers(len(self.actions), size=n)
            self.pop = self.actions[base].astype(np.float32)
            self.vel = self.rng.normal(0, ADAPTED_HP["pso_initial_velocity_sd"],
                                       size=self.pop.shape).astype(np.float32)
            self.pbest = self.actions[base].copy()
        if ADAPTED_HP["asref_diversity"]:                     # v1.2: keep the swarm searching
            self.diversify()
        # 2.2 fitness at the current interaction d_t (personal bests re-evaluated: d_t has changed)
        pb_ids = self.code_to_id[self.pbest @ self.radix]
        pfit = self.fitness(self.pbest, pb_ids, state)
        gbest = self.pbest[int(np.argmax(pfit))].astype(np.float32)
        for _ in range(ADAPTED_HP["asref_generations_per_decision"]):
            # Swarm Intelligence module (exploration)
            r1, r2 = self.rng.random(self.pop.shape), self.rng.random(self.pop.shape)
            self.vel = (hp["pso_inertia"] * self.vel + hp["pso_c1"] * r1 * (self.pbest - self.pop)
                        + hp["pso_c2"] * r2 * (gbest - self.pop)).astype(np.float32)
            clean, ids = self._ids(self.pop + self.vel)
            fit = self.fitness(clean, ids, state)
            # Differential Evolution module (refinement): m_i = p_a + F (p_b - p_c), a, b, c != i distinct
            order = self.rng.random((n, n))
            np.fill_diagonal(order, np.inf)
            abc = np.argsort(order, axis=1)[:, :3]
            cur = clean.astype(np.float32)
            mutant = cur[abc[:, 0]] + hp["de_factor"] * (cur[abc[:, 1]] - cur[abc[:, 2]])
            cross = self.rng.random(cur.shape) < hp["de_crossover"]
            cross[np.arange(n), self.rng.integers(self.E.N_AGENTS, size=n)] = True
            trial, trial_ids = self._ids(np.where(cross, mutant, cur))
            trial_fit = self.fitness(trial, trial_ids, state)
            take = trial_fit > fit
            clean[take], ids[take], fit[take] = trial[take], trial_ids[take], trial_fit[take]
            self.pop = clean.astype(np.float32)
            # 2.6 personal and global bests
            better = fit > pfit
            self.pbest[better], pfit[better] = clean[better], fit[better]
        best = int(np.argmax(pfit))
        if self.rng.random() < epsilon:                        # Q-learning exploration
            aid = int(self.rng.integers(len(self.actions)))
            return aid, self.actions[aid].copy(), state, probs
        aid = int(self.code_to_id[self.pbest[best] @ self.radix])
        return aid, self.actions[aid].copy(), state, probs


@dataclass
class PredictorResult:
    state_dict: dict
    adjacency: np.ndarray
    best_update: int
    best_val_bce: float
    curve: list


def train_predictor(E, train_specs, val_specs, seed: int, device="cpu", max_updates=None) -> PredictorResult:
    """Supervised TGXAI threat prediction on the fold's training runs; checkpoint by validation BCE.
    Inputs are built exactly as at decision time (predictor_windows); the test split is never read."""
    _seed_all(seed)
    device = torch.device(device)
    xtr, mtr, ztr, ytr = predictor_windows(E, train_specs, ADAPTED_HP["window"])
    xva, mva, zva, yva = predictor_windows(E, val_specs, ADAPTED_HP["window"])
    adjacency = zone_graph(E, train_specs)
    adj = torch.as_tensor(adjacency, device=device)

    model = TGXAINet(len(E.LABELS), E.N_AGENTS, ADAPTED_HP["window"],
                     ADAPTED_HP["width"], ADAPTED_HP["heads"],
                     ADAPTED_HP["transformer_layers"]).to(device)
    opt = torch.optim.Adam(model.parameters(), lr=ADAPTED_HP["predictor_lr"])
    rng = np.random.default_rng(seed)
    batch = ADAPTED_HP["predictor_batch"]
    budget = int(max_updates or ADAPTED_HP["predictor_updates"])
    every = max(1, min(ADAPTED_HP["predictor_val_every"], budget))
    best_loss, best_state, best_update = float("inf"), None, 0
    curve, bad = [], 0

    for update in range(1, budget + 1):
        ix = rng.integers(len(xtr), size=batch)
        logits = model(torch.as_tensor(xtr[ix], device=device),
                       torch.as_tensor(mtr[ix], device=device),
                       torch.as_tensor(ztr[ix], device=device), adj)
        loss = F.binary_cross_entropy_with_logits(logits, torch.as_tensor(ytr[ix], device=device))
        opt.zero_grad(set_to_none=True)
        loss.backward()
        nn.utils.clip_grad_norm_(model.parameters(), 10.0)
        opt.step()
        if update % every == 0 or update == budget:
            model.eval()
            losses = []
            with torch.no_grad():
                for start in range(0, len(xva), 256):
                    sl = slice(start, start + 256)
                    lv = model(torch.as_tensor(xva[sl], device=device),
                               torch.as_tensor(mva[sl], device=device),
                               torch.as_tensor(zva[sl], device=device), adj)
                    losses.append(F.binary_cross_entropy_with_logits(
                        lv, torch.as_tensor(yva[sl], device=device), reduction="sum").item())
            val = float(sum(losses) / max(1, yva.size))
            curve.append({"update": update, "validation_bce": val})
            if val < best_loss:
                best_loss, best_state, best_update, bad = val, _cpu_state(model), update, 0
            else:
                bad += 1
            model.train()
            if bad >= ADAPTED_HP["predictor_patience_checks"]:
                break
    if best_state is None:
        raise RuntimeError("TGXAI predictor training produced no checkpoint")
    return PredictorResult(best_state, adjacency, best_update, best_loss, curve)


@dataclass
class TrainResult:
    predictor_state: dict
    adjacency: np.ndarray
    q_table: np.ndarray
    best_step: int
    best_val: dict
    predictor: dict
    curve: list
    episodes: int
    epsilon: float


class ASDTGXAIPolicy:
    def __init__(self, E, predictor_state, adjacency, q_table, seed=0, device="cpu"):
        self.E, self.seed = E, int(seed)
        self.model = TGXAINet(len(E.LABELS), E.N_AGENTS, ADAPTED_HP["window"],
                             ADAPTED_HP["width"], ADAPTED_HP["heads"],
                             ADAPTED_HP["transformer_layers"])
        self.model.load_state_dict(predictor_state)
        self.model.eval()
        self.actions = all_joint_actions(E)
        self.phase = phase_of_labels(E)
        self.selector = ASREFSelector(E, self.actions, q_table, adjacency, self.phase,
                                      self.model, seed, device)

    def begin(self, env):
        self.selector.reset_rng(f"{self.seed}:{env.spec.run_id}:{env.spec.horizon}")

    def __call__(self, env):
        return self.selector.choose(env, epsilon=0.0)[1].tolist()


def train(E, evaluate, summary, train_specs, train_runs, val_specs, cfg, seed: int,
          env_steps: int, max_steps: int, device="cpu", n_checks: int = 10,
          predictor_updates=None) -> TrainResult:
    """Train the TGXAI predictor (train runs; validation runs for its checkpoint), then the paper's
    ASREF/Q-learning controller for `env_steps` environment steps."""
    _seed_all(seed)
    pred = train_predictor(E, train_specs, val_specs, seed, device=device, max_updates=predictor_updates)
    model = TGXAINet(len(E.LABELS), E.N_AGENTS, ADAPTED_HP["window"],
                     ADAPTED_HP["width"], ADAPTED_HP["heads"],
                     ADAPTED_HP["transformer_layers"])
    model.load_state_dict(pred.state_dict)
    model.eval()
    actions = all_joint_actions(E)
    q = np.zeros((N_Q_STATES, len(actions)), np.float32)
    phase = phase_of_labels(E)
    selector = ASREFSelector(E, actions, q, pred.adjacency, phase, model, seed, device)
    pool = E.ReplayPool(train_runs, seed=900_000 + seed,
                        meta=E.scenario_metadata(cfg.goals))
    env = E.CommandEngagementEnv(cfg, max_steps)
    checks = sorted({max(1, int(round(env_steps * k / n_checks))) for k in range(1, n_checks + 1)})
    next_check = 0
    epsilon = ADAPTED_HP["epsilon_start"]
    steps = episodes = 0
    best = {"E1": -np.inf, "q": None, "step": 0, "summary": None}
    curve = []

    while steps < env_steps:
        env.reset(pool.next())
        selector.reset_rng(f"train:{seed}:{episodes}:{env.spec.run_id}")
        episodes += 1
        while not env.done and steps < env_steps:
            aid, joint, state, _ = selector.choose(env, epsilon=epsilon)
            base_reward, done, info = env.step(joint)
            probs2 = selector.cache(env)
            state2 = discrete_state(E, env, probs2, phase)
            active_cost = float(np.count_nonzero(joint)) / 2.0
            reward = float(base_reward - ADAPTED_HP["resource_weight"] * active_cost)
            target = reward if done else reward + PAPER_HP["q_gamma"] * float(q[state2].max())
            q[state, aid] += PAPER_HP["q_alpha"] * (target - q[state, aid])
            steps += 1

            while next_check < len(checks) and steps >= checks[next_check]:
                pol = ASDTGXAIPolicy(E, pred.state_dict, pred.adjacency, q.copy(), seed, device)
                sm = summary(evaluate(pol, val_specs, cfg, max_steps))
                row = {"step": steps, "val_E1": sm["E1"], "val_P1": sm["P1"],
                       "episodes": episodes, "epsilon": epsilon}
                curve.append(row)
                if sm["E1"] > best["E1"]:
                    best = {"E1": sm["E1"], "q": q.copy(), "step": steps, "summary": sm}
                next_check += 1
        epsilon = max(ADAPTED_HP["epsilon_min"], epsilon * PAPER_HP["epsilon_decay"])

    if best["q"] is None:
        raise RuntimeError("ASREF training completed without a validation checkpoint")
    return TrainResult(pred.state_dict, pred.adjacency, best["q"], best["step"],
                       best["summary"], {"best_update": pred.best_update,
                       "best_val_bce": pred.best_val_bce, "curve": pred.curve,
                       "parameters": parameter_count(model)}, curve, episodes, float(epsilon))
