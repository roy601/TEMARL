# -*- coding: utf-8 -*-
"""EEMARL v3, Stages 5-6: the confirmation (CRITERIA_v3.md), run once per dataset.

The study owner's decisions (2026-12-29 and 2026-12-30), PLAN.md sections 5.9, 5.10 and 7:
  - arms: EEMARL v3 (MAPPO with counterfactual credit, `mappo_cf`; `mappo_cf_priv` only if Stage 4 0.5 passes its
    stop rule), comparator (a) (a rule, no training) and strict IPPO (`ippo`, a reported ablation). No other arm.
  - only comparator (a) decides: per dataset, the four endpoints against (a), Holm-adjusted (4 tests).
  - comparator (a): CAM-LDS `joint:predicted_burn+low[DMZ,LAN,User]` (2026-12-28); CasinoLimit (goal privesc)
    `joint:predicted_sum+low[start,bastion,meet]`, the strongest deployable rule by E1 (ties: P1, then cost) of the
    CasinoLimit zone-standing addendum (results/standing_zones_cl, 2026-12-30).
  - no third dataset (future work): CAM-LDS and CasinoLimit attacks were all analysed before, so this is a
    re-confirmation on new draws (new seeds, new bundles), not an independent test.

Everything is Stage 4 0.3's (the values of v3_stage4.py 0.5, which keeps 0.3's): Stage 3b start (BC of comparator
(a), team scope), warm scale 0.125, budget 1,392,640 ticks (340 updates), KL anchor 0 from update 44, critic warm-up
10, 10 checkpoints, c* = the start's cost, the selection rule, C10 for the credit arm and C00 for strict IPPO.
v3_stage3b.py and v3_stage4.py are not changed; their functions run here. For CasinoLimit, the teacher of
v3_stage3b and v3_stage4 is set in this process only (configure(); tested in test_confirm.py).

Order: the study owner freezes CRITERIA_v3.md (its hash goes into FROZEN_CRITERIA_SHA) BEFORE --starts; --starts,
--cells and --open refuse (exit 3) while it is not frozen or differs from the hash, and every step of a run must use
the code and criteria its --starts recorded (MANIFEST.json).

Steps (one dataset at a time; each step keeps finished work and can be run again):
  --encoders   encoder v3 of every fold, each checked against its record. The development folds' encoders exist
               (Stage 2); the others are trained once with v3_encoder's own training functions, without scoring
               (a fold's select runs are the next fold's evaluation runs), and committed.
  --starts     the BC starts (Stage 3b's run_cell) of every fold x seed, then Stage 3b's gate (within 2% of the
               teacher on every endpoint, over every fold and seed). Exit 2 if the gate fails.
  --cells      the learned arms x folds x seeds (Stage 4's train_cell: training runs; selection on select runs).
  --open       THE OPENING (the study owner's decision; once): comparator (a), the start and every arm's chosen
               checkpoint on the evaluation runs (480 bundles per fold x seed), then CONFIRMATION.md. It refuses
               unless every start and cell is done.
  --report     CONFIRMATION.md / .json from the opened jobs (no simulation).
  --dev-starts development check before the freeze: the BC starts of the development folds (seeds 10-14), their
               gate, and the teacher's score = the zone-standing addendum's exactly.
  --smoke      tiny starts and cells, and a dry opening on SELECT bundles, in a temporary folder.

  python v3_confirm.py --dataset camlds --encoders
  python v3_confirm.py --dataset camlds --starts --cells --workers 12 --tag pc2
  python v3_confirm.py --dataset camlds --open --workers 12 --tag pc2      (after the freeze, by instruction)

Before the opening, no code path of this file builds an evaluation bundle: in every process the frozen
fixed_bundles refuses split "eval" (configure(opening=False)), and the training and selection code of Stages 3b
and 4 reads training and select runs only.
"""
from __future__ import annotations

import argparse
import hashlib
import platform
import json
import shutil
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

import v3_setup as V  # noqa: E402  first

VERSION = "EEMARL v3 confirmation 0.2 (2026-12-30)"
HERE = V.HERE
CRITERIA = HERE / "CRITERIA_v3.md"
FROZEN_CRITERIA_SHA = "a81fe7ce43d52c747e93b18949bec9052fef3c56f3b64871f50df3745f5d5319"
# revision 1 (condition 1 = P(better) >= 0.75), frozen 2026-12-30 by the study owner before any confirmation
# training; the first freeze (1750fc5607e1, commit edadf6133) had a minimum per endpoint (CRITERIA_v3 section 10).
# --starts, --cells and --open check it.

DATASETS = {
    "camlds": {"goal": None, "base": "joint:predicted_burn", "zones": (0, 1, 2),
               "name": "joint:predicted_burn+low[DMZ,LAN,User]", "decisive": ("MF1", "MF3", "MF4"),
               "reported": ("MF2", "MF5")},
    "casinolimit": {"goal": "privesc", "base": "joint:predicted_sum", "zones": (0, 1, 2),
                    "name": "joint:predicted_sum+low[start,bastion,meet]", "decisive": ("CL1", "CL3", "CL4"),
                    "reported": ("CL2", "CL5")},
}
V3_ARM = "mappo_cf"                 # EEMARL v3; "mappo_cf_priv" only if Stage 4 0.5 reaches its stop rule
ABLATION_ARM = "ippo"               # strict IPPO: "parameter-shared IPPO with team observations and a local critic"
ARMS = (V3_ARM, ABLATION_ARM)
SCALE = 0.125
SEEDS = tuple(range(20, 30))        # new: v3 development used 10-19
DEV_SEEDS = tuple(range(10, 15))    # --dev-starts only (Stage 3b's development seeds)
EVAL_BUNDLES = 480                  # mf_bundles.FINAL_BUNDLES, the setting that decides
METRICS = ("E1", "P1", "depth", "cost_per_engaged")
BETTER = {"E1": 1, "P1": 1, "depth": 1, "cost_per_engaged": -1}
GAMMA = 0.75                        # condition 1 (revision 1, CRITERIA_v3 sections 4 and 10): an endpoint's gain is
# meaningful if P(EEMARL v3 better than (a)) over the paired (fold, seed) runs of the decisive folds is >= GAMMA, the
# threshold of Bouthillier et al. (MLSys 2021), used for RL by Agarwal et al. (NeurIPS 2021). The same for all four
# endpoints and both datasets; ties count 1/2.
BOOT_RESAMPLES = 2000               # its percentile-bootstrap 95% interval, seeds resampled within each fold
BOOT_SEED = 20261230                # fixed, so the interval is reproducible (it is reported, it does not decide)
MINIMUM_FIRST_FREEZE = {"E1": (0.5, False), "P1": (0.03, False), "depth": (0.5, False),
                        "cost_per_engaged": (0.05, True)}
