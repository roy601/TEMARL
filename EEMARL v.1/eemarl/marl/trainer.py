# -*- coding: utf-8 -*-
"""MAPPO / IPPO training of one cell (arm, fold, seed), adapted from D1.0's `mappo_cmd.train`.

Unchanged from D1.0 (imported from the frozen module): hyperparameters `HP`, `Critic`, `ValueNorm`,
`compute_gae`, `clipped_policy_loss`, `HistoryBank`, `critic_dim`, `critic_input`, the 64 x 64 rollout, the
update schedule (488 updates = 1,998,848 environment steps for a 2,000,000 budget) and the 10 evenly spaced
validation checks.

Added for EEMARL: the gated actor, the EEMARL environment, the checkpoint rule (highest validation E1, then
validation P1, then the earliest check), learning diagnostics at every update, parameter-change evidence, and
resumable state saved at every validation check (optimisers, value normaliser, every RNG, the in-flight
episodes and the replay pool).

Borrowed-history training (declared 2026-12-08 before any production result; BORROWED_SHARE fixed, not tuned):
for every arm with an encoder, each training episode independently (own RNG, seed 700,000 + cell seed) gets,
with probability BORROWED_SHARE, the history table of a DIFFERENT training run from the same chunk instead of
its own. The recent-error factor is computed from that borrowed table against this episode's observed commands,
exactly as in the borrowed-history evaluation. Reason: the encoder was trained on the training runs, so with own
history the reliability cap is almost always high in training and the actor would rarely practise the low-cap
(state-heavy) decisions that the fallback produces at test time. NoHistory is unchanged (no draws). Validation
checks during training always use own history.

MAPPO critic input: global state + h + agent one-hot (training only; the actor never sees it).
IPPO critic input: the agent's own local observation + h. The actor (shared by the 4 agents, agent id in the
local observation) is identical in both learners.
"""
from __future__ import annotations

import copy
import hashlib
import pickle
import random
import time
from collections import deque
from pathlib import Path
from typing import Dict, Optional

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from .. import paths
from ..envs.env import E, EEMARLEnv, decision_history
from ..envs.rules import PRIMARY
from ..fusion.gmu import build_actor, gate_parameters
from .evaluate import evaluate, summarise

M = paths.load_camlds().marl                       # frozen mappo_cmd
HP = dict(M.HP)                                    # D1.0 values; a cell may only receive a copy
RESUME_VERSION = 6                                 # 6: borrowed-history training episodes
BORROWED_SHARE = 0.2                               # share of training episodes with another run's history


class Interrupted(RuntimeError):
    """Raised by `stop_after_update` (tests): simulates a killed process after a saved check."""


class EpisodeSource:
    """mappo_cmd.Episodes, picklable: the history bank (which holds the encoder) is re-attached on resume.

    `next()` -> (spec, history table, borrowed). With `borrow_share` > 0 each episode independently receives,
    with that probability, the table of another episode of the same chunk whose run differs (its own table if
    the chunk holds no other run). With `borrow_share` = 0 no random number is drawn."""

    def __init__(self, pool, bank, chunk: int = 256, borrow_share: float = 0.0, seed: int = 0):
        if not 0.0 <= float(borrow_share) < 1.0:
            raise ValueError("borrow_share must be in [0, 1)")
        self.pool, self.bank, self.chunk = pool, bank, chunk
        self.q = deque()
        self.borrow_share = float(borrow_share)
        self.rng = np.random.default_rng(seed)
        self.started = 0
        self.borrowed = 0

    def next(self):
        if not self.q:
            specs = [self.pool.next() for _ in range(self.chunk)]
            tables = list(self.bank.tables(specs))
            for k, sp in enumerate(specs):
                tb, borrowed = tables[k], False
                if self.borrow_share > 0 and self.rng.random() < self.borrow_share:
                    donors = [j for j, o in enumerate(specs) if o.run_id != sp.run_id]
                    if donors:
                        tb, borrowed = tables[donors[int(self.rng.integers(len(donors)))]], True
                self.q.append((sp, tb, borrowed))
        sp, tb, borrowed = self.q.popleft()
        self.started += 1
        self.borrowed += int(borrowed)
        return sp, tb, borrowed

    def __getstate__(self):
        d = dict(self.__dict__)
        d["bank"] = None
        return d


