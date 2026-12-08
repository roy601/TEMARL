# -*- coding: utf-8 -*-
"""Smoke run, validation-level reports and the one-time test opening.

`build_results` and `render_results` are split-agnostic: the smoke run exercises them on VALIDATION traces, so
the exact code that later renders the test tables is executed before the test is opened."""
from __future__ import annotations

import itertools
from pathlib import Path
import json
import shutil
import time

import numpy as np

from .. import arms, cells, paths
from ..encoders import registry
from ..envs import gate
from ..metrics import compute as MC
from ..metrics import trace as TR
from . import analysis as AN

TINY_HP = {"n_envs": 4, "rollout_len": 16, "ppo_epochs": 2, "n_evals": 2}


def _fmt(v, nd=3):
    return "n/a" if v is None or (isinstance(v, float) and not np.isfinite(v)) else f"{v:.{nd}f}"


def _ci(x: dict, nd=3) -> str:
    if x.get("mean") is None:
        return "n/a"
    return f"{_fmt(x['mean'], nd)} [{_fmt(x['ci95'][0], nd)}, {_fmt(x['ci95'][1], nd)}]"


# ── smoke ────────────────────────────────────────────────────────────────────────────────────────────────

def smoke(out, report_path, device="cpu"):
    """Tiny end-to-end run on fold 0, seed 0, VALIDATION data only: gate (40 joints, 2 repeats), three real
    encoders with a 128-update cap, all 9 arms (4 PPO updates each), traced validation, every counterfactual
    condition and every reference policy on validation, metrics recomputed from traces, trace replay, the
    result tables rendered from validation traces, and an interrupted + resumed cell.
    Its numbers are NOT results."""
    import torch
    from ..marl import trainer
    torch.set_num_threads(1)               # as every RL, gate, counterfactual and reference job: one thread
    t0 = time.time()
    if out.exists():
        shutil.rmtree(out)
    fold = cells.folds()[0]
    cfg, rules = cells.config()
    g = gate.gate_fold(fold, cfg, rules, list(itertools.product(range(6), repeat=4))[:40], repeats=2)
    for arch in registry.ARCHS:
        registry.adopt(arch, fold, 0, device, train_missing=True, out_root=out / "encoders",
                       train_root=out / "encoders_trained", max_updates=128)
    hp = dict(trainer.HP, **TINY_HP)
    steps = TINY_HP["n_envs"] * TINY_HP["rollout_len"] * 4
    rep = {"what": "SMOKE RUN: fold 0, seed 0, validation data only, tiny budgets. Not results.",
           "device": str(device), "fold": fold["fold"], "gate_fold0_fixed_joints": g["fixed_joints"], "software": paths.software(),
           "gate_fold0_coordination_events": {r: {m: g["refs"][r][m] for m in ("lure_chains", "dead_ends",
                                                                               "denied_requests")}
                                              for r in ("random", "clairvoyant", "clairvoyant_local")},
           "arms": {}}
    identities = set()
    for arm in arms.MAIN + arms.DIAGNOSTIC:
        rec = cells.run_cell(arm.name, fold, 0, device, out=out, env_steps=steps, repeats=2, hp=hp,
                             enc_root=out / "encoders", test=False)
        cells.run_counterfactuals(arm.name, fold, 0, "val", g["fixed_joints"]["E1"], device, out=out,
                                  enc_root=out / "encoders", repeats=2)
        d = cells.cell_dir(arm.name, fold["fold"], 0, out)
        tr = TR.load(d / "traces" / "val_dynamic.npz")
        rows = MC.episode_counts(tr)
        e1_trace = float(np.mean([r["engaged"] for r in rows]))
        if abs(e1_trace - rec["best_validation"]["E1"]) > 1e-12:
            raise RuntimeError(f"{arm.name}: E1 from the trace differs from the cell's validation E1")
        recomputed = TR.derive(tr)
        for k, v in recomputed.items():
            if not np.array_equal(v, tr[k]):
                raise RuntimeError(f"{arm.name}: derived field {k} does not follow from the raw trace")
        specs, _ = cells.eval_specs(fold, "val", 0, 2, cfg)
        steps_checked = TR.replay_check(tr, specs, cfg, rules)
        a = rec["architecture"]
        ident = (a["encoder_class"], tuple(a["encoder_sequence_modules"]), a["encoder_checkpoint_sha256"],
                 a["learner_class"], a["fusion_mode"], a["critic_input_dim"])
        if ident in identities:
            raise RuntimeError(f"{arm.name} has the runtime identity of another arm")
        identities.add(ident)
        cf = paths.read_json(d / "counterfactual_val.json")["summaries"]
        rep["arms"][arm.name] = {
            "val_E1": rec["best_validation"]["E1"], "val_P1": rec["best_validation"]["P1"],
            "encoder_class": a["encoder_class"], "encoder_sequence_modules": a["encoder_sequence_modules"],
            "learner": a["learner_class"], "fusion": a["fusion_mode"],
            "actor_parameters": a["actor_parameters"], "critic_input_dim": a["critic_input_dim"],
            "parameter_change": rec["parameter_change"], "distinct_joint_actions":
                rec["validation_actions"]["distinct_joint_actions"],
            "trace_steps_replayed": steps_checked,
            "metrics_from_trace": {m: v for m, v in MC.run_metrics(rows).items() if v},
            "gate": MC.gate_summary(rows), "counterfactual_E1": {k: v["E1"] for k, v in cf.items()}}
    refs = cells.run_references(fold, 0, "val", g["fixed_joints"]["E1"], out=out, repeats=2)
    rep["references_E1"] = {k: v["E1"] for k, v in refs["summaries"].items()}
    # the test-table code path, run on validation traces (fold 0, seed 0)
    res = build_results("val", [fold], [0], out)
    (out / "SMOKE_TABLES_VALIDATION.md").write_text(
        render_results(res, "SMOKE (validation traces, fold 0, seed 0, 2 repeats; NOT results)"), encoding="utf-8")
    rep["tables_rendered_from_validation_traces"] = True
    # interrupted and resumed cell through the real cell runner: must equal the uninterrupted cell bit for bit
    arm, out2 = "allpos_MAPPO", out / "resume_check"
    try:
        cells.run_cell(arm, fold, 0, device, out=out2, env_steps=steps, repeats=2, hp=hp, enc_root=out / "encoders",
                       test=False, stop_after_update=2)
        raise RuntimeError("the interruption did not happen")
    except trainer.Interrupted:
        pass
    saved = (cells.cell_dir(arm, fold["fold"], 0, out2) / "resume" / "state.pkl").exists()
    rec2 = cells.run_cell(arm, fold, 0, device, out=out2, env_steps=steps, repeats=2, hp=hp,
                          enc_root=out / "encoders", test=False)
    straight = paths.read_json(cells.cell_dir(arm, fold["fold"], 0, out) / "result.json")
    same = (rec2["hashes"]["actor_pt"] == straight["hashes"]["actor_pt"]
            and [c["val_E1"] for c in rec2["curve"]] == [c["val_E1"] for c in straight["curve"]]
            and rec2["hashes"]["trace_val_dynamic"] == straight["hashes"]["trace_val_dynamic"])
    if not (saved and same):
        raise RuntimeError("resume check failed: the resumed cell differs from the uninterrupted cell")
    rep["resume_check"] = {"interrupted_after_update": 2, "resume_state_saved": saved,
                           "actor_and_validation_trace_identical_to_uninterrupted": same}
    rep["seconds"] = time.time() - t0
    rep["pass"] = True
    paths.write_json(report_path, rep)
    print(f"SMOKE PASS: {len(rep['arms'])} arms, {rep['seconds']:.0f} s -> {report_path}")
    return rep


