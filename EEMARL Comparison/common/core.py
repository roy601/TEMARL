# -*- coding: utf-8 -*-
"""Shared machinery for every adapted baseline (ADDENDUM_1.1_COMPARATORS.md).

EEMARL is imported READ-ONLY from the sibling folder `EEMARL v.1`. Nothing here writes into that folder, and no
file of this folder is part of EEMARL's execution-code identity (tests/test_common.py checks both).

A method module provides:
    NAME, VERSION, HP, CODE_FILES (its own source files, relative to this folder)
    train(ctx) -> {"policy": deployable policy(env) -> joint action, "best_step", "best_validation",
                   "curve", "episodes", "params": {name: np.ndarray}, "extra": dict}
where `ctx` is a TrainContext (below). `ctx.check(step, policy)` must be called whenever the training step
counter reaches a validation point; it applies EEMARL's selection rule.
"""
from __future__ import annotations

import io
import json
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional

import numpy as np

HERE = Path(__file__).resolve().parents[1]            # "EEMARL Comparison"
EEMARL_ROOT = HERE.parent / "EEMARL v.1"
if str(EEMARL_ROOT) not in sys.path:
    sys.path.insert(0, str(EEMARL_ROOT))

from eemarl import cells, paths                        # noqa: E402  (read-only use)
from eemarl.envs.env import E, EEMARLEnv               # noqa: E402
from eemarl.marl import evaluate as EV                 # noqa: E402
from eemarl.marl import trainer                        # noqa: E402
from eemarl.metrics import compute as MC               # noqa: E402
from eemarl.metrics import trace as TR                 # noqa: E402

RESULTS = HERE / "results"
ENV_STEPS = cells.ENV_STEPS                            # 2,000,000 requested -> 1,998,848 achieved
REPEATS, MAX_STEPS = cells.REPEATS, cells.MAX_STEPS
# Files every cell's result depends on. The runner (run_comparison.py) is NOT included: it only lists methods and
# calls run_cell with the defaults defined here, so registering a new method must not change (and so unfreeze or
# un-complete) the cells of methods already frozen.
COMMON_FILES = ("common/core.py",)


# ----------------------------------------------------------------------------------------------- budget
def budget(env_steps: int = ENV_STEPS):
    """(achieved environment steps, validation points in environment steps), exactly EEMARL's schedule:
    n_updates = env_steps // 4096; checks at updates round(n_updates * k / n_evals), k = 1..n_evals."""
    hp = trainer.HP
    n_updates, achieved = trainer.budget(env_steps, hp)
    per_update = hp["rollout_len"] * hp["n_envs"]
    upd = sorted({int(round(n_updates * k / hp["n_evals"])) for k in range(1, hp["n_evals"] + 1)})
    return achieved, [u * per_update for u in upd if u > 0]


def select_key(summary: dict):
    """EEMARL's checkpoint key (trainer._key): validation E1, then P1 (None ranks lowest); strict '>' keeps the
    earliest check on ties."""
    return (summary["E1"], summary["P1"] if summary["P1"] is not None else -np.inf)


# ----------------------------------------------------------------------------------------------- identities
def eemarl_identity() -> str:
    return paths.execution_code_identity()


def code_identity(method) -> str:
    """Line-ending-independent hash of the shared files and the method's own files."""
    files = list(COMMON_FILES) + list(method.CODE_FILES)
    return paths.fingerprint({f: paths.sha_lf(HERE / f) for f in sorted(files)})


# ----------------------------------------------------------------------------------------------- context
@dataclass
class TrainContext:
    fold: dict
    seed: int
    cfg: object
    rules: object
    train_runs: list
    val_specs: list
    env_steps: int
    checks: List[int]
    curve: list = field(default_factory=list)
    best: dict = field(default_factory=lambda: {"key": None, "step": 0, "summary": None, "payload": None})

    def env(self) -> EEMARLEnv:
        """A training environment: EEMARL primary rules, future sealed."""
        e = EEMARLEnv(self.cfg, MAX_STEPS, self.rules)
        e.future_sealed = True
        return e

    def pool(self):
        """EEMARL's training-run sampler with EEMARL's seed (trainer.train: 900,000 + seed)."""
        return E.ReplayPool(self.train_runs, seed=900_000 + self.seed, meta=E.scenario_metadata(self.cfg.goals))

    def validate(self, policy) -> dict:
        rows, _ = EV.evaluate(None, self.val_specs, None, self.cfg, MAX_STEPS, self.rules, policy=policy)
        return EV.summarise(rows)

    def check(self, step: int, policy, payload, episodes: int = 0):
        """Validation at an EEMARL check point; keeps `payload` (a deep copy is the caller's job) when the
        validation key strictly improves."""
        s = self.validate(policy)
        self.curve.append({"env_steps": int(step), "episodes": int(episodes), "val_E1": s["E1"], "val_P1": s["P1"],
                           "val_exposed": s["exposed"], "val_cost": s["cost"]})
        if self.best["key"] is None or select_key(s) > self.best["key"]:
            self.best = {"key": select_key(s), "step": int(step), "summary": s, "payload": payload}
        return s


