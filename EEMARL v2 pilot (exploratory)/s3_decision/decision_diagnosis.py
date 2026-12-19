"""S3 post-hoc decision diagnosis. Frozen policies, validation only, no training.

Run from this directory: python decision_diagnosis.py preflight|run|report|verify --device cuda
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "communication"))
import arbitration as AR
import stage0_cell as SC
import stage0_analysis as SA
import evaluate as EV
import pool as PL
from eemarl import device as DEV
from eemarl.fusion.reliability import RecentError, set_f1_np
from eemarl.envs.rules import ACTIONS
import numpy as np
import torch

C, CL = AR.C, SC.CL
RESULTS = HERE / "results"
STAGE0 = SC.RESULTS
CONTROLS = CL.RESULTS
ARMS = SC.ARMS
SEEDS = SC.SEEDS
FOLD = "S3"
SETTING = SC.SETTING
VERSION = "S3 decision diagnosis 1.0"
_ACTIONS = list(range(AR.E.N_ACTIONS))
_LOADED = C.paths.sha_lf(Path(__file__))


def code_hash():
    if C.paths.sha_lf(Path(__file__)) != _LOADED:
        raise RuntimeError("Diagnostic code changed during execution. Restart the command.")
    SC.stage0_code()
    C.code_identity()
    return _LOADED


def cell_dir(root, arm, seed):
    return Path(root) / arm / f"s{seed}"


def sources(arm, seed, ctrl=CONTROLS, stage=STAGE0, require_actor=True):
    SA.criteria(stage)
    for label, status in (
        ("control", SC.control_status(arm, FOLD, seed, ctrl, None, require_actor=require_actor)),
        ("Stage 0", SC.cell_status(arm, FOLD, seed, stage, ctrl))):
        if status != "complete":
            raise RuntimeError(f"{arm} s{seed} {label}: {status}")
    cdir = CL.cell_dir(arm, FOLD, seed, ctrl)
    sdir = SC.cell_dir(arm, FOLD, seed, stage)
    record = C.paths.read_json(sdir / "stage0.json")
    if not record["replay"]["equal"]:
        raise RuntimeError("Stage 0 normal replay did not reproduce the control")
    return C.paths.fingerprint({"version": VERSION, "code": code_hash(),
        "control": C.paths.sha_file(cdir / "result.json"),
        "stage0": C.paths.sha_file(sdir / "stage0.json"),
        "criteria": C.paths.sha_lf(SA.CRITERIA), "arm": arm, "seed": seed})


@torch.no_grad()
def policy(actor, envs, device):
    arrays = EV.actor_tensors(envs, device)
    logits, gate = actor(*arrays[:4], recent=arrays[4], return_gate=True)
    return arrays, logits.softmax(-1), gate


def result_of(env, slot):
    row = env.row()
    stream = row["streams"][slot]
    return {"E1": stream["dwell"], "P1": stream["protected"] if stream["p1"] else None,
            "depth": stream["depth"], "exposed": stream["exposed"],
            "bundle_E1": sum(s["dwell"] for s in row["streams"]),
            "bundle_protected": [s["protected"] if s["p1"] else None for s in row["streams"]],
            "cost": row["env_cost"], "return": row["env_reward"], "commands": row["commands"]}


@torch.no_grad()
def alternatives(actor, snapshot, proposed, slot, device, batch=EV.BATCH):
    """One change at one tick; other proposals fixed at that tick, then every agent acts normally.
    Uniforms are preserved. Each response branch starts at its own copy of the exact pre-action state.
    """
    ag = AR.E.ZONE_AGENT[AR.ArbitratedEnv.next_command(snapshot.env.streams[slot])[0]]
    branches, first = [], []
    for action in _ACTIONS:
        branch = copy.deepcopy(snapshot)
        actions = np.array(proposed, copy=True)
        actions[ag] = action
        reward, _, info, _ = branch.step(actions)
        rec = next(x for x in info["streams"] if x["s"] == snapshot.env.streams[slot].key)
        first.append({"action": action, "executed": int(info["executed"][ag]),
                      "denied": bool(action in AR.HIGH and info["executed"][ag] not in AR.HIGH),
                      "engaged": bool(rec["engaged"]), "progress_added": bool(not rec["engaged"]),
                      "immediate_reward": float(reward),
                      "target_engagement_probability": (0.0 if snapshot.env.streams[slot].burned else
                          float(snapshot.cfg.efficacy * branch.env.score(
                              snapshot.env.streams[slot].spec.commands[snapshot.env.streams[slot].t],
                              int(info["executed"][ag]))))})
        branches.append(branch)
    live = [i for i, e in enumerate(branches) if not e.done]
    while live:
        for start in range(0, len(live), batch):
            ids = live[start:start + batch]
            _, probs, _ = policy(actor, [branches[i] for i in ids], device)
            acts = probs.argmax(-1).cpu().numpy().reshape(len(ids), AR.A)
            for i, actions in zip(ids, acts):
                branches[i].step(actions)
        live = [i for i in live if not branches[i].done]
    for item, env in zip(first, branches):
        item["outcome"] = result_of(env, slot)
    return branches, first


@torch.no_grad()
def analyse(actor, bank, bundles, saved_rows, saved_traces, cfg, device="cpu", batch=EV.BATCH, heartbeat=None):
    """Reproduce complete normal evaluation, record all eligible goal-threatening decisions. Branch every N_fail event, exposed or not.
    Selection is fixed by the saved normal trace. No cherry-picking by alternative outcomes.
    """
    actor.eval()
    hb = heartbeat or (lambda **kw: None)
    events, baseline_rows = [], []
    recent = RecentError.from_actor(actor) if actor.needs_recent else None
    for start in range(0, len(bundles), batch):
        chunk = bundles[start:start + batch]
        envs, targets = [], []
        for i, bundle in enumerate(chunk, start):
            env = AR.DiagAdapter(cfg, recent_fn=recent).reset(bundle, [bank.table(s) for s in bundle.specs])
            envs.append(env)
            tr = saved_traces[i]
            if tr["key"] != SC._json(bundle.key) or tr["rule"] != "normal":
                raise RuntimeError("Trace does not describe the normal bundle")
            eligible = {s["slot"] for s in tr["streams"] if s["p1"]}
            targets.append({(c[AR.COL["T"]], c[AR.COL["slot"]]): c for c in tr["cmds"]
                            if c[AR.COL["threat"]] and c[AR.COL["slot"]] in eligible
})
        live = list(range(len(envs)))
        chunk_events = []
        while live:
            arrays, probs, gate = policy(actor, [envs[i] for i in live], device)
            acts = probs.argmax(-1).cpu().numpy().reshape(len(live), AR.A)
            for j, i in enumerate(live):
                env = envs[i]
                hits = [(slot, c) for (tick, slot), c in targets[i].items() if tick == env.env.T]
                for slot, c in hits:
                    stream = env.env.streams[slot]
                    ag = c[AR.COL["ag"]]
                    if stream.t != c[AR.COL["t"]] or ag < 0 or acts[j, ag] != c[AR.COL["prop"]]:
                        raise RuntimeError("Normal replay differs at a goal-threatening decision")
                    selected = AR.request_outcome(c) == "N_fail"
                    branch_envs, branches = alternatives(actor, env, acts[j], slot, device) if selected else ([], [])
                    unchanged = int(acts[j, ag])
                    inputs = tuple(x[j * AR.A + ag:j * AR.A + ag + 1].clone() for x in arrays)
                    zero_target = list(inputs)
                    zero_target[1] = inputs[1].clone()
                    zero_target[1][:, slot] = 0
                    p_target = actor(*zero_target[:4], recent=zero_target[4]).softmax(-1)[0]
                    zero_all = list(inputs)
                    zero_all[1] = torch.zeros_like(inputs[1])
                    p_all = actor(*zero_all[:4], recent=zero_all[4]).softmax(-1)[0]
                    h = torch.as_tensor(env.h[slot], device=device)
                    pred = torch.nn.functional.linear(h, actor.reliability_weight,
                                                       actor.reliability_bias).sigmoid().cpu().numpy()
                    reliability, _ = actor.slot_reliability(inputs[1], inputs[4])
                    cmd_id = stream.t
                    if cmd_id == 0:
                        prediction = {"available": False, "reason": "empty history"}
                    else:
                        prediction = {"available": True, "set_f1": set_f1_np(pred, stream.spec.commands[cmd_id]),
                                      "predicted_labels": np.flatnonzero(pred >= 0.3).tolist(),
                                      "actual_labels": list(stream.spec.commands[cmd_id]),
                                      "max_probability": float(pred.max())}
                    row = {"bundle": start + i, "key": chunk[i].key, "slot": slot,
                           "run": stream.key, "tick": env.env.T, "command": cmd_id,
                           "pre_inputs_sha": AR.inputs_digest(env), "exposed_before": bool(stream.burned),
                           "progress_before": stream.progress, "proposed": acts[j].tolist(),
                           "chosen_action": unchanged, "N_fail": selected, "engaged": bool(c[AR.COL["engaged"]]),
                           "probabilities": probs[j * AR.A + ag].cpu().tolist(),
                           "zero_target_history_probabilities": p_target.cpu().tolist(),
                           "zero_all_history_probabilities": p_all.cpu().tolist(),
                           "effective_state_gate_mean": float(gate[j * AR.A + ag].mean()),
                           "history_reliability": float(reliability[0, slot, 0]),
                           "prediction": prediction, "alternatives": branches,
                           "normal_outcome": result_from_saved(saved_rows[start + i], slot)}
                    # A no-change branch must reproduce the selected bundle's whole normal outcome.
                    if selected and branch_envs[unchanged].row({"setting": SETTING}) != saved_rows[start + i]:
                        raise RuntimeError("No-change continuation differs from saved normal evaluation. "
                                           "Batch-dependent actions or invalid snapshot; no report published.")
                    events.append(row)
                    if len(events) % 20 == 0:
                        hb(phase="diagnose", bundles=start, total=len(bundles), goal_decisions=len(events))
                    chunk_events.append(row)
                env.step(acts[j])
            live = [i for i in live if not envs[i].done]
        rows = [env.row({"setting": SETTING}) for env in envs]
        if not SC.compare_rows(rows, saved_rows[start:start + len(chunk)])["equal"]:
            raise RuntimeError("Full normal replay differs from original evaluation")
        traces = SC._json([env.trace() for env in envs])
        if traces != saved_traces[start:start + len(chunk)]:
            raise RuntimeError("Normal trace differs, including pre-action fingerprints")
        expected = sum(len(x) for x in targets)
        if expected != len(chunk_events):
            raise RuntimeError("Selected decisions were missed or duplicated")
        baseline_rows.extend(rows)
        hb(phase="diagnose", bundles=min(start + batch, len(bundles)), total=len(bundles), events=len(events))
    return events, baseline_rows


def result_from_saved(row, slot):
    s = row["streams"][slot]
    return {"E1": s["dwell"], "P1": s["protected"] if s["p1"] else None,
            "depth": s["depth"], "exposed": s["exposed"],
            "bundle_E1": sum(x["dwell"] for x in row["streams"]),
            "bundle_protected": [x["protected"] if x["p1"] else None for x in row["streams"]],
            "cost": row["env_cost"], "return": row["env_reward"], "commands": row["commands"]}


def run_one(arm, seed, device, root=RESULTS):
    ident = sources(arm, seed)
    dest = cell_dir(root, arm, seed)
    record = dest / "result.json"
    if record.exists():
        try:
            old = C.paths.read_json(record)
            p = dest / "decisions.json.gz"
            stage_dir = SC.cell_dir(arm, FOLD, seed, STAGE0)
            if (isinstance(old, dict) and old.get("identity") == ident
                    and old.get("stack") == CL.run_stack(device) and p.exists()
                    and C.paths.sha_file(p) == old.get("rows_sha256")):
                cached = CL.read_rows(p)
                validate_decisions(cached, CL.read_rows(stage_dir / "trace_normal.json.gz"),
                                   CL.read_rows(stage_dir / "rows_normal.json.gz"))
                if len(cached) == old.get("events"):
                    return "skip", f"skip {arm} S3 s{seed}"
        except (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError):
            pass  # Damaged or incompatible diagnostic output is recomputed for this cell.

    actor, bank = SC.load_actor(arm, FOLD, seed, device, CONTROLS, None)
    cfg, _ = C.cells.config()
    bundles = CL.final_bundles(CL.pilot_fold(FOLD), seed, CL.FINAL_REPEATS)
    stage_dir = SC.cell_dir(arm, FOLD, seed, STAGE0)
    rows, traces = [CL.read_rows(stage_dir / x) for x in ("rows_normal.json.gz", "trace_normal.json.gz")]
    events, _ = analyse(actor, bank, bundles, rows, traces, cfg, device,
        heartbeat=lambda **kw: print(f"{arm} s{seed} {kw}", flush=True))
    validate_decisions(events, traces, rows)
    if sources(arm, seed) != ident:
        raise RuntimeError("Diagnostic inputs changed during evaluation")
    sha = CL.write_rows(dest / "decisions.json.gz", events)
    C.paths.write_json(record, {"identity": ident, "arm": arm, "seed": seed, "fold": FOLD,
                                "events": len(events), "rows_sha256": sha, "stack": CL.run_stack(device)})
    return "done", f"done {arm} S3 s{seed}: {len(events)} decisions"


def job(item):
    arm, seed, device, root = item
    DEV.configure(device, 1)
    with PL.single_writer(cell_dir(root, arm, seed) / "writer.lock"):
        return run_one(arm, seed, device, root)


def validate_decisions(rows, traces, normal):
    expected = {}
    for bi, tr in enumerate(traces):
        eligible = {s["slot"] for s in tr["streams"] if s["p1"]}
        for c in tr["cmds"]:
            if c[AR.COL["threat"]] and c[AR.COL["slot"]] in eligible:
                expected[bi, c[AR.COL["slot"]], c[AR.COL["t"]]] = c
    seen = set()
    for r in rows:
        key = (r["bundle"], r["slot"], r["command"])
        if key in seen or key not in expected:
            raise RuntimeError("Duplicate or unexpected goal decision")
        seen.add(key)
        c = expected[key]
        if (r["tick"], r["chosen_action"], r["exposed_before"], r["N_fail"], r["engaged"]) != (
                c[AR.COL["T"]], c[AR.COL["prop"]], bool(c[AR.COL["burned_before"]]),
                AR.request_outcome(c) == "N_fail", bool(c[AR.COL["engaged"]])):
            raise RuntimeError("Decision disagrees with the normal trace")
        if r["key"] != traces[r["bundle"]]["key"] or r["normal_outcome"] != result_from_saved(normal[r["bundle"]], r["slot"]):
            raise RuntimeError("Decision belongs to another bundle or normal outcome")
        for field in ("probabilities", "zero_target_history_probabilities", "zero_all_history_probabilities"):
            p = np.asarray(r[field])
            if p.shape != (6,) or not np.isfinite(p).all() or (p < 0).any() or not np.isclose(p.sum(), 1):
                raise RuntimeError("Invalid action probabilities")
        if int(np.argmax(r["probabilities"])) != r["chosen_action"]:
            raise RuntimeError("Chosen action disagrees with its probabilities")
        if [a["action"] for a in r["alternatives"]] != (_ACTIONS if r["N_fail"] else []):
            raise RuntimeError("Missing or unexpected response replay")
        for alt in r["alternatives"]:
            if alt["executed"] not in (0, alt["action"]) or not np.isfinite(alt["immediate_reward"]):
                raise RuntimeError("Invalid replayed response")
            if any(not np.isfinite(alt["outcome"][m]) for m in ("E1", "P1", "cost", "return")):
                raise RuntimeError("Non-finite replay outcome")
        if r["N_fail"] and r["alternatives"][r["chosen_action"]]["outcome"] != r["normal_outcome"]:
            raise RuntimeError("No-change replay does not match the normal outcome")
    if seen != set(expected):
        raise RuntimeError("Missing goal decisions")


def checked_cells(root):
    cells = []
    for arm in ARMS:
        for seed in SEEDS:
            dest = cell_dir(root, arm, seed)
            r = C.paths.read_json(dest / "result.json")
            if r["identity"] != sources(arm, seed, require_actor=False) or r["stack"] != SC.locked_stack(CONTROLS):
                raise RuntimeError(f"{arm} s{seed}: stale identity or mixed stack")
            p = dest / "decisions.json.gz"
            if C.paths.sha_file(p) != r["rows_sha256"]:
                raise RuntimeError(f"{p}: modified or missing")
            rows = CL.read_rows(p)
            if len(rows) != r["events"]:
                raise RuntimeError("Incorrect event count")
            stage_dir = SC.cell_dir(arm, FOLD, seed, STAGE0)
            validate_decisions(rows, CL.read_rows(stage_dir / "trace_normal.json.gz"),
                               CL.read_rows(stage_dir / "rows_normal.json.gz"))
            cells.append((arm, seed, rows))
    return cells


def mean(values):
    return float(np.mean(values)) if values else None


def report(root):
    data = checked_cells(root)
    lines = ["# S3 decision diagnosis", "", "Post-hoc validation diagnostic on frozen policies. "
             "All eligible goal-threatening decisions are recorded. Every N_fail decision receives six response replays, with exposed decisions separate. "
             "Repeats reuse source attacks. Alternative outcomes are hindsight diagnostics, not a deployable policy.", ""]
    summaries = {}
    for arm, seed, rows in data:
        unexposed = [r for r in rows if r["N_fail"] and not r["exposed_before"]]
        stats = {"goal_decisions": len(rows), "N_fail": sum(r["N_fail"] for r in rows), "unexposed_N_fail": len(unexposed),
                 "chosen_actions": dict(Counter(r["chosen_action"] for r in unexposed)),
                 "prediction_set_f1": mean([r["prediction"]["set_f1"] for r in unexposed if r["prediction"]["available"]]),
                 "high_probability": mean([sum(r["probabilities"][a] for a in AR.HIGH) for r in unexposed]),
                 "zero_target_changes_choice": mean([int(np.argmax(r["zero_target_history_probabilities"]) != r["chosen_action"])
                                                      for r in unexposed]),
                 "alternatives": {}}
        for action in _ACTIONS:
            alts = [(r, r["alternatives"][action]) for r in unexposed]
            stats["alternatives"][action] = {"denial_rate": mean([int(a["denied"]) for r, a in alts]),
                 "engagement_probability": mean([a["target_engagement_probability"] for r, a in alts]),
                 "immediate_reward_delta": mean([a["immediate_reward"] - r["alternatives"][r["chosen_action"]]["immediate_reward"] for r, a in alts])}
            for m in ("E1", "P1", "bundle_E1", "cost", "return"):
                stats["alternatives"][action][m + "_delta"] = mean([
                    a["outcome"][m] - r["normal_outcome"][m] for r, a in alts])
        summaries[f"{arm}/s{seed}"] = stats
        lines += [f"## {arm}, seed {seed}", "", f"Goal decisions {len(rows)}, N_fail {stats['N_fail']}, unexposed N_fail {len(unexposed)}.",
                  f"Chosen response counts {stats['chosen_actions']}.",
                  f"Mean prediction set F1 {stats['prediction_set_f1']}. "
                  f"Mean high-request probability {stats['high_probability']}. "
                  f"Choice change with this stream's history zeroed {stats['zero_target_changes_choice']}.", "",
                  "| Proposed response | denied | Î” target E1 | Î” target P1 | Î” bundle E1 | Î” cost | Î” return |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for a, x in stats["alternatives"].items():
            fmt = lambda v: "N/A" if v is None else f"{v:.4f}"
            lines.append(f"| {a} ({ACTIONS[a]}) | " + " | ".join(fmt(x[k]) for k in
                ("denial_rate", "engagement_probability", "immediate_reward_delta", "E1_delta", "P1_delta", "bundle_E1_delta", "cost_delta", "return_delta")) + " |")
        lines.append("")
    # Match the same run, schedule, repeat, command and simulation draw; histories may have diverged.
    paired = []
    for seed in SEEDS:
        by_arm = {}
        for arm in ARMS:
            rows = next(rows for a, s, rows in data if (a, s) == (arm, seed))
            by_arm[arm] = {(json.dumps(r["key"], sort_keys=True), r["slot"], r["command"]): r for r in rows}
        a, b = (by_arm[x] for x in ARMS)
        common = sorted(a.keys() & b.keys())
        paired.append({"seed": seed, "both_reached_goal_command": len(common), "MAPPO_only": len(a.keys() - b.keys()),
                       "IPPO_only": len(b.keys() - a.keys()),
                       "MAPPO_N_fail_IPPO_engaged": sum(a[k]["N_fail"] and b[k]["engaged"] for k in common),
                       "IPPO_N_fail_MAPPO_engaged": sum(b[k]["N_fail"] and a[k]["engaged"] for k in common),
                       "mean_high_probability_difference": mean([
                           sum(a[k]["probabilities"][i] - b[k]["probabilities"][i] for i in AR.HIGH) for k in common])})
    lines += ["## Paired selection coverage", "", json.dumps(paired, indent=2), "",
              "A zero-history switch changes a trained policy's input at one decision. It does not reproduce a "
              "NoHistory-trained policy. Prediction set F1 concerns technique labels, not goal or zone prediction. "
              "Per-decision counterfactual deltas must not be summed into an episode improvement. "
              "Return includes future policy responses and shared costs; it does not isolate the reward objective."]
    result = {"version": VERSION, "code": code_hash(), "cells": summaries, "pairing": paired}
    C.paths.write_json(Path(root) / "summary.json", result)
    (Path(root) / "SUMMARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=("preflight", "run", "report", "verify"))
    ap.add_argument("--device", choices=("cpu", "cuda"), default="cuda")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--root", type=Path, default=RESULTS)
    args = ap.parse_args(argv)
    if args.workers < 1:
        ap.error("workers must be positive")
    if args.command in ("preflight", "run"):
        DEV.configure(args.device, 1)
        DEV.preflight(args.device)
        current = CL.run_stack(args.device)
        if current != SC.locked_stack(CONTROLS) or current != SC.locked_stack(STAGE0):
            raise RuntimeError("Use the original control and Stage 0 device/software stack")
        for arm in ARMS:
            for seed in SEEDS:
                sources(arm, seed)
        print("PREFLIGHT PASS: 10 actors and S3 Stage 0 cells validated", flush=True)
    if args.command == "run":
        with PL.single_writer(args.root / "run.lock"):
            jobs = [(a, s, args.device, str(args.root)) for a in ARMS for s in SEEDS]
            tally = PL.run_jobs(jobs, "decision_diagnosis:job", args.workers,
                               lambda k, m: print(m, flush=True), extra_paths=[str(HERE)])
            if tally["failed"]:
                return 1
        report(args.root)
    elif args.command == "report":
        report(args.root)
    elif args.command == "verify":
        saved = C.paths.read_json(args.root / "summary.json")
        text = (args.root / "SUMMARY.md").read_text(encoding="utf-8")
        # Compute in memory first; never overwrite a stale report during verification.
        import tempfile
        import shutil
        with tempfile.TemporaryDirectory() as td:
            temp = Path(td)
            for arm in ARMS:
                shutil.copytree(args.root / arm, temp / arm)
            fresh = report(temp)
            if saved != json.loads(json.dumps(fresh)) or text != (temp / "SUMMARY.md").read_text(encoding="utf-8"):
                raise RuntimeError("Report differs from the saved decisions")
        print("VERIFY PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
