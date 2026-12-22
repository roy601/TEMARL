# -*- coding: utf-8 -*-
"""One cell of the goal-answer teacher pilot (pilot 2 of the P1 study) and its pre-written decision rule.

As a step 5 cell (p1_cell.py): training on the fold's TRAINING runs, checkpoint chosen on its SELECT runs (120
bundles, same rule), the chosen actor SCORED on 240 FRESH select bundles (uniforms of cell seed + 5000). The scoring
pass is mf_evaluate.evaluate step by step and also counts, per bundle and honeypot, how the actor answers the goal
commands that count (p1_teacher.goal_ticks). Nothing in this file reads a fold's evaluation runs.

<root>/cells/<arm>/<fold>/s<seed>/   result.json, diagnostics.json.gz (every update), score_rows.json.gz (every
                                     scored bundle), goal_rows.json.gz (goal answers per scored bundle),
                                     actor.pt (local only; its SHA-256 is in result.json)
"""
from __future__ import annotations

from p1_common import A, E, FRESH, HERE, RESULTS, WORLD, cells, paths  # first: sys.path

import time  # noqa: E402

import numpy as np  # noqa: E402
import torch  # noqa: E402

import mf_adapter as D  # noqa: E402
import mf_cell as MC  # noqa: E402  helpers only (pack, write_gz, read_gz, close, run_stack)
import mf_encoders as X  # noqa: E402
import mf_evaluate as EV  # noqa: E402
import mf_train as MT  # noqa: E402
import p1_cell as CL  # noqa: E402  helpers only (design, encoder record, folders, score bundles)
import p1_teacher as TT  # noqa: E402
import p1_train as PT  # noqa: E402
from eemarl.fusion.reliability import RecentError  # noqa: E402
from mf_actor import decide  # noqa: E402

PILOT = "EEMARL v2 P1 study goal-answer teacher pilot 0.1 (2026-12-22)"
ROOT = RESULTS / "teacher"
PROTOCOL = HERE / "TEACHER_PROTOCOL.json"
ZONES = {1: "DMZ", 2: "LAN", 3: "User", 4: "Admin"}
COUNTS = ("ticks", "proposed_best", "executed_best", "score_executed", "score_best", "engaged")
assert list(E.AGENT_ZONE) == sorted(ZONES) and len(E.AGENT_ZONE) == A
design_of, name_of, cell_dir, plan, score_bundles = CL.design_of, CL.name_of, CL.cell_dir, CL.plan, CL.score_bundles
TINY_HP = CL.TINY_HP


def protocol_sha():
    return paths.sha_lf(PROTOCOL)


def _identity(train_identity, d):
    return paths.fingerprint({"pilot": PILOT, "train": train_identity, "score_bundles": d["score_bundles"],
                              "score_seed_offset": FRESH, "score_split": "select", "goal_counts": list(COUNTS)})


def expected_identity(arm, fold, seed, design=None):
    """None if the encoder is not on this computer."""
    d = design_of(design)
    rec = CL.encoder_record(fold, seed, d)
    if rec is None:
        return None
    cfg, _ = cells.config()
    tr = TT.run_identity(TT.ARMS[arm], fold, seed, d["budget"], d["hp"], cfg, d["select_bundles"], rec["checkpoint_sha256"])
    return _identity(tr, d)


def recorded_identity(r):
    """Identity from a saved result, without the encoder file (results-only verification)."""
    cfg, _ = cells.config()
    d = design_of(r["design"])
    tr = TT.run_identity(TT.ARMS[r["arm"]], r["fold"], r["seed"], d["budget"], d["hp"], cfg, d["select_bundles"],
                         r["encoder_checkpoint_sha256"])
    return _identity(tr, d)


