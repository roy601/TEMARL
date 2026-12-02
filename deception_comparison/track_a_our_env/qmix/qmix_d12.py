# -*- coding: utf-8 -*-
"""QMIX (Rashid et al., ICML 2018) in TEMARL's environment, PyMARL settings (draft for D1.2; DESIGN.md).

RNNAgent and QMixer are PyMARL's (oxwhirl/pymarl, src/modules), ported unchanged. Nothing here builds a
test spec: `smoke` trains on one fold's training runs and selects on its validation runs.

    python deception_comparison/track_a_our_env/qmix/qmix_d12.py smoke --steps 3000
    python deception_comparison/track_a_our_env/qmix/qmix_d12.py smoke --world casinolimit --steps 3000
"""
from __future__ import annotations

import argparse
import copy
import sys
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common as CM  # noqa: E402

# PyMARL default.yaml + algs/qmix.yaml (QA1)
HP = {"gamma": 0.99, "batch_size": 32, "buffer_size": 5000, "lr": 0.0005, "optim_alpha": 0.99,
      "optim_eps": 0.00001, "grad_norm_clip": 10, "rnn_hidden_dim": 64, "obs_agent_id": True,
      "obs_last_action": True, "epsilon_start": 1.0, "epsilon_finish": 0.05, "epsilon_anneal_time": 50000,
      "target_update_interval": 200, "double_q": True, "mixing_embed_dim": 32, "hypernet_layers": 2,
      "hypernet_embed": 64}


class RNNAgent(nn.Module):                      # pymarl src/modules/agents/rnn_agent.py
    def __init__(self, input_shape, n_actions, hidden=HP["rnn_hidden_dim"]):
        super().__init__()
        self.hidden = hidden
        self.fc1 = nn.Linear(input_shape, hidden)
        self.rnn = nn.GRUCell(hidden, hidden)
        self.fc2 = nn.Linear(hidden, n_actions)

    def init_hidden(self, n):
        return self.fc1.weight.new(n, self.hidden).zero_()

    def forward(self, inputs, hidden_state):
        x = F.relu(self.fc1(inputs))
        h = self.rnn(x, hidden_state.reshape(-1, self.hidden))
        return self.fc2(h), h


class QMixer(nn.Module):                        # pymarl src/modules/mixers/qmix.py (hypernet_layers = 2)
    def __init__(self, n_agents, state_dim, embed=HP["mixing_embed_dim"], hyper=HP["hypernet_embed"]):
        super().__init__()
        self.n_agents, self.state_dim, self.embed_dim = n_agents, state_dim, embed
        self.hyper_w_1 = nn.Sequential(nn.Linear(state_dim, hyper), nn.ReLU(), nn.Linear(hyper, embed * n_agents))
        self.hyper_w_final = nn.Sequential(nn.Linear(state_dim, hyper), nn.ReLU(), nn.Linear(hyper, embed))
        self.hyper_b_1 = nn.Linear(state_dim, embed)
        self.V = nn.Sequential(nn.Linear(state_dim, embed), nn.ReLU(), nn.Linear(embed, 1))

    def forward(self, agent_qs, states):
        bs = agent_qs.size(0)
        states = states.reshape(-1, self.state_dim)
        agent_qs = agent_qs.view(-1, 1, self.n_agents)
        w1 = torch.abs(self.hyper_w_1(states)).view(-1, self.n_agents, self.embed_dim)
        b1 = self.hyper_b_1(states).view(-1, 1, self.embed_dim)
        hidden = F.elu(torch.bmm(agent_qs, w1) + b1)
        w_final = torch.abs(self.hyper_w_final(states)).view(-1, self.embed_dim, 1)
        v = self.V(states).view(-1, 1, 1)
        return (torch.bmm(hidden, w_final) + v).view(bs, -1, 1)


def agent_inputs(obs, last_actions, n_agents, n_actions):
    """PyMARL's _build_inputs: observation, last action one-hot, agent id one-hot (QA2)."""
    last = np.zeros((n_agents, n_actions), np.float32)
    last[np.arange(n_agents), last_actions] = 1.0
    return np.concatenate([obs, last, np.eye(n_agents, dtype=np.float32)], axis=1)


