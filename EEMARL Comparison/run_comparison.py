# -*- coding: utf-8 -*-
"""Adapted baselines for EEMARL 2.0-response (ADDENDUM_1.1_COMPARATORS.md). Run from this folder:

  python run_comparison.py test                               # unit tests (CPU, ~1 min)
  python run_comparison.py smoke --method lin                 # one tiny cell end to end (not a result)
  python run_comparison.py freeze --method lin --approved-on YYYY-MM-DD   # user's decision, per method
  python run_comparison.py run --method lin --workers 16      # production: 32 folds x 10 seeds (resumable)
  python run_comparison.py status --method lin
  python run_comparison.py validation --method lin            # validation-only summary (test stays sealed)
  python run_comparison.py verify --method lin                # every recorded artifact hash of every cell
  python run_comparison.py verify --method yu [--require-checkpoints]   # adapted Yu (model.pt where present)
  python run_comparison.py family7-dry-run                    # Family 7 pipeline on VALIDATION traces
  python run_comparison.py open-test                          # Family 7 on the sealed test: ONCE, after
                                                              # EEMARL's own `run_eemarl.py open-test`
  python run_comparison.py yu-freeze --approved-on YYYY-MM-DD # adapted Yu 2022: user's decision, before yu-run
  python run_comparison.py yu-run --workers 12                # 3 units x 32 folds x 10 seeds (CPU, resumable)
  python run_comparison.py yu-status
  python run_comparison.py kuwano-dry-run                     # Kuwano + Yu vs EEMARL encoders (protocol 1.3):
                                                              # validation-only pipeline check
  python run_comparison.py kuwano-freeze --approved-on YYYY-MM-DD   # user's decision
  python run_comparison.py kuwano-open-test                   # ONCE, after EEMARL's own open-test

Test outputs are written sealed and are never summarised before `open-test`.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import get_context
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

METHODS = {"lin": "adapted_lin.lin", "drdppo": "adapted_drdppo.drdppo", "d3o": "adapted_d3o.d3o",
           "d3o21": "adapted_d3o.d3o_v2_1", "asd": "adapted_asd.asd"}


def _method(key):
    import importlib
    if key not in METHODS:
        raise SystemExit(f"unknown method {key!r}; known: {', '.join(METHODS)}")
    return importlib.import_module(METHODS[key])


def _selected(a):
    from common.core import cells
    fs = cells.folds()
    if a.folds:
        known = {f["fold"] for f in fs}
        bad = [x for x in a.folds if x not in known]
        if bad:
            raise SystemExit(f"unknown folds: {bad}")
        fs = [f for f in fs if f["fold"] in set(a.folds)]
    bad = [s for s in a.seeds if not 0 <= s <= 9]
    if bad:
        raise SystemExit(f"seeds must be 0-9: {bad}")
    return fs


def _job(key, fold_id, seed):
    from common import core
    m = _method(key)
    t0 = time.time()
    core.run_cell(m, core.cells.fold_by_id(fold_id), seed)
    return fold_id, seed, time.time() - t0


def stage_test(a):
    r = subprocess.run([sys.executable, "-W", "ignore", "-m", "unittest", "discover", "-s", str(HERE / "tests"),
                        "-t", str(HERE)], cwd=HERE)
    if r.returncode:
        raise SystemExit("tests failed")


def stage_smoke(a):
    from common import core
    m = _method(a.method)
    f = core.cells.folds()[0]
    with tempfile.TemporaryDirectory() as d:
        t0 = time.time()
        rec = core.run_cell(m, f, 0, out=Path(d), env_steps=3 * 4096, repeats=2)
        ok = core.cell_complete(m, f, 0, out=Path(d), env_steps=3 * 4096, repeats=2)
    print(f"SMOKE {'PASS' if ok else 'FAIL'}: adapted {m.NAME}, fold {f['fold']} s0, "
          f"{rec['env_steps_achieved']} steps, {len(rec['curve'])} checks, {time.time() - t0:.1f} s "
          f"(smoke budget; not a result)")
    if not ok:
        raise SystemExit(1)


def stage_freeze(a):
    from common import core
    if not a.approved_on:
        raise SystemExit("freeze needs --approved-on YYYY-MM-DD")
    m = _method(a.method)
    rec = core.freeze_method(m, a.approved_on)
    print(f"FROZEN adapted {m.NAME} (frozen methods: {list(rec['methods'])}) -> {core.FREEZE}")


def stage_run(a):
    from common import core
    m = _method(a.method)
    core.require_freeze(m)
    fs = _selected(a)
    jobs = [(f["fold"], s) for f in fs for s in a.seeds if not core.cell_complete(m, f, s)]
    print(f"adapted {m.NAME}: {len(jobs)} cells to run", flush=True)
    bad, done = [], 0
    with ProcessPoolExecutor(max_workers=a.workers, mp_context=get_context("spawn")) as ex:
        futs = {ex.submit(_job, a.method, fid, s): (fid, s) for fid, s in jobs}
        for fu in as_completed(futs):
            done += 1
            fid, s = futs[fu]
            try:
                _, _, sec = fu.result()
                print(f"  [{done}/{len(jobs)}] {fid} s{s}: {sec / 60:.1f} min", flush=True)
            except Exception as exc:                               # keep going; report at the end
                bad.append((fid, s, repr(exc)[:300]))
                print(f"  [{done}/{len(jobs)}] {fid} s{s}: FAILED {exc!r}"[:400], flush=True)
    have = sum(core.cell_complete(m, f, s) for f in fs for s in a.seeds)
    print(f"adapted {m.NAME}: {have}/{len(fs) * len(a.seeds)} complete, {len(bad)} failures")
    if have < len(fs) * len(a.seeds):
        raise SystemExit("incomplete: rerun the same command (finished cells are kept)")


def stage_status(a):
    from common import core
    m = _method(a.method)
    fs = _selected(a)
    have = sum(core.cell_complete(m, f, s) for f in fs for s in a.seeds)
    print(f"adapted {m.NAME}: {have}/{len(fs) * len(a.seeds)} complete")


def stage_validation(a):
    """Validation only: selected-checkpoint validation E1/P1 per family. The sealed test is never read."""
    import numpy as np
    from common import core
    m = _method(a.method)
    rows = []
    for f in _selected(a):
        for s in a.seeds:
            p = core.cell_dir(m, f["fold"], s) / "result.json"
            if core.cell_complete(m, f, s):
                r = core.paths.read_json(p)
                rows.append((f["family"], r["best_validation"]["E1"], r["best_validation"]["P1"], r["best_step"]))
    if not rows:
        raise SystemExit("no complete cells")
    for fam in sorted({x[0] for x in rows}) + ["all"]:
        sel = [x for x in rows if fam in ("all", x[0])]
        p1 = [x[2] for x in sel if x[2] is not None]
        print(f"{fam:18s} cells {len(sel):3d}  val E1 {np.mean([x[1] for x in sel]):.3f}  "
              f"val P1 {np.mean(p1) if p1 else float('nan'):.3f}  mean selected step "
              f"{np.mean([x[3] for x in sel]):,.0f}")


def stage_verify(a):
    """Every file each cell record lists, against its recorded hash (file hashes only; nothing sealed is read)."""
    import verify_cells as V
    fs = _selected(a)
    if a.method == "yu":
        r = V.check_yu(fs, a.seeds, require_checkpoints=a.require_checkpoints)
        ck = r["checkpoints"]
        extra = (f"; model.pt equal {ck['equal']}, absent {ck['absent']}, changed {ck['changed']}"
                 + ("" if a.require_checkpoints else " (absent allowed: local only)"))
    else:
        r = V.check_method(_method(a.method), fs, a.seeds)
        extra = f"; {r['files_checked']} files hashed"
    for cell, probs in list(r["bad"].items())[:20]:
        print(f"  BAD {cell}: {'; '.join(probs)}")
    ok = r["cells"] - len(r["bad"])
    print(f"VERIFY {'PASS' if not r['bad'] else 'FAIL'}: adapted {r['method']}: {ok}/{r['cells']} cells intact{extra}")
    if r["bad"]:
        raise SystemExit(1)


def _eemarl_out(a):
    import family7 as F7
    return Path(a.eemarl_out) if a.eemarl_out else F7.EEMARL_OUT


def stage_family7_dry_run(a):
    """Family 7 on validation traces (already known): checks the pipeline; never reads a test file."""
    import family7 as F7
    res = F7.dry_run(_eemarl_out(a), folds=_selected(a), seeds=a.seeds)
    print(f"FAMILY 7 DRY RUN (validation): {len(res['family7'])} contrasts, {res['checks']['traces']} traces "
          f"replayed -> results/FAMILY7_val/REPORT.md")


def stage_open_test(a):
    import family7 as F7
    print("Family 7 test opened ->", F7.open_test(_eemarl_out(a)))


def _yu_job(unit, fold_id, seed):
    import torch
    torch.set_num_threads(1)
    from common.core import cells
    from prediction_yu import yu
    t0 = time.time()
    yu.run_cell(unit, cells.fold_by_id(fold_id), seed)
    return time.time() - t0


def stage_yu_freeze(a):
    from prediction_yu import yu
    if not a.approved_on:
        raise SystemExit("yu-freeze needs --approved-on YYYY-MM-DD")
    yu.freeze(a.approved_on)
    print(f"FROZEN adapted Yu {yu.VERSION} -> {yu.FREEZE}")


def _yu_jobs(a):
    from prediction_yu import yu
    fs = _selected(a)
    return [(u, f["fold"], s) for u in yu.UNITS for f in fs for s in a.seeds if not yu.cell_complete(u, f, s)], fs


def stage_yu_run(a):
    from prediction_yu import yu
    yu.require_freeze()
    jobs, fs = _yu_jobs(a)
    print(f"adapted Yu: {len(jobs)} cells to run", flush=True)
    bad, done = [], 0
    with ProcessPoolExecutor(max_workers=a.workers, mp_context=get_context("spawn")) as ex:
        futs = {ex.submit(_yu_job, *j): j for j in jobs}
        for fu in as_completed(futs):
            done += 1
            u, fid, s = futs[fu]
            try:
                print(f"  [{done}/{len(jobs)}] {u} {fid} s{s}: {fu.result():.0f} s", flush=True)
            except Exception as exc:                               # keep going; report at the end
                bad.append((u, fid, s, repr(exc)[:300]))
                print(f"  [{done}/{len(jobs)}] {u} {fid} s{s}: FAILED {exc!r}"[:400], flush=True)
    left, _ = _yu_jobs(a)
    total = len(yu.UNITS) * len(fs) * len(a.seeds)
    print(f"adapted Yu: {total - len(left)}/{total} complete, {len(bad)} failures")
    if left:
        raise SystemExit("incomplete: rerun the same command (finished cells are kept)")


def stage_yu_status(a):
    from prediction_yu import yu
    left, fs = _yu_jobs(a)
    total = len(yu.UNITS) * len(fs) * len(a.seeds)
    print(f"adapted Yu: {total - len(left)}/{total} complete")


def stage_kuwano_dry_run(a):
    """Protocol 1.3 on validation: alignment, sealed files, thresholds. Never reads a test target or logit."""
    from prediction_kuwano import kuwano_eemarl as K
    res = K.dry_run(_eemarl_out(a))
    print(f"KUWANO DRY RUN (validation): {res['alignment']['conditions']} conditions x {res['alignment']['folds']} "
          f"folds aligned, {res['sealed_encoder_outputs_checked']} sealed encoder outputs checked "
          f"-> results/KUWANO_val/REPORT.md")


def stage_kuwano_freeze(a):
    from prediction_kuwano import kuwano_eemarl as K
    if not a.approved_on:
        raise SystemExit("kuwano-freeze needs --approved-on YYYY-MM-DD")
    K.freeze(a.approved_on)
    print(f"FROZEN Idea 01 protocol {K.PROTOCOL_VERSION} -> {K.FREEZE}")


def stage_kuwano_open_test(a):
    from prediction_kuwano import kuwano_eemarl as K
    print("Kuwano comparison test opened ->", K.open_test(_eemarl_out(a)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["test", "smoke", "freeze", "run", "status", "validation",
                                      "verify", "family7-dry-run", "open-test", "kuwano-dry-run", "kuwano-freeze",
                                      "kuwano-open-test", "yu-freeze", "yu-run", "yu-status"])
    ap.add_argument("--method", default="lin")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    ap.add_argument("--folds", nargs="+")
    ap.add_argument("--seeds", nargs="+", type=int, default=list(range(10)))
    ap.add_argument("--approved-on")
    ap.add_argument("--require-checkpoints", action="store_true",
                    help="verify --method yu: a missing model.pt is a failure (use on the training PC)")
    ap.add_argument("--eemarl-out", help="EEMARL's results folder (default: EEMARL v.1/results_standalone)")
    a = ap.parse_args()
    if a.workers < 1:
        ap.error("--workers must be positive")
    {"test": stage_test, "smoke": stage_smoke, "freeze": stage_freeze, "run": stage_run,
     "status": stage_status, "validation": stage_validation, "verify": stage_verify, "family7-dry-run": stage_family7_dry_run,
     "open-test": stage_open_test, "kuwano-dry-run": stage_kuwano_dry_run, "kuwano-freeze": stage_kuwano_freeze,
     "kuwano-open-test": stage_kuwano_open_test, "yu-freeze": stage_yu_freeze, "yu-run": stage_yu_run,
     "yu-status": stage_yu_status}[a.stage](a)


if __name__ == "__main__":
    main()
