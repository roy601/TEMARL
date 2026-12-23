# -*- coding: utf-8 -*-
"""Command line of the CasinoLimit transfer (PROTOCOL_CL.md, CRITERIA_CL.json). ORCHESTRATION ONLY: the numbers come
from the frozen tuning-study and confirmation code through ct_core.

  selftest  --workers 4               every check in test_cltransfer.py
  smoke     --device cuda             tiny encoders and cells, a tiny opening in a temporary folder, the decision code
                                      and the projected timing
  freeze    --approved-on YYYY-MM-DD  the study owner's decision: pins CRITERIA_CL.json, PROTOCOL_CL.md and the code
  encoders  --device cuda --workers 4 50 encoders (CL1-CL5 x seeds 10-19), multifront's recipe
  train     --device cuda --workers 4 150 training cells (3 arms at their CAM-LDS-tuned configs). Reads training and
                                      select runs only.
  status                              how many encoders, cells and evaluations are complete
  open      --device cuda --workers 4 --confirm-open OPEN-CASINOLIMIT
                                      ONCE, after every training cell is complete: writes HELDOUT_OPENED.json,
                                      evaluates every cell and the references on the held-out runs, then summary
  summary                             the decision -> results/CASINOLIMIT.json and .md
  verify    [--results-only]          every cell, evaluation and the summary are complete and consistent

One computer: results/CL_HOST.json refuses a second one (encoders and RUN_STACK.json are local).
"""
from __future__ import annotations

import ct_core as K  # first: the CasinoLimit wiring (ct_setup)

import argparse  # noqa: E402
import collections  # noqa: E402
import platform  # noqa: E402
import shutil  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
import traceback  # noqa: E402
from pathlib import Path  # noqa: E402

CS, CF, TC, TT, MC, X, PL, DEV, paths = K.CS, K.CF, K.TC, K.TT, K.MC, K.X, K.CS.PL, K.CS.DEV, K.paths
HERE, ROOT = K.HERE, K.ROOT
OPEN_WORD = "OPEN-CASINOLIMIT"
FREEZE = HERE / "FREEZE.json"
SUMMARY = ROOT / "CASINOLIMIT.json"
SMOKE = paths.RESULTS / "casinolimit_transfer_smoke"


def threads():
    import os
    return int(os.environ.get("PILOT_THREADS", "1"))


def heartbeat(root, name):
    return Path(root) / "heartbeat" / (name.replace("/", "_").replace(" ", "_") + ".json")


def locked_stack(root):
    p = Path(root) / "RUN_STACK.json"
    return paths.read_json(p)["stack"] if p.exists() else None


def lock_stack(device, root):
    cur, old = MC.run_stack(device), locked_stack(root)
    if old is None:
        paths.write_json(Path(root) / "RUN_STACK.json", {"stack": cur, "written": time.strftime("%Y-%m-%dT%H:%M:%S")})
    elif old != cur:
        diff = sorted(k for k in set(old) | set(cur) if old.get(k) != cur.get(k))
        raise SystemExit(f"{root} was started on another device/software stack (differs in: {', '.join(diff)})")


# ── freeze ──────────────────────────────────────────────────────────────────────────────────────────────────
def frozen_state():
    return {"criteria_sha256": CS.sha_lf(K.CRITERIA_PATH), "protocol_sha256": CS.sha_lf(HERE / "PROTOCOL_CL.md"),
            "code": K.code_sha(), "version": CS.VERSION}


def require_freeze():
    if not FREEZE.exists():
        raise SystemExit("CRITERIA_CL.json is a DRAFT: the study owner freezes it first "
                         "(python cltransfer.py freeze --approved-on YYYY-MM-DD)")
    f = paths.read_json(FREEZE)
    now = frozen_state()
    bad = [k for k in now if f.get(k) != now[k]]
    if bad:
        raise SystemExit(f"FREEZE.json does not match the files on disk ({', '.join(bad)}): restore the frozen files")
    return f


