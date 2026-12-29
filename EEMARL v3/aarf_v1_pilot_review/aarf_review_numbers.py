#!/usr/bin/env python3
"""Review numbers for the role-network pilot v0.2 (EEMARL v3/aarf_v1_pilot).

Standard library only. Reads the committed aarf_v1_pilot/results_v0_2 files
(saved in commit 2478273ab) and changes nothing there. Development data:
folds S2/S3, reused validation attacks, fresh report draws. Not held-out evidence.

    python aarf_review_numbers.py
    python aarf_review_numbers.py --out review_numbers.json

1. Episode return = the sum of the per-tick team training reward saved in each
   row's trace_steps (engagement + technique bonus - exposure - response costs
   + chain bonus - 5 per newly lost eligible stream; aarf_v1_pilot/README.md,
   "Reward, metrics and CF"), averaged over the bundles of a cell.
   - learners: cells/<arm>/<fold>/s<seed>/rows.json.gz (selected policy),
     rows_initial.json.gz (update 0), rows_final.json.gz (last update);
   - rules on the SAME report bundles: matched_rules/<fold>/s<seed>/<rule>.json.gz
     (the pairing is checked bundle by bundle);
   - rules on the audit bundles: audit_rows/<fold>/s<seed>/<rule>.json.gz
     (other draws, so only comparable with each other).
   Fold and overall values are means over cells (fold x seed), as in SUMMARY.md
   (aarf_v1_pilot/run_role.py summary()). Section 1d compares each learner cell
   with the protocol and with the best uncoordinated matched rule of the same cell.
   Also counted: learner report bundles with any handoff or collection command.
2. Training handoffs per cell = the sum of diagnostics[u]['handoffs'] over all updates.
3. High-response share in training = proposed responses 2 and 5 / all proposals,
   mean over updates 1-5 and over the last 20 updates (diagnostics proposed_counts).
4. Check: the per-cell aggregates (same definitions as aarf_v1_pilot/learning.py
   aggregate()) reproduce every "overall" line of results_v0_2/SUMMARY.md to its
   4 printed decimals. Any mismatch stops the script.
"""
import argparse
import gzip
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = HERE.parent / "aarf_v1_pilot" / "results_v0_2"
ARMS = ("v1_MAPPO", "v1_MAPPO_CF", "v1_IPPO", "v1_IPPO_CF")
FOLDS = ("S2", "S3")
SEEDS = (0, 1, 2)
HIGH = (2, 5)  # high_environment (trap) and high_persona (collection)
LEARNER_FILES = {"initial": "rows_initial.json.gz", "selected": "rows.json.gz",
                 "final": "rows_final.json.gz"}
# Matched rules that cannot or do not run the trap -> handoff -> collection chain.
UNCOORDINATED = ("fixed_1", "local_greedy", "no_handoffs", "idle_fixed_1", "idle_local_greedy")
SUMMARY_FIELDS = ("E1", "P1", "depth", "cost", "cost_per_engaged")
MEAN_FIELDS = SUMMARY_FIELDS + ("handoffs", "collection_commands", "return")


def fail(msg):
    sys.exit(f"STOP: {msg}")


def load_rows(path):
    if not path.is_file():
        fail(f"missing {path}")
    with gzip.open(path, "rt", encoding="utf-8") as f:
        rows = json.load(f)
    if not isinstance(rows, list) or not rows:
        fail(f"empty or malformed rows: {path}")
    return rows


def episode_return(row):
    steps = row["trace_steps"]
    if len(steps) != row["ticks"]:
        fail(f"trace length {len(steps)} != ticks {row['ticks']}")
    total = math.fsum(s["reward"] for s in steps)
    if not math.isfinite(total):
        fail("non-finite reward in a trace")
    return total


def bundle_keys(rows):
    return [(tuple(r["runs"]), tuple(r["offsets"])) for r in rows]


def mean(xs):
    xs = list(xs)
    return math.fsum(xs) / len(xs)


