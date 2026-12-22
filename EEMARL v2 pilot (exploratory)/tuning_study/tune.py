# -*- coding: utf-8 -*-
"""Command line of the tuning study (PROTOCOL.md 1.0, frozen 2026-12-23). ORCHESTRATION ONLY: nothing here decides
a number. No command reads a fold's evaluation (held-out) runs: stages A and B use training and select runs only.

  selftest  --workers 6                 every check in test_tuning.py (engineering checks 1-9), in parallel processes
  smoke     --device cuda               tiny cells of the three arms, interrupt/resume, the ranking rule, and the
                                        timing of production-size updates (check 10); temporary folder
  encoders  --device cuda --workers 4   the 10 history encoders (MF1, MF4 x seeds 300-304), multifront's recipe
  stage-a   --device cuda --workers 4   144 cells: 3 arms x 12 configs x MF1/MF4 x seeds 300, 301
  stage-b   --device cuda --workers 4   72 cells: per arm its 3 best configs + C00 x MF1/MF4 x seeds 302-304
  summary                               the tuned configuration of each arm -> results/tuning/TUNED.json and .md
  verify    [--results-only]            every cell complete and valid, the ranking files follow the rule

One computer: results/tuning/TUNING_HOST.json refuses a second one (the encoders and RUN_STACK.json are local).
The confirmation stage (held-out evaluation runs) is NOT here: it needs a separate instruction.
"""
from __future__ import annotations

import argparse
import collections
import os
import platform
import shutil
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import ts_common as P  # noqa: E402  first: sys.path, stream count, working folder
import mf_cell as MC  # noqa: E402
import mf_encoders as X  # noqa: E402
import pool as PL  # noqa: E402
import ts_cell as CL  # noqa: E402
import ts_train as TT  # noqa: E402
import ts_tune as TU  # noqa: E402
from eemarl import device as DEV  # noqa: E402

paths = P.paths
SMOKE = paths.RESULTS / "tuning_smoke"
LOCK = CL.ROOT / "PROTOCOL_LOCK.json"
RANKING_A = CL.ROOT / "STAGE_A_RANKING.json"
TUNED = CL.ROOT / "TUNED.json"


def threads():
    return int(os.environ.get("PILOT_THREADS", "1"))


def heartbeat(root, name):
    return Path(root) / "heartbeat" / (name.replace("/", "_").replace(" ", "_") + ".json")


def _job(j):
    """One unit of work in a worker process. j: dict with 'kind' in encoder | train."""
    DEV.configure(j.get("device", "cpu"), threads())
    name, t0 = j["name"], time.time()
    hb = lambda **kw: PL.try_write_heartbeat(heartbeat(j["root"], name), cell=name, **kw)
    try:
        if j["kind"] == "encoder":
            with PL.single_writer(X.roots(j["home"])[1] / "locks" / f"{j['fold']}_s{j['seed']}.lock"):
                rec, new = X.ensure(j["fold"], j["seed"], j["device"], j["home"])
            if not CL.full_encoder(rec):
                return "failed", f"FAILED {name}: not trained with the full update cap"
            return ("done" if new else "skip"), (f"{name}: {'trained' if new else 'present'}, select micro-F1 "
                                                 f"{rec['validation']['micro_f1']:.3f} ({time.time() - t0:.0f}s)")
        arm, config, fold, seed, root, design = j["arm"], j["config"], j["fold"], j["seed"], j["root"], j["design"]
        with PL.single_writer(CL.cell_dir(arm, config, fold, seed, root) / "resume" / "writer.lock"):
            st = CL.cell_status(arm, config, fold, seed, root, design, require_actor=True, stack=locked_stack(root))
            if st == "complete":
                return "skip", f"skip (complete) {name}"
            r = CL.run_cell(arm, config, fold, seed, j["device"], root, design, heartbeat=hb, stage=j.get("stage"))
            s = TU.cell_score(r)
            return "done", (f"done {name}: E1 {s['E1']:.2f}, P1 {s['P1']:.3f}, depth {s['depth']:.2f}, best update "
                            f"{r['best_update']} ({r['wall_seconds']:.0f}s)" + ("" if st == "missing" else f" [re-run, was {st}]"))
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
        PL.run_jobs(jobs, "tune:_job", a.workers, report, names=names,
                    heartbeat_of=lambda i: heartbeat(root, names[i]), status_every=a.status_every, extra_paths=[str(HERE)])
    P.code_identity()
    report("status", f"{label} finished: {dict(tally)}")
    return 1 if tally["failed"] else 0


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


