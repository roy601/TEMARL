# -*- coding: utf-8 -*-
"""EEMARL v2 pilot 5 (exploratory, validation only). Version 4, 2026-12-18.

What it runs:
  Block A  Transformer + MAPPO under four curriculum conditions: neither / cost / exposure / both.
  Block B  Five more arms under "both": allpos_IPPO, gru_MAPPO, lstm_MAPPO, NoHistory_MAPPO, NoHistory_IPPO.
           These are compared UNDER THE SAME curriculum. Block B has no "neither" cells, so it cannot measure
           their curriculum gain.
  Each block uses 6 folds x 5 seeds (0-4) and 1,024,000 training steps.
  Total: 4 x 30 + 5 x 30 = 270 cells.

What it reuses unchanged from EEMARL v.1:
  - the trainer, the evaluation, the environment, rules, data and folds;
  - the deterministic device setup (eemarl.device.configure in every process);
  - the adopted encoders (registry.load verifies the checkpoint hashes).
The only change is the training-environment curriculum (curriculum.py). It is installed by pointing
trainer.VecEnv at a factory for one cell and is always restored afterwards. No v.1 file is edited.

Each cell records (results/cells/<condition>/<arm>/<fold>/s<seed>/):
  - result.json:
    - the pilot identity, recomputed by `complete()`;
    - the training curve and the checkpoint picked by v.1's rule (official 20 validation repeats, E1 then P1);
    - 200 fresh validation draws with the real repeat IDs 0..199;
    - the partner interventions on executed actions: normal / partner removed / zone-stratified rate-matched
      intervention (primary) / episode-wide rate-matched intervention (descriptive). They change more than timing;
      partner.match_report checks the realised usage against the normal run with the locked tolerances;
    - a greedy check on the training attacks;
    - the device and software stack.
  - rows_*.json.gz, one row per episode, and usage_val_*.json.gz, one partner-usage record per episode.
    Their SHA-256 values are in result.json. `cell_status` decodes them, checks counts, labels, fields and
    ranges, and recomputes every stored summary from them; a stored number that differs makes the cell invalid.
  - actor.pt, kept locally and not committed.
The first production run writes results/RUN_STACK.json and results/CRITERIA_LOCK.json. Later runs must use the
same device and software stack and the same criteria. Every cell must carry the locked stack. `summary` decides
with the locked criteria, not with whatever CRITERIA.json says later.

Usage (from any folder):
  python pilot.py preflight --device cuda    device check + load and hash-check every encoder the plan needs
  python pilot.py smoke --device cuda        Transformer+MAPPO 4-update cell: run, interrupt + resume, compare
  python pilot.py plan [--only-block A]      planned / complete / missing / invalid
  python pilot.py run --workers 12 --device cuda [--only-block A]   exit code 1 if any cell failed
  python pilot.py verify [--only-block A]    exit code 1 unless every planned cell is complete and valid
  python pilot.py summary                    results/SUMMARY.md + summary.json (criteria locked at the first run)
"""
from __future__ import annotations

import argparse
import collections
import gzip
import json
import math
import os
import shutil
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
V1 = HERE.parents[1] / "EEMARL v.1"
sys.path.insert(0, str(V1))
sys.path.insert(0, str(HERE))
os.chdir(V1)

import numpy as np
import torch

from eemarl import arms, cells, paths
from eemarl import device as DEV
from eemarl.encoders import registry
from eemarl.marl import evaluate as EV
from eemarl.marl import trainer

import curriculum as CUR
import partner as PT

PILOT = "EEMARL v2 pilot5 (exploratory) 2026-12-18 v4"
FOLDS = ("3_ssh_apt", "3_vnc_puppet", "1_cron_pam", "1_autostart_localaccount", "6_macro_binary", "6_plugin")
SEEDS = (0, 1, 2, 3, 4)
ENV_STEPS = 1_024_000                      # 250 PPO updates of 64 x 64 steps
SELECT_REPEATS = 20                        # v.1's official validation draws, used for checkpoint choice
FRESH_SEED, FRESH_REPEATS = 55_000_000, 200   # final report: fresh validation draws (as in the first pilot)
TRAIN_SEED = 56_000_000
TIMING_SEED = 77_000_000
MAIN_ARM = "allpos_MAPPO"
BLOCK_B_ARMS = ("allpos_IPPO", "gru_MAPPO", "lstm_MAPPO", "NoHistory_MAPPO", "NoHistory_IPPO")
RESULTS = HERE / "results"
CRITERIA = HERE / "CRITERIA.json"
PARTS = ("normal", "partner_removed", "rate_matched", "rate_matched_episode")
ROW_FILES = tuple(f"rows_val_{p}" for p in PARTS) + ("rows_train_greedy",)
USAGE_FILES = tuple(f"usage_val_{p}" for p in PARTS)
DATA_FILES = ROW_FILES + USAGE_FILES
CONTROLS = ("rate_matched", "rate_matched_episode")      # compared with "normal" by partner.match_report
ROW_KEYS = ("dwell", "protected", "p1", "cost", "exposed", "depth", "episode_reward", "lure_engagements",
            "lure_chains", "dead_ends", "denied_requests")


def threads():
    return int(os.environ.get("PILOT_THREADS", "1"))


def plan(only_block=None):
    cells_ = []
    if only_block in (None, "A"):
        cells_ += [("A", cond, MAIN_ARM, f, s) for cond in CUR.CONDITIONS for f in FOLDS for s in SEEDS]
    if only_block in (None, "B"):
        cells_ += [("B", "both", arm, f, s) for arm in BLOCK_B_ARMS for f in FOLDS for s in SEEDS]
    return cells_


