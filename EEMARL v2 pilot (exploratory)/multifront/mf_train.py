# -*- coding: utf-8 -*-
"""PPO training of one multi-front cell (arm, fold, seed).

Follows the earlier pilots' trainer line by line (v.1 HP, Critic, ValueNorm, GAE returns as critic targets,
clipped policy loss, value-scale update, value clipping on normalised values, advantage normalisation,
minibatches, gradient clipping, checkpoint rule). Declared differences, identical for every arm unless stated:
  - three attacks per bundle in the K = 2, dead-end 0.4 world (v.1's own values), aligned starts;
  - announce-then-act actor (mf_actor); one arm hears nothing;
  - the budget counts joint TICKS: every arm gets the same number of environment steps and PPO updates, except the
    control IPPO_long, which gets three times as many (the counterfactual arms replay 1.5 to 1.7 extra simulator
    ticks per real tick, so this control uses the simulator more than they do);
  - costs rise from 0 to full and the entropy coefficient falls from 0.05 to 0.01 over the first half;
  - training reward: minus 5 once for every eligible attack that reaches its goal (evaluation never uses it);
  - ARM SPECIFIC: critic input (central or local) and credit (gae, td, cf), see mf_rollout.
"""
from __future__ import annotations

import copy
import pickle
import random
import time
from collections import deque
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

import mf_bundles as B
import mf_folds as MF
from eemarl.fusion.reliability import RecentError
from mf_actor import AnnounceActor
from mf_adapter import critic_dim
from mf_common import (GOAL_LOSS_PENALTY, MAX_OFFSET, S, WORLD, M, cells, code_identity, paths, trainer)
from mf_evaluate import evaluate, key, summarise, value
from mf_rollout import CREDITS, VecFronts, advantages, collect, update_inputs

ENCODER = "allpos"
HP = dict(trainer.HP)
BUDGET = 696_320                                     # joint ticks: 170 PPO updates of 64 bundles x 64 ticks
RAMP = 0.5
ENTROPY_START = 0.05
RESUME_VERSION = 1
ROLLOUT_DEVICE = "cpu"                               # simulator-side network calls (tiny batches); updates use `device`
ROLLOUT_SEED = 930_000                               # + cell seed: response sampling and minibatch order


@dataclass(frozen=True)
class Arm:
    name: str
    critic: str                                      # "central" (MAPPO) or "local" (IPPO)
    credit: str                                      # "gae", "td" or "cf"
    listens: bool = True
    budget_factor: int = 1                           # multiple of the common tick budget

    def __post_init__(self):
        if self.critic not in ("central", "local") or self.credit not in CREDITS:
            raise ValueError(self)

    @property
    def centralised(self):
        return self.critic == "central"


ARMS = {a.name: a for a in (
    Arm("IPPO", "local", "gae"),
    Arm("MAPPO", "central", "gae"),
    Arm("MAPPO_CF", "central", "cf"),                # main proposal
    Arm("IPPO_CF", "local", "cf"),
    Arm("MAPPO_CF_silent", "central", "cf", False),
    Arm("IPPO_TD", "local", "td"),
    Arm("MAPPO_TD", "central", "td"),
    Arm("IPPO_long", "local", "gae", budget_factor=3))}


class Interrupted(RuntimeError):
    """Raised by `stop_after_update` (tests): a killed process after a saved check."""


def progress(ticks, budget):
    return min(1.0, ticks / (RAMP * budget))


def entropy_coefficient(ticks, budget, end):
    return end + (ENTROPY_START - end) * (1.0 - progress(ticks, budget))


def n_updates_of(budget, hp):
    per = hp["rollout_len"] * hp["n_envs"]
    if budget < per or budget % per:
        raise ValueError(f"the tick budget must be a positive multiple of {per}")
    return budget // per


