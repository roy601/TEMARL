# -*- coding: utf-8 -*-
"""Command line of the P1 study (steps 1, 2 and 5). ORCHESTRATION ONLY: nothing here decides a number.
No command reads a fold's evaluation (held-out) runs: steps 1, 2 and 5 use training and select runs only.

  selftest                               every check in test_p1.py, in parallel processes
  smoke          --device cuda           tiny versions of steps 1, 2 and 5 and interrupt/resume, temporary folder
  diagnose       --workers 12            step 1: the 400 multi-front actors + the privileged rule, fresh select bundles
  pilot-encoders --device cuda --workers 4    step 5: history encoders of MF1/MF4 for development seeds 100-102
  probes         --workers 12 [--part pilot|production|both]   step 2: goal probes and their gate (the 6
                                         pilot encoders decide; the 50 multi-front encoders: information only)
  pilot          --device cuda --workers 12   step 5: the pilot cells (G variants only if the gate keeps step 2)
  pilot-summary                          step 5: the pre-written selection rule -> results/pilot/PILOT_DECISION.*
  teacher-smoke  --device cuda           pilot 2: tiny teacher cells, interrupt/resume and the rule, temporary folder
  teacher        --device cuda --workers 4    pilot 2: the 24 goal-answer teacher cells (MAPPO_CF, MAPPO_CF_T,
                                         IPPO, IPPO_T x MF1/MF4 x seeds 100-102) on the step 5 pilot encoders
  teacher-summary                        pilot 2: the pre-written rule -> results/teacher/TEACHER_DECISION.*
  verify                                 every pilot cell (and every teacher cell, once started) complete and valid

Two computers: the pilot (Run-Pilot.ps1: pilot-encoders, probes --part pilot, pilot, pilot-summary) belongs to ONE
computer (results/pilot/PILOT_HOST.json refuses another); step 1 and the multi-front probes (Run-Step1.ps1) need
the multi-front actors and encoders, which exist only on PC 1. The two parts write different folders. The teacher
pilot (Run-Teacher.ps1) needs the pilot encoders, so it runs on the pilot computer; results/teacher/TEACHER_HOST.json
refuses a second one.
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

START = Path.cwd()
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import p1_common as P  # noqa: E402  first: sys.path, stream count, working folder
import goal_probe as GP  # noqa: E402
import mf_cell as MC  # noqa: E402
import mf_encoders as X  # noqa: E402
import mf_evaluate as EV  # noqa: E402
import mf_folds as MF  # noqa: E402
import p1_cell as CL  # noqa: E402
import p1_diagnose as DG  # noqa: E402
import p1_teacher as TT  # noqa: E402
import p1_teacher_cell as TC  # noqa: E402
import p1_train as PT  # noqa: E402
import pool as PL  # noqa: E402
from eemarl import device as DEV  # noqa: E402

paths = P.paths
SMOKE = paths.RESULTS / "p1_smoke"
GATE = GP.PROBES / "GATE.json"
PROD_PROBES = P.RESULTS / "probes_production"
G_ARMS = ("MAPPO_CF_G", "MAPPO_CF_GP")


def threads():
    return int(os.environ.get("PILOT_THREADS", "1"))


def heartbeat(root, name):
    return Path(root) / "heartbeat" / (name.replace("/", "_").replace(" ", "_") + ".json")


def _job(j):
    """One unit of work in a worker process. j: dict with 'kind' in encoder | probe | diagnose | train | teacher."""
    kind = j["kind"]
    DEV.configure(j.get("device", "cpu"), threads())
    name = j["name"]
    hb = lambda **kw: PL.try_write_heartbeat(heartbeat(j["root"], name), cell=name, **kw)
    t0 = time.time()
    try:
        if kind == "encoder":
            with PL.single_writer(X.roots(j["home"])[1] / "locks" / f"{j['fold']}_s{j['seed']}.lock"):
                rec, new = X.ensure(j["fold"], j["seed"], j["device"], j["home"])
            if not CL.full_encoder(rec):
                return "failed", f"FAILED {name}: not trained with the full update cap"
            return ("done" if new else "skip"), f"{name}: {'trained' if new else 'present'}, select micro-F1 " \
                                                f"{rec['validation']['micro_f1']:.3f} ({time.time() - t0:.0f}s)"
        if kind == "probe":
            cfg, _ = P.cells.config()
            pr, new = GP.ensure(j["fold"], j["seed"], cfg, j["home"], Path(j["out"]))
            g = pr["gate"]
            return ("done" if new else "skip"), (f"{name}: AUC {g['auc_probe']:.3f} (time only {g['auc_time_only']:.3f}), "
                                                 f"first-goal AUC {g['first_goal_auc']:.3f} -> gate {'PASS' if g['passed'] else 'fail'}")
        if kind == "diagnose":
            out = Path(j["out"]) / f"{j['fold']}_s{j['seed']}.json"
            if out.exists() and paths.read_json(out).get("code") == P.code_identity() and j.get("skip_done", True):
                return "skip", f"skip (present) {name}"
            hb(phase="diagnose", update=None)
            r = DG.diagnose_pair(j["fold"], j["seed"], tuple(j["arms"]), Path(j["mf_root"]), j.get("mf_design"), Path(j["out"]))
            p1 = {a: round(v["P1"], 3) for a, v in r["results"].items() if a in ("MAPPO_CF", "IPPO", DG.RULE)}
            return "done", f"done {name}: P1 {p1} ({time.time() - t0:.0f}s)"
        arm, fold, seed, root, design = j["arm"], j["fold"], j["seed"], j["root"], j["design"]
        if kind == "teacher":
            with PL.single_writer(TC.cell_dir(arm, fold, seed, root) / "resume" / "writer.lock"):
                st = TC.cell_status(arm, fold, seed, root, design, require_actor=True, stack=locked_stack(root))
                if st == "complete":
                    return "skip", f"skip (complete) {name}"
                r = TC.run_cell(arm, fold, seed, j["device"], root, design, heartbeat=hb)
                dmz = r["goal_answers"]["DMZ"]
                best = "-" if dmz["executed_best"] is None else f"{dmz['executed_best']:.2f}"
                return "done", (f"done {name}: P1 {EV.value(r['score'], 'P1'):.3f}, E1 {EV.value(r['score'], 'E1'):.2f}, "
                                f"DMZ goal answers best {best}, best update {r['best_update']} ({r['wall_seconds']:.0f}s)"
                                + ("" if st == "missing" else f" [re-run, was {st}]"))
        with PL.single_writer(CL.cell_dir(arm, fold, seed, root) / "resume" / "writer.lock"):
            st = CL.cell_status(arm, fold, seed, root, design, require_actor=True, stack=locked_stack(root))
            if st == "complete":
                return "skip", f"skip (complete) {name}"
            r = CL.run_cell(arm, fold, seed, j["device"], root, design, heartbeat=hb)
            ok = EV.value(r["selected"], "E1") > EV.value(r["untrained"], "E1")
            return "done", (f"done {name}: learned {ok}, best update {r['best_update']}, final penalty "
                            f"{r['final_penalty']:.2f} ({r['wall_seconds']:.0f}s)" + ("" if st == "missing" else f" [re-run, was {st}]"))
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
        PL.run_jobs(jobs, "p1:_job", a.workers, report, names=names,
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


# ── step 1 ───────────────────────────────────────────────────────────────────────────────────────────────
def cmd_diagnose(a):
    arms = list(MC.ARM_NAMES)
    have = sum((MC.cell_dir(x, f, s, P.MF_RESULTS) / "actor.pt").exists() for x in arms for f in MC.FOLDS for s in MC.SEEDS)
    need = len(arms) * len(MC.FOLDS) * len(MC.SEEDS)
    if have < need:                                   # PC 1 only: the actor.pt files are not in git
        raise SystemExit(f"step 1 needs the {need} multi-front actor.pt files; this computer has {have}. "
                         "Run step 1 on PC 1 (Run-Step1.ps1).")
    jobs = [{"kind": "diagnose", "name": f"diagnose {f}/s{s}", "fold": f, "seed": int(s), "arms": arms,
             "mf_root": str(P.MF_RESULTS), "out": str(DG.OUT)} for s in MC.SEEDS for f in MC.FOLDS]
    bad = run_jobs(a, jobs, "diagnose", DG.OUT)
    if bad:
        return bad
    s = DG.summarise_all(DG.OUT)
    print((DG.OUT / "SUMMARY.md").read_text(encoding="utf-8"))
    return 0 if len(s["pairs"]) == len(jobs) else 1


# ── step 2 ───────────────────────────────────────────────────────────────────────────────────────────────
def pilot_home():
    return CL.enc_home(CL.design_of())


def pilot_host_guard():
    """The pilot's encoders, probes and cells must come from one computer: refuse to mix two."""
    p, me = CL.ROOT / "PILOT_HOST.json", platform.node()
    if p.exists():
        host = paths.read_json(p)["host"]
        if host != me:
            raise SystemExit(f"this pilot was started on {host}: run its steps there (this computer is {me})")
    else:
        paths.write_json(p, {"host": me, "written": time.strftime("%Y-%m-%dT%H:%M:%S")})


