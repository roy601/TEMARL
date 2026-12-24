# -*- coding: utf-8 -*-
"""Diagnosis from the 150 CasinoLimit training cells (exploratory; training + select data only, no held-out file).

Per arm: selected update vs last update, select-E1 curve (peak vs selected vs last), training E1, and the response
frequencies the actor proposed at the selected update and at the end.
"""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CELLS = HERE.parent / "casinolimit_transfer" / "results" / "cells"
CLASSES = ("null", "network_resource", "environment", "credential", "file", "persona")


def main():
    out = {}
    for arm_dir in sorted(CELLS.iterdir()):
        for cfg_dir in arm_dir.iterdir():
            rows = []
            for res_p in sorted(cfg_dir.glob("CL*/s*/result.json")):
                r = json.loads(res_p.read_text(encoding="utf-8"))
                diag = json.loads(gzip.decompress((res_p.parent / "diagnostics.json.gz").read_bytes()))
                by_u = {d["update"]: d for d in diag}
                curve = [c for c in r["curve"] if c.get("val_E1") is not None]
                ve = {c["update"]: c["val_E1"] for c in curve}
                best = r["best_update"]
                last = max(by_u)
                near = lambda u: by_u[min(by_u, key=lambda k: abs(k - u))]
                rows.append({
                    "fold": res_p.parent.parent.name, "seed": res_p.parent.name, "best_update": best,
                    "n_updates": r["n_updates"], "val_E1_selected": ve.get(best), "val_E1_peak": max(ve.values()),
                    "val_E1_last": ve[max(ve)], "val_E1_untrained": ve.get(0),
                    "val_cost_selected": next(c["val_cost_per_bundle"] for c in curve if c["update"] == best),
                    "train_E1_last": by_u[last].get("train_E1"),
                    "freq_selected": near(best)["proposed_freq"], "freq_last": by_u[last]["proposed_freq"],
                    "entropy_last": by_u[last]["entropy"]})
            key = f"{arm_dir.name} {cfg_dir.name}"
            m = lambda k: float(np.mean([x[k] for x in rows if x[k] is not None]))
            out[key] = {"cells": len(rows),
                        "best_update_median": float(np.median([x["best_update"] for x in rows])),
                        "best_update_share_first_quarter": float(np.mean([x["best_update"] <= x["n_updates"] / 4
                                                                         for x in rows])),
                        "n_updates": m("n_updates"), "val_E1_untrained": m("val_E1_untrained"),
                        "val_E1_selected": m("val_E1_selected"), "val_E1_peak": m("val_E1_peak"),
                        "val_E1_last": m("val_E1_last"), "train_E1_last": m("train_E1_last"),
                        "val_cost_per_bundle_selected": m("val_cost_selected"), "entropy_last": m("entropy_last"),
                        "freq_selected": dict(zip(CLASSES, np.mean([x["freq_selected"] for x in rows], 0).round(3).tolist())),
                        "freq_last": dict(zip(CLASSES, np.mean([x["freq_last"] for x in rows], 0).round(3).tolist()))}
    (HERE / "DIAG_CELLS.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    json.dump(out, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
