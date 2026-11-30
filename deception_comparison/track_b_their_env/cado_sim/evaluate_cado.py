# -*- coding: utf-8 -*-
"""Protocol IDEA03-CADO 1.0, Section 4: validation dry run, then the single test opening.

    $PY deception_comparison/track_b_their_env/cado_sim/evaluate_cado.py --validation-dry-run
    $PY deception_comparison/track_b_their_env/cado_sim/evaluate_cado.py --open-test      # ONCE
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
import run_cado as RC  # noqa: E402

ALPHA, BOOT_N, BOOT_SEED = 0.05, 10_000, 20261103          # as D1.0
METRICS = ["utility", "redirection_precision", "engagement_rate", "benign_false_redirect_rate",
           "unsafe_action_rate", "normalized_cost"]
OOD_METRICS = ["utility", "unsafe_action_rate", "benign_false_redirect_rate"]
OPENED = RC.OUT / "TEST_OPENED.json"
DRY = RC.OUT / "DRY_RUN_VALIDATION.json"
RESULTS = HERE / "out_test"


# ----------------------------------------------------------------------------- statistics (Section 4)
def bootstrap_ci(d: np.ndarray):
    rng = np.random.default_rng(BOOT_SEED)
    means = d[rng.integers(0, len(d), (BOOT_N, len(d)))].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def wilcoxon_p(d: np.ndarray) -> float:
    from scipy.stats import wilcoxon
    if np.allclose(d, 0):
        return 1.0
    return float(wilcoxon(d, zero_method="wilcox", alternative="two-sided").pvalue)


def holm(ps):
    order = np.argsort(ps)
    adj, running = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = running
    return adj


def verdict(lo, hi, p_holm, other):
    if lo > 0 and p_holm < ALPHA:
        return f"TEMARL outperforms {other}"
    if hi < 0 and p_holm < ALPHA:
        return f"{other} outperforms TEMARL"
    return "no difference shown"


def family(units: dict, pairs):
    """pairs: [(a, b)] -> mean paired difference over the 30 units, CI, Wilcoxon p, Holm, verdict."""
    rows = []
    for a, b in pairs:
        d = np.asarray(units[a]) - np.asarray(units[b])
        lo, hi = bootstrap_ci(d)
        rows.append({"a": a, "b": b, "mean": float(d.mean()), "ci": [lo, hi], "p": wilcoxon_p(d), "n": len(d)})
    for r, ph in zip(rows, holm([r["p"] for r in rows])):
        r["p_holm"] = ph
        r["verdict"] = verdict(r["ci"][0], r["ci"][1], ph, r["b"])
    return rows


# ----------------------------------------------------------------------------- units
def seed_units(rows, metric, seeds):
    """CADO's unit: per evaluation seed, the mean over its episodes (NaN-safe for descriptive metrics)."""
    out = []
    for s in seeds:
        v = [r[metric] for r in rows if r["seed"] == s and r.get(metric) is not None and np.isfinite(r[metric])]
        out.append(float(np.mean(v)) if v else float("nan"))
    return np.asarray(out)


def load_sealed(arm):
    out = []
    for s in RC.SEEDS:
        d = RC.cell_dir(arm, s)
        res = json.loads((d / "result.json").read_text(encoding="utf-8"))
        blob = (d / "sealed_test.json").read_bytes()
        if hashlib.sha256(blob).hexdigest() != res["sealed_test_sha256"]:
            raise SystemExit(f"{d}: sealed_test.json does not match its SHA-256")
        out.append(json.loads(blob))
    return out


# ----------------------------------------------------------------------------- stages
def spec_sha() -> str:
    import spec_cado
    return hashlib.sha256(spec_cado.SPEC.read_bytes()).hexdigest()


def cell_hashes(arm, s) -> dict:
    """SHA-256 of the cell's record and models, so the opening can prove the dry run checked these files."""
    d = RC.cell_dir(arm, s)
    names = ["result.json", "net.pt"] + (["encoder.pt"] if arm == "temarl" else [])
    return {n: hashlib.sha256((d / n).read_bytes()).hexdigest() for n in names}


def dry_run():
    import torch
    import cado_temarl as C
    import spec_cado
    bad = spec_cado.check()
    if bad:
        raise SystemExit("; ".join(bad))
    mism, hashes = [], {}
    for arm, s in RC.jobs():
        d = RC.cell_dir(arm, s)
        res = json.loads((d / "result.json").read_text(encoding="utf-8"))
        net = C.ActorCritic()
        net.load_state_dict(torch.load(d / "net.pt", map_location="cpu"))
        enc = None
        if arm == "temarl":
            enc = C.AlertEncoder()
            enc.load_state_dict(torch.load(d / "encoder.pt", map_location="cpu"))
            enc.eval()
        rows = C.evaluate(C.Agent(net, enc, arm == "temarl"), C.VAL_SEEDS)
        vu = float(np.mean([r["utility"] for r in rows]))
        if abs(vu - res["best_val_utility"]) > 1e-9:
            mism.append({"cell": f"{arm}/s{s}", "recomputed": vu, "recorded": res["best_val_utility"]})
        hashes[f"{arm}/s{s}"] = cell_hashes(arm, s)
    RC.write_json(DRY, {"pass": not mism, "cells": len(RC.jobs()), "mismatches": mism,
                        "spec_sha256": spec_sha(), "cell_hashes": hashes})
    print(f"dry run: {'PASS' if not mism else 'FAIL'} ({len(RC.jobs())} cells, {len(mism)} mismatches)")


