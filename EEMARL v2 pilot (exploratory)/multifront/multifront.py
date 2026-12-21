# -*- coding: utf-8 -*-
"""Command line of the multi-front pilot. ORCHESTRATION ONLY: nothing here decides a number.

  selftest                      every check in test_multifront.py, in parallel processes
  preflight   --device cuda     device, data and criteria
  encoders    --device cuda     train the missing history encoders (5 folds x 10 seeds)
  smoke       --device cuda     tiny cells of every arm, interrupt/resume, sealed evaluation, in a temporary folder
  run         --device cuda --workers 12 [--seeds 0]     training cells; resumable
  learning                      did every cell learn? (no arm is compared)
  verify                        every training cell complete and valid
  open-heldout --device cuda --workers 12 --confirm-open SEALED-RUNS     the ONE held-out evaluation
  summary                       decision and tables from the held-out rows (criteria as locked at the first run)
"""
from __future__ import annotations

import argparse
import collections
import os
import shutil
import sys
import time
import traceback
from pathlib import Path

START = Path.cwd()
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import mf_common as C  # noqa: E402  first: sets sys.path, the stream count and the working folder
import mf_cell as CL  # noqa: E402
import mf_encoders as X  # noqa: E402
import mf_evaluate as EV  # noqa: E402
import mf_folds as MF  # noqa: E402
import pool as PL  # noqa: E402
from eemarl import device as DEV  # noqa: E402

paths = C.paths
CRITERIA = HERE / "CRITERIA.json"
SMOKE = paths.RESULTS / "multifront_smoke"
OPEN_WORD = "SEALED-RUNS"


def threads():
    return int(os.environ.get("PILOT_THREADS", "1"))


def heartbeat(root, name):
    return Path(root) / "heartbeat" / (name.replace("/", "_") + ".json")


def locked_stack(root):
    p = Path(root) / "RUN_STACK.json"
    return paths.read_json(p)["stack"] if p.exists() else None


def lock_stack(device, root):
    cur, old = CL.run_stack(device), locked_stack(root)
    if old is None:
        paths.write_json(Path(root) / "RUN_STACK.json", {"stack": cur, "written": time.strftime("%Y-%m-%dT%H:%M:%S")})
    elif old != cur:
        diff = sorted(k for k in set(old) | set(cur) if old.get(k) != cur.get(k))
        raise SystemExit(f"{root} was started on another device/software stack (differs in: {', '.join(diff)})")


def criteria_ready(root, allow_draft=False):
    """The criteria may be used in this folder: unchanged since the lock, or confirmed (checked before any write)."""
    crit, lock = paths.read_json(CRITERIA), Path(root) / "CRITERIA_LOCK.json"
    if lock.exists() and paths.read_json(lock)["criteria"] != crit:
        raise SystemExit("CRITERIA.json changed after the first run. Restore it.")
    if not lock.exists() and not str(crit["status"]).startswith("CONFIRMED") and not allow_draft:
        raise SystemExit("CRITERIA.json is a DRAFT. The study owner confirms it before the first cell is run.")


def lock_criteria(root):
    crit, lock = paths.read_json(CRITERIA), Path(root) / "CRITERIA_LOCK.json"
    if not lock.exists():
        paths.write_json(lock, {"criteria": crit, "sha256": paths.sha_lf(CRITERIA), "locked": time.strftime("%Y-%m-%dT%H:%M:%S")})