def make_context(fold, seed, env_steps=ENV_STEPS, repeats=REPEATS) -> TrainContext:
    cfg, rules = cells.config()
    achieved, checks = budget(env_steps)
    va, _ = cells.eval_specs(fold, "val", seed, repeats, cfg)
    return TrainContext(fold=fold, seed=seed, cfg=cfg, rules=rules, train_runs=list(cells.P.runs(fold, "train")),
                        val_specs=va, env_steps=achieved, checks=checks)


# ----------------------------------------------------------------------------------------------- cells
def cell_dir(method, fold_id: str, seed: int, out: Optional[Path] = None) -> Path:
    return (out or RESULTS) / method.NAME / "cells" / fold_id / f"s{seed}"


def run_identity(method, ctx: TrainContext, repeats: int) -> str:
    return paths.fingerprint({"method": method.NAME, "version": method.VERSION, "hp": dict(method.HP),
                              "seed": int(ctx.seed), "env_steps": int(ctx.env_steps), "checks": list(ctx.checks),
                              "env_config": ctx.cfg.to_dict(), "rules": ctx.rules.to_dict(),
                              "train_runs": list(ctx.train_runs), "validation_specs": list(ctx.val_specs),
                              "repeats": int(repeats), "max_steps": MAX_STEPS,
                              "eemarl_code": eemarl_identity(), "comparator_code": code_identity(method)})


def _header(method, fold, seed, split, cfg, rules):
    """EEMARL's trace header fields (cells._header), with the comparator's name and version."""
    return {"dataset": "CAM-LDS", "fold": fold["fold"], "family": fold["family"], "arm": f"adapted_{method.NAME}",
            "learner": method.NAME, "fusion": None, "seed": seed, "split": split, "condition": "dynamic",
            "encoder_checkpoint_sha256": None, "k_capacity": cfg.k_capacity, "env_config": cfg.to_dict(),
            "rules": rules.to_dict(), "device": "cpu", "eemarl_version": cells.VERSION,
            "comparator_version": method.VERSION}


def run_cell(method, fold, seed, out=None, env_steps=ENV_STEPS, repeats=REPEATS, test=True) -> dict:
    """Train one (method, fold, seed) cell, re-evaluate the selected policy on validation with traces (must
    reproduce the selection), seal the test outputs unread, write result.json last."""
    t0 = time.time()
    ctx = make_context(fold, seed, env_steps, repeats)
    identity = run_identity(method, ctx, repeats)
    res = method.train(ctx)
    dest = cell_dir(method, fold["fold"], seed, out)
    dest.mkdir(parents=True, exist_ok=True)
    policy = res["policy"]

    va, va_lab = cells.eval_specs(fold, "val", seed, repeats, ctx.cfg)
    rows_v, tr_v = EV.evaluate(None, va, None, ctx.cfg, MAX_STEPS, ctx.rules, policy=policy, labels=va_lab,
                               header=_header(method, fold, seed, "val", ctx.cfg, ctx.rules), trace=True)
    s_v = EV.summarise(rows_v)
    if (s_v["E1"], s_v["P1"]) != (res["best_validation"]["E1"], res["best_validation"]["P1"]):
        raise RuntimeError(f"{dest}: traced validation does not reproduce the selected policy")
    hashes = {"trace_val_dynamic": TR.save(tr_v, dest / "traces" / "val_dynamic.npz")}
    saved = TR.load(dest / "traces" / "val_dynamic.npz")          # EEMARL's checks on the saved trace
    replayed = TR.replay_check(saved, va, ctx.cfg, ctx.rules, MAX_STEPS)
    e1_trace = float(np.mean([r["engaged"] for r in MC.episode_counts(saved)]))
    if abs(e1_trace - s_v["E1"]) > 1e-12:
        raise RuntimeError(f"{dest}: E1 from the saved trace differs from the validation E1")

    for name, arr in res["params"].items():
        buf = io.BytesIO()
        np.save(buf, np.asarray(arr), allow_pickle=False)
        paths.write_bytes(dest / f"{name}.npy", buf.getvalue())
        hashes[f"{name}_npy"] = paths.sha_bytes(buf.getvalue())

    sealed_sha = test_specs_sha = None
    if test:
        te, te_lab = cells.eval_specs(fold, "test", seed, repeats, ctx.cfg)
        test_specs_sha = paths.fingerprint(te)
        rows_t, tr_t = EV.evaluate(None, te, None, ctx.cfg, MAX_STEPS, ctx.rules, policy=policy, labels=te_lab,
                                   header=_header(method, fold, seed, "test", ctx.cfg, ctx.rules), trace=True)
        blob = json.dumps(paths._clean({"summary": EV.summarise(rows_t), "rows": rows_t, "labels": te_lab}),
                          sort_keys=True).encode("utf-8")
        paths.write_bytes(dest / "sealed_test.json", blob)      # never read before the joint opening
        sealed_sha = paths.sha_bytes(blob)
        hashes["trace_test_dynamic"] = TR.save(tr_t, dest / "traces" / "test_dynamic.npz")

    act = tr_v["act"].astype(np.int64)
    rec = {"method": f"adapted_{method.NAME}", "version": method.VERSION, "fold": fold["fold"],
           "family": fold["family"], "seed": seed, "test_runs": fold["test_runs"], "hp": dict(method.HP),
           "env_steps": int(env_steps), "env_steps_achieved": int(ctx.env_steps), "checks": ctx.checks,
           "run_identity_sha256": identity, "eemarl_code_identity": eemarl_identity(),
           "comparator_code_identity": code_identity(method), "eval_repeats": repeats,
           "val_seed": cells.VAL_SEED + seed, "test_seed": cells.TEST_SEED + seed,
           "env_config": ctx.cfg.to_dict(), "rules": ctx.rules.to_dict(),
           "curve": ctx.curve, "best_step": res["best_step"], "best_validation": res["best_validation"],
           "training_episodes": res["episodes"], "extra": res.get("extra", {}),
           "validation_actions": {"action_freq": (np.bincount(act.reshape(-1), minlength=E.N_ACTIONS)
                                                  / max(act.size, 1)).tolist(),
                                  "distinct_joint_actions": len({tuple(a) for a in act})},
           "val_specs_sha256": paths.fingerprint(va), "test_specs_sha256": test_specs_sha,
           "val_trace_steps_replayed": int(replayed),
           "hashes": hashes, "sealed_test_sha256": sealed_sha, "wall_seconds": time.time() - t0,
           "software": paths.software()}
    paths.write_json(dest / "result.json", rec)
    return rec