# (value, relative): relative = a share of comparator (a)'s level. The first freeze's minima (2026-12-30, commit
# edadf6133; PLAN 7's of 2026-12-28, with CasinoLimit's depth +0.45, half of its measured headroom 0.91). Since
# revision 1 they decide nothing: CONFIRMATION.md reports, per endpoint, whether each was reached and whether the
# first freeze's rule would have passed.
MINIMUM_FIRST_FREEZE_OF = {"camlds": MINIMUM_FIRST_FREEZE,
                           "casinolimit": dict(MINIMUM_FIRST_FREEZE, depth=(0.45, False))}
GUARD_P1 = 0.02                     # E1 passes only if P1 loses at most 0.02 against (a)
GUARD_E1 = 0.05                     # P1 and cost pass only if E1 loses at most 5% of (a)'s E1
ALPHA = 0.05
SMOKE = {"folds": {"camlds": ("MF1",), "casinolimit": ("CL1",)}, "seeds": (20,), "open_bundles": 24}
ENCODERS_FROZEN = {                 # every fold's encoder v3 weights sha256 (CRITERIA_v3 section 8), checked each step
    "camlds": {"MF1": "31ac1685245b3b776b66a61813c3141adb47558052d971af39d2fe67a75e3b68",
               "MF2": "2a1cb4839317ef2dd8312c75cbbf5e708a651fe0002b27c0b4cffb9ffd8335f2",
               "MF3": "f4a1bd909d9a9251108fbabebd02d3084f8c85a069d576a4d7119172feda3aba",
               "MF4": "f14eaa356523a57856b035326ed04c26031735c4eb99a692e756a3c65ccaf3c8",
               "MF5": "256e8f6f01b440f950d5893bf9e846a26adbbc0fb6f96f6f21b727ed180cdf15"},
    "casinolimit": {"CL1": "a8af1e3711b35f7176b5fe80f94a8be9e9f928a535a4e3042955eb1b72758a39",
                    "CL2": "5196903db2d629778315ea93ba05def399e8860d32fdaecc5f5675b77df18ee9",
                    "CL3": "603dc7da52c74763b5dc067b4b952ec231504ecbe8fb1736c580adf0603ad377",
                    "CL4": "238a2952bd35681c06539a821bb528aa4750258f09eef115151d9b4908c8c03f",
                    "CL5": "625072917aaaee0566eaed1acec434a2dbcc8ad08d1100c666a12801bccdec5b"}}


