# -*- coding: utf-8 -*-
"""EEMARL v3, Stage 4C: the central critic with own-zone actors (development data only).

Why (study owner's decision of 2026-12-29, after the Stage 4 0.4 pilot and the code audit). In Stage 4 every actor and
every local critic reads the team console (v3_stage4.SCOPE = "team": every zone's want, the shared attack log, the
shared decoy log), and the counterfactual credit replays each tick in the simulator. With that credit, mappo_cf and
ippo_cf were alike on E1, P1 and depth; the central critic only lowered the cost per engaged command. The frozen
tuning study (own-zone observations, no console) had found a depth gain of the central critic. Stage 4C asks the same
question in a matched design where the central critic can matter: every actor sees ITS OWN ZONE ONLY (v3_stage3's
local scope), the four arms start from the same BC start, and the training values are Stage 4 0.3's.

Arms (critic x credit; the actor is the same in all four)
  mappo      central critic (simulator's global state + own features), GAE      plain MAPPO (new: not in Stage 4)
  ippo       local critic (the actor's own features), GAE                         strict IPPO
  mappo_cf   central critic, counterfactual credit                                EEMARL v3's learner
  ippo_cf    local critic, counterfactual credit                                  the credit rule without the critic
Questions (paired, same starts, seeds and bundles): mappo - ippo and mappo_cf - ippo_cf (what the central critic adds;
each pair has identical values). Also reported: ippo_cf - ippo and mappo_cf - mappo (what the credit rule adds; these
also change the configuration: GAE arms C00, CF arms C10, the frozen tuning study's tuned choices as in Stage 4).

Start. The strongest rule an own-zone actor runs exactly: Stage 3's control arm bc_local_independent (teacher
independent:predicted, local features). On PC 1 (results/stage3, seeds 10-14) its student equals the rule on every
endpoint (E1 9.673, P1 0.212, depth 7.660, cost per engaged 0.637). The joint comparator (a) cannot be cloned from own-
zone features (Stage 3: bc_local_joint gives the independent rule exactly). The starts are trained again on the run's
computer with Stage 3's own run_cell into results/stage3_local_<tag>/ (results/stage3/ holds PC 1's tracked cells
and is not written). Gate: Stage 3's, within 2% of the rule on every endpoint.

What is new against Stage 4 (v3_stage4.py, v3_stage3.py are not changed; their code identities are part of this file's):
  features   v3_stage3.Features(scope="local", teacher="independent:predicted") for the actor and the local critic
  actor      v3_stage3.make_actor (rule branch RULE_IDX; extra branch reads every input and is zero at the start)
  scoring    v3_stage3.BCPolicy with the same local features
Everything else is v3_stage4's own code: collect (incl. the counterfactual branch), advantages, ppo_update, warm,
choose, c_target_of, the KL schedule, the cost Lagrangian, budget 340 updates (0.3), checkpoints, bundles.

  python v3_stage4c.py --starts --workers 10 [--tag pc2]   the 10 BC starts -> results/stage3_local_<tag>
  python v3_stage4c.py --workers 20 [--tag pc2]            the 40 cells -> results/stage4c_<tag>
  python v3_stage4c.py --smoke                             tiny start + a tiny cell of every arm (temporary folder)
  python v3_stage4c.py --report [--tag pc2]                STAGE4C.md / STAGE4C.json (no simulation)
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
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict
from pathlib import Path

import numpy as np

import v3_setup as V  # noqa: E402  first
import v3_stage3 as S3
import v3_stage4 as S4

VERSION = "EEMARL v3 stage 4C 0.1 (2026-12-29)"
HERE = V.HERE
DATASET = "camlds"
SCOPE = "local"
TEACHER = "independent:predicted"
START_ARM = "bc_local_independent"
if S3.ARMS.get(START_ARM) != (SCOPE, TEACHER):
    raise RuntimeError(f"v3_stage3's {START_ARM} is not ({SCOPE}, {TEACHER})")
ARMS = {a.name: a for a in (S4.Arm("mappo", "central", "gae"),
                            S4.Arm("ippo", "local", "gae"),
                            S4.Arm("mappo_cf", "central", "cf"),
                            S4.Arm("ippo_cf", "local", "cf"))}
ARM_CONFIG = {"mappo": "C00", "ippo": "C00", "mappo_cf": "C10", "ippo_cf": "C10"}
QUESTIONS = (("mappo", "ippo"), ("mappo_cf", "ippo_cf"))            # what the central critic adds
CREDIT = (("ippo_cf", "ippo"), ("mappo_cf", "mappo"))               # what the credit rule adds (+ configuration)
SCALE = 0.125                                                       # Stage 4 0.2-0.5's warm-start scale
SEEDS = S4.PILOT_SEEDS                                              # 10-14
METRICS, BETTER = S4.METRICS, S4.BETTER
N_STARTS = 10


def _sha_file(p):
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


_LOADED = _sha_file(Path(__file__))


def code_identity():
    """v3 + v3_stage3.py + v3_stage3b.py + v3_stage4.py (its identity) + this file."""
    if _sha_file(Path(__file__)) != _LOADED:
        raise RuntimeError("v3_stage4c.py changed while this process was running. Restart it.")
    return V.world().paths.fingerprint({"stage3": S3.code_identity(), "stage4": S4.code_identity(),
                                        "stage4c": _LOADED, "version": VERSION})


def start_root(tag=""):
    return V.RESULTS / ("stage3_local" + (f"_{tag}" if tag else ""))


def out_root(tag=""):
    return V.RESULTS / ("stage4c" + (f"_{tag}" if tag else ""))


def make_features(env, cfg, fold):
    return S3.Features(env, cfg, fold, TEACHER, SCOPE)


def hp_of(smoke=False, arm=None):
    """v3_stage4.hp_of with this file's ARM_CONFIG (v.1's values checked = C00, then the arm's configuration, then the
    smoke's rollout sizes; the same order as v3_stage4)."""
    hp = S4.hp_of(False, None)
    hp.update(S4.CONFIGS[ARM_CONFIG[arm]] if arm else S4.CONFIGS["C00"])
    if smoke:
        hp.update(S4.SMOKE["hp"])
    return hp


