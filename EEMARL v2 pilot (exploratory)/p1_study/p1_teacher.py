# -*- coding: utf-8 -*-
"""Goal-answer teacher: pilot 2 of the P1 study (EEMARL v2, exploratory, 2026-12-22). Training of one cell.

Why. On development data the learned honeypots answer the goal commands of DMZ attacks worse than they could
(score of the chosen response 0.76-0.82, best 0.90). A privileged oracle that answers every goal command with the
best response raised P1 for IPPO and MAPPO_CF alike (dev seed 100, select runs: +0.04 to +0.12) and E1 with it. The
information is per honeypot (only the DMZ honeypot sees a DMZ attack), so no teammate and no central critic adds
it. The teacher is therefore given to BOTH learners in the same way; it is not a MAPPO-only method.

What. Training only. At every tick in which an eligible (P1) attack that is not exposed executes a goal command
that counts (it runs in its target zone after any redirect: the rule of p1_model.goal_next and of the simulator),
the honeypot of that zone gets a cross-entropy term toward the response with the highest simulator score for that
command (ties: the lowest action index; several such attacks in one zone: the first in stream order). Weight
TEACHER_WEIGHT per such sample with the same 1/N as the PPO surrogate, so at a goal tick the best response gets the
push of a one-standard-deviation advantage. The actor's inputs do not change: it never sees the goal flag or the
command it answers. Weight 0 is the base arm exactly (test_teacher.py).

The pilot-1 files (p1_train.py, p1_model.py, ...) are used read-only; their bytes enter this pilot's identity
through p1_common.code_identity, and TEACHER_FILES are added.
"""
from __future__ import annotations

from p1_common import A, E, HERE, M, NA, cells, code_identity, paths  # first: sys.path

import copy  # noqa: E402
import pickle  # noqa: E402
import time  # noqa: E402
from collections import deque  # noqa: E402
from dataclasses import dataclass  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn as nn  # noqa: E402
import torch.nn.functional as F  # noqa: E402

import mf_adapter as D  # noqa: E402
import mf_bundles as B  # noqa: E402
import mf_rollout as R  # noqa: E402
import mf_train as MT  # noqa: E402
import p1_model as MD  # noqa: E402
import p1_train as PT  # noqa: E402
from eemarl.fusion.reliability import RecentError  # noqa: E402
from mf_evaluate import evaluate, summarise, value  # noqa: E402

TEACHER_VERSION = "P1 study goal-answer teacher 0.1 (2026-12-22)"
TEACHER_FILES = ("p1_teacher.py", "p1_teacher_cell.py")
TEACHER_WEIGHT = 1.0
TEACHER_RULE = ("goal ticks of eligible attacks that are not exposed (p1_model.goal_next rule); target: argmax of "
                "the simulator score, ties lowest index; one per zone, first in stream order; weight x sum / N")
RESUME_VERSION = 1


_LOADED = None


def _disk_identity():
    return paths.fingerprint({"p1": code_identity(), "files": {n: paths.sha_lf(HERE / n) for n in TEACHER_FILES},
                              "version": TEACHER_VERSION})


def teacher_identity():
    """Bytes of every file that decides a number of this pilot. Refuses to continue if one changed meanwhile."""
    global _LOADED
    now = _disk_identity()
    if _LOADED is None:
        _LOADED = now
    if now != _LOADED:
        raise RuntimeError("teacher-pilot code changed while this process was running. Restart it.")
    return _LOADED


@dataclass(frozen=True)
class TArm:
    name: str
    base: str                                        # an arm of p1_train.ARMS without its own options
    teacher: float                                   # weight of the goal-answer term; 0: the base arm exactly

    def __post_init__(self):
        b = PT.ARMS.get(self.base)
        if b is None or b.goal_head or b.priv_critic or b.lagrange_target is not None:
            raise ValueError(f"{self}: the base must be a plain arm of p1_train")
        if not (np.isfinite(self.teacher) and self.teacher >= 0.0):
            raise ValueError(self)

    @property
    def arm(self):
        return PT.ARMS[self.base]


ARMS = {a.name: a for a in (TArm("MAPPO_CF", "MAPPO_CF", 0.0), TArm("MAPPO_CF_T", "MAPPO_CF", TEACHER_WEIGHT),
                            TArm("IPPO", "IPPO", 0.0), TArm("IPPO_T", "IPPO", TEACHER_WEIGHT))}
PILOT_ARMS = tuple(ARMS)