def _sha_file(p):
    return hashlib.sha256(Path(p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


_LOADED = _sha_file(Path(__file__))
_OPENING = {"allowed": False}


# ── the world of this process ────────────────────────────────────────────────────────────────────────────────────
def _guard_bundles(w):
    """The frozen fixed_bundles of this process, refusing the evaluation split unless the opening allows it."""
    B = w.B
    if getattr(B.fixed_bundles, "_v3_guard", False):
        return
    frozen = B.fixed_bundles

    def fixed_bundles(split, *a, **k):
        if split == "eval" and not _OPENING["allowed"]:
            raise PermissionError("evaluation bundles before the opening (v3_confirm.py --open only)")
        return frozen(split, *a, **k)

    fixed_bundles._v3_guard = True
    fixed_bundles._frozen = frozen
    B.fixed_bundles = fixed_bundles


def configure(dataset, opening=False):
    """Load the dataset's world and set comparator (a) as the teacher of v3_stage3b / v3_stage4 in this process.
    CAM-LDS: the files' own teacher (checked). CasinoLimit: A_BASE, A_ZONES, A_NAME and TEACHER are set here."""
    d = DATASETS[dataset]
    w = V.load(dataset, d["goal"])
    _guard_bundles(w)
    _OPENING["allowed"] = bool(opening)
    import v3_stage3 as S3
    import v3_stage3b as S3B
    import v3_stage4 as S4
    S3._torch()
    if dataset == "camlds":
        if (S3B.A_BASE, tuple(S3B.A_ZONES), S3B.A_NAME, S4.TEACHER) != (d["base"], d["zones"], d["name"], d["name"]):
            raise RuntimeError("v3_stage3b / v3_stage4 no longer hold CAM-LDS's comparator (a)")
    else:
        import v3_cl_standing as CLS
        if CLS.zone_name(d["base"], d["zones"]) != d["name"]:
            raise RuntimeError("CasinoLimit's comparator (a) name does not match its zones")
        p = V.RESULTS / "standing_zones_cl" / "STANDING_ZONES_CL.json"
        if not p.exists() or json.loads(p.read_text("utf-8")).get("choice") != d["name"]:
            raise RuntimeError(f"{p.relative_to(HERE)}: its choice is not {d['name']}")
        S3B.A_BASE, S3B.A_ZONES, S3B.A_NAME = d["base"], tuple(d["zones"]), d["name"]
        S4.TEACHER = d["name"]
    S3B.DATASET = S4.DATASET = S3.DATASET = dataset
    if S4.SB() is not S3B or S4.ARM_CONFIG[V3_ARM] != "C10" or S4.ARM_CONFIG[ABLATION_ARM] != "C00":
        raise RuntimeError("Stage 4's arms or configurations differ from the confirmation's")
    return w


def _init_worker(dataset, opening=False):
    configure(dataset, opening)


def code_identity(dataset):
    if _sha_file(Path(__file__)) != _LOADED:
        raise RuntimeError("v3_confirm.py changed while this process was running. Restart it.")
    import v3_stage4 as S4
    return V.world().paths.fingerprint({"stage4": S4.code_identity(), "confirm": _LOADED, "version": VERSION,
                                        "dataset": dataset, "spec": DATASETS[dataset], "arms": list(ARMS),
                                        "seeds": list(SEEDS), "scale": SCALE})


def root_of(dataset, tag):
    if not tag or not all(c.isalnum() or c in "-_" for c in tag):
        raise ValueError("tag: letters, digits, - and _ only")
    return V.RESULTS / f"confirm_{dataset}_{tag}"


def start_root(root):
    import v3_stage3b as S3B
    return Path(root) / "starts" / "cells" / S3B.ARM


def folds_of(dataset, smoke=False):
    return SMOKE["folds"][dataset] if smoke else V.world().folds


def seeds_of(smoke=False):
    return SMOKE["seeds"] if smoke else SEEDS


# ── encoders ─────────────────────────────────────────────────────────────────────────────────────────────────────
def encoder_path(dataset, fold):
    return V.RESULTS / "encoder" / dataset / fold / "weights.npz"


def train_encoder(data, fold, out_dir):
    """v3_encoder.run_fold's training without its select-run scoring: the same split, ensemble fit (early stopping on
    the inner split of the training runs, refit on all training runs) and export, so the same weights. In the
    five-fold cycle a fold's select runs are the next fold's evaluation runs (MF2 -> MF3, MF3 -> MF4, MF5 -> MF1;
    CL2 -> CL3, CL3 -> CL4, CL5 -> CL1), so nothing is scored on them here."""
    import v3_encoder as X
    t0 = time.time()
    sp = X.split(fold)
    nets, rec = X.fit_ensemble(data, sp, X.SEEDS, X.MAX_EPOCHS)
    W, sha = X.export(nets, X.known_sets(data, sp["train"]))
    out_dir.mkdir(parents=True, exist_ok=True)
    np.savez(out_dir / "weights.npz", **W)
    return {"fold": fold, "weights_sha256": sha, "split": {k: v for k, v in sp.items() if k != "select"},
            "training": rec, "seconds": time.time() - t0, "select_scored": False}


def encoder_records(dataset):
    """{fold: weights sha} of the records: Stage 2's ENCODER.json (development folds) and CONFIRM_FOLDS.json."""
    out = {}
    e = V.RESULTS / "encoder" / dataset / "ENCODER.json"
    if e.exists():
        out.update({x["fold"]: x["weights_sha256"] for x in json.loads(e.read_text("utf-8"))["folds"]})
    c = V.RESULTS / "encoder" / dataset / "CONFIRM_FOLDS.json"
    if c.exists():
        for f, x in json.loads(c.read_text("utf-8"))["folds"].items():
            if f in out and out[f] != x["weights_sha256"]:
                raise RuntimeError(f"{dataset} {f}: two encoder records differ")
            out[f] = x["weights_sha256"]
    return out


def encoders(dataset, train=True):
    """Every fold's encoder v3, each checked against its record. Missing ones are trained with train_encoder when
    `train` (records: results/encoder/<dataset>/CONFIRM_FOLDS.json). -> {fold: weights sha}."""
    import v3_encoder as X
    import v3_rules as R
    w = V.world()
    rec_path = V.RESULTS / "encoder" / dataset / "CONFIRM_FOLDS.json"
    shas, data = {}, None
    for f in w.folds:
        p = encoder_path(dataset, f)
        if not p.exists():
            if not train:
                raise FileNotFoundError(f"{p.relative_to(HERE)}: run `python v3_confirm.py --dataset {dataset} "
                                        f"--encoders` (or git pull)")
            data = data or X.Data()
            r = train_encoder(data, f, p.parent)
            rec = json.loads(rec_path.read_text("utf-8")) if rec_path.exists() else {"version": VERSION, "folds": {}}
            rec["folds"][f] = dict(r, code=V.code_identity(), version=VERSION)
            rec["written"] = time.strftime("%Y-%m-%dT%H:%M:%S")
            rec_path.parent.mkdir(parents=True, exist_ok=True)
            w.paths.write_json(rec_path, rec)
            print(f"encoder {dataset} {f}: trained in {r['seconds']:.0f}s (no select-run scoring)", flush=True)
        shas[f] = R.predictor_of(f).sha
    recs = encoder_records(dataset)
    bad = [f for f in w.folds if recs.get(f) != shas[f]]
    if bad:
        raise RuntimeError(f"{dataset}: encoder weights differ from their records in {bad}")
    if shas != ENCODERS_FROZEN[dataset]:
        raise RuntimeError(f"{dataset}: the encoders are not the ones CRITERIA_v3 lists (ENCODERS_FROZEN)")
    return shas


# ── starts and cells ─────────────────────────────────────────────────────────────────────────────────────────────
def _start_job(job):
    import v3_stage3b as S3B
    fold, seed, out, smoke = job
    r = S3B.run_cell(fold, seed, Path(out), smoke)
    return fold, seed, r["seconds"], r["agreement"]["agent"]


def _cell_job(job):
    import v3_stage4 as S4
    arm, fold, seed, out, smoke, sroot = job
    r = S4.train_cell(arm, SCALE, fold, seed, Path(out), smoke, Path(sroot))
    return arm, fold, seed, r["seconds"], r["chosen_update"], S4.val(r["score"]["chosen"], "E1"), \
        S4.val(r["score"]["start"], "E1"), r["problems"]


def _pool(dataset, jobs, fn, workers, show, opening=False):
    t0 = time.time()
    if workers <= 1:
        for k, j in enumerate(jobs, 1):
            show(k, len(jobs), fn(j), time.time() - t0)
        return
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_worker, initargs=(dataset, opening)) as ex:
        futs = [ex.submit(fn, j) for j in jobs]
        for k, fu in enumerate(as_completed(futs), 1):
            show(k, len(jobs), fu.result(), time.time() - t0)


def run_starts(dataset, root, workers, smoke=False, folds=None, seeds=None):
    import v3_stage3b as S3B
    now, jobs = S3B.code_identity(), []
    folds, seeds = tuple(folds or folds_of(dataset, smoke)), tuple(seeds or seeds_of(smoke))
    for s in seeds:
        for f in folds:
            d = S3B.cell_dir(Path(root) / "starts", f, s)
            p = d / "result.json"
            if p.exists() and not smoke:
                old = json.loads(p.read_text("utf-8"))
                if old.get("code") == now and (d / "actor.pt").exists() and old.get("teacher") == S3B.A_NAME:
                    continue
            jobs.append((f, s, str(d), smoke))
    print(f"starts: {len(jobs)} to run ({len(folds) * len(seeds) - len(jobs)} already done)", flush=True)
    _pool(dataset, jobs, _start_job, workers,
          lambda k, n, r, t: print(f"[{k}/{n}] start {r[0]} s{r[1]}: {r[2]:.0f}s, agreement {r[3]:.4f} ({t:.0f}s)",
                                   flush=True))
    return S3B.report(Path(root) / "starts", folds, seeds)


def run_cells(dataset, root, workers, smoke=False, arms=ARMS):
    import v3_stage4 as S4
    now, jobs, folds, seeds = S4.code_identity(), [], folds_of(dataset, smoke), seeds_of(smoke)
    for s in seeds:                                  # seed first: a run that stops early keeps whole seeds
        for f in folds:
            for arm in arms:
                d = S4.cell_dir(root, arm, SCALE, f, s)
                p = d / "result.json"
                if p.exists() and not smoke:
                    old = json.loads(p.read_text("utf-8"))
                    if old.get("code") == now and (d / "actor.pt").exists():
                        continue
                jobs.append((arm, f, s, str(d), smoke, str(start_root(root))))
    print(f"cells: {len(jobs)} to run ({len(folds) * len(seeds) * len(arms) - len(jobs)} already done)", flush=True)
    _pool(dataset, jobs, _cell_job, workers,
          lambda k, n, r, t: print(f"[{k}/{n}] {r[0]} {r[1]} s{r[2]}: {r[3]:.0f}s, chosen update {r[4]}, E1 (select "
                                   f"runs) {r[5]:.3f} (start {r[6]:.3f}){' PROBLEM ' + '; '.join(r[7]) if r[7] else ''}"
                                   f" ({t:.0f}s)", flush=True))


def status(dataset, root, smoke=False):
    """Problems that stop the opening: missing or stale starts and cells, a failed start gate."""
    import v3_stage3b as S3B
    import v3_stage4 as S4
    problems, folds, seeds = [], folds_of(dataset, smoke), seeds_of(smoke)
    s3b, s4 = S3B.code_identity(), S4.code_identity()
    for f in folds:
        for s in seeds:
            d = S3B.cell_dir(Path(root) / "starts", f, s)
            r = json.loads((d / "result.json").read_text("utf-8")) if (d / "result.json").exists() else None
            if r is None or r.get("code") != s3b or not (d / "actor.pt").exists() or r.get("teacher") != S3B.A_NAME:
                problems.append(f"start {f} s{s} missing or written with other code")
            for arm in ARMS:
                d = S4.cell_dir(root, arm, SCALE, f, s)
                r = json.loads((d / "result.json").read_text("utf-8")) if (d / "result.json").exists() else None
                if r is None or r.get("code") != s4 or not (d / "actor.pt").exists():
                    problems.append(f"cell {arm} {f} s{s} missing or written with other code")
                elif r.get("problems"):
                    problems.append(f"cell {arm} {f} s{s}: {'; '.join(r['problems'])}")
    gate = Path(root) / "starts" / "STAGE3B.json"
    if not smoke and (not gate.exists() or not json.loads(gate.read_text("utf-8"))["gate"]["passed"]):
        problems.append("the start gate has not passed")
    if not smoke:
        try:
            check_manifest(dataset, root)
        except RuntimeError as e:
            problems.append(str(e))
    return problems


# ── the opening ──────────────────────────────────────────────────────────────────────────────────────────────────
def criteria_sha():
    return _sha_file(CRITERIA) if CRITERIA.exists() else None


def require_frozen():
    """The confirmation's starts, cells and opening run only under frozen criteria (frozen BEFORE the training)."""
    if FROZEN_CRITERIA_SHA is None:
        raise PermissionError("CRITERIA_v3.md is not frozen (FROZEN_CRITERIA_SHA is None): the confirmation refuses")
    if criteria_sha() != FROZEN_CRITERIA_SHA:
        raise PermissionError("CRITERIA_v3.md differs from its frozen hash: the confirmation refuses")


def check_manifest(dataset, root, write=False):
    """root/MANIFEST.json: the code identity (this file + Stages 3b and 4), the criteria hash, the encoder records and
    the computer the run started with. Every later step must run with the same."""
    p = Path(root) / "MANIFEST.json"
    now = {"version": VERSION, "dataset": dataset, "code": code_identity(dataset), "criteria_sha256": criteria_sha(),
           "encoders": encoder_records(dataset), "computer": platform.node()}
    if p.exists():
        old = json.loads(p.read_text("utf-8"))
        if {k: old.get(k) for k in now} != now:
            raise RuntimeError(f"{p}: this confirmation run was started with other code, criteria or encoders, or on "
                               "another computer (the actors stay where they were trained)")
    elif write:
        Path(root).mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(dict(now, started=time.strftime("%Y-%m-%dT%H:%M:%S")), indent=1), encoding="utf-8")
    else:
        raise RuntimeError(f"{p} is missing: the run was not started by --starts")