def host_guard(start=False):
    """Encoders, cells and summaries of the study come from one computer: refuse to mix two."""
    p, me = CL.ROOT / "TUNING_HOST.json", platform.node()
    if p.exists():
        host = paths.read_json(p)["host"]
        if host != me:
            raise SystemExit(f"the tuning study was started on {host}: run its steps there (this computer is {me})")
    elif start:
        paths.write_json(p, {"host": me, "written": time.strftime("%Y-%m-%dT%H:%M:%S")})
    else:
        raise SystemExit("the tuning study has not started on this computer: run `python tune.py encoders` first")


def protocol_lock(start=False):
    """PROTOCOL.md (status): the first stage-A run locks the sha256 of the frozen files; every later run checks it."""
    now = P.frozen_shas()
    if LOCK.exists():
        old = paths.read_json(LOCK)["sha256"]
        if old != now:
            raise SystemExit(f"the frozen files differ from the copy locked at the first stage-A run ({LOCK})")
    elif start:
        paths.write_json(LOCK, {"sha256": now, "written": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                "note": "locked by the first stage-A run; PROTOCOL.md 1.0 frozen in commit 46ed0611c"})
    else:
        raise SystemExit("stage A has not started: run `python tune.py stage-a` first")


def train_jobs(cells, a, stage):
    design = CL.design_of()
    return [{"kind": "train", "name": f"train {CL.name_of(*c)}", "arm": c[0], "config": c[1], "fold": c[2],
             "seed": c[3], "device": a.device, "design": design, "stage": stage} for c in cells]


def encoder_pairs():
    return [(f, s) for st in TU.STAGES for s in P.STAGE_SEEDS[st] for f in P.TUNING_FOLDS]


def missing_encoders():
    d = CL.design_of()
    return [f"{f}/s{s}" for f, s in encoder_pairs() if CL.encoder_record(f, s, d) is None]


# ── commands ─────────────────────────────────────────────────────────────────────────────────────────────
def cmd_encoders(a):
    host_guard(start=True)
    home = CL.enc_home(CL.design_of())
    jobs = [{"kind": "encoder", "name": f"encoder {f}/s{s}", "fold": f, "seed": int(s), "device": a.device, "home": home}
            for f, s in encoder_pairs()]
    return run_jobs(a, jobs, "encoders", CL.ROOT)


def cmd_stage_a(a):
    host_guard()
    miss = missing_encoders()
    if miss:
        raise SystemExit(f"encoders {', '.join(miss)} are missing: run `python tune.py encoders` first")
    root = CL.ROOT
    with PL.single_writer(root / "run.lock"):
        DEV.configure(a.device, threads())
        DEV.preflight(a.device)
        lock_stack(a.device, root)
        protocol_lock(start=True)
        return run_jobs(a, train_jobs(TU.stage_a_cells(), a, "A"), "stage_a", root)


def stage_a_result(stack, encoder_here=True):
    scores, bad = TU.collect_scores(TU.stage_a_cells(), stack=stack, encoder_here=encoder_here)
    return (None if bad else TU.stage_a_ranking(scores)), bad


