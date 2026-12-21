# -*- coding: utf-8 -*-
"""One cell (arm, fold, seed) of the multi-front pilot: training, and later its held-out evaluation.

<root>/cells/<arm>/<fold>/s<seed>/     result.json (identity, curve, checkpoint choice, thinned diagnostics),
                                       diagnostics.json.gz (every update), actor.pt (local only, hash in result)
<root>/heldout/<arm>/<fold>/s<seed>/   eval.json (summaries, hashes) + rows_<setting>.json.gz (every bundle)

Training writes numbers of the TRAIN and SELECT runs only. `evaluate_cell` is the only code that reads a fold's
evaluation runs; it refuses to run before <root>/HELDOUT_OPENED.json exists (multifront.py open-heldout)."""
from __future__ import annotations

import gzip
import json
import math
import time
from pathlib import Path

import numpy as np
import torch

import mf_bundles as B
import mf_encoders as X
import mf_evaluate as EV
import mf_folds as MF
import mf_train as T
from eemarl import device as DEV
from eemarl.fusion.reliability import RecentError  # noqa: F401  (same import path in every worker)
from mf_actor import AnnounceActor
from mf_common import HERE, M, N_SLOTS, S, cells, code_identity, paths

PILOT = "EEMARL v2 multi-front coordination pilot 0.1 (2026-12-21)"
FOLDS, SEEDS, ARM_NAMES = MF.FOLDS, tuple(range(10)), tuple(T.ARMS)
RESULTS = HERE / "results"
PRIMARY = "primary"
SETTINGS = {                                         # evaluation only; every actor is trained in `primary`'s world
    PRIMARY: {"world": "K2_dead0.4", "starts": "aligned", "muted": False},
    "one_high_slot": {"world": "K1_dead0.4", "starts": "aligned", "muted": False},
    "no_dead_end_risk": {"world": "K2_dead0", "starts": "aligned", "muted": False},
    "staggered_starts": {"world": "K2_dead0.4", "starts": "staggered", "muted": False},
    "muted": {"world": "K2_dead0.4", "starts": "aligned", "muted": True}}
PRODUCTION = {"budget": T.BUDGET, "hp": None, "select_bundles": B.SELECT_BUNDLES, "final_bundles": B.FINAL_BUNDLES,
              "sensitivity_bundles": B.SENSITIVITY_BUNDLES, "enc_home": None}
TINY_HP = dict(T.HP, n_envs=4, rollout_len=16, ppo_epochs=2, n_evals=2)
OPENED = "HELDOUT_OPENED.json"


def design_of(d=None):
    out = dict(PRODUCTION, **(d or {}))
    out["hp"] = dict(T.HP if out["hp"] is None else out["hp"])
    return out


def plan(arms=ARM_NAMES, folds=FOLDS, seeds=SEEDS):
    """Seed-major: an interrupted run always leaves complete (all arms, all folds) seeds first. Long cells start first."""
    return [(a, f, s) for s in seeds for f in folds for a in sorted(arms, key=lambda a: -T.ARMS[a].budget_factor)]


def name_of(arm, fold, seed):
    return f"{arm}/{fold}/s{seed}"


def cell_dir(arm, fold, seed, root=RESULTS, kind="cells"):
    return Path(root) / kind / arm / fold / f"s{seed}"


def run_stack(device):
    return dict(DEV.stack(device), torch_threads=torch.get_num_threads())