def _load_cell_actor(root, arm, fold, seed):
    import v3_stage4 as S4
    torch = S4._torch()
    d = S4.cell_dir(root, arm, SCALE, fold, seed)
    res = json.loads((d / "result.json").read_text("utf-8"))
    actor = S4.make_actor(seed)
    actor.load_state_dict(torch.load(d / "actor.pt", weights_only=True))
    if S4.SB().weights_sha(actor) != res["weights_sha256"]:
        raise RuntimeError(f"{d / 'actor.pt'}: weights differ from the cell's result")
    return actor.eval(), res


def _open_job(job):
    """One (fold, seed) on its opening bundles: comparator (a), the start, every arm's chosen checkpoint."""
    import v3_headroom as HR
    import v3_rules as R
    import v3_stage3b as S3B
    import v3_stage4 as S4
    fold, seed, root, out, split, n = job
    w = V.world()
    t0 = time.time()
    HR._R = R
    bundles = w.B.fixed_bundles(split, fold, int(seed), int(n), w.cfg, "aligned")
    keys = w.paths.fingerprint([[b.key.get("runs"), b.key.get("offsets")] for b in bundles])
    rows, _, goals = HR.play(S3B.make_rule(S3B.A_BASE, S3B.A_ZONES, fold), bundles, fold)
    res = {"version": VERSION, "fold": fold, "seed": int(seed), "split": split, "bundles": len(bundles),
           "bundle_keys_sha256": keys, "runs": sorted({r for b in bundles for r in b.key["runs"]}),
           "summary": {"a": HR.summary_of(rows)}, "goal_commands": {"a": goals}, "agreement": {}, "chosen": {}}
    bc, start_res, _ = S4.load_start(fold, seed, start_root(root))
    start = S4.warm(bc, SCALE).eval()
    ev = S4.evaluate(start, bundles, fold)
    res["summary"]["start"], res["agreement"]["start"], res["goal_commands"]["start"] = ev
    res["start_weights_sha256"] = start_res["weights_sha256"]
    for arm in ARMS:
        actor, cell = _load_cell_actor(root, arm, fold, seed)
        res["summary"][arm], res["agreement"][arm], res["goal_commands"][arm] = S4.evaluate(actor, bundles, fold)
        res["chosen"][arm] = {"update": cell["chosen_update"], "weights_sha256": cell["weights_sha256"]}
    res.update(code=code_identity(V.world().dataset), encoders=R.encoder_ids(), seconds=time.time() - t0)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    return fold, seed, res["seconds"], {k: S4.val(v, "E1") for k, v in res["summary"].items()}