class VecEnv:
    """mappo_cmd.VecEnv with the EEMARL environment."""

    def __init__(self, n, cfg, rules, episodes: EpisodeSource, max_steps, recent_fn=None):
        self.envs = [EEMARLEnv(cfg, max_steps, rules) for _ in range(n)]
        for e in self.envs:
            e.future_sealed = True
        self.episodes = episodes
        self.recent_fn = recent_fn                     # reliability.RecentError, or None (no history actor)
        self.rc = [None] * n
        self.rcur = np.ones(n, np.float32)
        self.h = [None] * n
        self.borrowed = [False] * n
        self.local = np.zeros((n, E.N_AGENTS, E.LOCAL_DIM), np.float32)
        self.glob = np.zeros((n, E.GLOBAL_DIM), np.float32)
        self.hcur = np.zeros((n, M.H_DIM), np.float32)
        for i in range(n):
            self._reset(i)

    def _reset(self, i):
        sp, tb, borrowed = self.episodes.next()
        self.envs[i].reset(sp)
        self.h[i] = tb
        self.borrowed[i] = bool(borrowed)
        self.rc[i] = self.recent_fn.column(tb, sp.commands, sp.horizon) if self.recent_fn is not None else None
        self._obs(i)

    def _obs(self, i):
        e = self.envs[i]
        e.local_obs(out=self.local[i])
        e.global_state(out=self.glob[i])
        tb = self.h[i]                                 # borrowed tables: last row once exhausted (as in evaluation)
        self.hcur[i] = decision_history(tb, min(e.t, len(tb) - 1) if self.borrowed[i] else e.t)
        if self.rc[i] is not None:
            self.rcur[i] = self.rc[i][min(e.t, len(self.rc[i]) - 1)]

    def step(self, actions):
        n = len(self.envs)
        rew, done, finished = np.zeros(n, np.float32), np.zeros(n, np.float32), []
        for i, e in enumerate(self.envs):
            r, d, _ = e.step(actions[i])
            rew[i] = r
            if d:
                done[i] = 1.0
                finished.append(e.episode_stats())
                self._reset(i)
            else:
                self._obs(i)
        return rew, done, finished


def _flat(module) -> torch.Tensor:
    return torch.cat([p.detach().reshape(-1).cpu().float() for p in module.parameters()])


def _key(summary: dict):
    return (summary["E1"], summary["P1"] if summary["P1"] is not None else -np.inf)


def _rng_state(device):
    st = {"torch": torch.get_rng_state(), "numpy": np.random.get_state(), "python": random.getstate()}
    if str(device).startswith("cuda"):
        st["cuda"] = torch.cuda.get_rng_state_all()
    return st


def _set_rng_state(st):
    torch.set_rng_state(st["torch"])
    np.random.set_state(st["numpy"])
    random.setstate(st["python"])
    if "cuda" in st:
        torch.cuda.set_rng_state_all(st["cuda"])


def update_value_scale(critic, optimizer, vnorm, returns):
    """Preserve raw value predictions as running target coordinates change.
    Reset output-layer Adam moments because its affine parameterization changed.
    This is an explicit adaptation from the inherited ValueNorm implementation.
    """
    mu, sd = vnorm.stats() if vnorm.debias > 0 else (0.0, 1.0)
    vnorm.update(returns)
    new_mu, new_sd = vnorm.stats()
    layer = critic.net[-1]
    with torch.no_grad():
        layer.weight.mul_(sd / new_sd)
        layer.bias.mul_(sd).add_(mu-new_mu).div_(new_sd)
    for param in layer.parameters(): optimizer.state.pop(param, None)


