# -*- coding: utf-8 -*-
"""One cell of the concurrent coordination pilot (arm, fold, seed): train, final evaluation, saved rows, checks.

This file is part of the scientific identity (it decides the final evaluation and the saved rows). The command
line, worker pool, logs and progress lines are in pilot.py and pool.py and are NOT part of the identity.

Saved per cell (results/cells/<arm>/<fold>/s<seed>/):
  result.json          identity, training curve, checkpoint choice, untrained check, final summaries, hashes
  rows_<setting>.json.gz   one row per evaluated bundle (key, bundle totals, one record per stream)
  actor.pt             selected actor (local only, not committed; its SHA-256 is in result.json)
"""
from __future__ import annotations

import gzip
import json
import math
import time
from pathlib import Path

import numpy as np
import torch

import bundles as B
import evaluate as EV
import train as TR
from adapter import ENV_FIELDS, STREAM_FIELDS
from common import HERE, N_SLOTS, S, arms, cells, paths
from eemarl import device as DEV
from eemarl.encoders import registry

PILOT = "EEMARL v2 concurrent coordination pilot 0.1 (2026-12-19)"
FOLDS = ("S2", "S3", "S6")
SEEDS = (0, 1, 2, 3, 4)
ARMS = ("allpos_MAPPO", "allpos_IPPO", "NoHistory_MAPPO", "NoHistory_IPPO")
FINAL_REPEATS = 10                       # x 3 pairs x 17 schedules = 510 bundles per setting
SETTINGS = tuple(S.SETTINGS)             # primary first, then the three sensitivity settings
RESULTS = HERE / "results"
PRODUCTION = {"budget": TR.BUDGET, "hp": None, "select_repeats": TR.SELECT_REPEATS,
              "final_repeats": FINAL_REPEATS, "enc_root": None}
TINY_HP = dict(TR.HP, n_envs=4, rollout_len=16, ppo_epochs=2, n_evals=2)
BINARY = ("protected", "p1", "completed", "exposed")
COUNT_FIELDS = ("ticks", "commands", "high_requests", "grants", "denials", "useful_high", "idle_high")


def design_of(d=None) -> dict:
    out = dict(PRODUCTION)
    out.update(d or {})
    out["hp"] = dict(TR.HP if out["hp"] is None else out["hp"])
    return out


def plan(folds=FOLDS, seeds=SEEDS, arm_names=ARMS):
    return [(a, f, s) for a in arm_names for f in folds for s in seeds]


def cell_dir(arm_name, fold_id, seed, root=RESULTS):
    return Path(root) / "cells" / arm_name / fold_id / f"s{seed}"


def run_stack(device, threads=None):
    n = torch.get_num_threads() if threads is None else int(threads)
    return dict(DEV.stack(device), torch_threads=n)


def cell_name(arm_name, fold_id, seed):
    return f"{arm_name}/{fold_id}/s{seed}"


def pilot_fold(fold_id):
    fold = cells.fold_by_id(fold_id)
    train, val, test = (fold[k + "_runs"] for k in ("train", "val", "test"))
    if any(len(set(ids)) != len(ids) for ids in (train, val, test)) or min(len(train), len(val)) < 2:
        raise ValueError(f"{fold_id}: split has duplicate or insufficient runs")
    if set(train) & set(val) or set(train) & set(test) or set(val) & set(test):
        raise ValueError(f"{fold_id}: overlapping split membership")
    allowed = set(train) | set(val)
    steps = [row for row in fold["_steps"] if row["run"] in allowed]
    if {row["run"] for row in steps} != allowed:
        raise ValueError(f"{fold_id}: training or validation run is missing commands")
    # Shared encoder utilities materialise every split passed to them.
    return dict(fold, _steps=steps, test_runs=[])