def cmd_pilot_encoders(a):
    pilot_host_guard()
    jobs = [{"kind": "encoder", "name": f"encoder {f}/s{s}", "fold": f, "seed": int(s), "device": a.device,
             "home": pilot_home()} for s in P.DEV_SEEDS for f in P.PILOT_FOLDS]
    return run_jobs(a, jobs, "pilot_encoders", CL.ROOT)


_row = lambda p: {"fold": p["fold"], "seed": p["seed"], **p["gate"]}


def gate_report(cfg):
    """The step 2 decision from the 6 pilot probes -> results/probes/GATE.json (written by the pilot computer only)."""
    pilot = [GP.load(f, s, cfg, pilot_home(), GP.PROBES) for f in P.PILOT_FOLDS for s in P.DEV_SEEDS]
    out = {"pilot": [_row(p) for p in pilot if p], "pilot_missing": sum(p is None for p in pilot),
           "pilot_passed": sum(bool(p and p["gate"]["passed"]) for p in pilot), "needed": 4,
           "step2_kept": None if any(p is None for p in pilot) else GP.step2_kept(pilot),
           "gate": GP.GATE, "host": platform.node(), "code": P.code_identity()}
    paths.write_json(GATE, out)
    return out


def production_report(cfg):
    """The 50 multi-front probes, information only -> results/probes_production/SUMMARY.json (PC 1 only)."""
    prod = [GP.load(f, s, cfg, None, PROD_PROBES) for f in MC.FOLDS for s in MC.SEEDS]
    out = {"passed": sum(bool(p and p["gate"]["passed"]) for p in prod), "present": sum(p is not None for p in prod),
           "of": len(prod), "cells": [_row(p) for p in prod if p], "gate": GP.GATE, "host": platform.node(),
           "code": P.code_identity()}
    paths.write_json(PROD_PROBES / "SUMMARY.json", out)
    return out


