# -*- coding: utf-8 -*-
"""One pilot cell (arm, fold, seed) of the P1 study (step 5).

Training uses the fold's TRAINING runs, the checkpoint is chosen on its SELECT runs (120 bundles, the multifront
select uniforms of the cell seed) and the chosen actor is SCORED on 240 FRESH select bundles (same runs and starts,
uniforms of cell seed + 5000). Nothing in this file reads a fold's evaluation runs.

<root>/cells/<arm>/<fold>/s<seed>/   result.json (identity, curve, checkpoint, thinned diagnostics, score),
                                     diagnostics.json.gz (every update), score_rows.json.gz (every scored bundle),
                                     actor.pt (local only; its SHA-256 is in result.json)
"""
from __future__ import annotations

from p1_common import FRESH, HOME, RESULTS, cells, code_identity, paths, protocol_sha  # first: sys.path

import time  # noqa: E402
from pathlib import Path  # noqa: E402

import torch  # noqa: E402

import goal_probe as GP  # noqa: E402
import mf_bundles as B  # noqa: E402
import mf_cell as MC  # noqa: E402  helpers only (pack, write_gz, read_gz, close, run_stack)
import mf_encoders as X  # noqa: E402
import mf_evaluate as EV  # noqa: E402
import mf_train as MT  # noqa: E402
import p1_train as PT  # noqa: E402

PILOT = "EEMARL v2 P1 study pilot 0.1 (2026-12-22)"
ROOT = RESULTS / "pilot"
SCORE_BUNDLES = 240
ENCODERS, PROBES = "p1_study", "probes"              # symbolic homes, the same on every computer
PRODUCTION = {"budget": PT.BUDGET, "hp": None, "select_bundles": B.SELECT_BUNDLES, "score_bundles": SCORE_BUNDLES,
              "enc_home": ENCODERS, "probe_root": PROBES}
TINY_HP = dict(MC.TINY_HP)


def design_of(d=None):
    out = dict(PRODUCTION, **(d or {}))
    out["hp"] = dict(PT.HP if out["hp"] is None else out["hp"])
    return out


def enc_home(d):
    """Encoder folder of a design: the P1 study's own (pilot), multifront's (None) or a test folder."""
    h = d["enc_home"]
    return str(HOME) if h == ENCODERS else h


def probe_root(d):
    p = d["probe_root"]
    return GP.PROBES if p == PROBES else Path(p)


def full_encoder(rec):
    """A pilot encoder must be trained with the full update cap (as the multifront encoders)."""
    return rec is not None and rec["update_cap"] == cells.R.ENCODER_BUDGET[MT.ENCODER]


def encoder_record(fold, seed, d):
    rec = X.record(fold, seed, enc_home(d))
    if rec is not None and d["enc_home"] == ENCODERS and not full_encoder(rec):
        return None
    return rec


def name_of(arm, fold, seed):
    return f"{arm}/{fold}/s{seed}"


def cell_dir(arm, fold, seed, root=ROOT):
    return Path(root) / "cells" / arm / fold / f"s{seed}"


def plan(arms, folds, seeds):
    """Seed-major: an interrupted run always leaves complete seeds (all arms, both folds) first."""
    return [(a, f, s) for s in seeds for f in folds for a in arms]


def _identity(train_identity, d):
    return paths.fingerprint({"pilot": PILOT, "train": train_identity, "score_bundles": d["score_bundles"],
                              "score_seed_offset": FRESH, "score_split": "select"})


def probe_of(arm, fold, seed, d, cfg):
    if not PT.ARMS[arm].goal_head:
        return None
    return GP.load(fold, seed, cfg, enc_home(d), probe_root(d))


def expected_identity(arm, fold, seed, design=None):
    """None if the encoder (or, for a goal arm, its probe) is not on this computer."""
    d = design_of(design)
    rec = encoder_record(fold, seed, d)
    if rec is None:
        return None
    cfg, _ = cells.config()
    probe = probe_of(arm, fold, seed, d, cfg)
    if PT.ARMS[arm].goal_head and probe is None:
        return None
    tr = PT.run_identity(PT.ARMS[arm], fold, seed, d["budget"], d["hp"], cfg, d["select_bundles"],
                         rec["checkpoint_sha256"], GP.sha(probe))
    return _identity(tr, d)


