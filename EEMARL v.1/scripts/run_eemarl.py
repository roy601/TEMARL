# -*- coding: utf-8 -*-
"""EEMARL v.1 pipeline. Every stage is resumable (finished work is skipped). From the repository root:

  python "EEMARL v.1/scripts/run_eemarl.py" audit                 # manifest, frozen D1.0 files, fold disjointness
  python "EEMARL v.1/scripts/run_eemarl.py" test                  # all unit tests
  python "EEMARL v.1/scripts/run_eemarl.py" smoke                 # tiny end-to-end run, validation data only
  python "EEMARL v.1/scripts/run_eemarl.py" repeat-check          # smoke twice: bitwise repeatability on this machine
  python "EEMARL v.1/scripts/run_eemarl.py" gate --workers 8      # validation-only environment gate
  python "EEMARL v.1/scripts/run_eemarl.py" freeze --approved-on YYYY-MM-DD
  python "EEMARL v.1/scripts/run_eemarl.py" encoders [--train-missing] [--device cuda]
  python "EEMARL v.1/scripts/run_eemarl.py" rl --workers 8 [--device cuda] [--arms ...] [--folds ...] [--seeds ...]
  python "EEMARL v.1/scripts/run_eemarl.py" counterfactual --workers 8
  python "EEMARL v.1/scripts/run_eemarl.py" references --workers 8    # reference policies on the same episodes
  python "EEMARL v.1/scripts/run_eemarl.py" report                # validation-level tables, counts (no test number)
  python "EEMARL v.1/scripts/run_eemarl.py" open-test             # ONCE, after everything above is complete
  python "EEMARL v.1/scripts/run_eemarl.py" all --workers 8       # audit, test, gate, encoders, rl, counterfactual,
                                                                  # references, report (needs `freeze` first)
"""
from __future__ import annotations

import argparse
import datetime
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import get_context
from pathlib import Path

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from eemarl import paths  # noqa: E402

OUT = paths.RESULTS
FREEZE = ROOT / "FREEZE_RESPONSE.json"
FROZEN_DOCS = ("PROTOCOL.md", "METRIC_SPEC.md", "ENVIRONMENT_SPEC.md")


# â”€â”€ freeze â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def frozen_files():
    files = [ROOT / d for d in FROZEN_DOCS]
    for sub in ("eemarl", "scripts", "checks"):
        files += sorted(p for p in (ROOT / sub).rglob("*.py"))
    return files


def current_hashes():
    return {p.relative_to(ROOT).as_posix(): (paths.sha_lf(p) if p.exists() else "missing") for p in frozen_files()}


def require_freeze():
    if not FREEZE.exists():
        raise SystemExit("not frozen: run `freeze` after the tests, smoke run and gate pass")
    old = paths.read_json(FREEZE)["sha256"]
    now = current_hashes()
    changed = sorted(k for k in set(old) | set(now) if old.get(k) != now.get(k))
    if changed:
        raise SystemExit("frozen files changed (a change needs EEMARL v.1.1): " + ", ".join(changed[:8]))


# â”€â”€ stages â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def stage_audit(a):
    r = subprocess.run([sys.executable, str(ROOT / "checks" / "build_manifest.py"), "--check"])
    from eemarl import cells
    fs = cells.folds()
    for f in fs:
        tr, va, te = (set(f[k + "_runs"]) for k in ("train", "val", "test"))
        assert not (tr & va or tr & te or va & te), f["fold"]
    print(f"audit: {len(fs)} folds, train/validation/test disjoint in every fold; D1.0 pinned files verified")
    if r.returncode:
        raise SystemExit("manifest check failed")


def stage_test(a):
    r = subprocess.run([sys.executable, "-W", "ignore", "-m", "unittest", "discover", "-s", str(ROOT / "tests"),
                        "-t", str(ROOT / "tests")], cwd=ROOT / "tests")
    if r.returncode:
        raise SystemExit("unit tests failed")


def _gate_job(fold_id, repeats, joints_limit):
    import torch
    torch.set_num_threads(1)
    from eemarl import cells
    from eemarl.envs import gate
    import itertools
    cfg, rules = cells.config()
    joints = None
    if joints_limit:
        joints = list(itertools.product(range(6), repeat=4))[:joints_limit]
    return gate.gate_fold(cells.fold_by_id(fold_id), cfg, rules, joints, repeats)