def cmd_probes(a):
    cfg, _ = P.cells.config()
    bad = 0
    if a.part in ("pilot", "both"):
        pilot_host_guard()
        jobs = [{"kind": "probe", "name": f"probe pilot {f}/s{s}", "fold": f, "seed": int(s), "home": pilot_home(),
                 "out": str(GP.PROBES)} for s in P.DEV_SEEDS for f in P.PILOT_FOLDS]
        bad = run_jobs(a, jobs, "probes_pilot", GP.PROBES)
        g = gate_report(cfg)
        print(f"GATE: {g['pilot_passed']} of {len(jobs)} pilot encoders pass (need {g['needed']}) -> step 2 "
              f"{'KEPT' if g['step2_kept'] else 'DROPPED' if g['step2_kept'] is False else 'UNDECIDED (probes missing)'}")
        bad = bad or (0 if g["step2_kept"] is not None else 1)
    if a.part in ("production", "both"):              # information only: a failure here never stops the pilot
        prod = [{"kind": "probe", "name": f"probe multifront {f}/s{s}", "fold": f, "seed": int(s), "home": None,
                 "out": str(PROD_PROBES)} for s in MC.SEEDS for f in MC.FOLDS]
        if run_jobs(a, prod, "probes_multifront", PROD_PROBES):
            print("WARNING: some multi-front probes failed (information only; the pilot does not use them)")
        r = production_report(cfg)
        print(f"multi-front encoders (information only): {r['passed']} of {r['present']} present pass (of {r['of']})")
    return bad


# ── step 5 ───────────────────────────────────────────────────────────────────────────────────────────────
def pilot_arms(cfg, results_only=False):
    """Pilot variants: the G variants only if the gate keeps step 2. results_only: the stored probe files are used
    as they are (a computer without the pilot encoders cannot check that they belong to them)."""
    if results_only:
        probes = [paths.read_json(GP.path_of(f, s, GP.PROBES)) if GP.path_of(f, s, GP.PROBES).exists() else None
                  for f in P.PILOT_FOLDS for s in P.DEV_SEEDS]
    else:
        probes = [GP.load(f, s, cfg, pilot_home(), GP.PROBES) for f in P.PILOT_FOLDS for s in P.DEV_SEEDS]
    if any(p is None for p in probes):
        raise SystemExit("the 6 pilot probes are missing or belong to other encoders: run `python p1.py probes` first")
    kept = GP.step2_kept(probes)
    return [x for x in PT.PILOT_ARMS if kept or x not in G_ARMS], kept


