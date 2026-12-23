# -*- coding: utf-8 -*-
"""Command line of the tuning study's CONFIRMATION stage (PROTOCOL.md 1.0 sections 7-8). ORCHESTRATION ONLY: the
numbers come from ts_cell.run_cell (training, unchanged) and cf_core (held-out evaluation, references, decision).

  selftest  --workers 4                  every check in test_confirm.py
  smoke     --device cuda                tiny cells, a tiny opening in a temporary folder, the decision code, timing
  encoders  --device cuda --workers 4    50 encoders (MF1-MF5 x seeds 10-19), multifront's recipe
  train     --device cuda --workers 4    250 training cells (300 planned; strict_IPPO's tuned config is C00, so it
                                         runs once). Reads training and select runs only.
  open      --device cuda --workers 4 --confirm-open OPEN-HELDOUT
                                         ONCE, after every training cell is complete: writes HELDOUT_OPENED.json,
                                         evaluates every cell and the references on the held-out runs, then summary
  summary                                the frozen decision -> results/confirmation/CONFIRMATION.json and .md
  verify    [--results-only]             every cell, evaluation and the summary are complete and consistent

The tuned configurations are recomputed from the stage-A/B cells and must equal results/tuning/TUNED.json.
One computer: results/confirmation/CONFIRM_HOST.json refuses a second one (encoders and RUN_STACK.json are local).
"""
from __future__ import annotations

import argparse
import collections
import platform
import shutil
import sys
import time
import traceback
from pathlib import Path

CHERE = Path(__file__).resolve().parent
TS = CHERE.parent
for _p in (str(TS), str(CHERE)):
    if _p in sys.path:
        sys.path.remove(_p)
    sys.path.insert(0, _p)

import cf_core as CF  # noqa: E402  first (puts tuning_study on sys.path, imports ts_common)
import ts_common as P  # noqa: E402
import mf_cell as MC  # noqa: E402
import mf_encoders as X  # noqa: E402
import pool as PL  # noqa: E402
import ts_cell as CL  # noqa: E402
import ts_train as TT  # noqa: E402
import ts_tune as TU  # noqa: E402
import tune as TN  # noqa: E402  stage-A/B helpers (read-only use): _job, locks, ranking
from eemarl import device as DEV  # noqa: E402

paths = P.paths
ROOT = CF.ROOT
OPEN_WORD = "OPEN-HELDOUT"
SMOKE = paths.RESULTS / "tuning_confirm_smoke"
TUNED_LOCK = ROOT / "TUNED_LOCK.json"
SUMMARY = ROOT / "CONFIRMATION.json"


# ── jobs ────────────────────────────────────────────────────────────────────────────────────────────────────
def _job(j):
    """One unit of work in a worker process: encoder | train (the tuning study's own job) | eval | reference."""
    if j["kind"] in ("encoder", "train"):
        return TN._job(j)
    DEV.configure(j.get("device", "cpu"), TN.threads())
    name, t0 = j["name"], time.time()
    hb = lambda **kw: PL.try_write_heartbeat(TN.heartbeat(j["root"], name), cell=name, **kw)
    try:
        if j["kind"] == "eval":
            c = (j["arm"], j["config"], j["fold"], j["seed"])
            with PL.single_writer(CF.eval_dir(c[0], c[2], c[3], j["root"], c[1]) / "writer.lock"):
                if CF.eval_status(*c, j["root"], j["design"], j["n"]) == "complete":
                    return "skip", f"skip (complete) {name}"
                e = CF.evaluate_cell(*c, j["device"], j["root"], j["design"], hb, j["n"])
            p = e["final"][CF.PRIMARY]
            return "done", (f"done {name}: primary E1 {CF.metric(p, 'E1'):.2f}, P1 {CF.metric(p, 'P1'):.3f} "
                            f"({time.time() - t0:.0f}s)")
        with PL.single_writer(CF.eval_dir("references", j["fold"], j["seed"], j["root"]) / "writer.lock"):
            if CF.reference_status(j["fold"], j["seed"], j["root"], j["n"]) == "complete":
                return "skip", f"skip (complete) {name}"
            e = CF.reference_cell(j["fold"], j["seed"], j["device"], j["root"], j["design"], hb, j["n"])
        return "done", f"done {name}: best fixed {e['best_fixed']} ({time.time() - t0:.0f}s)"
    except Exception:
        hb(phase="FAILED", update=None)
        return "failed", f"FAILED {name}\n{traceback.format_exc()}"


