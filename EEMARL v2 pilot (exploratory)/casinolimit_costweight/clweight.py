# -*- coding: utf-8 -*-
"""Command line of the CasinoLimit cost-weight variant (EXPLORATORY; see cw_core.py and README.md).

  check     --device cpu|cuda       the change is exactly W x the frozen cost factor in training; evaluation, checks
                                    and references are untouched; a tiny cell runs (smoke sandbox: select runs only)
  train     --device cuda --workers 12
                                    150 training cells (3 arms x CL1-CL5 x seeds 10-19) with the cost weight; training
                                    and select runs only; the transfer run's encoders
  status                            how many cells and evaluations are complete
  open      --device cuda --workers 12 --confirm-open OPEN-CL-COSTWEIGHT
                                    after every cell is complete, on the study owner's word: evaluates every cell and
                                    the references on the (already opened) CasinoLimit held-out runs, then summary
  summary                           -> results/COSTWEIGHT.json and .md (decision rule of CRITERIA_CL.json + the
                                    transfer run side by side; all of it exploratory)
  verify    [--results-only]        everything is complete and the summary recomputes

Runs on the computer that holds the transfer run's encoders (PC 1); results/CW_HOST.json refuses a second one.
"""
from __future__ import annotations

import cw_core as W  # first: the CasinoLimit wiring + the cost weight

import argparse  # noqa: E402
import collections  # noqa: E402
import platform  # noqa: E402
import shutil  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import cltransfer as CLT  # noqa: E402  (orchestration helpers of the transfer run; its numbers code is ct_core)

K, TC, CF, MC, PL, DEV, paths = W.K, CLT.TC, CLT.CF, CLT.MC, CLT.PL, CLT.DEV, CLT.paths
ROOT = W.ROOT
OPEN_WORD = "OPEN-CL-COSTWEIGHT"
SUMMARY = ROOT / "COSTWEIGHT.json"
TRANSFER_SUMMARY = W.TRANSFER / "results" / "CASINOLIMIT.json"
CHECK = paths.RESULTS / "casinolimit_costweight_check"


def design(extra=None):
    return K.design_of(W.design(extra))


def _job(j):
    """A worker unit; importing this module applied the cost weight in the worker process."""
    if W.TT.progress is not W._weighted_progress:
        return "failed", f"FAILED {j['name']}: the cost weight is not active in this worker"
    return CLT._job(j)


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
    report("status", f"{label}: {len(jobs)} jobs, device {a.device}, workers {a.workers}, cost weight {W.W}")
    for j in jobs:
        j["root"] = str(root)
    if a.workers <= 1:
        for j in jobs:
            report(*_job(j))
    else:
        names = [j["name"] for j in jobs]
        PL.run_jobs(jobs, "clweight:_job", a.workers, report, names=names,
                    heartbeat_of=lambda i: CLT.heartbeat(root, names[i]), status_every=a.status_every,
                    extra_paths=[str(W.HERE), str(W.TRANSFER)])
    if W.code_sha() != design()["cost_weight_code"] or K.code_sha() != design()["casinolimit"]["code"]:
        raise SystemExit("the code changed while the jobs ran")
    report("status", f"{label} finished: {dict(tally)}")
    return 1 if tally["failed"] else 0


def host_guard(start=False):
    p, me = ROOT / "CW_HOST.json", platform.node()
    if p.exists():
        host = paths.read_json(p)["host"]
        if host != me:
            raise SystemExit(f"the cost-weight variant was started on {host}: run its steps there (this is {me})")
    elif start:
        paths.write_json(p, {"host": me, "written": time.strftime("%Y-%m-%dT%H:%M:%S")})
    else:
        raise SystemExit("the cost-weight variant has not started on this computer: run `python clweight.py train`")


def train_statuses(stack, encoder_here=True, root=ROOT, d=None):
    d = d or design()
    return {c: weighted_status(c, root, d, stack, encoder_here) for c in K.plan()}


def weighted_status(c, root, d, stack=None, encoder_here=True):
    """The transfer's cell status, and the cell's recorded design must carry this cost weight and this code (the
    frozen cell identity does not include design keys it does not know)."""
    st = K.train_status(*c, root, d, require_actor=encoder_here, stack=stack, encoder_here=encoder_here)
    if st != "complete":
        return st
    r = paths.read_json(TC.cell_dir(*c, root) / "result.json")["design"]
    if r.get("cost_weight") != d["cost_weight"] or r.get("cost_weight_code") != d["cost_weight_code"]:
        return "invalid: trained with another cost weight or other variant code"
    return st


