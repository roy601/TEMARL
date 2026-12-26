# -*- coding: utf-8 -*-
"""EEMARL v3 result verifier (audit 5, 2026-12-26). Checks every saved development run and runs every job again.

For every results folder (results/headroom/*, results/stage2/*, results/audit/*; smoke folders are skipped):
  completeness  a job file for every (fold, seed) of the run and no other; each job holds exactly the run's rules, in
                order; the run's job list (fold, seed, bundle fingerprint) matches the job files
  bundles       each job's bundle fingerprint equals the fingerprint of v3_setup.score_bundles(fold, seed) now
  learners      worlds with frozen learners (CAM-LDS; CasinoLimit without a goal): every (arm, fold, seed) result file
                exists (v3_headroom.learner_values refuses a missing one) and the analysis lists every learner
  analysis      v3_headroom.analyse on the saved jobs gives the saved analysis (every number, as JSON). Exact, or
                equal up to floating point: the same keys and non-numbers, every number within a relative 1e-12
                (reported as 'last bit' with the largest difference). The analysis' interval bounds and p values
                come from scipy's t distribution, whose last bit differs between numpy/scipy builds (PC 1 against
                the dev PC: 1e-16); its means, and every simulated number, do not
  encoders      the encoder v3 weights a run used are the weights on disk now (Stage 2, audit)
  replay        every job is run again with the code on disk now; every rule's summary, burn calibration (and own-log
                calibration where recorded) and goal-command outcomes must be identical. No tolerance. A difference
                is reported with its size (largest absolute difference of any number), so a last-bit difference from
                another CPU or numpy build can be told apart from a changed result; it still fails.
The code identity of each run is recorded. A run written before a later code edit is accepted only through the exact
replay, which is what shows that the edit changed no number.

  python v3_verify.py --workers 6              every folder, full replay (about 1.5 h on 6 CPU workers)
  python v3_verify.py --no-replay              the fast checks only
  python v3_verify.py --folders stage2/camlds_camlds audit/camlds_camlds

Writes results/VERIFY.json and results/VERIFY.md (with --folders: results/VERIFY_partial.*), with the machine
(processor, Python, numpy, scipy). Exit code 1 if any check fails. It reads no evaluation run.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import platform
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
KINDS = ("headroom", "stage2", "audit")


def discover(selected=None):
    """{(dataset, goal): [folder relative to results/]} of every non-smoke run folder."""
    out = {}
    for kind in KINDS:
        for p in sorted((RESULTS / kind).glob("*/HEADROOM.json")) if (RESULTS / kind).exists() else []:
            rel = f"{kind}/{p.parent.name}"
            if selected and rel not in selected:
                continue
            res = json.loads(p.read_text(encoding="utf-8"))
            if res.get("smoke"):
                continue
            out.setdefault((res["dataset"], res["goal"]), []).append(rel)
    if selected:
        missing = set(selected) - {f for v in out.values() for f in v}
        if missing:
            raise SystemExit(f"no such run folder: {sorted(missing)}")
    return out


# ── one world (a separate process) ──────────────────────────────────────────────────────────────────────────────
def _norm(w, x):
    return json.loads(json.dumps(w.paths._clean(x), allow_nan=False))


def _fields(rec):
    return {k: rec[k] for k in ("summary", "calibration", "calibration_own", "calibration_view", "calibration_own_view",
                                "goal_commands") if k in rec}


ANALYSIS_RTOL = 1e-12                                 # floating point only; the replay has no tolerance


def _maxrel(a, b):
    """Largest relative difference between two JSON values (inf if their structure or a non-number differs)."""
    if isinstance(a, bool) or isinstance(b, bool) or a is None or b is None or isinstance(a, str) or isinstance(b, str):
        return 0.0 if a == b else math.inf
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        d = abs(float(a) - float(b))
        return 0.0 if d == 0.0 else d / max(abs(float(a)), abs(float(b)))
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            return math.inf
        return max([_maxrel(a[k], b[k]) for k in a], default=0.0)
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return math.inf
        return max([_maxrel(x, y) for x, y in zip(a, b)], default=0.0)
    return math.inf


def _maxdiff(a, b):
    """Largest absolute difference between two JSON values (inf if their structure or a non-number differs)."""
    if isinstance(a, bool) or isinstance(b, bool) or a is None or b is None or isinstance(a, str) or isinstance(b, str):
        return 0.0 if a == b else math.inf
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b))
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            return math.inf
        return max([_maxdiff(a[k], b[k]) for k in a], default=0.0)
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return math.inf
        return max([_maxdiff(x, y) for x, y in zip(a, b)], default=0.0)
    return math.inf


def machine():
    import numpy as np
    import scipy
    return {"processor": platform.processor(), "machine": platform.machine(), "system": platform.platform(),
            "python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__}


def verify_world(dataset, goal, folders, workers, replay):
    import v3_setup as V
    w = V.load(dataset, None if dataset == "camlds" else goal)
    import v3_headroom as HR
    HR._init(dataset, None if dataset == "camlds" else goal)
    R = HR._R
    now = V.code_identity()
    report, todo = {}, []
    for rel in folders:
        root = RESULTS / rel
        res = json.loads((root / "HEADROOM.json").read_text(encoding="utf-8"))
        rec = {"dataset": dataset, "goal": goal, "stage": res.get("stage", 1), "rules": len(res["rules"]),
               "folds": res["folds"], "seeds": res["seeds"], "code_written": res["code"],
               "code_now": now, "same_code": res["code"] == now, "problems": []}
        bad = rec["problems"]
        want = {f"{f}_s{s}.json" for f in res["folds"] for s in res["seeds"]}
        have = {p.name for p in (root / "jobs").glob("*.json")}
        if want != have:
            bad.append(f"job files: missing {sorted(want - have)[:5]}, extra {sorted(have - want)[:5]}")
        jobs = []
        listed = {(j["fold"], j["seed"]): j["bundle_keys_sha256"] for j in res["jobs"]}
        if len(listed) != len(res["jobs"]) or set(listed) != {(f, s) for f in res["folds"] for s in res["seeds"]}:
            bad.append("the run's job list does not cover every (fold, seed) exactly once")
        for f in res["folds"]:
            for s in res["seeds"]:
                p = root / "jobs" / f"{f}_s{s}.json"
                if not p.exists():
                    continue
                j = json.loads(p.read_text(encoding="utf-8"))
                jobs.append(j)
                if (j["fold"], j["seed"]) != (f, s):
                    bad.append(f"{p.name}: holds {j['fold']} s{j['seed']}")
                if list(j["rules"]) != list(res["rules"]):
                    bad.append(f"{p.name}: rules differ from the run's rule list")
                b = V.score_bundles(f, s)
                fp = w.paths.fingerprint([[x.key.get("runs"), x.key.get("offsets")] for x in b])
                if j["bundle_keys_sha256"] != fp or listed.get((f, s)) != fp:
                    bad.append(f"{p.name}: bundle fingerprint differs from score_bundles({f}, {s})")
                if replay:
                    todo.append((rel, j))
        rec["jobs"] = len(jobs)
        rec["job_codes"] = sorted({j["code"] for j in jobs})
        try:
            ana = HR.analyse(dataset, res["goal"], jobs, res["folds"], res["seeds"], res["rules"], False)
            rec["learners"] = ana["learners"]
            expect = [f"{a} {c}" for a, c in HR.LEARNERS[dataset]] if (dataset == "camlds" or res["goal"] == "none") else []
            if sorted(expect) != ana["learners"]:
                bad.append(f"learners: {ana['learners']} instead of {sorted(expect)}")
            now_ana = _norm(w, ana)
            if now_ana == res["analysis"]:
                rec["analysis"] = "identical"
            else:
                diff = [k for k in res["analysis"] if now_ana.get(k) != res["analysis"][k]]
                rdiff = _maxrel(res["analysis"], now_ana)
                if rdiff <= ANALYSIS_RTOL:
                    rec["analysis"] = f"last bit (relative {rdiff:.1e})"
                    rec["analysis_last_bit"] = {"keys": diff, "max_relative_difference": rdiff}
                else:
                    rec["analysis"] = "different"
                    bad.append(f"analysis recomputed from the saved jobs differs in: {diff} (largest relative "
                               f"difference {rdiff:.3g})" if math.isfinite(rdiff) else
                               f"analysis recomputed from the saved jobs differs in: {diff} (in structure or a "
                               f"non-number)")
        except Exception as ex:                       # e.g. a missing learner file
            bad.append(f"analysis: {type(ex).__name__}: {ex}")
        if res.get("encoders"):
            for f, h in res["encoders"].items():
                cur = R.predictor_of(f).sha
                if cur != h:
                    bad.append(f"encoder {f}: run used {h[:12]}, disk has {cur[:12]}")
        rec["encoders"] = res.get("encoders") or {}
        report[rel] = rec
    if replay and todo:
        from concurrent.futures import ProcessPoolExecutor
        args = [(j["fold"], int(j["seed"]), list(j["rules"]), any("calibration_own" in r for r in j["rules"].values()))
                for _, j in todo]
        t0 = time.time()
        if workers <= 1:
            out = [HR._job(a) for a in args]
        else:
            with ProcessPoolExecutor(workers, initializer=HR._init,
                                     initargs=(dataset, None if dataset == "camlds" else goal)) as ex:
                out = []
                for k, r in enumerate(ex.map(HR._job, args)):
                    out.append(r)
                    if (k + 1) % 10 == 0:
                        print(f"  {dataset}/{goal}: replayed {k + 1}/{len(args)} jobs ({time.time() - t0:.0f}s)", flush=True)
        for (rel, saved), new in zip(todo, out):
            rec = report[rel]
            rec.setdefault("replay", {"jobs": 0, "rules": 0, "identical": 0, "max_abs_difference": 0.0,
                                      "rules_over_1e-9": 0, "mismatches": []})
            rp = rec["replay"]
            rp["jobs"] += 1
            for n, old in saved["rules"].items():
                rp["rules"] += 1
                a, b = _fields(old), _norm(w, _fields(new["rules"][n]))
                if a == b:
                    rp["identical"] += 1
                    continue
                d = _maxdiff(a, b)
                rp["max_abs_difference"] = max(rp["max_abs_difference"], d)
                rp["rules_over_1e-9"] += d > 1e-9
                if len(rp["mismatches"]) < 20:
                    rp["mismatches"].append({"fold": saved["fold"], "seed": saved["seed"], "rule": n,
                                             "fields": [k for k in a if a[k] != b.get(k)],
                                             "max_abs_difference": d if math.isfinite(d) else "structure"})
            if new["bundle_keys_sha256"] != saved["bundle_keys_sha256"]:
                rec["problems"].append(f"replay of {saved['fold']} s{saved['seed']}: other bundles")
        for rel, rec in report.items():
            rp = rec.get("replay")
            if rp and rp["identical"] != rp["rules"]:
                m = rp["max_abs_difference"]
                rec["problems"].append(f"replay: {rp['rules'] - rp['identical']} of {rp['rules']} rule results differ "
                                       f"({rp['rules_over_1e-9']} by more than 1e-9; largest difference "
                                       f"{m:.3g})" if math.isfinite(m) else f"replay: {rp['rules'] - rp['identical']} of "
                                       f"{rp['rules']} rule results differ (in structure or a count)")
            if rp and not math.isfinite(rp["max_abs_difference"]):
                rp["max_abs_difference"] = "structure"
            if rp and rp["jobs"] != rec["jobs"]:
                rec["problems"].append("replay did not cover every job")
    for rec in report.values():
        rec["passed"] = not rec["problems"] and (not replay or "replay" in rec)
    return report


# ── report ───────────────────────────────────────────────────────────────────────────────────────────────────────
def write_md(out, path):
    L = ["# EEMARL v3 result verification (audit 5)", "",
         "Every saved development run of `results/` checked and run again with the code on disk "
         f"({'full replay' if out['replay'] else 'no replay'}). No evaluation run is read. Written {out['written']}.", "",
         "Machine: " + ", ".join(f"{k} {v}" for k, v in out.get("machine", {}).items()) + ".", "",
         "| Run folder | Stage | Rules | Jobs | Code as written | Learners | Analysis recomputed | Replay identical | Result |",
         "|---|---|---|---|---|---|---|---|---|"]
    for rel, r in out["folders"].items():
        rp = r.get("replay")
        L.append(f"| {rel} | {r['stage']} | {r['rules']} | {r['jobs']} | {'same' if r['same_code'] else 'earlier'} | "
                 f"{len(r.get('learners', []))} | {r.get('analysis', '-')} | "
                 f"{(str(rp['identical']) + '/' + str(rp['rules'])) if rp else '-'} | "
                 f"**{'PASS' if r['passed'] else 'FAIL'}** |")
    probs = [(rel, p) for rel, r in out["folders"].items() for p in r["problems"]]
    L += ["", "Problems: " + ("none." if not probs else ""), ""]
    L += [f"- {rel}: {p}" for rel, p in probs]
    L += ["", "'earlier' = the run was written before a later edit of a v3 file; the exact replay with the code on disk "
          "is what accepts it. 'last bit' = the recomputed analysis equals the saved one up to floating point (relative "
          f"{ANALYSIS_RTOL:g}): its t-interval bounds and p values differ in the last bit between numpy/scipy builds; "
          "means and simulated numbers are compared exactly.", "", f"**Overall: {'PASS' if out['passed'] else 'FAIL'}** ({out['seconds']:.0f}s)", ""]
    Path(path).write_text("\n".join(L), encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--folders", nargs="+", default=None, help="run folders relative to results/, e.g. stage2/camlds_camlds")
    ap.add_argument("--workers", type=int, default=max(1, min(6, (os.cpu_count() or 2) - 2)))
    ap.add_argument("--no-replay", action="store_true")
    ap.add_argument("--world", default=None, help=argparse.SUPPRESS)      # internal: one world in this process
    ap.add_argument("--part", default=None, help=argparse.SUPPRESS)
    ap.add_argument("--root", default=None, help="another results folder (negative-control checks of the verifier)")
    a = ap.parse_args(argv)
    global RESULTS
    if a.root:
        RESULTS = Path(a.root).resolve()
    if a.world:
        dataset, goal = a.world.split(":")
        rep = verify_world(dataset, goal, a.folders, a.workers, not a.no_replay)
        Path(a.part).write_text(json.dumps(rep, indent=1), encoding="utf-8")
        return 0
    t0 = time.time()
    worlds = discover(a.folders)
    folders, codes = {}, {}
    with tempfile.TemporaryDirectory(prefix="v3_verify_") as tmp:
        for (dataset, goal), rels in worlds.items():
            part = Path(tmp) / f"{dataset}_{goal}.json"
            print(f"{dataset} / {goal}: {', '.join(rels)}", flush=True)
            cmd = [sys.executable, str(HERE / "v3_verify.py"), "--world", f"{dataset}:{goal}", "--part", str(part),
                   "--workers", str(a.workers), "--root", str(RESULTS), "--folders", *rels] + (["--no-replay"] if a.no_replay else [])
            code = subprocess.call(cmd, cwd=str(HERE))
            if code != 0 or not part.exists():
                for rel in rels:
                    folders[rel] = {"stage": "?", "rules": 0, "jobs": 0, "same_code": False, "passed": False,
                                    "problems": [f"verifier process failed with exit code {code}"]}
                continue
            got = json.loads(part.read_text(encoding="utf-8"))
            if set(got) != set(rels):
                raise RuntimeError(f"verifier world {dataset}/{goal} returned {sorted(got)} for {rels}")
            folders.update(got)
    order = [f"{k}/{x}" for k in KINDS for x in sorted(p.split("/", 1)[1] for p in folders if p.startswith(k + "/"))]
    out = {"study": "EEMARL v3 result verification (audit 5)", "written": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "replay": not a.no_replay, "machine": machine(), "folders": {k: folders[k] for k in order},
           "passed": all(r["passed"] for r in folders.values()) and bool(folders), "seconds": time.time() - t0}
    stem = "VERIFY" if not a.folders else "VERIFY_partial"
    (RESULTS / f"{stem}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    write_md(out, RESULTS / f"{stem}.md")
    print(f"{'PASS' if out['passed'] else 'FAIL'}: wrote {RESULTS / (stem + '.md')} ({out['seconds']:.0f}s)")
    return 0 if out["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