def stage_gate(a, out=None, folds=None, repeats=None, joints_limit=None):
    import torch
    torch.set_num_threads(1)                 # the workers use one thread; the recorded software must say so
    from eemarl import cells
    from eemarl.envs import gate
    out = out or OUT / "gate"
    folds = folds or [f["fold"] for f in cells.folds()]
    repeats = repeats or gate.GATE_REPEATS
    per = []
    with ProcessPoolExecutor(max_workers=a.workers, mp_context=get_context("spawn")) as ex:
        futs = {ex.submit(_gate_job, fid, repeats, joints_limit): fid for fid in folds}
        for fu in as_completed(futs):
            per.append(fu.result())
            print(f"  gate fold {futs[fu]} done", flush=True)
    per.sort(key=lambda f: f["fold"])
    crit = gate.criteria(per)
    paths.write_json(out / "GATE.json", {"criteria": crit, "per_fold": per, "repeats": repeats,
                                         "joints_limit": joints_limit, "validation_only": True, "code_sha256": current_hashes(),
                                         "workers": a.workers, "worker_torch_threads": 1,
                                         "software": paths.software()})
    paths.write_json(out / "fixed_joints.json", {f["fold"]: f["fixed_joints"] for f in per})
    print("GATE:", "PASS" if crit["pass"] else "FAIL", {k: v["pass"] for k, v in crit.items() if k.startswith("EG")})
    return crit


def stage_freeze(a):
    if FREEZE.exists():
        raise SystemExit("FREEZE_RESPONSE.json exists: the response study is frozen; a change needs a new version")
    smoke = OUT / 'SMOKE_REPORT.json'
    gate = OUT / 'gate/GATE.json'
    if not smoke.exists() or not paths.read_json(smoke).get('pass'):
        raise SystemExit('run the response smoke stage first')
    if not gate.exists() or not paths.read_json(gate)['criteria']['pass']:
        raise SystemExit('run and review the full response validation gate first')
    if paths.read_json(gate).get('code_sha256') != current_hashes():
        raise SystemExit('gate predates current code; rerun gate')
    paths.write_json(FREEZE, {"protocol": "EEMARL v.1", "approved_on": a.approved_on,
                              "written": datetime.datetime.now().isoformat(timespec="seconds"),
                              "sha256": current_hashes()})
    print(f"frozen {len(current_hashes())} files -> {FREEZE}")


def _selected(a, need_arms=True):
    """--arms / --folds / --seeds, validated: an unknown name is an error, never silently ignored."""
    from eemarl import arms, cells
    all_arms = [x.name for x in arms.MAIN + arms.DIAGNOSTIC]
    all_folds = [f["fold"] for f in cells.folds()]
    bad = sorted(set(a.arms or []) - set(all_arms)) + sorted(set(a.folds or []) - set(all_folds)) \
        + [str(s) for s in a.seeds if s not in range(10)]
    if bad:
        raise SystemExit(f"unknown --arms/--folds/--seeds: {bad}")
    if a.arms and not need_arms:
        raise SystemExit(f"stage {a.stage} has no arms; --arms is not accepted here")
    names = [n for n in all_arms if not a.arms or n in a.arms]
    return names, [f for f in cells.folds() if not a.folds or f["fold"] in a.folds]


def _enc_job(arch, fold_id, seed, device, train_missing):
    from eemarl.device import configure
    configure(device)
    from eemarl import cells
    from eemarl.encoders import registry
    t0 = time.time()
    try:
        from eemarl.encoders import sealed
        fold = cells.fold_by_id(fold_id)
        rec = registry.adopt(arch, fold, seed, device, train_missing=train_missing)   # train + validation only
        sealed.seal(arch, fold, seed, device)                  # afterwards: test logits sealed unread
        return (arch, fold_id, seed, None, time.time() - t0, rec["validation"]["micro_f1"], rec["best_update"])
    except Exception as e:                                  # reported, never hidden
        return (arch, fold_id, seed, f"{type(e).__name__}: {e}", time.time() - t0, None, None)


