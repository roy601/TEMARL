# -*- coding: utf-8 -*-
"""TEMARL inside CADO's simulator (Idea 03; draft, DESIGN.md CB1-CB9).

CADO's side is the authors' Supplement S1 code, loaded unchanged from reproductions/cado/external/s1/code:
episodes from `generate_episode`, rewards from `score_event`, metrics from `evaluate_episode`. TEMARL's
side: a history encoder (TEMARL's Transformer recipe, allpos training) over past alerts, frozen, and a
PPO actor-critic (D1.0's MAPPO settings with one agent).

CADO's evaluation seeds (0-29, its Table 2) are BLOCKED here until the protocol is frozen. `smoke` uses
training seeds and validation seeds (100-129) only. Run with this folder's venv:

    deception_comparison/track_b_their_env/cado_sim/venv/Scripts/python.exe \
        deception_comparison/track_b_their_env/cado_sim/cado_temarl.py smoke
"""
from __future__ import annotations

import argparse
import copy
import math
import random
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
S1_CODE = REPO / "reproductions" / "cado" / "external" / "s1" / "code"
sys.path.insert(0, str(S1_CODE))
import run_experiments as R  # noqa: E402  (the authors' simulator and scorer, unchanged)

EVAL_SEEDS = range(R.N_SEEDS)              # CADO's Table 2 seeds: blocked until the freeze (CB8)
VAL_SEEDS = range(100, 130)                # CB7: validation episodes, disjoint from 0-29
TRAIN_SEED0 = 1_000_000                    # CB7: training episodes, seed 1,000,000 + k
ENC_SEED0 = 2_000_000                      # CB4: encoder pretraining episodes
COMBOS = [(s, a) for s in R.SCENARIOS for a in R.ATTACKERS]
W = 16                                     # TEMARL's window (CB4)
N_ACT = len(R.ACTION_LABELS)               # observe, honeypoint, honeyproxy, honeytrace
# D1.0's MAPPO settings (mappo_cmd.HP), one agent (CB5), with ONE change: gamma = 0 (CB5a). In CADO's
# simulator every episode's alerts are generated in advance and no action changes a later alert or its
# reward, so the return of an alert is its own reward; discounting later rewards only adds noise.
HP = {"lr": 5e-4, "ppo_epochs": 10, "clip": 0.2, "gamma": 0.0, "gae_lambda": 0.95, "entropy_coef": 0.01,
      "max_grad_norm": 10.0, "episodes_per_update": 32, "hidden": 64}
H_DIM, N_LAYERS, N_HEADS, D_FF, DROPOUT = 64, 2, 4, 128, 0.1   # TEMARL's Transformer (encoders_cmd)
OBS_FIELDS = ("confidence", "severity", "criticality", "capacity", "completeness")


# ----------------------------------------------------------------------------- observation (CB2)
def obs(event) -> np.ndarray:
    """CB2 (revised 2026-11-30, after the code review, before any freeze): CADO's observable alert fields
    WITHOUT `stage` and `risk`. In the simulator a benign alert always has stage 0 (0 of 28,506 benign vs
    13,106 of 14,694 malicious alerts on seeds 100-129 have stage > 0), and risk = a known linear function of
    confidence, severity, criticality and stage, so either field reveals the latent label. Never the latent
    label, the ideal action or the random draws."""
    return np.array([*(event[k] for k in OBS_FIELDS), *event["observed_features"]], np.float32)


OBS_DIM = len(OBS_FIELDS) + 5


def episode(seed, scenario, attacker, ood=False):
    return R.generate_episode(seed, scenario, attacker, ood=ood)


def window(hist, t):
    """Left-padded window of the alerts BEFORE t (past only), as TEMARL's history_window."""
    x = np.zeros((W, OBS_DIM), np.float32)
    m = np.zeros(W, np.float32)
    past = hist[max(0, t - W):t]
    if len(past):
        x[W - len(past):], m[W - len(past):] = past, 1.0
    return x, m


# ----------------------------------------------------------------------------- encoder (CB3, CB4)
class SinusoidalPE(nn.Module):
    def __init__(self, d, n):
        super().__init__()
        pe = torch.zeros(n, d)
        pos = torch.arange(n).unsqueeze(1).float()
        div = torch.exp(torch.arange(0, d, 2).float() * (-math.log(10000.0) / d))
        pe[:, 0::2], pe[:, 1::2] = torch.sin(pos * div), torch.cos(pos * div)
        self.register_buffer("pe", pe.unsqueeze(0))

    def forward(self, x):
        return x + self.pe[:, :x.shape[1]]