# ── parallel training bundles with own-zone features ─────────────────────────────────────────────────────────────
class Vec(S4.Vec):
    """v3_stage4.Vec with local-scope features (own zone, own decoy log, own memory)."""

    def __init__(self, n, fold, seed, predictor):
        import v3_rules as R
        w = V.world()
        keep = R.predictor_of(fold)
        R.use_predictor(fold, predictor)
        try:
            self.envs = [w.MA.FrontAdapter(w.cfg, w.crules) for _ in range(n)]
            self.feats = [make_features(e.env, w.cfg, fold) for e in self.envs]
        finally:
            R.use_predictor(fold, keep)
        if any(f.rule.live.P is not predictor for f in self.feats):
            raise RuntimeError("training features must use the training predictor")
        if any(f.scope != SCOPE or f.burn_scope != "own" for f in self.feats):
            raise RuntimeError("Stage 4C features must be local (own zone, own decoy log)")
        self.P = predictor
        self.shadows = [w.MA.FrontAdapter(w.cfg, w.crules) for _ in range(S3.N_AG)]
        self.source = w.B.TrainBundles(fold, int(seed), w.cfg, S3._NoBank(), 0.0)
        self.runs = []
        self.compactions = 0
        self.costs = np.asarray(self.envs[0].env.costs, np.float64).copy()
        for k in range(n):
            self.reset(k)


# ── start, evaluation ────────────────────────────────────────────────────────────────────────────────────────────
def load_start(fold, seed, root):
    """Stage 3's bc_local_independent actor of (fold, seed) from `root` with its result; checks arm, scope, teacher,
    code identity and weights."""
    torch = S4._torch()
    d = S3.cell_dir(root, START_ARM, fold, seed)
    res = json.loads((d / "result.json").read_text(encoding="utf-8"))
    if (res.get("arm"), res.get("scope"), res.get("teacher"), res.get("fold"), int(res.get("seed", -1))) != \
            (START_ARM, SCOPE, TEACHER, fold, int(seed)):
        raise RuntimeError(f"{d}: not the {START_ARM} ({SCOPE}, {TEACHER}) cell of {fold} s{seed}")
    if res.get("code") != S3.code_identity():
        raise RuntimeError(f"{d}: Stage 3 result written with other code")
    if not (d / "actor.pt").exists():
        raise FileNotFoundError(f"{d / 'actor.pt'}: the starts are gitignored; train them on this PC (--starts)")
    actor = S3.make_actor(seed)
    actor.load_state_dict(torch.load(d / "actor.pt", weights_only=True))
    if S3.weights_sha(actor) != res["weights_sha256"]:
        raise RuntimeError(f"{d / 'actor.pt'}: weights differ from the Stage 3 result")
    return actor, res, d