# ── validation-level reports (no test number) ────────────────────────────────────────────────────────────

def _encoder_records(arch):
    """Only encoder records that are complete and current (registry.complete: checkpoint bytes, training
    identity and executable code all match). Stale or outdated records are counted, never averaged in."""
    recs, stale = [], 0
    for p in sorted((paths.RESULTS / "encoders" / arch).glob("*/s*/encoder_record.json")):
        r = paths.read_json(p)
        if registry.complete(arch, r.get("fold"), r.get("seed")):
            recs.append(r)
        else:
            stale += 1
    return recs, stale


def encoder_table() -> str:
    """Validation only. The encoders are trained in this study, so the protocol 1.2 Stage 1 TEST scores (which
    describe other checkpoints) are deliberately not shown; their own test scores appear only after open-test."""
    lines = ["## Table 1. Encoder prediction (CAM-LDS, validation)", "",
             "Dataset CAM-LDS; 32 folds; seeds 0-9; encoders trained in this study under the protocol 1.2 rule. "
             "Validation numbers, mean over recorded cells, threshold 0.3. Test prediction scores of THESE "
             "encoders are sealed and appear only in the opened test report. Descriptive.", "",
             "| Encoder | Validation Micro-F1 | Validation Macro-F1 | Validation exact-set | Best update (median) | "
             "Cells recorded |", "|---|---|---|---|---|---|"]
    for arch in registry.ARCHS:
        recs, stale = _encoder_records(arch)
        mean = (lambda k: _fmt(float(np.mean([r["validation"][k] for r in recs]))) if recs else "pending")
        b = f"{np.median([r['best_update'] for r in recs]):.0f}" if recs else "pending"
        note = f" ({stale} stale ignored)" if stale else ""
        lines.append(f"| {registry.ENCODER_CLASS[arch]} | {mean('micro_f1')} | {mean('macro_f1')} | "
                     f"{mean('exact_set_accuracy')} | {b} | {len(recs)} / 320{note} |")
    lines += ["", reliability_table()]
    return "\n".join(lines)