def code_identity():
    return paths.fingerprint({p: paths.sha_lf(HERE / p) for p in ("pilot.py", "curriculum.py", "partner.py")})


def cell_dir(cond, arm, fold, seed, root=RESULTS):
    return root / "cells" / cond / arm / fold / f"s{seed}"


def _encoder_sha(arm, fold_id, seed, enc_root=None):
    if arm.encoder is None:
        return None
    rp = registry.record_path(arm.encoder, fold_id, seed, enc_root)
    return paths.read_json(rp)["checkpoint_sha256"] if rp.exists() else False


def expected_identity(cond, arm_name, fold_id, seed, env_steps=ENV_STEPS, hp=None, enc_root=None,
                      select_repeats=SELECT_REPEATS, repeats=FRESH_REPEATS):
    """v.1 run identity (arm, seed, budget, hp, env, rules, data, validation draws, encoder hash, v.1 code)
    + curriculum condition + pilot code + final-evaluation design. None if the encoder is not adopted here."""
    arm = arms.get(arm_name)
    cfg, rules = cells.config()
    fold = cells.fold_by_id(fold_id)
    enc = _encoder_sha(arm, fold_id, seed, enc_root)
    if enc is False:
        return None
    hp = dict(trainer.HP if hp is None else hp)
    va, _ = cells.eval_specs(fold, "val", seed, select_repeats, cfg)
    v1 = trainer.run_identity(arm, seed, env_steps, hp, cfg, rules, cells.P.runs(fold, "train"), va,
                              cells.data.W, cells.MAX_STEPS, enc)
    return paths.fingerprint({"pilot": PILOT, "v1_run_identity": v1, "condition": cond,
                              "curriculum": dict(CUR.CONDITIONS[cond], ramp=CUR.RAMP), "code": code_identity(),
                              "final_eval": {"seed": FRESH_SEED, "repeats": repeats, "train_seed": TRAIN_SEED,
                                             "timing_seed": TIMING_SEED}})


def _rows_out(rows, labels):
    out = []
    for r, lab in zip(rows, labels):
        d = {k: r[k] for k in ROW_KEYS}
        d.update(lab)
        out.append(d)
    return out


