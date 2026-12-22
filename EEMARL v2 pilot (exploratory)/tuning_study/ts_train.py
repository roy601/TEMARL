# -*- coding: utf-8 -*-
"""PPO training of one tuning-study cell (arm, config, fold, seed).

Multifront's trainer (`mf_train.train`) line by line: v.1's ValueNorm, GAE returns as critic targets, clipped
policy loss, value-scale update, value clipping on normalised values, advantage normalisation, minibatches,
gradient clipping, the cost ramp, the entropy schedule, the goal-loss penalty, the tick budget and the checkpoint
rule. Declared differences (PROTOCOL.md sections 4 and 5), identical for every arm:
  - strict local inputs, own-window histories and own pooling masks (ts_strict), borrowed histories off;
  - the hyperparameters of one of the 12 configurations (configs.json), including the critic's width (ts_model);
  - every arm is silent (listens=False).
With `strict=False`, `borrow=trainer.BORROWED_SHARE` and the default configuration this is multifront's trainer
(engineering check 4).
"""
from __future__ import annotations

import copy
import pickle
import random
import time
from collections import deque
from dataclasses import asdict, dataclass
from pathlib import Path

from ts_common import CONFIGS, VERSION, WORLD, M, S, cells, code_identity, paths, trainer  # noqa: F401  first

import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn as nn  # noqa: E402
import torch.nn.functional as F  # noqa: E402

import mf_bundles as B  # noqa: E402
import mf_folds as MF  # noqa: E402
import mf_train as MT  # noqa: E402
from eemarl.fusion.reliability import RecentError  # noqa: E402
from mf_actor import AnnounceActor  # noqa: E402
from mf_common import GOAL_LOSS_PENALTY, MAX_OFFSET  # noqa: E402
from ts_evaluate import evaluate, key, summarise, value  # noqa: E402
from ts_model import Critic  # noqa: E402
from ts_rollout import VecStrict, advantages, collect, critic_dim, update_inputs  # noqa: E402
from ts_strict import INPUT_VERSION, OwnHistory  # noqa: E402

ENCODER = MT.ENCODER
BUDGET, RAMP, ENTROPY_START = MT.BUDGET, MT.RAMP, MT.ENTROPY_START
ROLLOUT_DEVICE, ROLLOUT_SEED = MT.ROLLOUT_DEVICE, MT.ROLLOUT_SEED
RESUME_VERSION = 1
progress, entropy_coefficient, n_updates_of, eval_updates = (MT.progress, MT.entropy_coefficient, MT.n_updates_of,
                                                             MT.eval_updates)
rollout_copy, sync, save_resume, Interrupted = MT.rollout_copy, MT.sync, MT.save_resume, MT.Interrupted


@dataclass(frozen=True)
class Arm:
    name: str
    critic: str                                      # "central" or "local"
    credit: str                                      # "gae" or "cf"
    listens: bool = False

    def __post_init__(self):
        if self.critic not in ("central", "local") or self.credit not in ("gae", "td", "cf"):
            raise ValueError(self)

    @property
    def centralised(self):
        return self.critic == "central"


ARMS = {a.name: a for a in (
    Arm("strict_IPPO", "local", "gae"),              # baseline: textbook independent learners
    Arm("MAPPO_CF_silent", "central", "cf"),         # main arm
    Arm("IPPO_CF_strict", "local", "cf"))}           # attribution arm: separates the critic from the credit
ARM_NAMES = tuple(ARMS)


def hp_of(config):
    """The trainer's hyperparameters for one configuration (C00 = multifront's)."""
    return dict(MT.HP, **CONFIGS[config])


def run_identity(arm, config, fold_id, seed, budget, hp, cfg, select_bundles, encoder_sha256, strict=True,
                 borrow=0.0):
    runs = MF.all_runs()
    p = MF.parts(MF.fold_index(fold_id))
    return paths.fingerprint({
        "study": VERSION, "arm": asdict(arm), "config": config, "encoder": ENCODER, "fold": fold_id, "seed": int(seed),
        "budget_ticks": int(budget), "hp": dict(hp), "env_config": cfg.to_dict(), "world": WORLD.to_dict(),
        "train_runs": paths.fingerprint([runs[r] for ids in p["train"].values() for r in ids]),
        "select_runs": paths.fingerprint([runs[r] for ids in p["select"].values() for r in ids]),
        "bundles": {"train_seed": B.TRAIN_BUNDLE_SEED, "borrow_seed": B.BORROW_SEED, "select_seed": B.SELECT_SEED,
                    "borrow_share": float(borrow), "select_bundles": int(select_bundles),
                    "max_offset": MAX_OFFSET, "keep": B.KEEP},
        "schedule": {"ramp": RAMP, "entropy_start": ENTROPY_START, "goal_loss_penalty": GOAL_LOSS_PENALTY},
        "inputs": INPUT_VERSION if strict else "multifront", "window": int(cells.data.W),
        "encoder_checkpoint_sha256": encoder_sha256, "code": code_identity()})


