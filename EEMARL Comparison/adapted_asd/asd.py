# -*- coding: utf-8 -*-
"""Adapted ASD-TGXAI (M. Alshehri 2026, Ain Shams Eng. J. 17:104061) inside EEMARL 2.0-response.

Kept from the paper: TGXAI-Net threat prediction (Alg. 2: embedded attack sequence + positional encoding ->
Transformer encoder; graph layers h_v <- sigma(W h_v + sum_u A_vu h_u), Eq. 15 / Alg. 2 l. 2.2, two of them;
Concat(Z_t, H_L) -> one output layer) whose prediction forms the state of tabular Q-learning (Table 10, Appendix
Eq. 15: alpha 0.30, gamma 0.92, epsilon decay 0.97 per episode); ASREF (Alg. 1): a swarm of 50 configurations that
persists over the attacker's interactions, one PSO move (inertia 0.72, c1 1.4, c2 1.7) and one DE generation
(m = p_a + F (p_b - p_c), F 0.6, CR 0.75, greedy selection) per observed interaction d_t, personal and global
bests, P* = gbest deployed.

Adapted (REGISTER.md gives every reason): a configuration is one EEMARL response class per defended zone, legal
if at most K = 2 are high (1,152); fitness F(p, d_t) = Q(s_t, p) - 0.01 x high responses of p / K (no payoff-table
knowledge); reward = EEMARL's team reward unchanged; the predictor outputs the next command's 81 ATT&CK labels
(sigmoid) and is trained by EEMARL's protocol 1.2 encoder rule; its Transformer is EEMARL's (SetEmbedding,
sinusoidal PE, 2 post-norm layers, d 64 / ff 128 / 4 heads, causal mask); graph nodes are the 4 defended zones,
edges from consecutive movements in the fold's training runs. Declared additions: swarm diversity maintenance
(D1.0 v1.2); epsilon 1.0 -> 0.05 (start and floor not reported).
"""
from __future__ import annotations

import hashlib
import itertools
import random

import numpy as np
import torch
import torch.nn as nn

from common.core import E
from eemarl import device as DEV
from eemarl.encoders import registry as RG
from eemarl.envs.rules import ACTIONS, HIGH_TYPES

NAME = "asd_tgxai"
VERSION = "2.0"                    # 2.0: EEMARL 2.0-response port (D1.0 versions 1.0-1.2 not reused)
CODE_FILES = ("adapted_asd/asd.py",)

T = RG.T                           # EEMARL's frozen train_cmd (protocol 1.2 constants, sampler)
Enc = RG.variants.Enc              # EEMARL's encoder building blocks (encoders_cmd)
W = int(RG.data.W)                 # EEMARL's history window (16)

HP = {
    # ASD-TGXAI, Table 10
    "population": 50, "pso_inertia": 0.72, "pso_c1": 1.4, "pso_c2": 1.7, "de_factor": 0.60,
    "de_crossover": 0.75, "q_alpha": 0.30, "q_gamma": 0.92, "epsilon_decay": 0.97,
    # not reported by the paper: assumed (declared)
    "epsilon_start": 1.0, "epsilon_min": 0.05, "generations_per_interaction": 1, "diversity_maintenance": True,
    "pso_initial_velocity_sd": 0.5, "resource_weight": 0.01, "gcn_layers": 2, "gcn_activation": "relu",
    # EEMARL's settings (Transformer of encoders_cmd; protocol 1.2 training rule of camlds_encoder.variants)
    "window": W, "d_model": Enc.H_DIM, "heads": 4, "transformer_layers": 2, "d_ff": 128, "dropout": Enc.DROPOUT,
    "predictor_lr": T.LEARNING_RATE, "predictor_weight_decay": T.WEIGHT_DECAY, "predictor_batch": T.BATCH_SIZE,
    "predictor_grad_clip": T.GRAD_CLIP, "predictor_val_every": T.VAL_EVERY, "predictor_min_delta": T.MIN_DELTA,
    "predictor_patience": RG.PATIENCE, "predictor_cap": int(RG.R.ENCODER_BUDGET["allpos"]),
}
if (HP["window"], HP["d_model"], HP["predictor_batch"], HP["predictor_cap"]) != (16, 64, 32, 9152):
    raise RuntimeError("EEMARL's encoder settings differ from those this port was written against")

