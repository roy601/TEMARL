# -*- coding: utf-8 -*-
"""Command line of the unseen-scenario check (UNSEEN_PROTOCOL.md; descriptive only). Runs on the confirmation host.

  freeze  --approved-on YYYY-MM-DD    the study owner's decision; the run refuses without it
  run     --device cuda --workers 12  250 actor evaluations + 50 reference cells on S4/S5 bundles, then summary
  summary                             results/unseen/UNSEEN.json and UNSEEN.md
  verify                              every evaluation complete and the summary reproduces
"""
from __future__ import annotations

import argparse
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

import cf_unseen as U  # noqa: E402  first
import cf_core as CF  # noqa: E402
import confirm as CO  # noqa: E402
import mf_cell as MC  # noqa: E402
import pool as PL  # noqa: E402
import tune as TN  # noqa: E402
from eemarl import device as DEV  # noqa: E402

paths = CO.paths


def _job(j):
    DEV.configure(j.get("device", "cpu"), TN.threads())
    name, t0 = j["name"], time.time()
    try:
        if j["kind"] == "eval":
            c = (j["arm"], j["config"], j["fold"], j["seed"])
            with PL.single_writer(U.out_dir(c[0], c[2], c[3], U.ROOT, c[1]) / "writer.lock"):
                if U.eval_status(*c) == "complete":
                    return "skip", f"skip (complete) {name}"
                U.evaluate_cell(*c, j["device"])
        else:
            with PL.single_writer(U.out_dir("references", j["fold"], j["seed"], U.ROOT) / "writer.lock"):
                if U.reference_status(j["fold"], j["seed"]) == "complete":
                    return "skip", f"skip (complete) {name}"
                U.reference_cell(j["fold"], j["seed"], j["device"])
        return "done", f"done {name} ({time.time() - t0:.0f}s)"
    except Exception:
        return "failed", f"FAILED {name}\n{traceback.format_exc()}"


def run_jobs(a, jobs):
    import collections
    U.ROOT.mkdir(parents=True, exist_ok=True)
    (U.ROOT / "logs").mkdir(exist_ok=True)
    log, tally = U.ROOT / "logs" / f"unseen_{time.strftime('%Y%m%d_%H%M%S')}.log", collections.Counter()

    def report(kind, msg):
        line = f"{time.strftime('%H:%M:%S')} {msg}"
        print(line, flush=True)
        with open(log, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
        if kind != "status":
            tally[kind] += 1
    report("status", f"unseen: {len(jobs)} jobs, device {a.device}, workers {a.workers}")
    if a.workers <= 1:
        for j in jobs:
            report(*_job(j))
    else:
        PL.run_jobs(jobs, "unseen:_job", a.workers, report, names=[j["name"] for j in jobs],
                    status_every=a.status_every, extra_paths=[str(CHERE), str(TS)])
    report("status", f"unseen finished: {dict(tally)}")
    return 1 if tally["failed"] else 0


def tuned():
    CO.host_guard()
    t = CO.tuned_config()
    if not (CF.ROOT / CF.OPENED).exists():
        raise SystemExit("the confirmation stage has not been opened")
    return t


def cmd_freeze(a):
    if not a.approved_on:
        raise SystemExit("--approved-on YYYY-MM-DD is required (the study owner's decision)")
    U.ROOT.mkdir(parents=True, exist_ok=True)
    U.freeze(a.approved_on)
    print("UNSEEN_PROTOCOL.md frozen:", paths.read_json(U.FREEZE))
    return 0


def cmd_run(a):
    t = tuned()
    U.require_freeze()
    DEV.configure(a.device, TN.threads())
    jobs = [{"kind": "eval", "name": f"unseen {a_}/{c}/{f}/s{s}", "arm": a_, "config": c, "fold": f, "seed": s,
             "device": a.device} for a_, c, f, s in CF.plan(t)]
    jobs += [{"kind": "reference", "name": f"unseen references {f}/s{s}", "fold": f, "seed": s, "device": a.device}
             for f, s in CF.pairs()]
    with PL.single_writer(U.ROOT / "run.lock"):
        bad = run_jobs(a, jobs)
    return bad or cmd_summary(a)


def cmd_summary(a):
    U.write(tuned())
    print((U.ROOT / "UNSEEN.md").read_text(encoding="utf-8"))
    return 0


def cmd_verify(a):
    t = paths.read_json(CO.TUNED_LOCK)["tuned"]
    U.require_freeze()
    ev, ref, bad = U.load(t)
    print(f"unseen evaluations: {len(ev)} of {len(CF.plan(t))}; references: {len(ref)} of {len(CF.pairs())}")
    if not bad:
        want = U.compute(t)
        p = U.ROOT / "UNSEEN.json"
        if not p.exists() or not MC.close(paths.read_json(p), want):
            bad.append("UNSEEN.json missing or differs from a recomputation")
        elif (U.ROOT / "UNSEEN.md").read_text(encoding="utf-8") != U.markdown(want):
            bad.append("UNSEEN.md differs from UNSEEN.json")
    print("VERIFY " + ("PASS" if not bad else "FAIL"))
    for b in bad[:30]:
        print("  FAIL:", b)
    return 1 if bad else 0


COMMANDS = {"freeze": cmd_freeze, "run": cmd_run, "summary": cmd_summary, "verify": cmd_verify}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=list(COMMANDS))
    ap.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--status-every", type=float, default=60.0)
    ap.add_argument("--approved-on", default=None)
    a = ap.parse_args(argv)
    return COMMANDS[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
