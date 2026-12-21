"""Past-only observations for the original single-stream simulator."""
from collections import deque, OrderedDict

import numpy as np
import torch

from eemarl.envs.env import E, EEMARLEnv
from eemarl.fusion.reliability import RECENT_K, RECENT_M, set_f1_np
from eemarl.marl.trainer import M

CRITIC_DIM = E.LOCAL_DIM + M.H_DIM + 1 + E.GLOBAL_DIM
OBJECTIVES = {"control": (0.0, 0.0), "goal_loss": (5.0, 0.0), "goal_loss_depth": (5.0, 0.2)}


def local_observation(env, out, strict_feedback=False):
    if strict_feedback:
        # Allowlist for both actors and the IPPO critic. Simulator compromise
        # flags are not assumed to be available to a honeypot.
        out.fill(0)
        agents = np.arange(E.N_AGENTS)
        out[agents, E.O_AGENT + agents] = 1
        out[agents, E.O_MYDECOY + env.decoys] = 1
        out[:, E.O_MYENGAGED] = env.my_engaged
        agent = E.ZONE_AGENT.get(env.zone) if env.t else None
        if agent is not None:
            out[agent, E.O_SIGHTED] = 1
            out[agent, E.O_TECH + np.asarray(env.cur_cmd, dtype=np.intp)] = 1
        return
    env.local_obs(out)
    if env.t == 0:
        out[:, E.O_SIGHTED] = 0
    out[:, [E.O_LOAD, E.O_STEP, E.O_WIRED]] = 0


def critic_input(centralised, local, history, recent, global_state):
    n = len(local)
    shared = np.zeros((n, E.N_AGENTS, E.GLOBAL_DIM), np.float32)
    if centralised:
        shared[:] = global_state[:, None, :]
    return np.concatenate([local, history, recent[..., None], shared], axis=-1).reshape(-1, CRITIC_DIM)


class EncoderCache:
    """Memoizes a frozen, row-wise transform of a single agent's observed window."""

    batch_size = 32
    capacity = 16_384

    def __init__(self, model, window, device):
        self.model = model.eval().requires_grad_(False)
        self.window = window
        self.device = device
        self.cache = OrderedDict()

    @torch.no_grad()
    def embeddings(self, keys):
        existing = {}
        for key in dict.fromkeys(keys):
            if key in self.cache:
                self.cache.move_to_end(key)
                existing[key] = self.cache[key]
        missing = [key for key in dict.fromkeys(keys) if key not in existing]
        for start in range(0, len(missing), self.batch_size):
            batch = missing[start:start + self.batch_size]
            x = np.zeros((self.batch_size, self.window, E.NT), np.float32)
            mask = np.zeros((self.batch_size, self.window), np.float32)
            for row, key in enumerate(batch):
                for i, labels in enumerate(key, self.window - len(key)):
                    x[row, i, list(labels)] = 1
                    mask[row, i] = 1
            # Fixed shape across calls. Tail rows duplicate a valid window.
            x[len(batch):], mask[len(batch):] = x[0], mask[0]
            encoded = self.model.history(torch.as_tensor(x, device=self.device),
                                         torch.as_tensor(mask, device=self.device)).cpu().numpy()
            for key, value in zip(batch, encoded):
                existing[key] = self.cache[key] = value.copy()
        while len(self.cache) > self.capacity:
            self.cache.popitem(last=False)
        return [existing[key] for key in keys]