# ----------------------------------------------------------------------------------------------- configurations
K = 2                                                   # EEMARL's hard capacity on high responses
N_CLASSES = E.N_ACTIONS
IS_HIGH = np.zeros(N_CLASSES, bool)
IS_HIGH[[ACTIONS.index(n) for n in HIGH_TYPES]] = True
CONFIGS = np.asarray([c for c in itertools.product(range(N_CLASSES), repeat=E.N_AGENTS)
                      if IS_HIGH[list(c)].sum() <= K], np.int64)          # (1152, 4), class codes 0-5 per zone
N_CONFIGS = len(CONFIGS)
N_HIGH = IS_HIGH[CONFIGS].sum(1).astype(np.float64)
RADIX = (N_CLASSES ** np.arange(E.N_AGENTS)).astype(np.int64)
CODE_TO_ID = np.full(N_CLASSES ** E.N_AGENTS, -1, np.int64)
CODE_TO_ID[CONFIGS @ RADIX] = np.arange(N_CONFIGS)
if N_CONFIGS != 1152 or E.N_AGENTS != 4:
    raise RuntimeError(f"expected 1,152 legal configurations over 4 zones, found {N_CONFIGS}")


def repair(vectors: np.ndarray, rng: np.random.Generator | None = None):
    """Continuous particles -> legal configurations: round each gene to a class code (0-5), and where more than
    K genes are high set the extra ones (chosen at random; the later zones without rng, tests only) to
    `ordinary`. Returns (configurations, configuration ids)."""
    x = np.clip(np.rint(vectors), 0, N_CLASSES - 1).astype(np.int64)
    hi = IS_HIGH[x]
    for i in np.flatnonzero(hi.sum(1) > K):
        live = np.flatnonzero(hi[i])
        drop = live[K:] if rng is None else rng.permutation(live)[K:]
        x[i, drop] = E.NULL
    ids = CODE_TO_ID[x @ RADIX]
    if (ids < 0).any():
        raise RuntimeError("repair produced an illegal configuration")
    return x, ids


def fitness(q_row: np.ndarray, ids: np.ndarray) -> np.ndarray:
    """F(p, d_t) = Q(s_t, p) - 0.01 x (high responses of p / K)."""
    return q_row[ids] - HP["resource_weight"] * N_HIGH[ids] / K


def pso_velocity(v, p, pbest, gbest, r1, r2):
    """Alg. 1: v <- w v + c1 r1 (pbest - p) + c2 r2 (gbest - p)."""
    return HP["pso_inertia"] * v + HP["pso_c1"] * r1 * (pbest - p) + HP["pso_c2"] * r2 * (gbest - p)


def de_trial(cur, abc, cross):
    """Alg. 1 / Eqs. 16-17: mutant m_i = p_a + F (p_b - p_c); binomial crossover (`cross` True takes the
    mutant's gene)."""
    mutant = cur[abc[:, 0]] + HP["de_factor"] * (cur[abc[:, 1]] - cur[abc[:, 2]])
    return np.where(cross, mutant, cur)


def q_update(q: np.ndarray, s: int, a: int, r: float, s2: int, done: bool) -> float:
    """Appendix Eq. 15: Q(s, a) <- Q(s, a) + alpha (r + gamma max_a' Q(s', a') - Q(s, a)); no bootstrap at the
    episode end. Returns the TD error."""
    target = r if done else r + HP["q_gamma"] * float(q[s2].max())
    td = target - float(q[s, a])
    q[s, a] += HP["q_alpha"] * td
    return td


def episode_rng(*parts) -> np.random.Generator:
    key = ":".join(str(p) for p in parts)
    return np.random.default_rng(int.from_bytes(hashlib.sha256(key.encode("utf-8")).digest()[:8], "little"))