def run_jobs(a, jobs, label, root):
    root = Path(root)
    (root / "logs").mkdir(parents=True, exist_ok=True)
    log, tally = root / "logs" / f"{label}_{time.strftime('%Y%m%d_%H%M%S')}.log", collections.Counter()

    def report(kind, msg):
        line = f"{time.strftime('%H:%M:%S')} {msg}"
        print(line, flush=True)
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
        if kind != "status":
            tally[kind] += 1
    report("status", f"{label}: {len(jobs)} jobs, device {a.device}, workers {a.workers}")
    for j in jobs:
        j["root"] = str(root)
    if a.workers <= 1:
        for j in jobs:
            report(*_job(j))
    else:
        names = [j["name"] for j in jobs]
        PL.run_jobs(jobs, "confirm:_job", a.workers, report, names=names,
                    heartbeat_of=lambda i: TN.heartbeat(root, names[i]), status_every=a.status_every,
                    extra_paths=[str(CHERE), str(TS)])
    CF.code_sha()
    report("status", f"{label} finished: {dict(tally)}")
    return 1 if tally["failed"] else 0


# ── guards ──────────────────────────────────────────────────────────────────────────────────────────────────
def host_guard(start=False):
    p, me = ROOT / "CONFIRM_HOST.json", platform.node()
    if p.exists():
        host = paths.read_json(p)["host"]
        if host != me:
            raise SystemExit(f"the confirmation stage was started on {host}: run its steps there (this is {me})")
    elif start:
        paths.write_json(p, {"host": me, "written": time.strftime("%Y-%m-%dT%H:%M:%S")})
    else:
        raise SystemExit("the confirmation stage has not started on this computer: run `python confirm.py encoders`")


def tuned_from_cells():
    """The tuning rule applied again to the stage-A/B results (results only); must equal TUNED.json."""
    rank, bad = TN.stage_a_result(None, encoder_here=False)
    if bad:
        raise SystemExit(f"stage A is not complete or not valid ({len(bad)} cells), e.g. {bad[:2]}")
    scores, bad = TU.collect_scores(TN.all_cells(rank), stack=None, encoder_here=False)
    if bad:
        raise SystemExit(f"stage B is not complete or not valid ({len(bad)} cells), e.g. {bad[:2]}")
    tuned = TU.tuned_choice(scores, TN.chosen_b(rank))
    if not TN.TUNED.exists() or paths.read_json(TN.TUNED)["tuned"] != tuned:
        raise SystemExit("results/tuning/TUNED.json is missing or is not the rule applied to the stage-A/B cells")
    return {a: t["tuned"] for a, t in tuned.items()}


def tuned_config(start=False):
    """Locked at the first confirmation run; every later run checks the copy."""
    if TUNED_LOCK.exists():
        t = paths.read_json(TUNED_LOCK)["tuned"]
        if paths.read_json(TN.TUNED)["tuned_config"] != t:
            raise SystemExit("TUNED.json differs from the copy locked at the first confirmation run")
        return t
    if not start:
        raise SystemExit("the confirmation stage has not started: run `python confirm.py encoders` first")
    t = tuned_from_cells()
    paths.write_json(TUNED_LOCK, {"tuned": t, "frozen_sha256": P.frozen_shas(),
                                  "written": time.strftime("%Y-%m-%dT%H:%M:%S")})
    return t


def missing_encoders():
    d = CL.design_of()
    return [f"{f}/s{s}" for f, s in CF.pairs() if CL.encoder_record(f, s, d) is None]


def train_statuses(tuned, stack, encoder_here=True, root=ROOT, design=None, folds=CF.FOLDS, seeds=CF.SEEDS):
    return {c: CL.cell_status(*c, root, design, require_actor=encoder_here, stack=stack, encoder_here=encoder_here)
            for c in CF.plan(tuned, folds, seeds)}


# ── commands ────────────────────────────────────────────────────────────────────────────────────────────────
def cmd_encoders(a):
    host_guard(start=True)
    tuned_config(start=True)
    home = CL.enc_home(CL.design_of())
    jobs = [{"kind": "encoder", "name": f"encoder {f}/s{s}", "fold": f, "seed": int(s), "device": a.device, "home": home}
            for f, s in CF.pairs()]
    return run_jobs(a, jobs, "encoders", ROOT)