def reliability_table() -> str:
    """Reliability fallback at the ENCODER level (validation only, descriptive)."""
    from ..fusion.reliability import CORRUPTIONS
    lines = ["## Table 1b. History reliability at the encoder level (validation, descriptive)", "",
             "Per encoder cell, on its validation windows, mean over cells. Confidence = the bin factor alone; "
             "cap = confidence x recent-error factor (what the actor uses; recent errors from the previous windows "
             "of the same run). In-sample: bins fitted on the same windows, optimistic by construction (not "
             "calibration evidence). Cross-fitted: bins fitted on one half of each validation run and applied to "
             "the other, with a gap of one history window at the boundary; available only for runs long enough, "
             "and never independent attacks (29 of 32 folds have ONE validation run). Wrong histories keep the "
             "targets; other_run_history uses training-run windows. Fell = share of windows whose value fell "
             "below its recorded-history value; over-confidence = value minus actual set F1. Not a pass/fail "
             "rule.", "",
             "| Encoder | History | Confidence | Cap | Mean set F1 | Over-confidence (cap) | Cap fell (share) |",
             "|---|---|---|---|---|---|---|"]
    for arch in registry.ARCHS:
        recs = [r["reliability_validation"] for r in _encoder_records(arch)[0] if "reliability_validation" in r]
        if not recs:
            lines.append(f"| {registry.ENCODER_CLASS[arch]} | all | pending | pending | pending | pending | pending |")
            continue
        for kind in ("in_sample", "cross_fitted") + CORRUPTIONS:
            rows = [r[kind] for r in recs if r.get(kind)]
            if not rows:
                lines.append(f"| {registry.ENCODER_CLASS[arch]} | {kind} (0 of {len(recs)} cells) | n/a | n/a | "
                             f"n/a | n/a | n/a |")
                continue
            m = lambda k: _fmt(float(np.mean([x[k] for x in rows]))) if all(k in x for x in rows) else "-"
            lines.append(f"| {registry.ENCODER_CLASS[arch]} | {kind} ({len(rows)} of {len(recs)} cells) | "
                         f"{m('mean_reliability')} | {m('mean_combined')} | {m('mean_set_f1')} | "
                         f"{m('over_confidence_combined')} | {m('share_combined_fell')} |")
        small = sum(1 for r in recs for c in r["bin_counts"] if 0 < c < 10)
        empty = sum(1 for r in recs for c in r["bin_counts"] if c == 0)
        lines.append(f"| {registry.ENCODER_CLASS[arch]} | bins: {small} with 1-9 windows (shrunk, K = "
                     f"{recs[0].get('shrink_k')}), {empty} empty (score 0, state only) | | | | | |")
    lines += ["", "Raw-bin standard errors are stored per encoder record (`bin_se_raw`); they describe the raw bin "
                  "mean, not the uncertainty of the shrunk score."]
    return "\n".join(lines)


def fallback_stats(cell, split="val") -> dict:
    """Reliability fallback at the ACTOR level, from the cell's saved counterfactual traces (no new evaluation).
    Effective history weight = 1 - effective gate (mean over the 64 gate units). Decision change = share of
    agent decisions (proposed responses) that differ between normal history and the intervention, counted only
    at steps whose local observations are identical (same episode, step and observation hash), so the
    difference is caused by the history input alone."""
    d = Path(cell) / "traces"
    base = TR.load(d / f"{split}_dynamic.npz")
    key = {(int(e), int(t)): i for i, (e, t) in enumerate(zip(base["ep"], base["t"]))}
    out = {"own_history": {"mean_history_weight": float(np.nanmean(1 - base["gate_mean"]))}}
    for cond, label in (("history_shuffled", "borrowed_history"), ("history_zero", "state_only")):
        p = d / f"{split}_{cond}.npz"
        if not p.exists():
            continue
        tr = TR.load(p)
        same = [(key[(int(e), int(t))], j) for j, (e, t) in enumerate(zip(tr["ep"], tr["t"]))
                if (int(e), int(t)) in key and base["obs_hash"][key[(int(e), int(t))]] == tr["obs_hash"][j]]
        i0 = np.array([a for a, _ in same], int)
        i1 = np.array([b for _, b in same], int)
        changed = (base["proposed"][i0] != tr["proposed"][i1]) if len(same) else np.zeros((0, 4), bool)
        out[label] = {"mean_history_weight": float(np.nanmean(1 - tr["gate_mean"])),
                      "matched_steps": int(len(same)), "steps": int(len(tr["t"])),
                      "matched_coverage": float(len(same) / max(len(tr["t"]), 1)),
                      "decision_changed_share": float(changed.mean()) if changed.size else None}
    return out


