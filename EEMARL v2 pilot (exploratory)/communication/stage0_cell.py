# -*- coding: utf-8 -*-
"""One Stage 0 cell (learner arm, fold, seed): reload the pilot 0.1 actor, replay its final evaluation on the
primary setting under the normal rule, check the replay against the saved rows, then run the two interventions on
the same bundles. No training. Part of the Stage 0 cell identity (with arbitration.py); the command line, worker
pool and summary are in diagnose.py and stage0_analysis.py.

Saved per cell (results/stage0/cells/<arm>/<fold>/s<seed>/):
  stage0.json                identity, control identity, replay check, per-rule summaries and diagnosis, pairing
  rows_<rule>.json.gz        one row per bundle, pilot 0.1 format (setting primary_K1_dead0)
  trace_<rule>.json.gz       compact per-command and per-tick trace (arbitration.CMD_COLUMNS / TICK_COLUMNS)
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import torch

import arbitration as AR
import actor as AC
import cell as CL
import evaluate as EV
from eemarl import device as DEV  # noqa: F401  (configured by the caller)
from eemarl.encoders import registry

C, S = AR.C, AR.S
paths = C.paths
HERE = AR.HERE
STAGE0 = "EEMARL v2 communication plan Stage 0, arbitration diagnosis 1.0 (2026-12-19)"
SETTING = "primary_K1_dead0"
ARMS = ("allpos_MAPPO", "allpos_IPPO")
FOLDS, SEEDS = CL.FOLDS, CL.SEEDS
RESULTS = HERE / "results" / "stage0"
IDENTITY_FILES = ("arbitration.py", "stage0_cell.py")


def plan(folds=FOLDS, seeds=SEEDS, arm_names=ARMS):
    return [(a, f, s) for a in arm_names for f in folds for s in seeds]


def cell_dir(arm, fold_id, seed, root=RESULTS):
    return Path(root) / "cells" / arm / fold_id / f"s{seed}"


def locked_stack(root):
    lock = Path(root) / "RUN_STACK.json"
    return paths.read_json(lock)["stack"] if lock.exists() else None


def control_status(arm, fold_id, seed, ctrl_root, design, require_actor=True):
    """The pilot 0.1 cell, checked with concurrent_training's own validator (identity, rows, actor hash, stack)."""
    return CL.cell_status(arm, fold_id, seed, ctrl_root, design, require_actor=require_actor,
                          stack=locked_stack(ctrl_root))


def expected_identity(arm, fold_id, seed, ctrl_root, design):
    r = paths.read_json(CL.cell_dir(arm, fold_id, seed, ctrl_root) / "result.json")
    return paths.fingerprint({"stage0": STAGE0, "cell": [arm, fold_id, seed],
                              "control_identity": r["identity_sha256"], "control_actor": r["actor_pt_sha256"],
                              "control_rows": r["hashes"][f"rows_{SETTING}"],
                              "numerical": C.code_identity(),
                              "stage0_code": {f: paths.sha_lf(HERE / f) for f in IDENTITY_FILES},
                              "rules": AR.RULES, "random_seed": AR.RANDOM_SEED, "setting": SETTING,
                              "design": CL.design_of(design)})


def _json(x):
    return json.loads(json.dumps(paths._clean(x)))


def compare_rows(new_rows, saved_rows):
    """Exact equality of bundle rows after the JSON round trip used for the saved files."""
    new = _json(new_rows)
    if new == saved_rows:
        return {"equal": True, "bundles": len(new), "first_difference": None}
    if len(new) != len(saved_rows):
        return {"equal": False, "bundles": len(new), "first_difference": f"{len(new)} rows, saved {len(saved_rows)}"}
    for i, (a, b) in enumerate(zip(new, saved_rows)):
        if a != b:
            keys = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
            return {"equal": False, "bundles": len(new), "first_difference": f"bundle {i}: fields {keys[:8]}"}
    return {"equal": False, "bundles": len(new), "first_difference": "unknown"}


def saved_control_rows(arm, fold_id, seed, ctrl_root):
    return CL.read_rows(CL.cell_dir(arm, fold_id, seed, ctrl_root) / f"rows_{SETTING}.json.gz")


def load_actor(arm, fold_id, seed, device, ctrl_root, design):
    """The selected pilot 0.1 actor and its history bank, built as cell.run_cell built them."""
    d = CL.design_of(design)
    a = C.arms.get(arm)
    src = CL.cell_dir(arm, fold_id, seed, ctrl_root)
    r = paths.read_json(src / "result.json")
    fold = CL.pilot_fold(fold_id)
    model, rec = registry.load(a.encoder, fold, seed, device,
                               out_root=Path(d["enc_root"]) if d["enc_root"] else None) if a.encoder else (None, None)
    if (rec["checkpoint_sha256"] if rec else None) != r["encoder_checkpoint_sha256"]:
        raise RuntimeError(f"{arm}/{fold_id}/s{seed}: encoder checkpoint differs from the control cell's")
    bank = C.M.HistoryBank(model, C.cells.data.W, device, h_zero=(model is None))
    actor = AC.build_actor(a.fusion).to(device)
    actor.configure_reliability(model)
    actor.load_state_dict(torch.load(src / "actor.pt", map_location=device, weights_only=True))
    return actor, bank