class Swarm:
    """ASREF (Alg. 1) for one episode. At each observed interaction d_t: (declared addition) redraw particles
    whose personal best duplicates another's; re-evaluate the personal bests in the current state; one PSO move;
    one DE generation with greedy selection; update personal and global bests; deploy P* = gbest unless
    Q-learning's epsilon-greedy explores (uniform over the 1,152 configurations)."""

    def __init__(self, rng: np.random.Generator):
        self.rng = rng
        self.pop = None
        self.redrawn = 0
        self.gbest_id = None

    def _init(self):
        n = HP["population"]
        base = self.rng.integers(N_CONFIGS, size=n)                       # Alg. 1 l. 1.1-1.4
        self.pop = CONFIGS[base].astype(np.float64)
        self.vel = self.rng.normal(0.0, HP["pso_initial_velocity_sd"], size=self.pop.shape)
        self.pbest = CONFIGS[base].copy()

    def diversify(self) -> int:
        codes = self.pbest @ RADIX
        _, first = np.unique(codes, return_index=True)
        dup = np.setdiff1d(np.arange(len(codes)), first)
        if len(dup):
            free = np.setdiff1d(np.arange(N_CONFIGS), CODE_TO_ID[codes[first]])
            new = CONFIGS[self.rng.choice(free, size=len(dup), replace=False)]
            self.pop[dup] = new
            self.pbest[dup] = new
            self.vel[dup] = self.rng.normal(0.0, HP["pso_initial_velocity_sd"], size=(len(dup), E.N_AGENTS))
        self.redrawn += len(dup)
        return len(dup)

    def choose(self, q_row: np.ndarray, epsilon: float) -> int:
        n, rng = HP["population"], self.rng
        if self.pop is None:
            self._init()
        if HP["diversity_maintenance"]:
            self.diversify()
        pb_ids = CODE_TO_ID[self.pbest @ RADIX]
        pfit = fitness(q_row, pb_ids)                                     # l. 2.2 at d_t
        for _ in range(HP["generations_per_interaction"]):
            gbest = self.pbest[int(np.argmax(pfit))].astype(np.float64)
            r1, r2 = rng.random(self.pop.shape), rng.random(self.pop.shape)
            self.vel = pso_velocity(self.vel, self.pop, self.pbest, gbest, r1, r2)
            cur, ids = repair(self.pop + self.vel, rng)                   # p <- p + v (rounded, legal)
            fit = fitness(q_row, ids)
            order = rng.random((n, n))                                    # a, b, c distinct and != i
            np.fill_diagonal(order, np.inf)
            abc = np.argsort(order, axis=1)[:, :3]
            cross = rng.random(cur.shape) < HP["de_crossover"]
            cross[np.arange(n), rng.integers(E.N_AGENTS, size=n)] = True    # one gene always from the mutant
            trial, trial_ids = repair(de_trial(cur.astype(np.float64), abc, cross), rng)
            trial_fit = fitness(q_row, trial_ids)
            take = trial_fit > fit                                        # if F(u) > F(p): p <- u
            cur[take], ids[take], fit[take] = trial[take], trial_ids[take], trial_fit[take]
            self.pop = cur.astype(np.float64)
            better = fit > pfit                                           # l. 2.6
            self.pbest[better], pfit[better], pb_ids[better] = cur[better], fit[better], ids[better]
        self.gbest_id = int(pb_ids[int(np.argmax(pfit))])                 # P* <- gbest
        if rng.random() < epsilon:
            return int(rng.integers(N_CONFIGS))
        return self.gbest_id


# ----------------------------------------------------------------------------------------------- TGXAI-Net
TACTIC_PHASE = {                   # the Q state's attack phase (D1.0 v1.2): 0 recon ... 4 exfiltration / impact
    "reconnaissance": 0, "resource-development": 0,
    "initial-access": 1, "execution": 1, "persistence": 1, "privilege-escalation": 1, "defense-evasion": 1,
    "credential-access": 1,
    "discovery": 2, "lateral-movement": 2, "collection": 2,
    "command-and-control": 3, "exfiltration": 4, "impact": 4,
}
N_PHASES = 5


def _slug(name: str) -> str:
    return name.strip().lower().replace("&", "and").replace("_", "-").replace(" ", "-")


def label_phases() -> np.ndarray:
    out = []
    for t in E.LABELS:
        k = _slug(E.TECHNIQUES[t]["tactic"])
        if k not in TACTIC_PHASE:
            raise ValueError(f"{t}: tactic {E.TECHNIQUES[t]['tactic']!r} has no phase")
        out.append(TACTIC_PHASE[k])
    return np.asarray(out, np.int64)