def cmd_freeze(a):
    if not a.approved_on:
        raise SystemExit("--approved-on YYYY-MM-DD is needed (the study owner's decision)")
    time.strptime(a.approved_on, "%Y-%m-%d")
    K.tuned_from_file()
    if FREEZE.exists():
        f = paths.read_json(FREEZE)
        if {k: f.get(k) for k in frozen_state()} == frozen_state():
            print(f"already frozen on {f['approved_on']}; nothing changed")
            return 0
        raise SystemExit("FREEZE.json exists and pins other files: a frozen study is never re-frozen")
    paths.write_json(FREEZE, {**frozen_state(), "approved_on": a.approved_on, "host": platform.node(),
                              "written": time.strftime("%Y-%m-%dT%H:%M:%S"),
                              "note": "CRITERIA_CL.json and PROTOCOL_CL.md are frozen from here on"})
    print(f"FROZEN on {a.approved_on}: criteria {frozen_state()['criteria_sha256'][:12]}, code {K.code_sha()[:12]}")
    return 0


# ── smoke sandbox ───────────────────────────────────────────────────────────────────────────────────────────
def sandbox(on=True):
    """SMOKE AND TESTS ONLY. on: the 'held-out' bundles of a tiny opening are the fold's SELECT bundles, so a smoke
    never plays a held-out run before the real opening; off: restored. Production commands refuse to run sandboxed."""
    B = K.CS.ct_bundles
    cur = B.fixed_bundles
    if on and not getattr(cur, "sandboxed", False):
        def fb(split, fold_id, cell_seed, n, cfg, starts="aligned"):
            return cur("select" if split == "eval" else split, fold_id, cell_seed, n, cfg, starts)
        fb.sandboxed, fb.real = True, cur
        B.fixed_bundles = fb
    elif not on and getattr(cur, "sandboxed", False):
        B.fixed_bundles = cur.real


def sandboxed():
    return bool(getattr(K.CS.ct_bundles.fixed_bundles, "sandboxed", False))


def refuse_sandbox():
    if sandboxed():
        raise SystemExit("this process is in the smoke sandbox; production commands run in their own process")


# ── jobs ────────────────────────────────────────────────────────────────────────────────────────────────────
def _job(j):
    """One unit of work in a worker process: encoder | train | eval | reference."""
    if j.get("sandbox"):
        sandbox(True)
    elif sandboxed():
        return "failed", f"FAILED {j['name']}: a production job in a sandboxed process"
    DEV.configure(j.get("device", "cpu"), threads())
    name, t0 = j["name"], time.time()
    hb = lambda **kw: PL.try_write_heartbeat(heartbeat(j["root"], name), cell=name, **kw)
    for attempt in range(1, RETRIES + 1):
        try:
            kind, msg = _work(j, name, t0, hb)
            return kind, msg + (f" [after {attempt - 1} retries: Windows file lock]" if attempt > 1 else "")
        except PermissionError:
            if attempt == RETRIES:
                hb(phase="FAILED", update=None)
                return "failed", f"FAILED {name} ({RETRIES} attempts)\n{traceback.format_exc()}"
            time.sleep(5.0 * attempt)
        except Exception:
            hb(phase="FAILED", update=None)
            return "failed", f"FAILED {name}\n{traceback.format_exc()}"


RETRIES = 4          # a transient Windows lock (antivirus, indexer) on a file being replaced: the unit is run again


def retry_locks(fn):
    """fn() again after a transient Windows file lock (PermissionError), as `_job` does; the last one is raised."""
    for attempt in range(1, RETRIES + 1):
        try:
            return fn()
        except PermissionError:
            if attempt == RETRIES:
                raise
            time.sleep(5.0 * attempt)