def stage_encoders(a):
    from eemarl import cells
    from eemarl.encoders import registry
    from eemarl import arms
    names, fs = _selected(a)
    archs = [x for x in registry.ARCHS if not a.arms or x in {arms.get(n).encoder for n in names}]
    if not archs:
        raise SystemExit("the selected arms use no encoder (NoHistory)")
    from eemarl.encoders import sealed
    done_ok = lambda arch, fid, s: registry.complete(arch, fid, s) and sealed.ok(arch, fid, s)
    jobs = [(arch, f["fold"], s) for arch in archs for f in fs for s in a.seeds if not done_ok(arch, f["fold"], s)]
    print(f"encoders: {len(jobs)} to train", flush=True)
    bad, done = [], 0
    with ProcessPoolExecutor(max_workers=a.workers, mp_context=get_context("spawn")) as ex:
        for fu in as_completed([ex.submit(_enc_job, *j, a.device, a.train_missing) for j in jobs]):
            arch, fid, s, err, sec, f1, best = fu.result()
            done += 1
            if err:
                bad.append({"arch": arch, "fold": fid, "seed": s, "error": err})
                print(f"  [{done}/{len(jobs)}] encoder {arch} {fid} s{s}: FAILED {err}", flush=True)
            else:
                print(f"  [{done}/{len(jobs)}] encoder {arch} {fid} s{s}: {sec / 60:.1f} min, "
                      f"best update {best}, validation micro-F1 {f1:.3f}", flush=True)
    total = len(archs) * len(fs) * len(a.seeds)
    have = sum(done_ok(arch, f["fold"], s) for arch in archs for f in fs for s in a.seeds)
    paths.write_json(OUT / "encoders" / "ENCODER_STAGE.json", {
        "selection": {"archs": archs, "folds": [f["fold"] for f in fs], "seeds": a.seeds},
        "expected": total, "recorded": have, "failures": bad[:50], "n_failures": len(bad)})
    print(f"encoders: {have}/{total} recorded, {len(bad)} failures")
    if have < total:
        raise SystemExit("encoder stage incomplete (see results_standalone/encoders/ENCODER_STAGE.json)")


def _rl_job(arm, fold_id, seed, device, threads):
    from eemarl.device import configure
    configure(device, threads)
    from eemarl import cells
    t0 = time.time()
    cells.run_cell(arm, cells.fold_by_id(fold_id), seed, device)
    return arm, fold_id, seed, time.time() - t0


def stage_rl(a):
    require_freeze()
    from eemarl import arms, cells
    gate_ok = (OUT / "gate" / "GATE.json").exists() and paths.read_json(OUT / "gate" / "GATE.json")["criteria"]["pass"]
    if not gate_ok:
        raise SystemExit("the validation gate has not passed: no MARL training (see results/gate/GATE.json)")
    names, fs = _selected(a)
    jobs = [(n, f["fold"], s) for phase in (arms.MAIN, arms.DIAGNOSTIC) for n in [x.name for x in phase]
            if n in names for f in fs for s in a.seeds if not cells.cell_complete(n, f["fold"], s)]
    print(f"rl: {len(jobs)} cells to run", flush=True)
    with ProcessPoolExecutor(max_workers=a.workers, mp_context=get_context("spawn")) as ex:
        for fu in as_completed([ex.submit(_rl_job, *j, a.device, a.threads) for j in jobs]):
            arm, fid, s, sec = fu.result()
            print(f"  cell {arm} {fid} s{s}: {sec / 60:.1f} min", flush=True)


def _cf_job(arm, fold_id, seed, fixed, device):
    from eemarl.device import configure
    configure(device)
    from eemarl import cells
    f = cells.fold_by_id(fold_id)
    cells.run_counterfactuals(arm, f, seed, "val", fixed, device)
    cells.run_counterfactuals(arm, f, seed, "test", fixed, device)
    return arm, fold_id, seed


def stage_counterfactual(a):
    require_freeze()
    from eemarl import arms, cells
    fixed = paths.read_json(OUT / "gate" / "fixed_joints.json")
    names, fs = _selected(a)
    jobs = [(n, f["fold"], s) for n in names for f in fs for s in a.seeds
            if cells.cell_complete(n, f["fold"], s)
            and not cells.counterfactual_complete(n, f["fold"], s)]
    print(f"counterfactual: {len(jobs)} cells", flush=True)
    with ProcessPoolExecutor(max_workers=a.workers, mp_context=get_context("spawn")) as ex:
        for fu in as_completed([ex.submit(_cf_job, n, fid, s, fixed[fid]["E1"], a.device) for n, fid, s in jobs]):
            print("  counterfactual done:", *fu.result(), flush=True)


def _ref_job(fold_id, seed, fixed):
    import torch
    torch.set_num_threads(1)
    from eemarl import cells
    f = cells.fold_by_id(fold_id)
    cells.run_references(f, seed, "val", fixed)
    cells.run_references(f, seed, "test", fixed)
    return fold_id, seed


def stage_references(a):
    require_freeze()
    from eemarl import cells
    fixed = paths.read_json(OUT / "gate" / "fixed_joints.json")
    _, fs = _selected(a, need_arms=False)
    jobs = [(f["fold"], s) for f in fs for s in a.seeds if not cells.references_complete(f["fold"], s)]
    print(f"references: {len(jobs)} (fold, seed) evaluations", flush=True)
    with ProcessPoolExecutor(max_workers=a.workers, mp_context=get_context("spawn")) as ex:
        for fu in as_completed([ex.submit(_ref_job, fid, s, fixed[fid]["E1"]) for fid, s in jobs]):
            fu.result()