def budget(env_steps: int, hp: Optional[dict] = None):
    """D1.0's convention: (number of PPO updates, environment steps achieved). 2,000,000 -> (488, 1,998,848)."""
    hp = HP if hp is None else hp
    for name, value in (("env_steps", env_steps), ("rollout_len", hp["rollout_len"]), ("n_envs", hp["n_envs"])):
        if not isinstance(value, (int, np.integer)) or isinstance(value, bool) or value < 1:
            raise ValueError(f"{name} must be a positive integer")
    per_update = hp["rollout_len"] * hp["n_envs"]
    n = max(1, env_steps // per_update)
    return n, n * per_update


def minibatches(permutation, count):
    """Cover every rollout sample exactly once, including a non-divisible tail."""
    if not isinstance(count, (int, np.integer)) or isinstance(count, bool) or not 1 <= count <= len(permutation):
        raise ValueError("n_minibatch must be between 1 and the number of rollout samples")
    return torch.tensor_split(permutation, int(count))


def run_identity(arm, seed: int, env_steps: int, hp: dict, cfg, rules, train_runs, val_specs, window: int,
                 max_steps: int, encoder_sha256: Optional[str]) -> str:
    """What makes two cells the same cell: arm, seed, budget, hyperparameters, environment, response rules,
    training runs, validation episodes (with their random numbers), history window, horizon and the frozen
    encoder checkpoint (by its SHA-256; `registry.load` refuses a checkpoint whose bytes differ). Saved in
    result.json and recomputed by `cells.cell_complete` before a cell is counted."""
    return paths.fingerprint({"arm": arm.to_dict(), "seed": int(seed), "env_steps": int(env_steps), "hp": dict(hp),
                              "env_config": cfg.to_dict(), "rules": rules.to_dict(), "train_runs": list(train_runs),
                              "validation_specs": list(val_specs), "window": int(window),
                              "max_steps": int(max_steps), "encoder_checkpoint_sha256": encoder_sha256,
                              "execution_code_sha256": paths.execution_code_identity()})


def train(arm, encoder, cfg, train_runs, val_specs, seed: int, env_steps: int, window: int, max_steps: int = 64,
          rules=PRIMARY, device: str = "cpu", hp: Optional[dict] = None, resume_path: Optional[Path] = None,
          stop_after_update: Optional[int] = None, verbose: bool = False,
          encoder_sha256: Optional[str] = None) -> Dict:
    """Train one cell. `encoder` is the frozen, verified encoder model (None for NoHistory)."""
    hp = dict(HP if hp is None else hp)
    budget(env_steps, hp)
    for name in ("ppo_epochs", "n_evals"):
        if not isinstance(hp[name], (int, np.integer)) or isinstance(hp[name], bool) or hp[name] < 1:
            raise ValueError(f"{name} must be a positive integer")
    sample_count = hp["rollout_len"] * hp["n_envs"] * E.N_AGENTS
    minibatches(torch.arange(sample_count), hp["n_minibatch"])
    if (encoder is None) != (arm.encoder is None):
        raise ValueError(f"{arm.name}: encoder presence does not match the arm")
    torch.manual_seed(seed)
    np.random.seed(seed % (2 ** 32))
    random.seed(seed)
    if encoder is not None and encoder_sha256 is None:      # direct calls (tests): identify by the weights
        encoder_sha256 = "weights:" + paths.fingerprint(
            {k: v.detach().cpu().numpy() for k, v in encoder.state_dict().items()})
    identity = run_identity(arm, seed, env_steps, hp, cfg, rules, train_runs, val_specs, window, max_steps,
                            encoder_sha256)
    t0 = time.time()

    bank = M.HistoryBank(encoder, window, device, h_zero=(encoder is None))
    pool = E.ReplayPool(train_runs, seed=900_000 + seed, meta=E.scenario_metadata(cfg.goals))
    actor = build_actor(arm.fusion).to(device)
    if hasattr(actor, "configure_reliability"):
        actor.configure_reliability(encoder)
    from ..fusion.reliability import RecentError
    recent_fn = RecentError.from_actor(actor) if getattr(actor, "needs_recent", False) else None
    critic = M.Critic(M.critic_dim(arm.centralised)).to(device)
    init_actor, init_critic = _flat(actor), _flat(critic)
    init_gate = torch.cat([p.detach().reshape(-1).cpu() for p in gate_parameters(actor)]) \
        if gate_parameters(actor) else None
    opt_a = torch.optim.Adam(actor.parameters(), lr=hp["lr"], eps=1e-5)
    opt_c = torch.optim.Adam(critic.parameters(), lr=hp["lr"], eps=1e-5)
    vnorm = M.ValueNorm()

    T, NE, A = hp["rollout_len"], hp["n_envs"], E.N_AGENTS
    n_updates, _ = budget(env_steps, hp)
    eval_at = sorted({int(round(n_updates * k / hp["n_evals"])) for k in range(1, hp["n_evals"] + 1)})
    cdim = M.critic_dim(arm.centralised)
    state = {"upd": 0, "curve": [], "diagnostics": [], "recent": deque(maxlen=400),
             "best": {"key": None, "actor": None, "update": 0, "summary": None}, "elapsed": 0.0}

    if resume_path is not None and Path(resume_path).exists():
        with open(resume_path, "rb") as fh:
            saved = pickle.load(fh)
        if saved["version"] != RESUME_VERSION or saved["identity"] != identity:
            raise RuntimeError(f"{resume_path}: resume state belongs to another cell or configuration")
        actor.load_state_dict(saved["actor"])
        critic.load_state_dict(saved["critic"])
        opt_a.load_state_dict(saved["opt_a"])
        opt_c.load_state_dict(saved["opt_c"])
        vnorm = saved["vnorm"]
        vec = saved["vec"]
        vec.episodes.bank = bank
        init_actor, init_critic, init_gate = saved["init_actor"], saved["init_critic"], saved["init_gate"]
        state = saved["state"]
        _set_rng_state(saved["rng"])
    else:
        vec = VecEnv(NE, cfg, rules, EpisodeSource(pool, bank, borrow_share=BORROWED_SHARE if encoder is not None
                                                   else 0.0, seed=700_000 + seed), max_steps, recent_fn)

    for upd in range(state["upd"] + 1, n_updates + 1):
        buf_l = np.zeros((T, NE, A, E.LOCAL_DIM), np.float32)
        buf_h = np.zeros((T, NE, M.H_DIM), np.float32)
        buf_rc = np.ones((T, NE), np.float32)
        buf_c = np.zeros((T, NE * A, cdim), np.float32)
        buf_a = np.zeros((T, NE, A), np.int64)
        buf_lp = np.zeros((T, NE, A), np.float32)
        buf_v = np.zeros((T, NE, A), np.float32)
        buf_r = np.zeros((T, NE), np.float32)
        buf_d = np.zeros((T, NE), np.float32)
        gate_sum = np.zeros(A, np.float64)
        gate_sq = 0.0
        gate_n = 0
        finished_rows = []

        actor.eval()
        critic.eval()
        with torch.no_grad():
            for t in range(T):
                buf_l[t], buf_h[t], buf_rc[t] = vec.local, vec.hcur, vec.rcur
                buf_c[t] = M.critic_input(arm.centralised, vec.local, vec.hcur, vec.glob)
                Lt = torch.as_tensor(buf_l[t].reshape(NE * A, E.LOCAL_DIM), device=device)
                Ht = torch.as_tensor(np.repeat(buf_h[t], A, 0), device=device)
                Rt = torch.as_tensor(np.repeat(buf_rc[t], A, 0), device=device)
                logits, g = actor(Lt, Ht, return_gate=True, recent=Rt)
                dist = torch.distributions.Categorical(logits=logits)
                act = dist.sample()
                if g is not None:
                    gm = g.float().mean(1).reshape(NE, A).cpu().numpy()
                    gate_sum += gm.sum(0)
                    gate_sq += float((g.float() ** 2).mean(1).sum())
                    gate_n += NE
                buf_lp[t] = dist.log_prob(act).cpu().numpy().reshape(NE, A)
                buf_v[t] = critic(torch.as_tensor(buf_c[t], device=device)).cpu().numpy().reshape(NE, A)
                buf_a[t] = act.cpu().numpy().reshape(NE, A)
                r, d, fin = vec.step(buf_a[t])
                buf_r[t], buf_d[t] = r, d
                for st in fin:
                    state["recent"].append(st["dwell"])
                    finished_rows.append(st)
            v_last = critic(torch.as_tensor(M.critic_input(arm.centralised, vec.local, vec.hcur, vec.glob),
                                            device=device)).cpu().numpy().reshape(NE, A)

        vals = np.asarray(vnorm.denormalize(buf_v), np.float32) if vnorm.debias > 0 else buf_v
        vlast = np.asarray(vnorm.denormalize(v_last), np.float32) if vnorm.debias > 0 else v_last
        adv, ret = M.compute_gae(buf_r, buf_d, vals, vlast, hp["gamma"], hp["gae_lambda"])
        var_ret = float(np.var(ret))
        explained_var = float(1.0 - np.var(ret - vals) / var_ret) if var_ret > 1e-12 else float("nan")

        actor.train()
        critic.train()
        N = T * NE * A
        Lb = torch.as_tensor(buf_l.reshape(N, E.LOCAL_DIM), device=device)
        Hb = torch.as_tensor(np.repeat(buf_h.reshape(T * NE, M.H_DIM), A, 0), device=device)
        RCb = torch.as_tensor(np.repeat(buf_rc.reshape(T * NE), A, 0), device=device)
        Cb = torch.as_tensor(buf_c.reshape(N, -1), device=device)
        Ab = torch.as_tensor(buf_a.reshape(N), device=device)
        LPb = torch.as_tensor(buf_lp.reshape(N), device=device)
        old_raw_values = vals.reshape(N)
        Rb = torch.as_tensor(ret.reshape(N), device=device)
        update_value_scale(critic, opt_c, vnorm, Rb)
        Vold = torch.as_tensor(np.asarray(vnorm.normalize(old_raw_values), np.float32), device=device)
        Rn = torch.as_tensor(np.asarray(vnorm.normalize(Rb.cpu().numpy()), np.float32), device=device)
        advb = torch.as_tensor(adv.reshape(N), device=device)
        advb = (advb - advb.mean()) / (advb.std() + 1e-8)
        lp_sum = lv_sum = ent_sum = kl_sum = cf_sum = gna_sum = gnc_sum = 0.0
        n_mb = 0
        for _ in range(hp["ppo_epochs"]):
            perm = torch.randperm(N, device=device)
            for ix in minibatches(perm, hp["n_minibatch"]):
                dist = torch.distributions.Categorical(logits=actor(Lb[ix], Hb[ix], recent=RCb[ix]))
                new_lp = dist.log_prob(Ab[ix])
                ent = dist.entropy()
                loss_pi = M.clipped_policy_loss(new_lp, LPb[ix], advb[ix], ent, hp["clip"], hp["entropy_coef"])
                opt_a.zero_grad(set_to_none=True)
                loss_pi.backward()
                gna = nn.utils.clip_grad_norm_(actor.parameters(), hp["max_grad_norm"])
                opt_a.step()

                v = critic(Cb[ix])
                vc = Vold[ix] + torch.clamp(v - Vold[ix], -hp["clip"], hp["clip"])
                loss_v = torch.max(F.huber_loss(v, Rn[ix], delta=hp["huber_delta"], reduction="none"),
                                   F.huber_loss(vc, Rn[ix], delta=hp["huber_delta"], reduction="none")).mean()
                opt_c.zero_grad(set_to_none=True)
                loss_v.backward()
                gnc = nn.utils.clip_grad_norm_(critic.parameters(), hp["max_grad_norm"])
                opt_c.step()
                with torch.no_grad():
                    ratio = torch.exp(new_lp - LPb[ix])
                    kl_sum += float((LPb[ix] - new_lp).mean())
                    cf_sum += float(((ratio - 1.0).abs() > hp["clip"]).float().mean())
                lp_sum += float(loss_pi)
                lv_sum += float(loss_v)
                ent_sum += float(ent.mean())
                gna_sum += float(gna)
                gnc_sum += float(gnc)
                n_mb += 1

        counts = np.stack([np.bincount(buf_a[:, :, i].reshape(-1), minlength=E.N_ACTIONS)
                           for i in range(A)]).astype(np.float64)
        diag = {"update": upd, "env_steps": upd * T * NE, "loss_pi": lp_sum / n_mb, "loss_v": lv_sum / n_mb,
                "entropy": ent_sum / n_mb, "approx_kl": kl_sum / n_mb, "clip_frac": cf_sum / n_mb,
                "grad_norm_actor": gna_sum / n_mb, "grad_norm_critic": gnc_sum / n_mb,
                "explained_variance": explained_var,
                "action_freq": (counts.sum(0) / counts.sum()).tolist(),
                "action_freq_agent": (counts / counts.sum(1, keepdims=True)).tolist(),
                "train_episodes": len(finished_rows),
                "train_E1": float(np.mean([s["dwell"] for s in finished_rows])) if finished_rows else None,
                "train_cost": float(np.mean([s["cost"] for s in finished_rows])) if finished_rows else None}
        if gate_n:
            mean = gate_sum.sum() / (gate_n * A)
            diag.update(gate_mean=float(mean), gate_mean_agent=(gate_sum / gate_n).tolist(),
                        gate_std_units=float(np.sqrt(max(gate_sq / (gate_n * A) - mean ** 2, 0.0))))
        state["diagnostics"].append(diag)

        if upd in eval_at:
            rows, _ = evaluate(actor, val_specs, bank.tables(val_specs), cfg, max_steps, rules, device)
            s = summarise(rows)
            state["curve"].append({"update": upd, "env_steps": upd * T * NE,
                                   "train_E1": float(np.mean(state["recent"])) if state["recent"] else 0.0,
                                   **{f"val_{k}": v for k, v in s.items()},
                                   "seconds": state["elapsed"] + time.time() - t0})
            if state["best"]["key"] is None or _key(s) > state["best"]["key"]:   # strict: earliest wins ties
                state["best"] = {"key": _key(s), "actor": copy.deepcopy(actor.state_dict()), "update": upd,
                                 "summary": s}
            if verbose:
                print(f"      {arm.name} upd {upd}/{n_updates} val E1 {s['E1']:.3f} P1 {s['P1']}", flush=True)
            state["upd"] = upd
            if resume_path is not None:
                state_save = dict(state, elapsed=state["elapsed"] + time.time() - t0)
                blob = {"version": RESUME_VERSION, "identity": identity,
                        "actor": actor.state_dict(), "critic": critic.state_dict(), "opt_a": opt_a.state_dict(),
                        "opt_c": opt_c.state_dict(), "vnorm": vnorm, "vec": vec, "state": state_save,
                        "init_actor": init_actor, "init_critic": init_critic, "init_gate": init_gate,
                        "rng": _rng_state(device)}
                Path(resume_path).parent.mkdir(parents=True, exist_ok=True)
                tmp = Path(str(resume_path) + ".tmp")
                with open(tmp, "wb") as fh:
                    pickle.dump(blob, fh, protocol=pickle.HIGHEST_PROTOCOL)
                tmp.replace(resume_path)
            if stop_after_update is not None and upd >= stop_after_update:
                raise Interrupted(f"stopped after update {upd} (test)")
        state["upd"] = upd

    final_actor, final_critic = _flat(actor), _flat(critic)
    actor.load_state_dict(state["best"]["actor"])
    best_actor = _flat(actor)
    gate_now = torch.cat([p.detach().reshape(-1).cpu() for p in gate_parameters(actor)]) \
        if gate_parameters(actor) else None
    return {"actor": actor, "critic": critic, "bank": bank, "n_updates": n_updates,
            "env_steps_achieved": n_updates * T * NE, "eval_at": eval_at, "curve": state["curve"],
            "diagnostics": state["diagnostics"], "best_update": state["best"]["update"],
            "best_validation": state["best"]["summary"],
            "parameter_change": {
                "actor_final_vs_init_l2": float((final_actor - init_actor).norm()),
                "actor_selected_vs_init_l2": float((best_actor - init_actor).norm()),
                "critic_final_vs_init_l2": float((final_critic - init_critic).norm()),
                "gate_selected_vs_init_l2": (float((gate_now - init_gate).norm())
                                             if gate_now is not None else None)},
            "seconds": state["elapsed"] + time.time() - t0, "hp": hp, "identity_sha256": identity,
            "history_augmentation": {"borrowed_share_declared": vec.episodes.borrow_share,
                                     "episodes_started": int(vec.episodes.started),
                                     "borrowed_episodes": int(vec.episodes.borrowed)}}