def _work(j, name, t0, hb):
    """The unit itself. Every unit is idempotent: a finished one is skipped, an interrupted training cell resumes or
    restarts (both give the same result: test_tiny_cell_resume_and_status)."""
    if j["kind"] == "encoder":
        with PL.single_writer(X.roots(j["home"])[1] / "locks" / f"{j['fold']}_s{j['seed']}.lock"):
            rec, new = X.ensure(j["fold"], j["seed"], j["device"], j["home"])
        if j.get("full", True) and not TC.full_encoder(rec):
            return "failed", f"FAILED {name}: not trained with the full update cap"
        return ("done" if new else "skip"), (f"{name}: {'trained' if new else 'present'}, select micro-F1 "
                                             f"{rec['validation']['micro_f1']:.3f}, best update {rec['best_update']} "
                                             f"({time.time() - t0:.0f}s)")
    if j["kind"] == "train":
        c = (j["arm"], j["config"], j["fold"], j["seed"])
        with PL.single_writer(TC.cell_dir(*c, j["root"]) / "resume" / "writer.lock"):
            st = K.train_status(*c, j["root"], j["design"], require_actor=True, stack=locked_stack(j["root"]))
            if st == "complete":
                return "skip", f"skip (complete) {name}"
            r = K.train_cell(*c, j["device"], j["root"], j["design"], hb)
        v = lambda m: CF.metric(r["score"], m)
        return "done", (f"done {name}: select-score E1 {v('E1'):.2f}, depth {v('depth'):.2f}, cost/engaged "
                        f"{r['cost_per_engaged']:.3f}, best update {r['best_update']} ({r['wall_seconds']:.0f}s)"
                        + ("" if st == "missing" else f" [re-run, was {st}]"))
    if j["kind"] == "eval":
        c = (j["arm"], j["config"], j["fold"], j["seed"])
        with PL.single_writer(CF.eval_dir(c[0], c[2], c[3], j["root"], c[1]) / "writer.lock"):
            if K.eval_status(*c, j["root"], j["design"], j["n"]) == "complete":
                return "skip", f"skip (complete) {name}"
            e = K.evaluate_cell(*c, j["device"], j["root"], j["design"], hb, j["n"])
        p = e["final"][K.PRIMARY]
        return "done", f"done {name}: primary E1 {CF.metric(p, 'E1'):.2f} ({time.time() - t0:.0f}s)"
    with PL.single_writer(CF.eval_dir("references", j["fold"], j["seed"], j["root"]) / "writer.lock"):
        if K.reference_status(j["fold"], j["seed"], j["root"], j["n"]) == "complete":
            return "skip", f"skip (complete) {name}"
        e = K.reference_cell(j["fold"], j["seed"], j["device"], j["root"], j["design"], hb, j["n"])
    return "done", f"done {name}: best fixed {e['best_fixed']} ({time.time() - t0:.0f}s)"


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
        PL.run_jobs(jobs, "cltransfer:_job", a.workers, report, names=names,
                    heartbeat_of=lambda i: heartbeat(root, names[i]), status_every=a.status_every,
                    extra_paths=[str(HERE)])
    K.code_sha()                                     # the code did not change while the jobs ran
    report("status", f"{label} finished: {dict(tally)}")
    return 1 if tally["failed"] else 0


# ── guards ──────────────────────────────────────────────────────────────────────────────────────────────────
def host_guard(start=False):
    p, me = ROOT / "CL_HOST.json", platform.node()
    if p.exists():
        host = paths.read_json(p)["host"]
        if host != me:
            raise SystemExit(f"the CasinoLimit transfer was started on {host}: run its steps there (this is {me})")
    elif start:
        paths.write_json(p, {"host": me, "written": time.strftime("%Y-%m-%dT%H:%M:%S")})
    else:
        raise SystemExit("the CasinoLimit transfer has not started on this computer: run `python cltransfer.py encoders`")


def missing_encoders(design=None):
    d = K.design_of(design)
    return [f"{f}/s{s}" for f, s in K.pairs() if TC.encoder_record(f, s, d) is None]


def train_statuses(stack, encoder_here=True, root=ROOT, design=None, folds=K.FOLDS, seeds=K.SEEDS):
    return {c: K.train_status(*c, root, design, require_actor=encoder_here, stack=stack, encoder_here=encoder_here)
            for c in K.plan(folds, seeds)}


# ── commands ────────────────────────────────────────────────────────────────────────────────────────────────
def cmd_encoders(a):
    refuse_sandbox()
    require_freeze()
    K.tuned_from_file()
    host_guard(start=True)
    home = TC.enc_home(K.design_of())
    jobs = [{"kind": "encoder", "name": f"encoder {f}/s{s}", "fold": f, "seed": int(s), "device": a.device, "home": home}
            for f, s in K.pairs()]
    return run_jobs(a, jobs, "encoders", ROOT)


def cmd_train(a):
    refuse_sandbox()
    require_freeze()
    K.tuned_from_file()
    host_guard()
    miss = missing_encoders()
    if miss:
        raise SystemExit(f"{len(miss)} encoders missing (e.g. {miss[:3]}): run `python cltransfer.py encoders` first")
    with PL.single_writer(ROOT / "run.lock"):
        DEV.configure(a.device, threads())
        DEV.preflight(a.device)
        lock_stack(a.device, ROOT)
        design = K.design_of()
        jobs = [{"kind": "train", "name": f"train {TC.name_of(*c)}", "arm": c[0], "config": c[1], "fold": c[2],
                 "seed": c[3], "device": a.device, "design": design} for c in K.plan()]
        return run_jobs(a, jobs, "train", ROOT)


