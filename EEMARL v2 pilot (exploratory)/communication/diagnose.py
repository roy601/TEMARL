# -*- coding: utf-8 -*-
"""Command line of Stage 0 (arbitration diagnosis) of COMMUNICATION_MAPPO_PLAN.md. ORCHESTRATION ONLY: nothing in
this file is part of a cell's identity (see stage0_cell.py and arbitration.py).

  python diagnose.py selftest                     every hand-made test, PASS/FAIL per check, exit 1 on any FAIL
  python diagnose.py preflight --device cuda      device, stack = the pilot 0.1 controls' stack, 30 control cells
                                                  complete with their actor.pt, encoders, criteria
  python diagnose.py run --device cuda --workers 12   30 cells x 3 rules; resumable; log file
  python diagnose.py summary                      results/stage0/STAGE0_SUMMARY.md + stage0_summary.json
  python diagnose.py verify                       every cell complete and valid, controls still valid, criteria
                                                  and stack locks, summary reproduces; exit 1 if not
  python diagnose.py verify --device cuda --rerun 3   also re-run 3 cells from their actors (same stack only) and
                                                  require byte-identical rows and traces
  python diagnose.py plan                         planned / complete / missing / invalid

Inputs: the 30 Transformer cells (allpos_MAPPO, allpos_IPPO; S2/S3/S6; seeds 0-4) of
concurrent_training/results, with their actor.pt (only on the PC that trained them). Stage 0 must run on the same
device/software stack and thread count as those cells (concurrent_training/results/RUN_STACK.json), so that the
normal rule can reproduce the saved rows exactly.

Development options (never for the production folder): --root, --ctrl-root, --budget, --tiny, --select-repeats,
--final-repeats, --enc-root, --folds, --seeds, --arms.
"""
from __future__ import annotations

import argparse
import collections
import os
import sys
import time
import traceback
from pathlib import Path

INVOCATION_DIR = Path.cwd()
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import arbitration as AR  # noqa: E402  (sets sys.path and the working folder)
import stage0_cell as SC  # noqa: E402
import stage0_analysis as SA  # noqa: E402
import pool as PL  # noqa: E402
from eemarl import device as DEV  # noqa: E402
from eemarl.encoders import registry  # noqa: E402

C, CL = AR.C, SC.CL
paths = C.paths


def threads():
    return int(os.environ.get("PILOT_THREADS", "1"))


def heartbeat_path(root, name):
    return Path(root) / "heartbeat" / (name.replace("/", "_") + ".json")


def lock_criteria(root):
    crit, sha = paths.read_json(SA.CRITERIA), paths.sha_lf(SA.CRITERIA)
    if not str(crit.get("status", "")).upper().startswith("CONFIRMED"):
        raise SystemExit("STAGE0_CRITERIA.json is not confirmed; the study owner confirms it before the first run")
    lock = Path(root) / "CRITERIA_LOCK.json"
    if lock.exists():
        old = paths.read_json(lock)
        if old["sha256"] != sha or old["criteria"] != crit:
            raise SystemExit(f"STAGE0_CRITERIA.json changed after the first run in {root} (locked "
                             f"{old['sha256'][:12]}, now {sha[:12]}). Restore it or use a new results folder.")
        return old
    Path(root).mkdir(parents=True, exist_ok=True)
    out = {"criteria": crit, "sha256": sha, "locked": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "note": "copied at the first run; summary decides with this copy"}
    paths.write_json(lock, out)
    return out


def check_stack(a, design, write=True):
    """The current stack must equal the controls' stack (production: required; development: when it exists),
    and the stack of earlier Stage 0 cells in this folder. Writes RUN_STACK.json on the first run."""
    cur = CL.run_stack(a.device, threads())
    ctrl = SC.locked_stack(a.ctrl_root)
    if ctrl is None and is_production(a):
        raise SystemExit(f"{a.ctrl_root}/RUN_STACK.json missing: the pilot 0.1 controls have no locked stack")
    for label, old in (("the pilot 0.1 controls", ctrl), ("earlier Stage 0 cells", SC.locked_stack(a.root))):
        if old is not None and old != cur:
            diff = sorted(k for k in set(old) | set(cur) if old.get(k) != cur.get(k))
            raise SystemExit(f"this device/software stack differs from {label} (in: {', '.join(diff)}). Stage 0 "
                             "must run where the controls were trained, with PILOT_THREADS as there (default 1).")
    lock = Path(a.root) / "RUN_STACK.json"
    if write and not lock.exists():
        Path(a.root).mkdir(parents=True, exist_ok=True)
        paths.write_json(lock, {"stack": cur, "written": time.strftime("%Y-%m-%dT%H:%M:%S")})
    return cur