class Controller:
    """Shared agent network (parameter sharing, as PyMARL's basic_mac), epsilon-greedy selection."""

    def __init__(self, input_dim, n_agents, n_actions):
        self.n_agents, self.n_actions = n_agents, n_actions
        self.agent = RNNAgent(input_dim, n_actions)
        self.hidden = None

    def reset(self, batch=1):
        self.hidden = self.agent.init_hidden(batch * self.n_agents)

    def act(self, inputs, epsilon, rng):
        with torch.no_grad():
            q, self.hidden = self.agent(torch.as_tensor(inputs), self.hidden)
        greedy = q.argmax(-1).numpy()
        if epsilon <= 0.0:
            return greedy
        explore = rng.random(self.n_agents) < epsilon
        return np.where(explore, rng.integers(0, self.n_actions, self.n_agents), greedy)


class Buffer:
    """Episode replay buffer (buffer_size episodes), variable lengths, float16 storage."""

    def __init__(self, size):
        self.size, self.eps, self.pos = size, [], 0

    def add(self, ep):
        ep = {k: (v.astype(np.float16) if v.dtype == np.float32 else v) for k, v in ep.items()}
        if len(self.eps) < self.size:
            self.eps.append(ep)
        else:
            self.eps[self.pos] = ep
            self.pos = (self.pos + 1) % self.size

    def sample(self, n, rng):
        return [self.eps[i] for i in rng.choice(len(self.eps), n, replace=False)]


def pad_batch(eps):
    """Batch of episodes -> padded tensors; inputs and states carry T + 1 entries (the last is s_T)."""
    T = max(len(e["actions"]) for e in eps)
    B = len(eps)
    n, d = eps[0]["inputs"].shape[1:]
    sd = eps[0]["states"].shape[1]
    X = np.zeros((B, T + 1, n, d), np.float32)
    S = np.zeros((B, T + 1, sd), np.float32)
    A = np.zeros((B, T, n), np.int64)
    R = np.zeros((B, T), np.float32)
    TERM = np.zeros((B, T), np.float32)
    MASK = np.zeros((B, T), np.float32)
    for b, e in enumerate(eps):
        L = len(e["actions"])
        X[b, :L + 1], S[b, :L + 1] = e["inputs"], e["states"]
        A[b, :L], R[b, :L] = e["actions"], e["rewards"]
        TERM[b, L - 1] = 1.0
        MASK[b, :L] = 1.0
    t = torch.as_tensor
    return t(X), t(S), t(A), t(R), t(TERM), t(MASK)


class Learner:
    """PyMARL q_learner: double Q, QMIX mixing, RMSprop, target networks every 200 episodes."""

    def __init__(self, ctrl: Controller, state_dim):
        self.ctrl = ctrl
        self.mixer = QMixer(ctrl.n_agents, state_dim)
        self.target_agent = copy.deepcopy(ctrl.agent)
        self.target_mixer = copy.deepcopy(self.mixer)
        self.params = list(ctrl.agent.parameters()) + list(self.mixer.parameters())
        self.opt = torch.optim.RMSprop(self.params, lr=HP["lr"], alpha=HP["optim_alpha"], eps=HP["optim_eps"])
        self.last_target_update = 0

    def _qs(self, agent, X):
        B, T1, n, d = X.shape
        h = agent.init_hidden(B * n)
        out = []
        for t in range(T1):
            q, h = agent(X[:, t].reshape(B * n, d), h)
            out.append(q.view(B, n, -1))
        return torch.stack(out, 1)                                       # (B, T+1, n, A)

    def train(self, batch, episode):
        X, S, A, R, TERM, MASK = batch
        q = self._qs(self.ctrl.agent, X)
        chosen = q[:, :-1].gather(3, A.unsqueeze(3)).squeeze(3)          # (B, T, n)
        with torch.no_grad():
            tq = self._qs(self.target_agent, X)[:, 1:]
            if HP["double_q"]:
                best = q[:, 1:].detach().argmax(3, keepdim=True)
                tmax = tq.gather(3, best).squeeze(3)
            else:
                tmax = tq.max(3)[0]
            target_tot = self.target_mixer(tmax, S[:, 1:]).squeeze(2)
        tot = self.mixer(chosen, S[:, :-1]).squeeze(2)
        targets = R + HP["gamma"] * (1 - TERM) * target_tot
        td = (tot - targets) * MASK
        loss = (td ** 2).sum() / MASK.sum()
        self.opt.zero_grad()
        loss.backward()
        nn.utils.clip_grad_norm_(self.params, HP["grad_norm_clip"])
        self.opt.step()
        if episode - self.last_target_update >= HP["target_update_interval"]:
            self.target_agent.load_state_dict(self.ctrl.agent.state_dict())
            self.target_mixer.load_state_dict(self.mixer.state_dict())
            self.last_target_update = episode
        return float(loss)