class AlertEncoder(nn.Module):
    """TEMARL's Transformer recipe with a linear embedding for continuous alert fields; causal
    attention; trained 'allpos' (every real position predicts the next alert)."""

    def __init__(self):
        super().__init__()
        self.embed = nn.Linear(OBS_DIM, H_DIM)
        self.pos = SinusoidalPE(H_DIM, W)
        layer = nn.TransformerEncoderLayer(d_model=H_DIM, nhead=N_HEADS, dim_feedforward=D_FF,
                                           dropout=DROPOUT, batch_first=True)
        self.enc = nn.TransformerEncoder(layer, num_layers=N_LAYERS, norm=nn.LayerNorm(H_DIM))
        self.head = nn.Linear(H_DIM, OBS_DIM)
        self.register_buffer("causal", torch.triu(torch.ones(W, W, dtype=torch.bool), 1))

    def states(self, x, m):
        """Query q may attend to key k only if k <= q and k is real; every position may attend to
        itself, so no attention row is empty (a padded position then sees only itself and is never
        seen by a real one)."""
        pad = m < 0.5
        block = self.causal.unsqueeze(0) | pad.unsqueeze(1)                    # (B, W, W)
        block = block & ~torch.eye(W, dtype=torch.bool).unsqueeze(0)
        block = block.repeat_interleave(N_HEADS, 0)                           # (B * heads, W, W)
        return self.enc(self.pos(self.embed(x)), mask=block)

    def forward(self, x, m):
        """h = the last position's state (the most recent past alert); zeros for an empty window."""
        h = self.states(x, m)[:, -1]
        return h * (m.sum(1, keepdim=True) > 0).float()

    def loss(self, x, m, y):
        """allpos: position k predicts step k+1; the last position predicts y (the alert at t)."""
        pred = self.head(self.states(x, m))
        tgt = torch.cat([x[:, 1:], y.unsqueeze(1)], 1)
        valid = m.clone()
        err = ((pred - tgt) ** 2).mean(-1) * valid
        return err.sum() / valid.sum().clamp(min=1)


def encoder_windows(seeds_combos):
    X, M, Y = [], [], []
    for seed, (sc, at) in seeds_combos:
        o = np.stack([obs(e) for e in episode(seed, sc, at)])
        for t in range(1, len(o)):
            x, m = window(o, t)
            X.append(x), M.append(m), Y.append(o[t])
    return (torch.as_tensor(np.stack(X)), torch.as_tensor(np.stack(M)), torch.as_tensor(np.stack(Y)))


def pretrain_encoder(seed, n_episodes=1200, max_updates=9152, check_every=143, patience=16, verbose=False):
    """CB4: Adam 1e-3, batch 256, checkpoint on validation MSE, patience 16 checks (protocol 1.2's
    budget and patience rule)."""
    torch.manual_seed(seed)
    rng = random.Random(seed)
    tr = encoder_windows([(ENC_SEED0 + 10_000 * seed + k, rng.choice(COMBOS)) for k in range(n_episodes)])
    va = encoder_windows([(s, c) for s in VAL_SEEDS for c in COMBOS][::6])
    enc = AlertEncoder()
    opt = torch.optim.Adam(enc.parameters(), lr=1e-3)
    best = {"mse": float("inf"), "state": None, "update": 0}
    bad, n, last_check = 0, tr[0].shape[0], 0
    g = torch.Generator().manual_seed(seed)

    def check(upd):
        enc.eval()
        with torch.no_grad():
            vl = float(enc.loss(*va))
        if verbose:
            print(f"  encoder update {upd}: validation MSE {vl:.5f}", flush=True)
        if vl < best["mse"]:
            best.update(mse=vl, state=copy.deepcopy(enc.state_dict()), update=upd)
            return 0
        return 1

    upd = 0
    for upd in range(1, max_updates + 1):
        enc.train()
        idx = torch.randint(0, n, (256,), generator=g)
        loss = enc.loss(tr[0][idx], tr[1][idx], tr[2][idx])
        opt.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(enc.parameters(), 1.0)
        opt.step()
        if upd % check_every == 0:
            last_check = upd
            bad = 0 if check(upd) == 0 else bad + 1
            if bad >= patience:
                break
    if last_check != upd:                       # the budget ended between checks: check the last state too
        check(upd)
    enc.load_state_dict(best["state"])
    enc.eval()
    for p in enc.parameters():
        p.requires_grad_(False)
    return enc, {"validation_mse": best["mse"], "kept_update": best["update"], "updates_run": upd}


