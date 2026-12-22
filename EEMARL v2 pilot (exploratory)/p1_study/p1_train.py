# -*- coding: utf-8 -*-
"""PPO training of one P1-study cell. The multi-front trainer (multifront/mf_train.py) line by line, with:

  - Arm options: goal_head (step 2, GoalActor), priv_critic (step 3, PrivAdapter critic input) and
    lagrange_target (step 4: the goal-loss penalty L starts at 5 and after every update
    L <- min(50, max(0, L + 2 * (g - c))), g = goal rate of the eligible attacks finished in that rollout);
  - the checkpoint rule of this study (PROTOCOL.json): of the 10 checks, those with select E1 >= 95% of the best;
    among them the highest select P1; earliest wins ties.
With every option off, the training (rollouts, updates, checks, final critic) equals multifront's exactly
(test_p1.py); only the chosen checkpoint can differ, by the checkpoint rule.
"""
from __future__ import annotations

from p1_common import A, AD, H_DIM, M, N_SLOTS, WORLD, cells, code_identity, paths, trainer  # first: sys.path

import copy  # noqa: E402
import pickle  # noqa: E402
import random  # noqa: E402
import time  # noqa: E402
from collections import deque  # noqa: E402
from dataclasses import asdict, dataclass  # noqa: E402
from pathlib import Path  # noqa: E402
from typing import Optional  # noqa: E402

import numpy as np  # noqa: E402
import torch  # noqa: E402

import goal_probe as GP  # noqa: E402
import mf_adapter as D  # noqa: E402
import mf_bundles as B  # noqa: E402
import mf_folds as MF  # noqa: E402
import mf_rollout as R  # noqa: E402
import mf_train as MT  # noqa: E402
import p1_model as MD  # noqa: E402
from eemarl.fusion.reliability import RecentError  # noqa: E402
from mf_actor import ANN_DIM, AnnounceActor, counterfactuals, decide  # noqa: E402
from mf_common import GOAL_LOSS_PENALTY, MAX_OFFSET  # noqa: E402
from mf_evaluate import evaluate, summarise, value  # noqa: E402

HP, BUDGET = MT.HP, MT.BUDGET
ROLLOUT_DEVICE, ROLLOUT_SEED, Interrupted = MT.ROLLOUT_DEVICE, MT.ROLLOUT_SEED, MT.Interrupted
LAMBDA_START, LAMBDA_ETA, LAMBDA_MAX = GOAL_LOSS_PENALTY, 2.0, 50.0
E1_SLACK = 0.05
RESUME_VERSION = 1
CHECKPOINT_RULE = "checks with select E1 >= 95% of the best; highest select P1; earliest wins ties"


@dataclass(frozen=True)
class Arm:
    name: str
    critic: str                                      # "central" (MAPPO) or "local" (IPPO)
    credit: str                                      # "gae", "td" or "cf"
    goal_head: bool = False
    priv_critic: bool = False
    lagrange_target: Optional[float] = None
    listens: bool = True
    budget_factor: int = 1

    def __post_init__(self):
        if self.critic not in ("central", "local") or self.credit not in R.CREDITS:
            raise ValueError(self)
        if self.lagrange_target is not None and not 0.0 < self.lagrange_target < 1.0:
            raise ValueError(self)

    @property
    def centralised(self):
        return self.critic == "central"


def _arms():
    out = {"IPPO": Arm("IPPO", "local", "gae")}
    for crit, pre in (("central", "MAPPO_CF"), ("local", "IPPO_CF")):
        out[pre] = Arm(pre, crit, "cf")
        out[pre + "_G"] = Arm(pre + "_G", crit, "cf", goal_head=True)
        out[pre + "_P"] = Arm(pre + "_P", crit, "cf", priv_critic=True)
        out[pre + "_GP"] = Arm(pre + "_GP", crit, "cf", goal_head=True, priv_critic=True)
        for c in (65, 60, 55):
            out[f"{pre}_L{c}"] = Arm(f"{pre}_L{c}", crit, "cf", lagrange_target=c / 100.0)
    return out


ARMS = _arms()
PILOT_ARMS = ("MAPPO_CF", "MAPPO_CF_G", "MAPPO_CF_P", "MAPPO_CF_GP", "MAPPO_CF_L65", "MAPPO_CF_L60", "MAPPO_CF_L55")


