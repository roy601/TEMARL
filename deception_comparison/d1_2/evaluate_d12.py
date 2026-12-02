# -*- coding: utf-8 -*-
"""Protocol D1.2, Sections 3-4: validation dry run, then the single opening, per world.

    python deception_comparison/frozen/d1_2/evaluate_d12.py --world camlds --validation-dry-run
    python deception_comparison/frozen/d1_2/evaluate_d12.py --world camlds --open-test        # ONCE

The statistics are D1.0's own functions (camlds_real_full_arch/evaluate_d1.py: per_run, contrast, holm),
imported unchanged, so TEMARL and the comparators are scored by one metric code.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_d12 as RD  # noqa: E402  (sets the comparator paths)
import common as CM  # noqa: E402

ALPHA = 0.05
NAMES = {"allpos": "TEMARL", "hawkeyes_gated": "Hawkeyes (gated)", "hawkeyes_ungated": "Hawkeyes (ungated)",
         "qmix": "QMIX"}
FAMILIES = {"camlds": [("allpos", "hawkeyes_gated", "P1"), ("allpos", "hawkeyes_ungated", "P1"),
                       ("allpos", "qmix", "E1"), ("allpos", "qmix", "P1")],
            "casinolimit": [("allpos", "hawkeyes_gated", "E1"), ("allpos", "hawkeyes_ungated", "E1"),
                            ("allpos", "qmix", "E1")]}
DESCRIPTIVE = {"camlds": [("allpos", "hawkeyes_gated", "E1"), ("allpos", "hawkeyes_ungated", "E1")],
               "casinolimit": []}
OUTCOMES = {"camlds": ("E1", "P1"), "casinolimit": ("E1",)}
PRIMARY_UNITS = {"camlds": 29, "casinolimit": 114}           # E1 units the protocol states
RESULTS = HERE / "out_test"                                   # tests redirect this to a temporary folder


def E1D():
    sys.path.insert(0, str(CM.REPO / "camlds_real_full_arch"))
    import evaluate_d1
    return evaluate_d1


def marker(world, name):
    return RD.OUT / world / name


def spec_sha():
    import spec_d12
    return hashlib.sha256(spec_d12.SPEC.read_bytes()).hexdigest()


def cell_hashes(d: Path) -> dict:
    return {n: hashlib.sha256((d / n).read_bytes()).hexdigest() for n in ("result.json", "model.pt")}


def all_cells(world):
    folds = RD.world_folds(world)[:RD.n_folds(world)]
    return {(arm, folds[f]["fold"], s): RD.cell_dir(world, arm, folds[f]["fold"], s)
            for arm, f, s in RD.jobs(world)}, folds


def rebuild_policy(arm, d, train_runs):
    import torch
    state = torch.load(d / "model.pt", map_location="cpu")
    if arm.startswith("hawkeyes"):
        import hawkeyes_d12 as H
        ag = H.Agents(CM.E.N_POS)
        ag.load_state_dict(state)
        return H.HawkeyesPolicy(ag, H.Topology(train_runs), arm == "hawkeyes_gated")
    import qmix_d12 as Q
    agent = Q.RNNAgent(CM.E.LOCAL_DIM + CM.E.N_ACTIONS + CM.E.N_AGENTS, CM.E.N_ACTIONS)
    agent.load_state_dict(state)
    return Q.QmixPolicy(agent)


def dry_run(world):
    import spec_d12
    bad = spec_d12.check()
    if bad:
        raise SystemExit("; ".join(bad))
    CM.load_world(world)
    cells, folds = all_cells(world)
    missing = [k for k, d in cells.items() if not (d / "result.json").exists()]
    if missing:
        raise SystemExit(f"{len(missing)} of {len(cells)} cells missing, e.g. {missing[:3]}")
    by_id = {f["fold"]: f for f in folds}
    cfg, ms = RD.config(world)
    mism, hashes = [], {}
    for (arm, fid, s), d in cells.items():
        res = json.loads((d / "result.json").read_text(encoding="utf-8"))
        fold = by_id[fid]
        tr = (__import__("run_d1").P.runs(fold, "train") if world == "camlds"
              else __import__("cl_world").runs(fold, "train"))
        pol = rebuild_policy(arm, d, tr)
        got = CM.summary(CM.evaluate(pol, RD.specs(world, fold, "val", s, cfg), cfg, ms))
        want = res["best_val"]
        same = abs(got["E1"] - want["E1"]) <= 1e-9 and (
            (got["P1"] is None and want["P1"] is None) or
            (got["P1"] is not None and want["P1"] is not None and abs(got["P1"] - want["P1"]) <= 1e-9))
        if not same:
            mism.append({"cell": [arm, fid, s], "recomputed": got, "recorded": want})
        hashes[f"{arm}/{fid}/s{s}"] = cell_hashes(d)
    RD.write_json(marker(world, "DRY_RUN_VALIDATION.json"),
                  {"pass": not mism, "cells": len(cells), "mismatches": mism, "spec_sha256": spec_sha(),
                   "cell_hashes": hashes})
    print(f"{world} dry run: {'PASS' if not mism else 'FAIL'} ({len(cells)} cells, {len(mism)} mismatches)")
    if mism:
        raise SystemExit(1)                                  # a failed dry run stops any chained command


def temarl_rows(world, fold_id, seed):
    """TEMARL's own sealed test rows (allpos, MAPPO), from its frozen study, read through its SHA-256 check."""
    E = E1D()
    if world == "camlds":
        d = CM.REPO / "camlds_real_full_arch" / "results_d1" / "main" / "cells" / "allpos" / fold_id / f"s{seed}" / "MAPPO"
    else:
        import run_cl
        d = run_cl.cell_dir(CM.REPO / "casinolimit_d1" / "results_cl", "main", run_cl.DEFAULT_NAME, "allpos",
                            fold_id, seed, "MAPPO")
    res, s = E.read_sealed(d)
    cfg, _ = RD.config(world)
    if (res["test_seed"] != RD.TEST_SEED + seed or res["eval_repeats"] != RD.REPEATS
            or res["arm"] != "allpos" or res["learner"] != "MAPPO" or res["env_config"] != cfg.to_dict()
            or str(res["fold"]) != str(fold_id) or res["seed"] != seed):
        raise RuntimeError(f"{d}: not TEMARL's main allpos/MAPPO cell with D1.2's setting, test seed and repeats")
    return s["test"]


