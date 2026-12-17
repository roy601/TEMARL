# -*- coding: utf-8 -*-
"""Export the result of every evaluation repeat (arm x fold x seed x attack run x repeat) from EEMARL's saved traces.
Read-only: nothing is evaluated, trained or selected. Test traces are read only after EEMARL's own test opening.

  python export_repeats.py                 # EEMARL test -> results/EEMARL_REPEATS/
"""
from __future__ import annotations

import argparse
import csv
import gzip
from collections import defaultdict
from pathlib import Path

import numpy as np

from common import core
from common.core import paths
from eemarl.comparisons import analysis as AN

UNSEEN = ("S2", "S3", "S6")
FIELDS = ["arm", "fold", "fold_type", "seed", "attack_run", "repeat", "E1", "P1", "depth", "exposed", "cost"]


def cell_rows(cell: Path, split: str) -> list:
    """One row per repeat of one cell; the trace must match the hash in the cell's record. P1 is empty when the
    episode is not P1-eligible."""
    p = cell / "traces" / f"{split}_dynamic.npz"
    if paths.sha_file(p) != paths.read_json(cell / "result.json")["hashes"][f"trace_{split}_dynamic"]:
        raise SystemExit(f"trace differs from its record: {p}")
    arm, fold, seed = cell.parent.parent.name, cell.parent.name, int(cell.name[1:])
    k, out = defaultdict(int), []
    for r in sorted(AN.cell_counts(p), key=lambda r: r["episode"]):
        k[r["run"]] += 1
        out.append({"arm": arm, "fold": fold, "fold_type": "unseen_scenario" if fold in UNSEEN else "known_variant",
                    "seed": seed, "attack_run": r["run"], "repeat": k[r["run"]], "E1": int(r["engaged"]),
                    "P1": int(r["protected"]) if r["p1_eligible"] else "", "depth": int(r["distinct_techniques"]),
                    "exposed": int(r["exposed"]), "cost": round(float(r["cost"]), 4)})
    return out


def level(rows: list, m: str):
    """Mean over attack runs of the per-run mean (as in the report)."""
    by = defaultdict(list)
    for r in rows:
        if r[m] != "":
            by[r["attack_run"]].append(r[m])
    return float(np.mean([np.mean(v) for v in by.values()])) if by else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", type=Path, default=paths.RESULTS / "cells", help="folder <arm>/<fold>/s<seed>")
    ap.add_argument("--split", choices=["test", "val"], default="test")
    ap.add_argument("--out", type=Path, default=core.RESULTS / "EEMARL_REPEATS")
    a = ap.parse_args()
    if a.split == "test" and (a.cells.resolve() != (paths.RESULTS / "cells").resolve()
                              or not (paths.RESULTS / "OPENED" / "OPENED.json").exists()):
        raise SystemExit("refusing: test repeats are exported only for EEMARL, after its own test opening")
    a.out.mkdir(parents=True, exist_ok=True)
    L = [f"# Results of each evaluation repeat ({a.split})", "",
         "Each value: mean over attack runs, with the 10 seeds pooled. Repeat k uses a different random episode in "
         "every seed, so the repeat number itself has no meaning; the spread shows the evaluation noise.", ""]
    n = 0
    with gzip.open(a.out / f"repeats_{a.split}.csv.gz", "wt", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, FIELDS)
        w.writeheader()
        for arm in sorted(p for p in a.cells.iterdir() if p.is_dir()):
            rows = [r for c in sorted(arm.glob("*/s*")) if (c / "result.json").exists() for r in cell_rows(c, a.split)]
            w.writerows(rows)
            n += len(rows)
            kn = [r for r in rows if r["fold_type"] == "known_variant"]
            un = [r for r in rows if r["fold_type"] == "unseen_scenario"]
            reps = sorted({r["repeat"] for r in rows})
            table = [[level([r for r in g if r["repeat"] == k], m) for g in (kn, un) for m in ("E1", "P1")]
                     for k in reps]
            L += [f"## {arm.name} ({len(rows)} episodes)", "",
                  "| Repeat | E1 known | P1 known | E1 unseen | P1 unseen |", "|---|---|---|---|---|"]
            L += [f"| {k} | " + " | ".join(f"{v:.3f}" for v in t) + " |" for k, t in zip(reps, table)]
            L += ["| **All (report)** | " + " | ".join(f"**{level(g, m):.3f}**" for g in (kn, un)
                                                       for m in ("E1", "P1")) + " |",
                  "| SD over repeats | " + " | ".join(f"{v:.3f}" for v in np.std(table, axis=0, ddof=1)) + " |", ""]
            print(f"{arm.name}: {len(rows)} episodes, E1 known {level(kn, 'E1'):.3f}, P1 known {level(kn, 'P1'):.3f}",
                  flush=True)
    paths.write_bytes(a.out / f"REPEATS_{a.split}.md", ("\n".join(L) + "\n").encode("utf-8"))
    print(f"{n} episodes -> {a.out}")


if __name__ == "__main__":
    main()
