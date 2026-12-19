# -*- coding: utf-8 -*-
"""Summary of the concurrent coordination pilot from saved cells (deterministic: same cells -> same bytes).
Decisions use the LOCKED criteria (results/CRITERIA_LOCK.json) when a production run happened in the folder."""
from __future__ import annotations

import collections
import json
from pathlib import Path

import numpy as np

import cell as CL
from common import HERE, paths

CONTRASTS = (("MAPPO - IPPO | Transformer", "allpos_MAPPO", "allpos_IPPO"),
             ("MAPPO - IPPO | NoHistory", "NoHistory_MAPPO", "NoHistory_IPPO"),
             ("Transformer - NoHistory | MAPPO", "allpos_MAPPO", "NoHistory_MAPPO"),
             ("Transformer - NoHistory | IPPO", "allpos_IPPO", "NoHistory_IPPO"))
TABLE = ("E1", "P1", "joint_protection", "cost_per_bundle", "cost_per_tick", "cost_per_command", "denial_rate",
         "high_agent_ticks_per_bundle", "handoffs_reserved_per_bundle", "redirects_engaged_per_bundle",
         "lure_chains_per_bundle", "capacity_blocks_per_bundle", "useful_high_share", "exposed", "depth",
         "reward_per_bundle")


def criteria(root, criteria_path=HERE / "CRITERIA.json"):
    lock = Path(root) / "CRITERIA_LOCK.json"
    cur = paths.sha_lf(criteria_path)
    if lock.exists():
        L = paths.read_json(lock)
        if not str(L["criteria"].get("status", "")).upper().startswith("CONFIRMED"):
            raise ValueError("unconfirmed criteria in run lock")
        if L["sha256"] != cur or L["criteria"] != paths.read_json(criteria_path):
            raise ValueError("criteria lock differs from CRITERIA.json")
        return L["criteria"], L["sha256"], "confirmed and locked at the first run"
    if Path(root).resolve() == CL.RESULTS.resolve():
        raise ValueError("missing production criteria lock")
    return paths.read_json(criteria_path), cur, "NOT locked (no production run in this folder)"


def _v(summary, m):
    x = summary[m]
    return x["value"] if isinstance(x, dict) else x


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return float(np.mean(xs)) if xs else None


def verdict(diffs_by_fold, min_pairs):
    allp = [d for ds in diffs_by_fold.values() for d in ds if d is not None]
    fm = [_mean(ds) for ds in diffs_by_fold.values()]
    if not allp or any(d is None for ds in diffs_by_fold.values() for d in ds) or any(m is None for m in fm):
        return "n/a"
    pos, neg = sum(d > 0 for d in allp), sum(d < 0 for d in allp)
    if pos == 0 and neg == 0:
        return "NO DIFFERENCE"
    if all(m > 0 for m in fm) and pos >= min_pairs:
        return "CONSISTENT +"
    if all(m < 0 for m in fm) and neg >= min_pairs:
        return "CONSISTENT -"
    return "MIXED"