def pilot_cells(arms):
    return CL.plan(arms, P.PILOT_FOLDS, P.DEV_SEEDS)


def cmd_pilot(a):
    pilot_host_guard()
    cfg, _ = P.cells.config()
    arms, kept = pilot_arms(cfg)
    print(f"step 2 {'kept' if kept else 'dropped'} by the gate; pilot variants: {', '.join(arms)}")
    root, design = CL.ROOT, CL.design_of()
    with PL.single_writer(root / "run.lock"):
        DEV.configure(a.device, threads())
        DEV.preflight(a.device)
        lock_stack(a.device, root)
        jobs = [{"kind": "train", "name": f"train {CL.name_of(*c)}", "arm": c[0], "fold": c[1], "seed": c[2],
                 "device": a.device, "design": design} for c in pilot_cells(arms)]
        return run_jobs(a, jobs, "pilot", root)


def scores_of(arms, root=None, design=None, folds=None, seeds=None, stack=None, encoder_here=True):
    root, folds, seeds = root or CL.ROOT, folds or P.PILOT_FOLDS, seeds or P.DEV_SEEDS
    out, bad = {}, []
    for c in CL.plan(arms, folds, seeds):
        st = CL.cell_status(*c, root, design, stack=stack, encoder_here=encoder_here)
        if st != "complete":
            bad.append(f"{CL.name_of(*c)}: {st}")
            continue
        r = paths.read_json(CL.cell_dir(*c, root) / "result.json")
        out[c] = {"E1": EV.value(r["score"], "E1"), "P1": EV.value(r["score"], "P1"),
                  "select_E1": EV.value(r["selected"], "E1"), "select_P1": EV.value(r["selected"], "P1"),
                  "best_update": r["best_update"], "final_penalty": r["final_penalty"]}
    return out, bad


def decision_markdown(dec, scores):
    lines = ["# Step 5 pilot decision (development data: select runs of MF1 and MF4, seeds 100-102)", "",
             f"Base MAPPO_CF: mean P1 {dec['base_mean_P1']:.3f}, mean E1 {dec['base_mean_E1']:.2f} (240 fresh select bundles per cell).",
             f"Rule (PROTOCOL step 5, written before the pilot): mean dP1 >= {dec['rule']['min_mean_dP1']}, mean E1 >= "
             f"{dec['rule']['min_e1_ratio']} x base, dP1 > 0 in >= {dec['rule']['min_pairs_positive']} of {len(dec['pairs'])} pairs; "
             f"largest mean dP1, ties within {dec['rule']['tie']} -> earlier in {', '.join(dec['order'])}.", "",
             "| variant | mean dP1 | pairs dP1 > 0 | mean E1 | E1 ratio | qualifies |", "|---|---|---|---|---|---|"]
    for v, r in dec["variants"].items():
        ratio = "-" if r["E1_ratio"] is None else f"{r['E1_ratio']:.3f}"
        lines.append(f"| {v} | {r['mean_dP1']:+.3f} | {r['pairs_positive']}/{r['pairs']} | {r['mean_E1']:.2f} | "
                     f"{ratio} | {'yes' if r['qualifies'] else 'no'} |")
    lines += ["", f"**Chosen: {dec['chosen']}**" if dec["chosen"] else "**No variant qualifies: the main run is not recommended.**",
              "", "Per cell (score bundles; select = the 120 checkpoint bundles):", "",
              "| cell | P1 | E1 | select P1 | select E1 | best update | final penalty |", "|---|---|---|---|---|---|---|"]
    for c, s in sorted(scores.items()):
        lines.append(f"| {CL.name_of(*c)} | {s['P1']:.3f} | {s['E1']:.2f} | {s['select_P1']:.3f} | {s['select_E1']:.2f} | "
                     f"{s['best_update']} | {s['final_penalty']:.2f} |")
    return "\n".join(lines) + "\n"


