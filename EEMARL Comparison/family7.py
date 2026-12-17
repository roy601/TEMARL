# -*- coding: utf-8 -*-
"""Family 7 (ADDENDUM_1.1_COMPARATORS.md): EEMARL's three MAPPO encoder arms minus each adapted baseline.

Confirmatory: allpos_MAPPO, lstm_MAPPO and gru_MAPPO minus adapted Lin 2026, DRD-PPO, D3O-IIoT and ASD-TGXAI, on
E1 and P1 = 24 contrasts, one Holm family. Unit: the attack run (the 29 variant-held-out test runs); seeds and
repeats are pooled per run, never counted as independent attacks. Statistics are EEMARL's own
(`eemarl.comparisons.analysis`: paired bootstrap 95 % CI, unadjusted, 10,000 resamples; two-sided Wilcoxon
signed-rank; Holm; positive / negative / tied run counts; scenario-balanced difference). Equivalence is never
claimed from a non-significant contrast.

Descriptive only (no tests): the IPPO arms and NoHistory_MAPPO minus each baseline; the 3 unseen-scenario folds;
depth, exposure, cost and the other response metrics; per-seed and per-scenario robustness.

Same episodes: every trace used (EEMARL's and each baseline's) is checked against the hash in its cell record and
then REPLAYED step by step against the episodes recomputed now (`cells.eval_specs`, the environment's uniform
draws included) with EEMARL's `trace.replay_check`; the episode list of every cell must also equal EEMARL's
allpos_MAPPO cell of the same fold and seed.

`open_test` runs ONCE: only after EEMARL's own test was opened (`run_eemarl.py open-test`), with all four
methods frozen and every cell complete. `dry_run` does the same on validation traces (already known) to check
the pipeline; it never reads a test file.
"""
from __future__ import annotations

import importlib
import json
import shutil
import time
from pathlib import Path

import numpy as np

from common import core
from common.core import MC, TR, cells, paths
from eemarl.comparisons import analysis as AN

CONFIRMATORY = ("allpos_MAPPO", "lstm_MAPPO", "gru_MAPPO")
DESCRIPTIVE = ("allpos_IPPO", "lstm_IPPO", "gru_IPPO", "NoHistory_IPPO", "NoHistory_MAPPO")
REFERENCE_ARM = "allpos_MAPPO"                     # the episode list every other cell must match
METHOD_MODULES = ("adapted_lin.lin", "adapted_drdppo.drdppo", "adapted_d3o.d3o_v2_1", "adapted_asd.asd")
# A superseded version may serve the validation dry run until its successor's cells exist, never the test opening:
# replace it in METHOD_MODULES with its successor (after that successor is frozen and complete) before open-test.
SUPERSEDED = {"adapted_d3o.d3o": "adapted_d3o.d3o_v2_1"}   # D3O 2.0 -> 2.1 (next-state max fix, 2026-12-12)
OUTCOMES = ("E1", "P1")
EXTRA_METRICS = ("response_hit_rate", "episode_hit_rate", "distinct_techniques", "lure_chains",
                 "longest_engagement", "exposure_rate", "response_cost", "normalised_response_cost",
                 "high_response_budget_use", "denied_request_share", "response_change_rate",
                 "horizon_capped_target_score")
PRIMARY, UNSEEN = "variant_held_out", "scenario_held_out"
N_PRIMARY_RUNS = 29
EEMARL_OUT = paths.RESULTS                          # EEMARL's results folder (results_standalone)


def methods():
    return [importlib.import_module(m) for m in METHOD_MODULES]


def label(method) -> str:
    return f"adapted_{method.NAME}"