# ── scoring with the goal answers counted ────────────────────────────────────────────────────────────────
@torch.no_grad()
def evaluate_counting(actor, bundles, bank, cfg, device="cpu"):
    """mf_evaluate.evaluate (same batches, adapters, greedy decisions and rows) that also counts, per bundle and
    honeypot, at its goal ticks: ticks, proposed == best, executed == best, score of the executed response, best
    score, engaged. -> (rows, goal rows: per bundle an A x len(COUNTS) list)."""
    actor.eval()
    recent_fn = RecentError.from_actor(actor) if actor.needs_recent else None
    rows, goal = [], []
    for start in range(0, len(bundles), EV.BATCH):
        envs, counts = [], []
        for b in bundles[start:start + EV.BATCH]:
            envs.append(D.FrontAdapter(cfg, WORLD, recent_fn).reset(b, [bank.table(s) for s in b.specs]))
            counts.append(np.zeros((A, len(COUNTS)), np.float64))
        live = [k for k, e in enumerate(envs) if not e.done]
        while live:
            n, L = len(live), [envs[k] for k in live]
            base, f, _ = actor.encode(*EV.EV0.actor_tensors(L, device))
            order = torch.as_tensor(np.array([e.speaking_order() for e in L], np.int64), device=device)
            act, _, _ = decide(actor, base.reshape(n, A, -1), f.reshape(n, A, -1), order)
            for k, e, a in zip(live, L, act.cpu().numpy()):
                gt = TT.goal_ticks(e.env)
                _, _, info, _ = e.step(a)
                eng = {r["s"]: r["engaged"] for r in info["streams"]}
                exe = info["executed"]
                for ag, s, best, sc in gt:
                    counts[k][ag] += [1.0, float(int(a[ag]) == best), float(int(exe[ag]) == best), sc[int(exe[ag])],
                                      sc[best], float(eng[s.key])]
            live = [k for k in live if not envs[k].done]
        rows += [e.row(None) for e in envs]
        goal += [c.tolist() for c in counts]
    return rows, goal


def goal_summary(goal):
    """Per honeypot zone: goal ticks and, over them, the shares and mean scores."""
    tot = np.sum(np.asarray(goal, np.float64), 0) if goal else np.zeros((A, len(COUNTS)))
    out = {}
    for ag, z in enumerate(E.AGENT_ZONE):
        n = tot[ag, 0]
        out[ZONES[z]] = {"ticks": int(n), **{k: (float(tot[ag, i] / n) if n else None) for i, k in enumerate(COUNTS) if i}}
    return out


# ── one cell ─────────────────────────────────────────────────────────────────────────────────────────────
def run_cell(arm, fold, seed, device="cpu", root=ROOT, design=None, stop_after_update=None, heartbeat=None):
    t0, d = time.time(), design_of(design)
    hb = heartbeat or (lambda **kw: None)
    ident = expected_identity(arm, fold, seed, d)
    if ident is None:
        raise RuntimeError(f"{name_of(arm, fold, seed)}: encoder missing (run: python p1.py pilot-encoders)")
    dest = cell_dir(arm, fold, seed, root)
    resume, marker = dest / "resume" / "state.pkl", dest / "resume" / "cell_identity.json"
    want = {"identity": ident, "stack": MC.run_stack(device)}
    if resume.exists():
        digest = resume.with_suffix(".sha256")
        try:
            good = paths.read_json(marker) == want and digest.read_text().strip() == paths.sha_file(resume)
        except (OSError, ValueError):
            good = False
        if not good:                                 # damaged or another configuration: restart this cell only
            resume.unlink()
    paths.write_json(marker, want)
    hb(phase="load", update=0)
    cfg, _ = cells.config()
    model, rec = X.load(fold, seed, device, CL.enc_home(d))
    r = TT.train(TT.ARMS[arm], model, cfg, fold, seed, d["budget"], device, d["hp"], resume, stop_after_update,
                 rec["checkpoint_sha256"], d["select_bundles"], hb)
    dest.mkdir(parents=True, exist_ok=True)
    torch.save({k: v.detach().cpu() for k, v in r["actor"].state_dict().items()}, dest / "actor.pt.tmp")
    (dest / "actor.pt.tmp").replace(dest / "actor.pt")
    hb(phase="score", update=r["n_updates"])
    player = MT.rollout_copy(r["actor"], device)
    rows, goal = evaluate_counting(player, score_bundles(fold, seed, d, cfg), r["bank"], cfg, device=PT.ROLLOUT_DEVICE)
    diag = r["diagnostics"]
    keep = [x for x in diag if x["update"] == 1 or x["update"] % 17 == 0 or x is diag[-1]]
    out = {"pilot": PILOT, "identity_sha256": ident, "arm": arm, "fold": fold, "seed": seed, "design": d,
           "teacher": r["teacher"], "encoder_checkpoint_sha256": rec["checkpoint_sha256"],
           "n_updates": r["n_updates"], "ticks": r["ticks"], "commands": r["commands"], "curve": r["curve"],
           "best_update": r["best_update"], "selection": r["selection"], "selected": r["selected"],
           "untrained": r["untrained"], "diagnostics": keep,
           "diagnostics_sha256": MC.write_gz(dest / "diagnostics.json.gz", diag),
           "final_penalty": r["final_penalty"], "history_augmentation": r["history_augmentation"],
           "parameter_change": r["parameter_change"], "actor_pt_sha256": paths.sha_file(dest / "actor.pt"),
           "score": EV.summarise(rows), "goal_answers": goal_summary(goal),
           "score_bundles": {"split": "select", "uniform_seed": int(seed) + FRESH, "n": len(rows)},
           "score_rows_sha256": MC.write_gz(dest / "score_rows.json.gz", MC.pack(rows)),
           "goal_rows_sha256": MC.write_gz(dest / "goal_rows.json.gz", goal),
           "train_seconds": r["seconds"], "wall_seconds": time.time() - t0, "device": str(device),
           "stack": MC.run_stack(device), "code": TT.teacher_identity(), "protocol_sha256": protocol_sha()}
    if expected_identity(arm, fold, seed, d) != ident:
        raise RuntimeError(f"{dest}: inputs changed during training; retry with stable inputs")
    paths.write_json(dest / "result.json", out)
    for p in (resume, resume.with_suffix(".sha256")):
        p.unlink(missing_ok=True)
    hb(phase="done", update=r["n_updates"])
    return out