def cmd_pilot_summary(a):
    pilot_host_guard()
    cfg, _ = P.cells.config()
    arms, kept = pilot_arms(cfg)
    scores, bad = scores_of(arms, stack=locked_stack(CL.ROOT))
    if bad:
        print("PILOT SUMMARY REFUSED: every pilot cell must be complete first")
        for b in bad[:30]:
            print("  ", b)
        return 1
    dec = CL.decide(scores, [x for x in arms if x != CL.BASE], [(f, s) for f in P.PILOT_FOLDS for s in P.DEV_SEEDS])
    dec.update({"step2_kept": kept, "code": P.code_identity(), "protocol_sha256": P.protocol_sha(),
                "written": time.strftime("%Y-%m-%dT%H:%M:%S")})
    paths.write_json(CL.ROOT / "PILOT_DECISION.json", dec)
    md = decision_markdown(dec, scores)
    (CL.ROOT / "PILOT_DECISION.md").write_text(md, encoding="utf-8")
    print(md)
    return 0


# ── pilot 2: the goal-answer teacher ─────────────────────────────────────────────────────────────────────
def teacher_host_guard(start=False):
    """The teacher cells must come from one computer: refuse to mix two. Only `teacher` may name the computer."""
    p, me = TC.ROOT / "TEACHER_HOST.json", platform.node()
    if p.exists():
        host = paths.read_json(p)["host"]
        if host != me:
            raise SystemExit(f"the teacher pilot was started on {host}: run its steps there (this computer is {me})")
    elif start:
        paths.write_json(p, {"host": me, "written": time.strftime("%Y-%m-%dT%H:%M:%S")})
    else:
        raise SystemExit("the teacher pilot has not started on this computer: run `python p1.py teacher` first")


def teacher_started():
    return (TC.ROOT / "TEACHER_HOST.json").exists() or (TC.ROOT / "cells").exists()


def teacher_cells(folds=None, seeds=None):
    return TC.plan(TT.PILOT_ARMS, folds or P.PILOT_FOLDS, seeds or P.DEV_SEEDS)


def cmd_teacher(a):
    d = TC.design_of()
    missing = [f"{f}/s{s}" for f in P.PILOT_FOLDS for s in P.DEV_SEEDS if CL.encoder_record(f, s, d) is None]
    if missing:                                      # checked before the computer is named in TEACHER_HOST.json
        raise SystemExit(f"pilot encoders {', '.join(missing)} are not on this computer: the teacher pilot runs on the "
                         "pilot computer (Run-Teacher.ps1 trains or finds them with pilot-encoders first)")
    teacher_host_guard(start=True)
    root = TC.ROOT
    with PL.single_writer(root / "run.lock"):
        DEV.configure(a.device, threads())
        DEV.preflight(a.device)
        lock_stack(a.device, root)
        jobs = [{"kind": "teacher", "name": f"teacher {TC.name_of(*c)}", "arm": c[0], "fold": c[1], "seed": c[2],
                 "device": a.device, "design": d} for c in teacher_cells()]
        bad = run_jobs(a, jobs, "teacher", root)
    TT.teacher_identity()
    return bad


def teacher_scores(root=None, design=None, folds=None, seeds=None, stack=None, encoder_here=True):
    root = root or TC.ROOT
    out, bad = {}, []
    for c in teacher_cells(folds, seeds):
        st = TC.cell_status(*c, root, design, stack=stack, encoder_here=encoder_here)
        if st != "complete":
            bad.append(f"{TC.name_of(*c)}: {st}")
            continue
        r = paths.read_json(TC.cell_dir(*c, root) / "result.json")
        out[c] = {"E1": EV.value(r["score"], "E1"), "P1": EV.value(r["score"], "P1"),
                  "select_E1": EV.value(r["selected"], "E1"), "select_P1": EV.value(r["selected"], "P1"),
                  "best_update": r["best_update"], "goal": r["goal_answers"]}
    return out, bad


