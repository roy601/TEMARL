# -*- coding: utf-8 -*-
"""EEMARL v2 pilot 5 (exploratory, validation only, 2026-12-18).

What it runs:
  Block A  Transformer + MAPPO under four curriculum conditions: neither / cost / exposure / both.
  Block B  Five more arms under "both": allpos_IPPO, gru_MAPPO, lstm_MAPPO, NoHistory_MAPPO, NoHistory_IPPO.
  Each block uses 6 folds x 5 seeds (0-4) and 1,024,000 training steps.
  Total: 4 x 30 + 5 x 30 = 270 cells.

What it reuses unchanged from EEMARL v.1:
  - the trainer (eemarl.marl.trainer.train) and the evaluation (eemarl.marl.evaluate.evaluate);
  - the environment, rules, data and folds;
  - the adopted encoders, loaded by registry.load, which verifies checkpoint hashes.
The only change is the training-environment curriculum (curriculum.py). It is installed by pointing
trainer.VecEnv at a factory for one cell, and it is always restored afterwards. No v.1 file is edited.

What each cell records (results/cells/<condition>/<arm>/<fold>/s<seed>/):
  - result.json, holding:
    - the pilot identity, recomputed and compared by `complete()` before a cell is counted;
    - the training curve and the checkpoint picked by v.1's rule (official 20 validation repeats, E1 then P1);
    - a final evaluation on 200 fresh validation draws, with the real repeat IDs 0..199;
    - the partner tests (normal / partner removed / same amount of partner-high, random timing);
    - a greedy check on the training attacks.
  - rows_*.json.gz with one row per episode (run, repeat, outcomes). Their SHA-256 values are in result.json.
  - actor.pt, kept locally and not committed.

Usage (from any folder):
  python pilot.py plan                       list the cells and how many are complete
  python pilot.py run --workers 12 [--device cuda] [--only-block A]
  python pilot.py verify                     recompute identities and hashes of every cell
  python pilot.py summary                    write results/SUMMARY.md and results/summary.json
  python pilot.py smoke                      2-update cell of NoHistory_MAPPO, written to results_smoke/
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
V1 = HERE.parents[1] / "EEMARL v.1"
sys.path.insert(0, str(V1))
sys.path.insert(0, str(HERE))
os.chdir(V1)

import numpy as np
import torch

from eemarl import arms, cells, paths
from eemarl.encoders import registry
from eemarl.marl import evaluate as EV
from eemarl.marl import trainer

import curriculum as CUR
import partner as PT

PILOT = "EEMARL v2 pilot5 (exploratory) 2026-12-18"
FOLDS = ("3_ssh_apt", "3_vnc_puppet", "1_cron_pam", "1_autostart_localaccount", "6_macro_binary", "6_plugin")
SEEDS = (0, 1, 2, 3, 4)
ENV_STEPS = 1_024_000                      # 250 PPO updates of 64 x 64 steps
SELECT_REPEATS = 20                        # v.1's official validation draws, used for checkpoint choice
FRESH_SEED, FRESH_REPEATS = 55_000_000, 200   # final report: fresh validation draws (as in the first pilot)
TRAIN_SEED = 56_000_000
TIMING_SEED = 77_000_000
MAIN_ARM = "allpos_MAPPO"
BLOCK_B_ARMS = ("allpos_IPPO", "gru_MAPPO", "lstm_MAPPO", "NoHistory_MAPPO", "NoHistory_IPPO")
RESULTS = HERE / "results"
ROW_KEYS = ("dwell", "protected", "p1", "cost", "exposed", "depth", "episode_reward", "lure_engagements",
            "lure_chains", "dead_ends", "denied_requests")


def plan(only_block=None):
    cells_ = []
    if only_block in (None, "A"):
        cells_ += [("A", cond, MAIN_ARM, f, s) for cond in CUR.CONDITIONS for f in FOLDS for s in SEEDS]
    if only_block in (None, "B"):
        cells_ += [("B", "both", arm, f, s) for arm in BLOCK_B_ARMS for f in FOLDS for s in SEEDS]
    return cells_


def code_identity():
    return paths.fingerprint({p: paths.sha_lf(HERE / p) for p in ("pilot.py", "curriculum.py", "partner.py")})


def cell_dir(cond, arm, fold, seed, root=RESULTS):
    return root / "cells" / cond / arm / fold / f"s{seed}"


def _encoder_sha(arm, fold_id, seed, enc_root=None):
    if arm.encoder is None:
        return None
    rp = registry.record_path(arm.encoder, fold_id, seed, enc_root)
    return paths.read_json(rp)["checkpoint_sha256"] if rp.exists() else False


def expected_identity(cond, arm_name, fold_id, seed, env_steps=ENV_STEPS, hp=None, enc_root=None,
                      select_repeats=SELECT_REPEATS, repeats=FRESH_REPEATS):
    """v.1 run identity (arm, seed, budget, hp, env, rules, data, validation draws, encoder hash, v.1 code)
    + curriculum condition + pilot code + final-evaluation design. None if the encoder is not adopted here."""
    arm = arms.get(arm_name)
    cfg, rules = cells.config()
    fold = cells.fold_by_id(fold_id)
    enc = _encoder_sha(arm, fold_id, seed, enc_root)
    if enc is False:
        return None
    hp = dict(trainer.HP if hp is None else hp)
    va, _ = cells.eval_specs(fold, "val", seed, select_repeats, cfg)
    v1 = trainer.run_identity(arm, seed, env_steps, hp, cfg, rules, cells.P.runs(fold, "train"), va,
                              cells.data.W, cells.MAX_STEPS, enc)
    return paths.fingerprint({"pilot": PILOT, "v1_run_identity": v1, "condition": cond,
                              "curriculum": dict(CUR.CONDITIONS[cond], ramp=CUR.RAMP), "code": code_identity(),
                              "final_eval": {"seed": FRESH_SEED, "repeats": repeats, "train_seed": TRAIN_SEED,
                                             "timing_seed": TIMING_SEED}})


def _rows_out(rows, labels):
    out = []
    for r, lab in zip(rows, labels):
        d = {k: r[k] for k in ROW_KEYS}
        d.update(lab)
        out.append(d)
    return out


def _write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8") as fh:
        json.dump(paths._clean(rows), fh)
    tmp.replace(path)
    return paths.sha_file(path)


def _summary(rows):
    s = EV.summarise(rows)
    for k in ("lure_engagements", "lure_chains", "dead_ends", "denied_requests"):
        s[k] = float(np.mean([r[k] for r in rows]))
    return s


def fresh_specs(runs, seed, repeats, cfg, base):
    specs = cells.R.specs(runs, base + seed, repeats, cfg)
    labels = [{"run": r["id"], "repeat": k} for r in runs for k in range(repeats)]
    if len(specs) != len(labels) or any(s.run_id != lab["run"] for s, lab in zip(specs, labels)):
        raise RuntimeError("spec order is not run-major; repeat labels would be wrong")
    return specs, labels


def run_cell(cond, arm_name, fold_id, seed, device="cpu", root=RESULTS, env_steps=ENV_STEPS, hp=None,
             repeats=FRESH_REPEATS, select_repeats=SELECT_REPEATS, enc_root=None):
    t0 = time.time()
    arm = arms.get(arm_name)
    cfg, rules = cells.config()
    fold = cells.fold_by_id(fold_id)
    hp = dict(trainer.HP if hp is None else hp)
    dest = cell_dir(cond, arm_name, fold_id, seed, root)
    ident = expected_identity(cond, arm_name, fold_id, seed, env_steps, hp, enc_root, select_repeats, repeats)
    if ident is None:
        raise RuntimeError(f"{arm_name} {fold_id} s{seed}: encoder not adopted on this PC")
    resume = dest / "resume" / "state.pkl"
    marker = dest / "resume" / "pilot_identity.txt"
    if resume.exists() and (not marker.exists() or marker.read_text().strip() != ident):
        resume.unlink()                                   # resume state of another pilot configuration
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(ident)

    model, enc_rec = registry.load(arm.encoder, fold, seed, device, out_root=enc_root) if arm.encoder \
        else (None, None)
    va, _ = cells.eval_specs(fold, "val", seed, select_repeats, cfg)
    n_updates, achieved = trainer.budget(env_steps, hp)
    spec = dict(CUR.CONDITIONS[cond], ramp=CUR.RAMP, n_updates=n_updates, rollout_len=hp["rollout_len"])
    original = trainer.VecEnv
    trainer.VecEnv = CUR.factory(spec)
    try:
        res = trainer.train(arm, model, cfg, cells.P.runs(fold, "train"), va, seed, env_steps, cells.data.W,
                            cells.MAX_STEPS, rules, device, hp, resume_path=resume,
                            encoder_sha256=enc_rec["checkpoint_sha256"] if enc_rec else None)
    finally:
        trainer.VecEnv = original
    actor, bank = res["actor"], res["bank"]

    # final evaluation: 200 fresh validation draws per validation run, real repeat IDs, original rules
    sp, lab = fresh_specs(cells.P.runs(fold, "val"), seed, repeats, cfg, FRESH_SEED)
    rec = PT.Recorder()
    rows_n, _ = EV.evaluate(actor, sp, bank.tables(sp), cfg, cells.MAX_STEPS, rules, device, intervention=rec)
    rows_r, _ = EV.evaluate(actor, sp, bank.tables(sp), cfg, cells.MAX_STEPS, rules, device,
                            intervention=PT.PartnerRemoved())
    rows_t, _ = EV.evaluate(actor, sp, bank.tables(sp), cfg, cells.MAX_STEPS, rules, device,
                            intervention=PT.RandomTiming(rec, TIMING_SEED + seed))
    tr_runs = cells.P.runs(fold, "train")
    n_tr = max(20, 400 // len(tr_runs)) if repeats == FRESH_REPEATS else 2
    sp_tr, lab_tr = fresh_specs(tr_runs, seed, n_tr, cfg, TRAIN_SEED)
    rows_g, _ = EV.evaluate(actor, sp_tr, bank.tables(sp_tr), cfg, cells.MAX_STEPS, rules, device)

    dest.mkdir(parents=True, exist_ok=True)
    hashes = {"rows_val_normal": _write_rows(dest / "rows_val_normal.json.gz", _rows_out(rows_n, lab)),
              "rows_val_partner_removed": _write_rows(dest / "rows_val_partner_removed.json.gz", _rows_out(rows_r, lab)),
              "rows_val_random_timing": _write_rows(dest / "rows_val_random_timing.json.gz", _rows_out(rows_t, lab)),
              "rows_train_greedy": _write_rows(dest / "rows_train_greedy.json.gz", _rows_out(rows_g, lab_tr))}
    torch.save({k: v.detach().cpu() for k, v in actor.state_dict().items()}, dest / "actor.pt.tmp")
    (dest / "actor.pt.tmp").replace(dest / "actor.pt")
    out = {"pilot": PILOT, "identity_sha256": ident, "v1_run_identity_sha256": res["identity_sha256"],
           "block": "A" if arm_name == MAIN_ARM else "B", "condition": cond, "curriculum": spec,
           "arm": arm_name, "learner": arm.learner, "fold": fold_id, "scenario": "S" + fold_id[0], "seed": seed,
           "env_steps": env_steps, "env_steps_achieved": achieved, "n_updates": n_updates, "hp": hp,
           "encoder_checkpoint_sha256": enc_rec["checkpoint_sha256"] if enc_rec else None,
           "curve": res["curve"], "best_update": res["best_update"],
           "selected_on_official_validation": res["best_validation"],
           "val_fresh": {"normal": _summary(rows_n), "partner_removed": _summary(rows_r),
                         "random_timing": _summary(rows_t), "coordination": rec.summary(),
                         "repeats_per_run": repeats, "seed": FRESH_SEED + seed},
           "train_greedy": dict(_summary(rows_g), repeats_per_run=n_tr),
           "diagnostics_last": res["diagnostics"][-1], "history_augmentation": res["history_augmentation"],
           "hashes": hashes, "actor_pt_sha256": paths.sha_file(dest / "actor.pt"),
           "train_seconds": res["seconds"], "wall_seconds": time.time() - t0, "device": str(device),
           "software": paths.software()}
    paths.write_json(dest / "result.json", out)
    if resume.exists():
        resume.unlink()
    return out


def complete(cond, arm_name, fold_id, seed, root=RESULTS, env_steps=ENV_STEPS, hp=None, enc_root=None,
             require_actor=False, select_repeats=SELECT_REPEATS, repeats=FRESH_REPEATS):
    """A cell counts only if its saved identity equals the identity expected now and every row file matches
    its recorded SHA-256. actor.pt is not committed, so it is checked only with require_actor."""
    dest = cell_dir(cond, arm_name, fold_id, seed, root)
    p = dest / "result.json"
    if not p.exists():
        return False
    r = paths.read_json(p)
    if r.get("identity_sha256") != expected_identity(cond, arm_name, fold_id, seed, env_steps, hp, enc_root,
                                                     select_repeats, repeats):
        return False
    for k, sha in r["hashes"].items():
        f = dest / f"{k}.json.gz"
        if not f.exists() or paths.sha_file(f) != sha:
            return False
    if require_actor:
        a = dest / "actor.pt"
        if not a.exists() or paths.sha_file(a) != r["actor_pt_sha256"]:
            return False
    return True


def _job(j):
    _, cond, arm, fold, seed, device = j
    torch.set_num_threads(int(os.environ.get("PILOT_THREADS", "1")))
    if complete(cond, arm, fold, seed):
        return f"skip (complete) {cond} {arm} {fold} s{seed}"
    try:
        r = run_cell(cond, arm, fold, seed, device)
        v = r["val_fresh"]["normal"]
        return f"done {cond} {arm} {fold} s{seed} E1 {v['E1']:.2f} P1 {v['P1']} ({r['wall_seconds']:.0f}s)"
    except Exception:
        return f"FAILED {cond} {arm} {fold} s{seed}\n{traceback.format_exc()}"


def summary(root=RESULTS):
    import collections
    R = []
    for p in sorted((root / "cells").rglob("result.json")):
        r = paths.read_json(p)
        if complete(r["condition"], r["arm"], r["fold"], r["seed"], root):
            R.append(r)
    key = lambda r: (r["condition"], r["arm"])
    by = collections.defaultdict(list)
    for r in R:
        by[key(r)].append(r)

    def stat(rs, part="normal"):
        e = [x["val_fresh"][part]["E1"] for x in rs]
        p = [x["val_fresh"][part]["P1"] for x in rs if x["val_fresh"][part]["P1"] is not None]
        c = [x["val_fresh"][part]["cost"] for x in rs]
        return {"cells": len(rs), "E1": float(np.mean(e)), "P1": float(np.mean(p)) if p else None,
                "cost": float(np.mean(c))}

    def paired(a, b, metric):
        ia = {(x["fold"], x["seed"]): x for x in by.get(a, [])}
        ib = {(x["fold"], x["seed"]): x for x in by.get(b, [])}
        common = sorted(set(ia) & set(ib))
        d = [ia[k]["val_fresh"]["normal"][metric] - ib[k]["val_fresh"]["normal"][metric] for k in common
             if ia[k]["val_fresh"]["normal"][metric] is not None and ib[k]["val_fresh"]["normal"][metric] is not None]
        if not d:
            return None
        folds = collections.defaultdict(list)
        for k in common:
            x, y = ia[k]["val_fresh"]["normal"][metric], ib[k]["val_fresh"]["normal"][metric]
            if x is not None and y is not None:
                folds[k[0]].append(x - y)
        return {"pairs": len(d), "mean_diff": float(np.mean(d)), "pairs_better": int(sum(v > 0 for v in d)),
                "folds_better": int(sum(np.mean(v) > 0 for v in folds.values())), "folds": len(folds)}

    out = {"pilot": PILOT, "complete_cells": len(R), "planned_cells": len(plan()),
           "groups": {f"{c}/{a}": stat(rs) for (c, a), rs in sorted(by.items())},
           "by_scenario": {f"{c}/{a}": {s: stat([r for r in rs if r["scenario"] == s])
                                        for s in sorted({r["scenario"] for r in rs})}
                           for (c, a), rs in sorted(by.items())},
           "contrasts": {}, "partner_tests_S3": {}}
    for cond in ("cost", "exposure", "both"):
        for m in ("E1", "P1", "cost"):
            out["contrasts"][f"{cond} - neither ({MAIN_ARM}) {m}"] = paired((cond, MAIN_ARM), ("neither", MAIN_ARM), m)
    for arm in BLOCK_B_ARMS:
        for m in ("E1", "P1", "cost"):
            out["contrasts"][f"{MAIN_ARM} - {arm} (both) {m}"] = paired(("both", MAIN_ARM), ("both", arm), m)
    for (c, a), rs in sorted(by.items()):
        s3 = [r for r in rs if r["scenario"] == "S3"]
        if s3:
            co = [r["val_fresh"]["coordination"] for r in s3]
            g = lambda k: [x[k] for x in co if x[k] is not None]
            out["partner_tests_S3"][f"{c}/{a}"] = {
                **{part: stat(s3, part) for part in ("normal", "partner_removed", "random_timing")},
                "lure_chains": {part: float(np.mean([r["val_fresh"][part]["lure_chains"] for r in s3]))
                                for part in ("normal", "partner_removed", "random_timing")},
                "partner_high_given_lure": float(np.mean(g("partner_high_given_lure"))) if g("partner_high_given_lure") else None,
                "partner_high_given_no_lure": float(np.mean(g("partner_high_given_no_lure"))) if g("partner_high_given_no_lure") else None}
    paths.write_json(root / "summary.json", out)
    L = [f"# Pilot 5 summary ({out['complete_cells']} of {out['planned_cells']} cells complete)", "",
         "Validation only, 200 fresh draws per cell. Means over folds and seeds (unweighted).", "",
         "| Condition / arm | Cells | E1 | P1 | Cost |", "|---|---|---|---|---|"]
    for k, v in out["groups"].items():
        L.append(f"| {k} | {v['cells']} | {v['E1']:.2f} | {v['P1'] if v['P1'] is None else round(v['P1'], 3)} | {v['cost']:.2f} |")
    L += ["", "## Paired contrasts (same fold and seed)", "", "| Contrast | Pairs | Mean difference | Pairs better | Folds better |",
          "|---|---|---|---|---|"]
    for k, v in out["contrasts"].items():
        if v:
            L.append(f"| {k} | {v['pairs']} | {v['mean_diff']:+.3f} | {v['pairs_better']} | {v['folds_better']}/{v['folds']} |")
    L += ["", "## Partner tests, S3 folds (normal / partner removed / random timing)", "",
          "| Condition / arm | E1 | P1 | Lure chains | P(partner high given lure) | P(partner high otherwise) |", "|---|---|---|---|---|---|"]
    for k, v in out["partner_tests_S3"].items():
        e = " / ".join(f"{v[p]['E1']:.2f}" for p in ("normal", "partner_removed", "random_timing"))
        p1 = " / ".join("-" if v[p]["P1"] is None else f"{v[p]['P1']:.3f}" for p in ("normal", "partner_removed", "random_timing"))
        ch = " / ".join(f"{v['lure_chains'][p]:.2f}" for p in ("normal", "partner_removed", "random_timing"))
        f = lambda x: "-" if x is None else f"{x:.3f}"
        L.append(f"| {k} | {e} | {p1} | {ch} | {f(v['partner_high_given_lure'])} | {f(v['partner_high_given_no_lure'])} |")
    (root / "SUMMARY.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["plan", "run", "verify", "summary", "smoke"])
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--only-block", choices=["A", "B"])
    a = ap.parse_args(argv)
    if a.cmd == "plan":
        P = plan(a.only_block)
        done = sum(complete(c, arm, f, s) for _, c, arm, f, s in P)
        miss = sum(expected_identity(c, arm, f, s) is None for _, c, arm, f, s in P)
        print(f"{len(P)} cells planned, {done} complete, {miss} without an adopted encoder on this PC")
    elif a.cmd == "verify":
        bad = [(c, arm, f, s) for _, c, arm, f, s in plan() if (cell_dir(c, arm, f, s) / "result.json").exists()
               and not complete(c, arm, f, s)]
        print("verify:", "OK" if not bad else f"{len(bad)} cells do not match their identity or hashes: {bad[:5]}")
        return 1 if bad else 0
    elif a.cmd == "summary":
        out = summary()
        print(f"summary: {out['complete_cells']} complete cells -> {RESULTS / 'SUMMARY.md'}")
    elif a.cmd == "smoke":
        root = HERE / "results_smoke"
        hp = dict(trainer.HP, n_envs=4, rollout_len=8, n_evals=2, ppo_epochs=1)
        r = run_cell("both", "NoHistory_MAPPO", "3_ssh_apt", 0, a.device, root=root, env_steps=64, hp=hp,
                     repeats=3, select_repeats=2)
        ok = complete("both", "NoHistory_MAPPO", "3_ssh_apt", 0, root=root, env_steps=64, hp=hp, require_actor=True,
                      select_repeats=2, repeats=3)
        print("smoke:", "PASS" if ok else "FAIL", {k: r["val_fresh"][k]["E1"] for k in ("normal", "partner_removed", "random_timing")})
        return 0 if ok else 1
    elif a.cmd == "run":
        jobs = [(b, c, arm, f, s, a.device) for b, c, arm, f, s in plan(a.only_block)]
        if a.workers <= 1:
            for j in jobs:
                print(time.strftime("%H:%M:%S"), _job(j), flush=True)
        else:
            import multiprocessing as mp
            with mp.get_context("spawn").Pool(a.workers, maxtasksperchild=4) as pool:
                for msg in pool.imap_unordered(_job, jobs):
                    print(time.strftime("%H:%M:%S"), msg, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