def run_cell(arm, fold_id, seed, device="cpu", root=RESULTS, ctrl_root=CL.RESULTS, design=None, heartbeat=None):
    t0 = time.time()
    d = CL.design_of(design)
    hb = heartbeat or (lambda **kw: None)
    name = CL.cell_name(arm, fold_id, seed)
    st = control_status(arm, fold_id, seed, ctrl_root, d)
    if st != "complete":
        raise RuntimeError(f"control cell {name} in {ctrl_root}: {st}")
    ident = expected_identity(arm, fold_id, seed, ctrl_root, d)
    cfg, _ = C.cells.config()
    fold = CL.pilot_fold(fold_id)
    hb(phase="load")
    actor, bank = load_actor(arm, fold_id, seed, device, ctrl_root, d)
    fb = CL.final_bundles(fold, seed, d["final_repeats"])
    keys = [b.key for b in fb]
    dest = cell_dir(arm, fold_id, seed, root)
    dest.mkdir(parents=True, exist_ok=True)
    per_rule, rows_of = {}, {}
    replay = None
    for rule in AR.RULES:
        hb(phase=f"rule {rule}")
        rows, traces = AR.diag_evaluate(actor, fb, bank, cfg, S.SETTINGS[SETTING], device, setting=SETTING,
                                        rule=rule, cell_seed=seed)
        why = CL.check_rows(_json(rows), keys, SETTING, fb, cfg.goal_steps)
        if why:
            raise RuntimeError(f"{name} {rule}: {why}")
        per_rule[rule] = {"rows_sha256": CL.write_rows(dest / f"rows_{rule}.json.gz", rows),
                          "trace_sha256": CL.write_rows(dest / f"trace_{rule}.json.gz", traces),
                          "summary": EV.summarise(rows), "diagnosis": _json(AR.classify(traces))}
        rows_of[rule] = rows
        if rule == "normal":
            replay = compare_rows(rows, saved_control_rows(arm, fold_id, seed, ctrl_root))
    out = {"stage0": STAGE0, "identity_sha256": ident, "arm": arm, "learner": C.arms.get(arm).learner,
           "fold": fold_id, "seed": seed, "setting": SETTING, "design": d, "bundles": len(fb),
           "control": {"root": str(Path(ctrl_root).resolve()), "status": st},
           "replay": replay, "rules": per_rule,
           "paired": {rule: AR.paired(rows_of["normal"], rows_of[rule]) for rule in AR.RULES[1:]},
           "stack": CL.run_stack(device), "software": paths.software(), "device": str(device),
           "wall_seconds": time.time() - t0}
    if expected_identity(arm, fold_id, seed, ctrl_root, d) != ident:
        raise RuntimeError(f"{name}: inputs changed during the run; retry with stable inputs")
    paths.write_json(dest / "stage0.json", out)
    hb(phase="done")
    return out


def cell_status(arm, fold_id, seed, root=RESULTS, ctrl_root=CL.RESULTS, design=None, stack=None):
    """'complete', 'missing' or 'invalid: <reason>'. Recomputes every stored number from the saved files."""
    dest = cell_dir(arm, fold_id, seed, root)
    p = dest / "stage0.json"
    if not p.exists():
        return "missing"
    try:
        s0 = paths.read_json(p)
        exp = expected_identity(arm, fold_id, seed, ctrl_root, design)
    except (OSError, ValueError, KeyError, TypeError) as ex:
        return f"invalid: cannot read stage0.json or the control cell ({type(ex).__name__}: {ex})"
    if not isinstance(s0, dict) or s0.get("identity_sha256") != exp:
        return "invalid: identity differs (other control cell, code or design)"
    if stack is not None and s0.get("stack") != stack:
        return "invalid: produced on another device/software stack than RUN_STACK.json"
    try:
        cfg, _ = C.cells.config()
        fb = CL.final_bundles(CL.pilot_fold(fold_id), seed, CL.design_of(design)["final_repeats"])
        keys = [b.key for b in fb]
        if set(s0["rules"]) != set(AR.RULES):
            return "invalid: not exactly the declared rules"
        rows_of = {}
        for rule in AR.RULES:
            rec = s0["rules"][rule]
            for kind in ("rows", "trace"):
                f = dest / f"{kind}_{rule}.json.gz"
                if not f.exists() or paths.sha_file(f) != rec[f"{kind}_sha256"]:
                    return f"invalid: {kind}_{rule} missing or changed"
            rows = CL.read_rows(dest / f"rows_{rule}.json.gz")
            why = CL.check_rows(rows, keys, SETTING, fb, cfg.goal_steps)
            if why:
                return f"invalid: {rule}: {why}"
            if not CL.close(rec["summary"], EV.summarise(rows)):
                return f"invalid: stored {rule} summary differs from its rows"
            traces = CL.read_rows(dest / f"trace_{rule}.json.gz")
            if [t["key"] for t in traces] != _json(keys) or any(t["rule"] != rule for t in traces):
                return f"invalid: trace_{rule} covers other bundles or another rule"
            if not CL.close(rec["diagnosis"], _json(AR.classify(traces))):
                return f"invalid: stored {rule} diagnosis differs from its trace"
            rows_of[rule] = rows
        for rule in AR.RULES[1:]:
            if s0["paired"][rule] != AR.paired(rows_of["normal"], rows_of[rule]):
                return f"invalid: stored pairing for {rule} differs from the rows"
        if s0["replay"] != compare_rows(rows_of["normal"], saved_control_rows(arm, fold_id, seed, ctrl_root)):
            return "invalid: stored replay check differs from the control's saved rows"
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as ex:
        return f"invalid: malformed Stage 0 data ({type(ex).__name__}: {ex})"
    return "complete"