def encoder_sha(arm, fold_id, seed, enc_root=None, fold=None):
    if arm.encoder is None:
        return None
    rp = registry.record_path(arm.encoder, fold_id, seed, Path(enc_root) if enc_root else None)
    if not rp.exists():
        return False
    rec = paths.read_json(rp)
    key = (arm.encoder, fold_id, seed)
    ck = (paths.REPO / rec["checkpoint"]).resolve()
    suffix = ("variants", arm.encoder, fold_id, f"s{seed}", "encoder.pt")
    if (rec["arch"], rec["fold"], rec["seed"]) != key or ck.parts[-5:] != suffix:
        raise ValueError(f"{rp}: encoder record belongs to another cell")
    if enc_root is None and (not ck.is_relative_to(registry.TRAINED_ROOT.resolve())
                             or rec["update_cap"] != cells.R.ENCODER_BUDGET[arm.encoder]):
        raise ValueError(f"{rp}: production requires the full-budget encoder")
    data = cells.data.fold_data(pilot_fold(fold_id) if fold is None else fold)
    trained_on = paths.fingerprint({"arch": arm.encoder, "fold": fold_id, "seed": seed,
                                    "cap": rec["update_cap"], "train": data["train"], "val": data["val"],
                                    "code": paths.execution_code_identity()})
    if rec["training_identity"] != trained_on:
        raise ValueError(f"{rp}: encoder training windows, code or settings differ from this pilot")
    return rec["checkpoint_sha256"]


def expected_identity(arm_name, fold_id, seed, design=None):
    """Training identity (train.run_identity: arm, seed, budget, HP, world, data, selection draws, encoder hash,
    numeric code incl. sim 0.2 and v.1) + final-evaluation design + this file. None if the encoder is missing."""
    d = design_of(design)
    arm = arms.get(arm_name)
    cfg, _ = cells.config()
    fold = pilot_fold(fold_id)
    enc = encoder_sha(arm, fold_id, seed, d["enc_root"], fold)
    if enc is False:
        return None
    tr = TR.run_identity(arm, seed, d["budget"], d["hp"], cfg, S.PRIMARY_RULES, fold, d["select_repeats"], enc,
                         B.MAX_OFFSET)
    return paths.fingerprint({"pilot": PILOT, "train_identity": tr,
                              "final": {"seed": B.FINAL_SEED, "repeats": d["final_repeats"],
                                        "settings": {k: S.SETTINGS[k].to_dict() for k in SETTINGS}},
                              "cell_code": paths.sha_lf(HERE / "cell.py")})