def eval_updates(n_updates, n_evals):
    return sorted({-(-n_updates * k // n_evals) for k in range(1, n_evals + 1)})


def run_identity(arm, fold_id, seed, budget, hp, cfg, select_bundles, encoder_sha256):
    runs = MF.all_runs()
    p = MF.parts(MF.fold_index(fold_id))
    return paths.fingerprint({
        "arm": asdict(arm), "encoder": ENCODER, "fold": fold_id, "seed": int(seed),
        "budget_ticks": int(budget) * arm.budget_factor,
        "hp": dict(hp), "env_config": cfg.to_dict(), "world": WORLD.to_dict(),
        "train_runs": paths.fingerprint([runs[r] for ids in p["train"].values() for r in ids]),
        "select_runs": paths.fingerprint([runs[r] for ids in p["select"].values() for r in ids]),
        "bundles": {"train_seed": B.TRAIN_BUNDLE_SEED, "borrow_seed": B.BORROW_SEED, "select_seed": B.SELECT_SEED,
                    "borrow_share": trainer.BORROWED_SHARE, "select_bundles": int(select_bundles),
                    "max_offset": MAX_OFFSET, "keep": B.KEEP},
        "schedule": {"ramp": RAMP, "entropy_start": ENTROPY_START, "goal_loss_penalty": GOAL_LOSS_PENALTY},
        "window": int(cells.data.W), "encoder_checkpoint_sha256": encoder_sha256, "code": code_identity()})


def _flat(module):
    return torch.cat([p.detach().reshape(-1).cpu().float() for p in module.parameters()])


def ppo_update(actor, critic, opt_a, opt_c, vnorm, b, adv, ret, old_values, hp, entropy_coef, device):
    """v.1's update on one rollout; returns mean diagnostics."""
    T, NE, A = adv.shape
    N = T * NE * A
    actor.train()
    critic.train()
    x = update_inputs(b, slice(0, T), device)
    t = lambda v: torch.as_tensor(v, device=device)
    heard, act, logp = t(b["heard"].reshape(N, -1)), t(b["act"].reshape(N)), t(b["logp"].reshape(N))
    C, R = t(b["critic"][:T].reshape(N, -1)), t(ret.reshape(N))
    trainer.update_value_scale(critic, opt_c, vnorm, R)
    v_old = t(np.asarray(vnorm.normalize(old_values.reshape(N)), np.float32))
    target = t(np.asarray(vnorm.normalize(R.cpu().numpy()), np.float32))
    ad = t(adv.reshape(N))
    ad = (ad - ad.mean()) / (ad.std() + 1e-8)
    out = dict.fromkeys(("loss_pi", "loss_v", "entropy", "approx_kl", "clip_frac", "grad_actor", "grad_critic"), 0.0)
    n = 0
    for _ in range(hp["ppo_epochs"]):
        for ix in trainer.minibatches(torch.randperm(N, device=device), hp["n_minibatch"]):
            whole = len(ix) == N                     # one minibatch: the order of the rows does not matter
            g = (lambda v: v) if whole else (lambda v: v[ix])
            lp_all = torch.log_softmax(actor(*[g(v) for v in x], heard=g(heard)), -1)
            new = lp_all.gather(-1, g(act).unsqueeze(-1)).squeeze(-1)
            ent = -(lp_all.exp() * lp_all).sum(-1)
            loss = M.clipped_policy_loss(new, g(logp), g(ad), ent, hp["clip"], entropy_coef)
            opt_a.zero_grad(set_to_none=True)
            loss.backward()
            ga = nn.utils.clip_grad_norm_(actor.parameters(), hp["max_grad_norm"])
            opt_a.step()
            v = critic(g(C))
            vc = g(v_old) + torch.clamp(v - g(v_old), -hp["clip"], hp["clip"])
            loss_v = torch.max(F.huber_loss(v, g(target), delta=hp["huber_delta"], reduction="none"),
                               F.huber_loss(vc, g(target), delta=hp["huber_delta"], reduction="none")).mean()
            opt_c.zero_grad(set_to_none=True)
            loss_v.backward()
            gc = nn.utils.clip_grad_norm_(critic.parameters(), hp["max_grad_norm"])
            opt_c.step()
            with torch.no_grad():
                d = new - g(logp)
                for k, val in (("loss_pi", loss), ("loss_v", loss_v), ("entropy", ent.mean()), ("approx_kl", -d.mean()),
                               ("clip_frac", ((d.exp() - 1).abs() > hp["clip"]).float().mean()), ("grad_actor", ga),
                               ("grad_critic", gc)):
                    out[k] += val.detach()
            n += 1
    out = {k: float(v) / n for k, v in out.items()}
    if not all(np.isfinite(v) for v in out.values()):
        raise FloatingPointError("non-finite loss or gradient norm")
    return out


def build(arm, encoder, seed, device, hp):
    """Networks and optimisers. The actor's initial weights depend on the seed only, never on the arm."""
    torch.manual_seed(seed)
    np.random.seed(seed % (2 ** 32))
    random.seed(seed)
    actor = AnnounceActor(True, arm.listens).to(device)
    actor.configure_reliability(encoder)
    critic = M.Critic(critic_dim(arm.centralised)).to(device)
    opt = lambda m: torch.optim.Adam(m.parameters(), lr=hp["lr"], eps=1e-5)
    return actor, critic, opt(actor), opt(critic), M.ValueNorm()


def rollout_copy(actor, device):
    """The actor that plays: `actor` itself if it already lives on the rollout device, else a copy to be synced."""
    return actor if torch.device(device).type == ROLLOUT_DEVICE else copy.deepcopy(actor).to(ROLLOUT_DEVICE)


def sync(player, actor):
    if player is not actor:
        player.load_state_dict(actor.state_dict())


def train(arm, encoder, cfg, fold_id, seed, budget=BUDGET, device="cpu", hp=None, resume_path=None,
          stop_after_update=None, encoder_sha256=None, select_bundles=B.SELECT_BUNDLES, heartbeat=None,
          snapshot=None):
    """Train one cell and return its result. `budget`: the common tick budget (before the arm's factor). `snapshot(update, actor, critic, vnorm)`: read-only hook of the
    credit audit, called before the update."""
    hp, common = dict(HP if hp is None else hp), budget
    budget = common * arm.budget_factor
    n_upd = n_updates_of(budget, hp)
    T, NE = hp["rollout_len"], hp["n_envs"]
    hb = heartbeat or (lambda **kw: None)
    if encoder_sha256 is None:
        encoder_sha256 = "weights:" + paths.fingerprint({k: v.detach().cpu().numpy()
                                                         for k, v in encoder.state_dict().items()})
    identity = run_identity(arm, fold_id, seed, common, hp, cfg, select_bundles, encoder_sha256)
    t0 = time.time()
    actor, critic, opt_a, opt_c, vnorm = build(arm, encoder, seed, device, hp)
    player = rollout_copy(actor, device)
    encoder = copy.deepcopy(encoder).to(ROLLOUT_DEVICE)
    bank = M.HistoryBank(encoder, cells.data.W, ROLLOUT_DEVICE, h_zero=False)
    chosen = B.fixed_bundles("select", fold_id, seed, select_bundles, cfg)
    check = lambda: summarise(evaluate(player, chosen, bank, cfg, device=ROLLOUT_DEVICE))
    point = lambda s: {f"val_{k}": value(s, k) for k in s}
    evals = set(eval_updates(n_upd, hp["n_evals"]))
    init = _flat(actor)
    state = {"upd": 0, "ticks": 0, "commands": 0, "curve": [], "diagnostics": [], "recent": deque(maxlen=600),
             "best": {"key": None, "actor": None, "update": 0, "summary": None}, "elapsed": 0.0, "untrained": None}
    if resume_path is not None and Path(resume_path).exists():
        with open(resume_path, "rb") as fh:
            saved = pickle.load(fh)
        if saved.get("version") != RESUME_VERSION or saved.get("identity") != identity:
            raise RuntimeError(f"{resume_path}: resume state belongs to another cell or configuration")
        for m, k in ((actor, "actor"), (critic, "critic"), (opt_a, "opt_a"), (opt_c, "opt_c")):
            m.load_state_dict(saved[k])
        sync(player, actor)
        vnorm, vec, state = saved["vnorm"], saved["vec"], saved["state"]
        vec.source.bank = bank
        trainer._set_rng_state(saved["rng"])
        hb(phase="resumed", update=state["upd"], commands=state["ticks"], budget=budget)
    else:
        hb(phase="untrained_eval", update=0, commands=0, budget=budget)
        state["untrained"] = check()
        state["curve"].append({"update": 0, "ticks": 0, "selectable": False, **point(state["untrained"])})
        source = B.TrainBundles(fold_id, seed, cfg, bank, trainer.BORROWED_SHARE)
        vec = VecFronts(NE, cfg, source, RecentError.from_actor(player))
        torch.manual_seed(ROLLOUT_SEED + seed)       # the critic's size must not change the rollout draws
    while state["upd"] < n_upd:
        upd = state["upd"] + 1
        c = progress(state["ticks"], budget)
        vec.set_cost_factor(c)
        ent = entropy_coefficient(state["ticks"], budget, hp["entropy_coef"])
        if snapshot is not None:
            snapshot(upd, actor, critic, vnorm)
        t1 = time.time()
        critic.eval()
        b, cf, finished, gate = collect(player, vec, T, arm.centralised, arm.credit == "cf", ROLLOUT_DEVICE)
        t2 = time.time()
        adv, ret, old, info = advantages(arm.credit, b, cf, critic, vnorm, hp, device)
        ev = float(1.0 - np.var(ret - old) / max(np.var(ret), 1e-12))
        d = ppo_update(actor, critic, opt_a, opt_c, vnorm, b, adv, ret, old, hp, ent, device)
        sync(player, actor)
        t3 = time.time()
        state["upd"] = upd
        state["ticks"] += T * NE
        state["commands"] += int(b["ncmd"].sum())
        for r in finished:
            state["recent"].extend(s["dwell"] for s in r["streams"])
        freq = lambda v: (np.bincount(v.reshape(-1), minlength=6) / v.size).tolist()
        state["diagnostics"].append({
            "update": upd, "ticks": state["ticks"], "commands": state["commands"], "cost_factor": c, "entropy_coef": ent,
            **d, "explained_variance": ev, "gate_mean": gate, "proposed_freq": freq(b["act"]),
            "executed_freq": freq(b["exe"]), "denied": int((b["act"] != b["exe"]).sum()),
            "high_requests": int(np.isin(b["act"], list(S.HIGH)).sum()), "train_bundles": len(finished),
            "train_E1": float(np.mean(state["recent"])) if state["recent"] else None,
            "mean_reward": float(b["rew"].mean()), **info, "seconds_rollout": t2 - t1, "seconds_update": t3 - t2})
        hb(phase="train", update=upd, commands=state["ticks"], budget=budget)
        if upd in evals:
            hb(phase="eval", update=upd, commands=state["ticks"], budget=budget)
            s = check()
            state["curve"].append({"update": upd, "ticks": state["ticks"], "selectable": True, **point(s)})
            if state["best"]["key"] is None or key(s) > state["best"]["key"]:      # strict: earliest wins ties
                state["best"] = {"key": key(s), "actor": copy.deepcopy(actor.state_dict()), "update": upd, "summary": s}
            if resume_path is not None:
                save_resume(resume_path, {
                    "version": RESUME_VERSION, "identity": identity, "actor": actor.state_dict(),
                    "critic": critic.state_dict(), "opt_a": opt_a.state_dict(), "opt_c": opt_c.state_dict(),
                    "vnorm": vnorm, "vec": vec, "rng": trainer._rng_state(device),
                    "state": dict(state, elapsed=state["elapsed"] + time.time() - t0)})
            if stop_after_update is not None and upd >= stop_after_update:
                raise Interrupted(f"stopped after update {upd} (test)")
    last = _flat(actor)
    actor.load_state_dict(state["best"]["actor"])
    return {"actor": actor, "critic": critic, "vnorm": vnorm, "bank": bank, "identity_sha256": identity, "hp": hp,
            "n_updates": state["upd"], "ticks": state["ticks"], "commands": state["commands"],
            "curve": state["curve"], "diagnostics": state["diagnostics"], "best_update": state["best"]["update"],
            "selected": state["best"]["summary"], "untrained": state["untrained"],
            "selection": {"metric": "per-stream E1, then P1; earliest wins ties", "bundles": len(chosen),
                          "seed": B.SELECT_SEED, "split": "select"},
            "parameter_change": {"last_vs_init_l2": float((last - init).norm()),
                                 "selected_vs_init_l2": float((_flat(actor) - init).norm())},
            "history_augmentation": {"share_declared": vec.source.borrow_share, "bundles": vec.source.started,
                                     "streams": vec.source.streams, "borrowed": vec.source.borrowed},
            "seconds": state["elapsed"] + time.time() - t0}


def save_resume(path, blob):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(str(path) + ".tmp")
    with open(tmp, "wb") as fh:
        pickle.dump(blob, fh, protocol=pickle.HIGHEST_PROTOCOL)
    tmp.replace(path)
    digest = path.with_suffix(".sha256")
    part = digest.with_suffix(".sha256.tmp")
    part.write_text(paths.sha_file(path), encoding="ascii")
    part.replace(digest)