def compute(root=CL.RESULTS, design=None, folds=CL.FOLDS, seeds=CL.SEEDS, arm_names=CL.ARMS):
    root = Path(root)
    crit, crit_sha, crit_note = criteria(root)
    min_pairs = crit["contrasts"]["min_pairs_same_sign"]
    stack_lock = root / "RUN_STACK.json"
    if not stack_lock.exists():
        raise ValueError("missing run stack")
    stack = paths.read_json(stack_lock)["stack"]
    if not isinstance(stack, dict) or stack.get("device") not in ("cpu", "cuda") or not stack.get("torch_threads"):
        raise ValueError("invalid run stack")
    res = {}
    for a, f, s in CL.plan(folds, seeds, arm_names):
        st = CL.cell_status(a, f, s, root, design, stack=stack)
        if st != "complete":
            raise RuntimeError(f"{CL.cell_name(a, f, s)}: {st}; summary needs every planned cell complete")
        res[a, f, s] = paths.read_json(CL.cell_dir(a, f, s, root) / "result.json")
    out = {"pilot": CL.PILOT, "criteria_sha256": crit_sha, "criteria_note": crit_note,
           "stack": stack, "analysis_code_sha256": paths.sha_lf(HERE / "analysis.py"),
           "cells": {CL.cell_name(*k): r["identity_sha256"] for k, r in sorted(res.items())},
           "settings": {}}
    for setting in CL.SETTINGS:
        arm_tab = {a: {m: {"mean": _mean([_v(res[a, f, s]["final"][setting], m) for f in folds for s in seeds]),
                           "by_fold": {f: _mean([_v(res[a, f, s]["final"][setting], m) for s in seeds])
                                       for f in folds}}
                       for m in TABLE} for a in arm_names}
        def decision(metric, differences):
            if set(folds) != set(CL.FOLDS) or set(seeds) != set(CL.SEEDS):
                return "descriptive"
            if setting == crit["contrasts"]["setting_decided"] and metric in crit["contrasts"]["metrics_decided"]:
                return verdict(differences, min_pairs)
            return "descriptive"

        con = {}
        for name, x, y in CONTRASTS:
            if x not in arm_names or y not in arm_names:
                continue
            con[name] = {}
            for m in TABLE:
                by_fold = {}
                for f in folds:
                    ds = []
                    for s in seeds:
                        vx, vy = _v(res[x, f, s]["final"][setting], m), _v(res[y, f, s]["final"][setting], m)
                        ds.append(None if vx is None or vy is None else vx - vy)
                    by_fold[f] = ds
                allp = [d for ds in by_fold.values() for d in ds if d is not None]
                con[name][m] = {"mean": _mean(allp), "by_fold": {f: _mean(ds) for f, ds in by_fold.items()},
                                "pairs_positive": sum(d > 0 for d in allp), "pairs_negative": sum(d < 0 for d in allp),
                                "pairs": len(allp), "verdict": decision(m, by_fold)}
        if all(a in arm_names for a in CL.ARMS):
            inter = {}
            for m in ("E1", "P1", "joint_protection"):
                by_fold = {}
                for f in folds:
                    ds = []
                    for s in seeds:
                        v = [_v(res[a, f, s]["final"][setting], m) for a in CL.ARMS]
                        ds.append(None if None in v else (v[0] - v[1]) - (v[2] - v[3]))
                    by_fold[f] = ds
                allp = [d for ds in by_fold.values() for d in ds if d is not None]
                inter[m] = {"mean": _mean(allp), "by_fold": {f: _mean(ds) for f, ds in by_fold.items()},
                            "pairs_positive": sum(d > 0 for d in allp), "pairs_negative": sum(d < 0 for d in allp),
                            "verdict": decision(m, by_fold)}
            con["interaction (TM - TI) - (NM - NI)"] = inter
        out["settings"][setting] = {"arms": arm_tab, "contrasts": con}

    # engineering: learning check and resources
    need = crit["engineering_pass"]["learning_check_min_cells_per_arm"]
    eng = {}
    for a in arm_names:
        cells_ = [res[a, f, s] for f in folds for s in seeds]
        learned = sum(_v(r["selected_validation"], "E1") > _v(r["untrained_validation"], "E1") for r in cells_)
        eng[a] = {"learned_cells": learned, "cells": len(cells_), "pass": learned >= need if len(cells_) == crit["engineering_pass"]["of_cells_per_arm"] else None,
                  "mean_wall_seconds": _mean([r["wall_seconds"] for r in cells_]),
                  "mean_updates": _mean([r["n_updates"] for r in cells_]),
                  "mean_commands_achieved": _mean([r["commands_achieved"] for r in cells_]),
                  "mean_best_update": _mean([r["best_update"] for r in cells_]),
                  "training_denied_share": _mean([r["denied_share_training"] for r in cells_])}
    out["engineering"] = {"arms": eng, "all_cells_complete_and_valid": True,
                          "pass": (all(e["pass"] for e in eng.values()) if set(res) == set(CL.plan()) else None)}

    # attack pairs: the same pair appears in several folds (reused attacks), primary setting, E1 and P1
    primary = CL.SETTINGS[0]
    pairs = collections.defaultdict(lambda: collections.defaultdict(list))
    seen = collections.defaultdict(set)
    for (a, f, s) in res:
        rows = CL.read_rows(CL.cell_dir(a, f, s, root) / f"rows_{primary}.json.gz")
        for r in rows:
            p = f"{r['run_a']} + {r['run_b']}"
            seen[p].add(f)
            for st in r["streams"]:
                pairs[p][a, "E1"].append(st["dwell"])
                if st["p1"] > 0:
                    pairs[p][a, "P1"].append(st["protected"])
    out["attack_pairs"] = {p: {"folds": sorted(seen[p]),
                               **{f"{a} {m}": _mean(v) for (a, m), v in sorted(d.items())}}
                           for p, d in sorted(pairs.items())}
    attacks = sorted({x for p in pairs for x in p.split(" + ")})
    out["data"] = {"distinct_attacks": attacks, "distinct_pairs": len(pairs),
                   "fold_pairs": sum(len(v) for v in seen.values())}
    return paths._clean(out)