def eval_jobs(a, root, design, n=None, folds=K.FOLDS, seeds=K.SEEDS):
    jobs = [{"kind": "eval", "name": f"heldout {TC.name_of(*c)}", "arm": c[0], "config": c[1], "fold": c[2],
             "seed": c[3], "device": a.device, "design": design, "n": n} for c in K.plan(folds, seeds)]
    jobs += [{"kind": "reference", "name": f"references {f}/s{s}", "fold": f, "seed": s, "device": a.device,
              "design": design, "n": n} for f, s in K.pairs(folds, seeds)]
    return jobs


def cmd_open(a):
    """The held-out CasinoLimit runs are read here for the first time in this study, once, for every cell together."""
    if a.confirm_open != OPEN_WORD:
        raise SystemExit(f"This reads the held-out runs. It needs the study owner's decision: --confirm-open {OPEN_WORD}")
    refuse_sandbox()
    require_freeze()
    K.tuned_from_file()
    host_guard()
    with PL.single_writer(ROOT / "run.lock"):
        DEV.configure(a.device, threads())
        st = train_statuses(locked_stack(ROOT))
        if set(st.values()) != {"complete"}:
            n = collections.Counter(v if v in ("complete", "missing") else "invalid" for v in st.values())
            raise SystemExit(f"refused: every training cell must be complete first ({dict(n)})")
        if not (ROOT / K.OPENED).exists():
            paths.write_json(ROOT / K.OPENED, {"opened": time.strftime("%Y-%m-%dT%H:%M:%S"), "cells": len(st),
                                               "tuned": K.TUNED, "code": K.code_sha(), "label": K.LABEL})
        bad = run_jobs(a, eval_jobs(a, ROOT, K.design_of()), "heldout", ROOT)
    return bad or cmd_summary(a)


def write_summary(root, n=None, encoder_here=True, design=None, folds=K.FOLDS, seeds=K.SEEDS, decisive=K.DECISIVE):
    s = K.compute(root, folds, seeds, n, encoder_here, design, decisive)
    paths.write_json(Path(root) / SUMMARY.name, s)
    text = K.markdown(s)
    (Path(root) / "CASINOLIMIT.md").write_text(text, encoding="utf-8", newline="\n")
    return s, text


def cmd_summary(a):
    refuse_sandbox()
    host_guard()
    _, text = write_summary(ROOT)
    print(text)
    return 0


def cmd_status(a):
    print("frozen:", "yes (" + paths.read_json(FREEZE)["approved_on"] + ")" if FREEZE.exists() else "NO (draft)")
    print(f"encoders: {len(K.pairs()) - len(missing_encoders())} of {len(K.pairs())} on this computer")
    st = train_statuses(locked_stack(ROOT))
    print("training cells:", dict(collections.Counter(v if v in ("complete", "missing") else "invalid"
                                                      for v in st.values())), "of", len(st))
    print("held-out:", "OPENED" if (ROOT / K.OPENED).exists() else "sealed")
    return 0


def cmd_verify(a):
    refuse_sandbox()
    bad = []
    if not a.results_only:
        host_guard()
    try:
        require_freeze()
        K.tuned_from_file()
    except (SystemExit, RuntimeError) as ex:
        bad.append(str(ex))
    stack = None if a.results_only else locked_stack(ROOT)
    st = train_statuses(stack, encoder_here=not a.results_only)
    print(f"training cells: {sum(v == 'complete' for v in st.values())} complete of {len(st)}")
    bad += [f"{TC.name_of(*c)}: {v}" for c, v in st.items() if v != "complete"]
    if (ROOT / K.OPENED).exists():
        ev, ref, b = K.load(ROOT, encoder_here=not a.results_only)
        print(f"held-out evaluations: {len(ev)} of {len(K.plan())}; references: {len(ref)} of {len(K.pairs())}")
        bad += b
        if not b:
            want = K.compute(ROOT, encoder_here=not a.results_only)
            if not SUMMARY.exists() or not MC.close(paths.read_json(SUMMARY), want):
                bad.append("CASINOLIMIT.json missing or differs from a recomputation")
            elif (ROOT / "CASINOLIMIT.md").read_text(encoding="utf-8") != K.markdown(want):
                bad.append("CASINOLIMIT.md differs from CASINOLIMIT.json")
    else:
        print("held-out runs: still sealed (HELDOUT_OPENED.json not written)")
    print("VERIFY " + ("PASS" if not bad else "FAIL"))
    for b in bad[:40]:
        print("  FAIL:", b)
    return 1 if bad else 0