def open_dataset(dataset, root, workers, smoke=False):
    """THE OPENING (split 'eval'), or with smoke a dry run of the same code on SELECT bundles."""
    split = "select" if smoke else "eval"
    if not smoke:
        require_frozen()
        check_manifest(dataset, root)
    problems = status(dataset, root, smoke)
    if problems:
        raise RuntimeError("the opening needs every start and cell: " + "; ".join(problems[:5]) +
                           (f" (+{len(problems) - 5} more)" if len(problems) > 5 else ""))
    od = Path(root) / ("open" if not smoke else "open_dry")
    od.mkdir(parents=True, exist_ok=True)
    now = code_identity(dataset)
    marker = od / "OPENED.json"
    if marker.exists():
        m = json.loads(marker.read_text("utf-8"))
        if m.get("code") != now:
            raise RuntimeError(f"{marker}: opened before with other code; the opening is done once")
    else:
        marker.write_text(json.dumps({"version": VERSION, "dataset": dataset, "split": split, "code": now,
                                      "criteria_sha256": criteria_sha(), "opened": time.strftime("%Y-%m-%dT%H:%M:%S")},
                                     indent=1), encoding="utf-8")
    n = SMOKE["open_bundles"] if smoke else EVAL_BUNDLES
    jobs = []
    for s in seeds_of(smoke):
        for f in folds_of(dataset, smoke):
            p = od / "jobs" / f"{f}_s{s}.json"
            if p.exists() and json.loads(p.read_text("utf-8")).get("code") == now:
                continue
            jobs.append((f, s, str(root), str(p), split, n))
    print(f"opening ({split}): {len(jobs)} jobs to run", flush=True)
    _OPENING["allowed"] = not smoke                   # this process too (workers <= 1 runs the jobs here)
    try:
        _pool(dataset, jobs, _open_job, workers,
              lambda k, nn, r, t: print(f"[{k}/{nn}] {r[0]} s{r[1]}: {r[2]:.0f}s, E1 " +
                                        ", ".join(f"{a} {e:.3f}" for a, e in r[3].items()) + f" ({t:.0f}s)",
                                        flush=True),
              opening=not smoke)
    finally:
        _OPENING["allowed"] = False
    return report(dataset, root, smoke)


# ── the decision (CRITERIA_v3) ───────────────────────────────────────────────────────────────────────────────────
def holm(pvals):
    """Holm step-down adjusted p values (same order as given; None stays None)."""
    idx = sorted((p, k) for k, p in enumerate(pvals) if p is not None)
    adj, run = [None] * len(pvals), 0.0
    m = len(idx)
    for r, (p, k) in enumerate(idx):
        run = max(run, min(1.0, (m - r) * p))
        adj[k] = run
    return adj


def _val(s, m):
    v = s.get(m) if s else None
    return v.get("value") if isinstance(v, dict) else v