def markdown(s) -> str:
    L = [f"# {s['pilot']}: summary", "",
         "Validation data only. Exploratory engineering pilot. "
         f"{len(s['data']['distinct_attacks'])} distinct attacks, {s['data']['distinct_pairs']} distinct pairs, "
         f"{s['data']['fold_pairs']} fold-pairs: pairs share attacks and repeats are simulation draws, so nothing "
         "here is an independent sample. The overlap of two attacks in time is synthetic.", "",
         f"Criteria: {s['criteria_note']} (sha256 {s['criteria_sha256'][:12]}).", "",
         "## Engineering", "",
         "| Arm | learned cells | pass | wall s/cell | updates | commands | best update | denied share (training) |",
         "|---|---|---|---|---|---|---|---|"]
    f = lambda x, d=3: "-" if x is None else (f"{x:.{d}f}" if isinstance(x, float) else str(x))
    for a, e in s["engineering"]["arms"].items():
        L.append(f"| {a} | {e['learned_cells']}/{e['cells']} | {e['pass']} | {f(e['mean_wall_seconds'], 0)} | "
                 f"{f(e['mean_updates'], 1)} | {f(e['mean_commands_achieved'], 0)} | {f(e['mean_best_update'], 1)} | "
                 f"{f(e['training_denied_share'])} |")
    L += ["", f"Engineering pass: **{s['engineering']['pass']}**", ""]
    for setting, block in s["settings"].items():
        L += [f"## Setting {setting}", "", "| Arm | " + " | ".join(TABLE) + " |", "|---" * (len(TABLE) + 1) + "|"]
        for a, row in block["arms"].items():
            L.append(f"| {a} | " + " | ".join(f(row[m]["mean"]) for m in TABLE) + " |")
        L += ["", "| Contrast | metric | mean | S2 / S3 / S6 | pairs + / - | verdict |", "|---|---|---|---|---|---|"]
        for name, ms in block["contrasts"].items():
            for m in ("E1", "P1", "joint_protection") + (() if name.startswith("interaction") else
                                                          ("cost_per_bundle", "denial_rate",
                                                           "handoffs_reserved_per_bundle",
                                                           "redirects_engaged_per_bundle")):
                x = ms[m]
                L.append(f"| {name} | {m} | {f(x['mean'])} | "
                         + " / ".join(f(v) for v in x["by_fold"].values())
                         + f" | {x['pairs_positive']} / {x['pairs_negative']} | {x['verdict']} |")
        L.append("")
    L += ["## Attack pairs (primary setting; per-stream E1 and P1 pooled over the folds and seeds where the pair "
          "appears)", ""]
    for p, d in s["attack_pairs"].items():
        vals = ", ".join(f"{k} {f(v)}" for k, v in d.items() if k != "folds")
        L.append(f"- {p} (folds {', '.join(d['folds'])}): {vals}")
    return "\n".join(L) + "\n"


def write(root=CL.RESULTS, **kw):
    s = compute(root, **kw)
    paths.write_json(Path(root) / "summary.json", s)
    (Path(root) / "SUMMARY.md").write_text(markdown(s), encoding="utf-8")
    return s


def reproduces(root=CL.RESULTS, **kw):
    """(ok, reason): the saved summary.json equals a fresh recomputation from the saved cells."""
    p = Path(root) / "summary.json"
    if not p.exists():
        return False, "summary.json not written (run: python pilot.py summary)"
    again = json.loads(json.dumps(compute(root, **kw)))
    saved = paths.read_json(p)
    if not CL.close(saved, again):
        return False, "summary.json differs from a recomputation from the saved cells (stale or edited)"
    md = (Path(root) / "SUMMARY.md")
    if not md.exists() or md.read_text(encoding="utf-8") != markdown(saved):
        return False, "SUMMARY.md differs from summary.json"
    return True, "summary.json and SUMMARY.md reproduce from the saved cells"