def aggregate(rows):
    """One cell: same definitions as aarf_v1_pilot/learning.py aggregate(), plus the mean return."""
    n = len(rows)
    el = sum(r["eligible"] for r in rows)
    if not el:
        fail("a cell without eligible streams")
    return {
        "episodes": n,
        "E1": mean(r["E1"] for r in rows),
        "P1": sum(r["protected"] for r in rows) / el,
        "depth": mean(r["depth"] for r in rows),
        "cost": mean(r["cost"] for r in rows),
        "cost_per_engaged": math.fsum(r["cost"] for r in rows)
        / max(1, math.fsum(r["E1"] * 2 for r in rows)),
        "handoffs": mean(r["handoffs"] for r in rows),
        "collection_commands": mean(r["collection_commands"] for r in rows),
        "return": mean(episode_return(r) for r in rows),
    }


def over_cells(cells):
    """SUMMARY.md style: mean over cells of each cell's aggregate."""
    out = {k: mean(c[k] for c in cells) for k in MEAN_FIELDS}
    out["cells"] = len(cells)
    out["episodes"] = sum(c["episodes"] for c in cells)
    return out


def by_fold(cell_aggs):
    """{(fold, seed): agg} -> {'overall', 'S2', 'S3'} means over cells."""
    return {"overall": over_cells([cell_aggs[(f, s)] for f in FOLDS for s in SEEDS]),
            **{f: over_cells([cell_aggs[(f, s)] for s in SEEDS]) for f in FOLDS}}


def summary_overall(path):
    """Parse the 'overall' lines of SUMMARY.md: {(name, checkpoint): {field: value}}."""
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 8 and cells[0] == "overall":
            out[(cells[1], cells[2])] = dict(zip(SUMMARY_FIELDS, map(float, cells[3:8])))
    if not out:
        fail(f"no overall lines parsed from {path}")
    return out