class LocalEpisodes:
    """One distinct local history and recent prediction record for every zone."""

    def __init__(self, bank, recent_fn, cfg, rules, max_steps, specs, pool=None, centralised=False,
                 *, objective=None, strict_feedback=False):
        self.bank = bank
        self.window = bank.window
        self.recent_fn = recent_fn
        self.pool = pool
        self.centralised = centralised
        self.objective = OBJECTIVES[objective] if objective is not None else None
        self.strict_feedback = strict_feedback or objective is not None
        self.accounting = dict(eligible_losses=0, new_techniques=0, base_reward=0.0,
                               goal_penalty=0.0, depth_bonus=0.0, shaped_reward=0.0)
        n = len(specs)
        self.envs = [EEMARLEnv(cfg, max_steps, rules) for _ in specs]
        self.local = np.zeros((n, E.N_AGENTS, E.LOCAL_DIM), np.float32)
        self.glob = np.zeros((n, E.GLOBAL_DIM), np.float32) if centralised else None
        self.hcur = np.zeros((n, E.N_AGENTS, M.H_DIM), np.float32)
        self.rcur = np.ones((n, E.N_AGENTS), np.float32)
        self.windows = [
            [deque(maxlen=self.window) for _ in range(E.N_AGENTS)] for _ in specs
        ]
        self.scores = [[deque(maxlen=RECENT_M) for _ in range(E.N_AGENTS)] for _ in specs]
        for i, spec in enumerate(specs):
            self.envs[i].future_sealed = True
            self.reset(i, spec)

    def __getstate__(self):
        return dict(vars(self), bank=None)

    def obs(self, i):
        env = self.envs[i]
        local_observation(env, self.local[i], self.strict_feedback)
        if self.centralised:
            env.global_state(self.glob[i])
            self.glob[i, E.S_REMAIN] = 0
            if env.t == 0:
                self.glob[i, E.S_ZONE:E.S_TECH] = 0

    def reset(self, i, spec):
        self.envs[i].reset(spec)
        self.hcur[i] = 0
        self.rcur[i] = self.recent_fn.prior
        for window, scores in zip(self.windows[i], self.scores[i]):
            window.clear()
            scores.clear()
        self.obs(i)

    def observe(self, i, zone, labels):
        agent = E.ZONE_AGENT.get(zone)
        if agent is None:
            return None
        window = self.windows[i][agent]
        scores = self.scores[i][agent]
        if window:
            predictor = self.recent_fn
            h = np.asarray(self.hcur[i, agent], np.float64)
            log_odds = h @ predictor.W.T + predictor.b
            scores.append(set_f1_np(1.0 / (1.0 + np.exp(-log_odds)), labels))
            self.rcur[i, agent] = (sum(scores) + RECENT_K * predictor.prior) / (len(scores) + RECENT_K)
        window.append(tuple(labels))
        return i, agent, tuple(window)

    def step(self, actions, active=None):
        active = range(len(self.envs)) if active is None else active
        rewards = np.zeros(len(active), np.float32)
        done = np.zeros(len(active), np.float32)
        finished, changed = [], []
        for row, i in enumerate(active):
            env = self.envs[i]
            prior_depth = len(env.depth_set)
            reward, terminal, info = env.step(actions[row])
            if self.objective is not None:
                penalty, bonus = self.objective
                loss = bool(terminal and info["objective"] and env.spec.p1)
                new_techniques = len(env.depth_set) - prior_depth
                applied_penalty = penalty * loss
                applied_bonus = bonus * new_techniques
                self.accounting["eligible_losses"] += int(loss)
                self.accounting["new_techniques"] += new_techniques
                self.accounting["base_reward"] += reward
                self.accounting["goal_penalty"] += applied_penalty
                self.accounting["depth_bonus"] += applied_bonus
                reward = reward - applied_penalty + applied_bonus
                self.accounting["shaped_reward"] += reward
            rewards[row], done[row] = reward, terminal
            if terminal:
                finished.append(self.envs[i].episode_stats())
                if self.pool is not None:
                    self.reset(i, self.pool.next())
            else:
                update = self.observe(i, info["zone"], info["labels"])
                if update is not None:
                    changed.append(update)
                self.obs(i)
        histories = self.bank.embeddings([key for _, _, key in changed])
        for (i, agent, _), embedding in zip(changed, histories):
            self.hcur[i, agent] = embedding
        return rewards, done, finished


def actor_logits(actor, local, history, recent, device, **kwargs):
    return actor(torch.as_tensor(local.reshape(-1, E.LOCAL_DIM), device=device),
                 torch.as_tensor(history.reshape(-1, M.H_DIM), device=device),
                 recent=torch.as_tensor(recent.reshape(-1), device=device), **kwargs)


@torch.no_grad()
def evaluate(actor, bank, recent_fn, specs, cfg, max_steps, rules, device, *, strict_feedback=False):
    actor.eval()
    rows = []
    for start in range(0, len(specs), 128):
        batch = specs[start:start + 128]
        vec = LocalEpisodes(bank, recent_fn, cfg, rules, max_steps, batch, strict_feedback=strict_feedback)
        active = np.arange(len(batch))
        batch_rows = [None] * len(batch)
        while len(active):
            logits = actor_logits(actor, vec.local[active], vec.hcur[active], vec.rcur[active], device)
            actions = logits.argmax(-1).cpu().numpy().reshape(-1, E.N_AGENTS)
            _, done, finished = vec.step(actions, active)
            ended = done.astype(bool)
            for i, row in zip(active[ended], finished):
                batch_rows[i] = row
            active = active[~ended]
        rows.extend(batch_rows)
    return rows