def history_fallback_table(out) -> str:
    lines = ["## Table 1c. History reliability fallback at the actor level (validation, descriptive)", "",
             "Complete history cells, mean over cells. Probe (primary): along the normal-history validation "
             "episodes, the same saved state is evaluated with own history, a borrowed (training-run) history with "
             "its own recent-error factor, and zero history; history weight = 1 - effective gate, decision changed "
             "= share of decisions that differ from the own-history decision. Closed loop (secondary): the saved "
             "counterfactual traces compared only at steps with identical observations; coverage = matched steps / "
             "intervention steps, so a low coverage means few comparable steps. Zero history must give weight 0.", "",
             "| Arm | Cells | Probe decisions | Probe weight: own | borrowed | zero | Probe changed: borrowed | zero | "
             "Closed-loop changed: borrowed (coverage, matched of total steps) |",
             "|---|---|---|---|---|---|---|---|---|"]
    for a in arms.MAIN + arms.DIAGNOSTIC:
        if a.encoder is None or a.fusion != "gmu":
            continue
        pr, st = [], []
        for f in cells.folds():
            for sd in range(10):
                dest = cells.cell_dir(a.name, f["fold"], sd, out)
                cv = dest / "counterfactual_val.json"
                if cells.cell_complete(a.name, f["fold"], sd, out) and cv.exists():
                    hp_ = paths.read_json(cv).get("history_probe")
                    if hp_:
                        pr.append(hp_)
                    st.append(fallback_stats(dest))
        if not pr and not st:
            lines.append(f"| {a.name} | 0 | pending | pending | pending | pending | pending | pending | pending |")
            continue
        q = lambda k: _fmt(float(np.mean([x[k] for x in pr]))) if pr else "n/a"
        bh = [x["borrowed_history"] for x in st if x.get("borrowed_history")]
        cl = (f"{_fmt(float(np.mean([x['decision_changed_share'] for x in bh if x['decision_changed_share'] is not None])))}"
              f" ({_fmt(float(np.mean([x['matched_coverage'] for x in bh])))}, "
              f"{sum(int(x['matched_steps']) for x in bh)} of {sum(int(x['steps']) for x in bh)})") if bh else "n/a"
        nd = str(int(sum(float(x.get("decisions", 0)) for x in pr))) if pr else "n/a"
        lines.append(f"| {a.name} | {max(len(pr), len(st))} | {nd} | {q('mean_history_weight_own')} | "
                     f"{q('mean_history_weight_borrowed')} | {q('mean_history_weight_zero')} | "
                     f"{q('decision_changed_share_borrowed')} | {q('decision_changed_share_zero')} | {cl} |")
    return "\n".join(lines)


def encoder_test_results(out, folds=None, seeds=range(10), archs=None) -> dict:
    """OPEN-TEST ONLY: score the sealed encoder test logits. Pooled over the windows of the selected folds
    (per seed), then mean / min / max over seeds; all folds and the two fold families separately (a family
    without folds is omitted). `folds`/`seeds`/`archs` exist for the integration test only."""
    folds = list(folds or cells.folds())
    seeds = list(seeds)
    from ..encoders.registry import data as D, THRESHOLD, port
    from ..encoders import sealed as SE
    res = {}
    groups = {f"all_{len(folds)}_folds": folds,
              "variant_held_out": [f for f in folds if f["family"] == "variant_held_out"],
              "scenario_held_out": [f for f in folds if f["family"] == "scenario_held_out"]}
    groups = {g: fs for g, fs in groups.items() if fs}
    targets = {}
    for f in folds:
        _, _, y, own, _ = D.windows(f["_steps"], f["test_runs"], D.W)
        targets[f["fold"]] = (y, [f"{f['fold']}/{o}" for o in own])
    for arch in (archs or registry.ARCHS):
        res[arch] = {}
        for g, fs in groups.items():
            per_seed = []
            for s in seeds:
                lg = np.concatenate([SE.logits(arch, f["fold"], s, out / "encoders") for f in fs])
                y = np.concatenate([targets[f["fold"]][0] for f in fs])
                own = [o for f in fs for o in targets[f["fold"]][1]]
                m = port.Mx.evaluate(lg, y, own, THRESHOLD)
                per_seed.append({k: float(m[k]) for k in ("micro_f1", "macro_f1", "exact_set_accuracy",
                                                           "precision_at_1", "bce")} | {"n": int(m["n"])})
            res[arch][g] = {k: {"mean": float(np.mean([p[k] for p in per_seed])),
                                "min": float(np.min([p[k] for p in per_seed])),
                                "max": float(np.max([p[k] for p in per_seed]))}
                            for k in ("micro_f1", "macro_f1", "exact_set_accuracy", "precision_at_1", "bce")}
            res[arch][g]["n_windows_per_seed"] = per_seed[0]["n"]
    return res


def render_encoder_test(res) -> str:
    lines = ["## Table 1T. Encoder prediction on TEST (encoders trained in this study; opened once)", "",
             "Pooled test windows of the listed folds per seed, then mean [min, max] over seeds 0-9. Threshold 0.3 "
             "(validation-selected in protocol 1.2). Descriptive.", "",
             "| Encoder | Folds | Micro-F1 | Macro-F1 | Exact-set | Precision@1 | Windows per seed |",
             "|---|---|---|---|---|---|---|"]
    for arch, by in res.items():
        for g, m in by.items():
            c = lambda k: f"{_fmt(m[k]['mean'])} [{_fmt(m[k]['min'])}, {_fmt(m[k]['max'])}]"
            lines.append(f"| {registry.ENCODER_CLASS[arch]} | {g} | {c('micro_f1')} | {c('macro_f1')} | "
                         f"{c('exact_set_accuracy')} | {c('precision_at_1')} | {m['n_windows_per_seed']} |")
    return "\n".join(lines)