# ----------------------------------------------------------------------------- PPO (CB5, CB6)
class ActorCritic(nn.Module):
    def __init__(self):
        super().__init__()
        d, h = OBS_DIM + H_DIM, HP["hidden"]
        self.actor = nn.Sequential(nn.Linear(d, h), nn.Tanh(), nn.Linear(h, h), nn.Tanh(), nn.Linear(h, N_ACT))
        self.critic = nn.Sequential(nn.Linear(d, h), nn.Tanh(), nn.Linear(h, h), nn.Tanh(), nn.Linear(h, 1))

    def dist(self, z):
        return torch.distributions.Categorical(logits=self.actor(z))


def features(enc, o_hist, t, use_history):
    """[current alert, h of the alerts before it]; h = 0 for the NoHistory arm."""
    cur = o_hist[t]
    if not use_history or enc is None:
        return np.concatenate([cur, np.zeros(H_DIM, np.float32)])
    x, m = window(o_hist, t)
    with torch.no_grad():
        h = enc(torch.as_tensor(x).unsqueeze(0), torch.as_tensor(m).unsqueeze(0))[0].numpy()
    return np.concatenate([cur, h])


def batch_features(enc, obs_eps, t, use_history):
    cur = np.stack([o[t] for o in obs_eps])
    if not use_history or enc is None:
        return np.concatenate([cur, np.zeros((len(obs_eps), H_DIM), np.float32)], 1)
    wins = [window(o, t) for o in obs_eps]
    x = torch.as_tensor(np.stack([w[0] for w in wins]))
    m = torch.as_tensor(np.stack([w[1] for w in wins]))
    with torch.no_grad():
        h = enc(x, m).numpy()
    return np.concatenate([cur, h], 1)


class Agent:
    """Greedy CADO-simulator policy for evaluation: the action with the highest probability."""

    def __init__(self, net, enc, use_history):
        self.net, self.enc, self.use_history = net, enc, use_history
        self.hist = []

    def choose(self, event):
        if event["event_id"] == 0:
            self.hist = []
        o_hist = np.stack(self.hist + [obs(event)])
        z = torch.as_tensor(features(self.enc, o_hist, len(self.hist), self.use_history)).unsqueeze(0)
        with torch.no_grad():
            a = int(self.net.actor(z).argmax(-1))
        self.hist.append(obs(event))
        return a


def evaluate(agent, seeds, ood=False, allow_eval_seeds=False):
    """CADO's own evaluate_episode, with the policy 'TEMARL' routed to `agent` (CB8)."""
    if not allow_eval_seeds and any(s in EVAL_SEEDS for s in seeds):
        raise PermissionError("CADO's evaluation seeds 0-29 are blocked until the protocol is frozen")
    original = R.choose_action

    def choose(policy, event, state):
        if policy == "TEMARL":
            return agent.choose(event), "temarl"
        return original(policy, event, state)

    R.choose_action = choose
    try:
        attackers = R.OOD_ATTACKER if ood else R.ATTACKERS
        return [R.evaluate_episode(s, sc, at, "TEMARL", ood=ood)
                for s in seeds for sc in R.SCENARIOS for at in attackers]
    finally:
        R.choose_action = original