def check_summary(expected, name, checkpoint, agg, checked):
    exp = expected.get((name, checkpoint))
    if exp is None:
        return
    for field in SUMMARY_FIELDS:
        got = float(f"{agg[field]:.4f}")
        if got != exp[field]:
            fail(f"SUMMARY.md mismatch {name}/{checkpoint} {field}: file {exp[field]} vs recomputed {got}")
    checked.append(f"{name}/{checkpoint}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="results_v0_2 folder")
    ap.add_argument("--out", type=Path, help="optional JSON output path")
    args = ap.parse_args()
    root = args.root.resolve()
    expected = summary_overall(root / "SUMMARY.md")
    checked = []

    # ---- 1a. learners on the report bundles -------------------------------------------------
    report_keys, learners = {}, {}
    chained = {kind: [0, 0] for kind in LEARNER_FILES}  # bundles with a handoff or collection / all
    for arm in ARMS:
        for kind, fn in LEARNER_FILES.items():
            cells = {}
            for f in FOLDS:
                for s in SEEDS:
                    rows = load_rows(root / "cells" / arm / f / f"s{s}" / fn)
                    keys = bundle_keys(rows)
                    if report_keys.setdefault((f, s), keys) != keys:
                        fail(f"report bundles differ: {arm} {f} s{s} {kind}")
                    cells[(f, s)] = aggregate(rows)
                    chained[kind][0] += sum(1 for r in rows if r["handoffs"] > 0 or r["collection_commands"] > 0)
                    chained[kind][1] += len(rows)
            learners[(arm, kind)] = {"folds": by_fold(cells), "cells": cells}
            check_summary(expected, arm, kind, learners[(arm, kind)]["folds"]["overall"], checked)

    # ---- 1b. rules on the same report bundles ------------------------------------------------
    matched = {}
    for f in FOLDS:
        for s in SEEDS:
            for p in sorted((root / "matched_rules" / f / f"s{s}").glob("*.json.gz")):
                rule = p.name[: -len(".json.gz")]
                rows = load_rows(p)
                if bundle_keys(rows) != report_keys[(f, s)]:
                    fail(f"matched rule bundles differ from the learners': {rule} {f} s{s}")
                matched.setdefault(rule, {})[(f, s)] = aggregate(rows)
    for rule, cells in matched.items():
        if len(cells) != len(FOLDS) * len(SEEDS):
            fail(f"matched rule {rule} is missing cells")
        matched[rule] = {"folds": by_fold(cells), "cells": cells}
        check_summary(expected, rule, "matched rule", matched[rule]["folds"]["overall"], checked)
    if len(checked) != len(expected):
        missing = sorted(set(f"{a}/{b}" for a, b in expected) - set(checked))
        fail(f"SUMMARY.md overall lines not recomputed: {missing}")

    # ---- 1c. rules on the audit bundles (other draws) ---------------------------------------
    audit_keys, audit = {}, {}
    for f in FOLDS:
        for s in SEEDS:
            for p in sorted((root / "audit_rows" / f / f"s{s}").glob("*.json.gz")):
                rule = p.name[: -len(".json.gz")]
                rows = load_rows(p)
                keys = bundle_keys(rows)
                if audit_keys.setdefault((f, s), keys) != keys:
                    fail(f"audit bundles differ between rules: {rule} {f} s{s}")
                audit.setdefault(rule, {})[(f, s)] = aggregate(rows)
    audit = {rule: {"folds": by_fold(cells), "cells": cells} for rule, cells in audit.items()}

    # ---- 2-3. training diagnostics -----------------------------------------------------------
    train = {}
    for arm in ARMS:
        for f in FOLDS:
            for s in SEEDS:
                res = json.loads((root / "cells" / arm / f / f"s{s}" / "result.json").read_text(encoding="utf-8"))
                d = res["diagnostics"]
                if [x["update"] for x in d] != list(range(1, len(d) + 1)):
                    fail(f"diagnostics updates out of order: {arm} {f} s{s}")
                share = [(x["proposed_counts"][HIGH[0]] + x["proposed_counts"][HIGH[1]])
                         / sum(x["proposed_counts"]) for x in d]
                train[(arm, f, s)] = {
                    "updates": len(d),
                    "decisions": sum(sum(x["proposed_counts"]) for x in d),
                    "handoffs": sum(x["handoffs"] for x in d),
                    "high_first5": mean(share[:5]),
                    "high_last20": mean(share[-20:]),
                    "mix_last20": [sum(x["proposed_counts"][k] for x in d[-20:]) for k in range(6)],
                    "selected_update": res["selected_update"],
                }

    # ---- print ----------------------------------------------------------------------------
    n_report = sorted({len(v) for v in report_keys.values()})
    repo = HERE.parent.parent
    print(f"root: {root.relative_to(repo).as_posix() if root.is_relative_to(repo) else root}")
    print(f"SUMMARY.md overall lines reproduced exactly (4 decimals): {len(checked)} of {len(expected)}")
    print(f"report bundles per cell: {n_report}; paired across learners and matched rules")
    print("learner report bundles with any handoff or collection command: "
          + ", ".join(f"{k} {a}/{n}" for k, (a, n) in chained.items()) + "\n")

    print("1. Mean episode return (the training reward, incl. the goal-loss penalty), report bundles;")
    print("   overall = mean over the 6 cells, as in SUMMARY.md")
    print(f"   {'policy':30s} {'overall':>8s} {'S2':>8s} {'S3':>8s}    E1     P1   cost/eng  handoffs/bundle")
    listing = [(f"rule {r}", matched[r]) for r in ["protocol"] + sorted(r for r in matched if r != "protocol")]
    listing += [(f"{arm} {kind}", learners[(arm, kind)]) for arm in ARMS for kind in LEARNER_FILES]
    for name, res in listing:
        o, s2, s3 = (res["folds"][k] for k in ("overall", "S2", "S3"))
        print(f"   {name:30s} {o['return']:+8.2f} {s2['return']:+8.2f} {s3['return']:+8.2f}"
              f"   {o['E1']:5.2f}  {o['P1']:.3f}  {o['cost_per_engaged']:.3f}    {o['handoffs']:.2f}")

    ret = lambda res: res["folds"]["overall"]["return"]
    init = {ret(learners[(arm, "initial")]) for arm in ARMS}
    unc = [ret(matched[r]) for r in UNCOORDINATED]
    print("\n   protocol {:+.2f} | selected {} | initial (shared by all arms) {} | uncoordinated "
          "matched rules ({}) {:+.2f} to {:+.2f}".format(
              ret(matched["protocol"]),
              ", ".join(f"{a[3:]} {ret(learners[(a, 'selected')]):+.2f}" for a in ARMS),
              ", ".join(f"{v:+.2f}" for v in sorted(init)), ", ".join(UNCOORDINATED), min(unc), max(unc)))
    cell_sel = [c["return"] for arm in ARMS for c in learners[(arm, "selected")]["cells"].values()]
    print(f"   selected learners, per cell (24 cells): {min(cell_sel):+.2f} to {max(cell_sel):+.2f}")

    print("\n1d. Cell by cell, same bundles (fold x seed)")
    prot = matched["protocol"]["cells"]
    best_unc = {c: max(matched[r]["cells"][c]["return"] for r in UNCOORDINATED) for c in prot}
    for kind in ("selected", "final"):
        gaps = [learners[(arm, kind)]["cells"][c]["return"] - prot[c]["return"] for arm in ARMS for c in prot]
        print(f"   {kind:8s} learner below the protocol in {sum(g < 0 for g in gaps)} of {len(gaps)} cells; "
              f"closest gap {max(gaps):+.2f}")
    for arm in ARMS:
        cs = learners[(arm, "selected")]["cells"]
        print(f"   {arm:12s} selected above the best uncoordinated matched rule of the same cell in "
              f"{sum(cs[c]['return'] > best_unc[c] for c in cs)} of {len(cs)} cells")

    print("\n1c. Mean episode return on the AUDIT bundles (other draws; compare rules with each other only)")
    for rule in sorted(audit, key=lambda r: -ret(audit[r])):
        o = audit[rule]["folds"]["overall"]
        print(f"   {rule:24s} {o['return']:+7.2f}   E1 {o['E1']:5.2f}  P1 {o['P1']:.3f}  "
              f"cost/eng {o['cost_per_engaged']:.3f}  handoffs/bundle {o['handoffs']:.2f}")

    print("\n2-3. Training, per cell (min to max over the 6 cells of each arm)")
    print(f"   {'arm':12s} {'decisions':>10s} {'handoffs in training':>21s} {'high share, upd 1-5':>22s} "
          f"{'high share, last 20':>22s}")
    for arm in ARMS:
        t = [train[(arm, f, s)] for f in FOLDS for s in SEEDS]
        dec = ",".join(map(str, sorted({x["decisions"] for x in t})))
        lo = lambda k: min(x[k] for x in t)
        hi = lambda k: max(x[k] for x in t)
        print(f"   {arm:12s} {dec:>10s} {lo('handoffs'):>10d} to {hi('handoffs'):<7d} "
              f"{100 * lo('high_first5'):8.2f}% to {100 * hi('high_first5'):5.2f}% "
              f"{100 * lo('high_last20'):9.3f}% to {100 * hi('high_last20'):5.3f}%")
    print("\n   proposed action mix over the last 20 updates (responses 0..5), pooled over the 6 cells")
    for arm in ARMS:
        mix = [sum(train[(arm, f, s)]["mix_last20"][k] for f in FOLDS for s in SEEDS) for k in range(6)]
        tot = sum(mix)
        print(f"   {arm:12s} " + "  ".join(f"{k}:{100 * m / tot:5.1f}%" for k, m in enumerate(mix)))

    if args.out:
        key = lambda fs: f"{fs[0]}/s{fs[1]}"
        pack = lambda res: {"folds": res["folds"], "cells": {key(k): v for k, v in res["cells"].items()}}
        doc = {
            "script": Path(__file__).name,
            "source": "EEMARL v3/aarf_v1_pilot/results_v0_2 (commit 2478273ab)",
            "note": "development data (S2/S3 reused validation attacks, fresh report draws); not held-out",
            "summary_lines_reproduced": checked,
            "report_bundles_per_cell": n_report,
            "learner_bundles_with_handoff_or_collection": {k: {"bundles": a, "of": n} for k, (a, n) in chained.items()},
            "learners": {f"{a}/{k}": pack(res) for (a, k), res in learners.items()},
            "matched_rules": {r: pack(res) for r, res in matched.items()},
            "audit_rules": {r: pack(res) for r, res in audit.items()},
            "training": {f"{a}/{f}/s{s}": v for (a, f, s), v in train.items()},
        }
        args.out.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