# ── the teacher's targets ────────────────────────────────────────────────────────────────────────────────
def goal_ticks(env):
    """The goal commands that count in the coming tick, at most one per honeypot: [(agent, stream, best, scores)]."""
    out, seen = [], set()
    for s in env.streams:
        if s.offset > env.T or s.done or not s.spec.p1 or s.burned:
            continue
        nz = s.pending if s.pending >= 0 else int(s.spec.positions[s.t])
        ag = E.ZONE_AGENT.get(nz)
        if ag is None or ag in seen or not (bool(s.spec.goal_cmd[s.t]) and nz == s.spec.target):
            continue
        sc = np.array([env.score(s.spec.commands[s.t], x) for x in range(NA)], np.float64)
        out.append((ag, s, int(np.argmax(sc)), sc))
        seen.add(ag)
    return out


def teacher_targets(env) -> np.ndarray:
    """Per agent: the best response to the goal command its zone executes in the coming tick, or -1."""
    t = np.full(A, -1, np.int64)
    for ag, _, best, _ in goal_ticks(env):
        t[ag] = best
    return t


class TeachVec(MD.P1Vec):
    """P1Vec that records the teacher targets of every real tick just before it is played. Recording draws no random
    number and changes no state, so the rollouts are those of P1Vec; the counterfactual branches play on the shadow
    adapter and are not recorded."""

    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)
        self.targets = []

    def step(self, act):
        self.targets.append(np.stack([teacher_targets(e.env) for e in self.envs]))
        return super().step(act)

    def take_targets(self, T):
        if len(self.targets) != T:
            raise RuntimeError(f"{len(self.targets)} recorded ticks, expected {T}")
        out, self.targets = np.stack(self.targets), []
        return out


# ── the update ───────────────────────────────────────────────────────────────────────────────────────────
def ppo_update(actor, critic, opt_a, opt_c, vnorm, b, adv, ret, old_values, hp, entropy_coef, device, targets, weight):
    """multifront/mf_train.ppo_update plus the goal-answer term weight * sum over goal ticks of -log pi(best) / n
    (n: the samples of the minibatch, the surrogate's mean). weight 0: the same computation. Every arm also reports
    teacher_ce, the mean -log pi(best) over the goal ticks of the first minibatch before its step (information)."""
    T, NE, A_ = adv.shape
    N = T * NE * A_
    actor.train()
    critic.train()
    x = R.update_inputs(b, slice(0, T), device)
    t = lambda v: torch.as_tensor(v, device=device)
    heard, act, logp = t(b["heard"].reshape(N, -1)), t(b["act"].reshape(N)), t(b["logp"].reshape(N))
    C, Rt = t(b["critic"][:T].reshape(N, -1)), t(ret.reshape(N))
    tgt = t(np.asarray(targets, np.int64).reshape(N))
    MT.trainer.update_value_scale(critic, opt_c, vnorm, Rt)
    v_old = t(np.asarray(vnorm.normalize(old_values.reshape(N)), np.float32))
    target = t(np.asarray(vnorm.normalize(Rt.cpu().numpy()), np.float32))
    ad = t(adv.reshape(N))
    ad = (ad - ad.mean()) / (ad.std() + 1e-8)
    out = dict.fromkeys(("loss_pi", "loss_v", "entropy", "approx_kl", "clip_frac", "grad_actor", "grad_critic"), 0.0)
    loss_teacher, teacher_ce, first, n = 0.0, None, True, 0
    for _ in range(hp["ppo_epochs"]):
        for ix in MT.trainer.minibatches(torch.randperm(N, device=device), hp["n_minibatch"]):
            whole = len(ix) == N                     # one minibatch: the order of the rows does not matter
            g = (lambda v: v) if whole else (lambda v: v[ix])
            lp_all = torch.log_softmax(actor(*[g(v) for v in x], heard=g(heard)), -1)
            new = lp_all.gather(-1, g(act).unsqueeze(-1)).squeeze(-1)
            ent = -(lp_all.exp() * lp_all).sum(-1)
            lpi = M.clipped_policy_loss(new, g(logp), g(ad), ent, hp["clip"], entropy_coef)
            tg = g(tgt)
            on = tg >= 0
            if first:
                first = False
                with torch.no_grad():
                    if bool(on.any()):
                        teacher_ce = float(-lp_all[on].gather(-1, tg[on].unsqueeze(-1)).mean())
            loss = lpi
            if weight > 0:
                ce = -lp_all.gather(-1, tg.clamp(min=0).unsqueeze(-1)).squeeze(-1) * on.to(lp_all.dtype)
                lt = weight * ce.sum() / len(tg)
                loss = lpi + lt
                loss_teacher += float(lt.detach())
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
                for k, val in (("loss_pi", lpi), ("loss_v", loss_v), ("entropy", ent.mean()), ("approx_kl", -d.mean()),
                               ("clip_frac", ((d.exp() - 1).abs() > hp["clip"]).float().mean()), ("grad_actor", ga),
                               ("grad_critic", gc)):
                    out[k] += val.detach()
            n += 1
    out = {k: float(v) / n for k, v in out.items()}
    if not all(np.isfinite(v) for v in out.values()):
        raise FloatingPointError("non-finite loss or gradient norm")
    out.update(loss_teacher=loss_teacher / n, teacher_ce=teacher_ce)
    return out


