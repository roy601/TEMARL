"""EEMARL v3 Stage 4 on a computer without the Stage 3 actors: rebuild the start there, then run every arm from it.

Why. Stage 4 starts from Stage 3's bc_team_joint actor.pt files, and git does not keep them (*.pt). Retraining Stage 3 on
another computer gives the same scores but not the same weights (measured 2026-12-27 on 3 cells: dev PC vs PC 1, same
code, student summaries equal, weights_sha256 different). Arms trained from two computers' starts would then not share
a start. This script keeps every arm on one start:
  1. it retrains Stage 3's bc_team_joint cells of the pilot seeds with the unchanged Stage 3 code into
     results/stage3_<tag>/cells/bc_team_joint/ (Stage 4 checks their weights and code identity as usual);
  2. it compares them with the committed Stage 3 results (results/stage3; same code, scores, score bundles) and
     writes results/stage4_<tag>/START_CHECK.json;
  3. it runs all Stage 4 arms and scales from them with the unchanged Stage 4 code into results/stage4_<tag>/ and
     writes the Stage 4 report there (STAGE4.md, STAGE4.json).
Nothing in results/stage3 or results/stage4 is read for training or written. Development data only (the development
folds' select and score bundles, as in Stage 4); no evaluation run is read.

Jobs are ordered seed first (every arm and scale of a seed before the next seed), so a run that stops early leaves every
arm with the same seeds. Finished cells are kept: run it again to continue.

  python v3_stage4_rebuild.py --smoke             tiny cells in a temporary folder (routing check, ~2 min)
  python v3_stage4_rebuild.py --workers 20        rebuild + the pilot's cells (v3_stage4.PILOT_SCALES) + report
  python v3_stage4_rebuild.py --report            start check + report only (no simulation)
  --tag pc2                                       cells and report in results/stage4_<tag> (default pc2)
  --start-tag pc2                                 starts in results/stage3_<start-tag> (default: the tag); finished
                                                  starts with the same Stage 3 code and an actor.pt are kept

History. 0.1 (Stage 4 0.1, 2026-12-27): tag pc2, 60 cells; repeated on PC 2 with the same code (by mistake, as tag
v02_pc2; folder renamed results/stage4_pc2_repeat): every start and every cell bit-identical. 0.2 (Stage 4 0.2): the
same starts, new cells:
  python v3_stage4_rebuild.py --workers 20 --tag pc2_v02 --start-tag pc2    3 arms x scale 0.125 x 2 folds x 5 seeds
With --start-tag different from --tag, every start must already be there (actor.pt and result.json with the current
Stage 3 code): the script stops instead of retraining them.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

import v3_setup as V
import v3_stage3 as S3
import v3_stage4 as S4

VERSION = "EEMARL v3 stage 4 rebuild 0.2 (2026-12-27)"
DEFAULT_TAG = "pc2"
COMMITTED_STAGE3 = V.RESULTS / "stage3"


def roots(tag, start_tag=None):
    for x in (tag, start_tag or tag):
        if not x or any(c in x for c in "\\/:. "):
            raise SystemExit(f"bad tag {x!r}: letters, digits, - and _ only")
    return V.RESULTS / f"stage3_{start_tag or tag}", V.RESULTS / f"stage4_{tag}"


def start_root(root3):
    return Path(root3) / "cells" / S4.START_ARM


def _sha_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def environment():
    torch = S4._torch()
    return {"python": sys.version.split()[0], "torch": torch.__version__, "numpy": np.__version__,
            "computer": platform.node(), "script": VERSION, "script_sha256": _sha_file(__file__)}


# ── 1. the start ─────────────────────────────────────────────────────────────────────────────────────────────────
def rebuild_start(folds, seeds, workers, root3, smoke=False):
    """Stage 3's own run_all, start arm only, into root3 (finished cells with the same code are kept)."""
    S3.run_all([S4.START_ARM], tuple(folds), tuple(seeds), max(1, min(workers, len(folds) * len(seeds))), root3,
               smoke=smoke)