def cmd_train(a):
    host_guard()
    tuned = tuned_config()
    miss = missing_encoders()
    if miss:
        raise SystemExit(f"{len(miss)} encoders missing (e.g. {miss[:3]}): run `python confirm.py encoders` first")
    with PL.single_writer(ROOT / "run.lock"):
        DEV.configure(a.device, TN.threads())
        DEV.preflight(a.device)
        TN.lock_stack(a.device, ROOT)
        design = CL.design_of()
        jobs = [{"kind": "train", "name": f"train {CL.name_of(*c)}", "arm": c[0], "config": c[1], "fold": c[2],
                 "seed": c[3], "device": a.device, "design": design, "stage": "confirmation"} for c in CF.plan(tuned)]
        return run_jobs(a, jobs, "train", ROOT)


def eval_jobs(tuned, a, root, design, n=None, folds=CF.FOLDS, seeds=CF.SEEDS):
    jobs = [{"kind": "eval", "name": f"heldout {CL.name_of(*c)}", "arm": c[0], "config": c[1], "fold": c[2],
             "seed": c[3], "device": a.device, "design": design, "n": n} for c in CF.plan(tuned, folds, seeds)]
    jobs += [{"kind": "reference", "name": f"references {f}/s{s}", "fold": f, "seed": s, "device": a.device,
              "design": design, "n": n} for f, s in CF.pairs(folds, seeds)]
    return jobs


def cmd_open(a):
    """The held-out runs are read here for the first time in this study, once, for every planned cell together."""
    if a.confirm_open != OPEN_WORD:
        raise SystemExit(f"This reads the held-out runs. It needs the study owner's decision: --confirm-open {OPEN_WORD}")
    host_guard()
    tuned = tuned_config()
    with PL.single_writer(ROOT / "run.lock"):
        DEV.configure(a.device, TN.threads())
        st = train_statuses(tuned, TN.locked_stack(ROOT))
        if set(st.values()) != {"complete"}:
            n = collections.Counter(v if v in ("complete", "missing") else "invalid" for v in st.values())
            raise SystemExit(f"refused: every training cell must be complete first ({dict(n)})")
        if not (ROOT / CF.OPENED).exists():
            paths.write_json(ROOT / CF.OPENED, {"opened": time.strftime("%Y-%m-%dT%H:%M:%S"), "cells": len(st),
                                                "tuned": tuned, "code": CF.code_sha(), "label": CF.LABEL})
        bad = run_jobs(a, eval_jobs(tuned, a, ROOT, CL.design_of()), "heldout", ROOT)
    return bad or cmd_summary(a)


def write_summary(root, tuned, n=None, encoder_here=True, design=None, folds=CF.FOLDS, seeds=CF.SEEDS,
                  decisive=CF.DECISIVE):
    s = CF.compute(root, tuned, folds, seeds, n, encoder_here, design, decisive)
    paths.write_json(Path(root) / SUMMARY.name, s)
    text = CF.markdown(s)
    (Path(root) / "CONFIRMATION.md").write_text(text, encoding="utf-8", newline="\n")
    return s, text


def cmd_summary(a):
    host_guard()
    tuned = tuned_config()
    _, text = write_summary(ROOT, tuned)
    print(text)
    return 0


def cmd_verify(a):
    bad = []
    if not a.results_only:
        host_guard()
    if not TUNED_LOCK.exists():
        raise SystemExit("VERIFY FAIL: the confirmation stage has not started (TUNED_LOCK.json missing)")
    tuned = paths.read_json(TUNED_LOCK)["tuned"]
    if tuned_from_cells() != tuned:
        bad.append("TUNED_LOCK.json is not the tuning rule applied to the stage-A/B cells")
    stack = None if a.results_only else TN.locked_stack(ROOT)
    st = train_statuses(tuned, stack, encoder_here=not a.results_only)
    print(f"training cells: {sum(v == 'complete' for v in st.values())} complete of {len(st)}")
    bad += [f"{CL.name_of(*c)}: {v}" for c, v in st.items() if v != "complete"]
    if (ROOT / CF.OPENED).exists():
        ev, ref, b = CF.load(ROOT, tuned, encoder_here=not a.results_only)
        print(f"held-out evaluations: {len(ev)} of {len(CF.plan(tuned))}; references: {len(ref)} of {len(CF.pairs())}")
        bad += b
        if not b:
            want = CF.compute(ROOT, tuned, encoder_here=not a.results_only)
            if not SUMMARY.exists() or not MC.close(paths.read_json(SUMMARY), want):
                bad.append("CONFIRMATION.json missing or differs from a recomputation")
            elif (ROOT / "CONFIRMATION.md").read_text(encoding="utf-8") != CF.markdown(want):
                bad.append("CONFIRMATION.md differs from CONFIRMATION.json")
    else:
        print("held-out runs: still sealed (HELDOUT_OPENED.json not written)")
    print("VERIFY " + ("PASS" if not bad else "FAIL"))
    for b in bad[:40]:
        print("  FAIL:", b)
    return 1 if bad else 0