# ── commands ────────────────────────────────────────────────────────────────────────────────────────────────
def cmd_check(a):
    """Local checks; the tiny cells run in the smoke sandbox (select runs only) in a temporary folder."""
    fails = []
    frozen = W._FROZEN_PROGRESS
    for ticks, budget in ((0, 1000), (100, 1000), (250, 1000), (500, 1000), (900, 1000)):
        if abs(W.TT.progress(ticks, budget) - W.W * frozen(ticks, budget)) > 1e-12:
            fails.append(f"cost factor at {ticks}/{budget} is not W x frozen")
    if K.TT.entropy_coefficient.__module__ != "mf_train" or K.TT.entropy_coefficient is not sys.modules["mf_train"].entropy_coefficient:
        fails.append("the entropy schedule is not the frozen one")
    if abs(sys.modules["mf_train"].progress(250, 1000) - frozen(250, 1000)) > 1e-12:
        fails.append("the frozen progress (entropy schedule, ramp) was changed")
    cfg, _ = K.CS.cells.config()
    ad = CF.FrontAdapter(cfg, CF.world(CF.PRIMARY), None)
    base = [0.0, 0.1, 0.5, 0.1, 0.1, 0.5]
    if [round(float(x), 6) for x in ad.env.costs] != base:
        fails.append(f"evaluation costs are not the real ones: {ad.env.costs}")
    CLT.sandbox(True)
    DEV.configure(a.device, CLT.threads())
    out = CHECK / f"run_{a.device}"
    shutil.rmtree(out, ignore_errors=True)
    enc = str(CHECK / "enc" / a.device)
    K.CS.X.ensure("CL1", 10, a.device, enc, max_updates=64)
    tiny = {"budget": 192, "hp_test": TC.TINY_HP, "select_bundles": 4, "score_bundles": 8, "enc_home": enc}
    c = ("MAPPO_CF_silent", K.TUNED["MAPPO_CF_silent"], "CL1", 10)
    rw = CLT.retry_locks(lambda: K.train_cell(*c, a.device, out / "weighted", design(tiny)))
    W.TT.progress = W._FROZEN_PROGRESS                    # the same tiny cell with the frozen cost factor
    try:
        r1 = CLT.retry_locks(lambda: K.train_cell(*c, a.device, out / "frozen", K.design_of(tiny)))
    finally:
        W.TT.progress = W._weighted_progress
    cw = [x["cost_factor"] for x in rw["diagnostics"]]
    c1 = [x["cost_factor"] for x in r1["diagnostics"]]
    if not cw or any(abs(x - W.W * y) > 1e-12 for x, y in zip(cw, c1)) or len(cw) != len(c1):
        fails.append(f"training cost factors {cw} are not W x {c1}")
    if not MC.close(rw["untrained"], r1["untrained"]):
        fails.append("the untrained check differs: checks must use the real costs")
    if weighted_status(c, out / "frozen", design(tiny), MC.run_stack(a.device)) == "complete":
        fails.append("a cell trained with the frozen cost factor passes as a weighted cell")
    if W.W != 1.0 and rw["actor_pt_sha256"] == r1["actor_pt_sha256"] and any(y > 0 for y in c1):
        fails.append("the cost weight did not change training")
    st = weighted_status(c, out / "weighted", design(tiny), MC.run_stack(a.device))
    if st != "complete":
        fails.append(f"weighted tiny cell status: {st}")
    print(f"cost weight W = {W.W}; tiny cell cost factors: weighted {[round(x, 3) for x in cw]}, frozen "
          f"{[round(x, 3) for x in c1]}")
    CLT.sandbox(False)
    print("CHECK " + ("PASS" if not fails else "FAIL"))
    for f in fails:
        print("  FAIL:", f)
    return 1 if fails else 0


def cmd_train(a):
    CLT.refuse_sandbox()
    CLT.require_freeze()
    K.tuned_from_file()
    host_guard(start=True)
    d = design()
    miss = [f"{f}/s{s}" for f, s in K.pairs() if TC.encoder_record(f, s, d) is None]
    if miss:
        raise SystemExit(f"{len(miss)} transfer encoders missing on this computer (e.g. {miss[:3]}): run on PC 1")
    with PL.single_writer(ROOT / "run.lock"):
        DEV.configure(a.device, CLT.threads())
        DEV.preflight(a.device)
        CLT.lock_stack(a.device, ROOT)
        jobs = [{"kind": "train", "name": f"train {TC.name_of(*c)}", "arm": c[0], "config": c[1], "fold": c[2],
                 "seed": c[3], "device": a.device, "design": d} for c in K.plan()]
        return run_jobs(a, jobs, "train", ROOT)


def cmd_open(a):
    if a.confirm_open != OPEN_WORD:
        raise SystemExit(f"This evaluates on the CasinoLimit held-out runs (already opened once by the transfer run). "
                         f"It needs the study owner's word: --confirm-open {OPEN_WORD}")
    CLT.refuse_sandbox()
    CLT.require_freeze()
    host_guard()
    d = design()
    with PL.single_writer(ROOT / "run.lock"):
        DEV.configure(a.device, CLT.threads())
        st = train_statuses(CLT.locked_stack(ROOT))
        if set(st.values()) != {"complete"}:
            n = collections.Counter(v if v in ("complete", "missing") else "invalid" for v in st.values())
            raise SystemExit(f"refused: every training cell must be complete first ({dict(n)})")
        if not (ROOT / K.OPENED).exists():
            paths.write_json(ROOT / K.OPENED, {"opened": time.strftime("%Y-%m-%dT%H:%M:%S"), "cells": len(st),
                                               "cost_weight": W.W, "label": W.LABEL})
        bad = run_jobs(a, CLT.eval_jobs(a, ROOT, d), "heldout", ROOT)
    return bad or cmd_summary(a)