def learning_table(out) -> str:
    """Table 8 (part): learning diagnostics from the cells' result.json (validation numbers only)."""
    lines = ["## Table 8. Learning diagnostics (validation; complete full-budget cells only)", "",
             "Dataset CAM-LDS; 32 folds x seeds 0-9 per arm; 20 validation repeats per run. Unit: cell. Descriptive.",
             "", "| Arm | Cells | Val E1 (mean) | Best update (median of 488) | Constant validation policy | "
             "Distinct joint actions (mean) | Actor moved from init (share) | Explained variance (last, mean) |",
             "|---|---|---|---|---|---|---|---|"]
    for a in arms.MAIN + arms.DIAGNOSTIC:
        recs = [paths.read_json(cells.cell_dir(a.name, f["fold"], s, out) / "result.json")
                for f in cells.folds() for s in range(10) if cells.cell_complete(a.name, f["fold"], s, out)]
        if not recs:
            lines.append(f"| {a.name} | 0 | pending | pending | pending | pending | pending | pending |")
            continue
        ev = [r["diagnostics_last"].get("explained_variance") for r in recs]
        ev = [x for x in ev if x is not None]
        lines.append(
            f"| {a.name} | {len(recs)} | {_fmt(float(np.mean([r['best_validation']['E1'] for r in recs])))} | "
            f"{np.median([r['best_update'] for r in recs]):.0f} | "
            f"{sum(r['validation_actions']['constant_policy'] for r in recs)} / {len(recs)} | "
            f"{np.mean([r['validation_actions']['distinct_joint_actions'] for r in recs]):.1f} | "
            f"{np.mean([r['parameter_change']['actor_selected_vs_init_l2'] > 0 for r in recs]):.2f} | "
            f"{_fmt(float(np.mean(ev))) if ev else 'n/a'} |")
    return "\n".join(lines)


def write_reports(out):
    parts = ["# EEMARL v.1 validation-level report (no test number appears here)", "", encoder_table(), ""]
    gp = out / "gate" / "GATE.json"
    if gp.exists():
        c = paths.read_json(gp)["criteria"]
        parts += ["## Environment gate (validation only)", "",
                  "| Criterion | Pass |", "|---|---|"] + [f"| {k} | {v['pass']} |" for k, v in c.items()
                                                         if k.startswith("EG")] + [""]
    parts += [history_fallback_table(out), "", learning_table(out), ""]
    counts = AN.completion_counts(out)
    parts += ["## Table 8 (part). Cell completion", "", "| Arm | Complete / expected | Counterfactual (test) |",
              "|---|---|---|"] + [f"| {k} | {v['complete']} / {v['expected']} | {v['counterfactual_test']} |"
                                  for k, v in counts.items()]
    paths.write_json(out / "COMPLETION.json", counts)
    paths.write_json(out / "CELL_MANIFEST.json", AN.cell_manifest(out))
    (out / "VALIDATION_REPORT.md").write_text("\n".join(parts) + "\n", encoding="utf-8")
    print("wrote", out / "VALIDATION_REPORT.md")


# ── result building (split-agnostic) ─────────────────────────────────────────────────────────────────────

def _conditions(arm):
    return [c for c in AN.CF_CONDITIONS if arm.encoder is not None or not c.startswith("history")]


def build_results(split, folds, seeds, out) -> dict:
    names = [a.name for a in arms.MAIN + arms.DIAGNOSTIC]
    rows = AN.collect(split, "dynamic", names, folds, seeds, out)
    rows.update(AN.collect_refs(split, cells.REFERENCES, folds, seeds, out))
    cf_rows = {a.name: {c: AN.collect(split, c, [a.name], folds, seeds, out)[a.name] for c in _conditions(a)}
               for a in arms.MAIN + arms.DIAGNOSTIC}
    prim = lambda rs: [r for r in rs if r["family"] == "variant_held_out"]          # noqa: E731
    unseen = lambda rs: [r for r in rs if r["family"] == "scenario_held_out"]       # noqa: E731
    values = {k: MC.run_metrics(prim(rs)) for k, rs in rows.items()}
    for a, conds in cf_rows.items():
        values[f"{a}:dynamic"] = values[a]
        for c, rs in conds.items():
            values[f"{a}:{c}"] = MC.run_metrics(prim(rs))
    scen_of = {r["run"]: r["scenario"] for rs in rows.values() for r in rs}
    families = {name: AN.family(values, pairs, scen_of) for name, pairs in AN.FAMILIES.items()}
    causal = {a: {c: {m: AN.contrast(values[f"{a}:dynamic"][m], values[f"{a}:{c}"][m]) for m in ("E1", "P1")}
                  for c in conds} for a, conds in cf_rows.items()}
    levels = {k: {m: AN.level(v) for m, v in values[k].items()} for k in rows}
    balanced = {k: {m: AN.scenario_balanced(v, scen_of) if v else None for m, v in values[k].items()} for k in rows}
    levels_unseen = {k: {m: AN.level(v) for m, v in MC.run_metrics(unseen(rs)).items()} for k, rs in rows.items()}
    gates = {a: {"known": MC.gate_summary(prim(rows[a])), "unseen": MC.gate_summary(unseen(rows[a]))}
             for a in names}
    def rows_of(key):
        arm, _, c = key.partition(":")
        return rows[arm] if c in ("", "dynamic") else cf_rows[arm][c]

    pairs = sorted({(a, b) for fam in ("F1_history", "F2_learner", "F3_encoder", "F4_response_vs_fixed")
                    for a, b, _ in AN.FAMILIES[fam]})
    robust = {f"{a} - {b}": AN.robustness(prim(rows_of(a)), prim(rows_of(b))) for a, b in pairs}
    supporting = {
        "gated_minus_concat_E1": AN.contrast(values[AN.T]["E1"], values["allpos_concat_MAPPO"]["E1"]),
        "gated_minus_concat_P1": AN.contrast(values[AN.T]["P1"], values["allpos_concat_MAPPO"]["P1"]),
    }
    return {"split": split, "folds": [f["fold"] for f in folds], "seeds": list(seeds),
            "n_primary_runs": len(values[AN.T]["E1"]), "families": families, "causal": causal,
            "levels_primary": levels, "levels_scenario_balanced": balanced,
            "levels_unseen_descriptive": levels_unseen, "gate": gates,
            "supporting": supporting, "robustness": robust, "per_run_primary": values}