def recorded_identity(r):
    """Identity from a saved result, without the encoder or probe files (results-only verification)."""
    cfg, _ = cells.config()
    d = design_of(r["design"])
    tr = PT.run_identity(PT.ARMS[r["arm"]], r["fold"], r["seed"], d["budget"], d["hp"], cfg, d["select_bundles"],
                         r["encoder_checkpoint_sha256"], r["probe_sha256"])
    return _identity(tr, d)


def score_bundles(fold, seed, d, cfg):
    return B.fixed_bundles("select", fold, int(seed) + FRESH, d["score_bundles"], cfg)


def run_cell(arm, fold, seed, device="cpu", root=ROOT, design=None, stop_after_update=None, heartbeat=None):
    t0, d = time.time(), design_of(design)
    hb = heartbeat or (lambda **kw: None)
    ident = expected_identity(arm, fold, seed, d)
    if ident is None:
        raise RuntimeError(f"{name_of(arm, fold, seed)}: encoder or goal probe missing (run: python p1.py pilot-encoders, probes)")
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
    model, rec = X.load(fold, seed, device, enc_home(d))
    probe = probe_of(arm, fold, seed, d, cfg)
    r = PT.train(PT.ARMS[arm], model, cfg, fold, seed, d["budget"], device, d["hp"], resume, stop_after_update,
                 rec["checkpoint_sha256"], d["select_bundles"], hb, probe)
    dest.mkdir(parents=True, exist_ok=True)
    torch.save({k: v.detach().cpu() for k, v in r["actor"].state_dict().items()}, dest / "actor.pt.tmp")
    (dest / "actor.pt.tmp").replace(dest / "actor.pt")
    hb(phase="score", update=r["n_updates"])
    player = MT.rollout_copy(r["actor"], device)
    rows = EV.evaluate(player, score_bundles(fold, seed, d, cfg), r["bank"], cfg, device=PT.ROLLOUT_DEVICE)
    score = EV.summarise(rows)
    diag = r["diagnostics"]
    keep = [x for x in diag if x["update"] == 1 or x["update"] % 17 == 0 or x is diag[-1]]
    out = {"pilot": PILOT, "identity_sha256": ident, "arm": arm, "fold": fold, "seed": seed, "design": d,
           "encoder_checkpoint_sha256": rec["checkpoint_sha256"], "probe_sha256": r["probe_sha256"],
           "n_updates": r["n_updates"], "ticks": r["ticks"], "commands": r["commands"], "curve": r["curve"],
           "best_update": r["best_update"], "selection": r["selection"], "selected": r["selected"],
           "untrained": r["untrained"], "diagnostics": keep,
           "diagnostics_sha256": MC.write_gz(dest / "diagnostics.json.gz", diag),
           "final_penalty": r["final_penalty"], "history_augmentation": r["history_augmentation"],
           "parameter_change": r["parameter_change"], "actor_pt_sha256": paths.sha_file(dest / "actor.pt"),
           "score": score, "score_bundles": {"split": "select", "uniform_seed": int(seed) + FRESH, "n": len(rows)},
           "score_rows_sha256": MC.write_gz(dest / "score_rows.json.gz", MC.pack(rows)),
           "train_seconds": r["seconds"], "wall_seconds": time.time() - t0, "device": str(device),
           "stack": MC.run_stack(device), "code": code_identity(), "protocol_sha256": protocol_sha()}
    if expected_identity(arm, fold, seed, d) != ident:
        raise RuntimeError(f"{dest}: inputs changed during training; retry with stable inputs")
    paths.write_json(dest / "result.json", out)
    for p in (resume, resume.with_suffix(".sha256")):
        p.unlink(missing_ok=True)
    hb(phase="done", update=r["n_updates"])
    return out