def teacher_markdown(dec, scores):
    L = dec["learners"]
    lines = ["# Teacher pilot decision (development data: select runs of MF1 and MF4, seeds 100-102)", "",
             f"Rule (TEACHER_PROTOCOL.json, written before the pilot): per learner, mean dP1 >= +{dec['rule']['min_mean_dP1']}, "
             f"dP1 > 0 in >= {dec['rule']['min_pairs_positive']} of {len(dec['pairs'])} pairs, mean E1 with the teacher >= "
             f"{dec['rule']['min_e1_ratio']} x without. 240 fresh select bundles per cell.", "",
             "| learner | P1 without | P1 with | mean dP1 | pairs dP1 > 0 | E1 without | E1 with | E1 ratio | helps |",
             "|---|---|---|---|---|---|---|---|---|"]
    for base, r in L.items():
        ratio = "-" if r["E1_ratio"] is None else f"{r['E1_ratio']:.3f}"
        lines.append(f"| {base}{' (EEMARL)' if base == TC.PRIMARY else ''} | {r['mean_P1_base']:.3f} | {r['mean_P1_teacher']:.3f} | "
                     f"{r['mean_dP1']:+.3f} | {r['pairs_positive']}/{r['pairs']} | {r['mean_E1_base']:.2f} | "
                     f"{r['mean_E1_teacher']:.2f} | {ratio} | {'yes' if r['qualifies'] else 'no'} |")
    lines += ["", ("**The teacher helps EEMARL (MAPPO_CF): a main run (held-out second look) is recommended. It needs the "
                   "freeze and a separate instruction.**") if dec["teacher_helps_eemarl"] else
              "**The teacher does not help EEMARL (MAPPO_CF) by the rule: no main run is recommended.**", ""]
    g = dec["mappo_cf_minus_ippo"]
    lines += ["MAPPO_CF - IPPO (information only, development seeds, no claim):", "",
              "| | mean P1 gap | P1 pairs > 0 | mean E1 gap | E1 pairs > 0 |", "|---|---|---|---|---|"]
    for k in ("without_teacher", "with_teacher"):
        x = g[k]
        lines.append(f"| {k.replace('_', ' ')} | {x['mean_P1']:+.3f} | {x['P1_pairs_positive']}/{x['pairs']} | "
                     f"{x['mean_E1']:+.2f} | {x['E1_pairs_positive']}/{x['pairs']} |")
    f3 = lambda v: "-" if v is None else f"{v:.3f}"
    lines += ["", "Goal answers on the score bundles (mean over cells; did the teacher move them?):", "",
              "| arm | zone | goal ticks | executed = best | score executed | best score | engaged |", "|---|---|---|---|---|---|---|"]
    for arm, zs in dec["goal_answers"].items():
        for z, v in zs.items():
            lines.append(f"| {arm} | {z} | {v['ticks']} | {f3(v['executed_best'])} | {f3(v['score_executed'])} | "
                         f"{f3(v['score_best'])} | {f3(v['engaged'])} |")
    rep = dec["pilot1_repeat"]
    lines += ["", f"Repeat check: {rep['identical']} of {rep['of']} MAPPO_CF cells identical to step 5's (same training).", "",
              "Per cell (score bundles; select = the 120 checkpoint bundles):", "",
              "| cell | P1 | E1 | select P1 | select E1 | best update | DMZ executed = best |", "|---|---|---|---|---|---|---|"]
    for c, s in sorted(scores.items()):
        lines.append(f"| {TC.name_of(*c)} | {s['P1']:.3f} | {s['E1']:.2f} | {s['select_P1']:.3f} | {s['select_E1']:.2f} | "
                     f"{s['best_update']} | {f3(s['goal']['DMZ']['executed_best'])} |")
    return "\n".join(lines) + "\n"


def cmd_teacher_summary(a):
    teacher_host_guard()
    scores, bad = teacher_scores(stack=locked_stack(TC.ROOT))
    if bad:
        print("TEACHER SUMMARY REFUSED: every teacher cell must be complete first")
        for b in bad[:30]:
            print("  ", b)
        return 1
    dec = TC.decide_teacher(scores, [(f, s) for f in P.PILOT_FOLDS for s in P.DEV_SEEDS])
    dec.update({"goal_answers": TC.goal_answer_means(scores, TT.PILOT_ARMS), "pilot1_repeat": TC.repeat_check(scores, CL.ROOT),
                "code": TT.teacher_identity(), "protocol_sha256": TC.protocol_sha(),
                "written": time.strftime("%Y-%m-%dT%H:%M:%S")})
    paths.write_json(TC.ROOT / "TEACHER_DECISION.json", dec)
    md = teacher_markdown(dec, scores)
    (TC.ROOT / "TEACHER_DECISION.md").write_text(md, encoding="utf-8")
    print(md)
    return 0


