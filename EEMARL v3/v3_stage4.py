# -*- coding: utf-8 -*-
"""EEMARL v3, Stage 4: multi-agent PPO from the behaviour-cloned joint rule (PLAN.md sections 5, 6.6-6.8 and 7).

Question (development pilot). Starting from Stage 3's BC policy (the joint rule on encoder v3's predictions, team
inputs), does PPO add E1, P1 or depth without giving back cost, and does MAPPO with counterfactual credit add more than
strict IPPO with the same inputs, budget, warm start and values? CAM-LDS only, development folds MF1 and MF4, learner
seeds 10-19, development data only (select runs; no evaluation run is read). Not a confirmation, not tuned.

Version 0.5 (2026-12-29; the study owner's decision (খ) after the 0.4 pilot, PLAN 5.9). One last lever, with a stop
rule: a new arm mappo_cf_priv = mappo_cf whose central critic also reads a privileged block (privileged_block: for
every attack, the command about to execute — its techniques, the zone it executes in, goal command or not —, the
attack's target zone, and the remaining commands — how many, how many goal commands, their techniques). The actor's inputs, the credit rule, the
reward and everything else are mappo_cf's; the pre-drawn uniforms are never shown. Training only, as every critic.
Budget, KL anchor, checkpoints and selection are 0.3's (340 updates, KL_DECAY 0.125: 0 from update 44), so that 0.5's
mappo_cf_priv - 0.3's mappo_cf (same starts, seeds, rollout draws and bundles) changes only the critic's inputs. Only
mappo_cf_priv runs (PILOT_ARMS, 10 cells). 0.4's results stay in results/stage4_v04_pc2; 0.5 writes to
results/stage4_v05 (or --out).

Version 0.4 (2026-12-28; the study owner's decision after the 0.3 pilot, PLAN 5.8). One change from 0.3, the same for
every arm: budget x3 (1020 updates, 4,177,920 joint ticks). The 0.3 credit arms' selection E1 was still rising at the
last checkpoint, and the learning rate falls linearly to 0, so the last updates hardly learn. The early phase is
unchanged: the KL anchor is released after the same 174,080 ticks (KL_DECAY 1/24: 0 from update 44) and the critic
warms up for the same 10 updates. There are still 10 checkpoints (n_evals), now every 102 updates. Everything else is
0.3's: the starts (Stage 3b's clone of comparator (a)), the configurations, c* = the start's cost, the selection rule,
folds, seeds and bundles. 0.3's results stay in results/stage4_v03_pc2; 0.4 writes to results/stage4_v04 (or --out).

Version 0.3 (2026-12-28; the study owner's decision after the 0.2 pilot, PLAN 5.7). Four changes from 0.2, the same
for every arm:
  1. warm start = Stage 3b's BC clone of comparator (a), `joint:predicted_burn` with standing low_network decoys in DMZ,
     LAN and User (v3_stage3b.A_NAME; PLAN 6.7 "BC from the strongest deployable rule"). The actor's inputs are Stage
     3's team features on that rule's wants; its rule branch also reads the own zone (v3_stage3b.RULE_IDX_B).
  2. each arm's tuned hyperparameters from the frozen tuning study (PLAN 6.8): C10 for the credit arms (tuned for
     MAPPO_CF_silent and IPPO_CF_strict), C00 for strict IPPO (its tuned choice; = v.1's values).
  3. cost target c* = the start's cost per engaged command on the cell's selection bundles (0.65 would make the
     Lagrangian remove the standing decoys at once); the selection cap is the same value.
  4. budget x2 (340 updates; the 0.2 curves were still rising), with the KL anchor released after the same 174,080
     ticks as in 0.2 (KL_DECAY 0.125 of the doubled budget).
0.2's results stay in results/stage4_v02 and results/stage4_pc2_v02; 0.3 writes to results/stage4_v03 (or --out).

Version 0.2 (2026-12-27): one change from 0.1. The 0.1 pilot (PC 2, 60 cells, development data; PLAN 5.5) learned
only after the KL anchor reached 0 (update 86 of 170), and its best arm (ippo_cf, scale 0.125) was still rising at the
last two evaluations. 0.2 releases the anchor at a quarter of the budget (KL_DECAY 0.5 -> 0.25: coefficient 0 from
update 44), with the same budget for every arm, and runs only the scale 0.125 (PILOT_SCALES; 0.125 was better than
0.25 for both credit arms in 0.1). Everything else is 0.1's. 0.1's results stay in results/stage4 (PC 1, partial) and
results/stage4_pc2 (PC 2); 0.2 writes to results/stage4_v02 (or results/stage4_<tag> through v3_stage4_rebuild.py).

Inputs. Team scope (the study owner's decision of 2026-12-27): every honeypot sees the deception console of Stage 3
(v3_stage3.Features, scope "team": every zone's want, the shared attack log, the shared decoy log). Announce-then-act
is not used here (it becomes an ablation). The actor is Stage 3's BCActor: logits = rule(x[RULE_IDX]) + extra(x).

Arms (all on the same inputs, warm start, reward, cost Lagrangian, budget and values)
  mappo_cf   central critic (the simulator's global state + the honeypot's own features; training only),
             counterfactual credit for the team terms, the honeypot's own cost as a direct local term    EEMARL v3
  ippo       strict IPPO: local critic (the honeypot's own actor features), GAE of the team reward    comparator (b)
  ippo_cf    local critic with mappo_cf's credit: separates the critic from the credit rule (attribution arm)
  mappo_cf_priv  (0.5) mappo_cf with the privileged block in its central critic (training only)
A pass that comes from the credit rule alone (ippo_cf = mappo_cf > ippo) is a result about the credit rule, not about
MAPPO over IPPO.

Reward. The simulator's tick reward is team terms (engagement, depth bonus, exposure, chains) minus the cost of every
executed response; the multifront training reward also subtracts GOAL_LOSS_PENALTY once per eligible attack reaching
its goal. Cost Lagrangian (PLAN 6.6) on the constraint cost <= C_TARGET x engaged commands:
      team_lam = reward + cost + lam * C_TARGET * engaged          (no cost in it)
      reward_lam = team_lam - (1 + lam) * cost                      (lam = 0: the multifront training reward)
lam starts at 0 and follows lam <- clip(lam + LAMBDA_LR * (cost / engaged in the rollout - C_TARGET), 0, LAMBDA_MAX)
after every update. No cost ramp. Training only: no metric uses the reward.

Credit of honeypot i in tick t
  gae  multifront's GAE of reward_lam (the same team reward for all four honeypots), lambda 0.95
  cf   (team_lam - team_lam of the branch in which i answers ordinary)
       + gamma (V_i(s') - V_i(s'_cf))              only if the two branches leave the attacks in different states
       - (1 + lam) * cost of i's executed response   (its own cost, a direct local term)
       The branch is the same tick replayed by the simulator with the other honeypots' proposals unchanged (no
       messages: silent actors); it is exactly 0 when i answered ordinary. The value of the branch needs the
       honeypot's features in it: the Features state is forked (fork) and advanced with the branch's own record.
The critic's regression targets are the GAE returns of reward_lam in every arm (multifront).

Warm start (PLAN 6.7). The actor starts as Stage 3's bc_team_joint actor of the same fold and seed (results/stage3,
PC 1; weights checked against its SHA-256). Its logits are nearly deterministic (development MF4 s10: logit margin
median 29, 1% quantile 11.7; max probability 1.0000), so PPO would never sample another response. The rule branch's
last layer is therefore multiplied by a warm-start scale (a power of two: logits exactly x scale, greedy actions and
ties unchanged). The 0.1 pilot ran two scales for every arm (WARM_SCALES): 0.25 (mean max probability 0.986; in a local
40-update check on MF4 s10, 1.4% of rollout decisions differed from the rule and the greedy policy hardly moved) and
0.125 (12% at the start; in a 10-update check the policy sharpened again, entropy 0.48 -> 0.21). Choosing between
them was the 0.1 pilot's question; 0.2 runs 0.125 only. A KL anchor to the start policy, KL(start || policy), has coefficient KL_START
falling linearly to 0 at KL_DECAY of the budget. The critic is trained alone for CRITIC_WARMUP updates first (the actor
is frozen while a new critic would give noise advantages). Learning rates fall linearly to 0. Entropy coefficient
constant (v.1's end value; the frozen 0.05 start would flatten the BC policy).

Selection (PLAN 6.7). Candidates: the start (update 0) and n_evals checkpoints, each greedy on the fold's 120
selection bundles (select runs, uniforms of the cell seed: multifront's checkpoint bundles). Admissible: P1 >= P1 of the
start - P1_GUARD and cost per engaged <= max(C_TARGET, the start's). Chosen: the highest E1 among admissible ones, then
P1; the earliest wins ties. The start is always admissible, so the chosen policy is never below the start on the
selection bundles' guards. Scoring: the chosen actor and the start, greedy, on the learners' own score bundles (select
runs, uniforms of seed + 5000, 240 bundles). The start's score must equal its Stage 3 result (regression).

Encoder state trees. The four honeypots of 64 parallel bundles share one encoder v3 predictor (v3_encoder.Predictor;
its states are a cache: results do not depend on it). Live.begin empties the tree when it is full, which would break
the other bundles mid-episode; here the tree is compacted before any bundle starts (compact: only the states the live
bundles hold are kept, renumbered) and evaluation uses a second predictor with the same weights.

Pilot design (0.2-0.4): 3 arms x 1 warm-start scale (PILOT_SCALES) x 2 development folds x 5 seeds (PILOT_SEEDS)
= 30 cells (0.1: 2 scales, 60 cells). 0.5: mappo_cf_priv only (PILOT_ARMS) = 10 cells.

  python v3_stage4.py --workers 12 --repro [--out DIR --start-root DIR]
                                                   the pilot into results/stage4_v05/cells/ (resumes; needs the Stage
                                                   3b actors, default results/stage3b; PC 2: Run-Stage4-v05.ps1);
                                                   --repro: + the 2 REPRO cells of mappo_cf (= 0.3's, checked by
                                                   v3_stage4_extra.py)
  python v3_stage4.py --smoke                      tiny cells (own tiny BC start) into a temporary folder, deleted
  python v3_stage4.py --report [--out DIR] [--arms ...]
                                                   STAGE4.md and STAGE4.json (no simulation; default arms PILOT_ARMS)
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import shutil
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

import v3_setup as V  # noqa: E402  first

VERSION = "EEMARL v3 stage 4 0.5 (2026-12-29)"
HERE = V.HERE
OUT = V.RESULTS / "stage4_v05"                      # 0.1: stage4, stage4_pc2; 0.2: stage4_v02, stage4_pc2_v02;
                                                    # 0.3: stage4_v03_pc2; 0.4: stage4_v04_pc2
DATASET = "camlds"
SCOPE = "team"
TEACHER = "joint:predicted_burn+low[DMZ,LAN,User]"   # = v3_stage3b.A_NAME (checked at import of SB())
START_ARM = "bc_team_a"                              # Stage 3b arm whose actors are the warm start
START_ROOT = V.RESULTS / "stage3b" / "cells" / START_ARM
METRICS = ("E1", "P1", "depth", "cost_per_engaged")
BETTER = {"E1": 1, "P1": 1, "depth": 1, "cost_per_engaged": -1}


@dataclass(frozen=True)
class Arm:
    name: str
    critic: str                                      # "central" or "local"
    credit: str                                      # "gae" or "cf"
    privileged: bool = False                         # 0.5: the central critic also reads privileged_block

    def __post_init__(self):
        if self.critic not in ("central", "local") or self.credit not in ("gae", "cf"):
            raise ValueError(self)
        if self.privileged and self.critic != "central":
            raise ValueError(f"{self}: a privileged critic must be central")

    @property
    def central(self):
        return self.critic == "central"


ARMS = {a.name: a for a in (Arm("mappo_cf", "central", "cf"),     # EEMARL v3
                            Arm("ippo", "local", "gae"),          # comparator (b): strict IPPO
                            Arm("ippo_cf", "local", "cf"),        # attribution: the credit rule without the critic
                            Arm("mappo_cf_priv", "central", "cf", True))}   # 0.5: privileged central critic
MAIN, COMPARATOR, ATTRIBUTION, PRIV = "mappo_cf", "ippo", "ippo_cf", "mappo_cf_priv"
PILOT_ARMS = (PRIV,)                                 # 0.5 runs this arm only (0.1-0.4: mappo_cf, ippo, ippo_cf)
REPRO = ((MAIN, 0.125, "MF1", 10), (MAIN, 0.125, "MF4", 10))
# 0.5 --repro: two mappo_cf cells with 0.5's code; 0.3's values are 0.5's, so they must equal 0.3's two cells
# (weights, curve, score): the check that 0.5 - 0.3 changes only the critic's inputs (v3_stage4_extra.py)
# the frozen tuning study's configurations (EEMARL v2 pilot/tuning_study/configs.json) and its tuned choices
CONFIGS = {"C00": {"lr": 5e-4, "ppo_epochs": 10, "clip": 0.2, "entropy_coef": 0.01, "gae_lambda": 0.95,
                   "critic_hidden": 128},
           "C10": {"lr": 1e-3, "ppo_epochs": 15, "clip": 0.3, "entropy_coef": 0.02, "gae_lambda": 0.9,
                   "critic_hidden": 128}}
ARM_CONFIG = {"mappo_cf": "C10", "ippo": "C00", "ippo_cf": "C10",   # MAPPO_CF_silent C10, strict IPPO C00,
              "mappo_cf_priv": "C10"}                               # IPPO_CF_strict C10; 0.5: mappo_cf's

# ── values (fixed before any Stage 4 result; not tuned) ──────────────────────────────────────────────────────────
BUDGET = 1_392_640                                   # joint ticks: 340 updates (0.5 = 0.3's; 0.4: x3 = 4,177,920 =
                                                     # 1020 updates; 0.1/0.2: 696,320 = 170, the frozen learners')
WARM_SCALES = (0.25, 0.125)                          # rule branch's last layer at the start (powers of two: exact)
PILOT_SCALES = (0.125,)                              # 0.2-0.5 run this one (0.1: both WARM_SCALES)
PILOT_SEEDS = (10, 11, 12, 13, 14)
KL_START, KL_DECAY = 1.0, 0.125                      # anchor coefficient, falls to 0 at this share of the budget
                                                     # (0.1: 0.5 of 170 updates; 0.2: 0.25 of 170, 0 from update 44;
                                                     # 0.3 and 0.5: 0.125 of 340, 174,080 ticks, 0 from update 44;
                                                     # 0.4: 1/24 of 1020, the same 174,080 ticks, 0 from update 44)
CRITIC_WARMUP = 10                                   # updates with the actor frozen
C_TARGET = 0.65                                      # 0.1/0.2 cost target; 0.3-0.5 cells use the start's own cost
                                                     # (c_target_of); kept as the default of collect() for tests
LAMBDA_LR, LAMBDA_MAX = 1.0, 10.0
P1_GUARD = 0.02                                      # PLAN 7: E1 -> P1 loss at most 0.02
ROLLOUT_SEED = 930_000                               # + cell seed: response sampling (multifront's value)
COMPACT_AT = 10_000                                  # encoder states kept before a compaction (memory)
SMOKE = {"budget": 4 * 16 * 3, "scales": (0.125,), "hp": {"n_envs": 4, "rollout_len": 16, "ppo_epochs": 2, "n_evals": 2},
         "critic_warmup": 1, "select_bundles": 8, "score_bundles": 24, "seeds": (10,), "folds": ("MF1",)}
# score_bundles: the Stage 3 smoke's own number, so that the smoke start must reproduce its Stage 3 smoke score


def _torch():
    import torch
    torch.set_num_threads(1)
    return torch


def _sha_file(p):
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


_LOADED = _sha_file(Path(__file__))


def S3():
    import v3_stage3
    return v3_stage3


def SB():
    import v3_stage3b
    if v3_stage3b.A_NAME != TEACHER or v3_stage3b.ARM != START_ARM:
        raise RuntimeError("v3_stage3b's comparator (a) or arm differs from this file's TEACHER / START_ARM")
    return v3_stage3b


def make_features(env, cfg, fold):
    return SB().make_features(env, cfg, fold)


def make_actor(seed):
    return SB().make_actor(seed)


def code_identity():
    """Stage 3b's identity (v3 + v3_stage3.py + v3_stage3b.py) + this file. Refuses to continue if this file changed
    while running."""
    if _sha_file(Path(__file__)) != _LOADED:
        raise RuntimeError("v3_stage4.py changed while this process was running. Restart it.")
    return V.world().paths.fingerprint({"stage3b": SB().code_identity(), "stage4": _LOADED, "version": VERSION})


def hp_of(smoke=False, arm=None):
    """v.1's hyperparameters (multifront's C00) with the arm's tuned configuration (ARM_CONFIG; arm None: C00); the
    smoke shrinks the rollouts only."""
    hp = dict(V.world().C.trainer.HP)
    for k, v in CONFIGS["C00"].items():               # v.1's values are C00 (checked)
        if hp[k] != v:
            raise RuntimeError(f"v.1's {k} = {hp[k]} is not C00's {v}")
    hp.update(CONFIGS[ARM_CONFIG[arm]] if arm else CONFIGS["C00"])
    if smoke:
        hp.update(SMOKE["hp"])
    return hp


def scale_name(scale):
    return f"w{scale:g}"


def check_scale(scale):
    import math
    if not (scale > 0 and math.frexp(float(scale))[0] == 0.5):
        raise ValueError(f"warm-start scale {scale}: must be a power of two (exact scaling)")
    return float(scale)


def kl_coef_at(ticks, budget):
    """KL anchor coefficient before an update that starts after `ticks` joint ticks: KL_START, falling linearly to 0 at
    KL_DECAY x budget."""
    return KL_START * max(0.0, 1.0 - ticks / (KL_DECAY * budget))


def values_of(hp, budget, critic_warmup, scale, c_target, config, critic_width_=None):
    return {"budget_ticks": int(budget), "hp": dict(hp), "config": config, "warm_scale": float(scale),
            "critic_width": critic_width_,
            "kl_start": KL_START, "kl_decay": KL_DECAY, "critic_warmup": int(critic_warmup),
            "c_target": float(c_target), "c_target_rule": "the start's cost per engaged on the selection bundles",
            "lambda_lr": LAMBDA_LR,
            "lambda_max": LAMBDA_MAX, "p1_guard": P1_GUARD, "rollout_seed": ROLLOUT_SEED, "compact_at": COMPACT_AT,
            "entropy": "constant hp['entropy_coef']", "lr": "linear to 0", "cost_ramp": "none",
            "goal_loss_penalty": float(V.world().C.GOAL_LOSS_PENALTY), "scope": SCOPE, "teacher": TEACHER}


# ── encoder state trees ──────────────────────────────────────────────────────────────────────────────────────────
def fresh_predictor(fold):
    """A second encoder v3 predictor of the fold: the same object as v3_rules.predictor_of(fold) (weights, novelty
    sets and response scorer are shared and read only) with its own, empty state tree."""
    import v3_rules as R
    Q = copy.copy(R.predictor_of(fold))
    Q.reset()                                        # new tree and node list on Q only
    return Q


def compact(P, lives):
    """Keep only the predictor states that the live episodes hold (renumbered); the cache of other states is
    dropped and recomputed when needed (Predictor.child is a function of the parent state, techniques and zone)."""
    for L in lives:
        if L.P is not P or L.generation != P.generation:
            raise RuntimeError("compact: an episode of another predictor or generation")
    keep = sorted({n for L in lives for n in L.where.values() if n})
    remap = {n: j + 1 for j, n in enumerate(keep)}
    P.nodes = [P.nodes[0]] + [P.nodes[n] for n in keep]
    P.tree = {}
    P.generation += 1
    for L in lives:
        L.where = {s: remap[n] if n else 0 for s, n in L.where.items()}
        L.generation = P.generation


# ── features of a branch ─────────────────────────────────────────────────────────────────────────────────────────
def _copy_tracker(t):
    u = copy.copy(t)
    u.p = dict(t.p)
    return u


def fork(f):
    """An independent copy of a Features state (v3_stage3.Features) that shares only read-only parts (the encoder
    predictor's cache, the score function, the environment the rule was built with)."""
    g = copy.copy(f)
    g.mem = f.mem.copy()
    g.slot_of = [dict(d) for d in f.slot_of] if isinstance(f.slot_of, list) else dict(f.slot_of)
    g.burn = _copy_tracker(f.burn)
    r = copy.copy(f.rule)
    if r.tracker is not None:
        r.tracker = _copy_tracker(f.rule.tracker)
    if r.live is not None:
        r.live = copy.copy(f.rule.live)
        r.live.where = dict(f.rule.live.where)
    if r.logged is not None:
        r.logged = dict(f.rule.logged)
    r.last = dict(getattr(f.rule, "last", {}) or {})
    g.rule = r
    return g


def engaged_of(info):
    return sum(1 for r in info["streams"] if r["engaged"])


def _priv_layout():
    """0.5's privileged block, per attack slot (the order of ad.env.streams, as the global state's slots):
    'now' 1 (the attack executes a command at this tick), 'wait' 1 (ticks until its first command / max_steps),
    'cmd' NT (techniques of the command about to execute), 'zone' NP (the zone it executes in: the lure's zone when
    it follows one, else the recorded zone), 'target' NP (the attack's target zone), 'goal' 1 (it is a goal command),
    'left' 1 (commands left, this one included, / max_steps), 'goals_left' 1 (goal commands left / max_steps),
    'techs_left' NT (each technique's count in the commands left / max_steps). A finished attack: all 0."""
    w = V.world()
    NT, NP = w.AD.NT, w.AD.NP
    parts, at = {}, 0
    for k, n in (("now", 1), ("wait", 1), ("cmd", NT), ("zone", NP), ("target", NP), ("goal", 1), ("left", 1),
                 ("goals_left", 1), ("techs_left", NT)):
        parts[k] = (at, at + n)
        at += n
    return parts, at


def priv_width():
    return V.world().AD.N_SLOTS * _priv_layout()[1]


_SUFFIX = {}                                         # id(spec) -> (spec, technique counts from t on, goals from t on)


def _suffix(sp, NT):
    """Counts over the commands t..horizon-1 of an attack, for every t (cached; the spec is kept with its entry, so an
    id is never reused while it is cached)."""
    e = _SUFFIX.get(id(sp))
    if e is None or e[0] is not sp:
        if len(_SUFFIX) >= 512:
            _SUFFIX.clear()
        H = int(sp.horizon)
        tech = np.zeros((H + 1, NT), np.float64)
        for t in range(H - 1, -1, -1):
            tech[t] = tech[t + 1]
            for tau in sp.commands[t]:
                tech[t, int(tau)] += 1.0
        g = np.asarray(sp.goal_cmd, bool)
        goals = np.concatenate([np.cumsum(g[::-1])[::-1], [0]]).astype(np.float64)
        e = (sp, tech, goals)
        _SUFFIX[id(sp)] = e
    return e[1], e[2]


def privileged_block(ad):
    """(priv_width(),) float32: what the attacks will do next, from the simulator's recorded commands (training only;
    the pre-drawn uniforms of the engagement, exposure and handoff draws are not shown)."""
    w = V.world()
    parts, D = _priv_layout()
    env, ms = ad.env, float(ad.max_steps)
    out = np.zeros(w.AD.N_SLOTS * D, np.float32)
    if len(env.streams) > w.AD.N_SLOTS:
        raise RuntimeError("more attacks than global-state slots")
    for k, s in enumerate(env.streams):
        sp, t = s.spec, s.t
        if s.done or t >= sp.horizon:
            continue
        b = k * D
        put = lambda name, j, v: out.__setitem__(b + parts[name][0] + j, v)
        put("now", 0, float(s.offset <= env.T))
        put("wait", 0, max(0, s.offset - env.T) / ms)
        for tau in sp.commands[t]:
            put("cmd", int(tau), 1.0)
        z = int(s.pending) if s.pending >= 0 else int(sp.positions[t])
        if z >= 0:
            put("zone", z, 1.0)
        if sp.target is not None and int(sp.target) >= 0:
            put("target", int(sp.target), 1.0)
        tech, goals = _suffix(sp, w.AD.NT)
        put("goal", 0, float(bool(sp.goal_cmd[t])))
        put("left", 0, (sp.horizon - t) / ms)
        put("goals_left", 0, goals[t] / ms)
        lo, hi = b + parts["techs_left"][0], b + parts["techs_left"][1]
        out[lo:hi] = tech[t] / ms
    return out


def critic_rows(ad, X, central, privileged=False):
    """(4, critic width). Central: the simulator's global state (training only) + the honeypot's own features (0.5,
    privileged: + privileged_block between them). Local: the honeypot's own actor features (strict IPPO: the critic
    sees what its actor sees)."""
    X = np.asarray(X, np.float32)
    if not central:
        if privileged:
            raise ValueError("a privileged critic must be central")
        return X
    g = ad.glob.astype(np.float32)
    if privileged:
        g = np.concatenate([g, privileged_block(ad)])
    return np.concatenate([np.repeat(g[None], X.shape[0], 0), X], 1)


def critic_width(central, privileged=False):
    w = V.world()
    if privileged and not central:
        raise ValueError("a privileged critic must be central")
    return S3().DIM + (w.AD.GLOBAL2_DIM if central else 0) + (priv_width() if privileged else 0)


# ── parallel training bundles ────────────────────────────────────────────────────────────────────────────────────
class Vec:
    """n training bundles of the fold (its training runs only), each with its own Features (team scope) on a shared
    training predictor; a finished bundle is replaced at once."""

    def __init__(self, n, fold, seed, predictor):
        import v3_rules as R
        w, s3 = V.world(), S3()
        keep = R.predictor_of(fold)
        R.use_predictor(fold, predictor)
        try:
            self.envs = [w.MA.FrontAdapter(w.cfg, w.crules) for _ in range(n)]
            self.feats = [make_features(e.env, w.cfg, fold) for e in self.envs]
        finally:
            R.use_predictor(fold, keep)
        if any(f.rule.live.P is not predictor for f in self.feats):
            raise RuntimeError("training features must use the training predictor")
        self.P = predictor
        self.shadows = [w.MA.FrontAdapter(w.cfg, w.crules) for _ in range(s3.N_AG)]   # one per branch of a tick
        self.source = w.B.TrainBundles(fold, int(seed), w.cfg, s3._NoBank(), 0.0)
        self.runs = []                               # run ids of every started bundle (tests)
        self.compactions = 0
        self.costs = np.asarray(self.envs[0].env.costs, np.float64).copy()
        for k in range(n):
            self.reset(k)

    def reset(self, k):
        if len(self.P.nodes) > COMPACT_AT:
            compact(self.P, [f.rule.live for j, f in enumerate(self.feats) if j != k])
            self.compactions += 1
        while True:
            bundle, _, _ = self.source.next()
            self.envs[k].reset(bundle)
            self.runs.append(tuple(bundle.key.get("runs") or ()))
            g = self.P.generation
            self.feats[k].begin()
            if self.P.generation != g:
                raise RuntimeError("the training predictor was emptied by an episode start")
            if not self.envs[k].done:
                return


def sample(probs, u):
    """Inverse-CDF draw of one response per row from pre-drawn uniforms."""
    torch = _torch()
    c = probs.cumsum(-1)
    return torch.clamp((c < u.unsqueeze(-1)).sum(-1), max=probs.shape[-1] - 1)


def collect(actor, vec, T, central, need_cf, lam, gen, gamma, c_target=C_TARGET, privileged=False):
    """T joint ticks of every bundle with the current actor (sampled responses). Returns the arrays of the update."""
    torch = _torch()
    s3, w = S3(), V.world()
    NE, A, D = len(vec.envs), s3.N_AG, s3.DIM
    CW = critic_width(central, privileged)
    b = {"x": np.zeros((T, NE, A, D), np.float32), "critic": np.zeros((T + 1, NE, A, CW), np.float32),
         "act": np.zeros((T, NE, A), np.int64), "exe": np.zeros((T, NE, A), np.int64),
         "teacher": np.zeros((T, NE, A), np.int64), "logp": np.zeros((T, NE, A), np.float32),
         "rew": np.zeros((T, NE), np.float64), "team": np.zeros((T, NE), np.float64),
         "cost": np.zeros((T, NE), np.float64), "own_cost": np.zeros((T, NE, A), np.float64),
         "engaged": np.zeros((T, NE), np.float64), "done": np.zeros((T, NE), np.float32)}
    cf = {"at": [], "gain": [], "row_at": [], "row": []}
    finished = []
    actor.eval()
    feats_now = [None] * NE

    def features(k):
        X, _, teach = vec.feats[k].build(vec.envs[k].env.view())
        return X, teach

    for k in range(NE):
        feats_now[k] = features(k)
    for t in range(T):
        for k in range(NE):
            X, teach = feats_now[k]
            b["x"][t, k], b["teacher"][t, k] = X, teach
            b["critic"][t, k] = critic_rows(vec.envs[k], X, central, privileged)
        with torch.no_grad():
            logits = actor(torch.as_tensor(b["x"][t].reshape(NE * A, D)))
            lp = torch.log_softmax(logits, -1)
            u = torch.rand((NE * A,), generator=gen)
            act = sample(lp.exp(), u)
            b["logp"][t] = lp.gather(-1, act.unsqueeze(-1)).squeeze(-1).reshape(NE, A).numpy()
        a_all = act.numpy().reshape(NE, A).astype(np.int64)
        b["act"][t] = a_all
        for k in range(NE):
            ad, a = vec.envs[k], a_all[k].tolist()
            pending = []
            if need_cf:
                now, arriving = ad.executed(list(a)), ad.arriving()
                for i in range(A):
                    if a[i] == 0:
                        continue
                    alt = list(a)
                    alt[i] = 0
                    if ad.same_attacks(now, ad.executed(alt), arriving):
                        pending.append((i, None))
                        continue
                    sh = vec.shadows[i].shadow_from(ad)
                    r_cf, d_cf, info_cf, _ = sh.step(alt)
                    team_cf = r_cf + float(info_cf["cost"]) + lam * c_target * engaged_of(info_cf)
                    state_cf = w.MA.attack_state(sh.env)
                    pending.append((i, [team_cf, state_cf, bool(d_cf), sh, info_cf]))
            r, d, info, _ = ad.step(a)
            cost, eng = float(info["cost"]), engaged_of(info)
            team = r + cost + lam * c_target * eng
            b["team"][t, k], b["cost"][t, k], b["engaged"][t, k] = team, cost, eng
            b["rew"][t, k] = team - (1.0 + lam) * cost
            b["exe"][t, k] = info["executed"]
            b["own_cost"][t, k] = vec.costs[np.asarray(info["executed"], np.int64)]
            b["done"][t, k] = float(d)
            state = w.MA.attack_state(ad.env)
            for i, br in pending:
                cf["at"].append((t, k, i))
                if br is None:
                    cf["gain"].append(0.0)
                    continue
                team_cf, state_cf, d_cf, sh, info_cf = br
                cf["gain"].append(team - team_cf)
                if state_cf != state:
                    row = None
                    if not d_cf:
                        g = fork(vec.feats[k])
                        g.observe(info_cf)
                        Xc, _, _ = g.build(sh.env.view())
                        row = critic_rows(sh, Xc, central, privileged)[i].copy()
                    cf["row_at"].append((len(cf["at"]) - 1, not d_cf))
                    cf["row"].append(row)
            vec.feats[k].observe(info)
            if d:
                finished.append(ad.row())
                vec.reset(k)
            feats_now[k] = features(k)
    for k in range(NE):
        b["critic"][T, k] = critic_rows(vec.envs[k], feats_now[k][0], central, privileged)
    return b, cf, finished


def _values(critic, x):
    torch = _torch()
    with torch.no_grad():
        out = [critic(torch.as_tensor(x[k:k + 16384])).float().numpy() for k in range(0, len(x), 16384)]
    return np.concatenate(out).reshape(-1) if out else np.zeros(0, np.float32)


def advantages(credit, b, cf, critic, vnorm, hp, lam):
    """-> (advantage (T, NE, A), GAE returns, denormalised values, credit diagnostics)."""
    M = V.world().C.M
    T, NE = b["rew"].shape
    A = b["act"].shape[2]
    raw = _values(critic, b["critic"].reshape((T + 1) * NE * A, -1)).reshape(T + 1, NE, A)
    scale = (lambda v: np.asarray(vnorm.denormalize(v), np.float64)) if vnorm.debias > 0 else (lambda v: v)
    v = np.asarray(scale(raw), np.float64)
    adv, ret = M.compute_gae(b["rew"], b["done"], v[:T], v[T], hp["gamma"], hp["gae_lambda"])
    info = {"branches": len(cf["at"]), "branches_with_value": len(cf["row"])}
    if credit == "gae":
        return adv.astype(np.float32), ret, v[:T], info
    c = np.zeros((T, NE, A), np.float64)
    if cf["at"]:
        at = np.asarray(cf["at"])
        gain = np.asarray(cf["gain"], np.float64)
        if cf["row_at"]:
            which = np.asarray([k for k, _ in cf["row_at"]])
            live_cf = np.asarray([l for _, l in cf["row_at"]])
            v_cf = np.zeros(len(which))
            if live_cf.any():
                v_cf[live_cf] = scale(_values(critic, np.stack([r for r in cf["row"] if r is not None])))
            t, e, i = at[which].T
            v_next = v[t + 1, e, i] * (1.0 - b["done"][t, e])
            gain[which] += hp["gamma"] * (v_next - v_cf)
            info["mean_abs_value_part"] = float(np.abs(v_next - v_cf).mean())
        c[at[:, 0], at[:, 1], at[:, 2]] = gain
        info["mean_abs_team_credit"] = float(np.abs(gain).mean())
    c -= (1.0 + lam) * b["own_cost"]                 # the honeypot's own cost: a direct local term
    info["share_nonzero_credit"] = float((c != 0).mean())
    return c.astype(np.float32), ret, v[:T], info


def ppo_update(actor, start, critic, opt_a, opt_c, vnorm, b, adv, ret, old_values, hp, kl_coef, train_actor, gen):
    """v.1's update (multifront's ppo_update: value-scale update, clipped policy loss, value clipping on normalised
    values, advantage normalisation, minibatches, gradient clipping) + the KL anchor to the start policy."""
    torch = _torch()
    F = torch.nn.functional
    trainer, M = V.world().C.trainer, V.world().C.M
    T, NE, A = adv.shape
    N = T * NE * A
    actor.train()
    critic.train()
    t = lambda v: torch.as_tensor(np.asarray(v))
    X, act, logp = t(b["x"].reshape(N, -1)), t(b["act"].reshape(N)), t(b["logp"].reshape(N))
    C, R = t(b["critic"][:T].reshape(N, -1)), t(np.asarray(ret, np.float32).reshape(N))
    trainer.update_value_scale(critic, opt_c, vnorm, R)
    v_old = t(np.asarray(vnorm.normalize(np.asarray(old_values).reshape(N)), np.float32))
    target = t(np.asarray(vnorm.normalize(R.numpy()), np.float32))
    ad = t(adv.reshape(N))
    ad = (ad - ad.mean()) / (ad.std() + 1e-8)
    with torch.no_grad():
        p0 = torch.softmax(start(X), -1)
        lp0 = torch.log(p0.clamp_min(1e-30))
    keys = ("loss_pi", "loss_v", "entropy", "approx_kl", "clip_frac", "kl_start", "grad_actor", "grad_critic")
    out = dict.fromkeys(keys, 0.0)
    n = 0
    for _ in range(hp["ppo_epochs"]):
        for ix in trainer.minibatches(torch.randperm(N, generator=gen), hp["n_minibatch"]):
            g = (lambda v: v) if len(ix) == N else (lambda v: v[ix])
            lp_all = torch.log_softmax(actor(g(X)), -1)
            new = lp_all.gather(-1, g(act).unsqueeze(-1)).squeeze(-1)
            ent = -(lp_all.exp() * lp_all).sum(-1)
            kl0 = (g(p0) * (g(lp0) - lp_all)).sum(-1).mean()
            ga = torch.zeros(())
            if train_actor:
                loss = M.clipped_policy_loss(new, g(logp), g(ad), ent, hp["clip"], hp["entropy_coef"]) + kl_coef * kl0
                opt_a.zero_grad(set_to_none=True)
                loss.backward()
                ga = torch.nn.utils.clip_grad_norm_(actor.parameters(), hp["max_grad_norm"])
                opt_a.step()
            else:
                loss = M.clipped_policy_loss(new, g(logp), g(ad), ent, hp["clip"], hp["entropy_coef"]).detach()
            v = critic(g(C))
            vc = g(v_old) + torch.clamp(v - g(v_old), -hp["clip"], hp["clip"])
            loss_v = torch.max(F.huber_loss(v, g(target), delta=hp["huber_delta"], reduction="none"),
                               F.huber_loss(vc, g(target), delta=hp["huber_delta"], reduction="none")).mean()
            opt_c.zero_grad(set_to_none=True)
            loss_v.backward()
            gc = torch.nn.utils.clip_grad_norm_(critic.parameters(), hp["max_grad_norm"])
            opt_c.step()
            with torch.no_grad():
                d = new - g(logp)
                for k, val in (("loss_pi", loss), ("loss_v", loss_v), ("entropy", ent.mean()), ("approx_kl", -d.mean()),
                               ("clip_frac", ((d.exp() - 1).abs() > hp["clip"]).float().mean()), ("kl_start", kl0),
                               ("grad_actor", ga), ("grad_critic", gc)):
                    out[k] += float(val)
            n += 1
    out = {k: v / n for k, v in out.items()}
    if not all(np.isfinite(v) for v in out.values()):
        raise FloatingPointError("non-finite loss or gradient norm")
    return out


# ── warm start, evaluation and selection ─────────────────────────────────────────────────────────────────────────
def load_start(fold, seed, root=START_ROOT):
    """Stage 3b's actor of (fold, seed) with its result; checks its weights and its code identity."""
    torch = _torch()
    s3 = SB()
    d = Path(root) / fold / f"s{seed}"
    res = json.loads((d / "result.json").read_text(encoding="utf-8"))
    if res.get("arm") != START_ARM or res.get("fold") != fold or int(res.get("seed")) != int(seed):
        raise RuntimeError(f"{d}: not the {START_ARM} cell of {fold} s{seed}")
    if res.get("code") != s3.code_identity():
        raise RuntimeError(f"{d}: Stage 3b result written with other code")
    if not (d / "actor.pt").exists():
        raise FileNotFoundError(f"{d / 'actor.pt'}: the Stage 3b actors are gitignored; train them on this PC")
    actor = s3.make_actor(seed)
    actor.load_state_dict(torch.load(d / "actor.pt", weights_only=True))
    if s3.weights_sha(actor) != res["weights_sha256"]:
        raise RuntimeError(f"{d / 'actor.pt'}: weights differ from the Stage 3b result")
    return actor, res, d


def warm(actor, scale):
    """The start policy: rule branch's last layer x scale (a power of two: exact), extra branch unchanged (its last
    layer is zero)."""
    torch = _torch()
    scale = check_scale(scale)
    a = copy.deepcopy(actor)
    with torch.no_grad():
        a.rule[-1].weight.mul_(scale)
        a.rule[-1].bias.mul_(scale)
    return a


def evaluate(actor, bundles, fold):
    """Greedy actor on bundles through v3_headroom.play (the Stage 3 path). -> (summary, agreement counts, goals)."""
    import v3_headroom as HR
    import v3_rules as R
    w = V.world()
    HR._R = R
    holder = {}

    def make(env):
        holder["p"] = SB().BCPolicy(env, w.cfg, fold, actor)
        return holder["p"]

    rows, _, goals = HR.play(make, bundles, fold)
    n = holder["p"].n
    return HR.summary_of(rows), {"agent": n["agent_agree"] / n["agent_ticks"],
                                 "joint_executed": n["joint_agree"] / n["ticks"]}, goals


def val(s, m):
    x = s[m]
    return x["value"] if isinstance(x, dict) else x


def choose(curve, c_target=C_TARGET):
    """Selection rule (PLAN 6.7). curve: [{'update', 'E1', 'P1', 'cost_per_engaged', ...}], curve[0] = the start.
    Cost cap: max(c_target, the start's cost) (0.3: c_target is the start's cost). -> (index chosen, admissible)."""
    s = curve[0]
    num = lambda x, none: none if x is None else x
    p1_min = num(s["P1"], -np.inf) - P1_GUARD
    c_max = max(c_target, num(s["cost_per_engaged"], 0.0))
    ok = [k == 0 or (num(c["P1"], -np.inf) >= p1_min and num(c["cost_per_engaged"], np.inf) <= c_max)
          for k, c in enumerate(curve)]
    best, key = 0, None
    for k, c in enumerate(curve):
        if not ok[k]:
            continue
        kk = (c["E1"], c["P1"] if c["P1"] is not None else -np.inf)
        if key is None or kk > key:
            best, key = k, kk
    return best, ok


def c_target_of(start_point):
    """0.3's cost target: the start's cost per engaged command on the cell's selection bundles."""
    c = start_point["cost_per_engaged"]
    if c is None or not np.isfinite(c) or c <= 0:
        raise RuntimeError(f"the start has no cost per engaged command ({c})")
    return float(c)


def point(update, ticks, summary, agree):
    return {"update": int(update), "ticks": int(ticks), **{m: val(summary, m) for m in METRICS},
            "agreement_with_rule": agree["agent"]}


def eval_updates(n_upd, n_evals):
    return sorted({-(-n_upd * k // n_evals) for k in range(1, n_evals + 1)})


# ── one cell ─────────────────────────────────────────────────────────────────────────────────────────────────────
def train_cell(arm_name, scale, fold, seed, out_dir, smoke=False, start_root=START_ROOT, heartbeat=None):
    """Train one cell from its Stage 3b start, select a checkpoint and score it with the start."""
    import v3_rules as R
    torch = _torch()
    t0 = time.time()
    w, s3 = V.world(), SB()
    arm = ARMS[arm_name]
    hp = hp_of(smoke, arm_name)
    budget = SMOKE["budget"] if smoke else BUDGET
    warmup = SMOKE["critic_warmup"] if smoke else CRITIC_WARMUP
    T, NE = hp["rollout_len"], hp["n_envs"]
    per = T * NE
    if budget % per:
        raise ValueError(f"the budget must be a multiple of {per}")
    n_upd = budget // per
    hb = heartbeat or (lambda **kw: None)
    bc, start_res, start_dir = load_start(fold, seed, start_root)
    torch.manual_seed(int(seed))
    actor = warm(bc, scale)
    start = copy.deepcopy(actor).eval()
    for p in start.parameters():
        p.requires_grad_(False)
    critic = w.C.M.Critic(critic_width(arm.central, arm.privileged))
    opt_a = torch.optim.Adam(actor.parameters(), lr=hp["lr"], eps=1e-5)
    opt_c = torch.optim.Adam(critic.parameters(), lr=hp["lr"], eps=1e-5)
    vnorm = w.C.M.ValueNorm()
    gen = torch.Generator().manual_seed(ROLLOUT_SEED + int(seed))
    select = V.dev_bundles(fold, int(seed), SMOKE["select_bundles"] if smoke else w.B.SELECT_BUNDLES)
    score = (V.dev_bundles(fold, int(seed) + V.SCORE_OFFSET, SMOKE["score_bundles"]) if smoke
             else V.score_bundles(fold, seed))
    P_train = fresh_predictor(fold)
    if P_train.sha != R.predictor_of(fold).sha:
        raise RuntimeError("the training predictor's weights differ from the evaluation predictor's")
    vec = Vec(NE, fold, seed, P_train)
    hb(phase="start_eval", update=0)
    s0, ag0, _ = evaluate(actor, select, fold)
    curve = [point(0, 0, s0, ag0)]
    c_target = c_target_of(curve[0])
    states = [copy.deepcopy(actor.state_dict())]
    evals = set(eval_updates(n_upd, hp["n_evals"]))
    lam, ticks, diag = 0.0, 0, []
    for upd in range(1, n_upd + 1):
        frac = (upd - 1) / n_upd
        for o in (opt_a, opt_c):
            for g in o.param_groups:
                g["lr"] = hp["lr"] * (1.0 - frac)
        kl_coef = kl_coef_at(ticks, budget)
        t1 = time.time()
        critic.eval()
        b, cf, finished = collect(actor, vec, T, arm.central, arm.credit == "cf", lam, gen, hp["gamma"], c_target,
                                  arm.privileged)
        t2 = time.time()
        adv, ret, old, info = advantages(arm.credit, b, cf, critic, vnorm, hp, lam)
        ev = float(1.0 - np.var(ret - old) / max(np.var(ret), 1e-12))
        d = ppo_update(actor, start, critic, opt_a, opt_c, vnorm, b, adv, ret, old, hp, kl_coef, upd > warmup, gen)
        t3 = time.time()
        ticks += per
        eng, cost = float(b["engaged"].sum()), float(b["cost"].sum())
        cpe = cost / eng if eng > 0 else None
        lam_used = lam
        if cpe is not None:
            lam = float(np.clip(lam + LAMBDA_LR * (cpe - c_target), 0.0, LAMBDA_MAX))
        freq = lambda v: (np.bincount(v.reshape(-1), minlength=6) / v.size).tolist()
        diag.append({"update": upd, "ticks": ticks, "lambda": lam_used, "kl_coef": kl_coef, "lr": hp["lr"] * (1 - frac),
                     "actor_trained": upd > warmup, **d, "explained_variance": ev,
                     "rollout_cost_per_engaged": cpe, "rollout_engaged_per_tick": eng / b["engaged"].size,
                     "deviates_from_rule": float((b["act"] != b["teacher"]).mean()),
                     "denied": float((b["act"] != b["exe"]).mean()), "proposed_freq": freq(b["act"]),
                     "train_bundles": len(finished), "mean_reward": float(b["rew"].mean()), **info,
                     "encoder_states": len(P_train.nodes), "compactions": vec.compactions,
                     "seconds_rollout": t2 - t1, "seconds_update": t3 - t2})
        hb(phase="train", update=upd, of=n_upd)
        if upd in evals:
            s, ag, _ = evaluate(actor, select, fold)
            curve.append(point(upd, ticks, s, ag))
            states.append(copy.deepcopy(actor.state_dict()))
    chosen, ok = choose(curve, c_target)
    for c, flag in zip(curve, ok):
        c["admissible"] = bool(flag)
    actor.load_state_dict(states[chosen])
    hb(phase="score", update=n_upd)
    sel_sum, sel_ag, sel_goals = evaluate(actor, score, fold)
    st_sum, st_ag, st_goals = evaluate(start, score, fold)
    out_dir.mkdir(parents=True, exist_ok=True)
    torch.save(actor.state_dict(), out_dir / "actor.pt")
    problems = []
    if json.loads(json.dumps(st_sum)) != start_res["student"]:
        problems.append("the start's score differs from its Stage 3b result")
    res = {"version": VERSION, "arm": arm_name, "arm_spec": asdict(arm), "warm_scale": float(scale), "fold": fold,
           "seed": int(seed),
           "smoke": bool(smoke), "chosen_update": curve[chosen]["update"], "chosen_is_start": chosen == 0,
           "score": {"chosen": sel_sum, "start": st_sum}, "score_agreement_with_rule": {"chosen": sel_ag,
                                                                                        "start": st_ag},
           "goal_commands": {"chosen": sel_goals, "start": st_goals}, "curve": curve,
           "diagnostics": diag, "final_lambda": lam, "n_updates": n_upd, "ticks": ticks,
           "start": {"stage3_dir": str(start_dir.relative_to(HERE)) if start_dir.is_relative_to(HERE) else str(start_dir),
                     "weights_sha256": start_res["weights_sha256"], "stage3_student": start_res["student"]},
           "weights_sha256": s3.weights_sha(actor), "problems": problems,
           "bundles": {"select": len(select), "score": len(score),
                       "select_keys_sha256": w.paths.fingerprint([[x.key.get("runs"), x.key.get("offsets")]
                                                                  for x in select]),
                       "score_keys_sha256": w.paths.fingerprint([[x.key.get("runs"), x.key.get("offsets")]
                                                                 for x in score])},
           "training_runs": sorted({r for rr in vec.runs for r in rr}), "code": code_identity(),
           "encoders": R.encoder_ids(), "torch": torch.__version__, "numpy": np.__version__,
           "values": values_of(hp, budget, warmup, scale, c_target, ARM_CONFIG[arm_name],
                               critic_width(arm.central, arm.privileged)),
           "seconds": time.time() - t0}
    (out_dir / "result.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res


# ── many cells ───────────────────────────────────────────────────────────────────────────────────────────────────
def _init_worker():
    V.load(DATASET)
    _torch()


def _job(job):
    arm, scale, fold, seed, out, smoke, start_root = job
    r = train_cell(arm, scale, fold, seed, Path(out), smoke, Path(start_root))
    return f"{arm} {scale_name(scale)}", fold, seed, r["seconds"], r["chosen_update"], val(r["score"]["chosen"], "E1"), \
        val(r["score"]["start"], "E1"), r["problems"]


def cell_dir(root, arm, scale, fold, seed):
    return Path(root) / "cells" / arm / scale_name(scale) / fold / f"s{seed}"


def run_all(arms, scales, folds, seeds, workers, root, smoke=False, start_root=START_ROOT, extra=()):
    """arms x scales x folds x seeds, + extra cells (arm, scale, fold, seed) (0.5: REPRO)."""
    jobs, now, total = [], code_identity(), 0
    cells = [(arm, sc, f, s) for arm in arms for sc in scales for f in folds for s in seeds]
    cells += [c for c in extra if c not in cells]
    for arm, sc, f, s in cells:
        total += 1
        d = cell_dir(root, arm, sc, f, s)
        p = d / "result.json"
        if p.exists() and not smoke:
            old = json.loads(p.read_text(encoding="utf-8"))
            if old.get("code") == now and (d / "actor.pt").exists():
                continue
        jobs.append((arm, check_scale(sc), f, s, str(d), smoke, str(start_root)))
    print(f"{len(jobs)} cells to run ({total - len(jobs)} already done)", flush=True)
    if not jobs:
        return
    t0 = time.time()
    show = lambda k, r: print(f"[{k}/{len(jobs)}] {r[0]} {r[1]} s{r[2]}: {r[3]:.0f}s, chosen update {r[4]}, "
                              f"E1 {r[5]:.3f} (start {r[6]:.3f}){' PROBLEM ' + '; '.join(r[7]) if r[7] else ''} "
                              f"({time.time() - t0:.0f}s)", flush=True)
    if workers <= 1:
        for k, j in enumerate(jobs, 1):
            show(k, _job(j))
        return
    jobs.sort(key=lambda j: (j[3], j[2], j[0]))       # seed first: a run that stops early keeps whole seeds
    from concurrent.futures import as_completed
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker) as ex:
        futs = [ex.submit(_job, j) for j in jobs]
        for k, fu in enumerate(as_completed(futs), 1):
            show(k, fu.result())


# ── report ───────────────────────────────────────────────────────────────────────────────────────────────────────
MINIMUM = {"E1": (0.5, False), "depth": (0.5, False), "P1": (0.03, False), "cost_per_engaged": (0.05, True)}
# provisional minima (the frozen tuning-study minima, v3_headroom.MINIMUM; relative = share of the comparator's level)


def comparator_a(folds, seeds):
    """Comparator (a), the study owner's decision of 2026-12-28: TEACHER (v3_stage3b.A_NAME), scored on the same score
    bundles by the Stage 1 zone-standing addendum (results/standing_zones/jobs)."""
    import v3_headroom as HR
    d = V.RESULTS / "standing_zones" / "jobs"
    per, keys = {}, {}
    for f in folds:
        for s in seeds:
            p = d / f"{f}_s{s}.json"
            if not p.exists():
                return None
            job = json.loads(p.read_text(encoding="utf-8"))
            keys[(f, s)] = {job.get("bundle_keys_sha256")}
            per.setdefault(f, {})[s] = job["rules"][TEACHER]["summary"]
    return {"rule": TEACHER, "levels": {m: HR.level(per, m) for m in METRICS}, "summaries": per, "bundle_keys": keys}


def reaches_minimum(contrast, m, ref_level):
    """Whether a paired difference (arm - comparator) reaches the provisional minimum with the better sign."""
    if not contrast or contrast.get("mean") is None or ref_level is None:
        return None
    x, rel = MINIMUM[m]
    need = x * abs(ref_level) if rel else x
    return bool(BETTER[m] * contrast["mean"] >= need)


def report(root=OUT, folds=None, seeds=None, arms=None, scales=None):
    import v3_headroom as HR
    w = V.world()
    folds = tuple(folds or w.dev_folds)
    seeds = tuple(seeds or PILOT_SEEDS)
    arms = tuple(arms or PILOT_ARMS)
    scales = tuple(check_scale(x) for x in (scales or PILOT_SCALES))
    now = code_identity()
    out = {"version": VERSION, "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "folds": folds, "seeds": seeds,
           "scales": scales, "arms": {}, "contrasts": {}, "problems": []}
    per = {}
    for arm in arms:
        for sc in scales:
            key, cells = f"{arm} {scale_name(sc)}", {}
            for f in folds:
                for s in seeds:
                    p = cell_dir(root, arm, sc, f, s) / "result.json"
                    if not p.exists():
                        out["problems"].append(f"missing {key} {f} s{s}")
                        continue
                    r = json.loads(p.read_text(encoding="utf-8"))
                    if r["code"] != now:
                        out["problems"].append(f"{key} {f} s{s}: written with other code")
                    out["problems"] += [f"{key} {f} s{s}: {x}" for x in r.get("problems", [])]
                    cells.setdefault(f, {})[s] = r
            if not cells:
                continue
            per[key] = {f: {s: c["score"]["chosen"] for s, c in v.items()} for f, v in cells.items()}
            score_keys = {(f, s): c["bundles"]["score_keys_sha256"] for f, v in cells.items() for s, c in v.items()}
            per.setdefault("start", {f: {s: c["score"]["start"] for s, c in v.items()} for f, v in cells.items()})
            flat = [c for v in cells.values() for c in v.values()]
            out["arms"][key] = {
                "arm": arm, "scale": sc, "cells": len(flat), "levels": {m: HR.level(per[key], m) for m in METRICS},
                "chosen_is_start": sum(c["chosen_is_start"] for c in flat),
                "chosen_last_update": sum(c["chosen_update"] == c["n_updates"] for c in flat),
                "final_lambda_mean": float(np.mean([c["final_lambda"] for c in flat])),
                "minutes_mean": float(np.mean([c["seconds"] for c in flat]) / 60),
                "vs_start": {m: HR.contrast(per[key], per["start"], m) for m in METRICS}}
    if "start" in per:
        out["start_levels"] = {m: HR.level(per["start"], m) for m in METRICS}
    ca = None
    try:
        ca = comparator_a(folds, seeds)
    except Exception as ex:  # reference only
        out["problems"].append(f"comparator (a) not read: {ex}")
    if ca and per:
        bad = sorted(k for k, v in score_keys.items() if ca["bundle_keys"].get(k) != {v})
        if bad:
            out["problems"].append(f"comparator (a) was scored on other bundles for {bad[:3]}")
            ca = None
    for sc in scales:
        n = scale_name(sc)
        for a_, b_ in ((MAIN, COMPARATOR), (MAIN, ATTRIBUTION), (ATTRIBUTION, COMPARATOR), (PRIV, MAIN),
                       (PRIV, COMPARATOR)):
            ka, kb = f"{a_} {n}", f"{b_} {n}"
            if ka in per and kb in per:
                out["contrasts"][f"{ka} - {kb}"] = {m: HR.contrast(per[ka], per[kb], m) for m in METRICS}
        for a_ in (MAIN, ATTRIBUTION, COMPARATOR, PRIV):
            if ca and f"{a_} {n}" in per:
                out["contrasts"][f"{a_} {n} - comparator (a)"] = {m: HR.contrast(per[f"{a_} {n}"], ca["summaries"], m)
                                                                  for m in METRICS}
    if ca:
        out["comparator_a"] = {"rule": ca["rule"], "levels": ca["levels"]}
    # provisional minima against (a) and (b) (development data; the decisive test is the confirmation)
    out["minimum"] = {}
    for k, c in out["contrasts"].items():
        if k.endswith("comparator (a)") and ca:
            ref = ca["levels"]
        elif k.split(" - ")[1].startswith(COMPARATOR + " ") and f"{COMPARATOR} {scale_name(scales[0])}" in out["arms"]:
            ref = out["arms"][k.split(" - ")[1]]["levels"]
        else:
            continue
        out["minimum"][k] = {m: reaches_minimum(c[m], m, ref[m]) for m in METRICS}
    try:
        lv = HR.learner_values(DATASET, "camlds", folds, seeds)
        out["learners"] = {f"{k[0]}/{k[1]}" if isinstance(k, tuple) else str(k): {m: HR.level(v, m) for m in METRICS}
                           for k, v in lv.items()}
    except Exception as ex:  # reference only
        out["learners"] = {}
        out["problems"].append(f"frozen learners not read: {ex}")
    root.mkdir(parents=True, exist_ok=True)
    (root / "STAGE4.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    write_md(out, root / "STAGE4.md")
    return out


def _f(x, d=3):
    return "–" if x is None else f"{x:.{d}f}"


def _ci(c):
    if not c:
        return "–"
    return f"{_f(c.get('mean'))} [{_f(c.get('low'))}, {_f(c.get('high'))}] ({c.get('folds_positive')}/{c.get('folds')})"


def write_md(o, path):
    L = ["# Stage 4: multi-agent PPO from the behaviour-cloned comparator (a) (development pilot)", "",
         f"{o['version']}; written {o['written']}. CAM-LDS, team inputs, folds {', '.join(o['folds'])}, seeds "
         f"{o['seeds'][0]}-{o['seeds'][-1]}, the learners' own score bundles (select runs, 240 per seed). "
         "Development data, not an independent evaluation. Each arm uses its tuned configuration from the frozen "
         "tuning study (" + ", ".join(f"{a} {c}" for a, c in ARM_CONFIG.items()) + "). `w` = warm-start scale of the "
         "BC logits.",
         "", "| Arm | Cells | E1 | P1 | depth | cost per engaged | chosen = start | chosen = last update | final λ | minutes |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    if o.get("start_levels"):
        s = o["start_levels"]
        L.append(f"| start (Stage 3b BC = {TEACHER}) | – | " + " | ".join(_f(s[m]) for m in METRICS) + " | – | – | – | – |")
    for a, r in o["arms"].items():
        L.append(f"| {a} | {r['cells']} | " + " | ".join(_f(r["levels"][m]) for m in METRICS) +
                 f" | {r['chosen_is_start']} | {r['chosen_last_update']} | {_f(r['final_lambda_mean'], 2)} | "
                 f"{_f(r['minutes_mean'], 1)} |")
    L += ["", "Paired differences (mean of fold means [95% interval] (folds with the difference > 0)); for cost per "
          "engaged, lower is better.", "", "| Contrast | E1 | P1 | depth | cost per engaged |", "|---|---|---|---|---|"]
    for a, r in o["arms"].items():
        L.append(f"| {a} - start | " + " | ".join(_ci(r["vs_start"][m]) for m in METRICS) + " |")
    for k, r in o["contrasts"].items():
        L.append(f"| {k} | " + " | ".join(_ci(r[m]) for m in METRICS) + " |")
    if o.get("comparator_a"):
        c = o["comparator_a"]
        L += ["", f"Comparator (a) (the study owner's decision of 2026-12-28; scored on the same bundles by the Stage 1 "
              f"zone-standing addendum): `{c['rule']}`: " + ", ".join(f"{m} {_f(c['levels'][m])}" for m in METRICS) + "."]
    if o.get("minimum"):
        L += ["", "Provisional minima (E1 +0.5, depth +0.5, P1 +0.03, cost per engaged −5% of the comparator; the frozen "
              "tuning-study minima): does the mean difference reach it with the better sign? (development data; the "
              "decision needs Holm, the decisive folds and the confirmation)", "",
              "| Contrast | E1 | P1 | depth | cost per engaged |", "|---|---|---|---|---|"]
        yn = lambda v: "–" if v is None else ("yes" if v else "no")
        for k, r in o["minimum"].items():
            L.append(f"| {k} | " + " | ".join(yn(r[m]) for m in METRICS) + " |")
        for k, r in o["minimum"].items():
            if k.startswith(PRIV + " ") and k.endswith("comparator (a)"):
                e1 = o["contrasts"][k]["E1"]
                L += ["", f"0.5 stop rule (PLAN 5.9): {k}, E1 {_ci(e1)}; the minimum +0.5 is "
                      + ("reached: the privileged critic goes into the confirmation design (the study owner decides)."
                         if r["E1"] else "not reached: stop here and go to the confirmation (A) with 0.3's settings.")]
    if o.get("learners"):
        L += ["", "Frozen learners on the same bundles (reference; other inputs and budget use):", "",
              "| Learner | E1 | P1 | depth | cost per engaged |", "|---|---|---|---|---|"]
        for k, v in o["learners"].items():
            L.append(f"| {k} | " + " | ".join(_f(v[m]) for m in METRICS) + " |")
    L += ["", "Problems: " + ("; ".join(o["problems"]) if o["problems"] else "none")]
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


# ── smoke ────────────────────────────────────────────────────────────────────────────────────────────────────────
def smoke(arms, scales, folds, seeds):
    """Tiny cells from a tiny BC start (Stage 3b's smoke cell), in a temporary folder that is deleted afterwards."""
    tmp = Path(tempfile.mkdtemp(prefix="v3_stage4_smoke_"))
    try:
        for f in folds:
            for s in seeds:
                SB().run_cell(f, s, tmp / "start" / f / f"s{s}", smoke=True)
        run_all(arms, scales, folds, seeds, 1, tmp, smoke=True, start_root=tmp / "start")
        for arm in arms:
            for sc in scales:
                for f in folds:
                    for s in seeds:
                        r = json.loads((cell_dir(tmp, arm, sc, f, s) / "result.json").read_text(encoding="utf-8"))
                        if r["problems"]:
                            raise RuntimeError(f"smoke {arm} {f} s{s}: {r['problems']}")
                        print(f"SMOKE {arm} {scale_name(sc)} {f} s{s}: chosen update {r['chosen_update']}, E1 chosen "
                              f"{val(r['score']['chosen'], 'E1'):.3f} start {val(r['score']['start'], 'E1'):.3f}, "
                              f"lambda {r['final_lambda']:.3f}, {r['seconds']:.0f}s")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("SMOKE PASS")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--arms", nargs="*", default=list(PILOT_ARMS))
    ap.add_argument("--scales", nargs="*", type=float, default=None)
    ap.add_argument("--folds", nargs="*", default=None)
    ap.add_argument("--seeds", nargs="*", type=int, default=None)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--repro", action="store_true",
                    help="0.5: + the REPRO cells (mappo_cf at 0.3's values: must give 0.3's cells exactly)")
    ap.add_argument("--out", default=None, help="results folder (default results/stage4_v05)")
    ap.add_argument("--start-root", default=None, help="Stage 3b cells of the start (default results/stage3b/...)")
    a = ap.parse_args(argv)
    # relative paths are relative to this folder: importing v3_setup changes the working folder (to EEMARL v.1)
    here = lambda x: x if x.is_absolute() else (HERE / x)
    out = here(Path(a.out)) if a.out else OUT
    start_root = here(Path(a.start_root)) if a.start_root else START_ROOT
    V.load(DATASET)
    _torch()
    for arm in a.arms:
        if arm not in ARMS:
            raise SystemExit(f"unknown arm {arm}; arms: {list(ARMS)}")
    w = V.world()
    if a.report:
        o = report(out, a.folds, a.seeds, a.arms, scales=a.scales)
        print(f"STAGE4 report written; problems: {o['problems'] or 'none'}")
        return 0
    if a.smoke:
        smoke(a.arms, tuple(a.scales or SMOKE["scales"]), a.folds or SMOKE["folds"], a.seeds or SMOKE["seeds"])
        return 0
    for f in a.folds or ():
        if f not in w.dev_folds:
            raise SystemExit(f"Stage 4 uses the development folds {w.dev_folds} only")
    scales = tuple(a.scales or PILOT_SCALES)
    run_all(a.arms, scales, tuple(a.folds or w.dev_folds), tuple(a.seeds or PILOT_SEEDS), a.workers, out,
            start_root=start_root, extra=REPRO if a.repro else ())
    o = report(out, a.folds, a.seeds, a.arms, scales=scales)
    print(f"STAGE4 report written; problems: {o['problems'] or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
