# -*- coding: utf-8 -*-
"""TEMARL inside CAGE Challenge 4 (Idea 03; draft, DESIGN.md CG1-CG10), against the reproduced H-MARL
policies and team cybermonic.

CC4 is the pinned clone (commit 8c3c50c) used by reproductions/cage4, loaded unchanged, with its own
BlueFlatWrapper. TEMARL's side: MAPPO (D1.0's settings) over the 5 blue agents, a centralised critic, and a
per-agent history encoder (TEMARL's Transformer recipe, allpos, frozen) over the agent's PAST observations.
Scored with the official loop of reproductions/cage4/run.py (sum over steps of the mean blue reward).

The published evaluation seeds (CybORG seeds 0-9) are BLOCKED until the protocol is frozen. Run with the
CAGE 4 reproduction's venv:

    reproductions/cage4/external/venv/Scripts/python.exe \
        deception_comparison/track_b_their_env/cage4/cage4_temarl.py smoke
"""
from __future__ import annotations

import argparse
import copy
import math
import random
import statistics
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
CC4 = REPO / "reproductions" / "cage4" / "external" / "cage-challenge-4"
sys.path.insert(0, str(CC4))
from CybORG import CybORG  # noqa: E402
from CybORG.Agents import SleepAgent, EnterpriseGreenAgent, FiniteStateRedAgent  # noqa: E402
from CybORG.Simulator.Scenarios import EnterpriseScenarioGenerator  # noqa: E402
from CybORG.Agents.Wrappers import BlueFlatWrapper  # noqa: E402

EPISODE_LENGTH = 500                      # the reproduction's evaluation length
EVAL_SEEDS = range(10)                    # the reproduction's CybORG seeds: blocked until the freeze (CG9)
VAL_SEEDS = range(100, 105)               # CG8
TRAIN_SEED0, ENC_SEED0 = 1_000_000, 2_000_000
AGENTS = [f"blue_agent_{i}" for i in range(5)]
SMALL, BIG = AGENTS[:4], AGENTS[4]        # 4 agents with 92 inputs / 82 actions, 1 with 210 / 242
W = 16
H_DIM, N_LAYERS, N_HEADS, D_FF, DROPOUT = 64, 2, 4, 128, 0.1          # TEMARL's Transformer (CG4)
HP = {"lr": 5e-4, "ppo_epochs": 10, "clip": 0.2, "gamma": 0.99, "gae_lambda": 0.95, "entropy_coef": 0.01,
      "max_grad_norm": 10.0, "n_envs": 4, "hidden": 64}                # D1.0's MAPPO settings (CG5)


def make_env(seed: int, steps: int = EPISODE_LENGTH):
    """As reproductions/cage4/run.make_env, with CC4's BlueFlatWrapper instead of a team's wrapper."""
    sg = EnterpriseScenarioGenerator(blue_agent_class=SleepAgent, green_agent_class=EnterpriseGreenAgent,
                                     red_agent_class=FiniteStateRedAgent, steps=steps)
    return BlueFlatWrapper(CybORG(sg, "sim", seed=seed))


# ----------------------------------------------------------------------------- history encoder (CG3, CG4)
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


class ObsEncoder(nn.Module):
    """TEMARL's Transformer recipe over an agent's past observations (0/1 vectors); causal attention;
    allpos training with BCE (every real position predicts the next observation)."""

    def __init__(self, obs_dim):
        super().__init__()
        self.obs_dim = obs_dim
        self.embed = nn.Linear(obs_dim, H_DIM)
        self.pos = SinusoidalPE(H_DIM, W)
        layer = nn.TransformerEncoderLayer(d_model=H_DIM, nhead=N_HEADS, dim_feedforward=D_FF,
                                           dropout=DROPOUT, batch_first=True)
        self.enc = nn.TransformerEncoder(layer, num_layers=N_LAYERS, norm=nn.LayerNorm(H_DIM))
        self.head = nn.Linear(H_DIM, obs_dim)
        self.register_buffer("causal", torch.triu(torch.ones(W, W, dtype=torch.bool), 1))

    def states(self, x, m):
        pad = m < 0.5
        block = (self.causal.unsqueeze(0) | pad.unsqueeze(1)) & ~torch.eye(W, dtype=torch.bool).unsqueeze(0)
        return self.enc(self.pos(self.embed(x)), mask=block.repeat_interleave(N_HEADS, 0))

    def forward(self, x, m):
        return self.states(x, m)[:, -1] * (m.sum(1, keepdim=True) > 0).float()

    def loss(self, x, m, y):
        logits = self.head(self.states(x, m))
        tgt = torch.cat([x[:, 1:], y.unsqueeze(1)], 1)
        err = nn.functional.binary_cross_entropy_with_logits(logits, tgt, reduction="none").mean(-1) * m
        return err.sum() / m.sum().clamp(min=1)