def run_identity(arm, fold_id, seed, budget, hp, cfg, select_bundles, encoder_sha256, probe_sha):
    runs = MF.all_runs()
    p = MF.parts(MF.fold_index(fold_id))
    return paths.fingerprint({
        "arm": asdict(arm), "encoder": MT.ENCODER, "fold": fold_id, "seed": int(seed),
        "budget_ticks": int(budget) * arm.budget_factor, "hp": dict(hp), "env_config": cfg.to_dict(),
        "world": WORLD.to_dict(),
        "train_runs": paths.fingerprint([runs[r] for ids in p["train"].values() for r in ids]),
        "select_runs": paths.fingerprint([runs[r] for ids in p["select"].values() for r in ids]),
        "bundles": {"train_seed": B.TRAIN_BUNDLE_SEED, "borrow_seed": B.BORROW_SEED, "select_seed": B.SELECT_SEED,
                    "borrow_share": trainer.BORROWED_SHARE, "select_bundles": int(select_bundles),
                    "max_offset": MAX_OFFSET, "keep": B.KEEP},
        "schedule": {"ramp": MT.RAMP, "entropy_start": MT.ENTROPY_START, "goal_loss_penalty": GOAL_LOSS_PENALTY,
                     "lagrange": [LAMBDA_START, LAMBDA_ETA, LAMBDA_MAX]},
        "checkpoint_rule": CHECKPOINT_RULE, "e1_slack": E1_SLACK, "window": int(cells.data.W),
        "encoder_checkpoint_sha256": encoder_sha256, "probe_sha256": probe_sha, "code": code_identity()})


def build(arm, encoder, seed, device, hp, probe=None):
    """Networks and optimisers. The actor's and critic's initial weights depend on the seed only, never on the arm
    options (the goal head draws from its own generator; a larger critic input changes only the critic)."""
    torch.manual_seed(seed)
    np.random.seed(seed % (2 ** 32))
    random.seed(seed)
    if arm.goal_head:
        if probe is None:
            raise RuntimeError(f"{arm.name} needs the goal probe of its encoder")
        actor = MD.GoalActor(arm.listens)
        actor.set_probe(*GP.as_tensors(probe))
        actor = actor.to(device)
    else:
        actor = AnnounceActor(True, arm.listens).to(device)
    actor.configure_reliability(encoder)
    critic = M.Critic(MD.critic_dim(arm.centralised, arm.priv_critic)).to(device)
    opt = lambda m: torch.optim.Adam(m.parameters(), lr=hp["lr"], eps=1e-5)
    return actor, critic, opt(actor), opt(critic), M.ValueNorm()