def open_test():
    """Everything is checked and computed in memory first; the opening marker and the results are written
    together at the end, so a failure before that point does not use up the single opening."""
    import spec_cado
    import cado_temarl as C
    bad = spec_cado.check()
    if bad:
        raise SystemExit("; ".join(bad))
    if OPENED.exists():
        raise SystemExit("the test was already opened: never again")
    missing = [f"{a}/s{s}" for a, s in RC.jobs() if not (RC.cell_dir(a, s) / "result.json").exists()]
    if missing:
        raise SystemExit(f"cells missing: {missing}")
    if not DRY.exists():
        raise SystemExit("the validation dry run has not run")
    dry = json.loads(DRY.read_text(encoding="utf-8"))
    if not dry["pass"]:
        raise SystemExit("the validation dry run did not pass")
    if dry.get("spec_sha256") != spec_sha():
        raise SystemExit("the dry run was made under a different freeze record")
    for a, s in RC.jobs():
        if dry["cell_hashes"].get(f"{a}/s{s}") != cell_hashes(a, s):
            raise SystemExit(f"{a}/s{s} changed after the dry run")
        res = json.loads((RC.cell_dir(a, s) / "result.json").read_text(encoding="utf-8"))
        if res.get("spec_sha256") != spec_sha():
            raise SystemExit(f"{a}/s{s} was trained under a different freeze record")
    seeds = list(C.EVAL_SEEDS)
    R = C.R
    sealed = {arm: load_sealed(arm) for arm in RC.ARMS}

    def arm_units(arm, block, metric):
        """Each evaluation seed's episode mean, averaged over the arm's 10 training seeds."""
        return np.nanmean(np.stack([seed_units(c[block], metric, seeds) for c in sealed[arm]]), axis=0)

    theirs = {p: [R.evaluate_episode(s, sc, at, p) for s in seeds for sc in R.SCENARIOS for at in R.ATTACKERS]
              for p in R.POLICIES}
    theirs_ood = {p: [R.evaluate_episode(s, sc, "slow_blend", p, ood=True) for s in seeds for sc in R.SCENARIOS]
                  for p in R.POLICIES}
    names = {"temarl": "TEMARL", "nohistory": "NoHistory"}
    U = {names[a]: arm_units(a, "primary", "utility") for a in RC.ARMS}
    U.update({p: seed_units(theirs[p], "utility", seeds) for p in R.POLICIES})
    fams = {"P (primary)": family(U, [("TEMARL", "CADO")]),
            "R": family(U, [("TEMARL", "Static"), ("TEMARL", "Adaptive"), ("TEMARL", "Consensus")]),
            "H (history)": family(U, [("TEMARL", "NoHistory")])}

    def describe(values):
        v = values[np.isfinite(values)]
        if len(v) == 0:
            return {"mean": None, "ci": [None, None], "n": 0}
        lo, hi = bootstrap_ci(v)
        return {"mean": float(v.mean()), "ci": [lo, hi], "n": int(len(v))}

    desc, ood = {}, {}
    for m in METRICS:
        desc[m] = {names[a]: describe(arm_units(a, "primary", m)) for a in RC.ARMS}
        desc[m].update({p: describe(seed_units(theirs[p], m, seeds)) for p in R.POLICIES})
    for m in OOD_METRICS:
        ood[m] = {names[a]: describe(arm_units(a, "ood", m)) for a in RC.ARMS}
        ood[m].update({p: describe(seed_units(theirs_ood[p], m, seeds)) for p in R.POLICIES})
    out = {"protocol": "IDEA03-CADO 1.0", "units": len(seeds), "families": fams,
           "descriptive_primary": desc, "descriptive_ood": ood}

    def f(x, spec):
        return "n/a" if x is None else format(x, spec)

    lines = ["Protocol IDEA03-CADO 1.0 results (test opened once; CADO's simulator; simulation only)", "",
             f"units: {len(seeds)} CADO evaluation seeds (each the mean of its 12 episodes)", ""]
    for fam, rows in fams.items():
        lines.append(f"Family {fam}")
        for r in rows:
            lines.append(f"  utility {r['a']} - {r['b']}: {r['mean']:+.4f} [{r['ci'][0]:+.4f}, {r['ci'][1]:+.4f}] "
                         f"p_holm={r['p_holm']:.4f} -> {r['verdict']}")
        lines.append("")
    lines.append("Descriptive (CADO's Table 2 metrics): mean [95% CI]")
    for m in METRICS:
        lines.append(f"  {m}: " + "; ".join(f"{k} {f(v['mean'], '.4f')} [{f(v['ci'][0], '.4f')}, {f(v['ci'][1], '.4f')}]"
                                            for k, v in desc[m].items()))
    lines.append("Out-of-distribution attacker (slow_blend), descriptive")
    for m in OOD_METRICS:
        lines.append(f"  {m}: " + "; ".join(f"{k} {f(v['mean'], '.4f')}" for k, v in ood[m].items()))

    RESULTS.mkdir(exist_ok=True)
    RC.write_json(OPENED, {"opened": True, "protocol": "IDEA03-CADO 1.0", "cells": len(RC.jobs()),
                           "spec_sha256": spec_sha()})
    RC.write_json(RESULTS / "IDEA03_CADO_RESULTS.json", out)
    text = "\n".join(lines) + "\n"
    (RESULTS / "IDEA03_CADO_RESULTS.txt").write_text(text, encoding="utf-8")
    print(text, end="")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--validation-dry-run", action="store_true")
    g.add_argument("--open-test", action="store_true")
    a = ap.parse_args()
    dry_run() if a.validation_dry_run else open_test()
