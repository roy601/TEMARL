# -*- coding: utf-8 -*-
"""Stage 0 tables and the continuation decision, from the saved cells only (results/stage0/).

The decision uses the criteria copy locked at the first run (CRITERIA_LOCK.json). If any cell's normal replay does
not reproduce its pilot 0.1 rows exactly, every comparison is withheld and only the mismatching cells are listed.
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import numpy as np

import arbitration as AR
import stage0_cell as SC
from analysis import verdict  # concurrent_training's consistency label (descriptive here)

C = AR.C
paths = C.paths
CL = SC.CL
METRICS = ("E1", "P1", "joint_protection", "exposed", "cost_per_bundle", "denial_rate")
CASE_FOLD = "S3"


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return float(np.mean(xs)) if xs else None


def _f(x, sign=False, nd=3):
    if x is None:
        return "N/A"
    return f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"


def criteria(root):
    lock = Path(root) / "CRITERIA_LOCK.json"
    if not lock.exists():
        raise SystemExit(f"{lock} missing: the criteria are locked by the first run")
    lk = paths.read_json(lock)
    return lk["criteria"], lk["sha256"]


def load(root, ctrl_root, design, folds, seeds, arms):
    stack = SC.locked_stack(root)
    status, data = {}, {}
    for a, f, s in SC.plan(folds, seeds, arms):
        st = SC.cell_status(a, f, s, root, ctrl_root, design, stack=stack)
        status[CL.cell_name(a, f, s)] = st
        if st == "complete":
            data[a, f, s] = paths.read_json(SC.cell_dir(a, f, s, root) / "stage0.json")
    return status, data


def val(cell, rule, metric):
    return cell["rules"][rule]["summary"][metric]["value"]


def diff(cell, rule, metric):
    a, b = val(cell, rule, metric), val(cell, "normal", metric)
    return None if a is None or b is None else a - b


def share(cell):
    return cell["rules"]["normal"]["diagnosis"]["slot_denial_associated_loss_share"]


def gate_numbers(data, arm, folds, seeds, g):
    """Both criteria for one learner arm (the gate uses g['learner_arm'] only)."""
    c1g, c2g = g["criterion_1"], g["criterion_2"]
    p1 = {f: [diff(data[arm, f, s], "goal_priority", "P1") for s in seeds] for f in folds}
    fm = {f: _mean(v) for f, v in p1.items()}
    m1 = _mean(list(fm.values()))
    met1 = (m1 is not None and m1 >= c1g["mean_of_fold_means_at_least"]
            and all(v is not None and v > c1g["every_fold_mean_above"] for v in fm.values()))
    sh = {f: [share(data[arm, f, s]) for s in seeds] for f in folds}
    sfm = {f: _mean(v) for f, v in sh.items()}
    m2 = _mean(list(sfm.values()))
    met2 = m2 is not None and m2 >= c2g["at_least"]
    return {"criterion_1": {"fold_means": fm, "mean_of_fold_means": m1, "per_seed": p1, "met": bool(met1)},
            "criterion_2": {"fold_means": sfm, "mean_of_fold_means": m2, "per_seed": sh, "met": bool(met2),
                            "na_cells": sum(v is None for vs in sh.values() for v in vs),
                            "na_folds": [f for f, v in sfm.items() if v is None]}}


def decide(numbers):
    return "CONTINUE to Stage A" if numbers["criterion_1"]["met"] or numbers["criterion_2"]["met"] else \
        "STOP the communication training line for this project (screening rule)"


def _sum_diag(cells_):
    out = {"counts": defaultdict(int), "events": defaultdict(int), "lost_pathways": defaultdict(int),
           "slot_use": defaultdict(int)}
    for c in cells_:
        dg = c["rules"]["normal"]["diagnosis"]
        for part in out:
            for k, v in dg[part].items():
                out[part][k] += v
    return {k: dict(v) for k, v in out.items()}


def representative(root, arm, fold, seed, limit=12):
    """Declared rule: in the normal trace of (arm, fold, seed), for each pathway in arbitration.PATHWAYS order, the
    first lost eligible stream in bundle order, then slot order. Its commands (at most `limit`, the last ones)."""
    traces = CL.read_rows(SC.cell_dir(arm, fold, seed, root) / "trace_normal.json.gz")
    found = {}
    for bi, tr in enumerate(traces):
        for st in tr["streams"]:
            if not (st["p1"] and st["objective"]):
                continue
            cmds = [c for c in tr["cmds"] if c[AR.COL["slot"]] == st["slot"]]
            pcls = {AR.command_class(c) for c in cmds if c[AR.COL["threat"]]
                    and c[AR.COL["progress_after"]] > c[AR.COL["progress_before"]]}
            p = pcls.pop() if len(pcls) == 1 else "multiple"
            if p not in found:
                found[p] = {"bundle_index": bi, "key": tr["key"], "slot": st["slot"], "run": st["run"],
                            "commands": [dict(zip(AR.CMD_COLUMNS, c)) for c in cmds][-limit:],
                            "shown": min(limit, len(cmds)), "of": len(cmds)}
    return {p: found[p] for p in AR.PATHWAYS if p in found}


def compute(root, ctrl_root, design, folds, seeds, arms):
    crit, crit_sha = criteria(root)
    folds, seeds, arms = tuple(folds), tuple(int(s) for s in seeds), tuple(arms)
    status, data = load(root, ctrl_root, design, folds, seeds, arms)
    out = {"stage0": SC.STAGE0, "criteria_sha256": crit_sha, "criteria_status": crit.get("status"),
           "plan": {"folds": folds, "seeds": seeds, "arms": arms}, "status": status,
           "stack": SC.locked_stack(root)}
    if len(data) != len(status):
        out["decision"] = "INCOMPLETE: not every cell is complete and valid"
        return out
    bad = {CL.cell_name(*k): c["replay"]["first_difference"] for k, c in data.items() if not c["replay"]["equal"]}
    out["replay"] = {"cells": len(data), "equal": len(data) - len(bad), "mismatches": bad}
    if bad:
        out["decision"] = ("WITHHELD: the normal replay does not reproduce the pilot 0.1 rows in "
                           f"{len(bad)} cell(s); no Stage 0 comparison is reported")
        return out
    g = crit["gate"]
    min_pairs = crit["consistency"]["min_pairs_same_sign"]
    out["gate"] = {a: gate_numbers(data, a, folds, seeds, g) for a in arms}
    out["gate_arm"] = g["learner_arm"]
    out["decision"] = decide(out["gate"][g["learner_arm"]]) if g["learner_arm"] in arms else \
        "N/A: the gate's learner arm is not in this plan"
    inter, levels = {}, {}
    for a in arms:
        inter[a] = {}
        for rule in AR.RULES[1:]:
            inter[a][rule] = {}
            for m in METRICS:
                by_fold = {f: [diff(data[a, f, s], rule, m) for s in seeds] for f in folds}
                fm = {f: _mean(v) for f, v in by_fold.items()}
                allv = [x for v in by_fold.values() for x in v if x is not None]
                inter[a][rule][m] = {"fold_means": fm, "mean_of_fold_means": _mean(list(fm.values())),
                                     "positive_pairs": sum(x > 0 for x in allv),
                                     "negative_pairs": sum(x < 0 for x in allv), "pairs": len(allv),
                                     "label": verdict(by_fold, min_pairs), "per_seed": by_fold}
        levels[a] = {rule: {m: {f: _mean([val(data[a, f, s], rule, m) for s in seeds]) for f in folds}
                            for m in METRICS} for rule in AR.RULES}
    out["interventions"], out["levels"] = inter, levels
    out["diagnosis"] = {a: {f: dict(_sum_diag([data[a, f, s] for s in seeds]),
                               share_fold_mean=_mean([share(data[a, f, s]) for s in seeds]),
                               share_per_seed=[share(data[a, f, s]) for s in seeds],
                               changed={rule: sum(data[a, f, s]["rules"][rule]["diagnosis"]["counts"]
                                                  ["changed_decisions"] for s in seeds) for rule in AR.RULES[1:]},
                               paired={rule: {k: sum(data[a, f, s]["paired"][rule][k] for s in seeds)
                                              for k in data[a, f, seeds[0]]["paired"][rule]}
                                       for rule in AR.RULES[1:]})
                            for f in folds} for a in arms}
    case = CASE_FOLD if CASE_FOLD in folds else folds[0]
    pair = ("allpos_MAPPO", "allpos_IPPO")
    if all(a in arms for a in pair):
        rows = []
        for s in seeds:
            cm, ci = data[pair[0], case, s], data[pair[1], case, s]
            dm, di = cm["rules"]["normal"]["diagnosis"], ci["rules"]["normal"]["diagnosis"]
            row = {"seed": s, "P1": val(cm, "normal", "P1") - val(ci, "normal", "P1"),
                   "lost": dm["counts"]["lost"] - di["counts"]["lost"]}
            for k in ("D_fail", "N_fail", "G_fail", "X"):
                row[k] = dm["events"][k] - di["events"][k]
            row["denials"] = dm["counts"]["denials"] - di["counts"]["denials"]
            sm, si = share(cm), share(ci)
            row["share"] = None if sm is None or si is None else sm - si
            rows.append(row)
        out["case_study"] = {"fold": case, "seedwise_mappo_minus_ippo": rows,
                             "representative_rule": "normal trace of seed " + str(seeds[0]) + "; per pathway the "
                             "first lost eligible stream in bundle order, then slot order; last 12 commands",
                             "representative": {a: representative(root, a, case, seeds[0]) for a in pair}}
    return out


# ── report ───────────────────────────────────────────────────────────────────────────────────────────────

DIAG_ROWS = (
    ("eligible streams", ("counts", "eligible")), ("lost eligible streams", ("counts", "lost")),
    ("D_fail commands (denied, not engaged)", ("events", "D_fail")),
    ("D_success commands (denied, engaged)", ("events", "D_success")),
    ("N_fail commands (no high request, not engaged)", ("events", "N_fail")),
    ("N_success commands (no high request, engaged)", ("events", "N_success")),
    ("G_fail commands (high granted, not engaged)", ("events", "G_fail")),
    ("G_success commands (high granted, engaged)", ("events", "G_success")),
    ("X commands (stream already exposed)", ("events", "X")), ("U commands (undefended zone)", ("events", "U")),
    ("lost via D_fail", ("lost_pathways", "D_fail")), ("lost via N_fail", ("lost_pathways", "N_fail")),
    ("lost via G_fail", ("lost_pathways", "G_fail")), ("lost via X", ("lost_pathways", "X")),
    ("lost via U", ("lost_pathways", "U")), ("lost via multiple pathways", ("lost_pathways", "multiple")),
    ("lost with >= 1 D_fail command", ("counts", "lost_with_D_fail")),
    ("eligible streams with a partner event", ("counts", "partner_event_streams")),
    ("eligible streams with a partner failure", ("counts", "partner_failure_streams")),
    ("lost streams with a partner failure", ("counts", "lost_partner_failure")),
    ("high requests", ("counts", "high_requests")), ("denials", ("counts", "denials")),
    ("executed high responses", ("counts", "executed_high")),
    ("  used at a goal-threatening command", ("slot_use", "threat")),
    ("  used at another command (unexposed stream)", ("slot_use", "command")),
    ("  used only at exposed streams", ("slot_use", "exposed_stream")),
    ("  partner-only (no command, took a handoff)", ("slot_use", "partner_only")),
    ("  no command and no handoff", ("slot_use", "no_command")),
)


def markdown(s):
    L = ["# Stage 0: arbitration diagnosis (EEMARL v2 communication plan, exploratory)", "",
         "Validation data only. Pilot 0.1 policies are re-evaluated (no training) on their own final bundles, primary "
         "setting (K=1, 1-tick hold, dead-end 0). Part 1 counts are **associations**; Part 2 rule changes are "
         "**interventions on these policies** and say nothing about what a communicating policy could learn. "
         "No confirmatory claim.", "",
         f"Criteria: locked copy sha256 `{s['criteria_sha256'][:12]}` ({str(s['criteria_status'])[:60]}...).", ""]
    if s.get("stack"):
        st = s["stack"]
        L += [f"Stack: {st.get('device')} {st.get('gpu') or ''} torch {st.get('torch')} CUDA {st.get('cuda')}, "
              f"{st.get('torch_threads')} thread(s) per worker.", ""]
    if "replay" not in s:
        L += [f"**{s['decision']}**", ""] + [f"- {k}: {v}" for k, v in s["status"].items() if v != "complete"]
        return "\n".join(L) + "\n"
    r = s["replay"]
    L += ["## Replay check", "",
          f"{r['equal']} of {r['cells']} cells reproduce their saved pilot 0.1 primary rows exactly under the normal rule.",
          ""]
    if r["mismatches"]:
        L += [f"**{s['decision']}**", ""] + [f"- {k}: {v}" for k, v in r["mismatches"].items()]
        return "\n".join(L) + "\n"
    arms = s["plan"]["arms"]
    folds = s["plan"]["folds"]
    ga = s["gate_arm"]
    L += ["## Decision (gate arm " + ga + "; other learners reported alongside, not used)", "",
          "| | " + " | ".join(arms) + " |", "|---|" + "---|" * len(arms)]
    g = s["gate"]
    L.append("| criterion 1: goal_priority − normal P1, mean of fold means | "
             + " | ".join(_f(g[a]["criterion_1"]["mean_of_fold_means"], True) for a in arms) + " |")
    L.append("| fold means " + " / ".join(folds) + " | "
             + " | ".join(" / ".join(_f(g[a]["criterion_1"]["fold_means"][f], True) for f in folds) for a in arms) + " |")
    L.append("| criterion 1 met (≥ +0.03 and every fold mean > 0) | "
             + " | ".join("yes" if g[a]["criterion_1"]["met"] else "no" for a in arms) + " |")
    L.append("| criterion 2: slot denial-associated loss share, mean of fold means | "
             + " | ".join(_f(g[a]["criterion_2"]["mean_of_fold_means"]) for a in arms) + " |")
    L.append("| fold means " + " / ".join(folds) + " | "
             + " | ".join(" / ".join(_f(g[a]["criterion_2"]["fold_means"][f]) for f in folds) for a in arms) + " |")
    L.append("| criterion 2 met (≥ 0.20) | "
             + " | ".join("yes" if g[a]["criterion_2"]["met"] else "no" for a in arms) + " |")
    L += ["", f"**Decision: {s['decision']}.**", "",
          "The gate is a time-saving screening rule. A STOP is not evidence against communication: Stage 0 only "
          "reassigns the slot among the current policy's own requests. The share is an association: a denied high "
          "response is not known to have engaged the command.", ""]
    L += ["## Part 2: interventions (rule − normal, mean of fold means; positive / negative pairs; label "
          "descriptive)", ""]
    for a in arms:
        L += [f"### {a}", "", "| rule | metric | mean | " + " | ".join(folds) + " | +/− of pairs | label |",
              "|---|---|---|" + "---|" * len(folds) + "---|---|"]
        for rule in AR.RULES[1:]:
            for m in METRICS:
                x = s["interventions"][a][rule][m]
                L.append(f"| {rule} | {m} | {_f(x['mean_of_fold_means'], True)} | "
                         + " | ".join(_f(x["fold_means"][f], True) for f in folds)
                         + f" | {x['positive_pairs']}/{x['negative_pairs']} of {x['pairs']} | {x['label']} |")
        L += ["", "Normal-rule levels (fold means): "
              + "; ".join(f"{m} " + " / ".join(_f(s["levels"][a]["normal"][m][f]) for f in folds)
                          for m in ("E1", "P1", "joint_protection")), ""]
        L += ["Paired streams (sum over seeds): " + "; ".join(
            f"{rule} {f}: lost→protected {s['diagnosis'][a][f]['paired'][rule]['lost_under_normal_protected_under_rule']}"
            f", protected→lost {s['diagnosis'][a][f]['paired'][rule]['protected_under_normal_lost_under_rule']}"
            f", changed decisions {s['diagnosis'][a][f]['changed'][rule]}"
            for rule in AR.RULES[1:] for f in folds), ""]
    L += ["## Part 1: how protection was lost under the normal rule (sums over seeds; association only)", ""]
    for a in arms:
        L += [f"### {a}", "", "| | " + " | ".join(folds) + " |", "|---|" + "---|" * len(folds)]
        for label, (part, key) in DIAG_ROWS:
            L.append(f"| {label} | " + " | ".join(str(s["diagnosis"][a][f][part].get(key, 0)) for f in folds) + " |")
        L.append("| slot denial-associated loss share (mean of cells) | "
                 + " | ".join(_f(s["diagnosis"][a][f]["share_fold_mean"]) for f in folds) + " |")
        L.append("")
    cs = s.get("case_study")
    if cs:
        f = cs["fold"]
        L += [f"## {f} case study", "", "| | allpos_MAPPO | allpos_IPPO |", "|---|---|---|"]
        for label, (part, key) in DIAG_ROWS:
            L.append(f"| {label} | " + " | ".join(str(s["diagnosis"][a][f][part].get(key, 0))
                                                  for a in ("allpos_MAPPO", "allpos_IPPO")) + " |")
        L += ["", "Seed-wise MAPPO − IPPO (normal rule):", "",
              "| seed | P1 | lost | D_fail | N_fail | G_fail | X | denials | share |", "|---|---|---|---|---|---|---|---|---|"]
        for r in cs["seedwise_mappo_minus_ippo"]:
            L.append(f"| {r['seed']} | {_f(r['P1'], True)} | {r['lost']:+d} | {r['D_fail']:+d} | {r['N_fail']:+d} | "
                     f"{r['G_fail']:+d} | {r['X']:+d} | {r['denials']:+d} | {_f(r['share'], True)} |")
        L += ["", f"Representative traces ({cs['representative_rule']}). Columns: T tick, t command, zone, agent, "
              "threat, req, granted, prop(osed), d (executed), engaged, burned_before, progress before→after.", ""]
        for a, reps in cs["representative"].items():
            for p, rep in reps.items():
                L += [f"**{a}, lost via {p}**: bundle {rep['bundle_index']} ({rep['key']['run_a']} + "
                      f"{rep['key']['run_b']}, offsets {rep['key']['offset_a']}/{rep['key']['offset_b']}, repeat "
                      f"{rep['key']['repeat']}), stream {rep['run']}, last {rep['shown']} of {rep['of']} commands", "",
                      "| T | t | zone | agent | threat | req | granted | prop | d | engaged | burned | progress |",
                      "|---|---|---|---|---|---|---|---|---|---|---|---|"]
                for c in rep["commands"]:
                    L.append(f"| {c['T']} | {c['t']} | {c['nz']} | {c['ag']} | {c['threat']} | {c['req']} | "
                             f"{c['granted']} | {c['prop']} | {c['d']} | {c['engaged']} | {c['burned_before']} | "
                             f"{c['progress_before']}→{c['progress_after']} |")
                L.append("")
    return "\n".join(L) + "\n"


def write(root, ctrl_root, design, folds, seeds, arms):
    s = compute(root, ctrl_root, design, folds, seeds, arms)
    paths.write_json(Path(root) / "stage0_summary.json", s)
    (Path(root) / "STAGE0_SUMMARY.md").write_text(markdown(paths._clean(s)), encoding="utf-8")
    return s


def reproduces(root, ctrl_root, design, folds, seeds, arms):
    p = Path(root) / "stage0_summary.json"
    if not p.exists():
        return False, "stage0_summary.json missing (run summary)"
    import json
    now = json.loads(json.dumps(paths._clean(compute(root, ctrl_root, design, folds, seeds, arms))))
    if not CL.close(paths.read_json(p), now):
        return False, "stage0_summary.json does not reproduce from the cells"
    if (Path(root) / "STAGE0_SUMMARY.md").read_text(encoding="utf-8") != markdown(now):
        return False, "STAGE0_SUMMARY.md does not reproduce from the cells"
    return True, None