# ----------------------------------------------------------------------------------------------- collection
def _sources(fold, seed, split, eemarl_out, out, ms):
    """(name, trace path, recorded trace sha, cell dir) for every arm and baseline of one fold and seed;
    EEMARL's reference arm first."""
    key = f"trace_{split}_dynamic"
    for name in (REFERENCE_ARM,) + tuple(a for a in CONFIRMATORY + DESCRIPTIVE if a != REFERENCE_ARM):
        d = cells.cell_dir(name, fold["fold"], seed, eemarl_out)
        yield name, d / "traces" / f"{split}_dynamic.npz", paths.read_json(d / "result.json")["hashes"][key], d
    for m in ms:
        d = core.cell_dir(m, fold["fold"], seed, out)
        yield label(m), d / "traces" / f"{split}_dynamic.npz", paths.read_json(d / "result.json")["hashes"][key], d


def _episode_list(tr) -> tuple:
    return tuple(tuple(np.asarray(tr[k]).tolist()) for k in ("ep_run", "ep_repeat", "ep_scenario", "ep_entry",
                                                              "ep_target", "ep_horizon", "ep_p1"))


def collect(split, folds, seeds, eemarl_out=EEMARL_OUT, out=None, ms=None) -> tuple:
    """{name: episode-count rows} over the given folds and seeds, after the integrity, replay and same-episode
    checks. Returns (rows, checks)."""
    ms = ms or methods()
    cfg, rules = cells.config()
    rows, checks = {}, {"traces": 0, "steps_replayed": 0, "sealed_e1_checked": 0}
    for f in folds:
        for s in seeds:
            specs, _ = cells.eval_specs(f, split, s, cells.REPEATS, cfg)
            ref = None
            for name, path, sha, d in _sources(f, s, split, eemarl_out, out, ms):
                if paths.sha_file(path) != sha:
                    raise RuntimeError(f"trace integrity failure: {path}")
                tr = TR.load(path)
                h = tr["header"]
                if (h.get("fold"), int(h.get("seed", -1)), h.get("split")) != (f["fold"], s, split):
                    raise RuntimeError(f"{path}: header is for another fold, seed or split")
                checks["steps_replayed"] += TR.replay_check(tr, specs, cfg, rules, core.MAX_STEPS)
                eps = _episode_list(tr)
                if ref is None:
                    ref = eps
                elif eps != ref:
                    raise RuntimeError(f"{path}: not the same episodes as EEMARL's {REFERENCE_ARM} cell")
                counts = MC.episode_counts(tr)
                if split == "test" and name.startswith("adapted_"):      # the sealed record agrees with the trace
                    rec = paths.read_json(d / "result.json")
                    if paths.sha_file(d / "sealed_test.json") != rec["sealed_test_sha256"]:
                        raise RuntimeError(f"{d}: sealed test file integrity failure")
                    sealed = paths.read_json(d / "sealed_test.json")["summary"]
                    if abs(float(np.mean([c["engaged"] for c in counts])) - sealed["E1"]) > 1e-12:
                        raise RuntimeError(f"{d}: test trace E1 differs from the sealed record")
                    checks["sealed_e1_checked"] += 1
                rows.setdefault(name, []).extend(dict(c, family=f["family"], seed=s) for c in counts)
                checks["traces"] += 1
    return rows, checks


# ----------------------------------------------------------------------------------------------- statistics
def _descriptive(c: dict) -> dict:
    """A contrast reported without a test (descriptive families)."""
    return {k: c[k] for k in ("mean_diff", "ci95", "n_runs", "a_better", "b_better", "ties")}