def write_rows(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    data = json.dumps(paths._clean(rows)).encode("utf-8")
    with open(tmp, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
        gz.write(data)                                   # mtime 0, no name: same rows -> same bytes
    tmp.replace(path)
    return paths.sha_file(path)


def read_rows(path):
    return json.loads(gzip.decompress(Path(path).read_bytes()))


def final_bundles(fold, seed, repeats):
    cfg, _ = cells.config()
    return B.validation_bundles(fold, seed, repeats, B.FINAL_SEED, cfg)


def run_cell(arm_name, fold_id, seed, device="cpu", root=RESULTS, design=None, stop_after_update=None,
             heartbeat=None):
    t0 = time.time()
    d = design_of(design)
    hb = heartbeat or (lambda **kw: None)
    arm = arms.get(arm_name)
    cfg, _ = cells.config()
    fold = pilot_fold(fold_id)
    dest = cell_dir(arm_name, fold_id, seed, root)
    ident = expected_identity(arm_name, fold_id, seed, d)
    if ident is None:
        raise RuntimeError(f"{cell_name(arm_name, fold_id, seed)}: encoder not adopted on this PC")
    resume = dest / "resume" / "state.pkl"
    marker = dest / "resume" / "cell_identity.json"
    want = {"identity": ident, "stack": run_stack(device)}
    if resume.exists():
        try:
            same = paths.read_json(marker) == want
        except Exception:
            same = False
        digest = resume.with_suffix(".sha256")
        if not same or not digest.exists() or digest.read_bytes().strip() != paths.sha_file(resume).encode("ascii"):
            resume.unlink()  # incomplete save, damaged bytes or incompatible run: restart only this cell
    paths.write_json(marker, want)
    hb(phase="load", update=0)
    model, rec = registry.load(arm.encoder, fold, seed, device,
                               out_root=Path(d["enc_root"]) if d["enc_root"] else None) if arm.encoder else (None, None)
    res = TR.train(arm, model, cfg, fold, seed, d["budget"], device, d["hp"], resume_path=resume,
                   stop_after_update=stop_after_update,
                   encoder_sha256=rec["checkpoint_sha256"] if rec else None,
                   select_repeats=d["select_repeats"], heartbeat=hb)
    actor, bank = res["actor"], res["bank"]

    fb = final_bundles(fold, seed, d["final_repeats"])
    dest.mkdir(parents=True, exist_ok=True)
    hashes, final = {}, {}
    for name in SETTINGS:
        hb(phase=f"final_eval {name}", update=res["n_updates"])
        rows = EV.evaluate(actor, fb, bank, cfg, S.SETTINGS[name], device, setting=name)
        hashes[f"rows_{name}"] = write_rows(dest / f"rows_{name}.json.gz", rows)
        final[name] = EV.summarise(rows)
    torch.save({k: v.detach().cpu() for k, v in actor.state_dict().items()}, dest / "actor.pt.tmp")
    (dest / "actor.pt.tmp").replace(dest / "actor.pt")
    diags = res["diagnostics"]
    out = {"pilot": PILOT, "identity_sha256": ident, "train_identity_sha256": res["identity_sha256"],
           "arm": arm_name, "learner": arm.learner, "encoder": arm.encoder, "fold": fold_id,
           "scenario": "S" + fold_id[-1], "seed": seed, "design": d,
           "encoder_checkpoint_sha256": rec["checkpoint_sha256"] if rec else None,
           "budget_commands": d["budget"], "commands_achieved": res["commands_achieved"],
           "ticks": res["ticks"], "n_updates": res["n_updates"],
           "curve": res["curve"], "best_update": res["best_update"], "selection": res["selection"],
           "selected_validation": res["best_validation"], "untrained_validation": res["untrained_validation"],
           "final": final, "final_design": {"bundles_per_setting": len(fb), "repeats": d["final_repeats"],
                                            "pairs": B.pair_count(fold), "schedules": len(B.schedules()),
                                            "seed": B.FINAL_SEED},
           "diagnostics_first": diags[0], "diagnostics_last": diags[-1],
           "denied_share_training": (sum(x["denied"] for x in diags) / max(1, sum(x["high_requests"] for x in diags))),
           "history_augmentation": res["history_augmentation"], "parameter_change": res["parameter_change"],
           "hashes": hashes, "actor_pt_sha256": paths.sha_file(dest / "actor.pt"),
           "train_seconds": res["seconds"], "wall_seconds": time.time() - t0, "device": str(device),
           "stack": run_stack(device), "software": paths.software()}
    if expected_identity(arm_name, fold_id, seed, d) != ident:
        raise RuntimeError(f"{dest}: inputs changed during training; retry with stable inputs")
    paths.write_json(dest / "result.json", out)
    if resume.exists():
        resume.unlink()
        resume.with_suffix(".sha256").unlink(missing_ok=True)
    hb(phase="done", update=res["n_updates"])
    return out


# ── checks ───────────────────────────────────────────────────────────────────────────────────────────────

def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def close(a, b, tol=1e-9):
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) == set(b) and all(close(a[k], b[k], tol) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(close(x, y, tol) for x, y in zip(a, b))
    if _num(a) and _num(b):
        return abs(a - b) <= tol * max(1.0, abs(a), abs(b))
    return a == b


KEY_FIELDS = ("fold", "run_a", "run_b", "offset_a", "offset_b", "schedule", "repeat", "draw_seed")


def check_rows(rows, expected_keys, setting, bundles=None, goal_steps=None):
    """None if the bundle rows are complete and consistent, else the reason."""
    if not isinstance(rows, list) or len(rows) != len(expected_keys):
        return f"rows_{setting}: {len(rows) if isinstance(rows, list) else 'no'} rows, expected {len(expected_keys)}"
    for i, (x, k) in enumerate(zip(rows, expected_keys)):
        if not isinstance(x, dict):
            return f"rows_{setting}: row {i} is not an object"
        if any(x.get(f) != k[f] for f in KEY_FIELDS) or x.get("setting") != setting:
            return f"rows_{setting}: row {i} has another bundle key or setting"
        if any(not isinstance(x.get(f), int) or isinstance(x.get(f), bool) or x[f] < 0 for f in COUNT_FIELDS):
            return f"rows_{setting}: row {i} has missing or invalid counters"
        if any(not _num(x.get(f"env_{f}")) for f in ENV_FIELDS):
            return f"rows_{setting}: row {i} has missing or non-finite bundle totals"
        if any(x[f"env_{f}"] < 0 for f in ENV_FIELDS if f != "reward"):
            return f"rows_{setting}: row {i} has a negative bundle total"
        st = x.get("streams")
        if not isinstance(st, list) or len(st) != N_SLOTS:
            return f"rows_{setting}: row {i} does not hold {N_SLOTS} streams"
        if [s.get("run") for s in st] != [k["run_a"], k["run_b"]] or \
                [s.get("offset") for s in st] != [k["offset_a"], k["offset_b"]]:
            return f"rows_{setting}: row {i} streams do not match the bundle key"
        for slot, s in enumerate(st):
            if bundles is not None:
                spec = bundles[i].specs[slot]
                progress = s.get("goal_progress")
                if (not isinstance(progress, int) or isinstance(progress, bool) or not 0 <= progress <= goal_steps
                        or s["scenario"] != spec.scenario or s["p1"] != int(spec.p1)
                        or s["horizon"] != spec.horizon or s["protected"] != int(progress < goal_steps)
                        or (progress < goal_steps and s["length"] != spec.horizon)):
                    return f"rows_{setting}: row {i} protection or goal metadata disagrees with the episode"
            if any(not _num(s.get(f)) for f in STREAM_FIELDS):
                return f"rows_{setting}: row {i} stream {s.get('run')} has missing or non-finite fields"
            if any(s[f] not in (0.0, 1.0) for f in BINARY) or any(s[f] < 0 for f in STREAM_FIELDS if f != "reward"):
                return f"rows_{setting}: row {i} stream {s['run']} has a value out of range"
            if not (0 <= s["dwell"] <= s["length"] <= s["horizon"]) or not (
                    s["lure_chains"] <= s["redirects_engaged"] <= s["redirects"] <= s["handoffs_reserved"]):
                return f"rows_{setting}: row {i} stream event counts are inconsistent"
            if s["completed"] != 1.0 or s["protected"] > s["completed"]:
                return f"rows_{setting}: row {i} stream {s['run']} unfinished or protected without ending"
        if x["grants"] + x["denials"] != x["high_requests"] or x["high_requests"] != x["env_high_requests"] \
                or x["denials"] != x["env_denied_requests"] or x["ticks"] != x["env_ticks"] \
                or x["useful_high"] + x["idle_high"] != x["env_high_executed"] \
                or x["grants"] != x["env_high_executed"] or x["grants"] > S.SETTINGS[setting].k * x["ticks"] \
                or not math.isclose(x["env_reward"], sum(s["reward"] for s in st) - x["env_cost"], abs_tol=1e-7) \
                or x["commands"] != sum(s["length"] for s in st):
            return f"rows_{setting}: row {i} counters are inconsistent with the simulator totals"
    return None


def validate_cell(dest, r, fold_id, seed, design):
    d = design_of(design)
    fold = pilot_fold(fold_id)
    bundles = final_bundles(fold, seed, d["final_repeats"])
    keys = [b.key for b in bundles]
    cfg, _ = cells.config()
    if not isinstance(r.get("final"), dict) or set(r["final"]) != set(SETTINGS):
        return "final summaries are not exactly the declared settings"
    for name in SETTINGS:
        try:
            rows = read_rows(dest / f"rows_{name}.json.gz")
        except Exception as ex:
            return f"rows_{name} cannot be decoded ({type(ex).__name__})"
        why = check_rows(rows, keys, name, bundles, cfg.goal_steps)
        if why:
            return why
        if not close(r["final"][name], EV.summarise(rows)):
            return f"stored final.{name} differs from its bundle rows"
    commands = r["commands_achieved"]
    max_batch = N_SLOTS * d["hp"]["rollout_len"] * d["hp"]["n_envs"]
    if not isinstance(commands, int) or not d["budget"] <= commands < d["budget"] + max_batch:
        return "training ended outside the allowed final rollout"
    curve = r["curve"]
    if not curve or curve[0]["update"] != 0 or curve[0]["selectable"] or len(curve) < 2:
        return "missing untrained baseline or selected checkpoint"
    if (r["budget_commands"] != d["budget"] or curve[-1]["commands"] != commands
            or curve[-1]["update"] != r["n_updates"]):
        return "training budget or final curve point is inconsistent"
    points = curve[1:]
    if any(not c["selectable"] or c["update"] <= prev["update"] or c["commands"] <= prev["commands"]
           or not _num(c["val_E1"]) or not _num(c["val_P1"])
           for prev, c in zip(curve, points)):
        return "invalid checkpoint selection curve"
    best = max(points, key=lambda c: (c["val_E1"], c["val_P1"]))
    if r["selection"]["update"] != best["update"] or r["best_update"] != best["update"]:
        return "selected checkpoint disagrees with the declared selection rule"
    for field, point in (("selected_validation", best), ("untrained_validation", curve[0])):
        if any(not close(r[field][m]["value"], point[f"val_{m}"]) for m in ("E1", "P1")):
            return f"{field} disagrees with the checkpoint curve"
    if any(not _num(r[f]) or r[f] < 0 for f in ("wall_seconds", "train_seconds", "denied_share_training")):
        return "invalid training diagnostics"
    if r["denied_share_training"] > 1:
        return "invalid fraction of denied requests"
    return None


def cell_status(arm_name, fold_id, seed, root=RESULTS, design=None, require_actor=False, stack=None):
    """'complete', 'missing' or 'invalid: <reason>'."""
    dest = cell_dir(arm_name, fold_id, seed, root)
    p = dest / "result.json"
    if not p.exists():
        return "missing"
    try:
        r = paths.read_json(p)
    except Exception as ex:
        return f"invalid: result.json cannot be read ({type(ex).__name__})"
    if not isinstance(r, dict):
        return "invalid: result.json must contain an object"
    try:
        exp = expected_identity(arm_name, fold_id, seed, design)
    except (OSError, ValueError, KeyError, TypeError) as ex:
        return f"invalid: cannot verify input identity ({ex})"
    if exp is None:
        return "invalid: encoder not adopted on this PC"
    if r.get("identity_sha256") != exp:
        return "invalid: identity differs (other code, data, encoder or design)"
    if (r.get("arm"), r.get("fold"), r.get("seed")) != (arm_name, fold_id, seed):
        return "invalid: result.json describes another cell"
    want = {f"rows_{n}" for n in SETTINGS}
    if not isinstance(r.get("hashes"), dict) or set(r["hashes"]) != want:
        return f"invalid: not exactly the {len(want)} expected row files"
    for k in sorted(want):
        f = dest / f"{k}.json.gz"
        if not f.exists() or paths.sha_file(f) != r["hashes"][k]:
            return f"invalid: {k} missing or changed"
    if stack is not None and r.get("stack") != stack:
        return "invalid: produced on another device/software stack than results/RUN_STACK.json"
    try:
        why = validate_cell(dest, r, fold_id, seed, design)
    except (TypeError, KeyError, ValueError, AttributeError, OverflowError) as ex:
        return f"invalid: malformed cell data ({type(ex).__name__}: {ex})"
    if why:
        return f"invalid: {why}"
    if require_actor:
        a = dest / "actor.pt"
        if not a.exists() or paths.sha_file(a) != r.get("actor_pt_sha256"):
            return "invalid: actor.pt missing or changed"
    return "complete"