def stage_report(a):
    from eemarl.comparisons import report
    report.write_reports(OUT)


def stage_open_test(a):
    require_freeze()
    from eemarl.comparisons import report
    report.open_test(OUT)


def stage_smoke(a):
    from eemarl.device import configure
    configure(a.device)
    from eemarl.comparisons import report
    report.smoke(OUT / "smoke", OUT / "SMOKE_REPORT.json", device=a.device)


def _without_run_time(o):
    if isinstance(o, dict):
        return {k: _without_run_time(v) for k, v in o.items() if k != "seconds"}
    if isinstance(o, list):
        return [_without_run_time(v) for v in o]
    return o


def stage_repeat_check(a):
    """Repeatability on THIS machine: two smoke runs must give the same report apart from run time (bitwise equal
    numbers). Writes REPEATABILITY.json with the software. Run it on the production PC before the first cell.
    Across machines only statistical reproducibility is claimed (PROTOCOL.md, software rule)."""
    from eemarl.device import configure, stack
    configure(a.device)
    from eemarl.comparisons import report
    reps = []
    for _ in range(2):
        report.smoke(OUT / "smoke", OUT / "SMOKE_REPORT.json", device=a.device)
        reps.append(paths.read_json(OUT / "SMOKE_REPORT.json"))
    same = _without_run_time(reps[0]) == _without_run_time(reps[1])
    paths.write_json(OUT / "REPEATABILITY.json", {
        "checked": datetime.datetime.now().isoformat(timespec="seconds"), "software": paths.software(),
        "stack": stack(a.device), "pass": bool(same and all(r["pass"] for r in reps)),
        "smoke_pass": [bool(r["pass"]) for r in reps], "identical_apart_from_run_time": same,
        "meaning": "bitwise repeatability on this machine and software stack only; not a cross-machine claim"})
    print("REPEATABILITY:", "PASS" if same else "FAIL", "->", OUT / "REPEATABILITY.json")
    if not same:
        raise SystemExit("two smoke runs on this machine differ: do not start production cells here")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["audit", "test", "smoke", "repeat-check", "gate", "freeze", "encoders", "rl",
                                      "counterfactual", "references", "report", "open-test", "all"])
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--threads", type=int, default=1)
    ap.add_argument("--device", default="cuda", choices=["cpu", "cuda"])
    ap.add_argument("--arms", nargs="+")
    ap.add_argument("--folds", nargs="+")
    ap.add_argument("--seeds", nargs="+", type=int, default=list(range(10)))
    ap.add_argument("--train-missing", action="store_true")
    ap.add_argument("--approved-on")
    a = ap.parse_args()
    from eemarl.device import NEURAL_STAGES, PRODUCTION_STAGES, configure, lock_stack, preflight
    if a.workers is None:
        a.workers = 1 if a.device == "cuda" and a.stage in NEURAL_STAGES else max(1, (os.cpu_count() or 2) // 2)
    if a.workers < 1:
        ap.error("--workers must be positive")
    if a.stage in NEURAL_STAGES:
        try:
            info = preflight(a.device)
        except RuntimeError as exc:
            raise SystemExit(str(exc))
        print("Compute device:", info, flush=True)
        paths.write_json(OUT / "DEVICE_CHECK.json", info)
        configure(a.device, a.threads)
    if a.stage in PRODUCTION_STAGES:
        lock_stack(OUT, a.device, a.stage, paths.write_json, paths.read_json)

    stages = {"audit": stage_audit, "test": stage_test, "smoke": stage_smoke, "repeat-check": stage_repeat_check,
              "gate": stage_gate,
              "freeze": stage_freeze, "encoders": stage_encoders, "rl": stage_rl,
              "counterfactual": stage_counterfactual, "references": stage_references, "report": stage_report,
              "open-test": stage_open_test}
    if a.stage == "freeze" and not a.approved_on:
        raise SystemExit("freeze needs --approved-on YYYY-MM-DD")
    if a.stage == "all":
        for s in ("audit", "test"):
            stages[s](a)
        if not (OUT / "gate" / "GATE.json").exists():
            stage_gate(a)
        for s in ("encoders", "rl", "counterfactual", "references", "report"):
            stages[s](a)
        print("ALL STAGES DONE (test still sealed). Run `open-test` once, deliberately.")
        return
    stages[a.stage](a)


if __name__ == "__main__":
    main()