def analyse(rows: dict, ms=None, require_runs: int | None = None) -> dict:
    ms = ms or methods()
    base = [label(m) for m in ms]
    prim = {k: [r for r in v if r["family"] == PRIMARY] for k, v in rows.items()}
    unseen = {k: [r for r in v if r["family"] == UNSEEN] for k, v in rows.items()}
    values = {k: MC.run_metrics(v) for k, v in prim.items()}
    values_unseen = {k: MC.run_metrics(v) for k, v in unseen.items()}
    scen_of = {r["run"]: r["scenario"] for rs in rows.values() for r in rs}

    pairs = [(a, b, m) for a in CONFIRMATORY for b in base for m in OUTCOMES]
    fam = AN.family(values, pairs, scen_of)                                   # Holm over the 24 contrasts
    if require_runs is not None:
        bad = [(c["a"], c["b"], c["metric"], c["n_runs"]) for c in fam
               if c["n_runs"] != require_runs and not (c["metric"] == "P1" and 0 < c["n_runs"] <= require_runs)]
        if bad:
            raise RuntimeError(f"contrasts without the expected {require_runs} primary runs: {bad[:4]}")
    descriptive = {f"{a} - {b}": {m: _descriptive(AN.contrast(values[a][m], values[b][m])) for m in OUTCOMES}
                   for a in DESCRIPTIVE for b in base}
    unseen_contrasts = {f"{a} - {b}": {m: _descriptive(AN.contrast(values_unseen[a][m], values_unseen[b][m]))
                                       for m in OUTCOMES}
                        for a in CONFIRMATORY for b in base}
    names = list(CONFIRMATORY) + list(DESCRIPTIVE) + base
    levels = {k: {m: AN.level(values[k][m]) for m in OUTCOMES + EXTRA_METRICS} for k in names}
    levels_unseen = {k: {m: AN.level(values_unseen[k][m]) for m in OUTCOMES} for k in names}
    balanced = {k: {m: AN.scenario_balanced(values[k][m], scen_of) if values[k][m] else None for m in OUTCOMES}
                for k in names}
    robust = {f"{a} - {b}": AN.robustness(prim[a], prim[b]) for a in CONFIRMATORY for b in base}
    return {"family7": fam, "descriptive_vs_other_arms": descriptive, "unseen_descriptive": unseen_contrasts,
            "levels_primary": levels, "levels_unseen_descriptive": levels_unseen,
            "levels_scenario_balanced": balanced, "robustness": robust,
            "n_primary_runs": {k: len(values[k]["E1"]) for k in names},
            "per_run_primary": {k: {m: values[k][m] for m in OUTCOMES} for k in names}}


# ----------------------------------------------------------------------------------------------- report
def _f(v, nd=3):
    return "-" if v is None else f"{v:.{nd}f}"


def _d(v, nd=3):
    """A difference, always signed."""
    return "-" if v is None else f"{v:+.{nd}f}"


def _ci(c, nd=3):
    lo, hi = c["ci95"]
    return "-" if lo is None else f"[{lo:.{nd}f}, {hi:.{nd}f}]"