def cmd_verify(a):
    cfg, _ = P.cells.config()
    arms, _ = pilot_arms(cfg, a.results_only)
    _, bad = scores_of(arms, stack=None if a.results_only else locked_stack(CL.ROOT), encoder_here=not a.results_only)
    if not a.results_only and locked_stack(CL.ROOT) is None:
        bad.append("RUN_STACK.json missing")
    print(f"pilot cells: {len(pilot_cells(arms)) - len(bad)} complete of {len(pilot_cells(arms))}")
    if teacher_started():
        _, tb = teacher_scores(stack=None if a.results_only else locked_stack(TC.ROOT), encoder_here=not a.results_only)
        if not a.results_only and locked_stack(TC.ROOT) is None:
            tb.append("teacher RUN_STACK.json missing")
        print(f"teacher cells: {len(teacher_cells()) - len(tb)} complete of {len(teacher_cells())}")
        bad += [f"teacher {x}" for x in tb]
    print("VERIFY " + ("PASS" if not bad else "FAIL"))
    for b in bad[:40]:
        print("  FAIL:", b)
    return 1 if bad else 0


# ── checks ───────────────────────────────────────────────────────────────────────────────────────────────
def _same(r1, r2):
    drop = ("train_seconds", "wall_seconds", "diagnostics_sha256", "diagnostics")
    return MC.close({k: v for k, v in r1.items() if k not in drop}, {k: v for k, v in r2.items() if k not in drop}, 0.0)


def cmd_smoke(a):
    """Tiny versions of steps 1, 2 and 5 through the production code, on this device, in a temporary folder."""
    DEV.configure(a.device, threads())
    out, fails = SMOKE / f"run_{a.device}", []
    shutil.rmtree(out, ignore_errors=True)
    enc, fold, seeds = str(SMOKE / "enc" / a.device), "MF1", (0, 1)
    print("smoke encoders ready", [X.ensure(fold, s, a.device, enc, max_updates=64)[1] for s in seeds])
    cfg, _ = P.cells.config()
    for s in seeds:                                                    # step 2
        g = GP.ensure(fold, s, cfg, enc, out / "probes")[0]["gate"]
        print(f"  probe {fold}/s{s}: AUC {g['auc_probe']:.3f} vs time {g['auc_time_only']:.3f}, first-goal {g['first_goal_auc']:.3f}")
    mfd = MC.design_of({"budget": 192, "hp": MC.TINY_HP, "select_bundles": 4, "final_bundles": 10,
                        "sensitivity_bundles": 10, "enc_home": enc})
    for arm in ("MAPPO_CF", "IPPO"):                                   # step 1 on two tiny multi-front cells
        MC.run_cell(arm, fold, 0, a.device, out / "mf", mfd)
    dg = DG.diagnose_pair(fold, 0, ("MAPPO_CF", "IPPO"), out / "mf", mfd, out / "diagnosis", n=8)
    for k, r in dg["results"].items():
        lost = round(r["eligible_streams"] * (1 - r["P1"]))
        print(f"  diagnosis {k}: P1 {r['P1']:.3f}, lost {r['lost_streams']} (= eligible x (1 - P1): {lost})")
        fails += [] if r["lost_streams"] == lost else [f"diagnosis counts of {k} do not add up"]
    DG.summarise_all(out / "diagnosis")
    d = CL.design_of({"budget": 192, "hp": CL.TINY_HP, "select_bundles": 4, "score_bundles": 8, "enc_home": enc,
                      "probe_root": str(out / "probes")})
    for c in CL.plan(PT.PILOT_ARMS, (fold,), seeds):                   # step 5
        CL.run_cell(*c, a.device, out / "pilot", d)
        st = CL.cell_status(*c, out / "pilot", d, require_actor=True, stack=MC.run_stack(a.device))
        print(f"  {CL.name_of(*c)}: {st}")
        fails += [] if st == "complete" else [f"{c}: {st}"]
    for arm in ("MAPPO_CF_GP", "MAPPO_CF_L60"):
        c = (arm, fold, 0)
        try:
            CL.run_cell(*c, a.device, out / "cut", d, stop_after_update=2)
            fails.append(f"{arm} did not stop")
        except PT.Interrupted:
            pass
        CL.run_cell(*c, a.device, out / "cut", d)
        same = _same(*(paths.read_json(CL.cell_dir(*c, q) / "result.json") for q in (out / "pilot", out / "cut")))
        print(f"  resume {arm}: identical {same}")
        fails += [] if same else [f"resumed {arm} differs"]
    scores, bad = scores_of(PT.PILOT_ARMS, out / "pilot", d, (fold,), seeds)
    fails += bad
    if not bad:
        dec = CL.decide(scores, [x for x in PT.PILOT_ARMS if x != CL.BASE], [(fold, s) for s in seeds])
        print(f"  pilot rule ran: chosen {dec['chosen']} (tiny cells: meaningless)")
    print("SMOKE " + ("PASS" if not fails else "FAIL"))
    for f in fails:
        print("  FAIL:", f)
    return 1 if fails else 0


