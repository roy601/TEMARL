# -*- coding: utf-8 -*-
"""One tuning cell (arm, config, fold, seed) of stages A and B (PROTOCOL.md section 6).

Training uses the fold's TRAINING runs, the checkpoint is chosen on its SELECT runs (120 bundles, multifront's select
uniforms of the cell seed) and the chosen actor is SCORED on 240 FRESH select bundles (same runs and starts, uniforms
of cell seed + 5000, as in the P1 study). Nothing in this file reads a fold's evaluation runs.

<root>/cells/<arm>/<config>/<fold>/s<seed>/   result.json (identity, curve, checkpoint, thinned diagnostics, score),
                                              diagnostics.json.gz (every update), score_rows.json.gz (every scored
                                              bundle), actor.pt (local only; its SHA-256 is in result.json)
"""
from __future__ import annotations

from ts_common import (CONFIG_NAMES, FRESH, HOME, RESULTS, SCORE_BUNDLES, VERSION, cells, code_identity,  # first
                       frozen_shas, paths)

import time  # noqa: E402
from pathlib import Path  # noqa: E402

import torch  # noqa: E402

import mf_bundles as B  # noqa: E402
import mf_cell as MC  # noqa: E402  helpers only (pack, unpack, write_gz, read_gz, close, run_stack)
import mf_encoders as X  # noqa: E402
import ts_evaluate as EV  # noqa: E402
import ts_train as TT  # noqa: E402

ROOT = RESULTS / "tuning"
ENCODERS = "tuning_study"                            # symbolic home, the same on every computer
PRODUCTION = {"budget": TT.BUDGET, "hp_test": None, "select_bundles": B.SELECT_BUNDLES, "score_bundles": SCORE_BUNDLES,
              "enc_home": ENCODERS}
TINY_HP = {k: MC.TINY_HP[k] for k in ("n_envs", "rollout_len", "ppo_epochs", "n_evals")}


def design_of(d=None):
    out = dict(PRODUCTION, **(d or {}))
    out["hp_test"] = None if out["hp_test"] is None else dict(out["hp_test"])
    return out


def hp_of(config, d):
    """The configuration's hyperparameters; `hp_test` (smoke and tests only) shrinks the rollouts."""
    return dict(TT.hp_of(config), **(d["hp_test"] or {}))


def enc_home(d):
    """Encoder folder of a design: the tuning study's own or a test folder."""
    h = d["enc_home"]
    return str(HOME) if h == ENCODERS else h


def full_encoder(rec):
    """A tuning encoder must be trained with the full update cap (as the multifront encoders)."""
    return rec is not None and rec["update_cap"] == cells.R.ENCODER_BUDGET[TT.ENCODER]


def encoder_record(fold, seed, d):
    rec = X.record(fold, seed, enc_home(d))
    if rec is not None and d["enc_home"] == ENCODERS and not full_encoder(rec):
        return None
    return rec


def name_of(arm, config, fold, seed):
    return f"{arm}/{config}/{fold}/s{seed}"


def cell_dir(arm, config, fold, seed, root=ROOT):
    return Path(root) / "cells" / arm / config / fold / f"s{seed}"


def _identity(train_identity, d):
    return paths.fingerprint({"study": VERSION, "train": train_identity, "score_bundles": d["score_bundles"],
                              "score_seed_offset": FRESH, "score_split": "select"})


def expected_identity(arm, config, fold, seed, design=None):
    """None if the encoder is not on this computer."""
    d = design_of(design)
    rec = encoder_record(fold, seed, d)
    if rec is None:
        return None
    cfg, _ = cells.config()
    tr = TT.run_identity(TT.ARMS[arm], config, fold, seed, d["budget"], hp_of(config, d), cfg, d["select_bundles"],
                         rec["checkpoint_sha256"])
    return _identity(tr, d)


def recorded_identity(r):
    """Identity from a saved result, without the encoder file (results-only verification)."""
    cfg, _ = cells.config()
    d = design_of(r["design"])
    tr = TT.run_identity(TT.ARMS[r["arm"]], r["config"], r["fold"], r["seed"], d["budget"], hp_of(r["config"], d), cfg,
                         d["select_bundles"], r["encoder_checkpoint_sha256"])
    return _identity(tr, d)


def score_bundles(fold, seed, d, cfg):
    return B.fixed_bundles("select", fold, int(seed) + FRESH, d["score_bundles"], cfg)


def cost_per_engaged(summary):
    """A cell's total executed cost / its total engaged commands (PROTOCOL.md section 8)."""
    num, den = summary["cost_per_bundle"]["num"], summary["E1"]["num"]
    return num / den if den else None