def cell_complete(method, fold, seed, out=None, env_steps=ENV_STEPS, repeats=REPEATS) -> bool:
    """Counted only if result.json exists, carries the identity expected NOW (same code, EEMARL code, data,
    settings), and the sealed test file is present with its recorded hash."""
    dest = cell_dir(method, fold["fold"], seed, out)
    p = dest / "result.json"
    if not p.exists():
        return False
    try:
        r = paths.read_json(p)
    except (OSError, ValueError):
        return False
    ctx = make_context(fold, seed, env_steps, repeats)
    if r.get("run_identity_sha256") != run_identity(method, ctx, repeats) or not r.get("sealed_test_sha256"):
        return False
    st = dest / "sealed_test.json"
    return st.exists() and paths.sha_file(st) == r["sealed_test_sha256"]


# ----------------------------------------------------------------------------------------------- freeze
FREEZE = HERE / "FREEZE_COMPARATORS.json"


def freeze_method(method, approved_on: str) -> dict:
    """Add one method to FREEZE_COMPARATORS.json (user's decision, before that method's production cells).
    A frozen method is never re-frozen; the addendum and EEMARL's code identity must equal those recorded."""
    rec = paths.read_json(FREEZE) if FREEZE.exists() else {
        "addendum_sha256": paths.sha_lf(HERE / "ADDENDUM_1.1_COMPARATORS.md"),
        "eemarl_code_identity": eemarl_identity(), "methods": {}}
    if rec["addendum_sha256"] != paths.sha_lf(HERE / "ADDENDUM_1.1_COMPARATORS.md"):
        raise SystemExit("ADDENDUM_1.1_COMPARATORS.md changed since the first freeze: write a new addendum version")
    if rec["eemarl_code_identity"] != eemarl_identity():
        raise SystemExit("EEMARL code differs from the code recorded at the first comparator freeze")
    if method.NAME in rec["methods"]:
        raise SystemExit(f"adapted {method.NAME} is already frozen; a change needs a new addendum version")
    rec["methods"][method.NAME] = {"version": method.VERSION, "code_identity": code_identity(method),
                                   "approved_on": approved_on}
    paths.write_json(FREEZE, rec)
    return rec


def require_freeze(method):
    """Production cells run only on frozen comparator code and the frozen EEMARL code."""
    if not FREEZE.exists():
        raise SystemExit(f"adapted {method.NAME} is not frozen: run `run_comparison.py freeze --method <key> "
                         "--approved-on YYYY-MM-DD` (user's decision) first")
    fz = paths.read_json(FREEZE)
    if fz["eemarl_code_identity"] != eemarl_identity():
        raise SystemExit("EEMARL code differs from the code frozen with the comparators")
    m = fz["methods"].get(method.NAME)
    if m is None or m["code_identity"] != code_identity(method) or m["version"] != method.VERSION:
        raise SystemExit(f"adapted {method.NAME}: code differs from the frozen code (or the method was not frozen)")
    if fz["addendum_sha256"] != paths.sha_lf(HERE / "ADDENDUM_1.1_COMPARATORS.md"):
        raise SystemExit("ADDENDUM_1.1_COMPARATORS.md changed after the freeze")