def _job(j):
    """One unit of work in a worker: ('encoder'|'train'|'heldout', arm, fold, seed, device, root, design)."""
    kind, arm, fold, seed, device, root, design = j
    DEV.configure(device, threads())
    name = f"encoder {fold}/s{seed}" if kind == "encoder" else f"{kind} {CL.name_of(arm, fold, seed)}"
    hbp = heartbeat(root, name.replace(" ", "_"))
    hb = lambda **kw: PL.try_write_heartbeat(hbp, cell=name, **kw)
    t0 = time.time()
    try:
        if kind == "encoder":
            home = design["enc_home"]
            with PL.single_writer(X.roots(home)[1] / "locks" / f"{fold}_s{seed}.lock"):
                rec, new = X.ensure(fold, seed, device, home)
            f1 = rec["validation"]["micro_f1"]
            return ("done" if new else "skip"), f"{name}: {'trained' if new else 'present'}, select micro-F1 {f1:.3f} ({time.time() - t0:.0f}s)"
        with PL.single_writer(CL.cell_dir(arm, fold, seed, root) / "resume" / "writer.lock"):
            if kind == "train":
                st = CL.cell_status(arm, fold, seed, root, design, require_actor=True, stack=locked_stack(root))
                if st == "complete":
                    return "skip", f"skip (complete) {name}"
                r = CL.run_cell(arm, fold, seed, device, root, design, heartbeat=hb)
                ok = EV.value(r["selected"], "E1") > EV.value(r["untrained"], "E1")
                return "done", f"done {name}: learned {ok}, best update {r['best_update']} ({r['wall_seconds']:.0f}s)" + \
                    ("" if st == "missing" else f" [re-run, was {st}]")
            if CL.heldout_status(arm, fold, seed, root, design) == "complete":
                return "skip", f"skip (complete) {name}"
            CL.evaluate_cell(arm, fold, seed, device, root, design, hb)
            return "done", f"done {name} ({time.time() - t0:.0f}s)"
    except Exception:
        hb(phase="FAILED", update=None)
        return "failed", f"FAILED {name}\n{traceback.format_exc()}"


def run_jobs(a, jobs, label):
    root = Path(a.root)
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
    names = [(f"encoder {j[2]}/s{j[3]}" if j[0] == "encoder" else f"{j[0]} {CL.name_of(*j[1:4])}") for j in jobs]
    if a.workers <= 1:
        for j in jobs:
            report(*_job(j))
    else:
        PL.run_jobs(jobs, "multifront:_job", a.workers, report, names=names,
                    heartbeat_of=lambda i: heartbeat(root, names[i].replace(" ", "_")), status_every=a.status_every,
                    extra_paths=[str(HERE)])
    C.code_identity()
    report("status", f"{label} finished: {dict(tally)}")
    return 1 if tally["failed"] else 0


def production(a):
    return Path(a.root).resolve() == CL.RESULTS.resolve()


def cells_of(a):
    return CL.plan(tuple(a.arms), tuple(a.folds), tuple(int(s) for s in a.seeds))


def statuses(a, design, fn, **kw):
    st = {CL.name_of(*c): fn(*c, a.root, design, **kw) for c in cells_of(a)}
    return st, collections.Counter(v.split(":")[0] for v in st.values())


def cmd_preflight(a, design):
    print("device:", DEV.preflight(a.device))
    for f in a.folds:
        p = {k: {z: len(v) for z, v in g.items()} for k, g in MF.parts(MF.fold_index(f)).items()}
        print(f"{f}: runs per target zone (1 DMZ, 2 LAN, 3 User) {p}")
    have = sum(X.record(f, int(s), design["enc_home"]) is not None for f in a.folds for s in a.seeds)
    print(f"encoders here: {have} of {len(a.folds) * len(a.seeds)}")
    crit = paths.read_json(CRITERIA)
    print(f"criteria: {crit['status'][:70]}")
    n = collections.Counter(design["budget"] * CL.T.ARMS[c[0]].budget_factor for c in cells_of(a))
    print("plan:", " + ".join(f"{v} cells of {k:,} joint ticks" for k, v in sorted(n.items())) + f"; code {C.code_identity()[:12]}")
    print("PREFLIGHT PASS")
    return 0


def cmd_encoders(a, design):
    jobs = [("encoder", None, f, int(s), a.device, a.root, design) for s in a.seeds for f in a.folds]
    return run_jobs(a, jobs, "encoders")


def cmd_run(a, design):
    criteria_ready(a.root, a.allow_draft and not production(a))
    with PL.single_writer(Path(a.root) / "run.lock"):
        DEV.configure(a.device, threads())
        DEV.preflight(a.device)
        lock_criteria(a.root)
        lock_stack(a.device, a.root)
        return run_jobs(a, [("train", *c, a.device, a.root, design) for c in cells_of(a)], "train")