def write_gz(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
        gz.write(json.dumps(paths._clean(obj), separators=(",", ":")).encode("utf-8"))
    tmp.replace(path)
    return paths.sha_file(path)


def read_gz(path):
    return json.loads(gzip.decompress(Path(path).read_bytes()))


def expected_identity(arm, fold, seed, design=None):
    """None if the fold's encoder is not on this computer."""
    d = design_of(design)
    rec = X.record(fold, seed, d["enc_home"])
    if rec is None:
        return None
    cfg, _ = cells.config()
    tr = T.run_identity(T.ARMS[arm], fold, seed, d["budget"], d["hp"], cfg, d["select_bundles"], rec["checkpoint_sha256"])
    return _identity(tr, d)


def _identity(train_identity, d):
    return paths.fingerprint({"pilot": PILOT, "train": train_identity, "settings": SETTINGS,
                              "bundles": [d["final_bundles"], d["sensitivity_bundles"]]})


def recorded_identity(r):
    """Identity from a saved result without the encoder file (for a computer that only has the results)."""
    cfg, _ = cells.config()
    d = design_of(r["design"])
    tr = T.run_identity(T.ARMS[r["arm"]], r["fold"], r["seed"], d["budget"], d["hp"], cfg, d["select_bundles"],
                        r["encoder_checkpoint_sha256"])
    return _identity(tr, d)


def run_cell(arm, fold, seed, device="cpu", root=RESULTS, design=None, stop_after_update=None, heartbeat=None):
    t0, d = time.time(), design_of(design)
    hb = heartbeat or (lambda **kw: None)
    ident = expected_identity(arm, fold, seed, d)
    if ident is None:
        raise RuntimeError(f"{name_of(arm, fold, seed)}: encoder missing (run: python multifront.py encoders)")
    dest = cell_dir(arm, fold, seed, root)
    resume, marker = dest / "resume" / "state.pkl", dest / "resume" / "cell_identity.json"
    want = {"identity": ident, "stack": run_stack(device)}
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
    model, rec = X.load(fold, seed, device, d["enc_home"])
    r = T.train(T.ARMS[arm], model, cfg, fold, seed, d["budget"], device, d["hp"], resume, stop_after_update,
                rec["checkpoint_sha256"], d["select_bundles"], hb)
    dest.mkdir(parents=True, exist_ok=True)
    torch.save({k: v.detach().cpu() for k, v in r["actor"].state_dict().items()}, dest / "actor.pt.tmp")
    (dest / "actor.pt.tmp").replace(dest / "actor.pt")
    diag = r["diagnostics"]
    keep = [x for x in diag if x["update"] == 1 or x["update"] % 17 == 0 or x is diag[-1]]
    out = {"pilot": PILOT, "identity_sha256": ident, "arm": arm, "fold": fold, "seed": seed, "design": d,
           "encoder_checkpoint_sha256": rec["checkpoint_sha256"], "n_updates": r["n_updates"], "ticks": r["ticks"],
           "commands": r["commands"], "curve": r["curve"], "best_update": r["best_update"], "selection": r["selection"],
           "selected": r["selected"], "untrained": r["untrained"], "diagnostics": keep,
           "diagnostics_sha256": write_gz(dest / "diagnostics.json.gz", diag),
           "history_augmentation": r["history_augmentation"], "parameter_change": r["parameter_change"],
           "actor_pt_sha256": paths.sha_file(dest / "actor.pt"), "train_seconds": r["seconds"],
           "wall_seconds": time.time() - t0, "device": str(device), "stack": run_stack(device)}
    if expected_identity(arm, fold, seed, d) != ident:
        raise RuntimeError(f"{dest}: inputs changed during training; retry with stable inputs")
    paths.write_json(dest / "result.json", out)
    for p in (resume, resume.with_suffix(".sha256")):
        p.unlink(missing_ok=True)
    hb(phase="done", update=r["n_updates"])
    return out


# ── held-out evaluation ──────────────────────────────────────────────────────────────────────────────────
def pack(rows):
    """Bundle rows as columns (small files). Inverse of `unpack`."""
    st = list(rows[0]["streams"][0])
    return {"n": len(rows), "bundle": {k: [r[k] for r in rows] for k in rows[0] if k != "streams"},
            "stream": {k: [[s[k] for s in r["streams"]] for r in rows] for k in st}}


def unpack(p):
    return [{**{k: v[i] for k, v in p["bundle"].items()},
             "streams": [{k: v[i][j] for k, v in p["stream"].items()} for j in range(N_SLOTS)]} for i in range(p["n"])]


def heldout_bundles(fold, seed, setting, design):
    cfg, _ = cells.config()
    n = design["final_bundles" if setting == PRIMARY else "sensitivity_bundles"]
    return B.fixed_bundles("eval", fold, seed, n, cfg, SETTINGS[setting]["starts"])


def evaluate_cell(arm, fold, seed, device="cpu", root=RESULTS, design=None, heartbeat=None):
    if not (Path(root) / OPENED).exists():
        raise RuntimeError("the held-out runs are sealed: run `python multifront.py open-heldout` first")
    st = cell_status(arm, fold, seed, root, design, require_actor=True)
    if st != "complete":
        raise RuntimeError(f"{name_of(arm, fold, seed)}: training cell is {st}")
    d, hb = design_of(design), heartbeat or (lambda **kw: None)
    r = paths.read_json(cell_dir(arm, fold, seed, root) / "result.json")
    cfg, _ = cells.config()
    model, rec = X.load(fold, seed, T.ROLLOUT_DEVICE, d["enc_home"])
    actor = AnnounceActor(True, T.ARMS[arm].listens).to(T.ROLLOUT_DEVICE)
    actor.configure_reliability(model)
    actor.load_state_dict(torch.load(cell_dir(arm, fold, seed, root) / "actor.pt", map_location=T.ROLLOUT_DEVICE, weights_only=True))
    bank = M.HistoryBank(model, cells.data.W, T.ROLLOUT_DEVICE)
    dest, final, hashes = cell_dir(arm, fold, seed, root, "heldout"), {}, {}
    for k, s in SETTINGS.items():
        hb(phase=f"heldout {k}", update=r["n_updates"])
        rows = EV.evaluate(actor, heldout_bundles(fold, seed, k, d), bank, cfg, S.SETTINGS[s["world"]],
                           T.ROLLOUT_DEVICE, k, s["muted"])
        hashes[k] = write_gz(dest / f"rows_{k}.json.gz", pack(rows))
        final[k] = EV.summarise(rows)
    paths.write_json(dest / "eval.json", {
        "pilot": PILOT, "arm": arm, "fold": fold, "seed": seed, "cell_identity_sha256": r["identity_sha256"],
        "actor_pt_sha256": r["actor_pt_sha256"], "final": final, "rows_sha256": hashes,
        "bundles": {k: final[k]["bundles"] for k in final}, "stack": run_stack(device), "code": code_identity()})
    hb(phase="done", update=r["n_updates"])
    return final


# ── checks ───────────────────────────────────────────────────────────────────────────────────────────────
def close(a, b, tol=1e-9):
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) == set(b) and all(close(a[k], b[k], tol) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(close(x, y, tol) for x, y in zip(a, b))
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    if num(a) and num(b):
        return math.isfinite(a) and math.isfinite(b) and abs(a - b) <= tol * max(1.0, abs(a), abs(b))
    return a == b


def cell_status(arm, fold, seed, root=RESULTS, design=None, require_actor=False, stack=None, encoder_here=True):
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
        diag, d = read_gz(dest / "diagnostics.json.gz"), design_of(design)
        ticks = d["budget"] * T.ARMS[arm].budget_factor
        n = T.n_updates_of(ticks, d["hp"])
        if [x["update"] for x in diag] != list(range(1, n + 1)) or r["n_updates"] != n or r["ticks"] != ticks:
            return "invalid: the training budget was not used exactly"
        c = r["curve"]
        if [x["update"] for x in c] != [0] + T.eval_updates(n, d["hp"]["n_evals"]) or c[0]["selectable"]:
            return "invalid: checkpoint curve"
        best = max(c[1:], key=lambda x: (x["val_E1"], x["val_P1"], -x["update"]))
        if r["best_update"] != best["update"] or not close([EV.value(r["selected"], m) for m in ("E1", "P1")],
                                                           [best["val_E1"], best["val_P1"]]):
            return "invalid: the selected checkpoint does not follow the rule"
        if require_actor and paths.sha_file(dest / "actor.pt") != r["actor_pt_sha256"]:
            return "invalid: actor.pt missing or changed"
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as ex:
        return f"invalid: malformed cell ({type(ex).__name__}: {ex})"
    return "complete"


def check_rows(rows, bundles, world):
    """None, or why the held-out rows cannot be the result of these bundles in this world."""
    if len(rows) != len(bundles):
        return f"{len(rows)} rows for {len(bundles)} bundles"
    for i, (x, b) in enumerate(zip(rows, bundles)):
        if any(x[k] != v for k, v in b.key.items()):
            return f"row {i} belongs to another bundle"
        st = x["streams"]
        for s, sp, off in zip(st, b.specs, b.offsets):
            reached = s["goal_progress"] >= 1
            if (s["run"], s["offset"], s["horizon"], s["p1"]) != (sp.run_id, off, sp.horizon, int(sp.p1)):
                return f"row {i}: stream differs from its recording"
            if s["completed"] != 1 or s["protected"] != int(not reached) or (not reached and s["length"] != s["horizon"]):
                return f"row {i}: protection disagrees with the goal counter"
            if not 0 <= s["dwell"] <= s["length"] <= s["horizon"] or \
                    not s["lure_chains"] <= s["redirects_engaged"] <= s["redirects"] <= s["handoffs_reserved"]:
                return f"row {i}: event counts are inconsistent"
        if x["commands"] != sum(s["length"] for s in st) or x["grants"] + x["denials"] != x["high_requests"] \
                or x["grants"] != x["env_high_executed"] or x["grants"] > world.k * x["ticks"] \
                or not math.isclose(x["env_reward"], sum(s["reward"] for s in st) - x["env_cost"], abs_tol=1e-6):
            return f"row {i}: counters disagree with the simulator totals"
    return None


def heldout_status(arm, fold, seed, root=RESULTS, design=None):
    dest = cell_dir(arm, fold, seed, root, "heldout")
    if not (dest / "eval.json").exists():
        return "missing"
    try:
        e = paths.read_json(dest / "eval.json")
        r = paths.read_json(cell_dir(arm, fold, seed, root) / "result.json")
        if (e["arm"], e["fold"], e["seed"]) != (arm, fold, seed) or e["cell_identity_sha256"] != r["identity_sha256"] \
                or e["actor_pt_sha256"] != r["actor_pt_sha256"] or e["code"] != code_identity():
            return "invalid: evaluation of another cell or another code version"
        if set(e["final"]) != set(SETTINGS) or set(e["rows_sha256"]) != set(SETTINGS):
            return "invalid: not exactly the declared settings"
        d = design_of(design)
        for k, s in SETTINGS.items():
            if paths.sha_file(dest / f"rows_{k}.json.gz") != e["rows_sha256"][k]:
                return f"invalid: rows_{k} changed"
            rows = unpack(read_gz(dest / f"rows_{k}.json.gz"))
            why = check_rows(rows, heldout_bundles(fold, seed, k, d), S.SETTINGS[s["world"]])
            if why:
                return f"invalid: {k}: {why}"
            if not close(e["final"][k], EV.summarise(rows)):
                return f"invalid: {k}: stored summary differs from its rows"
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as ex:
        return f"invalid: malformed evaluation ({type(ex).__name__}: {ex})"
    return "complete"
