# -*- coding: utf-8 -*-
"""Shared test fixtures. Importing this puts `EEMARL v.1` on sys.path and loads frozen D1.0 (CAM-LDS)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eemarl import paths  # noqa: E402

R = paths.load_camlds()
E = R.env
P = R.P


def cfg():
    return R.setting(None)[0]


def folds():
    return P.ordered_folds("frozen")


def all_runs():
    """Every recorded CAM-LDS run once (code-equivalence checks only; no metric is computed on them)."""
    out = {}
    for f in folds():
        for split in ("train", "val", "test"):
            for r in P.runs(f, split):
                out[r["id"]] = r
    return [out[k] for k in sorted(out)]


def specs(runs, seed, repeats=1):
    return R.specs(runs, seed, repeats, cfg())


SMOKE = paths.RESULTS / "smoke"
TINY_HP = None


def tiny_hp(n_evals=2):
    """A few-second training configuration for tests (D1.0 HP with a tiny rollout)."""
    from eemarl.marl import trainer
    hp = dict(trainer.HP)
    hp.update(n_envs=4, rollout_len=16, ppo_epochs=2, n_evals=n_evals)
    return hp


def fold0():
    return folds()[0]


def smoke_encoder(arch="allpos"):
    """A REAL encoder trained here on fold 0's training windows with a 128-update cap (labelled SMOKE in its
    record). Cached under results/smoke/. Never a protocol encoder."""
    from eemarl.encoders import registry
    f = fold0()
    rp = registry.record_path(arch, f["fold"], 0, SMOKE / "encoders")
    if not rp.exists():
        registry.adopt(arch, f, 0, "cpu", train_missing=True, out_root=SMOKE / "encoders",
                       train_root=SMOKE / "encoders_trained", max_updates=128)
    return registry.load(arch, f, 0, "cpu", out_root=SMOKE / "encoders")


_TRAINED = {}


def tiny_train(arm_name, env_steps=4 * 16 * 6, seed=0):
    """Train one arm for a few updates on fold 0 (cached per process)."""
    from eemarl import arms
    from eemarl.marl import trainer
    if (arm_name, env_steps, seed) not in _TRAINED:
        arm = arms.get(arm_name)
        enc = smoke_encoder(arm.encoder)[0] if arm.encoder else None
        f = fold0()
        va = specs(P.runs(f, "val"), R.VAL_SEED + seed, 2)
        _TRAINED[(arm_name, env_steps, seed)] = trainer.train(arm, enc, cfg(), P.runs(f, "train"), va, seed,
                                                              env_steps, R.data.W, hp=tiny_hp())
    return _TRAINED[(arm_name, env_steps, seed)]