def attention_mask(mask: torch.Tensor, heads: int) -> torch.Tensor:
    """EEMARL's causal mask (camlds_encoder.variants.CausalPredictor._attention_mask): True = may not attend; a
    real step attends to real steps at or before it; a padded position only to itself (so an empty window, the
    decision before command 0, is defined)."""
    w = mask.shape[1]
    real = mask > 0.5
    later = torch.triu(torch.ones(w, w, dtype=torch.bool, device=mask.device), 1)
    blocked = later[None] | ~real[:, None, :]
    blocked = blocked & ~torch.eye(w, dtype=torch.bool, device=mask.device)[None]
    return blocked.repeat_interleave(heads, dim=0)


class TGXAINet(nn.Module):
    """Alg. 2. Temporal: EEMARL's Transformer (SetEmbedding + sinusoidal PE, 2 post-norm layers, causal mask);
    Z_t = the last (most recent) position. Structural: nodes = the 4 defended zones, features = zone identity +
    last-seen flag; two layers h_v <- ReLU(W (h_v + sum_u A_vu h_u) + b) (Eq. 15; one W for the node and its
    neighbours so the dimensions match), A = movements in the fold's training runs. Fusion: Concat(Z_t, H_L)
    (H_L flattened, 4 x 64) -> one linear output layer over the 81 labels (sigmoid at use)."""

    def __init__(self, adjacency: np.ndarray | None = None):
        super().__init__()
        self.temporal = Enc.TransformerEncoderCmd(W, n_layers=HP["transformer_layers"], n_heads=HP["heads"],
                                                  d_ff=HP["d_ff"])
        d, n = Enc.H_DIM, E.N_AGENTS
        self.gcn = nn.ModuleList([nn.Linear(n + 1, d), nn.Linear(d, d)])
        self.head = nn.Linear(d + n * d, E.NT)
        a = np.zeros((n, n), np.float32) if adjacency is None else np.asarray(adjacency, np.float32)
        self.register_buffer("adjacency", torch.as_tensor(a).clone())

    def temporal_features(self, x, mask):
        enc = self.temporal
        enc._check(x, mask)                                               # left padding (empty windows allowed)
        h = enc.pos(enc.embed(x))                                         # Alg. 2 l. 1.1
        return enc.enc(h, mask=attention_mask(mask, HP["heads"]))[:, -1]  # l. 1.2, last = most recent

    def node_features(self, zones):
        b, n = zones.shape[0], E.N_AGENTS
        x = torch.zeros(b, n, n + 1)
        x[:, :, :n] = torch.eye(n)
        seen = zones >= 0
        x[torch.arange(b)[seen], zones[seen], n] = 1.0
        return x

    def structural_features(self, zones):
        h = self.node_features(zones)                                     # l. 2.1
        for lin in self.gcn:                                              # l. 2.2, Eq. 15
            h = torch.relu(lin(h + torch.matmul(self.adjacency, h)))
        return h.reshape(h.shape[0], -1)

    def forward(self, x, mask, zones):
        return self.head(torch.cat([self.temporal_features(x, mask), self.structural_features(zones)], -1))