@torch.no_grad()
def collect(actor, vec, T, centralised, need_cf, device, cdim):
    """multifront/mf_rollout.collect with the critic width as a parameter (the privileged critic is wider)."""
    NE = len(vec.envs)
    b = {"local": np.zeros((T, NE, A, AD.LOCAL2_DIM), np.float32), "h": np.zeros((T, NE, N_SLOTS, H_DIM), np.float32),
         "mask": np.zeros((T, NE, N_SLOTS), np.float32), "sighted": np.zeros((T, NE, A, N_SLOTS), np.float32),
         "recent": np.ones((T, NE, N_SLOTS), np.float32), "heard": np.zeros((T, NE, A, ANN_DIM), np.float32),
         "critic": np.zeros((T + 1, NE * A, cdim), np.float32),
         "act": np.zeros((T, NE, A), np.int64), "exe": np.zeros((T, NE, A), np.int64),
         "logp": np.zeros((T, NE, A), np.float32), "rew": np.zeros((T, NE), np.float32),
         "done": np.zeros((T, NE), np.float32), "ncmd": np.zeros((T, NE), np.int64)}
    cf = {"at": [], "joint": [], "reward": [], "row": [], "row_at": []}
    finished, gate_sum = [], 0.0
    actor.eval()
    for t in range(T):
        for k, e in enumerate(vec.envs):
            b["local"][t, k], b["h"][t, k], b["mask"][t, k] = e.local, e.h, e.mask
            b["sighted"][t, k], b["recent"][t, k] = e.sighted, e.recent
        b["critic"][t] = vec.critic_input(centralised)
        L, H, Mk, Sg, Rc = R.update_inputs(b, slice(t, t + 1), device)
        base, f, gate = actor.encode(L, H, Mk, Sg, Rc)
        gate_sum += float(gate.mean())
        base, f = base.reshape(NE, A, -1), f.reshape(NE, A, -1)
        order = torch.as_tensor(vec.orders(), device=device)
        u = torch.rand(NE, A, device=device)
        act, logits, heard = decide(actor, base, f, order, u)
        b["logp"][t] = torch.log_softmax(logits, -1).gather(-1, act.unsqueeze(-1)).squeeze(-1).cpu().numpy()
        b["heard"][t] = heard.cpu().numpy() if actor.listens else 0.0
        a_np = b["act"][t] = act.cpu().numpy()
        pending = []
        if need_cf:
            e_, i_, joint = counterfactuals(actor, base, f, order, u, act, heard)
            joint = joint.cpu().numpy().tolist()
            pending = list(zip(vec.branches(a_np.tolist(), e_.cpu().numpy().tolist(), i_.cpu().numpy().tolist(), joint,
                                            centralised), joint))
        r, d, nc, ex, states, rows = vec.step(a_np)
        b["rew"][t], b["done"][t], b["ncmd"][t], b["exe"][t] = r, d, nc, ex
        finished += rows
        for (e, i, r_cf, cost_diff, state_cf, done_cf, row), alt in pending:
            cf["at"].append((t, e, i))
            cf["joint"].append(alt)
            if r_cf is None:
                cf["reward"].append(cost_diff)
                continue
            cf["reward"].append(float(r[e]) - r_cf)
            if state_cf != states[e]:
                cf["row_at"].append((len(cf["at"]) - 1, not done_cf))
                cf["row"].append(row)
    b["critic"][T] = vec.critic_input(centralised)
    return b, cf, finished, gate_sum / T


def goal_rate(rows):
    """Share of the eligible attacks of finished bundles that reached their goal (None without any)."""
    el = [s for r in rows for s in r["streams"] if s["p1"] > 0]
    return None if not el else float(1.0 - np.mean([s["protected"] for s in el]))


def next_penalty(lam, rate, target):
    if target is None or rate is None:
        return lam
    return float(min(LAMBDA_MAX, max(0.0, lam + LAMBDA_ETA * (rate - target))))


def _pick(items, e1, p1):
    if not items:
        raise ValueError("no checks")
    best = max(e1(c) for c in items)
    ok = [c for c in items if e1(c) >= (1.0 - E1_SLACK) * best]
    score = lambda c: p1(c) if p1(c) is not None else -np.inf
    return max(ok, key=lambda c: (score(c), -c["update"]))


def choose(checks):
    """The study's checkpoint rule. checks: [{"update", "summary", ...}] in update order."""
    return _pick(checks, lambda c: value(c["summary"], "E1"), lambda c: value(c["summary"], "P1"))


def choose_from_curve(curve):
    """The same rule on a saved curve (the selectable points)."""
    return _pick([c for c in curve if c["selectable"]], lambda c: c["val_E1"], lambda c: c["val_P1"])