def window(seq, t, dim):
    """Left-padded window of the observations BEFORE step t (past only)."""
    x = np.zeros((W, dim), np.float32)
    m = np.zeros(W, np.float32)
    past = seq[max(0, t - W):t]
    if len(past):
        x[W - len(past):], m[W - len(past):] = np.stack(past), 1.0
    return x, m


def random_masked_action(env, agent, rng):
    return rng.choice([i for i, ok in enumerate(env.action_mask(agent)) if ok])


def collect_sequences(seeds, steps, rng):
    """CG4: per-agent observation sequences under a uniform random valid blue policy."""
    seqs = {a: [] for a in AGENTS}
    for s in seeds:
        env = make_env(s, steps)
        obs, _ = env.reset()
        cur = {a: [obs[a].astype(np.float32)] for a in env.agents}
        for _ in range(steps):
            obs, _, term, trunc, _ = env.step({a: random_masked_action(env, a, rng) for a in env.agents})
            for a in env.agents:
                cur[a].append(obs[a].astype(np.float32))
            if all(term.get(a, False) or trunc.get(a, False) for a in env.agents):
                break
        for a in AGENTS:
            seqs[a].append(cur[a])
    return seqs


def pretrain(seqs_tr, seqs_va, agents, seed, max_updates=9152, check_every=143, patience=16):
    """CG4: Adam 1e-3, batch 256, best validation loss, patience 16 checks (protocol 1.2's rule)."""
    def windows(seqs):
        X, M, Y = [], [], []
        for a in agents:
            for seq in seqs[a]:
                for t in range(1, len(seq)):
                    x, m = window(seq, t, len(seq[0]))
                    X.append(x), M.append(m), Y.append(seq[t])
        return torch.as_tensor(np.stack(X)), torch.as_tensor(np.stack(M)), torch.as_tensor(np.stack(Y))

    torch.manual_seed(seed)
    tr, va = windows(seqs_tr), windows(seqs_va)
    enc = ObsEncoder(tr[0].shape[-1])
    opt = torch.optim.Adam(enc.parameters(), lr=1e-3)
    g = torch.Generator().manual_seed(seed)
    best, bad, upd = (float("inf"), None), 0, 0
    for upd in range(1, max_updates + 1):
        enc.train()
        idx = torch.randint(0, tr[0].shape[0], (256,), generator=g)
        loss = enc.loss(tr[0][idx], tr[1][idx], tr[2][idx])
        opt.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(enc.parameters(), 1.0)
        opt.step()
        if upd % check_every == 0:
            enc.eval()
            with torch.no_grad():
                vl = float(enc.loss(*va))
            best, bad = ((vl, copy.deepcopy(enc.state_dict())), 0) if vl < best[0] else (best, bad + 1)
            if bad >= patience:
                break
    enc.load_state_dict(best[1])
    enc.eval()
    for p in enc.parameters():
        p.requires_grad_(False)
    return enc, {"validation_bce": best[0], "updates": upd}


# ----------------------------------------------------------------------------- MAPPO (CG5, CG6)
class Actor(nn.Module):
    def __init__(self, in_dim, n_act):
        super().__init__()
        h = HP["hidden"]
        self.net = nn.Sequential(nn.Linear(in_dim, h), nn.Tanh(), nn.Linear(h, h), nn.Tanh(), nn.Linear(h, n_act))

    def dist(self, z, mask):
        return torch.distributions.Categorical(logits=self.net(z).masked_fill(~mask, -1e9))


class Team(nn.Module):
    """One actor shared by the 4 identical agents (with an agent id), one for blue_agent_4; a centralised
    critic over every agent's observation and h."""

    def __init__(self, d_small, a_small, d_big, a_big):
        super().__init__()
        self.small = Actor(d_small + H_DIM + len(SMALL), a_small)
        self.big = Actor(d_big + H_DIM, a_big)
        h = HP["hidden"]
        cin = 4 * d_small + d_big + 5 * H_DIM
        self.critic = nn.Sequential(nn.Linear(cin, h), nn.Tanh(), nn.Linear(h, h), nn.Tanh(), nn.Linear(h, 1))

    def actor_of(self, agent):
        return self.big if agent == BIG else self.small