def cmd_learning(a, design):
    """Engineering check only. Arm names are left out on purpose: nothing may be chosen from this output."""
    gain, secs, bad = [], [], []
    for c in cells_of(a):
        p = CL.cell_dir(*c, a.root) / "result.json"
        if not p.exists():
            bad.append("missing")
            continue
        r = paths.read_json(p)
        gain.append(EV.value(r["selected"], "E1") - EV.value(r["untrained"], "E1"))
        secs.append(r["wall_seconds"])
    if gain:
        g = sorted(gain)
        print(f"cells present {len(gain)}, missing {len(bad)}; learned (select E1 above untrained) {sum(x > 0 for x in g)}/{len(g)}; "
              f"gain min {g[0]:.2f} median {g[len(g) // 2]:.2f}; seconds per cell median {sorted(secs)[len(secs) // 2]:.0f}, max {max(secs):.0f}")
    ok = bool(gain) and not bad and all(x > 0 for x in gain)
    print("LEARNING " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def cmd_verify(a, design):
    st, n = statuses(a, design, CL.cell_status, require_actor=not a.results_only, stack=locked_stack(a.root), encoder_here=not a.results_only)
    bad = [f"{k}: {v}" for k, v in st.items() if v != "complete"]
    if production(a) and locked_stack(a.root) is None:
        bad.append("RUN_STACK.json missing")
    if production(a) and not (Path(a.root) / "CRITERIA_LOCK.json").exists():
        bad.append("CRITERIA_LOCK.json missing")
    if (Path(a.root) / CL.OPENED).exists():
        import analysis as AN
        h, m = statuses(a, design, CL.heldout_status)
        print("held-out:", dict(m))
        bad += [f"held-out {k}: {v}" for k, v in h.items() if v != "complete"]
        if not bad:
            why = AN.reproduces(a.root, design=design, arms=tuple(a.arms), folds=tuple(a.folds), seeds=tuple(int(s) for s in a.seeds))
            bad += [why] if why else []
    print("training cells:", dict(n))
    print("VERIFY " + ("PASS" if not bad else "FAIL"))
    for b in bad[:40]:
        print("  FAIL:", b)
    return 1 if bad else 0


def cmd_open(a, design):
    """The held-out runs are read here for the first time, once, for every planned cell together."""
    if a.confirm_open != OPEN_WORD:
        raise SystemExit(f"This opens the held-out runs. It needs the study owner's decision: --confirm-open {OPEN_WORD}")
    root = Path(a.root)
    if not (root / "CRITERIA_LOCK.json").exists():
        raise SystemExit("refused: no training run with locked criteria in this folder")
    criteria_ready(root)
    with PL.single_writer(root / "run.lock"):
        DEV.configure(a.device, threads())
        st, n = statuses(a, design, CL.cell_status, require_actor=True, stack=locked_stack(root))
        if set(st.values()) != {"complete"}:
            raise SystemExit(f"refused: every planned cell must be complete first ({dict(n)})")
        if not (root / CL.OPENED).exists():
            paths.write_json(root / CL.OPENED, {"opened": time.strftime("%Y-%m-%dT%H:%M:%S"), "cells": len(st), "code": C.code_identity()})
        bad = run_jobs(a, [("heldout", *c, a.device, a.root, design) for c in cells_of(a)], "heldout")
    return bad or cmd_summary(a, design)


def cmd_summary(a, design):
    import analysis as AN
    AN.write(a.root, design=design, arms=tuple(a.arms), folds=tuple(a.folds), seeds=tuple(int(s) for s in a.seeds))
    print((Path(a.root) / "SUMMARY.md").read_text(encoding="utf-8"))
    return 0


def _same(r1, r2):
    drop = ("train_seconds", "wall_seconds", "diagnostics_sha256", "diagnostics")
    return CL.close({k: v for k, v in r1.items() if k not in drop}, {k: v for k, v in r2.items() if k not in drop}, 0.0)


def cmd_smoke(a, design):
    """Tiny cells of every arm through the production code path, on this device, in a temporary folder."""
    DEV.configure(a.device, threads())
    out, fails = SMOKE / f"run_{a.device}", []
    shutil.rmtree(out, ignore_errors=True)
    d = CL.design_of({"budget": 192, "hp": CL.TINY_HP, "select_bundles": 4, "final_bundles": 10, "sensitivity_bundles": 10,
                      "enc_home": str(SMOKE / "enc" / a.device)})
    fold, seeds = "MF1", (0, 1)
    X_new = [X.ensure(fold, s, a.device, d["enc_home"], max_updates=64)[1] for s in seeds]
    print("smoke encoders ready", X_new)
    crit = dict(paths.read_json(CRITERIA))
    paths.write_json(out / "CRITERIA_LOCK.json", {"criteria": crit})
    for c in CL.plan(CL.ARM_NAMES, (fold,), seeds):
        CL.run_cell(*c, a.device, out, d)
        st = CL.cell_status(*c, out, d, require_actor=True, stack=CL.run_stack(a.device))
        print(f"  {CL.name_of(*c)}: {st}")
        fails += [] if st == "complete" else [f"{c}: {st}"]
    for arm in ("MAPPO_CF", "IPPO"):
        c = (arm, fold, 0)
        try:
            CL.run_cell(*c, a.device, out / "cut", d, stop_after_update=2)
            fails.append(f"{arm} did not stop")
        except CL.T.Interrupted:
            pass
        CL.run_cell(*c, a.device, out / "cut", d)
        r1, r2 = (paths.read_json(CL.cell_dir(*c, q) / "result.json") for q in (out, out / "cut"))
        same = _same(r1, r2)
        print(f"  resume {arm}: identical {same}")
        fails += [] if same else [f"resumed {arm} differs"]
    try:
        CL.evaluate_cell("IPPO", fold, 0, a.device, out, d)
        fails.append("the sealed evaluation ran without being opened")
    except RuntimeError as ex:
        print("  sealed evaluation refused:", "sealed" in str(ex))
    paths.write_json(out / CL.OPENED, {"note": "smoke folder"})
    for c in CL.plan(CL.ARM_NAMES, (fold,), seeds):
        CL.evaluate_cell(*c, a.device, out, d)
        st = CL.heldout_status(*c, out, d)
        fails += [] if st == "complete" else [f"held-out {c}: {st}"]
    import analysis as AN
    kw = dict(design=d, folds=(fold,), seeds=seeds)
    AN.write(out, **kw)
    why = AN.reproduces(out, **kw)
    fails += [why] if why else []
    print("  held-out stage and summary:", "ok" if not fails else "see below")
    print("SMOKE " + ("PASS" if not fails else "FAIL"))
    for f in fails:
        print("  FAIL:", f)
    return 1 if fails else 0


def _test(name):
    """One check in its own worker: (name, error text or None, seconds)."""
    import contextlib
    import io
    import torch
    torch.set_num_threads(1)
    t = time.time()
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            import test_multifront as TM
            getattr(TM, name)()
        return name, None, time.time() - t
    except BaseException:
        return name, traceback.format_exc(), time.time() - t


def cmd_selftest(a, design):
    from concurrent.futures import ProcessPoolExecutor
    import test_multifront as TM
    names = [n for n in dir(TM) if n.startswith("test_")]
    TM.smoke_encoder()                               # once, before the workers need it
    t, bad = time.time(), 0
    with ProcessPoolExecutor(max(1, min(a.workers if a.workers > 1 else 4, os.cpu_count() or 1))) as ex:
        for n, err, s in ex.map(_test, names):
            print(f"{'PASS' if err is None else 'FAIL'}  {n} ({s:.0f}s)", flush=True)
            if err:
                bad += 1
                print(err)
    print(f"SELFTEST {'PASS' if not bad else 'FAIL'}: {len(names) - bad}/{len(names)} ({time.time() - t:.0f}s)")
    return 1 if bad else 0


COMMANDS = {"selftest": cmd_selftest, "preflight": cmd_preflight, "encoders": cmd_encoders, "smoke": cmd_smoke, "run": cmd_run,
            "learning": cmd_learning, "verify": cmd_verify, "open-heldout": cmd_open, "summary": cmd_summary}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=list(COMMANDS))
    ap.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--status-every", type=float, default=60.0)
    ap.add_argument("--root", default=str(CL.RESULTS))
    ap.add_argument("--arms", nargs="+", default=list(CL.ARM_NAMES), choices=CL.ARM_NAMES)
    ap.add_argument("--folds", nargs="+", default=list(CL.FOLDS), choices=CL.FOLDS)
    ap.add_argument("--seeds", nargs="+", default=[str(s) for s in CL.SEEDS], choices=[str(s) for s in CL.SEEDS])
    ap.add_argument("--confirm-open", default="")
    ap.add_argument("--results-only", action="store_true", help="verify saved results without encoders and actors")
    ap.add_argument("--allow-draft", action="store_true", help="development folders only")
    ap.add_argument("--design", default="", help="development folders only: JSON changes to the design")
    a = ap.parse_args(argv)
    a.root = str((START / a.root).resolve())
    import json
    design = CL.design_of(json.loads(a.design) if a.design else None)
    if production(a) and (a.design or a.allow_draft):
        raise SystemExit("development options need their own --root")
    return COMMANDS[a.cmd](a, design)


if __name__ == "__main__":
    sys.exit(main())
