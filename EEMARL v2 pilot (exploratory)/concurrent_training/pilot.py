# -*- coding: utf-8 -*-
"""Command line of the concurrent coordination pilot (EEMARL v2, exploratory). ORCHESTRATION ONLY: nothing in
this file or pool.py is part of a cell's identity (see cell.py).

  python pilot.py selftest                     every hand-made test, PASS/FAIL per check, exit 1 on any FAIL
  python pilot.py preflight --device cuda      device check, every encoder the plan needs, data and criteria
  python pilot.py smoke --device cuda          4 arms, tiny cells, + interrupt/resume equivalence (Transformer
                                               and NoHistory); PASS/FAIL, exit code 1 on FAIL
  python pilot.py plan                         planned / complete / missing / invalid
  python pilot.py run --device cuda --workers 12     the 60-cell pilot; resumable; live progress; log file
  python pilot.py verify                       every cell complete and valid + summary reproduces; exit 1 if not
  python pilot.py summary                      results/SUMMARY.md + results/summary.json

Development options (never for the production folder): --root, --budget, --tiny, --select-repeats,
--final-repeats, --enc-root, --folds, --seeds, --arms, --allow-draft.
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

INVOCATION_DIR = Path.cwd()
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import common as C  # noqa: E402  (sets sys.path and the working folder)
import cell as CL  # noqa: E402
import pool as PL  # noqa: E402
from eemarl import device as DEV  # noqa: E402
from eemarl.encoders import registry  # noqa: E402

paths = C.paths
CRITERIA = HERE / "CRITERIA.json"
SMOKE_ROOT = paths.RESULTS / "smoke" / "concurrent_training"       # inside v.1's git-ignored standalone results
SMOKE_BUDGET = 600


def threads():
    return int(os.environ.get("PILOT_THREADS", "1"))


def heartbeat_path(root, name):
    return Path(root) / "heartbeat" / (name.replace("/", "_") + ".json")


def locked_stack(root):
    lock = Path(root) / "RUN_STACK.json"
    return paths.read_json(lock)["stack"] if lock.exists() else None


def lock_stack(device, root):
    cur = CL.run_stack(device, threads())
    lock = Path(root) / "RUN_STACK.json"
    if lock.exists():
        old = paths.read_json(lock)["stack"]
        if old != cur:
            diff = sorted(k for k in set(old) | set(cur) if old.get(k) != cur.get(k))
            raise SystemExit(f"{root} was produced with another device/software stack (differs in: {', '.join(diff)})."
                             " Use the same stack or a new results folder.")
        return cur
    Path(root).mkdir(parents=True, exist_ok=True)
    paths.write_json(lock, {"stack": cur, "written": time.strftime("%Y-%m-%dT%H:%M:%S")})
    return cur


def lock_criteria(root, allow_draft=False):
    crit, sha = paths.read_json(CRITERIA), paths.sha_lf(CRITERIA)
    lock = Path(root) / "CRITERIA_LOCK.json"
    if lock.exists():
        old = paths.read_json(lock)
        if not str(crit.get("status", "")).upper().startswith("CONFIRMED"):
            raise SystemExit("existing criteria lock must contain confirmed criteria")
        if old["sha256"] != sha or old["criteria"] != crit:
            raise SystemExit(f"CRITERIA.json changed after the first run in {root} (locked {old['sha256'][:12]}, now "
                             f"{sha[:12]}). Restore it or use a new results folder.")
        return old
    if not str(crit.get("status", "")).upper().startswith("CONFIRMED"):
        if allow_draft:
            return None
        raise SystemExit("CRITERIA.json is still a DRAFT. The study owner reviews it and sets \"status\" to start "
                         "with \"CONFIRMED\" before the first production run; it is then locked for this folder.")
    Path(root).mkdir(parents=True, exist_ok=True)
    out = {"criteria": crit, "sha256": sha, "locked": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "note": "copied at the first production run; summary decides with this copy"}
    paths.write_json(lock, out)
    return out


def _fmt(x):
    return "-" if x is None else f"{x:.3f}"


def _job(j):
    """One cell in a worker (or in the main process with --workers 1)."""
    arm, fold, seed, _, root, _ = j
    with PL.single_writer(CL.cell_dir(arm, fold, seed, root) / "resume" / "writer.lock"):
        return _run_job(j)


def _run_job(j):
    arm, fold, seed, device, root, design = j
    root = Path(root)
    DEV.configure(device, threads())
    name = CL.cell_name(arm, fold, seed)
    st = CL.cell_status(arm, fold, seed, root, design, require_actor=True, stack=locked_stack(root))
    if st == "complete":
        return "skip", f"skip (complete) {name}"
    hbp = heartbeat_path(root, name)
    PL.try_write_heartbeat(hbp, cell=name, phase="start", update=0)
    try:
        r = CL.run_cell(arm, fold, seed, device, root, design,
                        heartbeat=lambda **kw: PL.try_write_heartbeat(hbp, cell=name, **kw))
        v = r["final"][CL.SETTINGS[0]]
        note = "" if st == "missing" else f" [re-run, was {st}]"
        return "done", (f"done {name} E1 {_fmt(v['E1']['value'])} P1 {_fmt(v['P1']['value'])} joint "
                        f"{_fmt(v['joint_protection']['value'])} cost {_fmt(v['cost_per_bundle']['value'])} "
                        f"updates {r['n_updates']} ({r['wall_seconds']:.0f}s){note}")
    except Exception:
        PL.try_write_heartbeat(hbp, cell=name, phase="FAILED", update=None)
        return "failed", f"FAILED {name}\n{traceback.format_exc()}"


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


def plan_of(a):
    return CL.plan(tuple(a.folds), tuple(int(s) for s in a.seeds), tuple(a.arms))


def is_production(a, design):
    return Path(a.root).resolve() == CL.RESULTS.resolve()


def check_dev(a, design):
    if is_production(a, design) and (design != CL.design_of() or tuple(a.folds) != CL.FOLDS
                                     or tuple(int(s) for s in a.seeds) != CL.SEEDS or tuple(a.arms) != CL.ARMS
                                     or a.allow_draft):
        raise SystemExit("development options need their own --root (the production folder holds the declared "
                         "60-cell design only)")


def status_lines(a, design, require_actor=False):
    lk = locked_stack(a.root)
    st = {CL.cell_name(*c): CL.cell_status(*c, a.root, design, require_actor=require_actor, stack=lk)
          for c in plan_of(a)}
    n = collections.Counter("invalid" if v.startswith("invalid") else v for v in st.values())
    return st, n


def cmd_plan(a, design):
    st, n = status_lines(a, design)
    print(f"{len(st)} cells planned in {a.root}: {dict(n)}")
    for k, v in st.items():
        if v != "complete":
            print(f"  {k}: {v}")
    return 0


def cmd_preflight(a, design):
    DEV.configure(a.device, threads())
    bad = []
    try:
        info = DEV.preflight(a.device)
        print(f"device: {info}")
    except Exception as ex:
        bad.append(f"device: {ex}")
    need = sorted({(C.arms.get(arm).encoder, f, s) for arm, f, s in plan_of(a) if C.arms.get(arm).encoder})
    enc_bad = []
    for enc, f, s in need:
        try:
            _, rec = registry.load(enc, CL.pilot_fold(f), s, a.device,
                                   out_root=Path(design["enc_root"]) if design["enc_root"] else None)
            want = CL.encoder_sha(C.arms.get("allpos_MAPPO"), f, s, design["enc_root"])
            if rec["checkpoint_sha256"] != want:
                enc_bad.append(f"{enc} {f} s{s}: record hash mismatch")
        except Exception as ex:
            enc_bad.append(f"{enc} {f} s{s}: {type(ex).__name__}: {ex}")
    print(f"encoders: {len(need)} needed, {len(need) - len(enc_bad)} load and match their hashes, {len(enc_bad)} fail")
    for b in enc_bad[:20]:
        print("   ", b)
    bad += enc_bad
    for f in a.folds:
        fold = CL.pilot_fold(f)
        tr, val = fold["train_runs"], fold["val_runs"]
        print(f"data {f}: {len(tr)} training runs, validation {val} ({CL.B.pair_count(fold)} pairs)")
    crit = paths.read_json(CRITERIA)
    print(f"criteria: {str(crit.get('status'))[:60]}  (sha256 {paths.sha_lf(CRITERIA)[:12]})")
    print(f"plan: {len(plan_of(a))} cells, budget {design['budget']:,} processed commands per cell")
    print("PREFLIGHT " + ("PASS" if not bad else "FAIL"))
    for b in bad:
        print("  FAIL:", b)
    return 0 if not bad else 1


def _strip_timing(r):
    r = dict(r)
    for k in ("train_seconds", "wall_seconds", "software"):
        r.pop(k, None)
    r["curve"] = [{k: v for k, v in c.items() if k != "seconds"} for c in r.get("curve", [])]
    return r


def ensure_smoke_encoder(fold_id, seed):
    """Small REAL encoder for development PCs without the adopted checkpoints (labelled SMOKE in its record,
    128-update cap). Never used by the production folder."""
    root = SMOKE_ROOT / "encoders"
    if not registry.record_path("allpos", fold_id, seed, root).exists():
        registry.adopt("allpos", CL.pilot_fold(fold_id), seed, "cpu", train_missing=True, out_root=root,
                       train_root=SMOKE_ROOT / "encoders_trained", max_updates=128)
    return root


def cmd_smoke(a, design):
    """Tiny cells of all 4 arms through run_cell, then interrupt/resume equivalence for one history and one
    NoHistory arm. Writes only to a temporary smoke folder."""
    DEV.configure(a.device, threads())
    DEV.preflight(a.device)
    fold, seed = a.folds[0], 0
    enc_root = design["enc_root"]
    if a.smoke_encoder:
        enc_root = str(ensure_smoke_encoder(fold, seed))
    d = dict(design, budget=a.budget or SMOKE_BUDGET, hp=dict(CL.TINY_HP), select_repeats=1, final_repeats=1,
             enc_root=enc_root)
    out = SMOKE_ROOT / f"run_{a.device}"
    shutil.rmtree(out, ignore_errors=True)
    fails = []
    for arm in CL.ARMS:
        t = time.time()
        try:
            r = CL.run_cell(arm, fold, seed, a.device, out / "plain", d)
            st = CL.cell_status(arm, fold, seed, out / "plain", d, require_actor=True)
            v = r["final"][CL.SETTINGS[0]]
            print(f"  {arm}: {st}, {r['n_updates']} updates, {r['commands_achieved']} commands, "
                  f"E1 {_fmt(v['E1']['value'])} P1 {_fmt(v['P1']['value'])} ({time.time() - t:.0f}s)")
            if st != "complete":
                fails.append(f"{arm}: {st}")
        except Exception:
            fails.append(f"{arm}: {traceback.format_exc()}")
    for arm in ("allpos_MAPPO", "NoHistory_IPPO"):
        try:
            try:
                CL.run_cell(arm, fold, seed, a.device, out / "cut", d, stop_after_update=1)
                fails.append(f"{arm}: the interrupted run did not stop")
            except CL.TR.Interrupted:
                pass
            if not (CL.cell_dir(arm, fold, seed, out / "cut") / "resume" / "state.pkl").exists():
                fails.append(f"{arm}: no resume state after the interruption")
            CL.run_cell(arm, fold, seed, a.device, out / "cut", d)
            r1 = paths.read_json(CL.cell_dir(arm, fold, seed, out / "plain") / "result.json")
            r2 = paths.read_json(CL.cell_dir(arm, fold, seed, out / "cut") / "result.json")
            same = CL.close(_strip_timing(r1), _strip_timing(r2), tol=0.0)
            same_actor = r1["actor_pt_sha256"] == r2["actor_pt_sha256"]
            print(f"  resume {arm}: results identical {same}, actor identical {same_actor}")
            if not (same and same_actor):
                fails.append(f"resume {arm}: resumed run differs from the uninterrupted run")
        except Exception:
            fails.append(f"resume {arm}: {traceback.format_exc()}")
    print("SMOKE " + ("PASS" if not fails else "FAIL") + f" ({a.device}, fold {fold}, folder {out})")
    for f in fails:
        print("  FAIL:", f)
    return 0 if not fails else 1


def cmd_run(a, design):
    check_dev(a, design)
    root = Path(a.root)
    with PL.single_writer(root / "run.lock"):
        return _run_locked(a, design, root)


def _run_locked(a, design, root):
    if a.device != "cpu":
        DEV.configure(a.device, threads())
        DEV.preflight(a.device)
    lock_criteria(root, allow_draft=a.allow_draft and not is_production(a, design))
    lock_stack(a.device, root)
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
    st, n = status_lines(a, design)
    report("status", f"start: {len(cells_)} cells ({dict(n)}), device {a.device}, workers {a.workers}, "
                     f"threads/worker {threads()}, log {log}")
    jobs = [(arm, f, s, a.device, str(root), design) for arm, f, s in cells_]
    names = [CL.cell_name(*c) for c in cells_]
    if a.workers <= 1:
        DEV.configure(a.device, threads())
        for j in jobs:
            report(*_job(j))
    else:
        PL.run_jobs(jobs, "pilot:_job", a.workers, report, names=names,
                    heartbeat_of=lambda i: heartbeat_path(root, names[i]), status_every=a.status_every,
                    stall_seconds=a.stall_seconds, extra_paths=[str(HERE)])
    C.code_identity()  # workers may have started on opposite sides of an edit
    report("status", f"run finished: {dict(tally)}")
    return 1 if tally.get("failed") else 0


def cmd_verify(a, design):
    import analysis as AN
    bad = []
    st, n = status_lines(a, design, require_actor=a.require_actor)
    for k, v in st.items():
        if v != "complete":
            bad.append(f"{k}: {v}")
    lock = Path(a.root) / "CRITERIA_LOCK.json"
    if is_production(a, design):
        if not lock.exists():
            bad.append("results/CRITERIA_LOCK.json missing (criteria were never locked)")
        elif (paths.read_json(lock)["sha256"] != paths.sha_lf(CRITERIA) or
              paths.read_json(lock)["criteria"] != paths.read_json(CRITERIA)):
            bad.append("CRITERIA.json differs from the locked copy (criteria changed after the run)")
        if locked_stack(a.root) is None:
            bad.append("results/RUN_STACK.json missing")
    if not bad:
        ok, why = AN.reproduces(a.root, design=design, folds=tuple(a.folds),
                                seeds=tuple(int(s) for s in a.seeds), arm_names=tuple(a.arms))
        if not ok:
            bad.append(why)
    print(f"cells: {dict(n)} of {len(st)}")
    print("VERIFY " + ("PASS" if not bad else "FAIL"))
    for b in bad[:60]:
        print("  FAIL:", b)
    return 0 if not bad else 1


def cmd_summary(a, design):
    import analysis as AN
    s = AN.write(a.root, design=design, folds=tuple(a.folds), seeds=tuple(int(x) for x in a.seeds),
                 arm_names=tuple(a.arms))
    print((Path(a.root) / "SUMMARY.md").read_text(encoding="utf-8"))
    return 0


CHECKS = {
    "test_fold_contents_and_encoder_contract": "split isolation, stale data and wrong encoder",
    "test_loaded_numerical_code_must_match_disk": "code changed while workers were running",
    "test_damaged_resume_is_recovered": "truncated checkpoint blocks retries",
    "test_exclusive_writer_and_duplicate_jobs": "overlapping writers and duplicate jobs",
    "test_adapter_does_not_change_the_world": "wrapper changes the world (heuristic + pattern vs sim 0.2)",
    "test_counters_match_simulator_and_rows_validate": "corrupt or inconsistent bundle rows",
    "test_grant_denial_and_occupancy_are_from_the_previous_tick": "grant/denial or occupancy from the wrong tick",
    "test_masks_and_reset_clear_everything": "stale stream state after a stream or bundle ends",
    "test_inputs_are_validated": "invalid bundles or actions accepted",
    "test_budget_and_handoff_limits_hold_every_tick": "budget or handoff limit broken",
    "test_p1_and_joint_protection_counting": "incorrect P1 / joint protection",
    "test_validation_bundles": "validation bundles: wrong runs, schedules or draws",
    "test_training_bundles_same_sequence_for_every_arm_and_no_partner_history": "unmatched training draws",
    "test_future_and_current_commands_never_reach_the_actor": "history leakage (future/current command)",
    "test_critic_cannot_see_unobserved_stream_length": "critic sees the future length of the replay",
    "test_each_slot_has_its_own_stream_history": "mixed histories",
    "test_mappo_and_ippo_actors_get_identical_inputs": "critic information reaching the actor",
    "test_one_active_stream_is_the_v1_formula": "fusion failure (not the v.1 gate)",
    "test_slot_order_and_masked_slots_do_not_matter": "fusion failure (slot order / masked slot)",
    "test_history_actor_needs_recent_and_nohistory_ignores_h": "fusion failure (missing inputs)",
    "test_gae_hand_example_with_terminal": "broken optimisation (GAE / terminal)",
    "test_value_scale_update_keeps_raw_predictions": "broken optimisation (value scale)",
    "test_rollout_inputs_equal_update_inputs": "broken optimisation (rollout vs update rows)",
    "test_budget_ramp_and_proposed_actions": "budget, cost ramp, proposed-vs-executed actions",
    "test_resume_equals_uninterrupted_history_and_nohistory": "resume mismatch",
    "test_resume_state_of_another_configuration_is_refused": "resume from another configuration",
    "test_status_catches_corrupt_stale_and_missing_and_job_repairs": "corrupt/stale results, missing actor (repair)",
    "test_criteria_and_stack_locks": "criteria reuse, device mixing",
    "test_production_folder_refuses_development_options": "development options in the production folder",
    "test_real_cli_run_with_workers_then_summary_and_verify": "normal entry point; unreproducible analysis",
    "test_many_jobs_on_persistent_workers": "worker stall (50 jobs on 12 workers)",
    "test_lost_worker_failing_job_and_silent_job": "lost worker, failing job, silent inactivity",
    "test_heartbeat_write_failure_does_not_stop_a_cell": "a monitoring file failure stops training",
}


def cmd_selftest(a, design):
    """Every hand-made test, one PASS/FAIL line each with the failure it guards against; exit 1 on any FAIL."""
    import contextlib
    import io
    import unittest
    suite = unittest.defaultTestLoader.loadTestsFromName("test_coordination")
    names = [t.id().split(".")[-1] for t in _iter_tests(suite)]        # before run: the suite empties itself
    res = unittest.TestResult()
    t0 = time.time()
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        suite.run(res)
    bad = {t.id().split(".")[-1]: tb for t, tb in res.failures + res.errors}
    for n in names:
        status = "FAIL" if n in bad else "PASS"
        print(f"{status}  {n}  [{CHECKS.get(n, '-')}]")
        if n in bad:
            print(bad[n].rstrip())
    missing = sorted(set(CHECKS) - set(names))
    for n in missing:
        print(f"FAIL  {n}  [{CHECKS[n]}]  test not found")
    for test, reason in res.skipped:
        print(f"SKIPPED {test}: {reason}")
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
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["selftest", "preflight", "smoke", "plan", "run", "verify", "summary"])
    ap.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--status-every", type=float, default=60.0)
    ap.add_argument("--stall-seconds", type=float, default=1800.0)
    ap.add_argument("--require-actor", action="store_true")
    ap.add_argument("--smoke-encoder", action="store_true",
                    help="smoke only: train a small SMOKE encoder when the adopted one is not on this PC")
    ap.add_argument("--root", default=str(CL.RESULTS))
    ap.add_argument("--budget", type=int)
    ap.add_argument("--tiny", action="store_true")
    ap.add_argument("--select-repeats", type=int)
    ap.add_argument("--final-repeats", type=int)
    ap.add_argument("--enc-root")
    ap.add_argument("--folds", nargs="+", default=list(CL.FOLDS))
    ap.add_argument("--seeds", nargs="+", default=[str(s) for s in CL.SEEDS])
    ap.add_argument("--arms", nargs="+", default=list(CL.ARMS))
    ap.add_argument("--allow-draft", action="store_true")
    a = ap.parse_args(argv)
    for label, values, valid in (("arms", a.arms, CL.ARMS), ("folds", a.folds, CL.FOLDS),
                                 ("seeds", a.seeds, [str(s) for s in CL.SEEDS])):
        if len(values) != len(set(values)) or not set(values).issubset(valid):
            ap.error(f"{label} must contain unique values from {valid}")
    if a.workers < 1 or a.status_every <= 0 or a.stall_seconds <= 0 or threads() < 1:
        ap.error("workers, threads and monitoring intervals must be positive")
    a.root = str((INVOCATION_DIR / a.root).resolve())
    design = design_from(a)
    if a.cmd in ("plan", "verify", "summary"):
        check_dev(a, design)
    return {"selftest": cmd_selftest, "preflight": cmd_preflight, "smoke": cmd_smoke, "plan": cmd_plan, "run": cmd_run,
            "verify": cmd_verify, "summary": cmd_summary}[a.cmd](a, design)


if __name__ == "__main__":
    sys.exit(main())