class Histories:
    def __init__(self, encs, use_history):
        self.encs, self.use_history = encs, use_history
        self.seq = {a: [] for a in AGENTS}

    def reset(self, obs):
        self.seq = {a: [obs[a].astype(np.float32)] for a in AGENTS}

    def push(self, obs):
        for a in AGENTS:
            self.seq[a].append(obs[a].astype(np.float32))

    def h(self, agent):
        """h of the observations before the current one (past only); zeros for NoHistory."""
        if not self.use_history:
            return np.zeros(H_DIM, np.float32)
        seq = self.seq[agent]
        x, m = window(seq, len(seq) - 1, len(seq[0]))
        enc = self.encs["big" if agent == BIG else "small"]
        with torch.no_grad():
            return enc(torch.as_tensor(x).unsqueeze(0), torch.as_tensor(m).unsqueeze(0))[0].numpy()


def actor_input(agent, obs, h):
    parts = [obs[agent].astype(np.float32), h]
    if agent != BIG:
        parts.append(np.eye(len(SMALL), dtype=np.float32)[SMALL.index(agent)])
    return np.concatenate(parts)


def critic_input(obs, hs):
    return np.concatenate([obs[a].astype(np.float32) for a in AGENTS] + [hs[a] for a in AGENTS])


def official_episode(env, choose, hist, steps=EPISODE_LENGTH):
    """reproductions/cage4/run.episode: sum over steps of the mean of the agents' rewards, stopping BEFORE
    adding the step at which every agent is done."""
    obs, _ = env.reset()
    hist.reset(obs)
    r = []
    for _ in range(steps):
        actions = {a: choose(env, a, obs, hist) for a in AGENTS if a in env.agents}
        obs, rew, term, trunc, _ = env.step(actions)
        hist.push(obs)
        done = {a: term.get(a, False) or trunc.get(a, False) for a in env.agents}
        if all(done.values()):
            break
        r.append(statistics.mean(rew.values()))
    return sum(r), len(r)


def greedy_chooser(team):
    def choose(env, agent, obs, hist):
        z = torch.as_tensor(actor_input(agent, obs, hist.h(agent))).unsqueeze(0)
        mask = torch.as_tensor(env.action_mask(agent)).unsqueeze(0)
        with torch.no_grad():
            return int(team.actor_of(agent).dist(z, mask).probs.argmax(-1))
    return choose


def evaluate(team, encs, use_history, seeds, episodes, steps=EPISODE_LENGTH, allow_eval_seeds=False):
    """CG9: the official loop on CybORG seeds; the published seeds are blocked until the freeze."""
    if not allow_eval_seeds and any(s in EVAL_SEEDS for s in seeds):
        raise PermissionError("CC4 evaluation seeds 0-9 are blocked until the protocol is frozen")
    out = []
    for s in seeds:
        env = make_env(s, steps)
        for _ in range(episodes):
            out.append(official_episode(env, greedy_chooser(team), Histories(encs, use_history), steps)[0])
    return out