def temarl_opened(world) -> Path:
    if world == "camlds":
        return CM.REPO / "camlds_real_full_arch" / "results_d1" / "main" / "TEST_OPENED.json"
    return CM.REPO / "casinolimit_d1" / "results_cl" / "TEST_OPENED.json"     # CL-D1.0's single opening marker


def verdict(c):
    if not ((c["ci"][0] > 0 or c["ci"][1] < 0) and c["p_holm"] < ALPHA):
        return "no difference shown"
    win, lose = (c["a"], c["b"]) if c["mean"] > 0 else (c["b"], c["a"])
    return f"{NAMES[win]} outperforms {NAMES[lose]}"


def family(values, pairs):
    E = E1D()
    out = [{"a": a, "b": b, "outcome": m, **E.contrast(values[(a, m)], values[(b, m)])} for a, b, m in pairs]
    for c, ph in zip(out, E.holm([c["p"] if c["p"] is not None else 1.0 for c in out])):
        c["p_holm"] = ph
        c["verdict"] = verdict(c)
    return out


def open_test(world):
    """Everything is checked and computed in memory first; then the results, then the marker (with the
    results' SHA-256)."""
    import spec_d12
    bad = spec_d12.check()
    if bad:
        raise SystemExit("; ".join(bad))
    if marker(world, "TEST_OPENED.json").exists():
        raise SystemExit(f"D1.2's {world} test was already opened: never again")
    if not temarl_opened(world).exists():
        raise SystemExit(f"TEMARL's own {world} test must be opened first (its frozen study's single opening)")
    CM.load_world(world)
    cells, folds = all_cells(world)
    missing = [k for k, d in cells.items() if not (d / "result.json").exists()]
    if missing:
        raise SystemExit(f"{len(missing)} cells missing, e.g. {missing[:3]}")
    dry_path = marker(world, "DRY_RUN_VALIDATION.json")
    if not dry_path.exists():
        raise SystemExit("the validation dry run has not run")
    dry = json.loads(dry_path.read_text(encoding="utf-8"))
    if not dry["pass"] or dry.get("spec_sha256") != spec_sha():
        raise SystemExit("the dry run did not pass under this freeze record")
    E = E1D()
    cfg, _ = RD.config(world)
    sealed = {}
    for (arm, fid, s), d in cells.items():
        if dry["cell_hashes"].get(f"{arm}/{fid}/s{s}") != cell_hashes(d):
            raise SystemExit(f"{arm}/{fid}/s{s} changed after the dry run")
        res, blob = E.read_sealed(d)
        if (res.get("spec_sha256") != spec_sha() or res["test_seed"] != RD.TEST_SEED + s
                or res["eval_repeats"] != RD.REPEATS or res["test_split"] != RD.TEST_SPLIT
                or (res["world"], res["arm"], res["fold"], res["seed"]) != (world, arm, fid, s)
                or res["env_config"] != cfg.to_dict()):
            raise SystemExit(f"{arm}/{fid}/s{s}: not trained and tested under this protocol")
        sealed[(arm, fid, s)] = blob["test"]
    primary = [f for f in folds if world == "casinolimit" or f["family"] == "variant_held_out"]
    other = [f for f in folds if f not in primary]
    values, unseen, idle = {}, {}, {}
    for arm in ("allpos",) + RD.ARMS:
        for group, fs, store in (("primary", primary, values), ("unseen", other, unseen)):
            merged = {m: {} for m in OUTCOMES[world]}
            for f in fs:
                rows = {s: (temarl_rows(world, f["fold"], s) if arm == "allpos" else sealed[(arm, f["fold"], s)])
                        for s in RD.SEEDS}
                pr = E.per_run(rows)
                for m in OUTCOMES[world]:
                    merged[m].update(pr[m])
            for m in OUTCOMES[world]:
                store[(arm, m)] = merged[m]
    for arm in RD.ARMS:
        for m in OUTCOMES[world]:
            if set(values[(arm, m)]) != set(values[("allpos", m)]):
                raise RuntimeError(f"{arm} {m}: units differ from TEMARL's")
    if RD.n_folds(world) == {"camlds": 32, "casinolimit": 5}[world] and             len(values[("allpos", "E1")]) != PRIMARY_UNITS[world]:
        raise RuntimeError(f"{len(values[('allpos', 'E1')])} E1 units, the protocol states {PRIMARY_UNITS[world]}")
    fam = family(values, FAMILIES[world])
    desc = [{"a": a, "b": b, "outcome": m, **E.contrast(values[(a, m)], values[(b, m)]),
             "note": "descriptive: not tested, no claim"} for a, b, m in DESCRIPTIVE[world]]
    means = {f"{NAMES[a]}|{m}": float(np.mean(list(v.values()))) for (a, m), v in values.items()}
    unseen_means = {f"{NAMES[a]}|{m}": float(np.mean(list(v.values()))) for (a, m), v in unseen.items() if v}
    primary_ids = {f["fold"] for f in primary}
    for arm in RD.ARMS:
        if arm.startswith("hawkeyes"):
            for group in ("primary", "unseen"):
                shares = []
                for (a, fid, _), d in cells.items():
                    if a != arm or ((fid in primary_ids) != (group == "primary")):
                        continue
                    r = json.loads((d / "result.json").read_text(encoding="utf-8"))
                    kept = [c for c in r["curve"] if c["step"] == r["best_step"]]
                    if not kept:
                        raise RuntimeError(f"{d}: no curve entry at the kept step {r['best_step']}")
                    shares.append(kept[0]["idle_share"])
                if shares:
                    idle[f"{NAMES[arm]} ({group} folds)"] = float(np.mean(shares))
    out = {"protocol": "D1.2", "world": world, "units": {m: len(values[("allpos", m)]) for m in OUTCOMES[world]},
           "family": fam, "descriptive": desc, "means_primary": means, "means_unseen": unseen_means,
           "hawkeyes_idle_share_last_validation": idle}
    lines = [f"Protocol D1.2 results, {world} (test opened once; simulation only)", "",
             "units: " + ", ".join(f"{m} {n}" for m, n in out["units"].items()), "",
             f"Family {'C' if world == 'camlds' else 'L'}"]
    for c in fam:
        lines.append(f"  {c['outcome']} {NAMES[c['a']]} - {NAMES[c['b']]}: {c['mean']:+.3f} "
                     f"[{c['ci'][0]:+.3f}, {c['ci'][1]:+.3f}] p_holm={c['p_holm']:.4f} -> {c['verdict']}")
    lines += ["", "Descriptive (no test, no claim)"]
    lines += [f"  {c['outcome']} {NAMES[c['a']]} - {NAMES[c['b']]}: {c['mean']:+.3f} [{c['ci'][0]:+.3f}, {c['ci'][1]:+.3f}]"
              for c in desc]
    lines += ["  means: " + "; ".join(f"{k} {v:.3f}" for k, v in means.items())]
    if unseen_means:
        lines += ["  unseen-scenario folds: " + "; ".join(f"{k} {v:.3f}" for k, v in unseen_means.items())]
    lines += ["  Hawkeyes idle-honeypot share: " + "; ".join(f"{k} {v:.2f}" for k, v in idle.items())]
    text = "\n".join(lines) + "\n"
    RESULTS.mkdir(parents=True, exist_ok=True)
    RD.write_json(RESULTS / f"D1_2_RESULTS_{world}.json", out)
    (RESULTS / f"D1_2_RESULTS_{world}.txt").write_text(text, encoding="utf-8")
    digest = hashlib.sha256((RESULTS / f"D1_2_RESULTS_{world}.json").read_bytes()).hexdigest()
    RD.write_json(marker(world, "TEST_OPENED.json"), {"opened": True, "protocol": "D1.2", "world": world,
                                                      "cells": len(cells), "spec_sha256": spec_sha(),
                                                      "results_sha256": digest})
    print(text, end="")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", choices=RD.WORLDS, required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--validation-dry-run", action="store_true")
    g.add_argument("--open-test", action="store_true")
    a = ap.parse_args()
    dry_run(a.world) if a.validation_dry_run else open_test(a.world)