def render(res: dict, banner: str) -> str:
    L = [f"# Family 7: EEMARL vs adapted baselines ({banner})", "",
         "Each contrast is EEMARL arm minus adapted baseline, paired by attack run (seeds and repeats pooled per "
         "run). Primary: the variant-held-out runs. CI = unadjusted paired bootstrap 95 %; p = two-sided "
         "Wilcoxon; Holm over the 24 contrasts. '+ / - / =' = runs where EEMARL is higher / lower / tied. "
         "A contrast without a shown difference is not evidence of equivalence.", "",
         "## Confirmatory (24 contrasts, one Holm family)", "",
         "| EEMARL arm | Baseline | Outcome | Diff | 95 % CI | p | Holm p | + / - / = | Scenario-balanced | Verdict |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for c in res["family7"]:
        L.append(f"| {c['a']} | {c['b']} | {c['metric']} | {_d(c['mean_diff'])} | {_ci(c)} | {_f(c['p'], 4)} | "
                 f"{_f(c['p_holm'], 4)} | {c['a_better']} / {c['b_better']} / {c['ties']} | "
                 f"{_d(c.get('scenario_balanced_diff'))} | {c['verdict']} |")
    L += ["", "## Levels (primary runs; mean over runs, bootstrap 95 % CI)", "",
          "| Arm / baseline | E1 | P1 | Response hit rate | Distinct techniques | Exposure | Normalised cost |",
          "|---|---|---|---|---|---|---|"]
    for k, v in res["levels_primary"].items():
        L.append(f"| {k} | " + " | ".join(f"{_f(v[m]['mean'])} {_ci(v[m])}" for m in
                                         ("E1", "P1", "response_hit_rate", "distinct_techniques", "exposure_rate",
                                          "normalised_response_cost")) + " |")
    L += ["", "## Descriptive, no tests: IPPO arms and NoHistory_MAPPO minus each baseline (primary runs)", "",
          "| Contrast | E1 diff | E1 CI | P1 diff | P1 CI |", "|---|---|---|---|---|"]
    for k, v in res["descriptive_vs_other_arms"].items():
        L.append(f"| {k} | {_d(v['E1']['mean_diff'])} | {_ci(v['E1'])} | {_d(v['P1']['mean_diff'])} | "
                 f"{_ci(v['P1'])} |")
    L += ["", "## Descriptive, no tests: unseen-scenario folds", "",
          "| Contrast | E1 diff | E1 CI | P1 diff | P1 CI | Runs |", "|---|---|---|---|---|---|"]
    for k, v in res["unseen_descriptive"].items():
        L.append(f"| {k} | {_d(v['E1']['mean_diff'])} | {_ci(v['E1'])} | {_d(v['P1']['mean_diff'])} | "
                 f"{_ci(v['P1'])} | {v['E1']['n_runs']} |")
    L += ["", "## Robustness (descriptive): sign of the E1 difference per seed", "",
          "| Contrast | Seeds with EEMARL higher | Lowest seed diff | Highest seed diff |", "|---|---|---|---|"]
    for k, v in res["robustness"].items():
        d = [x["E1"] for x in v["by_seed"].values() if x["E1"] is not None]
        L.append(f"| {k} | {sum(x > 0 for x in d)} of {len(d)} | {_d(min(d)) if d else '-'} | "
                 f"{_d(max(d)) if d else '-'} |")
    ck = res.get("checks", {})
    L += ["", f"Checks: {ck.get('traces')} traces hash-checked and replayed ({ck.get('steps_replayed')} steps), "
              f"same episodes as EEMARL's {REFERENCE_ARM} in every cell; sealed-record E1 matched for "
              f"{ck.get('sealed_e1_checked')} baseline test cells.", ""]
    return "\n".join(L)


# ----------------------------------------------------------------------------------------------- runs
def dry_run(eemarl_out=EEMARL_OUT, out=None, folds=None, seeds=range(10), dest=None) -> dict:
    """The whole pipeline on VALIDATION traces (already known); never reads a test file. Rewritable."""
    folds = folds or cells.folds()
    ms = methods()
    rows, checks = collect("val", folds, list(seeds), eemarl_out, out, ms)
    res = analyse(rows, ms)
    res.update({"split": "val", "folds": [f["fold"] for f in folds], "seeds": list(seeds), "checks": checks})
    dest = dest or (out or core.RESULTS) / "FAMILY7_val"
    paths.write_json(dest / "RESULTS.json", res)
    banner = "VALIDATION dry run: pipeline check only; validation runs can recur across folds"
    paths.write_bytes(dest / "REPORT.md", render(res, banner).encode("utf-8"))
    return res


def _require_ready(eemarl_out, out, ms):
    for m in ms:
        core.require_freeze(m)
    opened = Path(eemarl_out) / "OPENED" / "OPENED.json"
    if not opened.exists():
        raise SystemExit("refusing: EEMARL's own test is not opened yet (run `run_eemarl.py open-test` first, "
                         "once, deliberately)")
    old = [f"{m.__name__} -> {SUPERSEDED[m.__name__]}" for m in ms if m.__name__ in SUPERSEDED]
    if old:
        raise SystemExit(f"refusing: superseded method version(s) in METHOD_MODULES: {old}")
    fs = cells.folds()
    missing = [f"{m.NAME}/{f['fold']}/s{s}" for m in ms for f in fs for s in range(10)
               if not core.cell_complete(m, f, s, out)]
    missing += [f"{a}/{f['fold']}/s{s}" for a in CONFIRMATORY + DESCRIPTIVE for f in fs for s in range(10)
                if not cells.cell_complete(a, f["fold"], s, eemarl_out)]
    if missing:
        raise SystemExit(f"refusing: {len(missing)} cells incomplete, e.g. {missing[:3]}")
    return opened


def opening_inputs(eemarl_out, out, ms, opened) -> dict:
    fs = cells.folds()
    return {"comparator_cells": {f"{m.NAME}/{f['fold']}/s{s}": paths.sha_file(core.cell_dir(m, f["fold"], s, out)
                                                                             / "result.json")
                                 for m in ms for f in fs for s in range(10)},
            "eemarl_cells": {f"{a}/{f['fold']}/s{s}": paths.sha_file(cells.cell_dir(a, f["fold"], s, eemarl_out)
                                                                     / "result.json")
                             for a in CONFIRMATORY + DESCRIPTIVE for f in fs for s in range(10)},
            "eemarl_opened_sha256": paths.sha_file(opened), "freeze_sha256": paths.sha_file(core.FREEZE),
            "addendum_sha256": paths.sha_lf(core.HERE / "ADDENDUM_1.1_COMPARATORS.md"),
            "family7_code_sha256": paths.sha_lf(Path(__file__))}


def open_test(eemarl_out=EEMARL_OUT, out=None) -> Path:
    """Score the sealed test ONCE. Every attempt is logged before any work; a retry after a crash may only
    rebuild the report from identical inputs (as EEMARL's open-test)."""
    root = (out or core.RESULTS) / "FAMILY7"
    marker = root / "OPENED.json"
    if marker.exists():
        raise SystemExit("Family 7 was already opened; it is never scored again")
    ms = methods()
    opened = _require_ready(eemarl_out, out, ms)
    inputs = opening_inputs(eemarl_out, out, ms, opened)
    sha = paths.fingerprint(inputs)
    first = root / "OPENING_INPUTS.json"
    if first.exists():
        if paths.read_json(first)["sha256"] != sha:
            raise SystemExit("retry refused: inputs differ from those recorded at the first opening attempt")
    else:
        paths.write_json(first, {"first_attempt": time.strftime("%Y-%m-%d %H:%M:%S"), "sha256": sha,
                                 "inputs": inputs})
    root.mkdir(parents=True, exist_ok=True)
    with open(root / "OPENING_ATTEMPTS.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"started": time.strftime("%Y-%m-%d %H:%M:%S"), "inputs_sha256": sha}) + "\n")
    rows, checks = collect("test", cells.folds(), list(range(10)), eemarl_out, out, ms)
    res = analyse(rows, ms, require_runs=N_PRIMARY_RUNS)
    res.update({"split": "test", "checks": checks, "inputs_sha256": sha})
    tmp, final = root / "OPENED.tmp", root / "OPENED"
    if tmp.exists():
        shutil.rmtree(tmp)
    paths.write_json(tmp / "RESULTS.json", res)
    paths.write_bytes(tmp / "REPORT.md", render(res, "TEST (opened once)").encode("utf-8"))
    if paths.fingerprint(opening_inputs(eemarl_out, out, ms, opened)) != sha:
        raise RuntimeError("inputs changed while the report was being built; nothing published")
    if final.exists():
        shutil.rmtree(final)
    tmp.replace(final)
    paths.write_json(marker, {"opened": time.strftime("%Y-%m-%d %H:%M:%S"), "inputs_sha256": sha,
                              "results_sha256": paths.sha_file(final / "RESULTS.json"),
                              "report_sha256": paths.sha_file(final / "REPORT.md")})
    return final / "REPORT.md"