def follows_the_arm(arm, diag):
    """Every update: goal-loss penalty 5 (no Lagrangian arm here) and the arm's teacher weight."""
    w = TT.ARMS[arm].teacher
    return all(MC.close(x["goal_penalty"], PT.LAMBDA_START) and MC.close(x["teacher_weight"], w) for x in diag)


def cell_status(arm, fold, seed, root=ROOT, design=None, require_actor=False, stack=None, encoder_here=True):
    """'complete', 'missing' or 'invalid: <reason>'. `encoder_here=False`: only the results are on this computer."""
    dest = cell_dir(arm, fold, seed, root)
    if not (dest / "result.json").exists():
        return "missing"
    try:
        r = paths.read_json(dest / "result.json")
        if (r["arm"], r["fold"], r["seed"], r["pilot"]) != (arm, fold, seed, PILOT) or r["design"] != design_of(design):
            return "invalid: result.json describes another cell or design"
        want = expected_identity(arm, fold, seed, design) if encoder_here else recorded_identity(r)
        if want is None:
            return "invalid: encoder not on this computer"
        if r["identity_sha256"] != want:
            return "invalid: identity differs (other code, data, encoder or design)"
        if stack is not None and r["stack"] != stack:
            return "invalid: produced on another device/software stack than RUN_STACK.json"
        if paths.sha_file(dest / "diagnostics.json.gz") != r["diagnostics_sha256"]:
            return "invalid: diagnostics changed"
        diag, d = MC.read_gz(dest / "diagnostics.json.gz"), design_of(design)
        ticks = d["budget"] * TT.ARMS[arm].arm.budget_factor
        n = MT.n_updates_of(ticks, d["hp"])
        if [x["update"] for x in diag] != list(range(1, n + 1)) or r["n_updates"] != n or r["ticks"] != ticks:
            return "invalid: the training budget was not used exactly"
        if not follows_the_arm(arm, diag):
            return "invalid: the penalty or teacher weight does not follow the arm"
        c = r["curve"]
        if [x["update"] for x in c] != [0] + MT.eval_updates(n, d["hp"]["n_evals"]) or c[0]["selectable"]:
            return "invalid: checkpoint curve"
        best = PT.choose_from_curve(c)
        if r["best_update"] != best["update"] or not MC.close([EV.value(r["selected"], m) for m in ("E1", "P1")],
                                                              [best["val_E1"], best["val_P1"]]):
            return "invalid: the selected checkpoint does not follow the rule"
        for f, k in (("score_rows.json.gz", "score_rows_sha256"), ("goal_rows.json.gz", "goal_rows_sha256")):
            if paths.sha_file(dest / f) != r[k]:
                return f"invalid: {f} changed"
        rows = MC.unpack(MC.read_gz(dest / "score_rows.json.gz"))
        goal = MC.read_gz(dest / "goal_rows.json.gz")
        cfg, _ = cells.config()
        bundles = score_bundles(fold, seed, d, cfg)
        if len(rows) != len(bundles) or any(any(x[k] != v for k, v in b.key.items()) for x, b in zip(rows, bundles)):
            return "invalid: score rows belong to other bundles"
        if len(goal) != len(bundles):
            return "invalid: goal rows do not match the score bundles"
        if not MC.close(r["score"], EV.summarise(rows)):
            return "invalid: stored score differs from its rows"
        if not MC.close(r["goal_answers"], goal_summary(goal)):
            return "invalid: stored goal answers differ from their rows"
        if require_actor and paths.sha_file(dest / "actor.pt") != r["actor_pt_sha256"]:
            return "invalid: actor.pt missing or changed"
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as ex:
        return f"invalid: malformed cell ({type(ex).__name__}: {ex})"
    return "complete"