def _metric_table(res, title, keys, metrics, note, block="levels_primary"):
    head = "| Method | " + " | ".join(metrics) + " |"
    lines = [f"## {title}", "", note, "", head, "|---" * (len(metrics) + 1) + "|"]
    for k in keys:
        if k not in res[block]:
            continue
        label = k + (" (nondeployable future-information reference)" if k.replace("ref:", "") in cells.NONDEPLOYABLE else "")
        lines.append(f"| {label} | " + " | ".join(_ci(res[block][k][m]) if m in res[block][k] else "n/a"
                                                for m in metrics) + " |")
    return "\n".join(lines)


def _family_table(rows, title, note):
    lines = [f"## {title}", "", note, "",
             "| A | B | Metric | Mean diff (A - B) | 95% CI | p (Holm) | dz | A better / B better / ties | n | "
             "Scenario-balanced diff | Verdict |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in rows:
        lines.append(f"| {c['a']} | {c['b']} | {c['metric']} | {_fmt(c['mean_diff'])} | "
                     f"[{_fmt(c['ci95'][0])}, {_fmt(c['ci95'][1])}] | {_fmt(c.get('p_holm'), 4)} | "
                     f"{_fmt(c['cohens_dz'], 2)} | {c['a_better']} / {c['b_better']} / {c['ties']} | "
                     f"{c['n_runs']} | {_fmt(c.get('scenario_balanced_diff'))} | {c['verdict']} |")
    return "\n".join(lines)


def render_results(res, banner) -> str:
    n = res["n_primary_runs"]
    meta = (f"Dataset CAM-LDS; split {res['split']}; folds {len(res['folds'])}; seeds {res['seeds'][0]}-"
            f"{res['seeds'][-1]}; 20 repeats per run and seed (smoke: 2); unit = attack run (seeds and repeats "
            f"pooled per run); primary = variant-held-out runs (n = {n}); 95% bootstrap CI (10,000, seed 20261103).")
    arm_keys = [a.name for a in arms.MAIN]
    ref_keys = [f"ref:{r}" for r in cells.REFERENCES]
    p = [f"# EEMARL response revision results: {banner}", "", meta, ""]
    p += [_metric_table(res, "Table 2. Eight-arm CAM-LDS ablation", arm_keys + ["allpos_concat_MAPPO"],
                        list(AN.MAIN_TABLE) + ["response_hit_rate", "exposure_rate"],
                        "Levels, descriptive (the preregistered tests are Tables 6a-6c)."), ""]
    bal = ["## Table 2b. Scenario-balanced levels (each scenario weighted equally; scenarios are imbalanced)", "",
           "Mean over scenarios of the per-scenario mean over runs. Descriptive.", "",
           "| Method | " + " | ".join(AN.MAIN_TABLE) + " |", "|---" * (len(AN.MAIN_TABLE) + 1) + "|"]
    for k in arm_keys + ref_keys:
        if k in res["levels_scenario_balanced"]:
            bal.append(f"| {k} | " + " | ".join(_fmt(res["levels_scenario_balanced"][k].get(m))
                                                for m in AN.MAIN_TABLE) + " |")
    p += ["\n".join(bal), ""]
    p += ["## Table 3. CasinoLimit results", "", "Not produced by EEMARL v.1 (BLOCKERS.md, B6).", ""]
    p += [_metric_table(res, "Table 4. Main same-environment comparison", arm_keys + ref_keys,
                        list(AN.MAIN_TABLE), "P1, hit rate, E1, depth, horizon-capped target score: higher is better; normalised response "
                        "cost: lower is better. Adapted paper baselines: not in v1 (BLOCKERS.md, B4). Descriptive."), ""]
    p += [_metric_table(res, "Table 5. Response behaviour", arm_keys + ref_keys, list(AN.BEHAVIOUR_TABLE),
                        "Exposure down; response changes and high-interaction budget use are "
                        "descriptive.  Descriptive."), ""]
    p += [_metric_table(res, "Table 5a. Supporting response and deception metrics", arm_keys + ref_keys,
                        list(AN.SUPPORT_TABLE), "Descriptive (METRIC_SPEC.md gives every formula)."), ""]
    p += [_metric_table(res, "Table 5b. Interaction depth", arm_keys,
                        list(AN.DEPTH_TABLE) + list(AN.KINDS_TABLE), "Descriptive."), ""]
    fam = res["families"]
    p += [_family_table(fam["F4_response_vs_fixed"], "Table 6a. Learned versus fixed responses (TEMARL)",
                        "Family F4, preregistered, Holm within the family."), ""]
    p += [_family_table(fam["F5_interaction"], "Table 6b. Interaction sensitivity: Delta E1(k), Delta P1(k) "
                        "(TEMARL)", "Family F5, preregistered, Holm across the 4 tests (2 interventions x E1, P1)."), ""]
    lines = ["## Table 6c. Causal contrasts for every arm (dynamic minus condition)", "",
             "Descriptive (only TEMARL's F4/F5 are preregistered). Mean difference [95% CI], E1 then P1.", "",
             "| Arm | " + " | ".join(AN.CF_CONDITIONS) + " |", "|---" * (len(AN.CF_CONDITIONS) + 1) + "|"]
    for a, conds in res["causal"].items():
        cell = lambda c: ("n/a" if c not in conds else                                        # noqa: E731
                          " / ".join(f"{_fmt(conds[c][m]['mean_diff'])} [{_fmt(conds[c][m]['ci95'][0])}, "
                                     f"{_fmt(conds[c][m]['ci95'][1])}]" for m in ("E1", "P1")))
        lines.append(f"| {a} | " + " | ".join(cell(c) for c in AN.CF_CONDITIONS) + " |")
    p += ["\n".join(lines), ""]
    for name, title in (("F1_history", "Table 6d. History (TEMARL vs NoHistory MAPPO)"),
                        ("F2_learner", "Table 6e. Learner (TEMARL vs Transformer + IPPO)"),
                        ("F3_encoder", "Table 6f. Encoder (TEMARL vs LSTM / GRU MAPPO)"),
                        ("F6_vs_references", "Table 6g. Every arm versus random and fixed responses")):
        p += [_family_table(fam[name], title, f"Family {name.split('_')[0]}, preregistered, Holm within the "
                                              "family."), ""]
    s = res["supporting"]
    p += ["## Supporting contrasts (descriptive)", "", "| Contrast | Mean diff | 95% CI | n |", "|---|---|---|---|"]
    for k, c in s.items():
        p.append(f"| {k} | {_fmt(c['mean_diff'])} | [{_fmt(c['ci95'][0])}, {_fmt(c['ci95'][1])}] | {c['n_runs']} |")
    p += ["", "## Robustness of the preregistered contrasts (descriptive)", "",
          "Per seed: the contrast from that seed's episodes only (mean difference over runs). Per scenario: the "
          "contrast over that scenario's runs. Shows whether a result is carried by one seed or one scenario.", "",
          "| Contrast | Metric | Seeds with A > B | Per-seed range | Per scenario: mean diff (runs) |",
          "|---|---|---|---|---|"]
    for name, r in res["robustness"].items():
        for m in ("E1", "P1"):
            ds = [v[m] for v in r["by_seed"].values() if v[m] is not None]
            sc = "; ".join(f"{k}: {_fmt(v[m]['mean_diff'])} ({v[m]['n_runs']})" for k, v in r["by_scenario"].items())
            p.append(f"| {name} | {m} | {sum(d > 0 for d in ds)} / {len(ds)} | "
                     f"{_fmt(min(ds)) if ds else 'n/a'} to {_fmt(max(ds)) if ds else 'n/a'} | {sc} |")
    p += ["", "## Table 7. Gate diagnostics (g weights the current state, 1 - g weights history)", "",
          "Every traced step and agent; descriptive.", "",
          "| Arm | Subset | mean g | std g | p5 / p50 / p95 | below 0.05 | above 0.95 | steps |",
          "|---|---|---|---|---|---|---|---|"]
    for a, gs in res["gate"].items():
        for sub, g in gs.items():
            if not g.get("available"):
                p.append(f"| {a} | {sub} | n/a (no gate or no steps) | | | | | |")
                continue
            q = g["quantiles_g"]
            p.append(f"| {a} | {sub} | {_fmt(g['mean_g'])} | {_fmt(g['std_g'])} | {_fmt(q['p5'], 2)} / "
                     f"{_fmt(q['p50'], 2)} / {_fmt(q['p95'], 2)} | {_fmt(g['saturated_below_0.05'])} | "
                     f"{_fmt(g['saturated_above_0.95'])} | {g['steps']} |")
    p += ["", _metric_table(res, "Unseen-scenario folds (descriptive, few scenario units)", arm_keys + ref_keys,
                            ["E1", "P1", "episode_hit_rate", "response_hit_rate"], "S2, S3, S6 test runs; descriptive only.",
                            block="levels_unseen_descriptive"), ""]
    return "\n".join(p) + "\n"


# ── one-time test opening ────────────────────────────────────────────────────────────────────────────────

def opening_inputs(out) -> dict:
    from ..encoders import sealed as SE
    """Hashes of everything the test report is built from. Each artifact was already checked against its record
    by the completeness checks, so these record hashes pin it: per cell the result record (actor, traces,
    diagnostics, sealed test file, run identity) and the counterfactual record; per (fold, seed) the reference
    record; the gate files and the freeze file."""
    rows = AN.cell_manifest(out)
    for row in rows:
        cf = cells.cell_dir(row["arm"], row["fold"], row["seed"], out) / "counterfactual_test_record.json"
        row["counterfactual_record_sha256"] = paths.sha_file(cf) if cf.exists() else None
    refs = {}
    for f in cells.folds():
        for s in range(10):
            rp = cells.ref_dir(f["fold"], s, out) / "references_test.json"
            refs[f"{f['fold']}/s{s}"] = paths.sha_file(rp) if rp.exists() else None
    files = {}
    for fp in (out / "gate" / "GATE.json", out / "gate" / "fixed_joints.json", paths.ROOT / "FREEZE_RESPONSE.json",
               out / "RUN_STACK.json"):
        files[fp.name] = paths.sha_file(fp) if fp.exists() else None
    encs = {}
    for arch in registry.ARCHS:
        for f in cells.folds():
            for s in range(10):
                sr = SE.record(arch, f["fold"], s, out / "encoders")
                encs[f"{arch}/{f['fold']}/s{s}"] = sr["sha256"] if sr else None
    return {"cells": rows, "references": refs, "files": files, "encoders": encs}


def encoder_missing() -> list:
    from ..encoders import sealed as SE
    return [f"{a}/{f['fold']}/s{s}" for a in registry.ARCHS for f in cells.folds() for s in range(10)
            if not (registry.complete(a, f["fold"], s) and SE.ok(a, f["fold"], s))]


def open_test(out):
    opened = out / "OPENED" / "OPENED.json"
    if opened.exists():
        raise SystemExit("the EEMARL test was already opened; it is never scored again")
    counts = AN.completion_counts(out)
    missing = {k: v for k, v in counts.items()
               if v["complete"] < v["expected"]
               or (v["counterfactual_test"] is not None and v["counterfactual_test"] < v["expected"])}
    if missing:
        raise SystemExit(f"refusing to open the test: incomplete {missing}")
    enc_missing = encoder_missing()
    if enc_missing:
        raise SystemExit(f"refusing to open the test: {len(enc_missing)} encoder cells incomplete, "
                         f"e.g. {enc_missing[:3]}")
    # The first attempt records the hashes of every sealed input (written once, never replaced). A retry after a
    # crash may only rebuild the report from IDENTICAL inputs; no evaluation or selection happens here, and the
    # freeze pins the code. Every attempt is logged before any work, so a crashed attempt stays on record.
    inputs_sha = paths.fingerprint(opening_inputs(out))
    first = out / "OPENING_INPUTS.json"
    if first.exists():
        if paths.read_json(first)["sha256"] != inputs_sha:
            raise SystemExit("retry refused: the sealed inputs differ from those recorded at the first opening "
                             "attempt (OPENING_INPUTS.json)")
    else:
        paths.write_json(first, {"first_attempt": time.strftime("%Y-%m-%d %H:%M:%S"), "sha256": inputs_sha,
                                 "inputs": opening_inputs(out)})
    log = out / "OPENING_ATTEMPTS.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"started": time.strftime("%Y-%m-%d %H:%M:%S"), "completion": counts,
                             "inputs_sha256": inputs_sha}) + "\n")
    res = build_results("test", cells.folds(), list(range(10)), out)
    res["completion"] = counts
    res["encoder_test"] = encoder_test_results(out)
    tmp, final = out / "OPENED.tmp", out / "OPENED"
    if tmp.exists():
        shutil.rmtree(tmp)
    paths.write_json(tmp / "RESULTS.json", res)
    body = render_results(res, "TEST (opened once)")
    if res["encoder_test"]:
        body += "\n\n" + render_encoder_test(res["encoder_test"]) + "\n"
    paths.write_bytes(tmp / "TEST_REPORT.md", body.encode("utf-8"))
    if paths.fingerprint(opening_inputs(out)) != inputs_sha:
        raise RuntimeError("sealed inputs changed while the test report was being built; nothing published")
    if final.exists():                       # left by an attempt that failed before its marker: rebuilt above
        shutil.rmtree(final)
    tmp.replace(final)                       # publish the complete report at once, then the marker
    paths.write_json(opened, {"opened": time.strftime("%Y-%m-%d %H:%M:%S"), "completion": counts,
        "inputs_sha256": inputs_sha,
        "results_sha256": paths.sha_file(final / "RESULTS.json"),
        "report_sha256": paths.sha_file(final / "TEST_REPORT.md")})
    print("test opened ->", final / "TEST_REPORT.md")
