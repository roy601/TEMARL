# -*- coding: utf-8 -*-
"""Step 3b-ii: deployable-headroom gate for KYPO, in the frozen CL-D1.0 single-attack world (EEMARL v3).

The question, BEFORE any RL: on KYPO, can a policy that knows more than a deployed honeypot can (the command
about to run; and, on top of that, coordination across honeypots) beat the best fixed deception rule? This is the
CL-D1.0 headroom ladder (Temarl_Test_v1_L1/baselines_cmd.ladder / .headroom), run UNCHANGED on the KYPO runs:

  floor   = best_fixed   (a deployable fixed joint decoy assignment, chosen on the fold's select runs)
  ceiling = clairvoyant_coord  (privileged: sees each command AND coordinates — an upper bound, not deployable)
  headroom = ceiling - floor              (if <= 0 there is nothing for a learner to gain)
  coordination_value = clairvoyant_coord - clairvoyant_local   (the part of the ceiling that needs coordination)

Nothing here trains. It reuses the frozen D1.0 environment and reference policies (cl_world) with KYPO's runs;
no frozen file is edited. The world has no goal (like CasinoLimit's frozen world), so there is no P1 here — the
P1 gate needs a trace-grounded goal and is a separate step.

  python -I kt_headroom.py --smoke OUTDIR ZIP_OR_CORPUS        quick local check (1 fold, few runs)
  python -I kt_headroom.py --fold K1 --out OUTDIR              one fold -> OUTDIR/jobs/K1.json  (heavy: best_fixed
                                                               searches 6^4 joints on the select runs)
  python -I kt_headroom.py --aggregate --out OUTDIR            read the 5 job files -> KT_HEADROOM.json / .md

The corpus is read from OUTDIR/../out by default (the kt_build output), or pass a corpus dir with --corpus.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
CLD1 = REPO / "casinolimit_d1"

PRIMARY_REWARD = "proposal"          # CL-D1.0 primary (ct_setup.PRIMARY_REWARD)
MAX_STEPS = 512                      # tick normaliser; KYPO's longest run is 358 (<= 482 < 512)
MIN_COMMANDS = 5                     # usable run (ct_folds.MIN_COMMANDS)
VAL_SEED, TEST_SEED = 100_000, 200_000
LADDER_SEED = 0
METRICS = ("dwell", "depth")         # the ladder metrics the headroom tool supports (dwell = engaged commands)
POLICIES = ("null", "static_best", "random", "best_fixed", "reactive", "clairvoyant_local", "clairvoyant_coord")
REPORT = ("dwell", "depth", "exposed", "lure_chains", "dead_ends", "decoys_deployed", "n_episodes")


def _world():
    """Load the frozen CL-D1.0 world first, then the KYPO corpus loader."""
    import numpy as np
    sys.path.insert(0, str(CLD1))
    import cl_world as CW  # noqa: E402
    sys.path.insert(0, str(HERE))
    import kt_corpus as KC  # noqa: E402
    return CW, KC, np


KC_SCENARIO = "kypo"       # == kt_corpus.SCENARIO; KYPO reuses CasinoLimit's no-goal / entry=start metadata


def _usable(runs):
    return [r for r in runs if len(r["commands"]) >= MIN_COMMANDS]


def _specs(CW, np, world_runs, seed, repeats, meta):
    rng = np.random.default_rng(seed)
    return [CW.env.make_spec(r, rng, meta) for r in world_runs for _ in range(repeats)]


def run_fold(fold_id: str, corpus_dir: str, repeats: int, cap: int = 0) -> dict:
    CW, KC, np = _world()
    steps = KC.load(corpus_dir)
    lid = {t: i for i, t in enumerate(CW.LABELS)}
    meta = {KC_SCENARIO: dict(CW.scenario_metadata()["casinolimit"])}
    cfg = CW.B.EnvConfig(reward=PRIMARY_REWARD)
    folds = {f["fold"]: f for f in KC.folds(steps)}
    if fold_id not in folds:
        raise ValueError(f"unknown fold {fold_id!r}; folds {sorted(folds)}")
    f = folds[fold_id]
    vr = _usable(KC.world_runs(steps, f["val_runs"], lid, group=fold_id))
    tr = _usable(KC.world_runs(steps, f["test_runs"], lid, group=fold_id))
    if cap:
        vr, tr = vr[:cap], tr[:cap]
    vs = _specs(CW, np, vr, VAL_SEED, repeats, meta)
    ts = _specs(CW, np, tr, TEST_SEED, repeats, meta)
    block = CW.B.ladder(vs, ts, cfg, MAX_STEPS, seed=LADDER_SEED)
    hr = {m: CW.B.headroom(block["test"], m) for m in METRICS}
    return {"fold": fold_id, "repeats": repeats, "reward": PRIMARY_REWARD, "max_steps": MAX_STEPS,
            "n_val_runs": len(vr), "n_test_runs": len(tr),
            "selected_on_validation": block["selected_on_validation"],
            "test": {p: {k: block["test"][p][k] for k in REPORT} for p in POLICIES},
            "validation": {p: {k: block["validation"][p][k] for k in REPORT} for p in POLICIES},
            "headroom": hr}


def aggregate(out_dir: str) -> dict:
    jobs = {}
    for p in sorted((Path(out_dir) / "jobs").glob("*.json")):
        j = json.loads(p.read_text(encoding="utf-8"))
        jobs[j["fold"]] = j
    if not jobs:
        raise FileNotFoundError(f"no job files in {out_dir}/jobs")
    # pool test-split policy metrics across folds, weighted by episodes (each run is tested in exactly one fold)
    pooled = {p: {} for p in POLICIES}
    N = sum(j["test"]["null"]["n_episodes"] for j in jobs.values())
    for p in POLICIES:
        for m in REPORT:
            if m == "n_episodes":
                pooled[p][m] = N
            else:
                pooled[p][m] = sum(j["test"][p][m] * j["test"][p]["n_episodes"] for j in jobs.values()) / N
    hr = {}
    for m in METRICS:
        floor, ceil, loc = pooled["best_fixed"][m], pooled["clairvoyant_coord"][m], pooled["clairvoyant_local"][m]
        hr[m] = {"metric": m, "floor_best_fixed": floor, "ceiling_clairvoyant_coord": ceil,
                 "headroom": ceil - floor, "coordination_value": ceil - loc,
                 "deployable_gate": "headroom (privileged policy beats best_fixed)" if ceil - floor > 0
                 else "NO headroom (best_fixed is at or above the privileged ceiling)"}
    verdict = {m: (hr[m]["headroom"] > 0) for m in METRICS}
    return {"version": "kt_headroom 1.0 (2027-01-02)", "world": "frozen CL-D1.0 single-attack (no goal, no P1)",
            "folds": sorted(jobs), "pooled_test_episodes": N, "pooled_test": pooled, "headroom": hr,
            "any_headroom": any(verdict.values()), "per_metric_headroom": verdict, "jobs": {k: jobs[k] for k in sorted(jobs)}}


def _f(x, d=3):
    return "-" if x is None else f"{x:,.{d}f}"


def write_report(agg: dict, out_dir: str):
    out = Path(out_dir)
    (out / "KT_HEADROOM.json").write_text(json.dumps(agg, indent=1) + "\n", encoding="utf-8")
    L = ["# KYPO deployable-headroom gate (frozen CL-D1.0 single-attack world)", "",
         f"{agg['version']}. World: {agg['world']}. Folds: {', '.join(agg['folds'])}; "
         f"{agg['pooled_test_episodes']:,} pooled test episodes (each run tested once).", "",
         "The ladder and the policies are the frozen CL-D1.0 ones (baselines_cmd), run unchanged on the KYPO runs. "
         "No training. The world has no attacker goal, so there is no P1 here (a separate trace-grounded goal step).", "",
         "## Headroom (pooled test split)", "",
         "| metric | floor (best_fixed, deployable) | ceiling (clairvoyant_coord, privileged) | headroom | coordination value | verdict |",
         "|---|---|---|---|---|---|"]
    for m in METRICS:
        h = agg["headroom"][m]
        L.append(f"| {m} | {_f(h['floor_best_fixed'])} | {_f(h['ceiling_clairvoyant_coord'])} | {_f(h['headroom'])} | "
                 f"{_f(h['coordination_value'])} | {'HEADROOM' if h['headroom'] > 0 else 'none'} |")
    L += ["", f"**Gate: {'HEADROOM exists on ' + ', '.join(m for m in METRICS if agg['per_metric_headroom'][m]) if agg['any_headroom'] else 'NO deployable headroom'}** "
          "(dwell = engaged commands per attack).", "",
          "## All policies (pooled test split)", "",
          "| policy | dwell | depth | exposed | lure_chains | dead_ends | decoys_deployed |", "|---|---|---|---|---|---|---|"]
    for p in POLICIES:
        v = agg["pooled_test"][p]
        L.append(f"| {p} | {_f(v['dwell'])} | {_f(v['depth'])} | {_f(v['exposed'])} | {_f(v['lure_chains'])} | "
                 f"{_f(v['dead_ends'])} | {_f(v['decoys_deployed'], 1)} |")
    L += ["", "## Per fold (headroom on dwell)", "", "| fold | val runs | test runs | best_fixed joint | floor | ceiling | headroom |",
          "|---|---|---|---|---|---|---|"]
    for fid in agg["folds"]:
        j = agg["jobs"][fid]
        h = j["headroom"]["dwell"]
        L.append(f"| {fid} | {j['n_val_runs']} | {j['n_test_runs']} | {j['selected_on_validation']['best_fixed_joint']} | "
                 f"{_f(h['floor_best_fixed'])} | {_f(h['ceiling'])} | {_f(h['headroom'])} |")
    L += [""]
    (out / "KT_HEADROOM.md").write_text("\n".join(L), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--fold", default=None)
    ap.add_argument("--aggregate", action="store_true")
    ap.add_argument("--out", default=str(HERE / "results_headroom"))
    ap.add_argument("--corpus", default=str(HERE / "out"))
    ap.add_argument("--repeats", type=int, default=1)
    a = ap.parse_args()

    if a.smoke:
        t0 = time.time()
        j = run_fold("K1", a.corpus, repeats=1, cap=8)
        print(json.dumps({"fold": j["fold"], "n_val_runs": j["n_val_runs"], "n_test_runs": j["n_test_runs"],
                          "headroom": j["headroom"], "test_dwell": {p: round(j["test"][p]["dwell"], 3) for p in POLICIES}},
                         indent=1))
        print(f"smoke ok ({time.time() - t0:.0f}s)")
        return 0
    if a.fold:
        out = Path(a.out)
        (out / "jobs").mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        j = run_fold(a.fold, a.corpus, repeats=a.repeats)
        (out / "jobs" / f"{a.fold}.json").write_text(json.dumps(j, indent=1) + "\n", encoding="utf-8")
        print(f"fold {a.fold}: headroom(dwell) {j['headroom']['dwell']['headroom']:+.3f} "
              f"(floor {j['headroom']['dwell']['floor_best_fixed']:.3f}, ceiling {j['headroom']['dwell']['ceiling']:.3f}) "
              f"[{time.time() - t0:.0f}s] -> {out / 'jobs' / (a.fold + '.json')}")
        return 0
    if a.aggregate:
        agg = aggregate(a.out)
        write_report(agg, a.out)
        print(f"aggregate: any_headroom={agg['any_headroom']} per_metric={agg['per_metric_headroom']} "
              f"-> {Path(a.out) / 'KT_HEADROOM.md'}")
        return 0
    ap.error("choose --smoke, --fold, or --aggregate")


if __name__ == "__main__":
    raise SystemExit(main())