def check_start(root3, folds, seeds, committed=COMMITTED_STAGE3):
    """Rebuilt start vs the committed Stage 3 cell of each (fold, seed): same code, same score bundles, same student
    summary (the score that Stage 4 checks its start against); weights are expected to differ across computers."""
    rows, now = [], S3.code_identity()
    for f in folds:
        for s in seeds:
            new = json.loads((S3.cell_dir(root3, S4.START_ARM, f, s) / "result.json").read_text(encoding="utf-8"))
            p = S3.cell_dir(committed, S4.START_ARM, f, s) / "result.json"
            old = json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
            row = {"fold": f, "seed": int(s), "code_is_current": new.get("code") == now,
                   "weights_sha256": new.get("weights_sha256"), "torch": new.get("torch"), "committed": old is not None}
            if old is not None:
                row.update({"same_code": new.get("code") == old.get("code"),
                            "same_score_bundles": new.get("bundle_keys_sha256") == old.get("bundle_keys_sha256"),
                            "same_student": new.get("student") == old.get("student"),
                            "same_agreement": new.get("agreement") == old.get("agreement"),
                            "same_weights": new.get("weights_sha256") == old.get("weights_sha256"),
                            "committed_torch": old.get("torch")})
            rows.append(row)
    n = len(rows)
    summary = {"cells": n, "code_is_current": sum(r["code_is_current"] for r in rows),
               "committed": sum(r["committed"] for r in rows)}
    for k in ("same_code", "same_score_bundles", "same_student", "same_agreement", "same_weights"):
        summary[k] = sum(bool(r.get(k)) for r in rows)
    problems = []
    if summary["code_is_current"] != n:
        problems.append("a rebuilt start was written with other Stage 3 code")
    if summary["committed"] != n:
        problems.append("a committed Stage 3 cell is missing")
    else:
        if summary["same_code"] != n:
            problems.append("Stage 3 code differs from the committed Stage 3 results")
        if summary["same_score_bundles"] != n:
            problems.append("score bundles differ from the committed Stage 3 results")
        if summary["same_student"] != n:
            problems.append(f"the rebuilt start scores differently from the committed Stage 3 student in "
                            f"{n - summary['same_student']} of {n} cells")
    return {"summary": summary, "problems": problems, "cells": rows}


# ── 2. every arm from it ─────────────────────────────────────────────────────────────────────────────────────────
def run_arms(arms, scales, folds, seeds, workers, root4, root_start, smoke=False):
    """Stage 4's cells (its own train_cell through its own _job), seed first; finished cells with the same code and an
    actor.pt are kept (Stage 4's own rule)."""
    jobs, now, total = [], S4.code_identity(), 0
    for s in seeds:
        for f in folds:
            for arm in arms:
                for sc in scales:
                    total += 1
                    d = S4.cell_dir(root4, arm, sc, f, s)
                    p = d / "result.json"
                    if p.exists() and not smoke:
                        old = json.loads(p.read_text(encoding="utf-8"))
                        if old.get("code") == now and (d / "actor.pt").exists():
                            continue
                    jobs.append((arm, S4.check_scale(sc), f, s, str(d), smoke, str(root_start)))
    print(f"{len(jobs)} Stage 4 cells to run ({total - len(jobs)} already done)", flush=True)
    if not jobs:
        return
    t0 = time.time()

    def show(k, r):
        print(f"[{k}/{len(jobs)}] {r[0]} {r[1]} s{r[2]}: {r[3]:.0f}s, chosen update {r[4]}, E1 {r[5]:.3f} "
              f"(start {r[6]:.3f}){' PROBLEM ' + '; '.join(r[7]) if r[7] else ''} ({time.time() - t0:.0f}s)",
              flush=True)

    if workers <= 1:
        for k, j in enumerate(jobs, 1):
            show(k, S4._job(j))
        return
    with ProcessPoolExecutor(max_workers=min(workers, len(jobs)), initializer=S4._init_worker) as ex:
        futures = [ex.submit(S4._job, j) for j in jobs]
        for k, fu in enumerate(as_completed(futures), 1):
            show(k, fu.result())