def prob_better(x, a, m, folds, resamples=BOOT_RESAMPLES, seed=BOOT_SEED):
    """P(arm better than comparator (a)) on endpoint m: the share of paired (fold, seed) runs of `folds` in which the
    arm is better (ties count 1/2), as Bouthillier et al. 2021 (section 4.1, appendix C.4) estimate P(A > B). Its 95%
    interval is a percentile bootstrap that resamples the seeds within each fold (stratified, as Agarwal et al.
    2021). x, a: {fold: {seed: summary}}. -> None without pairs."""
    d = {}
    for f in folds:
        for s in sorted(set(x.get(f, {})) & set(a.get(f, {}))):
            vx, va = _val(x[f][s], m), _val(a[f][s], m)
            if vx is not None and va is not None:
                d.setdefault(f, []).append(BETTER[m] * (vx - va))
    if not d:
        return None
    arr = {f: np.asarray(v, dtype=float) for f, v in d.items()}

    def score(dd):
        return float(np.mean(np.concatenate([(v > 0) + 0.5 * (v == 0) for v in dd.values()])))

    rng = np.random.default_rng(seed)
    boots = [score({f: rng.choice(v, size=v.size, replace=True) for f, v in arr.items()}) for _ in range(resamples)]
    allv = np.concatenate(list(arr.values()))
    return {"p": score(arr), "low": float(np.percentile(boots, 2.5)), "high": float(np.percentile(boots, 97.5)),
            "wins": int((allv > 0).sum()), "ties": int((allv == 0).sum()), "n": int(allv.size),
            "by_fold": {f: score({f: v}) for f, v in arr.items()}}


def decide(per, arm, decisive, dataset):
    """per: {'a' | arm: {fold: {seed: summary}}}. The four endpoints of `arm` against comparator (a) on the decisive
    folds (CRITERIA_v3 section 4, revision 1): meaningful (P(better) >= GAMMA), Holm, all decisive folds, the guard.
    Also, reported only: the first freeze's minimum per endpoint, reached or not, and whether the first freeze's rule
    (its minimum instead of P(better)) would have passed. -> {metric: {...}}."""
    import v3_headroom as HR
    sub = lambda k: {f: per[k][f] for f in decisive if f in per[k]}
    a, x = sub("a"), sub(arm)
    lv_a = {m: HR.level(a, m) for m in METRICS}
    c = {m: HR.contrast(x, a, m) for m in METRICS}
    adj = holm([None if c[m] is None else c[m].get("p_two_sided") for m in METRICS])
    out = {}
    for k, m in enumerate(METRICS):
        cm = c[m]
        if cm is None:
            out[m] = {"passed": False, "why": "no data"}
            continue
        gain = BETTER[m] * cm["mean"]
        pb = prob_better(x, a, m, decisive)
        folds_better = sum(BETTER[m] * v > 0 for v in cm["by_fold"].values())
        checks = {"meaningful": pb is not None and pb["p"] >= GAMMA,
                  "holm": adj[k] is not None and adj[k] < ALPHA and gain > 0,
                  "all_folds": folds_better == len(decisive) and cm["folds"] == len(decisive)}
        if m == "E1":
            p1 = c["P1"]
            checks["guard"] = p1 is not None and p1["mean"] >= -GUARD_P1
        elif m in ("P1", "cost_per_engaged"):
            e1 = c["E1"]
            checks["guard"] = e1 is not None and lv_a["E1"] is not None and e1["mean"] >= -GUARD_E1 * abs(lv_a["E1"])
        else:
            checks["guard"] = True
        val, rel = MINIMUM_FIRST_FREEZE_OF[dataset][m]
        need = val * abs(lv_a[m]) if rel else val
        rest = checks["holm"] and checks["all_folds"] and checks["guard"]
        out[m] = {"passed": all(checks.values()), "checks": checks, "contrast": cm, "gain": gain, "prob_better": pb,
                  "holm_p": adj[k], "folds_better": folds_better, "level_a": lv_a[m],
                  "first_freeze": {"minimum": need, "reached": gain >= need, "would_pass": gain >= need and rest}}
    return out