def cmd_smoke(a):
    """Tiny training cells, a tiny opening and the decision code in a temporary folder; projected timing."""
    DEV.configure(a.device, TN.threads())
    out, fails = SMOKE / f"run_{a.device}", []
    shutil.rmtree(out, ignore_errors=True)
    enc, seeds, folds, n = str(SMOKE / "enc" / a.device), (0, 1), ("MF1", "MF3", "MF4"), 20
    t = time.time()
    for f in folds:
        for s in seeds:
            X.ensure(f, s, a.device, enc, max_updates=64)
    print(f"smoke encoders ready ({time.time() - t:.0f}s)")
    d = CL.design_of({"budget": 192, "hp_test": CL.TINY_HP, "select_bundles": 4, "score_bundles": 8, "enc_home": enc})
    tuned = {"strict_IPPO": "C00", "MAPPO_CF_silent": "C10", "IPPO_CF_strict": "C10"}
    for c in CF.plan(tuned, folds, seeds):
        CL.run_cell(*c, a.device, out, d, stage="smoke")
        st = CL.cell_status(*c, out, d, require_actor=True, stack=MC.run_stack(a.device))
        fails += [] if st == "complete" else [f"{c}: {st}"]
    print(f"smoke training cells: {len(CF.plan(tuned, folds, seeds))} ({time.time() - t:.0f}s)")
    try:
        CF.evaluate_cell(*CF.plan(tuned, folds, seeds)[0], a.device, out, d, n=n)
        fails.append("evaluation ran before the opening")
    except RuntimeError:
        pass
    paths.write_json(out / CF.OPENED, {"opened": "smoke"})
    times = collections.defaultdict(list)
    for c in CF.plan(tuned, folds, seeds):
        t = time.time()
        CF.evaluate_cell(*c, a.device, out, d, n=n)
        times[c[0]].append(time.time() - t)
        st = CF.eval_status(*c, out, d, n)
        fails += [] if st == "complete" else [f"eval {c}: {st}"]
    for f, s in CF.pairs(folds, seeds):
        t = time.time()
        CF.reference_cell(f, s, a.device, out, d, n=n)
        times["references"].append(time.time() - t)
        st = CF.reference_status(f, s, out, n)
        fails += [] if st == "complete" else [f"references {f}/s{s}: {st}"]
    s, text = write_summary(out, tuned, n, True, d, folds, seeds, folds)
    print("\n".join(text.splitlines()[:30]))
    print("  ... (tiny cells: the numbers mean nothing)")
    full = (CF.BUNDLES[CF.PRIMARY] + 3 * 240) / (4 * n)             # tiny n is used for every setting
    sel = 6 * 240 / (6 * 4 * n)                                        # best-fixed choice on 240 select bundles
    for k, v in times.items():
        per = sum(v) / len(v)
        print(f"  {k}: {per:.1f} s per tiny evaluation -> about {per * (full + (sel if k == 'references' else 0)) / 60:.1f}"
              f" min per production evaluation (one process)")
    print("SMOKE " + ("PASS" if not fails else "FAIL"))
    for f in fails:
        print("  FAIL:", f)
    return 1 if fails else 0


def cmd_selftest(a):
    import importlib
    import os
    from concurrent.futures import ProcessPoolExecutor
    names = [f"test_confirm:{n}" for n in dir(importlib.import_module("test_confirm")) if n.startswith("test_")]
    importlib.import_module("test_multifront").smoke_encoder()
    t, bad = time.time(), 0
    with ProcessPoolExecutor(max(1, min(a.workers if a.workers > 1 else 4, os.cpu_count() or 1))) as ex:
        for nm, err, s in ex.map(TN._test, names):
            print(f"{'PASS' if err is None else 'FAIL'}  {nm} ({s:.0f}s)", flush=True)
            if err:
                bad += 1
                print(err)
    print(f"SELFTEST {'PASS' if not bad else 'FAIL'}: {len(names) - bad}/{len(names)} ({time.time() - t:.0f}s)")
    return 1 if bad else 0


COMMANDS = {"selftest": cmd_selftest, "smoke": cmd_smoke, "encoders": cmd_encoders, "train": cmd_train,
            "open": cmd_open, "summary": cmd_summary, "verify": cmd_verify}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=list(COMMANDS))
    ap.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--status-every", type=float, default=60.0)
    ap.add_argument("--results-only", action="store_true")
    ap.add_argument("--confirm-open", default=None)
    a = ap.parse_args(argv)
    return COMMANDS[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