def run_cell(arm, config, fold, seed, device="cpu", root=ROOT, design=None, stop_after_update=None, heartbeat=None,
             stage=None):
    t0, d = time.time(), design_of(design)
    if config not in CONFIG_NAMES or arm not in TT.ARMS:
        raise ValueError(f"unknown arm or configuration: {arm}, {config}")
    hb = heartbeat or (lambda **kw: None)
    ident = expected_identity(arm, config, fold, seed, d)
    if ident is None:
        raise RuntimeError(f"{name_of(arm, config, fold, seed)}: encoder missing (run: python tune.py encoders)")
    dest = cell_dir(arm, config, fold, seed, root)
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
    r = TT.train(TT.ARMS[arm], model, cfg, fold, seed, config, d["budget"], device, hp_of(config, d), resume,
                 stop_after_update, rec["checkpoint_sha256"], d["select_bundles"], hb)
    dest.mkdir(parents=True, exist_ok=True)
    torch.save({k: v.detach().cpu() for k, v in r["actor"].state_dict().items()}, dest / "actor.pt.tmp")
    (dest / "actor.pt.tmp").replace(dest / "actor.pt")
    hb(phase="score", update=r["n_updates"])
    player = TT.rollout_copy(r["actor"], device)
    rows = EV.evaluate(player, score_bundles(fold, seed, d, cfg), r["bank"], r["own"], cfg, device=TT.ROLLOUT_DEVICE)
    score = EV.summarise(rows)
    diag = r["diagnostics"]
    keep = [x for x in diag if x["update"] == 1 or x["update"] % 17 == 0 or x is diag[-1]]
    out = {"study": VERSION, "identity_sha256": ident, "arm": arm, "config": config, "fold": fold, "seed": seed,
           "stage": stage, "design": d, "hp": r["hp"], "encoder_checkpoint_sha256": rec["checkpoint_sha256"],
           "n_updates": r["n_updates"], "ticks": r["ticks"], "commands": r["commands"], "curve": r["curve"],
           "best_update": r["best_update"], "selection": r["selection"], "selected": r["selected"],
           "untrained": r["untrained"], "diagnostics": keep,
           "diagnostics_sha256": MC.write_gz(dest / "diagnostics.json.gz", diag),
           "history_augmentation": r["history_augmentation"], "parameter_change": r["parameter_change"],
           "actor_pt_sha256": paths.sha_file(dest / "actor.pt"),
           "score": score, "cost_per_engaged": cost_per_engaged(score),
           "score_bundles": {"split": "select", "uniform_seed": int(seed) + FRESH, "n": len(rows)},
           "score_rows_sha256": MC.write_gz(dest / "score_rows.json.gz", MC.pack(rows)),
           "train_seconds": r["seconds"], "wall_seconds": time.time() - t0, "device": str(device),
           "stack": MC.run_stack(device), "code": code_identity(), "frozen_sha256": frozen_shas()}
    if expected_identity(arm, config, fold, seed, d) != ident:
        raise RuntimeError(f"{dest}: inputs changed during training; retry with stable inputs")
    paths.write_json(dest / "result.json", out)
    for p in (resume, resume.with_suffix(".sha256")):
        p.unlink(missing_ok=True)
    hb(phase="done", update=r["n_updates"])
    return out


def choose_from_curve(curve):
    """Multifront's checkpoint rule on a stored curve: highest (E1, P1) among the selectable checks, earliest wins."""
    best = None
    for c in curve:
        if not c["selectable"]:
            continue
        k = (c["val_E1"], c["val_P1"] if c["val_P1"] is not None else float("-inf"))
        if best is None or k > best[0]:
            best = (k, c)
    return best[1]


def cell_status(arm, config, fold, seed, root=ROOT, design=None, require_actor=False, stack=None, encoder_here=True):
    """'complete', 'missing' or 'invalid: <reason>'. `encoder_here=False`: only the results are on this computer."""
    dest = cell_dir(arm, config, fold, seed, root)
    if not (dest / "result.json").exists():
        return "missing"
    try:
        r = paths.read_json(dest / "result.json")
        if (r["arm"], r["config"], r["fold"], r["seed"], r["study"]) != (arm, config, fold, seed, VERSION) \
                or r["design"] != design_of(design):
            return "invalid: result.json describes another cell or design"
        want = expected_identity(arm, config, fold, seed, design) if encoder_here else recorded_identity(r)
        if want is None:
            return "invalid: encoder not on this computer"
        if r["identity_sha256"] != want:
            return "invalid: identity differs (other code, data, encoder or design)"
        if stack is not None and r["stack"] != stack:
            return "invalid: produced on another device/software stack than RUN_STACK.json"
        if paths.sha_file(dest / "diagnostics.json.gz") != r["diagnostics_sha256"]:
            return "invalid: diagnostics changed"
        diag, d = MC.read_gz(dest / "diagnostics.json.gz"), design_of(design)
        hp = hp_of(config, d)
        n = TT.n_updates_of(d["budget"], hp)
        if [x["update"] for x in diag] != list(range(1, n + 1)) or r["n_updates"] != n or r["ticks"] != d["budget"]:
            return "invalid: the training budget was not used exactly"
        if r["hp"] != hp:
            return "invalid: the hyperparameters are not the configuration's"
        c = r["curve"]
        if [x["update"] for x in c] != [0] + TT.eval_updates(n, hp["n_evals"]) or c[0]["selectable"]:
            return "invalid: checkpoint curve"
        best = choose_from_curve(c)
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
        s = EV.summarise(rows)
        if not MC.close(r["score"], s) or not MC.close(r["cost_per_engaged"], cost_per_engaged(s)):
            return "invalid: stored score differs from its rows"
        if r["history_augmentation"]["borrowed"] != 0:
            return "invalid: borrowed histories were used"
        if require_actor and paths.sha_file(dest / "actor.pt") != r["actor_pt_sha256"]:
            return "invalid: actor.pt missing or changed"
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as ex:
        return f"invalid: malformed cell ({type(ex).__name__}: {ex})"
    return "complete"