def train(arm, encoder, cfg, fold_id, seed, budget=BUDGET, device="cpu", hp=None, resume_path=None,
          stop_after_update=None, encoder_sha256=None, select_bundles=B.SELECT_BUNDLES, heartbeat=None, probe=None):
    """Train one cell and return its result (the chosen checkpoint loaded in result["actor"])."""
    hp, common = dict(HP if hp is None else hp), budget
    budget = common * arm.budget_factor
    n_upd = MT.n_updates_of(budget, hp)
    T, NE = hp["rollout_len"], hp["n_envs"]
    hb = heartbeat or (lambda **kw: None)
    if encoder_sha256 is None:
        encoder_sha256 = "weights:" + paths.fingerprint({k: v.detach().cpu().numpy()
                                                         for k, v in encoder.state_dict().items()})
    probe_sha = GP.sha(probe) if arm.goal_head else None
    identity = run_identity(arm, fold_id, seed, common, hp, cfg, select_bundles, encoder_sha256, probe_sha)
    t0 = time.time()
    actor, critic, opt_a, opt_c, vnorm = build(arm, encoder, seed, device, hp, probe)
    player = MT.rollout_copy(actor, device)
    encoder = copy.deepcopy(encoder).to(ROLLOUT_DEVICE)
    bank = M.HistoryBank(encoder, cells.data.W, ROLLOUT_DEVICE, h_zero=False)
    chosen = B.fixed_bundles("select", fold_id, seed, select_bundles, cfg)
    check = lambda: summarise(evaluate(player, chosen, bank, cfg, device=ROLLOUT_DEVICE))
    point = lambda s: {f"val_{k}": value(s, k) for k in s}
    evals = set(MT.eval_updates(n_upd, hp["n_evals"]))
    cdim = MD.critic_dim(arm.centralised, arm.priv_critic)
    adapter = MD.PrivAdapter if arm.priv_critic else D.FrontAdapter
    init = MT._flat(actor)
    state = {"upd": 0, "ticks": 0, "commands": 0, "curve": [], "diagnostics": [], "recent": deque(maxlen=600),
             "checks": [], "elapsed": 0.0, "untrained": None, "lam": float(LAMBDA_START)}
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
        trainer._set_rng_state(saved["rng"])
        hb(phase="resumed", update=state["upd"], commands=state["ticks"], budget=budget)
    else:
        hb(phase="untrained_eval", update=0, commands=0, budget=budget)
        state["untrained"] = check()
        state["curve"].append({"update": 0, "ticks": 0, "selectable": False, **point(state["untrained"])})
        source = B.TrainBundles(fold_id, seed, cfg, bank, trainer.BORROWED_SHARE)
        vec = MD.P1Vec(NE, cfg, source, RecentError.from_actor(player), adapter=adapter)
        torch.manual_seed(ROLLOUT_SEED + seed)       # the critic's size must not change the rollout draws
    while state["upd"] < n_upd:
        upd = state["upd"] + 1
        c = MT.progress(state["ticks"], budget)
        vec.set_cost_factor(c)
        vec.set_penalty(state["lam"])
        ent = MT.entropy_coefficient(state["ticks"], budget, hp["entropy_coef"])
        t1 = time.time()
        critic.eval()
        b, cf, finished, gate = collect(player, vec, T, arm.centralised, arm.credit == "cf", ROLLOUT_DEVICE, cdim)
        t2 = time.time()
        adv, ret, old, info = R.advantages(arm.credit, b, cf, critic, vnorm, hp, device)
        ev = float(1.0 - np.var(ret - old) / max(np.var(ret), 1e-12))
        d = MT.ppo_update(actor, critic, opt_a, opt_c, vnorm, b, adv, ret, old, hp, ent, device)
        MT.sync(player, actor)
        t3 = time.time()
        rate, used = goal_rate(finished), state["lam"]
        state["lam"] = next_penalty(used, rate, arm.lagrange_target)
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
            "goal_penalty": used, "train_goal_rate": rate})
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
                    "vnorm": vnorm, "vec": vec, "rng": trainer._rng_state(device),
                    "state": dict(state, elapsed=state["elapsed"] + time.time() - t0)})
            if stop_after_update is not None and upd >= stop_after_update:
                raise Interrupted(f"stopped after update {upd} (test)")
    last = MT._flat(actor)
    best = choose(state["checks"])
    actor.load_state_dict(best["actor"])
    return {"actor": actor, "critic": critic, "vnorm": vnorm, "bank": bank, "identity_sha256": identity, "hp": hp,
            "n_updates": state["upd"], "ticks": state["ticks"], "commands": state["commands"],
            "curve": state["curve"], "diagnostics": state["diagnostics"], "best_update": best["update"],
            "selected": best["summary"], "untrained": state["untrained"],
            "selection": {"rule": CHECKPOINT_RULE, "bundles": len(chosen), "seed": B.SELECT_SEED, "split": "select"},
            "parameter_change": {"last_vs_init_l2": float((last - init).norm()),
                                 "selected_vs_init_l2": float((MT._flat(actor) - init).norm())},
            "history_augmentation": {"share_declared": vec.source.borrow_share, "bundles": vec.source.started,
                                     "streams": vec.source.streams, "borrowed": vec.source.borrowed},
            "final_penalty": state["lam"], "probe_sha256": probe_sha,
            "seconds": state["elapsed"] + time.time() - t0}