class QmixPolicy:
    """Greedy evaluation policy with recurrent state, callable as policy(env) (begin() at reset)."""

    def __init__(self, agent: RNNAgent):
        self.ctrl = Controller(agent.fc1.in_features, CM.E.N_AGENTS, CM.E.N_ACTIONS)
        self.ctrl.agent = agent
        self.last = None

    def begin(self, env):
        self.ctrl.reset()
        self.last = np.zeros(CM.E.N_AGENTS, np.int64)

    def __call__(self, env):
        x = agent_inputs(env.local_obs(), self.last, CM.E.N_AGENTS, CM.E.N_ACTIONS)
        self.last = self.ctrl.act(x, 0.0, None)
        return self.last.copy()


def train(train_runs, val_specs, cfg, seed, env_steps, max_steps, n_evals=10, verbose=False):
    """QA3-QA5: QMIX on the replay pool; the checkpoint with the best validation E1 is kept."""
    E = CM.E
    CM.seed_all(seed)
    rng = np.random.default_rng(seed)
    nA, nU = E.N_AGENTS, E.N_ACTIONS
    in_dim = E.LOCAL_DIM + nU + nA
    ctrl = Controller(in_dim, nA, nU)
    learner = Learner(ctrl, E.GLOBAL_DIM)
    buf = Buffer(HP["buffer_size"])
    pool = E.ReplayPool(train_runs, seed=900_000 + seed, meta=E.scenario_metadata(cfg.goals))
    env = E.CommandEngagementEnv(cfg, max_steps)
    marks = [int(round(env_steps * k / n_evals)) for k in range(1, n_evals + 1)]
    best = {"val_E1": -float("inf"), "state": None, "step": 0}
    curve, steps, episodes, nxt, t0 = [], 0, 0, 0, time.time()
    while steps < env_steps:
        env.reset(pool.next())
        ctrl.reset()
        last = np.zeros(nA, np.int64)
        X, S, A, Rw = [], [], [], []
        while not env.done:
            eps = max(HP["epsilon_finish"], HP["epsilon_start"]
                      - (HP["epsilon_start"] - HP["epsilon_finish"]) * steps / HP["epsilon_anneal_time"])
            x = agent_inputs(env.local_obs(), last, nA, nU)
            s = env.global_state()
            a = ctrl.act(x, eps, rng)
            r, _, _ = env.step(a)
            X.append(x), S.append(s), A.append(a), Rw.append(float(r))
            last = a
            steps += 1
        X.append(agent_inputs(env.local_obs(), last, nA, nU)), S.append(env.global_state())
        buf.add({"inputs": np.stack(X), "states": np.stack(S), "actions": np.stack(A),
                 "rewards": np.asarray(Rw, np.float32)})
        episodes += 1
        if len(buf.eps) >= HP["batch_size"]:
            learner.train(pad_batch(buf.sample(HP["batch_size"], rng)), episodes)
        while nxt < len(marks) and steps >= marks[nxt]:
            sm = CM.summary(CM.evaluate(QmixPolicy(ctrl.agent), val_specs, cfg, max_steps))
            curve.append({"step": steps, "val_E1": sm["E1"], "val_P1": sm["P1"]})
            if sm["E1"] > best["val_E1"]:
                best = {"val_E1": sm["E1"], "state": copy.deepcopy(ctrl.agent.state_dict()), "step": steps}
            if verbose:
                print(f"  step {steps:>9,}  episodes {episodes:>6}  eps {eps:.3f}  val E1 {sm['E1']:.3f}  "
                      f"val P1 {sm['P1']}", flush=True)
            nxt += 1
    ctrl.agent.load_state_dict(best["state"])
    return {"agent": ctrl.agent, "mixer": learner.mixer, "curve": curve, "best_step": best["step"],
            "best_val_E1": best["val_E1"], "episodes": episodes, "seconds": time.time() - t0}


def smoke(world, steps, fold_index, seed):
    CM.load_world(world)
    name, cfg, tr, va, ms = CM.world_data(fold_index, seed, repeats=2)
    res = train(tr, va, cfg, seed, steps, ms, n_evals=3, verbose=True)
    print(f"{world} fold {name} seed {seed}: {res['episodes']} episodes in {res['seconds']:.0f} s; "
          f"best validation E1 {res['best_val_E1']:.3f} at step {res['best_step']}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["smoke"])
    ap.add_argument("--world", choices=["camlds", "casinolimit"], default="camlds")
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--fold", type=int, default=0)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    smoke(a.world, a.steps, a.fold, a.seed)