def report(dataset, root, smoke=False):
    import v3_headroom as HR
    od = Path(root) / ("open" if not smoke else "open_dry")
    d = DATASETS[dataset]
    per, problems, runs = {}, [], {}
    folds, seeds = folds_of(dataset, smoke), seeds_of(smoke)
    for f in folds:
        for s in seeds:
            p = od / "jobs" / f"{f}_s{s}.json"
            if not p.exists():
                problems.append(f"missing opening job {f} s{s}")
                continue
            j = json.loads(p.read_text("utf-8"))
            runs[f] = j["runs"]
            for k, v in j["summary"].items():
                per.setdefault(k, {}).setdefault(f, {})[s] = v
    decisive = tuple(f for f in d["decisive"] if f in folds) if not smoke else folds
    reported = tuple(f for f in d["reported"] if f in folds) if not smoke else ()
    out = {"version": VERSION, "written": time.strftime("%Y-%m-%dT%H:%M:%S"), "dataset": dataset, "goal": d["goal"],
           "comparator_a": d["name"], "arms": list(ARMS), "seeds": list(seeds), "decisive": decisive,
           "reported": reported, "split": "select (dry run)" if smoke else "eval", "problems": problems,
           "criteria_sha256": criteria_sha(), "frozen_criteria_sha256": FROZEN_CRITERIA_SHA}
    if not problems and per:
        lv = lambda k, fs: {m: HR.level({f: per[k][f] for f in fs}, m) for m in METRICS}
        out["levels"] = {k: {"decisive": lv(k, decisive), **({"reported": lv(k, reported)} if reported else {})}
                         for k in per}
        out["decision"] = decide(per, V3_ARM, decisive, dataset)
        out["ablation"] = decide(per, ABLATION_ARM, decisive, dataset)
        out["rule"] = {"gamma": GAMMA, "bootstrap_resamples": BOOT_RESAMPLES, "bootstrap_seed": BOOT_SEED,
                       "first_freeze_minima": {m: list(MINIMUM_FIRST_FREEZE_OF[dataset][m]) for m in METRICS}}
        out["v3_minus_ablation"] = {m: HR.contrast({f: per[V3_ARM][f] for f in decisive},
                                                   {f: per[ABLATION_ARM][f] for f in decisive}, m) for m in METRICS}
        out["reported_folds"] = ({m: HR.contrast({f: per[V3_ARM][f] for f in reported},
                                                 {f: per["a"][f] for f in reported}, m) for m in METRICS}
                                 if reported else {})
        out["passed"] = {m: out["decision"][m]["passed"] for m in METRICS}
    name = "CONFIRMATION" if not smoke else "CONFIRMATION_DRY"
    (Path(root) / f"{name}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    write_md(out, Path(root) / f"{name}.md")
    return out


def _f(x, d=3):
    return "–" if x is None else f"{x:.{d}f}"


def _c(c, d=3):
    if not c:
        return "–"
    ci = "" if c.get("low") is None else f" [{c['low']:+.{d}f}, {c['high']:+.{d}f}]"
    return f"{c['mean']:+.{d}f}{ci}"


def write_md(o, path):
    dry = o["split"] != "eval"
    L = [f"# EEMARL v3 confirmation: {o['dataset']}" + (" (DRY RUN on select bundles: not a result)" if dry else ""),
         "", f"{o['version']}; written {o['written']}. Comparator (a) `{o['comparator_a']}`; arms "
         f"{', '.join('`' + a + '`' for a in o['arms'])}; seeds {o['seeds'][0]}-{o['seeds'][-1]}; decisive folds "
         f"{', '.join(o['decisive'])}" + (f"; reported folds {', '.join(o['reported'])}" if o["reported"] else "") +
         f". Split: {o['split']}. CRITERIA_v3.md sha256 {str(o['criteria_sha256'])[:12]} (frozen "
         f"{str(o['frozen_criteria_sha256'])[:12]}).", "",
         "Every CAM-LDS and CasinoLimit attack was analysed in earlier studies: this is a re-confirmation on new draws "
         "(new seeds and bundles), not an independent test on new attacks.", ""]
    if o["problems"]:
        L += ["Problems: " + "; ".join(o["problems"])]
        path.write_text("\n".join(L) + "\n", encoding="utf-8")
        return
    L += ["## Levels (mean of the decisive fold means)", "", "| Arm | E1 | P1 | depth | cost per engaged |",
          "|---|---|---|---|---|"]
    for k, v in o["levels"].items():
        L.append(f"| {k} | " + " | ".join(_f(v["decisive"][m]) for m in METRICS) + " |")
    gamma = o.get("rule", {}).get("gamma", GAMMA)
    for title, key in (("EEMARL v3 against comparator (a): the decision (4 tests, Holm)", "decision"),
                       ("strict IPPO against comparator (a): reported ablation, not decisive", "ablation")):
        L += ["", f"## {title}", "", f"Meaningful: P(better than (a)) over the paired runs of the decisive folds "
              f"is at least {gamma:.2f} (ties count 1/2; 95% percentile-bootstrap interval, seeds resampled within "
              "each fold).", "", "| Endpoint | difference [95% CI] | P(better) [95% CI] (wins/pairs) | Holm p | "
              "folds better | guard | passed |", "|---|---|---|---|---|---|---|"]
        for m in METRICS:
            x = o[key][m]
            if "checks" not in x:
                L.append(f"| {m} | – | – | – | – | – | **no** ({x.get('why')}) |")
                continue
            ch, pb = x["checks"], x["prob_better"]
            pbs = "–" if not pb else f"{pb['p']:.2f} [{pb['low']:.2f}, {pb['high']:.2f}] ({pb['wins']}/{pb['n']})"
            L.append(f"| {m} | {_c(x['contrast'])} | {pbs}{'' if ch['meaningful'] else ' (no)'} "
                     f"| {_f(x['holm_p'], 4)}{'' if ch['holm'] else ' (no)'} | {x['folds_better']}/{len(o['decisive'])}"
                     f"{'' if ch['all_folds'] else ' (no)'} | {'yes' if ch['guard'] else 'no'} | "
                     f"**{'PASS' if x['passed'] else 'FAIL'}** |")
    if o.get("decision"):
        L += ["", "## EEMARL v3 against comparator (a) at the first freeze's minima (reported only; they decide "
              "nothing)",
              "", "The first freeze (2026-12-30) required a minimum mean difference instead of P(better). Revision 1 "
              "replaced it before any confirmation training (CRITERIA_v3 section 10). 'Would have passed' uses that "
              "minimum with the same Holm, fold and guard conditions.", "",
              "| Endpoint | first freeze's minimum | difference | reached | would have passed |",
              "|---|---|---|---|---|"]
        for m in METRICS:
            x = o["decision"][m]
            if "first_freeze" not in x:
                continue
            ff = x["first_freeze"]
            L.append(f"| {m} | {BETTER[m] * ff['minimum']:+.3f} | {_c(x['contrast'])} | "
                     f"{'yes' if ff['reached'] else 'no'} | {'yes' if ff['would_pass'] else 'no'} |")
    L += ["", "## EEMARL v3 − strict IPPO (decisive folds; descriptive)", "", "| E1 | P1 | depth | cost per engaged |",
          "|---|---|---|---|", "| " + " | ".join(_c(o["v3_minus_ablation"][m]) for m in METRICS) + " |"]
    if o["reported_folds"]:
        L += ["", f"## Reported folds ({', '.join(o['reported'])}; not decisive: their evaluation runs are the "
              "development select runs)", "", "| E1 | P1 | depth | cost per engaged |", "|---|---|---|---|",
              "| " + " | ".join(_c(o["reported_folds"][m]) for m in METRICS) + " |"]
    L += ["", "Wording (CRITERIA_v3): the method is MAPPO with counterfactual credit, never plain MAPPO. A pass that "
          "comes from the credit rule is a result about the credit rule, not about MAPPO over IPPO. No claim of "
          "generalisation to unseen attack families.", "", "Problems: none"]
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


# ── smoke ────────────────────────────────────────────────────────────────────────────────────────────────────────
def smoke(dataset):
    tmp = Path(tempfile.mkdtemp(prefix=f"v3_confirm_smoke_{dataset}_"))
    try:
        run_starts(dataset, tmp, 1, smoke=True)
        run_cells(dataset, tmp, 1, smoke=True)
        o = open_dataset(dataset, tmp, 1, smoke=True)
        if o["problems"] or "decision" not in o:
            raise RuntimeError(f"smoke: {o['problems']}")
        print(f"SMOKE {dataset} PASS (dry opening on select bundles: " +
              ", ".join(f"{m} {'pass' if v else 'fail'}" for m, v in o["passed"].items()) + "; not a result)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dataset", choices=tuple(DATASETS), required=True)
    ap.add_argument("--tag", default="")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--encoders", action="store_true")
    ap.add_argument("--starts", action="store_true")
    ap.add_argument("--cells", action="store_true")
    ap.add_argument("--open", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--check", action="store_true",
                    help="exit 0 if CRITERIA_v3.md is frozen and unchanged and every encoder is the listed one, else 3")
    ap.add_argument("--dev-starts", action="store_true",
                    help="development check before the freeze: the BC starts of the development folds, seeds 10-14, "
                         "into results/stage3b_<dataset>_dev_<tag> (select runs only), and their gate")
    a = ap.parse_args(argv)
    configure(a.dataset)
    if a.check:
        try:
            require_frozen()
            encoders(a.dataset, train=False)
        except (PermissionError, RuntimeError, FileNotFoundError) as e:
            print(f"REFUSED: {e}")
            return 3
        print(f"frozen: CRITERIA_v3.md sha256 {FROZEN_CRITERIA_SHA[:12]}; encoders: the listed ones; EEMARL v3 arm "
              f"{V3_ARM}, ablation {ABLATION_ARM}; seeds {SEEDS[0]}-{SEEDS[-1]}")
        return 0
    if a.encoders:
        for f, sha in encoders(a.dataset).items():
            print(f"encoder {a.dataset} {f}: {sha[:12]}")
    if a.smoke:
        encoders(a.dataset, train=False)
        smoke(a.dataset)
        return 0
    if a.dev_starts:
        encoders(a.dataset, train=False)
        droot = V.RESULTS / f"stage3b_{a.dataset}_dev_{a.tag or 'devpc'}"
        g = run_starts(a.dataset, droot, min(a.workers, 10), folds=V.world().dev_folds, seeds=DEV_SEEDS)
        same = dev_teacher_check(a.dataset, droot, V.world().dev_folds, DEV_SEEDS)
        ok = g["gate"]["passed"] and not same
        print(f"development start gate: {'PASS' if g['gate']['passed'] else 'FAIL'}; teacher = the addendum's rule "
              f"exactly: {'yes' if not same else 'NO: ' + '; '.join(same)} "
              f"({droot.relative_to(HERE)}/starts/STAGE3B.md)")
        return 0 if ok else 2
    if not (a.starts or a.cells or a.open or a.report):
        return 0
    encoders(a.dataset, train=False)
    root = root_of(a.dataset, a.tag)
    if a.starts or a.cells or a.open:
        try:
            require_frozen()
        except PermissionError as e:
            print(f"REFUSED: {e}")
            return 3
        check_manifest(a.dataset, root, write=a.starts)
    if a.starts:
        g = run_starts(a.dataset, root, min(a.workers, 50))
        print(f"start gate: {'PASS' if g['gate']['passed'] else 'FAIL'} ({root.relative_to(HERE)}/starts/STAGE3B.md)")
        if not g["gate"]["passed"]:
            return 2
    if a.cells:
        if status_gate_failed(root):
            print("the start gate has not passed: cells not started")
            return 2
        run_cells(a.dataset, root, a.workers)
        pr = status(a.dataset, root)
        print("cells: " + ("all done" if not pr else f"{len(pr)} problems: " + "; ".join(pr[:5])))
        if pr:
            return 4
    if a.open:
        o = open_dataset(a.dataset, root, a.workers)
        print(f"CONFIRMATION written ({root.relative_to(HERE)}/CONFIRMATION.md); problems: {o['problems'] or 'none'}")
    elif a.report:
        o = report(a.dataset, root)
        print(f"CONFIRMATION written; problems: {o['problems'] or 'none'}")
    return 0


def dev_teacher_check(dataset, droot, folds, seeds):
    """The development starts' teacher summary must equal the zone-standing addendum's summary of the same rule on the
    same (fold, seed) exactly (CAM-LDS: results/standing_zones; CasinoLimit: results/standing_zones_cl)."""
    import v3_stage3b as S3B
    jobs = V.RESULTS / ("standing_zones" if dataset == "camlds" else "standing_zones_cl") / "jobs"
    bad = []
    for f in folds:
        for s in seeds:
            r = json.loads((S3B.cell_dir(Path(droot) / "starts", f, s) / "result.json").read_text("utf-8"))
            j = jobs / f"{f}_s{s}.json"
            ref = json.loads(j.read_text("utf-8"))["rules"].get(S3B.A_NAME, {}).get("summary") if j.exists() else None
            if ref is None or json.loads(json.dumps(r["teacher_summary"])) != ref:
                bad.append(f"{f} s{s}")
    return bad


def status_gate_failed(root):
    g = Path(root) / "starts" / "STAGE3B.json"
    return not g.exists() or not json.loads(g.read_text("utf-8"))["gate"]["passed"]


if __name__ == "__main__":
    sys.exit(main())