def _write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    data = json.dumps(paths._clean(rows)).encode("utf-8")
    with open(tmp, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
        gz.write(data)                                    # mtime 0 and no file name: same rows -> same bytes
    tmp.replace(path)
    return paths.sha_file(path)


def read_rows(path):
    return json.loads(gzip.decompress(Path(path).read_bytes()))


def train_repeats(train_runs, repeats):
    return max(20, 400 // len(train_runs)) if repeats == FRESH_REPEATS else 2


def _summary(rows):
    s = EV.summarise(rows)
    for k in ("lure_engagements", "lure_chains", "dead_ends", "denied_requests"):
        s[k] = float(np.mean([r[k] for r in rows]))
    return s


def fresh_specs(runs, seed, repeats, cfg, base):
    specs = cells.R.specs(runs, base + seed, repeats, cfg)
    labels = [{"run": r["id"], "repeat": k} for r in runs for k in range(repeats)]
    if len(specs) != len(labels) or any(s.run_id != lab["run"] for s, lab in zip(specs, labels)):
        raise RuntimeError("spec order is not run-major; repeat labels would be wrong")
    return specs, labels


def run_cell(cond, arm_name, fold_id, seed, device="cpu", root=RESULTS, env_steps=ENV_STEPS, hp=None,
             repeats=FRESH_REPEATS, select_repeats=SELECT_REPEATS, enc_root=None, stop_after_update=None):
    t0 = time.time()
    arm = arms.get(arm_name)
    cfg, rules = cells.config()
    fold = cells.fold_by_id(fold_id)
    hp = dict(trainer.HP if hp is None else hp)
    dest = cell_dir(cond, arm_name, fold_id, seed, root)
    ident = expected_identity(cond, arm_name, fold_id, seed, env_steps, hp, enc_root, select_repeats, repeats)
    if ident is None:
        raise RuntimeError(f"{arm_name} {fold_id} s{seed}: encoder not adopted on this PC")
    resume = dest / "resume" / "state.pkl"
    marker = dest / "resume" / "pilot_identity.json"
    want = {"identity": ident, "stack": DEV.stack(device)}
    if resume.exists():
        try:
            same = paths.read_json(marker) == want
        except Exception:
            same = False
        if not same:                                      # another configuration or device/software stack
            resume.unlink()
    paths.write_json(marker, want)

    model, enc_rec = registry.load(arm.encoder, fold, seed, device, out_root=enc_root) if arm.encoder \
        else (None, None)
    va, _ = cells.eval_specs(fold, "val", seed, select_repeats, cfg)
    n_updates, achieved = trainer.budget(env_steps, hp)
    spec = dict(CUR.CONDITIONS[cond], ramp=CUR.RAMP, n_updates=n_updates, rollout_len=hp["rollout_len"])
    original = trainer.VecEnv
    trainer.VecEnv = CUR.factory(spec)
    try:
        res = trainer.train(arm, model, cfg, cells.P.runs(fold, "train"), va, seed, env_steps, cells.data.W,
                            cells.MAX_STEPS, rules, device, hp, resume_path=resume,
                            stop_after_update=stop_after_update,
                            encoder_sha256=enc_rec["checkpoint_sha256"] if enc_rec else None)
    finally:
        trainer.VecEnv = original
    actor, bank = res["actor"], res["bank"]

    # final evaluation: 200 fresh validation draws per validation run, real repeat IDs, original rules
    sp, lab = fresh_specs(cells.P.runs(fold, "val"), seed, repeats, cfg, FRESH_SEED)
    tables = bank.tables(sp)
    meters = {"normal": PT.Meter()}
    meters["partner_removed"] = PT.Meter(PT.PartnerRemoved())
    meters["rate_matched"] = PT.Meter(PT.RateMatched(meters["normal"], TIMING_SEED + seed))
    meters["rate_matched_episode"] = PT.Meter(PT.RateMatched(meters["normal"], TIMING_SEED + seed, stratify=False))
    rows = {}
    for part in PARTS:                                    # normal first: rate_matched reads its meter
        rows[part], _ = EV.evaluate(actor, sp, tables, cfg, cells.MAX_STEPS, rules, device,
                                    intervention=meters[part])
    tr_runs = cells.P.runs(fold, "train")
    n_tr = train_repeats(tr_runs, repeats)
    sp_tr, lab_tr = fresh_specs(tr_runs, seed, n_tr, cfg, TRAIN_SEED)
    rows_g, _ = EV.evaluate(actor, sp_tr, bank.tables(sp_tr), cfg, cells.MAX_STEPS, rules, device)

    dest.mkdir(parents=True, exist_ok=True)
    hashes = {f"rows_val_{part}": _write_rows(dest / f"rows_val_{part}.json.gz", _rows_out(rows[part], lab))
              for part in PARTS}
    hashes["rows_train_greedy"] = _write_rows(dest / "rows_train_greedy.json.gz", _rows_out(rows_g, lab_tr))
    usage = {part: meters[part].records(lab) for part in PARTS}
    for part in PARTS:
        hashes[f"usage_val_{part}"] = _write_rows(dest / f"usage_val_{part}.json.gz", usage[part])
    torch.save({k: v.detach().cpu() for k, v in actor.state_dict().items()}, dest / "actor.pt.tmp")
    (dest / "actor.pt.tmp").replace(dest / "actor.pt")
    out = {"pilot": PILOT, "identity_sha256": ident, "v1_run_identity_sha256": res["identity_sha256"],
           "block": "A" if arm_name == MAIN_ARM else "B", "condition": cond, "curriculum": spec,
           "arm": arm_name, "learner": arm.learner, "fold": fold_id, "scenario": "S" + fold_id[0], "seed": seed,
           "env_steps": env_steps, "env_steps_achieved": achieved, "n_updates": n_updates, "hp": hp,
           "encoder_checkpoint_sha256": enc_rec["checkpoint_sha256"] if enc_rec else None,
           "curve": res["curve"], "best_update": res["best_update"],
           "selected_on_official_validation": res["best_validation"],
           "val_fresh": {**{part: _summary(rows[part]) for part in PARTS},
                         "partner_usage": {part: PT.usage_summary(usage[part]) for part in PARTS},
                         "repeats_per_run": repeats, "seed": FRESH_SEED + seed},
           "train_greedy": dict(_summary(rows_g), repeats_per_run=n_tr),
           "diagnostics_last": res["diagnostics"][-1], "history_augmentation": res["history_augmentation"],
           "hashes": hashes, "actor_pt_sha256": paths.sha_file(dest / "actor.pt"),
           "train_seconds": res["seconds"], "wall_seconds": time.time() - t0, "device": str(device),
           "stack": DEV.stack(device), "software": paths.software()}
    paths.write_json(dest / "result.json", out)
    if resume.exists():
        resume.unlink()
    return out


def locked_stack(root=RESULTS):
    lock = Path(root) / "RUN_STACK.json"
    return paths.read_json(lock)["stack"] if lock.exists() else None


BINARY = ("protected", "p1", "exposed")
NONNEG = ("dwell", "depth", "cost", "lure_engagements", "lure_chains", "dead_ends", "denied_requests")
USAGE_INT = ("steps", "ticks", "agent_ticks", "lure_steps", "lure_with", "other_steps", "other_with")


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _close(a, b, tol=1e-9):
    """Recursive comparison of stored and recomputed values (dicts, lists, numbers, None, strings)."""
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) == set(b) and all(_close(a[k], b[k], tol) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_close(x, y, tol) for x, y in zip(a, b))
    if _num(a) and _num(b):
        return abs(a - b) <= tol * max(1.0, abs(a), abs(b))
    return a == b


def _check_rows(rows, run_ids, repeats, name):
    """None if the episode rows are complete and valid, else the reason."""
    if not isinstance(rows, list):
        return f"{name}: not a list of rows"
    got = [(x.get("run"), x.get("repeat")) if isinstance(x, dict) else None for x in rows]
    expected = [(r, k) for r in run_ids for k in range(repeats)]
    if len(set(got)) != len(got):
        return f"{name}: duplicated run/repeat labels"
    if got != expected:
        return (f"{name}: {len(rows)} rows with run/repeat labels other than the expected {len(expected)} "
                f"(runs {list(run_ids)}, repeats 0..{repeats - 1}, run-major)")
    for x in rows:
        miss = [k for k in ROW_KEYS if k not in x]
        if miss:
            return f"{name}: fields missing {miss}"
        bad = [k for k in ROW_KEYS if not _num(x[k])]
        if bad:
            return f"{name}: non-numeric or non-finite values in {bad} (run {x['run']}, repeat {x['repeat']})"
        if any(x[k] not in (0, 1) for k in BINARY) or any(x[k] < 0 for k in NONNEG):
            return f"{name}: value out of range (run {x['run']}, repeat {x['repeat']})"
    return None


def _check_usage(recs, rows, name):
    if not isinstance(recs, list) or len(recs) != len(rows):
        return f"{name}: not one usage record per episode"
    for k, (u, x) in enumerate(zip(recs, rows)):
        if not isinstance(u, dict) or u.get("episode") != k or u.get("run") != x["run"] or u.get("repeat") != x["repeat"]:
            return f"{name}: record {k} does not belong to episode {k}"
        if any(not isinstance(u.get(f), int) or u[f] < 0 for f in USAGE_INT) or not _num(u.get("cost")) or u["cost"] < 0:
            return f"{name}: record {k} has missing or invalid counts"
        if u["ticks"] > u["steps"] or u["lure_steps"] + u["other_steps"] > u["steps"]:
            return f"{name}: record {k} has inconsistent counts"
    return None


def validate_cell(dest, r, fold_id, repeats):
    """Decode every saved file, check it, and recompute every stored summary. None if valid, else the reason."""
    fold = cells.fold_by_id(fold_id)
    val_ids = [x["id"] for x in cells.P.runs(fold, "val")]
    tr_runs = cells.P.runs(fold, "train")
    try:
        data = {k: read_rows(dest / f"{k}.json.gz") for k in DATA_FILES}
    except Exception as ex:
        return f"a saved file cannot be decoded ({type(ex).__name__}: {ex})"
    vf = r.get("val_fresh") or {}
    for part in PARTS:
        why = (_check_rows(data[f"rows_val_{part}"], val_ids, repeats, f"rows_val_{part}")
               or _check_usage(data[f"usage_val_{part}"], data[f"rows_val_{part}"], f"usage_val_{part}"))
        if why:
            return why
        if not _close(vf.get(part), _summary(data[f"rows_val_{part}"])):
            return f"stored val_fresh.{part} differs from its episode rows"
        try:
            again = PT.usage_summary(data[f"usage_val_{part}"])
        except Exception as ex:
            return f"usage_val_{part}: cannot be summarised ({type(ex).__name__})"
        if not _close((vf.get("partner_usage") or {}).get(part), again):
            return f"stored partner_usage.{part} differs from its usage records"
    n_tr = train_repeats(tr_runs, repeats)
    why = _check_rows(data["rows_train_greedy"], [x["id"] for x in tr_runs], n_tr, "rows_train_greedy")
    if why:
        return why
    if not _close(r.get("train_greedy"), dict(_summary(data["rows_train_greedy"]), repeats_per_run=n_tr)):
        return "stored train_greedy differs from its episode rows"
    if vf.get("repeats_per_run") != repeats:
        return "stored repeats_per_run differs from the design"
    return None


def cell_status(cond, arm_name, fold_id, seed, root=RESULTS, env_steps=ENV_STEPS, hp=None, enc_root=None,
                require_actor=False, select_repeats=SELECT_REPEATS, repeats=FRESH_REPEATS, stack=None):
    """'complete', 'missing' (no result.json) or 'invalid: <reason>'. With `stack`, the cell must carry it."""
    dest = cell_dir(cond, arm_name, fold_id, seed, root)
    p = dest / "result.json"
    if not p.exists():
        return "missing"
    try:
        r = paths.read_json(p)
    except Exception as ex:
        return f"invalid: result.json cannot be read ({type(ex).__name__})"
    if not isinstance(r, dict):
        return "invalid: result.json must contain an object"
    exp = expected_identity(cond, arm_name, fold_id, seed, env_steps, hp, enc_root, select_repeats, repeats)
    if exp is None:
        return "invalid: encoder not adopted on this PC"
    if r.get("identity_sha256") != exp:
        return "invalid: identity differs (other code, data, encoder or design)"
    if ((r.get("condition"), r.get("arm"), r.get("fold"), r.get("seed")) != (cond, arm_name, fold_id, seed)
            or r.get("scenario") != "S" + fold_id[0]):
        return "invalid: result.json describes another cell"
    if not isinstance(r.get("hashes"), dict) or set(r["hashes"]) != set(DATA_FILES):
        return f"invalid: not exactly the {len(DATA_FILES)} expected data files"
    for k in DATA_FILES:
        f = dest / f"{k}.json.gz"
        if not f.exists() or paths.sha_file(f) != r["hashes"][k]:
            return f"invalid: {k} missing or changed"
    if stack is not None and r.get("stack") != stack:
        return "invalid: produced on another device/software stack than results/RUN_STACK.json"
    try:
        why = validate_cell(dest, r, fold_id, repeats)
    except (TypeError, KeyError, ValueError, AttributeError, OverflowError) as ex:
        return f"invalid: malformed cell data ({type(ex).__name__}: {ex})"
    if why:
        return f"invalid: {why}"
    if require_actor:
        a = dest / "actor.pt"
        if not a.exists() or paths.sha_file(a) != r.get("actor_pt_sha256"):
            return "invalid: actor.pt missing or changed"
    return "complete"


def complete(*a, **kw):
    return cell_status(*a, **kw) == "complete"


def lock_stack(device, root=RESULTS):
    """First production run writes RUN_STACK.json; later runs must match it exactly (no CPU/GPU mixing)."""
    cur = DEV.stack(device)
    lock = root / "RUN_STACK.json"
    if lock.exists():
        old = paths.read_json(lock)["stack"]
        if old != cur:
            diff = sorted(k for k in set(old) | set(cur) if old.get(k) != cur.get(k))
            raise SystemExit(f"results/ was produced with another device/software stack (differs in: {', '.join(diff)}). "
                             "Use the same stack or a new results folder.")
        return cur
    root.mkdir(parents=True, exist_ok=True)
    paths.write_json(lock, {"stack": cur, "written": time.strftime("%Y-%m-%dT%H:%M:%S")})
    return cur


def lock_criteria(root=RESULTS, criteria=CRITERIA):
    """The first production run copies CRITERIA.json into results/CRITERIA_LOCK.json (content + SHA-256).
    The criteria must be confirmed by the user first (status starting with CONFIRMED). Later runs must find the
    same file; summary decides with the locked copy."""
    crit, sha = paths.read_json(criteria), paths.sha_file(criteria)
    lock = Path(root) / "CRITERIA_LOCK.json"
    if lock.exists():
        old = paths.read_json(lock)
        if old["sha256"] != sha:
            raise SystemExit("CRITERIA.json changed after the first production run "
                             f"(locked {old['sha256'][:12]}, now {sha[:12]}). Restore it or use a new results folder.")
        return old
    if not str(crit.get("status", "")).upper().startswith("CONFIRMED"):
        raise SystemExit("CRITERIA.json is still a draft. The user reviews it and sets \"status\" to start with "
                         "\"CONFIRMED\" before the first production run; it is then locked for this results folder.")
    Path(root).mkdir(parents=True, exist_ok=True)
    out = {"criteria": crit, "sha256": sha, "locked": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "note": "copied at the first production run; summary decides with this copy"}
    paths.write_json(lock, out)
    return out


def _job(j):
    _, cond, arm, fold, seed, device, root = j
    root = Path(root)
    DEV.configure(device, threads())
    st = cell_status(cond, arm, fold, seed, root, stack=locked_stack(root), require_actor=True)
    if st == "complete":
        return "skip", f"skip (complete) {cond} {arm} {fold} s{seed}"
    try:
        r = run_cell(cond, arm, fold, seed, device, root=root)
        v = r["val_fresh"]["normal"]
        note = "" if st == "missing" else f" [re-run, was {st}]"
        return "done", (f"done {cond} {arm} {fold} s{seed} E1 {v['E1']:.2f} P1 {v['P1']} "
                        f"({r['wall_seconds']:.0f}s){note}")
    except Exception:
        return "failed", f"FAILED {cond} {arm} {fold} s{seed}\n{traceback.format_exc()}"


def status_report(only_block=None, root=RESULTS, require_actor=False):
    P = plan(only_block)
    lk = locked_stack(root)
    st = {(c, arm, f, s): cell_status(c, arm, f, s, root, stack=lk, require_actor=require_actor)
          for _, c, arm, f, s in P}
    n = collections.Counter("invalid" if v.startswith("invalid") else v for v in st.values())
    no_enc = sum(expected_identity(c, arm, f, s) is None for _, c, arm, f, s in P)
    return P, st, n, no_enc


def preflight(device, only_block=None):
    DEV.configure(device, threads())
    info = DEV.preflight(device)
    need = sorted({(arms.get(arm).encoder, f, s) for _, _, arm, f, s in plan(only_block) if arms.get(arm).encoder})
    bad = []
    for enc, f, s in need:
        try:
            registry.load(enc, cells.fold_by_id(f), s, device)
        except Exception as ex:
            bad.append(f"{enc} {f} s{s}: {type(ex).__name__}: {ex}")
    print(f"device: {info}")
    print(f"encoders: {len(need)} needed, {len(need) - len(bad)} load and match their hashes, {len(bad)} fail")
    for b in bad[:20]:
        print("  ", b)
    return 0 if not bad else 1


# ── summary ──────────────────────────────────────────────────────────────────────────────────────────────

def _criteria(root):
    """Locked copy if a production run happened in this folder; otherwise the current file, labelled unlocked."""
    lock, cur = Path(root) / "CRITERIA_LOCK.json", paths.sha_file(CRITERIA)
    if lock.exists():
        L = paths.read_json(lock)
        note = "locked at the first run" + ("" if L["sha256"] == cur else
                                            "; CRITERIA.json changed since then and is NOT used")
        return L["criteria"], L["sha256"], note
    return paths.read_json(CRITERIA), cur, "NOT locked (no production run in this folder)"


def partner_check(r, tc, control="rate_matched"):
    """Per cell: the usage match report of a control vs normal (locked tolerances) and the outcome gap."""
    u = r["val_fresh"]["partner_usage"]
    rep = PT.match_report(u["normal"], u[control], tc["usage_tolerance"])
    val = lambda part, m: r["val_fresh"][part][m]
    gp = (val("normal", "P1") or 0) - (val(control, "P1") or 0)
    ge = val("normal", "E1") - val(control, "E1")
    ch = val("normal", "lure_chains") > val(control, "lure_chains")
    rep["gap"] = bool((gp >= tc["min_P1_gap"] or ge >= tc["min_E1_gap"]) and (ch or not tc["chains_higher"]))
    rep["E1_gap"], rep["P1_gap"] = ge, gp
    return rep


def summary(root=RESULTS):
    crit, crit_sha, crit_note = _criteria(root)
    P, st, counts, _ = status_report(None, root)
    R = [paths.read_json(cell_dir(c, arm, f, s, root) / "result.json") for (c, arm, f, s), v in st.items()
         if v == "complete"]
    by = collections.defaultdict(list)
    for r in R:
        by[(r["condition"], r["arm"])].append(r)
    val = lambda r, part, m: r["val_fresh"][part][m]

    def stat(rs, part="normal"):
        p = [val(x, part, "P1") for x in rs if val(x, part, "P1") is not None]
        return {"cells": len(rs), "E1": float(np.mean([val(x, part, "E1") for x in rs])) if rs else None,
                "P1": float(np.mean(p)) if p else None,
                "cost": float(np.mean([val(x, part, "cost") for x in rs])) if rs else None}

    def paired(a, b, m):
        ia = {(x["fold"], x["seed"]): x for x in by.get(a, [])}
        ib = {(x["fold"], x["seed"]): x for x in by.get(b, [])}
        pairs = [(k, val(ia[k], "normal", m) - val(ib[k], "normal", m)) for k in sorted(set(ia) & set(ib))
                 if val(ia[k], "normal", m) is not None and val(ib[k], "normal", m) is not None]
        if not pairs:
            return None
        fold = collections.defaultdict(list)
        for (f, _), d in pairs:
            fold[f].append(d)
        return {"pairs": len(pairs), "expected_pairs": len(FOLDS) * len(SEEDS),
                "mean_diff": float(np.mean([d for _, d in pairs])), "pairs_better": int(sum(d > 0 for _, d in pairs)),
                "by_fold": {f: float(np.mean(v)) for f, v in sorted(fold.items())},
                "folds_better": int(sum(np.mean(v) > 0 for v in fold.values())), "folds": len(fold)}

    out = {"pilot": PILOT, "cells": {"planned": len(P), **dict(counts)}, "criteria_version": crit["version"],
           "criteria_sha256": crit_sha, "criteria_status": crit["status"], "criteria_source": crit_note,
           "groups": {f"{c}/{a}": stat(rs) for (c, a), rs in sorted(by.items())},
           "by_scenario": {f"{c}/{a}": {s: stat([r for r in rs if r["scenario"] == s])
                                        for s in sorted({r["scenario"] for r in rs})} for (c, a), rs in sorted(by.items())},
           "contrasts": {}, "partner_tests_S3": {}, "decisions": {}}
    for cond in ("cost", "exposure", "both"):
        for m in ("E1", "P1", "cost"):
            out["contrasts"][f"{cond} - neither ({MAIN_ARM}) {m}"] = paired((cond, MAIN_ARM), ("neither", MAIN_ARM), m)
    for arm in BLOCK_B_ARMS:
        for m in ("E1", "P1", "cost"):
            out["contrasts"][f"{MAIN_ARM} - {arm} (both) {m}"] = paired(("both", MAIN_ARM), ("both", arm), m)
    tc = crit["partner_intervention"]
    for (c, a), rs in sorted(by.items()):
        s3 = [r for r in rs if r["scenario"] == tc["scenario"]]
        if not s3:
            continue
        checks = {control: [dict(partner_check(r, tc, control), fold=r["fold"], seed=r["seed"]) for r in s3]
                  for control in CONTROLS}
        ch = checks["rate_matched"]
        status = collections.Counter(x["status"] for x in ch)
        passed = sum(x["gap"] and x["status"] == "matched" for x in ch)
        passed_unmatched = sum(x["gap"] and x["status"] == "unmatched" for x in ch)
        reasons = collections.Counter(why.split(":")[0] for x in ch if x["status"] == "unmatched" for why in x["reasons"])
        use = lambda part, k: [r["val_fresh"]["partner_usage"][part][k] for r in s3
                               if r["val_fresh"]["partner_usage"][part][k] is not None]
        mean = lambda xs: float(np.mean(xs)) if xs else None
        out["partner_tests_S3"][f"{c}/{a}"] = {
            **{part: stat(s3, part) for part in PARTS},
            "lure_chains": {part: float(np.mean([val(r, part, "lure_chains") for r in s3])) for part in PARTS},
            "partner_high_rate": {part: mean(use(part, "partner_high_rate")) for part in PARTS},
            "partner_agent_ticks_per_step": {part: mean(use(part, "partner_agent_ticks_per_step")) for part in PARTS},
            "partner_cost_per_step": {part: mean(use(part, "partner_cost_per_step")) for part in PARTS},
            "partner_high_given_lure": mean(use("normal", "partner_high_given_lure")),
            "partner_high_given_no_lure": mean(use("normal", "partner_high_given_no_lure")),
            "fallback_or_replacement_share": {part: mean(use(part, "fallback_or_replacement_share")) for part in CONTROLS},
            "cells": len(s3), "cells_usage_matched": status.get("matched", 0),
            "cells_usage_unmatched": status.get("unmatched", 0), "cells_not_applicable": status.get("not applicable", 0),
            "unmatched_reasons": dict(reasons), "cells_passing_at_matched_usage": passed,
            "cells_with_gap_but_usage_not_matched": passed_unmatched,
            "per_cell": checks}

    # decisions (criteria file; labelled DRAFT until the user confirms it)
    cc = crit["curriculum"]
    dP, dE = paired(("both", cc["arm"]), ("neither", cc["arm"]), "P1"), paired(("both", cc["arm"]), ("neither", cc["arm"]), "E1")
    if dP and dE and dP["pairs"] == dP["expected_pairs"] and dE["pairs"] == dE["expected_pairs"]:
        s3 = stat([r for r in by[("both", cc["arm"])] if r["scenario"] == "S3"])
        ok = (dP["mean_diff"] >= cc["min_P1_diff"] and dE["mean_diff"] >= cc["min_E1_diff"]
              and dP["folds_better"] >= cc["min_folds_P1_better"] and (s3["P1"] or 0) > cc["S3_P1_both_above"])
        out["decisions"]["curriculum"] = "PASS" if ok else "FAIL"
    else:
        out["decisions"]["curriculum"] = "not decided: matched pairs incomplete"
    mi = crit["mappo_vs_ippo"]
    for m in ("E1", "P1"):
        d = paired(("both", MAIN_ARM), ("both", "allpos_IPPO"), m)
        if not d or d["pairs"] != d["expected_pairs"]:
            out["decisions"][f"MAPPO vs IPPO {m} (descriptive)"] = "not decided: matched pairs incomplete"
            continue
        pos = sum(x > 0 for x in d["by_fold"].values())
        neg = sum(x < 0 for x in d["by_fold"].values())
        same = max(pos, neg) >= mi["consistent_if_same_sign_in_folds"]
        out["decisions"][f"MAPPO vs IPPO {m} (descriptive)"] = (
            f"mean {d['mean_diff']:+.3f}; MAPPO higher in {pos}/{d['folds']} folds, lower in {neg}; "
            + ("consistent sign" if same else "no consistent sign")
            + f" (rule: same sign in at least {mi['consistent_if_same_sign_in_folds']} folds; descriptive only)")
    for k, v in out["partner_tests_S3"].items():
        full = v["cells"] == len([f for f in FOLDS if f.startswith(tc["scenario"][1])]) * len(SEEDS)
        if not full:
            d = "not decided: S3 cells incomplete"
        elif v["cells_passing_at_matched_usage"] >= tc["min_cells"]:
            d = ("zone-stratified partner intervention lowered E1/P1 at matched realised usage in "
                 f"{v['cells_passing_at_matched_usage']}/{v['cells']} cells ({tc['reading']})")
        elif v["cells_passing_at_matched_usage"] + v["cells_with_gap_but_usage_not_matched"] >= tc["min_cells"]:
            d = ("partner intervention lowered E1/P1, but usage was not matched in "
                 f"{v['cells_with_gap_but_usage_not_matched']} of those cells: not attributed to decoupling")
        else:
            d = "not shown"
        out["decisions"][f"partner intervention {k}"] = d
    paths.write_json(root / "summary.json", out)

    f2 = lambda x, d=2: "-" if x is None else f"{x:.{d}f}"
    L = [f"# Pilot 5 summary", "",
         f"Cells: {out['cells']}. Criteria {crit['version']} ({crit_note}; sha256 {crit_sha[:12]}).", "",
         "Validation only, 200 fresh draws per cell. Means over folds and seeds (unweighted). "
         "Block B arms are compared under the same curriculum; their curriculum gain is not measured.", "",
         "| Condition / arm | Cells | E1 | P1 | Cost |", "|---|---|---|---|---|"]
    for k, v in out["groups"].items():
        L.append(f"| {k} | {v['cells']} | {f2(v['E1'])} | {f2(v['P1'], 3)} | {f2(v['cost'])} |")
    L += ["", "## Paired contrasts (same fold and seed)", "",
          "| Contrast | Pairs | Mean difference | Pairs better | Folds better | By fold |", "|---|---|---|---|---|---|"]
    for k, v in out["contrasts"].items():
        if v:
            bf = ", ".join(f"{f}: {d:+.3f}" for f, d in v["by_fold"].items())
            L.append(f"| {k} | {v['pairs']}/{v['expected_pairs']} | {v['mean_diff']:+.3f} | {v['pairs_better']} | "
                     f"{v['folds_better']}/{v['folds']} | {bf} |")
    L += ["", "## Partner interventions, S3 folds (normal / partner removed / zone-stratified / episode-wide)", "",
          "The decision uses the zone-stratified intervention, and only cells whose realised partner usage matches "
          "the normal run within the locked two-sided tolerances. It is not a pure timing test: the trajectory "
          "changes too. The episode-wide intervention is descriptive. S3 has 2 folds x 5 seeds: an exploratory "
          "signal, not 10 independent attacks.", "",
          "| Condition / arm | E1 | P1 | Cost | Lure chains | Partner-high rate (executed) | Partner agent-ticks per step "
          "| Partner cost per step | P(partner high given lure) / otherwise | Usage matched / unmatched / n.a. "
          "| Passing at matched usage | Gap, usage not matched | Unmatched reasons |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, v in out["partner_tests_S3"].items():
        tri = lambda m, d=2: " / ".join(f2(v[p][m], d) for p in PARTS)
        L.append(f"| {k} | {tri('E1')} | {tri('P1', 3)} | {tri('cost')} | "
                 + " / ".join(f2(v["lure_chains"][p]) for p in PARTS) + " | "
                 + " / ".join(f2(v["partner_high_rate"][p], 3) for p in PARTS) + " | "
                 + " / ".join(f2(v["partner_agent_ticks_per_step"][p], 3) for p in PARTS) + " | "
                 + " / ".join(f2(v["partner_cost_per_step"][p], 3) for p in PARTS) + " | "
                 + f"{f2(v['partner_high_given_lure'], 3)} / {f2(v['partner_high_given_no_lure'], 3)} | "
                 + f"{v['cells_usage_matched']} / {v['cells_usage_unmatched']} / {v['cells_not_applicable']} | "
                 + f"{v['cells_passing_at_matched_usage']}/{v['cells']} | {v['cells_with_gap_but_usage_not_matched']} | "
                 + (", ".join(f"{r} {n}" for r, n in sorted(v["unmatched_reasons"].items())) or "-") + " |")
    L += ["", "## Decisions", ""] + [f"- {k}: {v}" for k, v in out["decisions"].items()]
    (root / "SUMMARY.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return out


# ── command line ─────────────────────────────────────────────────────────────────────────────────────────

def same_outputs(d1, d2):
    """Decoded episode rows and actor tensors of two cell folders (not file bytes)."""
    rows = all(read_rows(d1 / f"{k}.json.gz") == read_rows(d2 / f"{k}.json.gz") for k in DATA_FILES)
    A = torch.load(d1 / "actor.pt", map_location="cpu", weights_only=True)
    B = torch.load(d2 / "actor.pt", map_location="cpu", weights_only=True)
    return rows, A.keys() == B.keys() and all(torch.equal(A[k], B[k]) for k in A)


def smoke(device, arm):
    """A 4-update cell of `arm`. The same cell is run straight through, and also interrupted after update 2 and
    resumed. Both must give identical row files and actor (deterministic numerics on this stack)."""
    DEV.configure(device, threads())
    DEV.preflight(device)
    root = HERE / "results_smoke"
    shutil.rmtree(root, ignore_errors=True)
    hp = dict(trainer.HP, n_envs=4, rollout_len=8, n_evals=4, ppo_epochs=1)
    kw = dict(env_steps=4 * 32, hp=hp, repeats=3, select_repeats=2)
    a = run_cell("both", arm, "3_ssh_apt", 0, device, root=root / "straight", **kw)
    try:
        run_cell("both", arm, "3_ssh_apt", 0, device, root=root / "resumed", stop_after_update=2, **kw)
        print("smoke: FAIL (no interruption)")
        return 1
    except trainer.Interrupted:
        pass
    b = run_cell("both", arm, "3_ssh_apt", 0, device, root=root / "resumed", **kw)
    same_rows, same_actor = same_outputs(cell_dir("both", arm, "3_ssh_apt", 0, root / "straight"),
                                         cell_dir("both", arm, "3_ssh_apt", 0, root / "resumed"))
    same_bytes = a["hashes"] == b["hashes"]               # information only (gzip bytes are deterministic now)
    same = same_rows and same_actor
    ok = same and all(complete("both", arm, "3_ssh_apt", 0, root=root / x, require_actor=True, **kw)
                      for x in ("straight", "resumed"))
    print(f"smoke {arm} on {device}: {'PASS' if ok else 'FAIL'} (resume identical: episode rows {same_rows}, "
          f"actor tensors {same_actor}; row-file bytes {same_bytes}); "
          f"seconds {a['wall_seconds']:.1f}; E1 normal / removed / zone-stratified / episode-wide "
          + " / ".join(f"{a['val_fresh'][p]['E1']:.2f}" for p in PARTS))
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["plan", "run", "verify", "summary", "smoke", "preflight"])
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--only-block", choices=["A", "B"])
    ap.add_argument("--arm", default=MAIN_ARM)
    ap.add_argument("--root", default=str(RESULTS))
    ap.add_argument("--require-actor", action="store_true",
                    help="verify: also require each cell's actor.pt with its recorded SHA-256 (not committed to git)")
    a = ap.parse_args(argv)
    root = Path(a.root)
    if a.cmd in ("plan", "verify"):
        P, st, n, no_enc = status_report(a.only_block, root, require_actor=a.require_actor)
        print(f"planned {len(P)} | complete {n.get('complete', 0)} | missing {n.get('missing', 0)} | "
              f"invalid {n.get('invalid', 0)} | without an adopted encoder on this PC {no_enc}")
        for k, v in st.items():
            if v.startswith("invalid"):
                print("  invalid:", *k, "-", v)
        if a.cmd == "verify":
            if locked_stack(root) is None or not (root / "CRITERIA_LOCK.json").exists():
                print("verify: FAIL - results/RUN_STACK.json or CRITERIA_LOCK.json is missing (not a production run)")
                return 1
            ok = n.get("complete", 0) == len(P)
            print("verify:", "OK - every planned cell is complete and valid" if ok else "FAIL - not every planned cell is complete")
            return 0 if ok else 1
        return 0
    if a.cmd == "summary":
        out = summary(root)
        print(f"summary: {out['cells']} -> {root / 'SUMMARY.md'}")
        return 0
    if a.cmd == "preflight":
        return preflight(a.device, a.only_block)
    if a.cmd == "smoke":
        return smoke(a.device, a.arm)
    # run
    DEV.configure(a.device, threads())
    DEV.preflight(a.device)
    lock_criteria(root)
    lock_stack(a.device, root)
    jobs = [(b, c, arm, f, s, a.device, str(root)) for b, c, arm, f, s in plan(a.only_block)]
    tally = collections.Counter()

    def report(kind, msg):
        tally[kind] += 1
        print(time.strftime("%H:%M:%S"), msg, flush=True)

    if a.workers <= 1:
        DEV.configure(a.device, threads())
        for j in jobs:
            report(*_job(j))
    else:
        # A worker that dies (out of memory, driver error) raises BrokenProcessPool for its job and the rest:
        # they are counted as failed and the exit code is 1, instead of the pool waiting forever.
        import multiprocessing as mp
        from concurrent.futures import ProcessPoolExecutor, as_completed
        kw = dict(max_workers=a.workers, mp_context=mp.get_context("spawn"))
        if sys.version_info >= (3, 11):
            kw["max_tasks_per_child"] = 4
        with ProcessPoolExecutor(**kw) as ex:
            futs = {ex.submit(_job, j): j for j in jobs}
            for fu in as_completed(futs):
                try:
                    report(*fu.result())
                except Exception as e:
                    _, c, arm, f, s_, _, _ = futs[fu]
                    report("failed", f"FAILED (worker lost) {c} {arm} {f} s{s_}: {type(e).__name__}: {e}")
    print(f"run finished: {dict(tally)}")
    return 1 if tally.get("failed") else 0


if __name__ == "__main__":
    sys.exit(main())