def evaluate(actor, bundles, fold):
    """Greedy actor on bundles through v3_headroom.play with own-zone features. -> (summary, agreement, goals)."""
    import v3_headroom as HR
    import v3_rules as R
    w = V.world()
    HR._R = R
    holder = {}

    def make(env):
        holder["p"] = S3.BCPolicy(env, w.cfg, fold, TEACHER, SCOPE, actor)
        return holder["p"]

    rows, _, goals = HR.play(make, bundles, fold)
    n = holder["p"].n
    return HR.summary_of(rows), {"agent": n["agent_agree"] / n["agent_ticks"],
                                 "joint_executed": n["joint_agree"] / n["ticks"]}, goals


# ── one cell (v3_stage4.train_cell with the pieces above) ────────────────────────────────────────────────────────
def train_cell(arm_name, fold, seed, out_dir, smoke=False, root_starts=None, heartbeat=None):
    import v3_rules as R
    torch = S4._torch()
    t0 = time.time()
    w = V.world()
    arm = ARMS[arm_name]
    hp = hp_of(smoke, arm_name)
    budget = S4.SMOKE["budget"] if smoke else S4.BUDGET
    warmup = S4.SMOKE["critic_warmup"] if smoke else S4.CRITIC_WARMUP
    T, NE = hp["rollout_len"], hp["n_envs"]
    per = T * NE
    if budget % per:
        raise ValueError(f"the budget must be a multiple of {per}")
    n_upd = budget // per
    hb = heartbeat or (lambda **kw: None)
    bc, start_res, start_dir = load_start(fold, seed, root_starts or start_root())
    if bool(start_res.get("smoke")) != bool(smoke):
        raise RuntimeError(f"{start_dir}: a {'smoke' if start_res.get('smoke') else 'full'} start for a "
                           f"{'smoke' if smoke else 'full'} cell")
    torch.manual_seed(int(seed))
    actor = S4.warm(bc, SCALE)
    start = copy.deepcopy(actor).eval()
    for p in start.parameters():
        p.requires_grad_(False)
    critic = w.C.M.Critic(S4.critic_width(arm.central))
    opt_a = torch.optim.Adam(actor.parameters(), lr=hp["lr"], eps=1e-5)
    opt_c = torch.optim.Adam(critic.parameters(), lr=hp["lr"], eps=1e-5)
    vnorm = w.C.M.ValueNorm()
    gen = torch.Generator().manual_seed(S4.ROLLOUT_SEED + int(seed))
    select = V.dev_bundles(fold, int(seed), S4.SMOKE["select_bundles"] if smoke else w.B.SELECT_BUNDLES)
    score = (V.dev_bundles(fold, int(seed) + V.SCORE_OFFSET, S4.SMOKE["score_bundles"]) if smoke
             else V.score_bundles(fold, seed))
    P_train = S4.fresh_predictor(fold)
    if P_train.sha != R.predictor_of(fold).sha:
        raise RuntimeError("the training predictor's weights differ from the evaluation predictor's")
    vec = Vec(NE, fold, seed, P_train)
    hb(phase="start_eval", update=0)
    s0, ag0, _ = evaluate(actor, select, fold)
    curve = [S4.point(0, 0, s0, ag0)]
    c_target = S4.c_target_of(curve[0])
    states = [copy.deepcopy(actor.state_dict())]
    evals = set(S4.eval_updates(n_upd, hp["n_evals"]))
    lam, ticks, diag = 0.0, 0, []
    for upd in range(1, n_upd + 1):
        frac = (upd - 1) / n_upd
        for o in (opt_a, opt_c):
            for g in o.param_groups:
                g["lr"] = hp["lr"] * (1.0 - frac)
        kl_coef = S4.kl_coef_at(ticks, budget)
        t1 = time.time()
        critic.eval()
        b, cf, finished = S4.collect(actor, vec, T, arm.central, arm.credit == "cf", lam, gen, hp["gamma"], c_target)
        t2 = time.time()
        adv, ret, old, info = S4.advantages(arm.credit, b, cf, critic, vnorm, hp, lam)
        ev = float(1.0 - np.var(ret - old) / max(np.var(ret), 1e-12))
        d = S4.ppo_update(actor, start, critic, opt_a, opt_c, vnorm, b, adv, ret, old, hp, kl_coef, upd > warmup, gen)
        t3 = time.time()
        ticks += per
        eng, cost = float(b["engaged"].sum()), float(b["cost"].sum())
        cpe = cost / eng if eng > 0 else None
        lam_used = lam
        if cpe is not None:
            lam = float(np.clip(lam + S4.LAMBDA_LR * (cpe - c_target), 0.0, S4.LAMBDA_MAX))
        freq = lambda v: (np.bincount(v.reshape(-1), minlength=6) / v.size).tolist()
        diag.append({"update": upd, "ticks": ticks, "lambda": lam_used, "kl_coef": kl_coef, "lr": hp["lr"] * (1 - frac),
                     "actor_trained": upd > warmup, **d, "explained_variance": ev,
                     "rollout_cost_per_engaged": cpe, "rollout_engaged_per_tick": eng / b["engaged"].size,
                     "deviates_from_rule": float((b["act"] != b["teacher"]).mean()),
                     "denied": float((b["act"] != b["exe"]).mean()), "proposed_freq": freq(b["act"]),
                     "train_bundles": len(finished), "mean_reward": float(b["rew"].mean()), **info,
                     "decisions": int(b["act"].size),
                     "encoder_states": len(P_train.nodes), "compactions": vec.compactions,
                     "seconds_rollout": t2 - t1, "seconds_update": t3 - t2})
        hb(phase="train", update=upd, of=n_upd)
        if upd in evals:
            s, ag, _ = evaluate(actor, select, fold)
            curve.append(S4.point(upd, ticks, s, ag))
            states.append(copy.deepcopy(actor.state_dict()))
    chosen, ok = S4.choose(curve, c_target)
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
        problems.append("the start's score differs from its Stage 3 result")
    values = S4.values_of(hp, budget, warmup, SCALE, c_target, ARM_CONFIG[arm_name], S4.critic_width(arm.central))
    values.update({"scope": SCOPE, "teacher": TEACHER, "start_arm": START_ARM})
    res = {"version": VERSION, "arm": arm_name, "arm_spec": asdict(arm), "warm_scale": SCALE, "fold": fold,
           "seed": int(seed), "smoke": bool(smoke), "chosen_update": curve[chosen]["update"],
           "chosen_is_start": chosen == 0,
           "score": {"chosen": sel_sum, "start": st_sum}, "score_agreement_with_rule": {"chosen": sel_ag,
                                                                                        "start": st_ag},
           "goal_commands": {"chosen": sel_goals, "start": st_goals}, "curve": curve,
           "diagnostics": diag, "final_lambda": lam, "n_updates": n_upd, "ticks": ticks,
           "start": {"stage3_dir": str(start_dir.relative_to(HERE)) if start_dir.is_relative_to(HERE) else str(start_dir),
                     "weights_sha256": start_res["weights_sha256"], "stage3_student": start_res["student"]},
           "weights_sha256": S3.weights_sha(actor), "problems": problems,
           "bundles": {"select": len(select), "score": len(score),
                       "select_keys_sha256": w.paths.fingerprint([[x.key.get("runs"), x.key.get("offsets")]
                                                                  for x in select]),
                       "score_keys_sha256": w.paths.fingerprint([[x.key.get("runs"), x.key.get("offsets")]
                                                                 for x in score])},
           "training_runs": sorted({r for rr in vec.runs for r in rr}), "code": code_identity(),
           "encoders": R.encoder_ids(), "torch": torch.__version__, "numpy": np.__version__,
           "values": values, "seconds": time.time() - t0}
    (out_dir / "result.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res


# ── parallel runs ────────────────────────────────────────────────────────────────────────────────────────────────
def _init_worker():
    V.load(DATASET)
    S4._torch()


def _job_start(job):
    fold, seed, out, smoke = job
    r = S3.run_cell(START_ARM, fold, seed, Path(out), smoke)
    return fold, seed, r["seconds"], r["agreement"]["agent"]


def _job(job):
    arm, fold, seed, out, smoke, root_starts = job
    r = train_cell(arm, fold, seed, Path(out), smoke, Path(root_starts))
    return arm, fold, seed, r["seconds"], r["chosen_update"], S4.val(r["score"]["chosen"], "E1"), \
        S4.val(r["score"]["start"], "E1"), r["problems"]


def cell_dir(root, arm, fold, seed):
    return Path(root) / "cells" / arm / fold / f"s{seed}"


def _pool(fn, jobs, workers, show):
    t0 = time.time()
    if workers <= 1:
        for k, j in enumerate(jobs, 1):
            show(k, fn(j), t0)
        return
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker) as ex:
        futs = [ex.submit(fn, j) for j in jobs]
        for k, fu in enumerate(as_completed(futs), 1):
            show(k, fu.result(), t0)