def write_check(root4, check, env):
    root4.mkdir(parents=True, exist_ok=True)
    rec = {"version": VERSION, "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "environment": env, **check}
    (root4 / "START_CHECK.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")


def say_check(check):
    s = check["summary"]
    print(f"START CHECK: {s['cells']} rebuilt starts; vs committed Stage 3: same code {s['same_code']}, same score "
          f"bundles {s['same_score_bundles']}, same student score {s['same_student']}, same agreement "
          f"{s['same_agreement']}, same weights {s['same_weights']} (weights are expected to differ); problems: "
          f"{check['problems'] or 'none'}", flush=True)


# ── smoke ────────────────────────────────────────────────────────────────────────────────────────────────────────
def smoke(arms):
    """The whole route with tiny cells in a temporary folder: Stage 3 smoke starts -> Stage 4 smoke cells (seed-first
    pool) -> report. Smoke starts score differently from the committed cells by design (fewer bundles)."""
    folds, seeds, scales = tuple(V.world().dev_folds), S4.SMOKE["seeds"], S4.SMOKE["scales"]
    tmp = Path(tempfile.mkdtemp(prefix="v3_stage4_rebuild_smoke_"))
    try:
        root3, root4 = tmp / "stage3", tmp / "stage4"
        rebuild_start(folds, seeds, 2, root3, smoke=True)
        check = check_start(root3, folds, seeds)
        assert check["summary"]["code_is_current"] == len(folds) * len(seeds), check
        assert check["summary"]["same_code"] == len(folds) * len(seeds), check
        run_arms(arms, scales, folds, seeds, 2, root4, start_root(root3), smoke=True)
        for arm in arms:
            for sc in scales:
                for f in folds:
                    for s in seeds:
                        r = json.loads((S4.cell_dir(root4, arm, sc, f, s) / "result.json").read_text(encoding="utf-8"))
                        if r["problems"]:
                            raise RuntimeError(f"smoke {arm} {f} s{s}: {r['problems']}")
                        if r["start"]["weights_sha256"] != json.loads(
                                (S3.cell_dir(root3, S4.START_ARM, f, s) / "result.json").read_text(
                                    encoding="utf-8"))["weights_sha256"]:
                            raise RuntimeError(f"smoke {arm} {f} s{s}: not started from the rebuilt start")
        o = S4.report(root4, folds, seeds, arms, scales)
        if not (root4 / "STAGE4.md").exists() or set(o["arms"]) != {f"{a} {S4.scale_name(sc)}" for a in arms
                                                                    for sc in scales}:
            raise RuntimeError("smoke report incomplete")
        print(f"SMOKE report: {len(o['arms'])} arm rows, contrasts {list(o['contrasts'])}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("SMOKE PASS")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--tag", default=DEFAULT_TAG)
    ap.add_argument("--start-tag", default=None)
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args(argv)
    if S4.START_ARM != "bc_team_joint":
        raise SystemExit(f"{S4.VERSION} starts from Stage 3b ({S4.START_ARM}); this rebuild script is for Stage 4 0.1 "
                         "and 0.2 (Stage 3 starts) only. Use Run-Stage4-v03.ps1.")
    V.load(S4.DATASET)
    S4._torch()
    arms, scales = list(S4.ARMS), tuple(S4.PILOT_SCALES)
    folds, seeds = tuple(V.world().dev_folds), tuple(S4.PILOT_SEEDS)
    if a.smoke:
        smoke(arms)
        return 0
    root3, root4 = roots(a.tag, a.start_tag)
    env = environment()
    if a.start_tag and a.start_tag != a.tag:
        now, missing = S3.code_identity(), []
        for f in folds:
            for s in seeds:
                d = S3.cell_dir(root3, S4.START_ARM, f, s)
                ok = (d / "actor.pt").exists() and (d / "result.json").exists() and json.loads(
                    (d / "result.json").read_text(encoding="utf-8")).get("code") == now
                if not ok:
                    missing.append(f"{f} s{s}")
        if missing:
            raise SystemExit(f"--start-tag {a.start_tag}: starts missing or written with other Stage 3 code in {root3} "
                             f"({', '.join(missing)}); they would be retrained. Stopped.")
    if not a.report:
        t0 = time.time()
        print(f"{VERSION}; {S4.VERSION} (KL anchor 0 at {S4.KL_DECAY} of the budget, scales {scales}): start -> "
              f"{root3}, cells -> {root4}; python {env['python']}, torch {env['torch']}", flush=True)
        rebuild_start(folds, seeds, a.workers, root3)
        check = check_start(root3, folds, seeds)
        write_check(root4, check, env)
        say_check(check)
        run_arms(arms, scales, folds, seeds, a.workers, root4, start_root(root3))
        print(f"done in {(time.time() - t0) / 60:.1f} min", flush=True)
    check = check_start(root3, folds, seeds)
    write_check(root4, check, env)
    say_check(check)
    o = S4.report(root4, folds, seeds, arms, scales)
    print(f"STAGE4 report written to {root4 / 'STAGE4.md'}; problems: {o['problems'] or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