# ── one cell ─────────────────────────────────────────────────────────────────────────────────────────────
def run_identity(arm, fold_id, seed, budget, hp, cfg, select_bundles, encoder_sha256):
    base = PT.run_identity(arm.arm, fold_id, seed, budget, hp, cfg, select_bundles, encoder_sha256, None)
    return paths.fingerprint({"base": base, "teacher": {"name": arm.name, "weight": float(arm.teacher),
                                                        "rule": TEACHER_RULE}, "code": teacher_identity()})


def teacher_stats(targets, act):
    on = targets >= 0
    n = int(on.sum())
    return {"teacher_ticks": n, "teacher_agree": float((act[on] == targets[on]).mean()) if n else None}


def train(arm, encoder, cfg, fold_id, seed, budget=PT.BUDGET, device="cpu", hp=None, resume_path=None,
          stop_after_update=None, encoder_sha256=None, select_bundles=B.SELECT_BUNDLES, heartbeat=None):
    """p1_train.train for a TArm, step by step, plus the teacher targets of every rollout tick and the goal-answer
    term in the update. Returns the same result (the chosen checkpoint loaded in result["actor"])."""
    base_arm = arm.arm
    hp, common = dict(PT.HP if hp is None else hp), budget
    budget = common * base_arm.budget_factor
    n_upd = MT.n_updates_of(budget, hp)
    T, NE = hp["rollout_len"], hp["n_envs"]
    hb = heartbeat or (lambda **kw: None)
    if encoder_sha256 is None:
        encoder_sha256 = "weights:" + paths.fingerprint({k: v.detach().cpu().numpy()
                                                         for k, v in encoder.state_dict().items()})
    identity = run_identity(arm, fold_id, seed, common, hp, cfg, select_bundles, encoder_sha256)
    t0 = time.time()
    actor, critic, opt_a, opt_c, vnorm = PT.build(base_arm, encoder, seed, device, hp)
    player = MT.rollout_copy(actor, device)
    encoder = copy.deepcopy(encoder).to(PT.ROLLOUT_DEVICE)
    bank = M.HistoryBank(encoder, cells.data.W, PT.ROLLOUT_DEVICE, h_zero=False)
    chosen = B.fixed_bundles("select", fold_id, seed, select_bundles, cfg)
    check = lambda: summarise(evaluate(player, chosen, bank, cfg, device=PT.ROLLOUT_DEVICE))
    point = lambda s: {f"val_{k}": value(s, k) for k in s}
    evals = set(MT.eval_updates(n_upd, hp["n_evals"]))
    cdim = MD.critic_dim(base_arm.centralised, base_arm.priv_critic)
    init = MT._flat(actor)
    state = {"upd": 0, "ticks": 0, "commands": 0, "curve": [], "diagnostics": [], "recent": deque(maxlen=600),
             "checks": [], "elapsed": 0.0, "untrained": None, "lam": float(PT.LAMBDA_START)}
    if resume_path is not None and Path(resume_path).exists():
        with open(resume_path, "rb") as fh:
            saved = pickle.load(fh)
        if saved.get("version") != RESUME_VERSION or saved.get("identity") != identity:
            raise RuntimeError(f"{resume_path}: resume state belongs to another cell or configuration")
        for m, k in ((actor, "actor"), (critic, "critic"), (opt_a, "opt_a"), (opt_c, "opt_c")):
            m.load_state_dict(saved[k])
        MT.sync(player, actor)
        vnorm, vec, state = saved["vnorm"], saved["vec"], saved["state"]
        vec.source.bank = bank
        MT.trainer._set_rng_state(saved["rng"])
        hb(phase="resumed", update=state["upd"], commands=state["ticks"], budget=budget)
    else:
        hb(phase="untrained_eval", update=0, commands=0, budget=budget)
        state["untrained"] = check()
        state["curve"].append({"update": 0, "ticks": 0, "selectable": False, **point(state["untrained"])})
        source = B.TrainBundles(fold_id, seed, cfg, bank, MT.trainer.BORROWED_SHARE)
        vec = TeachVec(NE, cfg, source, RecentError.from_actor(player), adapter=D.FrontAdapter)
        torch.manual_seed(PT.ROLLOUT_SEED + seed)    # as p1_train: the critic's size must not change the draws
    while state["upd"] < n_upd:
        upd = state["upd"] + 1
        c = MT.progress(state["ticks"], budget)
        vec.set_cost_factor(c)
        vec.set_penalty(state["lam"])
        ent = MT.entropy_coefficient(state["ticks"], budget, hp["entropy_coef"])
        t1 = time.time()
        critic.eval()
        b, cf, finished, gate = PT.collect(player, vec, T, base_arm.centralised, base_arm.credit == "cf",
                                           PT.ROLLOUT_DEVICE, cdim)
        targets = vec.take_targets(T)
        t2 = time.time()
        adv, ret, old, info = R.advantages(base_arm.credit, b, cf, critic, vnorm, hp, device)
        ev = float(1.0 - np.var(ret - old) / max(np.var(ret), 1e-12))
        d = ppo_update(actor, critic, opt_a, opt_c, vnorm, b, adv, ret, old, hp, ent, device, targets, arm.teacher)
        MT.sync(player, actor)
        t3 = time.time()
        rate, used = PT.goal_rate(finished), state["lam"]
        state["lam"] = PT.next_penalty(used, rate, base_arm.lagrange_target)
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
            "high_requests": int(np.isin(b["act"], list(D.S.HIGH)).sum()), "train_bundles": len(finished),
            "train_E1": float(np.mean(state["recent"])) if state["recent"] else None,
            "mean_reward": float(b["rew"].mean()), **info, "seconds_rollout": t2 - t1, "seconds_update": t3 - t2,
            "goal_penalty": used, "train_goal_rate": rate, "teacher_weight": float(arm.teacher),
            **teacher_stats(targets, b["act"])})
        hb(phase="train", update=upd, commands=state["ticks"], budget=budget)
        if upd in evals:
            hb(phase="eval", update=upd, commands=state["ticks"], budget=budget)
            s = check()
            state["curve"].append({"update": upd, "ticks": state["ticks"], "selectable": True, **point(s)})
            state["checks"].append({"update": upd, "summary": s, "actor": copy.deepcopy(actor.state_dict())})
            if resume_path is not None:
                MT.save_resume(resume_path, {
                    "version": RESUME_VERSION, "identity": identity, "actor": actor.state_dict(),
                    "critic": critic.state_dict(), "opt_a": opt_a.state_dict(), "opt_c": opt_c.state_dict(),
                    "vnorm": vnorm, "vec": vec, "rng": MT.trainer._rng_state(device),
                    "state": dict(state, elapsed=state["elapsed"] + time.time() - t0)})
            if stop_after_update is not None and upd >= stop_after_update:
                raise PT.Interrupted(f"stopped after update {upd} (test)")
    last = MT._flat(actor)
    best = PT.choose(state["checks"])
    actor.load_state_dict(best["actor"])
    return {"actor": actor, "critic": critic, "vnorm": vnorm, "bank": bank, "identity_sha256": identity, "hp": hp,
            "n_updates": state["upd"], "ticks": state["ticks"], "commands": state["commands"],
            "curve": state["curve"], "diagnostics": state["diagnostics"], "best_update": best["update"],
            "selected": best["summary"], "untrained": state["untrained"],
            "selection": {"rule": PT.CHECKPOINT_RULE, "bundles": len(chosen), "seed": B.SELECT_SEED, "split": "select"},
            "parameter_change": {"last_vs_init_l2": float((last - init).norm()),
                                 "selected_vs_init_l2": float((MT._flat(actor) - init).norm())},
            "history_augmentation": {"share_declared": vec.source.borrow_share, "bundles": vec.source.started,
                                     "streams": vec.source.streams, "borrowed": vec.source.borrowed},
            "final_penalty": state["lam"], "probe_sha256": None, "teacher": {"weight": float(arm.teacher),
                                                                             "rule": TEACHER_RULE},
            "seconds": state["elapsed"] + time.time() - t0}