def design_from(a):
    d = {}
    if a.budget is not None:
        d["budget"] = a.budget
    if a.tiny:
        d["hp"] = dict(CL.TINY_HP)
    if a.select_repeats is not None:
        d["select_repeats"] = a.select_repeats
    if a.final_repeats is not None:
        d["final_repeats"] = a.final_repeats
    if a.enc_root:
        d["enc_root"] = str((INVOCATION_DIR / a.enc_root).resolve())
    return CL.design_of(d)


def is_production(a):
    return Path(a.root).resolve() == SC.RESULTS.resolve()


def check_dev(a, design):
    if is_production(a) and (design != CL.design_of() or Path(a.ctrl_root).resolve() != CL.RESULTS.resolve()
                             or tuple(a.folds) != SC.FOLDS or tuple(int(s) for s in a.seeds) != SC.SEEDS
                             or tuple(a.arms) != SC.ARMS):
        raise SystemExit("development options need their own --root (the production folder holds the declared "
                         "30-cell Stage 0 only)")


def plan_of(a):
    return SC.plan(tuple(a.folds), tuple(int(s) for s in a.seeds), tuple(a.arms))


def status_lines(a, design):
    lk = SC.locked_stack(a.root)
    st = {CL.cell_name(*c): SC.cell_status(*c, a.root, a.ctrl_root, design, stack=lk) for c in plan_of(a)}
    n = collections.Counter("invalid" if v.startswith("invalid") else v for v in st.values())
    return st, n


def _job(j):
    arm, fold, seed, device, root, ctrl_root, design = j
    name = CL.cell_name(arm, fold, seed)
    with PL.single_writer(Path(root) / "locks" / (name.replace("/", "_") + ".lock")):
        DEV.configure(device, threads())
        st = SC.cell_status(arm, fold, seed, root, ctrl_root, design, stack=SC.locked_stack(root))
        if st == "complete":
            return "skip", f"skip (complete) {name}"
        hbp = heartbeat_path(root, name)
        PL.try_write_heartbeat(hbp, cell=name, phase="start")
        try:
            r = SC.run_cell(arm, fold, seed, device, root, ctrl_root, design,
                            heartbeat=lambda **kw: PL.try_write_heartbeat(hbp, cell=name, **kw))
        except Exception:
            PL.try_write_heartbeat(hbp, cell=name, phase="FAILED")
            return "failed", f"FAILED {name}\n{traceback.format_exc()}"
        p1 = {rule: r["rules"][rule]["summary"]["P1"]["value"] for rule in AR.RULES}
        share = r["rules"]["normal"]["diagnosis"]["slot_denial_associated_loss_share"]
        note = "" if st == "missing" else f" [re-run, was {st}]"
        return "done", (f"done {name} replay {'EQUAL' if r['replay']['equal'] else 'MISMATCH'} P1 normal "
                        f"{SA._f(p1['normal'])} goal_priority {SA._f(p1['goal_priority'])} random "
                        f"{SA._f(p1['random'])} share {SA._f(share)} ({r['wall_seconds']:.0f}s){note}")