def train(seed, env_steps, encs, use_history, steps=EPISODE_LENGTH, n_evals=10, val_episodes=2, verbose=False):
    """CG5-CG8: MAPPO on CybORG training seeds; the checkpoint with the best mean validation score is kept."""
    torch.manual_seed(seed)
    rng = random.Random(seed)
    probe = make_env(VAL_SEEDS[0], steps)
    o, _ = probe.reset()
    team = Team(len(o[SMALL[0]]), probe.action_space(SMALL[0]).n, len(o[BIG]), probe.action_space(BIG).n)
    opt = torch.optim.Adam(team.parameters(), lr=HP["lr"])
    marks = [int(round(env_steps * k / n_evals)) for k in range(1, n_evals + 1)]
    best = {"val": -float("inf"), "state": None, "step": 0}
    curve, done_steps, k, nxt, t0 = [], 0, 0, 0, time.time()
    while done_steps < env_steps:
        buf = []                                            # (agent, z, mask, action, logp) per step per env
        traj = []
        for _ in range(HP["n_envs"]):
            env = make_env(TRAIN_SEED0 + 100_000 * seed + k, steps)
            k += 1
            obs, _ = env.reset()
            hist = Histories(encs, use_history)
            hist.reset(obs)
            steps_env = []
            for _ in range(steps):
                hs = {a: hist.h(a) for a in AGENTS}
                rec, actions = {}, {}
                for a in AGENTS:
                    z = torch.as_tensor(actor_input(a, obs, hs[a])).unsqueeze(0)
                    mask = torch.as_tensor(env.action_mask(a)).unsqueeze(0)
                    with torch.no_grad():
                        d = team.actor_of(a).dist(z, mask)
                        act = d.sample()
                    actions[a] = int(act)
                    rec[a] = (z[0], mask[0], act[0], d.log_prob(act)[0])
                c = torch.as_tensor(critic_input(obs, hs))
                with torch.no_grad():
                    v = float(team.critic(c))
                obs, rew, term, trunc, _ = env.step(actions)
                hist.push(obs)
                end = all(term.get(a, False) or trunc.get(a, False) for a in env.agents)
                steps_env.append((rec, c, v, statistics.mean(rew.values()), end))
                if end:
                    break
            traj.append(steps_env)
            done_steps += len(steps_env)
        # GAE per environment (the episode end is terminal, CG6)
        Z = {"small": [], "big": []}
        for steps_env in traj:
            g, adv = 0.0, [0.0] * len(steps_env)
            for t in reversed(range(len(steps_env))):
                nxt_v = 0.0 if t == len(steps_env) - 1 else steps_env[t + 1][2]
                nonterm = 0.0 if t == len(steps_env) - 1 else 1.0
                delta = steps_env[t][3] + HP["gamma"] * nxt_v * nonterm - steps_env[t][2]
                g = delta + HP["gamma"] * HP["gae_lambda"] * nonterm * g
                adv[t] = g
            for t, (rec, c, v, r, _) in enumerate(steps_env):
                for a, (z, mask, act, lp) in rec.items():
                    Z["big" if a == BIG else "small"].append((z, mask, act, lp, adv[t]))
                buf.append((c, adv[t] + v))
        all_adv = torch.tensor([x[4] for kind in Z.values() for x in kind])
        mu, sd = float(all_adv.mean()), float(all_adv.std()) + 1e-8
        C = torch.stack([b[0] for b in buf])
        RET = torch.tensor([b[1] for b in buf], dtype=torch.float32)
        groups = {kind: (torch.stack([x[0] for x in xs]), torch.stack([x[1] for x in xs]),
                         torch.stack([x[2] for x in xs]), torch.stack([x[3] for x in xs]),
                         (torch.tensor([x[4] for x in xs], dtype=torch.float32) - mu) / sd)
                  for kind, xs in Z.items() if xs}
        for _ in range(HP["ppo_epochs"]):
            loss = 0.0
            for kind, (z, mask, act, lp_old, adv) in groups.items():
                d = (team.big if kind == "big" else team.small).dist(z, mask)
                ratio = torch.exp(d.log_prob(act) - lp_old)
                loss = loss - torch.min(ratio * adv, ratio.clamp(1 - HP["clip"], 1 + HP["clip"]) * adv).mean() \
                    - HP["entropy_coef"] * d.entropy().mean()
            loss = loss + 0.5 * ((team.critic(C).squeeze(-1) - RET) ** 2).mean()
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(team.parameters(), HP["max_grad_norm"])
            opt.step()
        while nxt < len(marks) and done_steps >= marks[nxt]:
            vals = evaluate(team, encs, use_history, VAL_SEEDS, val_episodes, steps)
            vm = float(np.mean(vals))
            curve.append({"step": done_steps, "val_score": vm})
            if vm > best["val"]:
                best = {"val": vm, "state": copy.deepcopy(team.state_dict()), "step": done_steps}
            if verbose:
                print(f"  step {done_steps:>9,}  validation score {vm:.2f}", flush=True)
            nxt += 1
    team.load_state_dict(best["state"])
    return {"team": team, "curve": curve, "best_step": best["step"], "best_val": best["val"],
            "seconds": time.time() - t0}


def encoders(seed, n_episodes, steps, max_updates=9152):
    rng = random.Random(seed)
    tr = collect_sequences([ENC_SEED0 + 10_000 * seed + i for i in range(n_episodes)], steps, rng)
    va = collect_sequences(list(VAL_SEEDS)[:2], steps, rng)
    small, i_s = pretrain(tr, va, SMALL, seed, max_updates=max_updates)
    big, i_b = pretrain(tr, va, [BIG], seed, max_updates=max_updates)
    return {"small": small, "big": big}, {"small": i_s, "big": i_b}


def smoke(seed):
    steps = 30
    encs, info = encoders(seed, n_episodes=2, steps=steps, max_updates=286)
    print(f"encoders: small {info['small']['validation_bce']:.4f}, big {info['big']['validation_bce']:.4f}")
    for use_h in (True, False):
        res = train(seed, 2 * HP["n_envs"] * steps, encs, use_h, steps=steps, n_evals=2, val_episodes=1, verbose=True)
        print(f"{'TEMARL' if use_h else 'NoHistory'}: best validation score {res['best_val']:.2f} in {res['seconds']:.0f} s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["smoke"])
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    smoke(a.seed)