def timing(device, enc, fold="CL1", seed=10, updates=2):
    """Production-size updates (the tuned configuration's rollouts) and one check (120 select bundles) of each arm,
    projected to a full cell: every update of the budget, the configuration's checks and the score (240 bundles, about
    two checks). The own-window cache starts cold here, so the projection is on the slow side."""
    cfg, _ = cells_config()
    model, rec = X.load(fold, seed, device, enc)
    out = {}
    for arm in K.TT.ARM_NAMES:
        c = K.TUNED[arm]
        prod = TT.hp_of(c)
        hp = dict(prod, n_evals=1)
        r = TT.train(TT.ARMS[arm], model, cfg, fold, seed, c, budget=updates * hp["n_envs"] * hp["rollout_len"],
                     device=device, hp=hp, encoder_sha256=rec["checkpoint_sha256"])
        d = r["diagnostics"]
        work = sum(x["seconds_rollout"] + x["seconds_update"] for x in d)
        per, check = work / len(d), max(r["seconds"] - work, 0.0) / 2
        out[arm] = {"config": c, "seconds_per_update": per, "seconds_per_check": check,
                    "projected_cell_seconds": per * TT.n_updates_of(TT.BUDGET, prod) + check * (prod["n_evals"] + 2)}
        print(f"  timing {arm} {c}: {per:.2f} s per update, {check:.1f} s per check -> about "
              f"{out[arm]['projected_cell_seconds'] / 60:.1f} min per cell (one process)")
    return out


def cells_config():
    return K.CS.cells.config()


def pool_check(device, out, d, plan, folds, seeds, n):
    """The same tiny cells, evaluations and references again, through the worker pool (2 spawned processes) exactly
    as `train` and `open` run them; every actor, score and row must equal the in-process ones."""
    pa, root, fails = argparse.Namespace(device=device, workers=2, status_every=60.0), out / "pool", []
    jobs = [{"kind": "train", "name": f"train {TC.name_of(*c)}", "arm": c[0], "config": c[1], "fold": c[2],
             "seed": c[3], "device": device, "design": d, "sandbox": True} for c in plan]
    if run_jobs(pa, jobs, "smoke_train", root):
        return ["worker pool: a training job failed"]
    paths.write_json(root / K.OPENED, {"opened": "smoke sandbox: select runs"})
    jobs = [dict(j, sandbox=True) for j in eval_jobs(pa, root, d, n, folds, seeds)]
    if run_jobs(pa, jobs, "smoke_sandbox_opening", root):
        return ["worker pool: an evaluation job failed"]
    for c in plan:
        x, y = (paths.read_json(TC.cell_dir(*c, r) / "result.json") for r in (out, root))
        if x["actor_pt_sha256"] != y["actor_pt_sha256"] or x["curve"] != y["curve"] or not MC.close(x["score"], y["score"]):
            fails.append(f"worker pool: training cell {TC.name_of(*c)} differs from the in-process one")
        e = [paths.read_json(CF.eval_dir(c[0], c[2], c[3], r, c[1]) / "eval.json")["rows_sha256"] for r in (out, root)]
        if e[0] != e[1]:
            fails.append(f"worker pool: held-out rows of {TC.name_of(*c)} differ from the in-process ones")
    for f, s in K.pairs(folds, seeds):
        e = [paths.read_json(CF.eval_dir("references", f, s, r) / "eval.json") for r in (out, root)]
        if e[0]["rows_sha256"] != e[1]["rows_sha256"] or e[0]["best_fixed"] != e[1]["best_fixed"]:
            fails.append(f"worker pool: references {f}/s{s} differ from the in-process ones")
    print(f"worker pool: {len(plan)} cells, {len(plan)} evaluations and {len(K.pairs(folds, seeds))} references "
          + ("identical to the in-process ones" if not fails else "DIFFER"))
    return fails


