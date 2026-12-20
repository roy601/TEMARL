# Checkpoint-selection pilot: copy of exploration_train.py with only resume-version,
# checkpoint-bank recording/persistence/return and source-identity file list changed.
# PPO arithmetic, validation draws, RNG calls and E1-first selection are unchanged.
# -*- coding: utf-8 -*-
"""Exploration pilot. Numerical copy of concurrent_training/train.py with a declared entropy schedule
and additional diagnostics. Environment, reward, PPO settings and selection otherwise follow the source.

Follows v.1's trainer line by line where the world allows it (same HP, Critic, ValueNorm, GAE, clipped policy
loss, value scale update, value clipping on normalised values, advantage normalisation, minibatches, gradient
clipping, checkpoint rule). Differences, all declared:
  - the environment is a two-stream bundle (adapter.Adapter around concurrent sim 0.2);
  - the actor is the two-stream gated actor; the critic input is adapter.critic_input;
  - the budget counts PROCESSED COMMANDS; validation checks are evenly spaced in commands;
  - cost curriculum: costs x c, c = min(1, commands so far / (RAMP x budget)), set at the start of each update;
  - PPO log-probabilities use the proposed (sampled) actions; executed actions are recorded for diagnostics;
  - an evaluation of the untrained actor (update 0) is recorded for the learning check; it is never selectable.
"""
from __future__ import annotations

import copy
import pickle
import random
import time
from collections import deque
from pathlib import Path
from typing import Callable, Dict, Optional

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

import bundles as B
from actor import build_actor, gate_parameters
from adapter import A, LOCAL2_DIM, L_SIGHTED, Adapter, critic_dim
from common import H_DIM, N_SLOTS, M, S, cells, code_identity, paths, trainer
from evaluate import actor_tensors, evaluate, key, summarise

HP = dict(trainer.HP)
BUDGET = 1_024_000                      # processed commands; pilot5's per-cell budget
RAMP = 0.5
SELECT_REPEATS = 2                      # x 3 pairs x 17 schedules = 102 selection bundles per check
RESUME_VERSION = 2


class Interrupted(RuntimeError):
    """Raised by `stop_after_update` (tests): a killed process after a saved check."""


def cost_factor(commands: int, budget: int, ramp: float = RAMP) -> float:
    return min(1.0, commands / (ramp * budget))