def cmd_run(a, design):
    check_dev(a, design)
    root = Path(a.root)
    if a.device != "cpu":
        DEV.configure(a.device, threads())
        DEV.preflight(a.device)
    check_stack(a, design, write=False)          # a refused run leaves nothing behind
    with PL.single_writer(root / "run.lock"):
        lock_criteria(root)
        check_stack(a, design)
        (root / "logs").mkdir(parents=True, exist_ok=True)
        log = root / "logs" / f"run_{time.strftime('%Y%m%d_%H%M%S')}.log"
        tally = collections.Counter()

        def report(kind, msg):
            line = f"{time.strftime('%H:%M:%S')} {msg}"
            print(line, flush=True)
            with open(log, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
            if kind != "status":
                tally[kind] += 1

        cells_ = plan_of(a)
        report("status", f"start: {len(cells_)} Stage 0 cells x {len(AR.RULES)} rules, device {a.device}, workers "
                         f"{a.workers}, threads/worker {threads()}, controls {a.ctrl_root}, log {log}")
        jobs = [(arm, f, s, a.device, str(root), str(a.ctrl_root), design) for arm, f, s in cells_]
        names = [CL.cell_name(*c) for c in cells_]
        if a.workers <= 1:
            for j in jobs:
                report(*_job(j))
        else:
            PL.run_jobs(jobs, "diagnose:_job", a.workers, report, names=names,
                        heartbeat_of=lambda i: heartbeat_path(root, names[i]), status_every=a.status_every,
                        stall_seconds=a.stall_seconds, extra_paths=[str(HERE)])
        C.code_identity()
        SC.stage0_code()
        mism = []
        for arm, f, s in cells_:
            p = SC.cell_dir(arm, f, s, root) / "stage0.json"
            try:
                rep = paths.read_json(p).get("replay") or {}
            except (OSError, ValueError):
                continue
            if rep.get("equal") is not True:
                mism.append(f"{CL.cell_name(arm, f, s)} ({rep.get('first_difference')})")
        if mism:
            report("failed", f"evaluation finished, but the normal replay FAILED in {len(mism)} cell(s): it does not "
                             "reproduce the saved pilot 0.1 rows, so every Stage 0 comparison is withheld. "
                             + "; ".join(mism[:10]))
        report("status", f"run finished: {dict(tally)}")
        return 1 if tally.get("failed") else 0


def cmd_preflight(a, design):
    check_dev(a, design)
    DEV.configure(a.device, threads())
    bad = []
    try:
        print(f"device: {DEV.preflight(a.device)}")
    except Exception as ex:
        bad.append(f"device: {ex}")
    cur = CL.run_stack(a.device, threads())
    ctrl = SC.locked_stack(a.ctrl_root)
    if ctrl is None:
        (bad if is_production(a) else []).append(f"{a.ctrl_root}/RUN_STACK.json missing")
    elif ctrl != cur:
        bad.append("stack differs from the controls' RUN_STACK.json in: "
                   + ", ".join(sorted(k for k in set(ctrl) | set(cur) if ctrl.get(k) != cur.get(k))))
    else:
        print("stack: equal to the pilot 0.1 controls' RUN_STACK.json")
    ctrl_bad = []
    for arm, f, s in plan_of(a):
        st = SC.control_status(arm, f, s, a.ctrl_root, design)
        if st != "complete":
            ctrl_bad.append(f"{CL.cell_name(arm, f, s)}: {st}")
    print(f"controls: {len(plan_of(a))} needed, {len(plan_of(a)) - len(ctrl_bad)} complete with actor.pt")
    for b in ctrl_bad[:30]:
        print("   ", b)
    bad += ctrl_bad
    crit = paths.read_json(SA.CRITERIA)
    print(f"criteria: {str(crit.get('status'))[:70]}  (sha256 {paths.sha_lf(SA.CRITERIA)[:12]})")
    if not str(crit.get("status", "")).upper().startswith("CONFIRMED"):
        bad.append("STAGE0_CRITERIA.json is not confirmed")
    st, n = status_lines(a, design)
    print(f"Stage 0 cells in {a.root}: {dict(n)}")
    print("PREFLIGHT " + ("PASS" if not bad else "FAIL"))
    for b in bad:
        print("  FAIL:", b)
    return 0 if not bad else 1


def cmd_plan(a, design):
    st, n = status_lines(a, design)
    print(f"{len(st)} Stage 0 cells planned in {a.root}: {dict(n)}")
    for k, v in st.items():
        if v != "complete":
            print(f"  {k}: {v}")
    return 0


def cmd_summary(a, design):
    s = SA.write(a.root, a.ctrl_root, design, a.folds, a.seeds, a.arms)
    print((Path(a.root) / "STAGE0_SUMMARY.md").read_text(encoding="utf-8"))
    return 0 if "replay" in s and not s["replay"]["mismatches"] else 1


def cmd_verify(a, design):
    bad = []
    st, n = status_lines(a, design)
    bad += [f"{k}: {v}" for k, v in st.items() if v != "complete"]
    for arm, f, s in plan_of(a):
        cs = SC.control_status(arm, f, s, a.ctrl_root, design, require_actor=a.require_actor)
        if cs != "complete":
            bad.append(f"control {CL.cell_name(arm, f, s)}: {cs}")
    lock = Path(a.root) / "CRITERIA_LOCK.json"
    if not lock.exists():
        bad.append("CRITERIA_LOCK.json missing (criteria were never locked)")
    elif (paths.read_json(lock)["sha256"] != paths.sha_lf(SA.CRITERIA)
          or paths.read_json(lock)["criteria"] != paths.read_json(SA.CRITERIA)):
        bad.append("STAGE0_CRITERIA.json differs from the locked copy (criteria changed after the run)")
    if SC.locked_stack(a.root) is None:
        bad.append("RUN_STACK.json missing")
    elif SC.locked_stack(a.ctrl_root) not in (None, SC.locked_stack(a.root)):
        bad.append("Stage 0 stack differs from the controls' stack")
    if not bad and a.rerun:
        DEV.configure(a.device, threads())
        if SC.locked_stack(a.root) != CL.run_stack(a.device, threads()):
            bad.append("re-run refused: this machine's stack differs from the Stage 0 RUN_STACK.json")
        else:
            pl = plan_of(a)
            step = max(1, len(pl) // a.rerun)
            for arm, f, s in pl[::step][:a.rerun]:
                why = SC.rerun_check(arm, f, s, a.device, a.root, a.ctrl_root, design)
                print(f"re-run {CL.cell_name(arm, f, s)}: {'identical' if why is None else why}")
                if why:
                    bad.append(f"re-run {CL.cell_name(arm, f, s)}: {why}")
    if not bad:
        ok, why = SA.reproduces(a.root, a.ctrl_root, design, a.folds, a.seeds, a.arms)
        if not ok:
            bad.append(why)
        else:
            s = paths.read_json(Path(a.root) / "stage0_summary.json")
            if s.get("replay", {}).get("mismatches"):
                bad.append("normal replay mismatch: " + ", ".join(s["replay"]["mismatches"]))
    print(f"cells: {dict(n)} of {len(st)}")
    print("VERIFY " + ("PASS" if not bad else "FAIL"))
    for b in bad[:60]:
        print("  FAIL:", b)
    return 0 if not bad else 1


CHECKS = {
    "test_normal_rule_is_the_simulator_tick_by_tick": "the normal rule changes the world or the observations",
    "test_diag_evaluate_equals_evaluate_under_the_normal_rule": "the replay path differs from pilot 0.1's evaluation",
    "test_threat_definition_matches_simulator_progress": "goal-threatening definition differs from the progress rule",
    "test_target_without_goal_flag_and_redirects": "goal flag missing from the definition; redirect handling",
    "test_goal_priority_two_requests_and_denial_feedback": "slot to the wrong zone; denial feedback lost",
    "test_goal_priority_same_zone_and_zone_without_stream": "same-zone or empty-zone ranking",
    "test_goal_priority_partner_only_request_ranks_last": "partner-only ranking and slot-use class",
    "test_goal_priority_ignores_exposure_as_declared": "undeclared use of exposure",
    "test_goal_priority_ties_follow_rotating_order": "tie rule",
    "test_goal_priority_counter_example_lowers_protection": "goal priority presented as a bound",
    "test_only_the_slot_changes": "proposals or budget changed by a rule",
    "test_random_rule_is_independent_of_batch_and_order": "random arbitration depends on batch or order",
    "test_classification_known_answers": "wrong event counts, pathways or share",
    "test_gate_known_answers": "wrong continuation decision (incl. N/A and withheld)",
    "test_replay_comparison": "a changed row passes the replay check",
    "test_exposed_denial_counts_in_the_declared_share": "a denial on an exposed stream hidden from the share",
    "test_partner_events_are_separated": "harmless dead ends counted as partner failures",
    "test_trace_must_agree_with_rows_specs_and_rules": "an inconsistent trace accepted as complete",
    "test_stage0_code_change_is_refused": "Stage 0 code changed while a run was going on",
    "test_end_to_end_tiny_cells_run_summary_verify": "normal entry point; replay; resume; tampering; criteria "
                                                     "lock; invalid control; development label; replay exit "
                                                     "code; re-run check",
}


def cmd_selftest(a, design):
    import contextlib
    import io
    import unittest
    suite = unittest.defaultTestLoader.loadTestsFromName("test_stage0")
    names = [t.id().split(".")[-1] for t in _iter_tests(suite)]
    res = unittest.TestResult()
    t0 = time.time()
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        suite.run(res)
    bad = {t.id().split(".")[-1]: tb for t, tb in res.failures + res.errors}
    for n in names:
        print(f"{'FAIL' if n in bad else 'PASS'}  {n}  [{CHECKS.get(n, '-')}]")
        if n in bad:
            print(bad[n].rstrip())
    missing = sorted(set(CHECKS) - set(names))
    for n in missing:
        print(f"FAIL  {n}  [{CHECKS[n]}]  test not found")
    ok = res.wasSuccessful() and not res.skipped and not missing and res.testsRun == len(names)
    print(f"SELFTEST {'PASS' if ok else 'FAIL'}: {res.testsRun - len(bad)}/{res.testsRun} tests passed "
          f"({time.time() - t0:.0f}s, CPU)")
    return 0 if ok else 1


def _iter_tests(suite):
    for t in suite:
        if hasattr(t, "__iter__"):
            yield from _iter_tests(t)
        else:
            yield t


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):              # a piped Windows console is cp1252: never crash on "−", "≥"
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["selftest", "preflight", "plan", "run", "summary", "verify"])
    ap.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--status-every", type=float, default=60.0)
    ap.add_argument("--stall-seconds", type=float, default=900.0)
    ap.add_argument("--require-actor", action="store_true", help="verify: also check each control's actor.pt")
    ap.add_argument("--rerun", type=int, default=0,
                    help="verify: re-run this many cells (spread over the plan) and require identical rows and traces")
    ap.add_argument("--root", default=str(SC.RESULTS))
    ap.add_argument("--ctrl-root", default=str(CL.RESULTS))
    ap.add_argument("--budget", type=int)
    ap.add_argument("--tiny", action="store_true")
    ap.add_argument("--select-repeats", type=int)
    ap.add_argument("--final-repeats", type=int)
    ap.add_argument("--enc-root")
    ap.add_argument("--folds", nargs="+", default=list(SC.FOLDS))
    ap.add_argument("--seeds", nargs="+", default=[str(s) for s in SC.SEEDS])
    ap.add_argument("--arms", nargs="+", default=list(SC.ARMS))
    a = ap.parse_args(argv)
    for label, values, valid in (("arms", a.arms, SC.ARMS), ("folds", a.folds, SC.FOLDS),
                                 ("seeds", a.seeds, [str(s) for s in SC.SEEDS])):
        if len(values) != len(set(values)) or not set(values).issubset(valid):
            ap.error(f"{label} must contain unique values from {valid}")
    if a.workers < 1 or a.status_every <= 0 or a.stall_seconds <= 0 or threads() < 1:
        ap.error("workers, threads and monitoring intervals must be positive")
    a.root = str((INVOCATION_DIR / a.root).resolve())
    a.ctrl_root = str((INVOCATION_DIR / a.ctrl_root).resolve())
    a.seeds = [int(s) for s in a.seeds]
    design = design_from(a)
    if a.cmd in ("plan", "summary", "verify", "preflight"):
        check_dev(a, design)
    return {"selftest": cmd_selftest, "preflight": cmd_preflight, "plan": cmd_plan, "run": cmd_run,
            "summary": cmd_summary, "verify": cmd_verify}[a.cmd](a, design)


if __name__ == "__main__":
    sys.exit(main())