def penalties_follow_the_rule(arm, diag):
    """The goal-loss penalty of every update: 5 throughout, or the Lagrangian rule applied to the measured rates."""
    lam, target = PT.LAMBDA_START, PT.ARMS[arm].lagrange_target
    for x in diag:
        if not MC.close(x["goal_penalty"], lam):
            return False
        lam = PT.next_penalty(lam, x["train_goal_rate"], target)
    return True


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
            return "invalid: encoder or goal probe not on this computer"
        if r["identity_sha256"] != want:
            return "invalid: identity differs (other code, data, encoder, probe or design)"
        if stack is not None and r["stack"] != stack:
            return "invalid: produced on another device/software stack than RUN_STACK.json"
        if paths.sha_file(dest / "diagnostics.json.gz") != r["diagnostics_sha256"]:
            return "invalid: diagnostics changed"
        diag, d = MC.read_gz(dest / "diagnostics.json.gz"), design_of(design)
        ticks = d["budget"] * PT.ARMS[arm].budget_factor
        n = MT.n_updates_of(ticks, d["hp"])
        if [x["update"] for x in diag] != list(range(1, n + 1)) or r["n_updates"] != n or r["ticks"] != ticks:
            return "invalid: the training budget was not used exactly"
        if not penalties_follow_the_rule(arm, diag):
            return "invalid: the goal-loss penalty does not follow the arm's rule"
        c = r["curve"]
        if [x["update"] for x in c] != [0] + MT.eval_updates(n, d["hp"]["n_evals"]) or c[0]["selectable"]:
            return "invalid: checkpoint curve"
        best = PT.choose_from_curve(c)
        if r["best_update"] != best["update"] or not MC.close([EV.value(r["selected"], m) for m in ("E1", "P1")],
                                                              [best["val_E1"], best["val_P1"]]):
            return "invalid: the selected checkpoint does not follow the rule"
        if paths.sha_file(dest / "score_rows.json.gz") != r["score_rows_sha256"]:
            return "invalid: score rows changed"
        rows = MC.unpack(MC.read_gz(dest / "score_rows.json.gz"))
        cfg, _ = cells.config()
        bundles = score_bundles(fold, seed, d, cfg)
        if len(rows) != len(bundles) or any(any(x[k] != v for k, v in b.key.items()) for x, b in zip(rows, bundles)):
            return "invalid: score rows belong to other bundles"
        if not MC.close(r["score"], EV.summarise(rows)):
            return "invalid: stored score differs from its rows"
        if require_actor and paths.sha_file(dest / "actor.pt") != r["actor_pt_sha256"]:
            return "invalid: actor.pt missing or changed"
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as ex:
        return f"invalid: malformed cell ({type(ex).__name__}: {ex})"
    return "complete"


# ── step 5 decision ──────────────────────────────────────────────────────────────────────────────────────
BASE = "MAPPO_CF"
ORDER = ("MAPPO_CF_P", "MAPPO_CF_G", "MAPPO_CF_L65", "MAPPO_CF_L60", "MAPPO_CF_L55", "MAPPO_CF_GP")
RULE = {"min_mean_dP1": 0.02, "min_e1_ratio": 0.95, "min_pairs_positive": 4, "tie": 0.005}


def decide(scores, variants, pairs):
    """PROTOCOL step 5 rule. scores[(arm, fold, seed)] = {"E1": x, "P1": y} (score bundles). -> decision dict."""
    base = {p: scores[(BASE,) + p] for p in pairs}
    e1_base = sum(b["E1"] for b in base.values()) / len(pairs)
    table = {}
    for v in variants:
        d = [scores[(v,) + p]["P1"] - base[p]["P1"] for p in pairs]
        e1 = sum(scores[(v,) + p]["E1"] for p in pairs) / len(pairs)
        row = {"mean_dP1": sum(d) / len(d), "pairs_positive": sum(x > 0 for x in d), "pairs": len(d),
               "dP1": d, "mean_E1": e1, "E1_ratio": e1 / e1_base if e1_base > 0 else None}
        row["qualifies"] = bool(row["mean_dP1"] >= RULE["min_mean_dP1"] and row["E1_ratio"] is not None
                                and row["E1_ratio"] >= RULE["min_e1_ratio"]
                                and row["pairs_positive"] >= RULE["min_pairs_positive"])
        table[v] = row
    ok = [v for v in variants if table[v]["qualifies"]]
    chosen = None
    if ok:
        top = max(table[v]["mean_dP1"] for v in ok)
        near = [v for v in ok if table[v]["mean_dP1"] >= top - RULE["tie"]]
        chosen = min(near, key=lambda v: ORDER.index(v) if v in ORDER else len(ORDER))
    return {"base": BASE, "base_mean_E1": e1_base, "base_mean_P1": sum(b["P1"] for b in base.values()) / len(pairs),
            "pairs": [list(p) for p in pairs], "variants": table, "chosen": chosen, "rule": RULE, "order": list(ORDER),
            "main_run_recommended": chosen is not None}