def run_starts(folds, seeds, workers, root, smoke=False):
    """Stage 3's run_cell(bc_local_independent) for every missing (fold, seed) into root."""
    now, jobs = S3.code_identity(), []
    for s in seeds:
        for f in folds:
            d = S3.cell_dir(root, START_ARM, f, s)
            p = d / "result.json"
            if p.exists() and not smoke:
                if json.loads(p.read_text(encoding="utf-8")).get("code") == now and (d / "actor.pt").exists():
                    continue
            jobs.append((f, s, str(d), smoke))
    print(f"{len(jobs)} starts to train ({len(folds) * len(seeds) - len(jobs)} already done)", flush=True)
    _pool(_job_start, jobs, workers, lambda k, r, t0: print(
        f"[{k}/{len(jobs)}] {START_ARM} {r[0]} s{r[1]}: {r[2]:.0f}s, agreement {r[3]:.4f} ({time.time() - t0:.0f}s)",
        flush=True))


def start_gate(root, folds, seeds, reference=None):
    """Stage 3's gate for the starts (student within GATE_TOLERANCE of the rule on every endpoint, each cell) and, as
    a regression, the rule's own score against the tracked cell of another computer (`reference`, results/stage3)."""
    out = {"cells": 0, "exact": 0, "within": 0, "agreement_min": None, "rule_equal_reference": 0,
           "reference_cells": 0, "problems": []}
    ags = []
    for f in folds:
        for s in seeds:
            p = S3.cell_dir(root, START_ARM, f, s) / "result.json"
            if not p.exists():
                out["problems"].append(f"missing start {f} s{s}")
                continue
            r = json.loads(p.read_text(encoding="utf-8"))
            out["cells"] += 1
            ags.append(r["agreement"]["agent"])
            st, te = r["student"], r["teacher_summary"]
            out["exact"] += int(st == te)
            ok = True
            for m in METRICS:
                a, b = S4.val(st, m), S4.val(te, m)
                if a is None or b is None:
                    ok = ok and a == b
                    continue
                if BETTER[m] * (a - b) < -S3.GATE_TOLERANCE * abs(b):
                    ok = False
            out["within"] += int(ok)
            if not ok:
                out["problems"].append(f"start {f} s{s} is not within {S3.GATE_TOLERANCE:.0%} of its rule")
            if reference is not None:
                q = S3.cell_dir(reference, START_ARM, f, s) / "result.json"
                if q.exists():
                    out["reference_cells"] += 1
                    out["rule_equal_reference"] += int(json.loads(q.read_text(encoding="utf-8"))["teacher_summary"] == te)
    out["agreement_min"] = min(ags) if ags else None
    out["passed"] = out["cells"] == len(folds) * len(seeds) and out["within"] == out["cells"] and out["cells"] > 0
    if out["reference_cells"] and out["rule_equal_reference"] != out["reference_cells"]:
        rel = Path(reference).relative_to(HERE) if Path(reference).is_relative_to(HERE) else reference
        out["problems"].append(f"the rule's score differs from {rel} in "
                               f"{out['reference_cells'] - out['rule_equal_reference']} cells (other bundles or code?)")
        out["passed"] = False
    return out