# ── the pre-written decision ─────────────────────────────────────────────────────────────────────────────
LEARNERS = (("MAPPO_CF", "MAPPO_CF_T"), ("IPPO", "IPPO_T"))
PRIMARY = "MAPPO_CF"
RULE = {"min_mean_dP1": 0.02, "min_pairs_positive": 4, "min_e1_ratio": 0.99}


def _mean(v):
    return sum(v) / len(v)


def decide_teacher(scores, pairs):
    """TEACHER_PROTOCOL rule. scores[(arm, fold, seed)] = {"E1": x, "P1": y} (score bundles). -> decision dict.
    The teacher helps a learner if, over the pairs (fold, seed), mean dP1 >= 0.02, dP1 > 0 in >= 4 pairs and
    mean E1 with the teacher >= 0.99 x without. The main run is recommended if it helps MAPPO_CF (EEMARL)."""
    out = {"rule": RULE, "pairs": [list(p) for p in pairs], "learners": {}}
    for base, t in LEARNERS:
        d = [scores[(t,) + p]["P1"] - scores[(base,) + p]["P1"] for p in pairs]
        e1b, e1t = _mean([scores[(base,) + p]["E1"] for p in pairs]), _mean([scores[(t,) + p]["E1"] for p in pairs])
        row = {"base": base, "teacher": t, "dP1": d, "mean_dP1": _mean(d), "pairs_positive": sum(x > 0 for x in d),
               "pairs": len(d), "mean_P1_base": _mean([scores[(base,) + p]["P1"] for p in pairs]),
               "mean_P1_teacher": _mean([scores[(t,) + p]["P1"] for p in pairs]), "mean_E1_base": e1b,
               "mean_E1_teacher": e1t, "E1_ratio": e1t / e1b if e1b > 0 else None}
        row["qualifies"] = bool(row["mean_dP1"] >= RULE["min_mean_dP1"] and row["E1_ratio"] is not None
                                and row["E1_ratio"] >= RULE["min_e1_ratio"]
                                and row["pairs_positive"] >= RULE["min_pairs_positive"])
        out["learners"][base] = row
    gaps = {}
    for label, (m, i) in (("without_teacher", ("MAPPO_CF", "IPPO")), ("with_teacher", ("MAPPO_CF_T", "IPPO_T"))):
        g = {k: [scores[(m,) + p][k] - scores[(i,) + p][k] for p in pairs] for k in ("P1", "E1")}
        gaps[label] = {"mean_P1": _mean(g["P1"]), "P1_pairs_positive": sum(x > 0 for x in g["P1"]),
                       "mean_E1": _mean(g["E1"]), "E1_pairs_positive": sum(x > 0 for x in g["E1"]), "pairs": len(pairs)}
    out["mappo_cf_minus_ippo"] = dict(gaps, note="information only: development seeds, no claim")
    out["teacher_helps_eemarl"] = out["learners"][PRIMARY]["qualifies"]
    out["main_run_recommended"] = out["teacher_helps_eemarl"]
    return out


def goal_answer_means(scores, arms):
    """Information: per arm and zone, the mean over cells of the goal-answer shares and scores. scores[(arm, fold,
    seed)]["goal"] = a cell's goal_answers."""
    out = {}
    for arm in arms:
        cs = [s["goal"] for c, s in scores.items() if c[0] == arm]
        out[arm] = {}
        for z in ("DMZ", "LAN", "User"):
            vals = [g[z] for g in cs if g[z]["ticks"]]
            out[arm][z] = {k: (_mean([v[k] for v in vals]) if vals else None)
                           for k in ("executed_best", "score_executed", "score_best", "engaged")}
            out[arm][z]["ticks"] = sum(g[z]["ticks"] for g in cs)
    return out


def repeat_check(scores, step5_root):
    """Information: the teacher pilot's MAPPO_CF cells against step 5's (the same training, so a repeat check)."""
    same, rows = 0, []
    for (arm, f, s), v in sorted(scores.items()):
        p = cell_dir("MAPPO_CF", f, s, step5_root) / "result.json"
        if arm != "MAPPO_CF" or not p.exists():
            continue
        r = paths.read_json(p)
        old = {"E1": EV.value(r["score"], "E1"), "P1": EV.value(r["score"], "P1")}
        eq = MC.close(old, {"E1": v["E1"], "P1": v["P1"]}, 0.0)
        same += int(eq)
        rows.append({"cell": f"{f}/s{s}", "step5": old, "teacher_pilot": {"E1": v["E1"], "P1": v["P1"]}, "identical": eq})
    return {"identical": same, "of": len(rows), "cells": rows}