def cmd_teacher_smoke(a):
    """Tiny teacher cells (the four arms, two seeds) through the production code on this device, an interrupt and
    resume, the rule; temporary folder."""
    DEV.configure(a.device, threads())
    out, fails = SMOKE / f"teacher_{a.device}", []
    shutil.rmtree(out, ignore_errors=True)
    enc, fold, seeds = str(SMOKE / "enc" / a.device), "MF1", (0, 1)
    print("smoke encoders ready", [X.ensure(fold, s, a.device, enc, max_updates=64)[1] for s in seeds])
    d = TC.design_of({"budget": 384, "hp": TC.TINY_HP, "select_bundles": 4, "score_bundles": 8, "enc_home": enc})
    ticks = 0
    for c in teacher_cells((fold,), seeds):
        TC.run_cell(*c, a.device, out / "cells", d)
        st = TC.cell_status(*c, out / "cells", d, require_actor=True, stack=MC.run_stack(a.device))
        n = sum(x["teacher_ticks"] for x in MC.read_gz(TC.cell_dir(*c, out / "cells") / "diagnostics.json.gz"))
        ticks += n
        print(f"  {TC.name_of(*c)}: {st}, goal ticks in training {n}")
        fails += [] if st == "complete" else [f"{c}: {st}"]
    fails += [] if ticks > 0 else ["no goal tick in any smoke training run"]
    c = ("MAPPO_CF_T", fold, 0)
    try:
        TC.run_cell(*c, a.device, out / "cut", d, stop_after_update=2)
        fails.append("MAPPO_CF_T did not stop")
    except PT.Interrupted:
        pass
    TC.run_cell(*c, a.device, out / "cut", d)
    same = _same(*(paths.read_json(TC.cell_dir(*c, q) / "result.json") for q in (out / "cells", out / "cut")))
    print(f"  resume MAPPO_CF_T: identical {same}")
    fails += [] if same else ["resumed MAPPO_CF_T differs"]
    scores, bad = teacher_scores(out / "cells", d, (fold,), seeds)
    fails += bad
    if not bad:
        dec = TC.decide_teacher(scores, [(fold, s) for s in seeds])
        print(f"  teacher rule ran: helps EEMARL {dec['teacher_helps_eemarl']} (tiny cells: meaningless)")
    print("TEACHER SMOKE " + ("PASS" if not fails else "FAIL"))
    for f in fails:
        print("  FAIL:", f)
    return 1 if fails else 0


TEST_MODULES = ("test_p1", "test_teacher")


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
    import test_p1 as TP
    names = [f"{m}:{n}" for m in TEST_MODULES for n in dir(importlib.import_module(m)) if n.startswith("test_")]
    TP.TM.smoke_encoder()                             # once, before the workers need it
    t, bad = time.time(), 0
    with ProcessPoolExecutor(max(1, min(a.workers if a.workers > 1 else 4, os.cpu_count() or 1))) as ex:
        for n, err, s in ex.map(_test, names):
            print(f"{'PASS' if err is None else 'FAIL'}  {n} ({s:.0f}s)", flush=True)
            if err:
                bad += 1
                print(err)
    print(f"SELFTEST {'PASS' if not bad else 'FAIL'}: {len(names) - bad}/{len(names)} ({time.time() - t:.0f}s)")
    return 1 if bad else 0


COMMANDS = {"selftest": cmd_selftest, "smoke": cmd_smoke, "diagnose": cmd_diagnose, "pilot-encoders": cmd_pilot_encoders,
            "probes": cmd_probes, "pilot": cmd_pilot, "pilot-summary": cmd_pilot_summary,
            "teacher-smoke": cmd_teacher_smoke, "teacher": cmd_teacher, "teacher-summary": cmd_teacher_summary,
            "verify": cmd_verify}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=list(COMMANDS))
    ap.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--status-every", type=float, default=60.0)
    ap.add_argument("--part", choices=("pilot", "production", "both"), default="both",
                    help="probes: the 6 pilot encoders (decide), the 50 multi-front encoders (information) or both")
    ap.add_argument("--results-only", action="store_true", help="verify saved results without encoders and actors")
    a = ap.parse_args(argv)
    return COMMANDS[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
