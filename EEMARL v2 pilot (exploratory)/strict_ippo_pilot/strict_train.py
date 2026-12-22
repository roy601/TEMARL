"""PPO update from v.1, with per-zone history and width-matched value inputs.

The original training module remains frozen. This loop keeps its optimiser,
GAE, proposed-action log probabilities, value normalisation and selection rule.
"""
from __future__ import annotations

import copy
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

from eemarl.envs.env import E
from eemarl.envs.rules import PRIMARY
from eemarl.fusion.gmu import build_actor, gate_parameters
from eemarl.fusion.reliability import RecentError
from eemarl.marl.evaluate import summarise
from eemarl.marl.trainer import (
    HP, M, Interrupted, _flat, _key, _rng_state, _set_rng_state,
    budget, minibatches, update_value_scale,
)
from strict_observation import CRITIC_DIM, EncoderCache, LocalEpisodes, actor_logits, critic_input, evaluate

RESUME_VERSION = 1


def train(arm, encoder, cfg, train_runs, val_specs, seed: int, env_steps: int, window: int, max_steps: int = 64,
          rules=PRIMARY, device: str = "cpu", hp: Optional[dict] = None, resume_path: Optional[Path] = None,
          stop_after_update: Optional[int] = None, verbose: bool = False,
          identity: str = "", objective=None, capture_checkpoints: bool = False) -> Dict:
    """Train one cell. `encoder` is the frozen, verified encoder model (None for NoHistory)."""
    hp = dict(HP if hp is None else hp)
    budget(env_steps, hp)
    for name in ("ppo_epochs", "n_evals"):
        if not isinstance(hp[name], (int, np.integer)) or isinstance(hp[name], bool) or hp[name] < 1:
            raise ValueError(f"{name} must be a positive integer")
    sample_count = hp["rollout_len"] * hp["n_envs"] * E.N_AGENTS
    minibatches(torch.arange(sample_count), hp["n_minibatch"])
    if encoder is None or arm.encoder != "allpos":
        raise ValueError("Both arms require the frozen allpos encoder")
    torch.manual_seed(seed)
    np.random.seed(seed % (2 ** 32))
    random.seed(seed)
    if not identity:
        raise ValueError("Training requires an experiment identity")
    t0 = time.time()

    bank = EncoderCache(encoder, window, device)
    pool = E.ReplayPool(train_runs, seed=900_000 + seed, meta=E.scenario_metadata(cfg.goals))
    actor = build_actor(arm.fusion).to(device)
    actor.configure_reliability(encoder)
    recent_fn = RecentError.from_actor(actor)
    critic = M.Critic(CRITIC_DIM).to(device)
    init_actor, init_critic = _flat(actor), _flat(critic)
    init_gate = torch.cat([p.detach().reshape(-1).cpu() for p in gate_parameters(actor)]) \
        if gate_parameters(actor) else None
    opt_a = torch.optim.Adam(actor.parameters(), lr=hp["lr"], eps=1e-5)
    opt_c = torch.optim.Adam(critic.parameters(), lr=hp["lr"], eps=1e-5)
    vnorm = M.ValueNorm()

    T, NE, A = hp["rollout_len"], hp["n_envs"], E.N_AGENTS
    n_updates, _ = budget(env_steps, hp)
    eval_at = sorted({int(round(n_updates * k / hp["n_evals"])) for k in range(1, hp["n_evals"] + 1)})
    cdim = CRITIC_DIM
    state = {"upd": 0, "curve": [], "diagnostics": [], "recent": deque(maxlen=400),
             "best": {"key": None, "actor": None, "update": 0, "summary": None}, "elapsed": 0.0}
    if capture_checkpoints:
        state["checkpoints"] = {}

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
        vec.bank = bank
        init_actor, init_critic, init_gate = saved["init_actor"], saved["init_critic"], saved["init_gate"]
        state = saved["state"]
        if ("checkpoints" in state) != capture_checkpoints:
            raise RuntimeError("Resume checkpoint capture mode differs")
        _set_rng_state(saved["rng"])
    else:
        vec = LocalEpisodes(bank, recent_fn, cfg, rules, max_steps, [pool.next() for _ in range(NE)],
                            pool=pool, centralised=arm.centralised, objective=objective)

    for upd in range(state["upd"] + 1, n_updates + 1):
        buf_l = np.zeros((T, NE, A, E.LOCAL_DIM), np.float32)
        buf_h = np.zeros((T, NE, A, M.H_DIM), np.float32)
        buf_rc = np.ones((T, NE, A), np.float32)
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
                buf_c[t] = critic_input(arm.centralised, vec.local, vec.hcur, vec.rcur, vec.glob)
                logits, g = actor_logits(actor, buf_l[t], buf_h[t], buf_rc[t], device, return_gate=True)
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
            v_last = critic(torch.as_tensor(critic_input(arm.centralised, vec.local, vec.hcur, vec.rcur, vec.glob),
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
        Hb = torch.as_tensor(buf_h.reshape(N, M.H_DIM), device=device)
        RCb = torch.as_tensor(buf_rc.reshape(N), device=device)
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
            rows = evaluate(actor, bank, recent_fn, val_specs, cfg, max_steps, rules, device,
                            strict_feedback=objective is not None)
            s = summarise(rows)
            state["curve"].append({"update": upd, "env_steps": upd * T * NE,
                                   "train_E1": float(np.mean(state["recent"])) if state["recent"] else 0.0,
                                   **{f"val_{k}": v for k, v in s.items()},
                                   "seconds": state["elapsed"] + time.time() - t0})
            if state["best"]["key"] is None or _key(s) > state["best"]["key"]:   # strict: earliest wins ties
                state["best"] = {"key": _key(s), "actor": copy.deepcopy(actor.state_dict()), "update": upd,
                                 "summary": s}
            if capture_checkpoints:
                state["checkpoints"][upd] = {
                    name: value.detach().to(device="cpu", copy=True) for name, value in actor.state_dict().items()
                }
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
    return {"actor": actor, "bank": bank, "recent_fn": recent_fn, "n_updates": n_updates,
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
            "reward_accounting": vec.accounting,
            **({"checkpoints": state["checkpoints"]} if capture_checkpoints else {})}