def cmd_smoke(a):
    """Tiny encoders and cells, a tiny opening and the decision code in a temporary folder; projected timing. The
    tiny opening runs in the sandbox: its 'held-out' bundles are the select bundles, so no held-out run is played."""
    sandbox(True)
    DEV.configure(a.device, threads())
    out, fails = SMOKE / f"run_{a.device}", []
    shutil.rmtree(out, ignore_errors=True)
    enc, seeds, folds, n = str(SMOKE / "enc" / a.device), (10, 11), ("CL1", "CL2"), 8
    t = time.time()
    for f in folds:
        for s in seeds:
            X.ensure(f, s, a.device, enc, max_updates=64)
    print(f"smoke encoders ready ({time.time() - t:.0f}s)")
    d = {"budget": 192, "hp_test": TC.TINY_HP, "select_bundles": 4, "score_bundles": 8, "enc_home": enc}
    plan = K.plan(folds, seeds)
    for c in plan:
        t = time.time()
        r = retry_locks(lambda: K.train_cell(*c, a.device, out, d))
        st = K.train_status(*c, out, d, require_actor=True, stack=MC.run_stack(a.device))
        fails += [] if st == "complete" else [f"{c}: {st}"]
        print(f"  tiny cell {TC.name_of(*c)}: {time.time() - t:.0f}s, {r['ticks']} ticks")
    try:
        K.evaluate_cell(*plan[0], a.device, out, d, n=n)
        fails.append("evaluation ran before the opening")
    except RuntimeError:
        pass
    paths.write_json(out / K.OPENED, {"opened": "smoke sandbox: select runs"})
    times = collections.defaultdict(list)
    for c in plan:
        t = time.time()
        retry_locks(lambda: K.evaluate_cell(*c, a.device, out, d, n=n))
        times[c[0]].append(time.time() - t)
        st = K.eval_status(*c, out, d, n)
        fails += [] if st == "complete" else [f"eval {c}: {st}"]
    for f, s in K.pairs(folds, seeds):
        t = time.time()
        retry_locks(lambda: K.reference_cell(f, s, a.device, out, d, n=n))
        times["references"].append(time.time() - t)
        st = K.reference_status(f, s, out, n)
        fails += [] if st == "complete" else [f"references {f}/s{s}: {st}"]
    s, text = write_summary(out, n, True, d, folds, seeds, folds)
    print("\n".join(text.splitlines()[:24]))
    print("  ... (sandbox: the tiny opening played SELECT runs, no held-out run; tiny cells: the numbers mean nothing)")
    full = (K.BUNDLES[K.PRIMARY] + 3 * 240) / (4 * n)
    for k, v in times.items():
        per = sum(v) / len(v)
        print(f"  {k}: {per:.1f} s per tiny evaluation -> about {per * full / 60:.1f} min per production evaluation "
              "(one process; references also choose the best fixed class on 240 select bundles)")
    fails += pool_check(a.device, out, d, plan, folds, seeds, n)
    print("timing of production-size updates:")
    timing(a.device, enc)
    print("SMOKE " + ("PASS" if not fails else "FAIL"))
    for f in fails:
        print("  FAIL:", f)
    return 1 if fails else 0


def _test(spec):
    """One check in its own worker: (module:name, error text or None, seconds)."""
    import contextlib
    import importlib
    import io
    import torch
    torch.set_num_threads(1)
    t = time.time()
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            mod, name = spec.split(":")
            getattr(importlib.import_module(mod), name)()
        return spec, None, time.time() - t
    except BaseException:
        return spec, traceback.format_exc(), time.time() - t


def cmd_selftest(a):
    import importlib
    import os
    from concurrent.futures import ProcessPoolExecutor
    names = [f"test_cltransfer:{n}" for n in dir(importlib.import_module("test_cltransfer")) if n.startswith("test_")]
    importlib.import_module("test_cltransfer").smoke_encoders()
    t, bad = time.time(), 0
    with ProcessPoolExecutor(max(1, min(a.workers if a.workers > 1 else 4, os.cpu_count() or 1))) as ex:
        for nm, err, s in ex.map(_test, names):
            print(f"{'PASS' if err is None else 'FAIL'}  {nm} ({s:.0f}s)", flush=True)
            if err:
                bad += 1
                print(err)
    print(f"SELFTEST {'PASS' if not bad else 'FAIL'}: {len(names) - bad}/{len(names)} ({time.time() - t:.0f}s)")
    return 1 if bad else 0


COMMANDS = {"selftest": cmd_selftest, "smoke": cmd_smoke, "freeze": cmd_freeze, "encoders": cmd_encoders,
            "train": cmd_train, "status": cmd_status, "open": cmd_open, "summary": cmd_summary, "verify": cmd_verify}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=list(COMMANDS))
    ap.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--status-every", type=float, default=60.0)
    ap.add_argument("--results-only", action="store_true")
    ap.add_argument("--confirm-open", default=None)
    ap.add_argument("--approved-on", default=None)
    a = ap.parse_args(argv)
    return COMMANDS[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