def parameter_count(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


def zone_adjacency(specs) -> np.ndarray:
    """Binary, symmetric, no self-loops: an edge where a run moves between two defended zones in consecutive
    commands. Only the fold's training runs are passed in."""
    a = np.zeros((E.N_AGENTS, E.N_AGENTS), np.float32)
    for s in specs:
        ag = [E.ZONE_AGENT.get(int(z), -1) for z in s.positions]
        for u, v in zip(ag, ag[1:]):
            if u >= 0 and v >= 0 and u != v:
                a[u, v] = a[v, u] = 1.0
    return a


def zone_input(zone) -> int:
    """Defended zone (agent index) where the attacker was last seen, -1 if undefended."""
    return int(E.ZONE_AGENT.get(int(zone), -1))


def predictor_windows(specs):
    """(X, M, Z, Y) at every decision t of each distinct run, as the policy sees them: X, M = the past-only
    window (env.history_window), Z = the last-seen zone (the declared entry zone before command 0, then the
    recorded zone of command t-1), Y = command t's labels (target)."""
    X, M, Z, Y, seen = [], [], [], [], set()
    for s in specs:
        if s.run_id in seen:
            continue
        seen.add(s.run_id)
        for t in range(s.horizon):
            hist = s.commands[max(0, t - W):t]
            x = np.zeros((W, E.NT), np.float32)
            m = np.zeros(W, np.float32)
            for k, c in enumerate(hist):
                x[W - len(hist) + k, list(c)] = 1.0
                m[W - len(hist) + k] = 1.0
            y = np.zeros(E.NT, np.float32)
            y[list(s.commands[t])] = 1.0
            X.append(x), M.append(m), Y.append(y)
            Z.append(zone_input(s.entry if t == 0 else s.positions[t - 1]))
    return (np.asarray(X, np.float32), np.asarray(M, np.float32), np.asarray(Z, np.int64),
            np.asarray(Y, np.float32))


def _tensors(X, M, Z, Y, idx):
    return (torch.from_numpy(X[idx]), torch.from_numpy(M[idx]), torch.from_numpy(Z[idx]), torch.from_numpy(Y[idx]))


@torch.no_grad()
def val_bce(net, X, M, Z, Y, batch_size: int = 512) -> float:
    """train_cmd._val_bce with the zone input: summed BCE / number of label entries."""
    net.eval()
    crit = nn.BCEWithLogitsLoss(reduction="sum")
    total, count = 0.0, 0
    for i in range(0, len(X), batch_size):
        x, m, z, y = _tensors(X, M, Z, Y, slice(i, i + batch_size))
        total += crit(net(x, m, z), y).item()
        count += y.numel()
    net.train()
    return total / max(1, count)


def train_predictor(train_specs, val_specs, seed: int, cap: int | None = None) -> dict:
    """EEMARL's protocol 1.2 rule (camlds_encoder.variants.train_variant, line for line): AdamW 5e-4 / weight
    decay 0.01, ordinary sampler batch 32, gradient clip 1.0, validation BCE every 64 updates, keep the lowest,
    stop after 16 checks without an improvement above 1e-4, cap 9,152. Training runs only; validation runs
    select the checkpoint; no test run is read."""
    cap = int(cap or HP["predictor_cap"])
    Xtr, Mtr, Ztr, Ytr = predictor_windows(train_specs)
    Xva, Mva, Zva, Yva = predictor_windows(val_specs)
    adjacency = zone_adjacency(train_specs)
    T.set_seed(seed)
    net = TGXAINet(adjacency)
    opt = torch.optim.AdamW(net.parameters(), lr=T.LEARNING_RATE, weight_decay=T.WEIGHT_DECAY)
    sampler = T.make_sampler("ordinary", len(Xtr), T.BATCH_SIZE, seed)
    stream = sampler.epochs()
    crit = nn.BCEWithLogitsLoss()
    best, best_state, best_update, since, curve, update = np.inf, None, 0, 0, [], 0
    for update in range(1, cap + 1):
        x, m, z, y = _tensors(Xtr, Mtr, Ztr, Ytr, next(stream))
        loss = crit(net(x, m, z), y)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        nn.utils.clip_grad_norm_(net.parameters(), T.GRAD_CLIP)
        opt.step()
        if update % T.VAL_EVERY == 0 or update == cap:
            v = val_bce(net, Xva, Mva, Zva, Yva)
            curve.append([update, v])
            if v < best:
                improved_by = best - v
                best, best_update = v, update
                best_state = {k: t.detach().cpu().clone() for k, t in net.state_dict().items()}
                since = 0 if improved_by > T.MIN_DELTA else since + 1
            else:
                since += 1
            if since >= HP["predictor_patience"]:
                break
    if best_state is None:
        raise RuntimeError("TGXAI-Net training produced no checkpoint")
    check = TGXAINet()
    check.load_state_dict(best_state)
    if abs(val_bce(check, Xva, Mva, Zva, Yva) - best) > 1e-4:                # EEMARL's reload check
        raise RuntimeError("the reloaded TGXAI-Net does not reproduce its validation BCE")
    return {"state": best_state, "best_update": best_update, "best_val_bce": best, "updates_completed": update,
            "stop": "update cap reached" if update >= cap else "patience", "curve": curve,
            "train_windows": int(len(Xtr)), "val_windows": int(len(Xva)), "adjacency": adjacency,
            "parameters": parameter_count(net), "sampler_unseen_windows": int((sampler.exposure == 0).sum())}


class Threat:
    """TGXAI-Net's prediction at a decision, cached by its exact inputs (past window and last-seen zone)."""

    def __init__(self, state_dict: dict):
        self.net = TGXAINet()
        self.net.load_state_dict(state_dict)
        self.net.eval()
        self.cache = {}

    @torch.no_grad()
    def __call__(self, env) -> np.ndarray:
        z = zone_input(env.zone)
        key = (tuple(env.spec.commands[max(0, env.t - W):env.t]), z)
        p = self.cache.get(key)
        if p is None:
            x, m = env.history_window(W)
            logits = self.net(torch.from_numpy(x[None]), torch.from_numpy(m[None]), torch.tensor([z]))
            p = self.cache[key] = torch.sigmoid(logits[0]).numpy().astype(np.float64)
        return p


PHASE_MASK = np.stack([label_phases() == k for k in range(N_PHASES)])          # (5, 81)
STATE_RADIX = (N_PHASES, E.N_AGENTS + 1, K + 1, 2, 4, 3)                         # phase, zone, load, comp, step, risk
N_STATES = int(np.prod(STATE_RADIX))                                            # 1,800


def q_state(env, probs: np.ndarray) -> int:
    """Tabular state ("system configuration and attacker profile"): TGXAI-Net's most likely next phase and its
    risk (max probability, in thirds) + what EEMARL's actors observe together: last-seen defended zone (0 =
    undefended), high-response load, any defended zone compromised, quarter of the horizon."""
    phase = int(np.argmax(np.where(PHASE_MASK, probs[None], 0.0).max(1)))
    zone = zone_input(env.zone) + 1
    load = min(K, int(env.load))
    comp = int(bool(np.any(env.compromised[E.AGENT_ZONE])))
    step = min(3, int(4 * env.t / max(1, env.max_steps)))
    risk = min(2, int(3 * float(probs.max())))
    v = 0
    for item, radix in zip((phase, zone, load, comp, step, risk), STATE_RADIX):
        if not 0 <= item < radix:
            raise RuntimeError("Q state out of range")
        v = v * radix + item
    return v


# ----------------------------------------------------------------------------------------------- policy, training
def _episode_key(spec) -> str:
    return hashlib.sha256(np.ascontiguousarray(spec.u).tobytes()).hexdigest()[:16]


class Policy:
    """Deployment: the selected Q table and TGXAI-Net; ASREF with epsilon 0 (P* = gbest). EEMARL's evaluator
    interleaves episodes, so each episode (env) keeps its own swarm, seeded from the cell seed and the episode
    (run and its environment draws), never from the order of evaluation."""

    def __init__(self, q: np.ndarray, predictor_state: dict, seed: int):
        self.q, self.seed = q, int(seed)
        self.threat = Threat(predictor_state)
        self.eps = {}

    def _new(self, env):
        rec = self.eps[id(env)] = [Swarm(episode_rng("deploy", self.seed, env.spec.run_id, _episode_key(env.spec))),
                                   None]
        return rec

    def begin(self, env):
        self._new(env)

    def __call__(self, env):
        rec = self.eps.get(id(env))
        if rec is None or env.t == 0:
            rec = self._new(env)
        if rec[1] is not None and env.t != rec[1] + 1:
            raise RuntimeError("the ASD policy must be called once before every step")
        rec[1] = env.t
        aid = rec[0].choose(self.q[q_state(env, self.threat(env))], 0.0)
        return CONFIGS[aid].tolist()


def _seed_all(seed: int):
    random.seed(seed)
    np.random.seed(seed % (2 ** 32))
    torch.manual_seed(seed)


def _specs(runs, ctx):
    rng = np.random.default_rng(0)                    # uniforms are not used by the predictor
    meta = E.scenario_metadata(ctx.cfg.goals)
    return [E.make_spec(r, rng, meta) for r in runs]


def train(ctx, predictor_cap: int | None = None):
    """TGXAI-Net on the fold's training runs (validation runs for its checkpoint), then ASREF + Q-learning for
    ctx.env_steps environment steps; EEMARL's selection rule at ctx.checks."""
    DEV.configure("cpu", 1)
    _seed_all(ctx.seed)
    pred = train_predictor(_specs(ctx.train_runs, ctx), ctx.val_specs, ctx.seed, predictor_cap)
    threat = Threat(pred["state"])
    q = np.zeros((N_STATES, N_CONFIGS), np.float32)
    pool, env = ctx.pool(), ctx.env()
    checks = set(ctx.checks)
    eps = HP["epsilon_start"]
    steps = episodes = denied = redrawn = 0
    high_hist = np.zeros(K + 1, np.int64)
    state_visits = np.zeros(N_STATES, np.int64)
    td_abs, td_n, rew_sum, log = 0.0, 0, 0.0, []
    hit, regret = 0, 0.0                       # diagnostic only: gbest vs the exact best of F over all 1,152
    all_ids = np.arange(N_CONFIGS)
    while steps < ctx.env_steps:
        env.reset(pool.next())
        episodes += 1
        swarm = Swarm(episode_rng("train", ctx.seed, episodes))
        s = q_state(env, threat(env))                                     # before command 0
        while not env.done and steps < ctx.env_steps:
            aid = swarm.choose(q[s], eps)
            f_all = fitness(q[s], all_ids)
            gap = float(f_all.max() - f_all[swarm.gbest_id])
            hit += int(gap <= 0.0)
            regret += gap
            r, done, info = env.step(CONFIGS[aid].tolist())
            s2 = s if done else q_state(env, threat(env))
            td = q_update(q, s, aid, r, s2, done)
            state_visits[s] += 1
            high_hist[int(N_HIGH[aid])] += 1
            denied += info["denied"]
            td_abs += abs(td)
            td_n += 1
            rew_sum += r
            steps += 1
            s = s2
            if steps in checks:
                pol = Policy(q.copy(), pred["state"], ctx.seed)
                ctx.check(steps, pol, pol.q, episodes)
                log.append([steps, episodes, eps, td_abs / max(td_n, 1), rew_sum / steps,
                            int(np.count_nonzero(q)), hit / max(td_n, 1), regret / max(td_n, 1)])
                td_abs, td_n, hit, regret = 0.0, 0, 0, 0.0
        redrawn += swarm.redrawn
        eps = max(HP["epsilon_min"], HP["epsilon_decay"] * eps)         # per episode
    best = ctx.best
    q_sel = best["payload"]
    nz = np.flatnonzero(q_sel)
    params = {f"predictor__{k.replace('.', '_')}": v.numpy() for k, v in pred["state"].items()}
    params.update({"q_selected_index": nz.astype(np.int64), "q_selected_value": q_sel.reshape(-1)[nz]})
    return {"policy": Policy(q_sel, pred["state"], ctx.seed), "best_step": best["step"],
            "best_validation": best["summary"], "curve": ctx.curve, "episodes": episodes, "params": params,
            "extra": {"env_steps_taken": steps, "epsilon_final": eps, "denied_requests": int(denied),
                      "q_shape": [N_STATES, N_CONFIGS], "q_selected_nonzero": int(len(nz)),
                      "q_final_nonzero": int(np.count_nonzero(q)),
                      "q_final_sha256": hashlib.sha256(q.tobytes()).hexdigest(),
                      "states_visited": int(np.count_nonzero(state_visits)),
                      "training_high_responses_per_step": high_hist.tolist(),
                      "swarm_particles_redrawn_per_decision": redrawn / max(steps, 1),
                      "predictor": {k: pred[k] for k in ("best_update", "best_val_bce", "updates_completed",
                                                         "stop", "curve", "train_windows", "val_windows",
                                                         "parameters", "sampler_unseen_windows")},
                      "zone_adjacency": pred["adjacency"].tolist(),
                      "check_log_columns": ["env_steps", "episodes", "epsilon", "mean_abs_td_error",
                                            "mean_reward_so_far", "q_nonzero", "gbest_is_exact_best_share",
                                            "mean_gbest_fitness_gap"],
                      "check_log": log}}