def write_ranking_a(rank):
    paths.write_json(RANKING_A, {"stage": "A", "rule": TU.__doc__, "arms": rank, "code": P.code_identity(),
                                 "frozen_sha256": P.frozen_shas(), "written": time.strftime("%Y-%m-%dT%H:%M:%S")})
    lines = ["# Stage A ranking (development data: select runs of MF1 and MF4, seeds 300-301)", "",
             "Score: the selected checkpoint on 240 fresh select bundles per cell. Guard: mean P1 at least C00's - 0.02.", ""]
    for arm, r in rank.items():
        lines += TU.table_md(r["ranking"], f"{arm}: stage B runs {', '.join(r['stage_b'])}") + [""]
    (CL.ROOT / "STAGE_A_RANKING.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


def chosen_b(rank):
    return {arm: r["stage_b"] for arm, r in rank.items()}


def cmd_stage_b(a):
    host_guard()
    protocol_lock()
    root = CL.ROOT
    with PL.single_writer(root / "run.lock"):
        DEV.configure(a.device, threads())
        DEV.preflight(a.device)
        lock_stack(a.device, root)
        rank, bad = stage_a_result(locked_stack(root))
        if bad:
            print("STAGE B REFUSED: every stage-A cell must be complete and valid first")
            for b in bad[:30]:
                print("  ", b)
            return 1
        if RANKING_A.exists() and paths.read_json(RANKING_A)["arms"] != rank:
            raise SystemExit(f"{RANKING_A} differs from the ranking of the stage-A cells")
        write_ranking_a(rank)
        return run_jobs(a, train_jobs(TU.stage_b_cells(chosen_b(rank)), a, "B"), "stage_b", root)


def all_cells(rank):
    return TU.stage_a_cells() + TU.stage_b_cells(chosen_b(rank))


def cmd_summary(a):
    host_guard()
    protocol_lock()
    stack = locked_stack(CL.ROOT)
    rank, bad = stage_a_result(stack)
    if bad:
        print("SUMMARY REFUSED: stage A is not complete")
        return 1
    scores, bad = TU.collect_scores(all_cells(rank), stack=stack)
    if bad:
        print("SUMMARY REFUSED: every stage-B cell must be complete and valid first")
        for b in bad[:30]:
            print("  ", b)
        return 1
    tuned = TU.tuned_choice(scores, chosen_b(rank))
    out = {"stage_a": rank, "tuned": tuned, "tuned_config": {arm: t["tuned"] for arm, t in tuned.items()},
           "data": "development only: training and select runs of MF1 and MF4; no evaluation run was read",
           "next": "confirmation stage (PROTOCOL.md section 7) needs a separate instruction",
           "code": P.code_identity(), "frozen_sha256": P.frozen_shas(), "written": time.strftime("%Y-%m-%dT%H:%M:%S")}
    paths.write_json(TUNED, out)
    lines = ["# Tuned configurations (development data: select runs of MF1 and MF4; no held-out run was read)", "",
             "Ranking over all 10 cells of each stage-B configuration (seeds 300-304). Guard: mean P1 at least C00's - 0.02.", "",
             "| arm | tuned config | hyperparameters |", "|---|---|---|"]
    for arm, t in tuned.items():
        lines.append(f"| {arm} | **{t['tuned']}** | {P.CONFIGS[t['tuned']]} |")
    lines.append("")
    for arm, t in tuned.items():
        lines += TU.table_md(t["ranking"], f"{arm} (stage B, 10 cells per config)") + [""]
    lines += ["Information only (decides nothing): mean over the same 10 cells, per arm and tuned config.", "",
              "| arm | config | E1 | P1 | depth | cost per engaged |", "|---|---|---|---|---|---|"]
    pairs = [(f, s) for f in P.TUNING_FOLDS for s in P.STAGE_SEEDS["A"] + P.STAGE_SEEDS["B"]]
    for arm, t in tuned.items():
        for c in dict.fromkeys([t["tuned"], P.DEFAULT]):
            x = [scores[(arm, c, f, s)] for f, s in pairs]
            m = lambda k: TU.mean(v[k] for v in x)
            lines.append(f"| {arm} | {c} | {m('E1'):.3f} | {m('P1'):.3f} | {m('depth'):.3f} | {m('cost_per_engaged'):.4f} |")
    lines += ["", "Next: the confirmation stage (PROTOCOL.md section 7). It reads the held-out runs and needs a separate "
              "instruction."]
    (CL.ROOT / "TUNED.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


def cmd_verify(a):
    stack = None if a.results_only else locked_stack(CL.ROOT)
    bad = []
    if not a.results_only:
        host_guard()
        if stack is None:
            bad.append("RUN_STACK.json missing")
    if LOCK.exists() and paths.read_json(LOCK)["sha256"] != P.frozen_shas():
        bad.append("PROTOCOL_LOCK.json differs from the frozen files")
    rank, bad_a = stage_a_result(stack, encoder_here=not a.results_only)
    n_a = len(TU.stage_a_cells())
    print(f"stage A cells: {n_a - len(bad_a)} complete of {n_a}")
    bad += [f"stage A {x}" for x in bad_a]
    if rank is not None:
        if not RANKING_A.exists() or paths.read_json(RANKING_A)["arms"] != rank:
            bad.append("STAGE_A_RANKING.json missing or not the ranking of the stage-A cells")
        cb = TU.stage_b_cells(chosen_b(rank))
        scores, bad_b = TU.collect_scores(TU.stage_a_cells() + cb, stack=stack, encoder_here=not a.results_only)
        print(f"stage B cells: {len(cb) - len(bad_b)} complete of {len(cb)}")
        bad += [f"stage B {x}" for x in bad_b]
        if not bad_b:
            tuned = TU.tuned_choice(scores, chosen_b(rank))
            if not TUNED.exists() or paths.read_json(TUNED)["tuned"] != tuned:
                bad.append("TUNED.json missing or not the rule applied to the cells")
            else:
                print("tuned:", {arm: t["tuned"] for arm, t in tuned.items()})
    print("VERIFY " + ("PASS" if not bad else "FAIL"))
    for b in bad[:40]:
        print("  FAIL:", b)
    return 1 if bad else 0


# ── checks ───────────────────────────────────────────────────────────────────────────────────────────────
def _same(r1, r2):
    drop = ("train_seconds", "wall_seconds", "diagnostics_sha256", "diagnostics")
    return MC.close({k: v for k, v in r1.items() if k not in drop}, {k: v for k, v in r2.items() if k not in drop}, 0.0)


def timing(device, enc, fold="MF1", seed=0, updates=3):
    """Check 10: production-size updates (64 bundles x 64 ticks) and checks (120 select bundles) of each arm,
    projected to a full cell: 170 updates, 11 checks and the score (240 bundles, about 2 checks). The own-window
    cache starts cold here, so the projection is on the slow side."""
    cfg, _ = P.cells.config()
    model, rec = X.load(fold, seed, device, enc)
    out = {}
    for arm in TT.ARM_NAMES:
        hp = dict(TT.hp_of("C00"), n_evals=1)
        r = TT.train(TT.ARMS[arm], model, cfg, fold, seed, "C00", budget=updates * hp["n_envs"] * hp["rollout_len"],
                     device=device, hp=hp, encoder_sha256=rec["checkpoint_sha256"])
        d = r["diagnostics"]
        per = sum(x["seconds_rollout"] + x["seconds_update"] for x in d) / len(d)
        evals = max(r["seconds"] - sum(x["seconds_rollout"] + x["seconds_update"] for x in d), 0.0) / 2
        out[arm] = {"seconds_per_update": per, "seconds_per_check": evals,
                    "projected_cell_seconds": per * TT.n_updates_of(TT.BUDGET, hp) + evals * 13,
                    "own_windows": d[-1]["own_windows"], "own_encoder_calls": d[-1]["own_encoder_calls"]}
        print(f"  timing {arm}: {per:.2f} s per update, {evals:.1f} s per check -> about "
              f"{out[arm]['projected_cell_seconds'] / 60:.1f} min per cell (one process; own windows "
              f"{d[-1]['own_windows']}, encoder calls {d[-1]['own_encoder_calls']})")
    return out


def cmd_smoke(a):
    """Tiny cells through the production code on this device, an interrupt and resume, the rules; temporary folder."""
    DEV.configure(a.device, threads())
    out, fails = SMOKE / f"run_{a.device}", []
    shutil.rmtree(out, ignore_errors=True)
    enc, fold, seeds = str(SMOKE / "enc" / a.device), "MF1", (0, 1)
    t = time.time()
    print("smoke encoders ready", [X.ensure(fold, s, a.device, enc, max_updates=64)[1] for s in seeds],
          f"({time.time() - t:.0f}s)")
    d = CL.design_of({"budget": 192, "hp_test": CL.TINY_HP, "select_bundles": 4, "score_bundles": 8, "enc_home": enc})
    configs = ("C00", "C08")                         # C08: critic 256, 15 epochs, clip 0.1
    for c in TU.plan(TT.ARM_NAMES, configs, (fold,), seeds):
        t = time.time()
        CL.run_cell(*c, a.device, out / "cells", d, stage="smoke")
        st = CL.cell_status(*c, out / "cells", d, require_actor=True, stack=MC.run_stack(a.device))
        print(f"  {CL.name_of(*c)}: {st} ({time.time() - t:.0f}s)")
        fails += [] if st == "complete" else [f"{c}: {st}"]
    for arm in ("MAPPO_CF_silent", "strict_IPPO"):
        c = (arm, "C08", fold, 0)
        try:
            CL.run_cell(*c, a.device, out / "cut", d, stop_after_update=2, stage="smoke")
            fails.append(f"{arm} did not stop")
        except TT.Interrupted:
            pass
        CL.run_cell(*c, a.device, out / "cut", d, stage="smoke")
        same = _same(*(paths.read_json(CL.cell_dir(*c, q) / "result.json") for q in (out / "cells", out / "cut")))
        print(f"  resume {arm}: identical {same}")
        fails += [] if same else [f"resumed {arm} differs"]
    scores, bad = TU.collect_scores(TU.plan(TT.ARM_NAMES, configs, (fold,), seeds), out / "cells", d)
    fails += bad
    if not bad:
        for arm in TT.ARM_NAMES:
            ranked, _ = TU.rank(TU.by_config(scores, arm, configs, (fold,), seeds), configs,
                                [(fold, s) for s in seeds])
            print(f"  ranking rule ran for {arm}: {[x['config'] for x in ranked]} (tiny cells: meaningless)")
    print("timing of production-size updates (check 10):")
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
    from concurrent.futures import ProcessPoolExecutor
    import test_tuning as TS
    names = [f"test_tuning:{n}" for n in dir(importlib.import_module("test_tuning")) if n.startswith("test_")]
    TS.TM.smoke_encoder()                             # once, before the workers need it
    t, bad = time.time(), 0
    with ProcessPoolExecutor(max(1, min(a.workers if a.workers > 1 else 4, os.cpu_count() or 1))) as ex:
        for n, err, s in ex.map(_test, names):
            print(f"{'PASS' if err is None else 'FAIL'}  {n} ({s:.0f}s)", flush=True)
            if err:
                bad += 1
                print(err)
    print(f"SELFTEST {'PASS' if not bad else 'FAIL'}: {len(names) - bad}/{len(names)} ({time.time() - t:.0f}s)")
    return 1 if bad else 0


COMMANDS = {"selftest": cmd_selftest, "smoke": cmd_smoke, "encoders": cmd_encoders, "stage-a": cmd_stage_a,
            "stage-b": cmd_stage_b, "summary": cmd_summary, "verify": cmd_verify}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=list(COMMANDS))
    ap.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--status-every", type=float, default=60.0)
    ap.add_argument("--results-only", action="store_true", help="verify saved results without encoders and actors")
    a = ap.parse_args(argv)
    return COMMANDS[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