def _flat(module):
    return torch.cat([p.detach().reshape(-1).cpu().float() for p in module.parameters()])


def ppo_update(actor, critic, opt_a, opt_c, vnorm, b, adv, ret, old_values, hp, entropy_coef, device):
    """Multifront's update (mf_train.ppo_update) with per-honeypot actor inputs; returns mean diagnostics."""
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
    """Networks and optimisers. The actor's initial weights depend on the seed only, never on the arm or config."""
    torch.manual_seed(seed)
    np.random.seed(seed % (2 ** 32))
    random.seed(seed)
    actor = AnnounceActor(True, arm.listens).to(device)
    actor.configure_reliability(encoder)
    critic = Critic(critic_dim(arm.centralised), hp["critic_hidden"]).to(device)
    opt = lambda m: torch.optim.Adam(m.parameters(), lr=hp["lr"], eps=1e-5)
    return actor, critic, opt(actor), opt(critic), M.ValueNorm()


def train(arm, encoder, cfg, fold_id, seed, config="C00", budget=BUDGET, device="cpu", hp=None, resume_path=None,
          stop_after_update=None, encoder_sha256=None, select_bundles=B.SELECT_BUNDLES, heartbeat=None,
          strict=True, borrow=0.0):
    """Train one cell and return its result. `hp`: the configuration's hyperparameters (default: hp_of(config));
    tests pass smaller rollouts. `strict=False, borrow=0.2`: multifront's inputs (equivalence check only)."""
    hp = dict(hp_of(config) if hp is None else hp)
    n_upd = n_updates_of(budget, hp)
    T, NE = hp["rollout_len"], hp["n_envs"]
    hb = heartbeat or (lambda **kw: None)
    if encoder_sha256 is None:
        encoder_sha256 = "weights:" + paths.fingerprint({k: v.detach().cpu().numpy()
                                                         for k, v in encoder.state_dict().items()})
    identity = run_identity(arm, config, fold_id, seed, budget, hp, cfg, select_bundles, encoder_sha256, strict, borrow)
    t0 = time.time()
    actor, critic, opt_a, opt_c, vnorm = build(arm, encoder, seed, device, hp)
    player = rollout_copy(actor, device)
    encoder = copy.deepcopy(encoder).to(ROLLOUT_DEVICE)
    bank = M.HistoryBank(encoder, cells.data.W, ROLLOUT_DEVICE, h_zero=False)
    recent_fn = RecentError.from_actor(player)
    own = OwnHistory(encoder, cells.data.W, recent_fn, ROLLOUT_DEVICE)          # evaluation (select bundles)
    chosen = B.fixed_bundles("select", fold_id, seed, select_bundles, cfg)
    check = lambda: summarise(evaluate(player, chosen, bank, own, cfg, device=ROLLOUT_DEVICE, strict=strict))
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
        vec.own.model = encoder
        trainer._set_rng_state(saved["rng"])
        hb(phase="resumed", update=state["upd"], commands=state["ticks"], budget=budget)
    else:
        hb(phase="untrained_eval", update=0, commands=0, budget=budget)
        state["untrained"] = check()
        state["curve"].append({"update": 0, "ticks": 0, "selectable": False, **point(state["untrained"])})
        source = B.TrainBundles(fold_id, seed, cfg, bank, borrow)
        vec = VecStrict(NE, cfg, source, recent_fn, OwnHistory(encoder, cells.data.W, recent_fn, ROLLOUT_DEVICE),
                        strict)
        torch.manual_seed(ROLLOUT_SEED + seed)       # the critic's size must not change the rollout draws
    while state["upd"] < n_upd:
        upd = state["upd"] + 1
        c = progress(state["ticks"], budget)
        vec.set_cost_factor(c)
        ent = entropy_coefficient(state["ticks"], budget, hp["entropy_coef"])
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
            "mean_reward": float(b["rew"].mean()), **info, "seconds_rollout": t2 - t1, "seconds_update": t3 - t2,
            "own_windows": vec.own.calls, "own_encoder_calls": vec.own.misses})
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
    return {"actor": actor, "critic": critic, "vnorm": vnorm, "bank": bank, "own": own, "identity_sha256": identity,
            "hp": hp, "n_updates": state["upd"], "ticks": state["ticks"], "commands": state["commands"],
            "curve": state["curve"], "diagnostics": state["diagnostics"], "best_update": state["best"]["update"],
            "selected": state["best"]["summary"], "untrained": state["untrained"],
            "selection": {"metric": "per-stream E1, then P1; earliest wins ties", "bundles": len(chosen),
                          "seed": B.SELECT_SEED, "split": "select"},
            "parameter_change": {"last_vs_init_l2": float((last - init).norm()),
                                 "selected_vs_init_l2": float((_flat(actor) - init).norm())},
            "history_augmentation": {"share_declared": vec.source.borrow_share, "bundles": vec.source.started,
                                     "streams": vec.source.streams, "borrowed": vec.source.borrowed},
            "seconds": state["elapsed"] + time.time() - t0}