def run_all(arms, folds, seeds, workers, root, root_starts, smoke=False):
    jobs, now, total = [], code_identity(), 0
    for arm in arms:
        for f in folds:
            for s in seeds:
                total += 1
                d = cell_dir(root, arm, f, s)
                p = d / "result.json"
                if p.exists() and not smoke:
                    if json.loads(p.read_text(encoding="utf-8")).get("code") == now and (d / "actor.pt").exists():
                        continue
                jobs.append((arm, f, s, str(d), smoke, str(root_starts)))
    print(f"{len(jobs)} cells to run ({total - len(jobs)} already done)", flush=True)
    if not jobs:
        return
    jobs.sort(key=lambda j: (j[2], j[1], j[0]))       # seed first: a run that stops early keeps whole seeds
    _pool(_job, jobs, workers, lambda k, r, t0: print(
        f"[{k}/{len(jobs)}] {r[0]} {r[1]} s{r[2]}: {r[3]:.0f}s, chosen update {r[4]}, E1 {r[5]:.3f} (start {r[6]:.3f})"
        f"{' PROBLEM ' + '; '.join(r[7]) if r[7] else ''} ({time.time() - t0:.0f}s)", flush=True))


# ── report ───────────────────────────────────────────────────────────────────────────────────────────────────────
def _training(cells):
    """Mean over cells of the last tenth of the updates (critic and credit diagnostics)."""
    keys = ("explained_variance", "share_nonzero_credit", "mean_abs_value_part", "mean_abs_team_credit", "lambda",
            "deviates_from_rule")
    out = {}
    for k in keys:
        v = []
        for c in cells:
            d = c["diagnostics"]
            tail = d[-max(1, len(d) // 10):]
            x = [r[k] for r in tail if r.get(k) is not None]
            if x:
                v.append(float(np.mean(x)))
        out[k] = float(np.mean(v)) if v else None
    share = []
    for c in cells:
        d = c["diagnostics"]
        tail = d[-max(1, len(d) // 10):]
        share.append(np.mean([r["branches_with_value"] / r["decisions"] for r in tail]))
    out["critic_enters_credit"] = float(np.mean(share)) if share else None
    return out


def report(root, root_starts, folds=None, seeds=None, arms=None, team_root=None):
    import v3_headroom as HR
    w = V.world()
    folds = tuple(folds or w.dev_folds)
    seeds = tuple(seeds or SEEDS)
    arms = tuple(arms or ARMS)
    now = code_identity()
    out = {"version": VERSION, "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "folds": folds, "seeds": seeds,
           "scope": SCOPE, "start_rule": TEACHER, "arms": {}, "questions": {}, "credit": {}, "reference": {},
           "minimum": {}, "problems": []}
    out["start_gate"] = start_gate(root_starts, folds, seeds, V.RESULTS / "stage3")
    out["problems"] += out["start_gate"]["problems"]
    per, score_keys = {}, {}
    for arm in arms:
        cells = {}
        for f in folds:
            for s in seeds:
                p = cell_dir(root, arm, f, s) / "result.json"
                if not p.exists():
                    out["problems"].append(f"missing {arm} {f} s{s}")
                    continue
                r = json.loads(p.read_text(encoding="utf-8"))
                if r["code"] != now:
                    out["problems"].append(f"{arm} {f} s{s}: written with other code")
                out["problems"] += [f"{arm} {f} s{s}: {x}" for x in r.get("problems", [])]
                cells.setdefault(f, {})[s] = r
                score_keys[(f, s)] = r["bundles"]["score_keys_sha256"]
        if not cells:
            continue
        per[arm] = {f: {s: c["score"]["chosen"] for s, c in v.items()} for f, v in cells.items()}
        per.setdefault("start", {f: {s: c["score"]["start"] for s, c in v.items()} for f, v in cells.items()})
        flat = [c for v in cells.values() for c in v.values()]
        out["arms"][arm] = {"spec": asdict(ARMS[arm]), "config": ARM_CONFIG[arm], "cells": len(flat),
                            "levels": {m: HR.level(per[arm], m) for m in METRICS},
                            "vs_start": {m: HR.contrast(per[arm], per["start"], m) for m in METRICS},
                            "chosen_is_start": sum(c["chosen_is_start"] for c in flat),
                            "chosen_last_update": sum(c["chosen_update"] == c["n_updates"] for c in flat),
                            "training": _training(flat),
                            "minutes_mean": float(np.mean([c["seconds"] for c in flat]) / 60)}
    if "start" in per:
        out["start_levels"] = {m: HR.level(per["start"], m) for m in METRICS}
    for group, pairs in (("questions", QUESTIONS), ("credit", CREDIT)):
        for a_, b_ in pairs:
            if a_ in per and b_ in per:
                k = f"{a_} - {b_}"
                out[group][k] = {m: HR.contrast(per[a_], per[b_], m) for m in METRICS}
                if group == "questions":
                    ref = out["arms"][b_]["levels"]
                    out["minimum"][k] = {m: S4.reaches_minimum(out[group][k][m], m, ref[m]) for m in METRICS}
    # references (development data; other starts): comparator (a) and Stage 4 0.3's team-console cells
    try:
        ca = S4.comparator_a(folds, seeds)
        if ca and per:
            bad = sorted(k for k, v in score_keys.items() if ca["bundle_keys"].get(k) != {v})
            if bad:
                out["problems"].append(f"comparator (a) was scored on other bundles for {bad[:3]}")
                ca = None
        if ca:
            out["reference"]["comparator (a)"] = {"rule": ca["rule"], "levels": ca["levels"],
                                                  "contrasts": {a_: {m: HR.contrast(per[a_], ca["summaries"], m)
                                                                     for m in METRICS} for a_ in per if a_ != "start"}}
    except Exception as ex:  # reference only
        out["problems"].append(f"comparator (a) not read: {ex}")
    if team_root is not None and Path(team_root).exists():
        team = {}
        for arm in ("mappo_cf", "ippo", "ippo_cf"):
            c = {}
            for f in folds:
                for s in seeds:
                    p = S4.cell_dir(team_root, arm, SCALE, f, s) / "result.json"
                    if p.exists():
                        r = json.loads(p.read_text(encoding="utf-8"))
                        if r["bundles"]["score_keys_sha256"] == score_keys.get((f, s)):
                            c.setdefault(f, {})[s] = r["score"]["chosen"]
            if sum(len(v) for v in c.values()) == len(folds) * len(seeds):
                team[arm] = c
        out["reference"]["team_console_0.3"] = {
            "root": str(Path(team_root).relative_to(HERE)) if Path(team_root).is_relative_to(HERE) else str(team_root),
            "levels": {a_: {m: HR.level(v, m) for m in METRICS} for a_, v in team.items()},
            "own_zone_minus_team": {a_: {m: HR.contrast(per[a_], team[a_], m) for m in METRICS}
                                    for a_ in team if a_ in per}}
    root.mkdir(parents=True, exist_ok=True)
    (root / "STAGE4C.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    write_md(out, root / "STAGE4C.md")
    return out


def write_md(o, path):
    f, ci = S4._f, S4._ci
    L = [f"# EEMARL v3 Stage 4C: own-zone actors ({o['version']})", "",
         f"Written {o['written']}. **Development data** (folds {', '.join(o['folds'])}, seeds "
         f"{', '.join(map(str, o['seeds']))}; score bundles = Stage 4's). Every actor sees its own zone only; start = "
         f"BC of `{o['start_rule']}` (own-zone features), the same in every arm; Stage 4 0.3's values.", "",
         "## Start (Stage 3's gate)", ""]
    g = o["start_gate"]
    L.append(f"{g['cells']} starts; within {S3.GATE_TOLERANCE:.0%} of the rule: {g['within']}; exactly the rule: "
             f"{g['exact']}; lowest agreement {f(g['agreement_min'], 4)}; the rule's score equals results/stage3 "
             f"(PC 1) in {g['rule_equal_reference']}/{g['reference_cells']} cells. **Gate "
             f"{'PASS' if g.get('passed') else 'FAIL'}**.")
    L += ["", "## Levels (chosen checkpoints)", "", "| Arm | critic | credit | config | E1 | P1 | depth | cost per engaged "
          "| chosen = start | chosen = last |", "|---|---|---|---|---|---|---|---|---|---|"]
    if o.get("start_levels"):
        L.append("| start | – | – | – | " + " | ".join(f(o["start_levels"][m]) for m in METRICS) + " | – | – |")
    for a, r in o["arms"].items():
        L.append(f"| {a} | {r['spec']['critic']} | {r['spec']['credit']} | {r['config']} | "
                 + " | ".join(f(r["levels"][m]) for m in METRICS)
                 + f" | {r['chosen_is_start']}/{r['cells']} | {r['chosen_last_update']}/{r['cells']} |")
    L += ["", "## What the central critic adds (paired: mean [95% CI] (folds better))", "",
          "| Contrast | E1 | P1 | depth | cost per engaged |", "|---|---|---|---|---|"]
    for k, c in o["questions"].items():
        L.append(f"| {k} | " + " | ".join(ci(c[m]) for m in METRICS) + " |")
    if o["minimum"]:
        L += ["", "Provisional minima (PLAN 7: E1 +0.5, depth +0.5, P1 +0.03, cost -5%) against the local-critic arm:", ""]
        for k, v in o["minimum"].items():
            L.append(f"- {k}: " + ", ".join(f"{m} {'yes' if x else ('no' if x is not None else '–')}"
                                            for m, x in v.items()))
    L += ["", "## What the credit rule adds (also C10 vs C00)", "", "| Contrast | E1 | P1 | depth | cost per engaged |",
          "|---|---|---|---|---|"]
    for k, c in o["credit"].items():
        L.append(f"| {k} | " + " | ".join(ci(c[m]) for m in METRICS) + " |")
    L += ["", "## Each arm against the start", "", "| Arm | E1 | P1 | depth | cost per engaged |", "|---|---|---|---|---|"]
    for a, r in o["arms"].items():
        L.append(f"| {a} | " + " | ".join(ci(r["vs_start"][m]) for m in METRICS) + " |")
    L += ["", "## Training diagnostics (last tenth of the updates, mean over cells)", "",
          "| Arm | explained variance | critic enters the credit (share of decisions) | mean abs value part | "
          "mean abs team credit | lambda |", "|---|---|---|---|---|---|"]
    for a, r in o["arms"].items():
        t = r["training"]
        L.append(f"| {a} | {f(t['explained_variance'])} | {f(t['critic_enters_credit'])} | "
                 f"{f(t['mean_abs_value_part'])} | {f(t['mean_abs_team_credit'])} | {f(t['lambda'])} |")
    ref = o["reference"]
    if "comparator (a)" in ref or (ref.get("team_console_0.3") or {}).get("own_zone_minus_team"):
        L += ["", "## References (other starts: descriptive only)", ""]
        if "comparator (a)" in ref:
            ca = ref["comparator (a)"]
            L += [f"Comparator (a) `{ca['rule']}` (a joint rule: not reachable from own-zone features): "
                  + ", ".join(f"{m} {f(ca['levels'][m])}" for m in METRICS) + ".", "",
                  "| Arm - comparator (a) | E1 | P1 | depth | cost per engaged |", "|---|---|---|---|---|"]
            for a, c in ca["contrasts"].items():
                L.append(f"| {a} | " + " | ".join(ci(c[m]) for m in METRICS) + " |")
        tc = ref.get("team_console_0.3")
        if tc and tc["own_zone_minus_team"]:
            L += ["", f"Own zone (4C) - team console (Stage 4 0.3, {tc['root']}; start = BC of comparator (a)):", "",
                  "| Arm | E1 | P1 | depth | cost per engaged |", "|---|---|---|---|---|"]
            for a, c in tc["own_zone_minus_team"].items():
                L.append(f"| {a} | " + " | ".join(ci(c[m]) for m in METRICS) + " |")
    L += ["", "Problems: " + ("; ".join(o["problems"]) if o["problems"] else "none")]
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


# ── smoke ────────────────────────────────────────────────────────────────────────────────────────────────────────
def smoke(arms, folds, seeds):
    tmp = Path(tempfile.mkdtemp(prefix="v3_stage4c_smoke_"))
    try:
        run_starts(folds, seeds, 1, tmp / "start", smoke=True)
        run_all(arms, folds, seeds, 1, tmp, tmp / "start", smoke=True)
        for arm in arms:
            for f in folds:
                for s in seeds:
                    r = json.loads((cell_dir(tmp, arm, f, s) / "result.json").read_text(encoding="utf-8"))
                    if r["problems"]:
                        raise RuntimeError(f"smoke {arm} {f} s{s}: {r['problems']}")
                    print(f"SMOKE {arm} {f} s{s}: chosen update {r['chosen_update']}, E1 chosen "
                          f"{S4.val(r['score']['chosen'], 'E1'):.3f} start {S4.val(r['score']['start'], 'E1'):.3f}, "
                          f"lambda {r['final_lambda']:.3f}, {r['seconds']:.0f}s")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("SMOKE PASS")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--arms", nargs="*", default=list(ARMS))
    ap.add_argument("--folds", nargs="*", default=None)
    ap.add_argument("--seeds", nargs="*", type=int, default=None)
    ap.add_argument("--tag", default="", help="results/stage3_local_<tag> and results/stage4c_<tag>")
    ap.add_argument("--starts", action="store_true", help="train the BC starts (and check their gate) only")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args(argv)
    if a.tag and not all(ch.isalnum() or ch in "-_" for ch in a.tag):
        raise SystemExit("tag: letters, digits, - and _ only")
    V.load(DATASET)
    S4._torch()
    for arm in a.arms:
        if arm not in ARMS:
            raise SystemExit(f"unknown arm {arm}; arms: {list(ARMS)}")
    w = V.world()
    if a.smoke:
        smoke(a.arms, a.folds or S4.SMOKE["folds"], a.seeds or S4.SMOKE["seeds"])
        return 0
    for f in a.folds or ():
        if f not in w.dev_folds:
            raise SystemExit(f"Stage 4C uses the development folds {w.dev_folds} only")
    folds, seeds = tuple(a.folds or w.dev_folds), tuple(a.seeds or SEEDS)
    rs, out = start_root(a.tag), out_root(a.tag)
    team = V.RESULTS / ("stage4_v03" + (f"_{a.tag}" if a.tag else ""))
    if a.report:
        o = report(out, rs, folds, seeds, a.arms, team)
        print(f"STAGE4C report written; problems: {o['problems'] or 'none'}")
        return 0
    if a.starts:
        run_starts(folds, seeds, a.workers, rs)
        g = start_gate(rs, folds, seeds, V.RESULTS / "stage3")
        (rs / "START_GATE.json").write_text(json.dumps(g, indent=1), encoding="utf-8")
        print(f"START GATE {'PASS' if g['passed'] else 'FAIL'}: {g['within']}/{g['cells']} within, {g['exact']} exact, "
              f"rule = PC 1 in {g['rule_equal_reference']}/{g['reference_cells']}; problems: {g['problems'] or 'none'}")
        return 0 if g["passed"] else 2
    g = start_gate(rs, folds, seeds, V.RESULTS / "stage3")
    if not g["passed"]:
        raise SystemExit(f"the starts in {rs} do not pass their gate ({g['problems']}): run --starts first")
    run_all(a.arms, folds, seeds, a.workers, out, rs)
    o = report(out, rs, folds, seeds, a.arms, team)
    print(f"STAGE4C report written; problems: {o['problems'] or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