def compute(root=ROOT, encoder_here=True):
    s = K.compute(root, encoder_here=encoder_here, design=design())
    s["label"] = W.LABEL
    s["variant"] = {"version": W.VERSION, "cost_weight": W.W, "code": W.code_sha(),
                    "chosen_weight_sha256": W.sha_lf(W.CHOSEN)}
    if TRANSFER_SUMMARY.exists():
        t = paths.read_json(TRANSFER_SUMMARY)
        s["transfer_W1"] = {"decision": [{k: e[k] for k in ("metric", "mean", "low", "high", "pass")}
                                         for e in t["decision"]["endpoints"]],
                            "primary": t["descriptive"][K.PRIMARY]["arms"],
                            "best_fixed": t["descriptive"][K.PRIMARY]["references"]["best_fixed"]}
    return paths._clean(s)


def markdown(s):
    text = K.markdown(s).split("\n")
    text[0] = f"# CasinoLimit cost-weight variant, W = {s['variant']['cost_weight']} ({s['variant']['version']})"
    text[2] = s["label"] + ". Only change against the transfer run: training costs x W; evaluation uses real costs."
    out = text
    t = s.get("transfer_W1")
    if t:
        f = lambda v, d=3: "-" if v is None else f"{v:.{d}f}"
        out += ["## Side by side with the transfer run (W = 1), primary, descriptive", "",
                "| arm | E1 W=1 | E1 W | depth W=1 | depth W | cost/engaged W=1 | cost/engaged W |", "|---|---|---|---|---|---|---|"]
        now = s["descriptive"][K.PRIMARY]["arms"]
        for a, r in now.items():
            o = t["primary"].get(a, {})
            out.append(f"| {a} | {f(o.get('E1'))} | {f(r['E1'])} | {f(o.get('depth'))} | {f(r['depth'])} | "
                       f"{f(o.get('cost_per_engaged'))} | {f(r['cost_per_engaged'])} |")
        bf = t["best_fixed"]
        out += [f"| best_fixed (same in both) | {f(bf['E1'])} | - | {f(bf['depth'])} | - | {f(bf['cost_per_engaged'])} | - |",
                "", "Transfer-run decision (W = 1): " + ", ".join(
                    f"{e['metric']} {e['mean']:+.3f} {'PASS' if e['pass'] else 'FAIL'}" for e in t["decision"]), ""]
    return "\n".join(out).rstrip("\n") + "\n"


def cmd_summary(a):
    CLT.refuse_sandbox()
    host_guard()
    s = compute()
    paths.write_json(SUMMARY, s)
    text = markdown(s)
    (ROOT / "COSTWEIGHT.md").write_text(text, encoding="utf-8", newline="\n")
    print(text)
    return 0


def cmd_status(a):
    print(f"cost weight W = {W.W}")
    st = train_statuses(CLT.locked_stack(ROOT))
    print("training cells:", dict(collections.Counter(v if v in ("complete", "missing") else "invalid"
                                                      for v in st.values())), "of", len(st))
    print("held-out:", "evaluated" if (ROOT / K.OPENED).exists() else "not evaluated")
    return 0


def cmd_verify(a):
    CLT.refuse_sandbox()
    bad = []
    if not a.results_only:
        host_guard()
    stack = None if a.results_only else CLT.locked_stack(ROOT)
    st = train_statuses(stack, encoder_here=not a.results_only)
    print(f"cost weight W = {W.W}; training cells: {sum(v == 'complete' for v in st.values())} complete of {len(st)}")
    bad += [f"{TC.name_of(*c)}: {v}" for c, v in st.items() if v != "complete"]
    for c in K.plan():
        p = TC.cell_dir(*c, ROOT) / "result.json"
        if p.exists():
            r = paths.read_json(p)
            if r["design"].get("cost_weight") != W.W:
                bad.append(f"{TC.name_of(*c)}: trained with cost weight {r['design'].get('cost_weight')}")
    if (ROOT / K.OPENED).exists():
        ev, ref, b = K.load(ROOT, encoder_here=not a.results_only, design=design())
        print(f"held-out evaluations: {len(ev)} of {len(K.plan())}; references: {len(ref)} of {len(K.pairs())}")
        bad += b
        if not b:
            want = compute(encoder_here=not a.results_only)
            if not SUMMARY.exists() or not MC.close(paths.read_json(SUMMARY), want):
                bad.append("COSTWEIGHT.json missing or differs from a recomputation")
            elif (ROOT / "COSTWEIGHT.md").read_text(encoding="utf-8") != markdown(want):
                bad.append("COSTWEIGHT.md differs from COSTWEIGHT.json")
    else:
        print("held-out: not evaluated yet")
    print("VERIFY " + ("PASS" if not bad else "FAIL"))
    for b in bad[:40]:
        print("  FAIL:", b)
    return 1 if bad else 0


COMMANDS = {"check": cmd_check, "train": cmd_train, "status": cmd_status, "open": cmd_open, "summary": cmd_summary,
            "verify": cmd_verify}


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