def train(seed, env_steps, enc, use_history, n_evals=10, verbose=False):
    """CB5-CB7: PPO on simulator episodes (training seeds only); the checkpoint with the best mean
    validation utility (CADO's primary metric) is kept."""
    torch.manual_seed(seed)
    rng = random.Random(seed)
    net = ActorCritic()
    opt = torch.optim.Adam(net.parameters(), lr=HP["lr"])
    n_ep = HP["episodes_per_update"]
    marks = [int(round(env_steps * k / n_evals)) for k in range(1, n_evals + 1)]
    best = {"val_utility": -float("inf"), "state": None, "step": 0}
    curve, steps, k, nxt, t0 = [], 0, 0, 0, time.time()
    while steps < env_steps:
        eps = []
        for _ in range(n_ep):
            sc, at = rng.choice(COMBOS)
            eps.append(episode(TRAIN_SEED0 + 100_000 * seed + k, sc, at))
            k += 1
        obs_eps = [np.stack([obs(e) for e in ep]) for ep in eps]
        T = len(eps[0])
        Z = np.zeros((T, n_ep, OBS_DIM + H_DIM), np.float32)
        A = np.zeros((T, n_ep), np.int64)
        LP = np.zeros((T, n_ep), np.float32)
        V = np.zeros((T + 1, n_ep), np.float32)
        Rw = np.zeros((T, n_ep), np.float32)
        for t in range(T):
            Z[t] = batch_features(enc, obs_eps, t, use_history)
            with torch.no_grad():
                z = torch.as_tensor(Z[t])
                d = net.dist(z)
                a = d.sample()
                LP[t], V[t] = d.log_prob(a).numpy(), net.critic(z).squeeze(-1).numpy()
            A[t] = a.numpy()
            Rw[t] = [R.score_event(int(A[t, i]), eps[i][t])["utility"] for i in range(n_ep)]
        steps += T * n_ep
        adv = np.zeros_like(Rw)
        g = np.zeros(n_ep, np.float32)
        for t in reversed(range(T)):
            nonterm = 0.0 if t == T - 1 else 1.0
            delta = Rw[t] + HP["gamma"] * V[t + 1] * nonterm - V[t]
            g = delta + HP["gamma"] * HP["gae_lambda"] * nonterm * g
            adv[t] = g
        ret = adv + V[:-1]
        z = torch.as_tensor(Z.reshape(-1, Z.shape[-1]))
        a_t, lp_old = torch.as_tensor(A.reshape(-1)), torch.as_tensor(LP.reshape(-1))
        adv_t = torch.as_tensor(adv.reshape(-1))
        adv_t = (adv_t - adv_t.mean()) / (adv_t.std() + 1e-8)
        ret_t = torch.as_tensor(ret.reshape(-1))
        for _ in range(HP["ppo_epochs"]):
            d = net.dist(z)
            ratio = torch.exp(d.log_prob(a_t) - lp_old)
            pol = -torch.min(ratio * adv_t, ratio.clamp(1 - HP["clip"], 1 + HP["clip"]) * adv_t).mean()
            val = ((net.critic(z).squeeze(-1) - ret_t) ** 2).mean()
            loss = pol + 0.5 * val - HP["entropy_coef"] * d.entropy().mean()
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), HP["max_grad_norm"])
            opt.step()
        while nxt < len(marks) and steps >= marks[nxt]:
            rows = evaluate(Agent(net, enc, use_history), VAL_SEEDS)
            vu = float(np.mean([r["utility"] for r in rows]))
            curve.append({"step": steps, "val_utility": vu})
            if vu > best["val_utility"]:
                best = {"val_utility": vu, "state": copy.deepcopy(net.state_dict()), "step": steps}
            if verbose:
                print(f"  step {steps:>9,}  validation utility {vu:.4f}", flush=True)
            nxt += 1
    net.load_state_dict(best["state"])
    return {"net": net, "curve": curve, "best_step": best["step"], "best_val_utility": best["val_utility"],
            "seconds": time.time() - t0}


def smoke(steps, seed):
    enc, info = pretrain_encoder(seed, n_episodes=60, max_updates=286, check_every=143)
    print(f"encoder: validation MSE {info['validation_mse']:.5f} (kept update {info['kept_update']} of {info['updates_run']})")
    for use_h in (True, False):
        res = train(seed, steps, enc, use_h, n_evals=2, verbose=True)
        print(f"{'TEMARL' if use_h else 'NoHistory'}: best validation utility {res['best_val_utility']:.4f} "
              f"in {res['seconds']:.0f} s")
    base = [R.evaluate_episode(s, sc, at, "CADO") for s in VAL_SEEDS for sc in R.SCENARIOS for at in R.ATTACKERS]
    print(f"CADO on the same validation episodes: utility {np.mean([r['utility'] for r in base]):.4f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["smoke"])
    ap.add_argument("--steps", type=int, default=7680)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    smoke(a.steps, a.seed)