def eval_thresholds(budget: int, n_evals: int):
    return [-(-budget * k // n_evals) for k in range(1, n_evals + 1)]          # ceil(budget k / n)


class VecBundles:
    """n parallel bundles; resets a finished bundle with the next training bundle at once (as v.1's VecEnv)."""

    def __init__(self, n, cfg, crules, source: B.TrainBundles, recent_fn=None):
        self.envs = [Adapter(cfg, crules, recent_fn) for _ in range(n)]
        self.source = source
        self.base_costs = self.envs[0].env.costs.copy()
        self.cost_factor = 1.0
        self.local = np.zeros((n, A, LOCAL2_DIM), np.float32)
        self.h = np.zeros((n, N_SLOTS, H_DIM), np.float32)
        self.mask = np.zeros((n, N_SLOTS), np.float32)
        self.sighted = np.zeros((n, A, N_SLOTS), np.float32)
        self.recent = np.ones((n, N_SLOTS), np.float32)
        for i in range(n):
            self._reset(i)

    def set_cost_factor(self, c: float):
        for e in self.envs:
            e.env.costs = self.base_costs * c
        self.cost_factor = float(c)

    def _reset(self, i):
        b, tb, bor = self.source.next()
        self.envs[i].reset(b, tb, bor)
        self._copy(i)

    def _copy(self, i):
        e = self.envs[i]
        self.local[i], self.h[i], self.mask[i], self.sighted[i], self.recent[i] = \
            e.local, e.h, e.mask, e.sighted, e.recent

    def critic_input(self, centralised):
        return np.concatenate([e.critic_input(centralised) for e in self.envs], 0)

    def step(self, actions):
        n = len(self.envs)
        rew, done = np.zeros(n, np.float32), np.zeros(n, np.float32)
        ncmd, exe, finished = np.zeros(n, np.int64), np.zeros((n, A), np.int64), []
        for i, e in enumerate(self.envs):
            r, d, info, nc = e.step(actions[i])
            rew[i], ncmd[i], exe[i] = r, nc, info["executed"]
            if d:
                done[i] = 1.0
                finished.append(e.row())
                self._reset(i)
            else:
                self._copy(i)
        return rew, done, ncmd, exe, finished


def run_identity(arm, seed, budget, hp, cfg, crules, fold, select_repeats, encoder_sha256, max_offset, condition="baseline"):
    return paths.fingerprint({
        "exploration": {"condition": condition, "code": exploration_identity(), "start": 0.05, "ramp": 0.5},
        "arm": arm.to_dict(), "seed": int(seed), "budget_commands": int(budget), "hp": dict(hp),
        "env_config": cfg.to_dict(), "concurrent_rules": crules.to_dict(), "fold": fold["fold"],
        "train_runs": paths.fingerprint(cells.P.runs(fold, "train")),
        "val_runs": paths.fingerprint(cells.P.runs(fold, "val")),
        "scenario_metadata": B.E.scenario_metadata(cfg.goals),
        "select": {"repeats": int(select_repeats), "seed": B.SELECT_SEED, "max_offset": int(max_offset)},
        "bundles": {"train_seed": B.TRAIN_BUNDLE_SEED, "borrow_seed": B.BORROW_SEED,
                    "borrow_share": trainer.BORROWED_SHARE if arm.encoder else 0.0},
        "curriculum": {"cost_ramp": RAMP, "exposure_ramp": "not applied (no-op at dead-end exposure 0)"},
        "window": int(cells.data.W), "max_steps": int(cells.MAX_STEPS),
        "encoder_checkpoint_sha256": encoder_sha256, "code": code_identity()})


def _flat(module):
    return torch.cat([p.detach().reshape(-1).cpu().float() for p in module.parameters()])


def train(arm, encoder, cfg, fold, seed: int, budget: int = BUDGET, device: str = "cpu", hp: Optional[dict] = None,
          resume_path: Optional[Path] = None, stop_after_update: Optional[int] = None,
          encoder_sha256: Optional[str] = None, select_repeats: int = SELECT_REPEATS,
          crules=S.PRIMARY_RULES, heartbeat: Optional[Callable] = None,
          max_offset: int = B.MAX_OFFSET, condition="baseline") -> Dict:
    hp = dict(HP if hp is None else hp)
    for name in ("ppo_epochs", "n_evals", "n_envs", "rollout_len", "n_minibatch"):
        if not isinstance(hp[name], (int, np.integer)) or isinstance(hp[name], bool) or hp[name] < 1:
            raise ValueError(f"{name} must be a positive integer")
    if not isinstance(budget, (int, np.integer)) or isinstance(budget, bool) or budget < 1:
        raise ValueError("budget must be a positive integer (processed commands)")
    T, NE = hp["rollout_len"], hp["n_envs"]
    trainer.minibatches(torch.arange(T * NE * A), hp["n_minibatch"])
    if (encoder is None) != (arm.encoder is None):
        raise ValueError(f"{arm.name}: encoder presence does not match the arm")
    hb = heartbeat or (lambda **kw: None)
    torch.manual_seed(seed)
    np.random.seed(seed % (2 ** 32))
    random.seed(seed)
    if encoder is not None and encoder_sha256 is None:
        encoder_sha256 = "weights:" + paths.fingerprint(
            {k: v.detach().cpu().numpy() for k, v in encoder.state_dict().items()})
    identity = run_identity(arm, seed, budget, hp, cfg, crules, fold, select_repeats, encoder_sha256, max_offset, condition)
    t0 = time.time()

    bank = M.HistoryBank(encoder, cells.data.W, device, h_zero=(encoder is None))
    val = B.validation_bundles(fold, seed, select_repeats, B.SELECT_SEED, cfg, max_offset)
    actor = build_actor(arm.fusion).to(device)
    actor.configure_reliability(encoder)
    from eemarl.fusion.reliability import RecentError
    recent_fn = RecentError.from_actor(actor) if actor.needs_recent else None
    centralised = arm.centralised
    cdim = critic_dim(centralised)
    critic = M.Critic(cdim).to(device)
    init_actor, init_critic = _flat(actor), _flat(critic)
    init_gate = torch.cat([p.detach().reshape(-1).cpu() for p in gate_parameters(actor)])
    opt_a = torch.optim.Adam(actor.parameters(), lr=hp["lr"], eps=1e-5)
    opt_c = torch.optim.Adam(critic.parameters(), lr=hp["lr"], eps=1e-5)
    vnorm = M.ValueNorm()
    thresholds = eval_thresholds(budget, hp["n_evals"])
    state = {"upd": 0, "commands": 0, "ticks": 0, "next_eval": 0, "curve": [], "diagnostics": [],
             "recent": deque(maxlen=400), "best": {"key": None, "actor": None, "update": 0, "summary": None},
             "elapsed": 0.0, "untrained": None, "checkpoint_bank": []}

    if resume_path is not None and Path(resume_path).exists():
        with open(resume_path, "rb") as fh:
            saved = pickle.load(fh)
        if saved.get("version") != RESUME_VERSION or saved.get("identity") != identity:
            raise RuntimeError(f"{resume_path}: resume state belongs to another cell or configuration")
        actor.load_state_dict(saved["actor"])
        critic.load_state_dict(saved["critic"])
        opt_a.load_state_dict(saved["opt_a"])
        opt_c.load_state_dict(saved["opt_c"])
        vnorm = saved["vnorm"]
        vec = saved["vec"]
        vec.source.bank = bank
        init_actor, init_critic, init_gate = saved["init_actor"], saved["init_critic"], saved["init_gate"]
        state = saved["state"]
        trainer._set_rng_state(saved["rng"])
        hb(phase="resumed", update=state["upd"], commands=state["commands"], budget=budget)
    else:
        hb(phase="untrained_eval", update=0, commands=0, budget=budget)
        s0 = summarise(evaluate(actor, val, bank, cfg, crules, device))
        state["untrained"] = s0
        state["curve"].append({"update": 0, "commands": 0, "selectable": False,
                               **{f"val_{k}": (v["value"] if isinstance(v, dict) else v) for k, v in s0.items()}})
        source = B.TrainBundles(cells.P.runs(fold, "train"), seed, cfg, bank,
                                trainer.BORROWED_SHARE if encoder is not None else 0.0, max_offset)
        vec = VecBundles(NE, cfg, crules, source, recent_fn)

    while state["commands"] < budget:
        upd = state["upd"] + 1
        entropy_coef = entropy_coefficient(condition, state["commands"], budget, hp["entropy_coef"])
        vec.set_cost_factor(cost_factor(state["commands"], budget))
        buf_l = np.zeros((T, NE, A, LOCAL2_DIM), np.float32)
        buf_h = np.zeros((T, NE, N_SLOTS, H_DIM), np.float32)
        buf_m = np.zeros((T, NE, N_SLOTS), np.float32)
        buf_s = np.zeros((T, NE, A, N_SLOTS), np.float32)
        buf_rc = np.ones((T, NE, N_SLOTS), np.float32)
        buf_c = np.zeros((T, NE * A, cdim), np.float32)
        buf_a = np.zeros((T, NE, A), np.int64)              # proposed (sampled): used by the PPO loss
        buf_x = np.zeros((T, NE, A), np.int64)              # executed (after the budget): diagnostics only
        buf_lp = np.zeros((T, NE, A), np.float32)
        buf_v = np.zeros((T, NE, A), np.float32)
        buf_r = np.zeros((T, NE), np.float32)
        buf_d = np.zeros((T, NE), np.float32)
        buf_n = np.zeros((T, NE), np.int64)
        gate_sum, gate_n, finished = 0.0, 0, []
        prob_sum = np.zeros(6, np.float64)
        reward_by_action = np.zeros(6, np.float64)
        probability_rows = 0
        sighted_prob_sum = np.zeros(6, np.float64)
        sighted_rows = 0

        actor.eval()
        critic.eval()
        with torch.no_grad():
            for t in range(T):
                buf_l[t], buf_h[t], buf_m[t], buf_s[t], buf_rc[t] = vec.local, vec.h, vec.mask, vec.sighted, vec.recent
                buf_c[t] = vec.critic_input(centralised)
                L, H, Mk, Sg, R = actor_tensors(vec.envs, device)
                logits, g = actor(L, H, Mk, Sg, recent=R, return_gate=True)
                dist = torch.distributions.Categorical(logits=logits)
                act = dist.sample()
                prob_sum += dist.probs.detach().double().sum(0).cpu().numpy()
                probability_rows += logits.shape[0]
                seen_now = L[:, L_SIGHTED] > 0
                sighted_prob_sum += dist.probs[seen_now].detach().double().sum(0).cpu().numpy()
                sighted_rows += int(seen_now.sum())
                gate_sum += float(g.float().mean(1).sum())
                gate_n += g.shape[0]
                buf_lp[t] = dist.log_prob(act).cpu().numpy().reshape(NE, A)
                buf_v[t] = critic(torch.as_tensor(buf_c[t], device=device)).cpu().numpy().reshape(NE, A)
                buf_a[t] = act.cpu().numpy().reshape(NE, A)
                r, d, nc, ex, fin = vec.step(buf_a[t])
                buf_r[t], buf_d[t], buf_n[t], buf_x[t] = r, d, nc, ex
                reward_by_action += np.bincount(buf_a[t].reshape(-1), weights=np.repeat(r, A), minlength=6)
                for row in fin:
                    for s_ in row["streams"]:
                        state["recent"].append(s_["dwell"])
                    finished.append(row)
            v_last = critic(torch.as_tensor(vec.critic_input(centralised), device=device)).cpu().numpy().reshape(NE, A)

        vals = np.asarray(vnorm.denormalize(buf_v), np.float32) if vnorm.debias > 0 else buf_v
        vlast = np.asarray(vnorm.denormalize(v_last), np.float32) if vnorm.debias > 0 else v_last
        adv, ret = M.compute_gae(buf_r, buf_d, vals, vlast, hp["gamma"], hp["gae_lambda"])
        var_ret = float(np.var(ret))
        explained_var = float(1.0 - np.var(ret - vals) / var_ret) if var_ret > 1e-12 else float("nan")

        actor.train()
        critic.train()
        N = T * NE * A
        Lb = torch.as_tensor(buf_l.reshape(N, LOCAL2_DIM), device=device)
        Hb = torch.as_tensor(np.repeat(buf_h.reshape(T * NE, N_SLOTS, H_DIM), A, 0), device=device)
        Mb = torch.as_tensor(np.repeat(buf_m.reshape(T * NE, N_SLOTS), A, 0), device=device)
        Sb = torch.as_tensor(buf_s.reshape(N, N_SLOTS), device=device)
        RCb = torch.as_tensor(np.repeat(buf_rc.reshape(T * NE, N_SLOTS), A, 0), device=device)
        Cb = torch.as_tensor(buf_c.reshape(N, -1), device=device)
        Ab = torch.as_tensor(buf_a.reshape(N), device=device)
        LPb = torch.as_tensor(buf_lp.reshape(N), device=device)
        old_raw_values = vals.reshape(N)
        Rb = torch.as_tensor(ret.reshape(N), device=device)
        trainer.update_value_scale(critic, opt_c, vnorm, Rb)
        Vold = torch.as_tensor(np.asarray(vnorm.normalize(old_raw_values), np.float32), device=device)
        Rn = torch.as_tensor(np.asarray(vnorm.normalize(Rb.cpu().numpy()), np.float32), device=device)
        advb = torch.as_tensor(adv.reshape(N), device=device)
        advb = (advb - advb.mean()) / (advb.std() + 1e-8)
        lp_sum = lv_sum = ent_sum = kl_sum = cf_sum = gna_sum = gnc_sum = 0.0
        n_mb = 0
        for _ in range(hp["ppo_epochs"]):
            perm = torch.randperm(N, device=device)
            for ix in trainer.minibatches(perm, hp["n_minibatch"]):
                dist = torch.distributions.Categorical(logits=actor(Lb[ix], Hb[ix], Mb[ix], Sb[ix], recent=RCb[ix]))
                new_lp = dist.log_prob(Ab[ix])
                ent = dist.entropy()
                loss_pi = M.clipped_policy_loss(new_lp, LPb[ix], advb[ix], ent, hp["clip"], entropy_coef)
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
                lp_sum += float(loss_pi.detach())
                lv_sum += float(loss_v.detach())
                ent_sum += float(ent.detach().mean())
                gna_sum += float(gna)
                gnc_sum += float(gnc)
                n_mb += 1

        n_cmd = int(buf_n.sum())
        state["commands"] += n_cmd
        state["ticks"] += T * NE
        hi = np.isin(buf_a, list(S.HIGH))
        fp = np.bincount(buf_a.reshape(-1), minlength=6).astype(np.float64)
        fx = np.bincount(buf_x.reshape(-1), minlength=6).astype(np.float64)
        sighted_freq = np.bincount(buf_a[buf_l[:, :, :, L_SIGHTED] > 0], minlength=6)
        diag = {"update": upd, "commands": state["commands"], "commands_this_update": n_cmd,
                "ticks": state["ticks"], "cost_factor": vec.cost_factor, "entropy_coef": entropy_coef,
                "mean_response_probability": (prob_sum / probability_rows).tolist(),
                "sighted_proposed_count": sighted_freq.tolist(),
                "sighted_rows": sighted_rows,
                "mean_response_probability_sighted": (sighted_prob_sum / sighted_rows).tolist() if sighted_rows else None,
                "proposed_count": fp.astype(int).tolist(), "executed_count": fx.astype(int).tolist(),
                "team_reward_sum_by_proposal": reward_by_action.tolist(),
                "mean_team_reward_when_proposed": [float(reward_by_action[i] / fp[i]) if fp[i] else None for i in range(6)],
                "loss_pi": lp_sum / n_mb, "loss_v": lv_sum / n_mb, "entropy": ent_sum / n_mb,
                "approx_kl": kl_sum / n_mb, "clip_frac": cf_sum / n_mb, "grad_norm_actor": gna_sum / n_mb,
                "grad_norm_critic": gnc_sum / n_mb, "explained_variance": explained_var,
                "proposed_freq": (fp / fp.sum()).tolist(), "executed_freq": (fx / fx.sum()).tolist(),
                "high_requests": int(hi.sum()), "denied": int((buf_a != buf_x).sum()),
                "gate_mean": gate_sum / max(gate_n, 1), "train_bundles": len(finished),
                "train_E1_per_stream": (float(np.mean([s["dwell"] for r in finished for s in r["streams"]]))
                                        if finished else None),
                "train_cost_per_bundle_scaled": (float(np.mean([r["env_cost"] for r in finished]))
                                                 if finished else None)}
        if not np.isfinite([diag["loss_pi"], diag["loss_v"], diag["grad_norm_actor"],
                            diag["grad_norm_critic"]]).all():
            raise FloatingPointError(f"update {upd}: non-finite loss or gradient norm")
        state["diagnostics"].append(diag)
        state["upd"] = upd
        hb(phase="train", update=upd, commands=state["commands"], budget=budget)

        if state["next_eval"] < len(thresholds) and state["commands"] >= thresholds[state["next_eval"]]:
            while state["next_eval"] < len(thresholds) and state["commands"] >= thresholds[state["next_eval"]]:
                state["next_eval"] += 1
            hb(phase="eval", update=upd, commands=state["commands"], budget=budget)
            s = summarise(evaluate(actor, val, bank, cfg, crules, device))
            state["curve"].append({"update": upd, "commands": state["commands"], "selectable": True,
                                   "train_E1_per_stream": float(np.mean(state["recent"])) if state["recent"] else 0.0,
                                   **{f"val_{k}": (v["value"] if isinstance(v, dict) else v) for k, v in s.items()},
                                   "seconds": state["elapsed"] + time.time() - t0})
            state["checkpoint_bank"].append({"update": upd, "summary": copy.deepcopy(s),
                "actor": {k: v.detach().cpu().clone() for k,v in actor.state_dict().items()}})
            if state["best"]["key"] is None or key(s) > state["best"]["key"]:     # strict: earliest wins ties
                state["best"] = {"key": key(s), "actor": copy.deepcopy(actor.state_dict()), "update": upd,
                                 "summary": s}
            if resume_path is not None:
                blob = {"version": RESUME_VERSION, "identity": identity, "actor": actor.state_dict(),
                        "critic": critic.state_dict(), "opt_a": opt_a.state_dict(), "opt_c": opt_c.state_dict(),
                        "vnorm": vnorm, "vec": vec, "state": dict(state, elapsed=state["elapsed"] + time.time() - t0),
                        "init_actor": init_actor, "init_critic": init_critic, "init_gate": init_gate,
                        "rng": trainer._rng_state(device)}
                Path(resume_path).parent.mkdir(parents=True, exist_ok=True)
                tmp = Path(str(resume_path) + ".tmp")
                with open(tmp, "wb") as fh:
                    pickle.dump(blob, fh, protocol=pickle.HIGHEST_PROTOCOL)
                tmp.replace(resume_path)
                digest = Path(resume_path).with_suffix(".sha256")
                tmp_digest = digest.with_suffix(".sha256.tmp")
                tmp_digest.write_text(paths.sha_file(resume_path), encoding="ascii")
                tmp_digest.replace(digest)
                hb(phase="checkpoint", update=upd, commands=state["commands"], budget=budget)
            if stop_after_update is not None and upd >= stop_after_update:
                raise Interrupted(f"stopped after update {upd} (test)")

    final_actor, final_critic = _flat(actor), _flat(critic)
    actor.load_state_dict(state["best"]["actor"])
    gate_now = torch.cat([p.detach().reshape(-1).cpu() for p in gate_parameters(actor)])
    return {"checkpoint_bank": state["checkpoint_bank"], "actor": actor, "critic": critic, "bank": bank, "n_updates": state["upd"],
            "commands_achieved": state["commands"], "ticks": state["ticks"], "curve": state["curve"],
            "diagnostics": state["diagnostics"], "best_update": state["best"]["update"],
            "best_validation": state["best"]["summary"], "untrained_validation": state["untrained"],
            "selection": {"metric": "per-stream E1, then P1; earliest wins ties", "repeats": select_repeats,
                          "bundles": len(val), "seed": B.SELECT_SEED, "update": state["best"]["update"]},
            "parameter_change": {"actor_final_vs_init_l2": float((final_actor - init_actor).norm()),
                                 "actor_selected_vs_init_l2": float((_flat(actor) - init_actor).norm()),
                                 "critic_final_vs_init_l2": float((final_critic - init_critic).norm()),
                                 "gate_selected_vs_init_l2": float((gate_now - init_gate).norm())},
            "seconds": state["elapsed"] + time.time() - t0, "hp": hp, "identity_sha256": identity,
            "history_augmentation": {"borrowed_share_declared": vec.source.borrow_share,
                                     "bundles_started": int(vec.source.started),
                                     "streams_started": int(vec.source.streams),
                                     "borrowed_streams": int(vec.source.borrowed)}}


_NUMERICAL_FILES = (Path(__file__), Path(__file__).with_name("run_selection.py"), Path(__file__).with_name("PROTOCOL.json"),
    Path(__file__).parent.parent / "exploration_pilot" / "exploration_train.py",
    Path(__file__).parent.parent / "exploration_pilot" / "run_exploration.py",
    Path(__file__).parent.parent / "exploration_pilot" / "PROTOCOL.json")
_LOADED_EXPLORATION = {p.relative_to(Path(__file__).resolve().parent.parent).as_posix(): paths.sha_lf(p) for p in _NUMERICAL_FILES}


def exploration_identity():
    current = {p.relative_to(Path(__file__).resolve().parent.parent).as_posix(): paths.sha_lf(p) for p in _NUMERICAL_FILES}
    if current != _LOADED_EXPLORATION:
        raise RuntimeError("Exploration source or protocol changed during execution. Restart the command.")
    return current


def entropy_coefficient(condition, commands, budget, base=0.01):
    if condition not in ("baseline", "schedule"):
        raise ValueError("Unknown exploration condition")
    if budget <= 0 or commands < 0:
        raise ValueError("Invalid command budget or progress")
    if condition == "baseline":
        return base
    return base + (0.05 - base) * max(0.0, 1.0 - commands / (0.5 * budget))
