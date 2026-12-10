# -*- coding: utf-8 -*-
"""Idea 01 protocol 1.3 (prediction_kuwano/PROTOCOL_1.3.md): EEMARL's encoders vs the adapted Kuwano baseline.

Our side: EEMARL's own encoders (allpos Transformer primary; GRU and LSTM all-position), 32 folds x 10 seeds, trained
in the EEMARL study under the protocol 1.2 rule; their test logits were sealed unread by `eemarl/encoders/sealed.py`.
Kuwano's side: the predictions sealed on 2026-11-03 (`idea01_kuwano/sealed/predictions.jsonl`, never scored), used
as they are. Nothing is retrained and nothing about either side is chosen here.

Same task: every Kuwano prediction point is matched, in order, to EEMARL's test window of the same run and step
(run, position, exec_index, source row), and both are scored against EEMARL's own target matrix with the frozen
metric code (`metrics_cmd.py`). Our threshold: protocol 1.0 rule, per encoder, fold and seed, from (0.1 ... 0.5) on
VALIDATION micro-F1, ties to the smallest. EEMARL's fixed 0.3 is a descriptive sensitivity.

Analysis: protocol 1.0 Section 7, with EEMARL's implementation of the same statistics (bootstrap 10,000 resamples,
seed 20261103; two-sided Wilcoxon; Holm). Holm family of five on the 29 variant-held-out folds; the 3
scenario-held-out folds are descriptive with their ceilings.

Adapted Yu 2022 (prediction_yu/yu.py, trained here on CAM-LDS; test probabilities sealed): Family Y, EEMARL's three
encoders minus adapted Yu LSTM-seq2seq, the same statistics, its own Holm family of three; Yu GRU / RNN descriptive.

`dry_run` checks the pipeline on validation only (alignment, sealed files, thresholds); it never reads a test
target or a test logit. `open_test` runs ONCE, only after EEMARL's own test was opened, with this protocol frozen.
"""
from __future__ import annotations

import collections
import importlib.util
import json
import shutil
import time
from pathlib import Path

import numpy as np

from common import core
from common.core import cells, paths
from eemarl.comparisons import analysis as AN

HERE = Path(__file__).resolve().parent
COMP = core.HERE                                         # "EEMARL Comparison"
ROOT = COMP.parent                                       # repository root
KUWANO = ROOT / "idea01_kuwano"
SEALED_KUWANO = KUWANO / "sealed" / "predictions.jsonl"
KUWANO_VALIDATION = KUWANO / "out" / "validation.json"
PROTOCOL = HERE / "PROTOCOL_1.3.md"
FREEZE = HERE / "FREEZE_KUWANO.json"
EEMARL_OUT = paths.RESULTS
PROTOCOL_VERSION = "1.3"

# LF-normalised SHA-256 of every input this comparison relies on (all frozen earlier)
PINNED = {
    "idea01_kuwano/sealed/predictions.jsonl": "65f309988b61de24e1e3fe74f92079fe4edbbbe7fc2c7bd596b0b64ebfca1ccb",
    "idea01_kuwano/spec.py": "e35e8cb2cf4ec5ea6ba739eb75cd62effa6f313aef7825b44274e28f4ddf07a0",
    "idea01_kuwano/PROTOCOL.md": "52a690df0f046c55d4d945efa9c1877ee4f337b236e46b4ca06084f431ba8a49",
    "idea01_kuwano/PROTOCOL_1.2.md": "a88b9ed2369db6c76fa80de395f7750dfa4e1ceccea5678601cb09f66f960822",
    "camlds_real/out/steps.jsonl": "2d0886115d8082ef9dba5d2d001cd65f241ef5a84e4c0bf16d173e71fa0bff42",
    "EEMARL v.1/camlds_real/out/steps.jsonl": "2d0886115d8082ef9dba5d2d001cd65f241ef5a84e4c0bf16d173e71fa0bff42",
    "EEMARL v.1/Temarl_Test_v1_L1/metrics_cmd.py": "a2aa8aa7bb1e4225981ed9e25c4530c27fc8958528bb2d2b68e7d80dead1ccfa",
}
FROZEN_FILES = ("prediction_kuwano/PROTOCOL_1.3.md", "prediction_kuwano/kuwano_eemarl.py", "prediction_yu/yu.py",
                "tests/test_kuwano_eemarl.py")


def _load_spec():
    s = importlib.util.spec_from_file_location("idea01_spec_1_0", KUWANO / "spec.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


S10 = _load_spec()                                       # frozen protocol 1.0 constants
SEEDS = tuple(S10.SEEDS)
GRID = tuple(float(x) for x in S10.OUR_THRESHOLD_GRID)
EEMARL_THRESHOLD = 0.3                                   # registry.THRESHOLD (EEMARL's Table 1T); sensitivity only
ARCHS = ("allpos", "gru_allpos", "lstm_allpos")
ARCH_NAME = {"allpos": "EEMARL Transformer (allpos)", "gru_allpos": "EEMARL GRU (allpos)",
             "lstm_allpos": "EEMARL LSTM (allpos)"}
W = f"W{S10.WINDOW}"
CONDITIONS = (f"K-A-val@{W}", f"K-A-pub@{W}", f"K-B-val@{W}", "K-A-val@None", "K-A-pub@None", "K-B-val@None",
              "repeat_previous@n/a", "label_prior@n/a")
PRIMARY_COMPARATOR = f"{S10.PRIMARY_COMPARATOR}@{W}"
HOLM = (("allpos", f"K-A-val@{W}"), ("allpos", f"K-A-pub@{W}"), ("allpos", f"K-B-val@{W}"),
        ("gru_allpos", f"K-A-val@{W}"), ("lstm_allpos", f"K-A-val@{W}"))
YU_UNITS = ("LSTM", "GRU", "RNN")                     # adapted Yu 2022 (prediction_yu/yu.py)
YU_PRIMARY = "yu_LSTM"
HOLM_YU = tuple((a, YU_PRIMARY) for a in ARCHS)          # Family Y: a separate Holm family of three
METRICS = ("micro_f1", "exact_set_accuracy", "macro_f1", "precision_at_1", "recall_at_3", "recall_at_5")
FAMILY = {"variant_held_out": "variant", "scenario_held_out": "scenario"}
N_VARIANT_FOLDS = S10.EXPECTED["variant_folds"]          # 29
POINTS = {"variant": S10.EXPECTED["variant_points"], "scenario": S10.EXPECTED["scenario_points"]}  # 790, 331


def _registry():
    from eemarl.encoders import registry
    return registry


def _mx():
    return _registry().port.Mx                           # Temarl_Test_v1_L1/metrics_cmd.py (pinned)


def labels() -> dict:
    return dict(_registry().port.LABEL_ID)               # the 81 parent techniques, corpus vocabulary order


def scenario_of(fold_id: str) -> str:
    return fold_id[1:] if fold_id.startswith("S") else fold_id.split("_")[0]


# ------------------------------------------------------------------------------------------------- integrity
def check_pinned() -> dict:
    bad = {rel: paths.sha_lf(ROOT / rel) for rel, h in PINNED.items()
           if not (ROOT / rel).is_file() or paths.sha_lf(ROOT / rel) != h}
    if bad:
        raise SystemExit(f"refusing: pinned inputs changed: {bad}")
    return dict(PINNED)


def kuwano_points(path=SEALED_KUWANO) -> dict:
    """{(condition, fold): [(run, pos, exec_index)]} from the sealed file: point identities only, no prediction."""
    out = collections.defaultdict(list)
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            out[(r["condition"], r["fold"])].append((r["run"], int(r["pos"]), int(r["exec_index"])))
    return dict(out)


def kuwano_predictions(path=SEALED_KUWANO) -> dict:
    """OPEN-TEST ONLY: {(condition, fold): [record]} in file order (run, then position)."""
    out = collections.defaultdict(list)
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            out[(r["condition"], r["fold"])].append(r)
    return dict(out)


def fold_points(fold) -> list:
    """[(run, pos, exec_index)] of EEMARL's test windows of this fold, in EEMARL's order. Test INPUTS only: built
    from the window owners and source rows; no target is read."""
    d = _registry().data.fold_data(fold)
    runs = set(fold["test_runs"])
    seq = collections.defaultdict(list)
    for s in fold["_steps"]:
        if s["run"] in runs:
            seq[s["run"]].append(s)
    for r in seq.values():
        r.sort(key=lambda s: s["exec_index"])
    k, pts = collections.Counter(), []
    for run, row in zip(d["test_owners"], d["test_source_rows"]):
        k[run] += 1
        st = seq[run][k[run]]
        if st["source_row"] != row:
            raise RuntimeError(f"{fold['fold']}: window {run}/{k[run]} does not match its source row")
        pts.append((run, k[run], int(st["exec_index"])))
    return pts


def check_alignment(folds, kpts) -> dict:
    """Every condition covers every fold with exactly EEMARL's test points, in the same order; point counts equal
    protocol 1.0's (790 variant, 331 scenario, per condition)."""
    n = collections.Counter()
    for f in folds:
        pts = fold_points(f)
        for c in CONDITIONS:
            got = kpts.get((c, f["fold"]))
            if got != pts:
                raise SystemExit(f"refusing: Kuwano {c} points of {f['fold']} differ from EEMARL's test windows")
            n[(c, FAMILY[f["family"]])] += len(got)
    full = {FAMILY[f["family"]] for f in folds}
    if len({f["fold"] for f in folds}) == len(cells.folds()):
        for c in CONDITIONS:
            for fam in full:
                if n[(c, fam)] != POINTS[fam]:
                    raise SystemExit(f"refusing: {c} {fam} has {n[(c, fam)]} points, protocol 1.0 says {POINTS[fam]}")
    return {"conditions": len(CONDITIONS), "folds": len(folds),
            "points_per_condition": {fam: sum(v for (c, f_), v in n.items() if f_ == fam) // len(CONDITIONS)
                                     for fam in sorted(full)}}


# ------------------------------------------------------------------------------------------------- encoders
class EncoderSource:
    """EEMARL's frozen encoders on the PC that trained them. Validation logits come from the verified checkpoint
    (registry.load: SHA, training identity and validation-BCE reproduction); test logits only from the sealed file
    (sealed.logits: SHA and checkpoint SHA), and only in open_test."""

    def __init__(self, eemarl_out=EEMARL_OUT, device="cpu"):
        self.out, self.device = Path(eemarl_out), device

    def _root(self):
        return self.out / "encoders"

    def sealed_record(self, arch, fold, seed):
        from eemarl.encoders import sealed as SE
        if not SE.ok(arch, fold["fold"], seed, self._root()):
            return None
        return SE.record(arch, fold["fold"], seed, self._root())

    def validation(self, arch, fold, seed):
        """(validation logits, validation targets). Validation only."""
        import torch
        R = _registry()
        model, rec = R.load(arch, fold, seed, self.device, out_root=self._root())
        d = R.data.fold_data(fold)
        lg = R.variants.numpy_logits(model, *d["val"][:2], torch.device(self.device))
        y = np.asarray(d["val"][2], np.float64)
        if abs(_mx().bce(lg, y) - rec["validation_bce_reproduced"]) > 1e-4:
            raise RuntimeError(f"{arch}/{fold['fold']}/s{seed}: validation BCE not reproduced")
        return lg, y

    def test_logits(self, arch, fold, seed):
        """OPEN-TEST ONLY."""
        from eemarl.encoders import sealed as SE
        return SE.logits(arch, fold["fold"], seed, self._root())


class YuSource:
    """Adapted Yu 2022 cells (trained on any PC, results committed): frozen code, complete cells, sealed test
    probabilities (read only in open_test)."""

    def __init__(self, out=None, freeze_path=None):
        from prediction_yu import yu as YUM
        self.m, self.out, self.freeze_path = YUM, out, freeze_path or YUM.FREEZE

    def require_freeze(self):
        return self.m.require_freeze(self.freeze_path)

    def record(self, unit, fold, seed):
        if not self.m.cell_complete(unit, fold, seed, self.out):
            return None
        return self.m.record(unit, fold["fold"], seed, self.out)

    def probs(self, unit, fold, seed):
        """OPEN-TEST ONLY."""
        return self.m.sealed_probs(unit, fold, seed, self.out)


def check_yu(source, folds) -> tuple:
    """({cell: sealed sha}, {unit: {fold: [threshold per seed]}}, {unit: {fold: [validation micro-F1]}}, missing).
    Validation records only; no test file is read."""
    sha, thr, val, missing = {}, {u: {} for u in YU_UNITS}, {u: {} for u in YU_UNITS}, []
    for u in YU_UNITS:
        for f in folds:
            thr[u][f["fold"]], val[u][f["fold"]] = [], []
            for s in SEEDS:
                r = source.record(u, f, s)
                if r is None:
                    missing.append(f"{u}/{f['fold']}/s{s}")
                    continue
                sha[f"{u}/{f['fold']}/s{s}"] = r["sealed_test_sha256"]
                thr[u][f["fold"]].append(float(r["threshold"]))
                val[u][f["fold"]].append(float(r["validation"]["micro_f1"]))
    return sha, thr, val, missing


def check_sealed(source, folds) -> dict:
    """All 960 sealed encoder outputs exist, are unchanged and have one logit row per Kuwano point."""
    missing, rec = [], {}
    npts = {f["fold"]: len(fold_points(f)) for f in folds}
    for a in ARCHS:
        for f in folds:
            n = npts[f["fold"]]
            for s in SEEDS:
                r = source.sealed_record(a, f, s)
                if r is None or int(r["n_test_windows"]) != n:
                    missing.append(f"{a}/{f['fold']}/s{s}")
                else:
                    rec[f"{a}/{f['fold']}/s{s}"] = r["sha256"]
    if missing:
        raise SystemExit(f"refusing: {len(missing)} sealed encoder outputs missing or changed, e.g. {missing[:3]}")
    return rec


def select_thresholds(source, folds) -> tuple:
    """({arch: {fold: [threshold per seed]}}, the validation micro-F1 at the selected threshold, {fold: number of
    validation windows}) by protocol 1.0's rule on VALIDATION. Never reads a test window."""
    Mx = _mx()
    thr = {a: {} for a in ARCHS}
    val = {a: {} for a in ARCHS}
    nval = {}
    for a in ARCHS:
        for f in folds:
            thr[a][f["fold"]], val[a][f["fold"]] = [], []
            for s in SEEDS:
                lg, y = source.validation(a, f, s)
                p = Mx._sigmoid(np.asarray(lg, np.float64))
                t = Mx.select_threshold(p, y, GRID)
                thr[a][f["fold"]].append(float(t))
                val[a][f["fold"]].append(float(Mx.threshold_metrics(p, y, t)["micro_f1"]))
                if nval.setdefault(f["fold"], len(y)) != len(y):
                    raise RuntimeError(f"{a}/{f['fold']}/s{s}: validation size differs between cells")
    return thr, val, nval


def threshold_summary(thr) -> dict:
    lo, hi = min(GRID), max(GRID)
    out = {}
    for a, by in thr.items():
        xs = [t for v in by.values() for t in v]
        out[a] = {"counts": {str(g): int(sum(t == g for t in xs)) for g in GRID}, "cells": len(xs),
                  "at_grid_edge": int(sum(t in (lo, hi) for t in xs))}
    return out


# ------------------------------------------------------------------------------------------------- scoring
def kuwano_matrices(records, label_id) -> tuple:
    """0/1 decisions (thresholded in exact arithmetic when sealed) and a rank score from the sealed top-10
    (10 for the first, 1 for the tenth, 0 outside), both in the corpus label order."""
    n, nt = len(records), len(label_id)
    dec, score = np.zeros((n, nt)), np.zeros((n, nt))
    for i, r in enumerate(records):
        for t in r["predicted"]:
            dec[i, label_id[t]] = 1.0
        top = r["top10"]
        for k, t in enumerate(top):
            score[i, label_id[t]] = float(len(top) - k)
    return dec, score


def metrics_from(prob_or_dec, rank_score, y, threshold) -> dict:
    Mx = _mx()
    m = Mx.threshold_metrics(prob_or_dec, y, threshold)
    m.update(Mx.ranking_metrics(rank_score, y))
    return {k: float(m[k]) for k in METRICS}


def ceilings(fold, y, label_id) -> dict:
    """Shares of the fold's test label instances a model cannot reach: labels absent from the training runs
    (encoders, K-B) and labels no ATT&CK v11 group uses (K-A)."""
    train = set(fold["train_runs"])
    seen = {t for s in fold["_steps"] if s["run"] in train for t in s["techniques_parent"]}
    total = float(y.sum())
    unseen = [i for t, i in label_id.items() if t not in seen]
    unsup = [label_id[t] for t in S10.UNSUPPORTED_BY_ATTACK_V11]
    return {"unseen_label_rate": float(y[:, unseen].sum() / total) if total else 0.0,
            "unsupported_label_share": float(y[:, unsup].sum() / total) if total else 0.0,
            "label_instances": int(total)}


def test_targets(fold):
    """OPEN-TEST ONLY: EEMARL's test target matrix of the fold (the one Table 1T uses)."""
    D = _registry().data
    return np.asarray(D.windows(fold["_steps"], fold["test_runs"], D.W)[2], np.float64)


def score(folds, thresholds, kuwano, logits_of, targets_of, label_id, yu_probs_of=None, yu_thresholds=None) -> dict:
    """Per-fold metrics. Encoders: per seed at the validation-selected threshold and at EEMARL's 0.3; Kuwano: one
    deterministic row per condition; adapted Yu (if given): per seed at its validation-selected threshold."""
    enc = {a: {} for a in ARCHS}
    enc03 = {a: {} for a in ARCHS}
    kw = {c: {} for c in CONDITIONS}
    ceil, fam_of = {}, {}
    Mx = _mx()
    for f in folds:
        fid = f["fold"]
        y = targets_of(f)
        fam_of[fid] = FAMILY[f["family"]]
        ceil[fid] = ceilings(f, y, label_id)
        for c in CONDITIONS:
            dec, rs = kuwano_matrices(kuwano[(c, fid)], label_id)
            if dec.shape[0] != y.shape[0]:
                raise RuntimeError(f"{c}/{fid}: {dec.shape[0]} predictions for {y.shape[0]} targets")
            kw[c][fid] = metrics_from(dec, rs, y, 0.5)
        for a in ARCHS:
            enc[a][fid], enc03[a][fid] = [], []
            for i, s in enumerate(SEEDS):
                lg = np.asarray(logits_of(a, f, s), np.float64)
                if lg.shape != y.shape:
                    raise RuntimeError(f"{a}/{fid}/s{s}: logits {lg.shape} vs targets {y.shape}")
                p = Mx._sigmoid(lg)
                enc[a][fid].append(metrics_from(p, p, y, thresholds[a][fid][i]))
                enc03[a][fid].append(metrics_from(p, p, y, EEMARL_THRESHOLD))
    out = {"encoders": enc, "encoders_at_0.3": enc03, "kuwano": kw, "ceilings": ceil, "family_of": fam_of}
    if yu_probs_of is not None:
        from prediction_yu import yu as YUM
        out["yu"] = {u: {} for u in YU_UNITS}
        for f in folds:
            y = targets_of(f)
            for u in YU_UNITS:
                out["yu"][u][f["fold"]] = []
                for i, s in enumerate(SEEDS):
                    p = np.asarray(yu_probs_of(u, f, s), np.float64)
                    if p.shape != y.shape:
                        raise RuntimeError(f"Yu {u}/{f['fold']}/s{s}: probabilities {p.shape} vs targets {y.shape}")
                    out["yu"][u][f["fold"]].append(YUM.metrics(p, y, yu_thresholds[u][f["fold"]][i]))
    return out


# ------------------------------------------------------------------------------------------------- analysis
def _mean_over_seeds(per_seed, m):
    return round(float(np.mean([x[m] for x in per_seed])), 12)    # an exact tie stays a tie (no 1e-19 "wins")


def _values(sc, fam) -> dict:
    """{name: {metric: {fold: value}}}; encoders: mean over the seeds."""
    fids = [f for f, x in sc["family_of"].items() if x == fam]
    v = {}
    for a in ARCHS:
        v[a] = {m: {f: _mean_over_seeds(sc["encoders"][a][f], m) for f in fids} for m in METRICS}
        v[f"{a}@0.3"] = {m: {f: _mean_over_seeds(sc["encoders_at_0.3"][a][f], m) for f in fids} for m in METRICS}
    for c in CONDITIONS:
        v[c] = {m: {f: round(sc["kuwano"][c][f][m], 12) for f in fids} for m in METRICS}
    for u in (YU_UNITS if "yu" in sc else ()):
        v[f"yu_{u}"] = {m: {f: _mean_over_seeds(sc["yu"][u][f], m) for f in fids} for m in METRICS}
    return v


def _diff(a: dict, b: dict) -> dict:
    return {k: a[k] - b[k] for k in sorted(set(a) & set(b))}




DESCRIPTIVE = tuple([("allpos", PRIMARY_COMPARATOR, m) for m in METRICS if m != "micro_f1"]
                    + [("allpos@0.3", PRIMARY_COMPARATOR, "micro_f1"),
                       ("allpos", "repeat_previous@n/a", "micro_f1"), ("allpos", "label_prior@n/a", "micro_f1"),
                       ("allpos", "K-A-val@None", "micro_f1"), ("allpos", "K-A-pub@None", "micro_f1"),
                       ("allpos", "K-B-val@None", "micro_f1"),
                       ("gru_allpos", f"K-A-pub@{W}", "micro_f1"), ("gru_allpos", f"K-B-val@{W}", "micro_f1"),
                       ("lstm_allpos", f"K-A-pub@{W}", "micro_f1"), ("lstm_allpos", f"K-B-val@{W}", "micro_f1")])


def holm_family(v, pairs=HOLM, other="Kuwano") -> list:
    """Protocol 1.0 Section 7 on per-fold micro-F1: mean difference, 95 % bootstrap CI over folds, two-sided
    Wilcoxon, Holm within the family; 'outperforms' only if the CI excludes 0 and the Holm p < 0.05."""
    out = AN.family(v, [(a, b, "micro_f1") for a, b in pairs])
    for c in out:
        d = _diff(v[c["a"]]["micro_f1"], v[c["b"]]["micro_f1"])
        by = collections.defaultdict(list)
        for f, x in d.items():
            by[scenario_of(f)].append(x)
        c["n_folds"] = c.pop("n_runs")
        c["per_scenario"] = {s: {"mean_diff": float(np.mean(x)), "folds": len(x)} for s, x in sorted(by.items())}
        sign = np.sign(c["mean_diff"]) if c["mean_diff"] is not None else 0
        c["direction_holds_in_every_scenario"] = bool(sign != 0 and all(np.sign(x["mean_diff"]) == sign
                                                                         for x in c["per_scenario"].values()))
        c["outcome"] = ("no difference shown" if c["verdict"] != "difference shown"
                        else ("EEMARL encoder outperforms" if c["mean_diff"] > 0 else f"{other} outperforms"))
    return out


def analyse(sc, require_folds=N_VARIANT_FOLDS) -> dict:
    v = _values(sc, "variant")
    nf = len(v["allpos"]["micro_f1"])
    if require_folds and nf != require_folds:
        raise RuntimeError(f"{nf} variant folds, protocol 1.0 needs {require_folds}")
    desc = []
    for a, b, m in DESCRIPTIVE:                          # no p values
        d = _diff(v[a][m], v[b][m])
        lv = AN.level(d)
        x = np.array(list(d.values()))
        desc.append({"a": a, "b": b, "metric": m, "mean_diff": lv["mean"], "ci95": lv["ci95"], "n_folds": len(d),
                     "a_better": int((x > 0).sum()), "b_better": int((x < 0).sum()), "ties": int((x == 0).sum())})
    levels = {}
    for fam in ("variant", "scenario"):
        fids = [f for f, x in sc["family_of"].items() if x == fam]
        if not fids:
            continue
        vf = _values(sc, fam)
        levels[fam] = {name: {m: float(np.mean(list(by[m].values()))) for m in METRICS} for name, by in vf.items()}
        seeded = [(a, sc["encoders"][a]) for a in ARCHS] + [(f"yu_{u}", sc["yu"][u]) for u in YU_UNITS if "yu" in sc]
        for a, by in seeded:
            per_seed = [np.mean([by[f][i]["micro_f1"] for f in fids]) for i in range(len(SEEDS))]
            levels[fam][a]["micro_f1_seed_range"] = [float(min(per_seed)), float(max(per_seed))]
        inst = sum(sc["ceilings"][f]["label_instances"] for f in fids)
        levels[fam]["_ceilings"] = {k: float(sum(sc["ceilings"][f][k] * sc["ceilings"][f]["label_instances"]
                                                 for f in fids) / inst) if inst else 0.0
                                    for k in ("unseen_label_rate", "unsupported_label_share")}
    ka = sc["kuwano"][PRIMARY_COMPARATOR]
    variance = {}
    for f, fam in sc["family_of"].items():
        xs = np.array([r["micro_f1"] for r in sc["encoders"]["allpos"][f]])
        variance[f] = {"family": fam, "mean": float(xs.mean()), "sd": float(xs.std(ddof=1)) if len(xs) > 1 else 0.0,
                       "k_a_val": ka[f]["micro_f1"], "share_of_seeds_above_k_a_val": float(np.mean(xs > ka[f]["micro_f1"]))}
    scen = {}
    for f, fam in sc["family_of"].items():
        if fam != "scenario":
            continue
        row = {a: {"mean": float(np.mean([r["micro_f1"] for r in sc["encoders"][a][f]])),
                   "sd": float(np.std([r["micro_f1"] for r in sc["encoders"][a][f]], ddof=1))} for a in ARCHS}
        row.update({c: sc["kuwano"][c][f]["micro_f1"] for c in CONDITIONS})
        if "yu" in sc:
            row.update({f"yu_{u}": {"mean": float(np.mean([r["micro_f1"] for r in sc["yu"][u][f]])),
                                    "sd": float(np.std([r["micro_f1"] for r in sc["yu"][u][f]], ddof=1))}
                        for u in YU_UNITS})
        row["ceilings"] = sc["ceilings"][f]
        scen[f] = row
    res = {"holm_family": holm_family(v), "descriptive": desc, "levels": levels, "seed_variance": variance,
           "scenario_family": scen, "ceilings": sc["ceilings"]}
    if "yu" in sc:
        res["holm_family_yu"] = holm_family(v, HOLM_YU, "adapted Yu")
        for a, b, m in [("allpos", YU_PRIMARY, m) for m in METRICS if m != "micro_f1"] + \
                [(f"yu_{u}", PRIMARY_COMPARATOR, "micro_f1") for u in YU_UNITS]:
            d = _diff(v[a][m], v[b][m])
            lv, x = AN.level(d), np.array(list(d.values()))
            desc.append({"a": a, "b": b, "metric": m, "mean_diff": lv["mean"], "ci95": lv["ci95"], "n_folds": len(d),
                         "a_better": int((x > 0).sum()), "b_better": int((x < 0).sum()), "ties": int((x == 0).sum())})
    return res


# ------------------------------------------------------------------------------------------------- report
def _f(x, nd=3):
    return "–" if x is None else f"{x:.{nd}f}"


def _d(x, nd=3):
    return "–" if x is None else f"{x:+.{nd}f}"


def _p(x):
    return "–" if x is None else (f"{x:.4f}" if x >= 1e-4 else f"{x:.1e}")


def _name(x):
    if x.startswith("yu_"):
        return f"adapted Yu {x[3:]}-seq2seq"
    base, _, tag = x.partition("@")
    return ARCH_NAME[base] + (f" @{tag}" if tag else "") if base in ARCH_NAME else x


def _holm_rows(fam) -> list:
    L = ["| Contrast (A − B) | Mean diff | 95 % CI | Wilcoxon p | Holm p | Folds A>B / B>A / tie | S1 | S3 | S6 "
         "| Same sign in every scenario | Outcome |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for c in fam:
        ps = c["per_scenario"]
        L.append(f"| {_name(c['a'])} − {_name(c['b'])} | {_d(c['mean_diff'])} | [{_d(c['ci95'][0])}, "
                 f"{_d(c['ci95'][1])}] | {_p(c['p'])} | {_p(c['p_holm'])} | {c['a_better']} / {c['b_better']} / "
                 f"{c['ties']} | " + " | ".join(_d(ps.get(s, {}).get("mean_diff")) for s in ("1", "3", "6"))
                 + f" | {'yes' if c['direction_holds_in_every_scenario'] else 'no'} | {c['outcome']} |")
    return L


def render(res, banner) -> str:
    L = [f"# Idea 01 protocol {PROTOCOL_VERSION}: EEMARL encoders vs adapted Kuwano and adapted Yu ({banner})", "",
         "Unit: the fold. 29 variant-held-out folds (18 are S1 variants, not independent; per-scenario means are "
         "shown). Encoders: per-fold micro-F1 = mean over seeds 0-9, each at its validation-selected threshold "
         "(0.1-0.5, ties to the smallest). Kuwano: the sealed 2026-11-03 predictions, deterministic. Statistics: 95 % "
         "bootstrap CI over folds (10,000 resamples, seed 20261103), two-sided Wilcoxon, Holm over five.", "",
         "## Holm family: micro-F1, variant held out", ""] + _holm_rows(res["holm_family"])
    if "holm_family_yu" in res:
        L += ["", "## Family Y: EEMARL encoders minus adapted Yu LSTM-seq2seq (micro-F1, variant held out; Holm over "
              "three; Yu per fold = mean over its seeds 0-9)", ""] + _holm_rows(res["holm_family_yu"])
    L += ["", "## Descriptive contrasts (no test)", "",
          "| A − B | Metric | Mean diff | 95 % CI | Folds A>B / B>A / tie |", "|---|---|---|---|---|"]
    for c in res["descriptive"]:
        L.append(f"| {_name(c['a'])} − {_name(c['b'])} | {c['metric']} | {_d(c['mean_diff'])} | "
                 f"[{_d(c['ci95'][0])}, {_d(c['ci95'][1])}] | {c['a_better']} / {c['b_better']} / {c['ties']} |")
    for fam, by in res["levels"].items():
        ce = by["_ceilings"]
        L += ["", f"## Levels, {fam} folds (mean over folds)", "",
              f"Ceilings (share of test label instances out of reach): unseen in training {_f(ce['unseen_label_rate'])} "
              f"(encoders, K-B); used by no ATT&CK v11 group {_f(ce['unsupported_label_share'])} (K-A).", "",
              "| Model | Micro-F1 | Exact-set | Macro-F1 | P@1 | R@3 | R@5 |", "|---|---|---|---|---|---|---|"]
        for name, m in by.items():
            if name.startswith("_"):
                continue
            rng = f" [{_f(m['micro_f1_seed_range'][0])}, {_f(m['micro_f1_seed_range'][1])}]" \
                if "micro_f1_seed_range" in m else ""
            L.append(f"| {_name(name)} | {_f(m['micro_f1'])}{rng} | {_f(m['exact_set_accuracy'])} | "
                     f"{_f(m['macro_f1'])} | {_f(m['precision_at_1'])} | {_f(m['recall_at_3'])} | "
                     f"{_f(m['recall_at_5'])} |")
    L += ["", "## Transformer seed variance per fold (micro-F1)", "",
          "| Fold | Family | Mean | SD | K-A-val | Seeds above K-A-val |", "|---|---|---|---|---|---|"]
    for f, x in res["seed_variance"].items():
        L.append(f"| {f} | {x['family']} | {_f(x['mean'])} | {_f(x['sd'])} | {_f(x['k_a_val'])} | "
                 f"{x['share_of_seeds_above_k_a_val']:.0%} |")
    if res["scenario_family"]:
        seeded = list(ARCHS) + [f"yu_{u}" for u in YU_UNITS if f"yu_{u}" in next(iter(res["scenario_family"].values()))]
        L += ["", "## Scenario-held-out folds (descriptive only, n = 3)", "",
              "| Fold | " + " | ".join(_name(a) for a in seeded) + " | " + " | ".join(CONDITIONS)
              + " | Unseen-label rate | Unsupported share |", "|---" * (3 + len(seeded) + len(CONDITIONS)) + "|"]
        for f, r in res["scenario_family"].items():
            L.append(f"| {f} | " + " | ".join(f"{_f(r[a]['mean'])} ± {_f(r[a]['sd'])}" for a in seeded) + " | "
                     + " | ".join(_f(r[c]) for c in CONDITIONS)
                     + f" | {_f(r['ceilings']['unseen_label_rate'])} | {_f(r['ceilings']['unsupported_label_share'])} |")
    L += ["", "## Thresholds selected on validation", "", "| Encoder | " + " | ".join(str(g) for g in GRID)
          + " | At a grid edge |", "|---" * (len(GRID) + 2) + "|"]
    for a, t in res["thresholds"].items():
        L.append(f"| {_name(a)} | " + " | ".join(str(t["counts"][str(g)]) for g in GRID)
                 + f" | {t['at_grid_edge']} of {t['cells']} |")
    return "\n".join(L) + "\n"


# ------------------------------------------------------------------------------------------------- dry run
def dry_run(eemarl_out=EEMARL_OUT, out=None, source=None, folds=None, yu_source=None) -> dict:
    """VALIDATION ONLY: pinned inputs, point alignment, the sealed encoder files (existence and hashes, never
    read), thresholds, and a validation-side pipeline check. No test target and no test logit is read."""
    check_pinned()
    folds = folds or cells.folds()
    source = source or EncoderSource(eemarl_out)
    align = check_alignment(folds, kuwano_points())
    sealed = check_sealed(source, folds)
    thr, val, nval = select_thresholds(source, folds)
    kv = json.loads(KUWANO_VALIDATION.read_text(encoding="utf-8"))["conditions"]
    bad = [f["fold"] for f in folds if kv[PRIMARY_COMPARATOR][f["fold"]]["validation_points"] != nval[f["fold"]]]
    if bad:
        raise SystemExit(f"refusing: validation windows differ from Kuwano's validation points in {bad}")
    fam_of = {f["fold"]: FAMILY[f["family"]] for f in folds}
    vv = {a: {"micro_f1": {f: float(np.mean(x)) for f, x in val[a].items() if fam_of[f] == "variant"}}
          for a in ARCHS}
    vv.update({c: {"micro_f1": {f: float(kv[c][f]["validation_micro_f1"]) for f in vv["allpos"]["micro_f1"]}}
               for c in {b for _, b in HOLM}})
    _, _, yu_val, yu_missing = check_yu(yu_source or YuSource(), folds)
    if not yu_missing:
        vv.update({f"yu_{u}": {"micro_f1": {f: float(np.mean(x)) for f, x in yu_val[u].items() if fam_of[f] == "variant"}}
                   for u in YU_UNITS})
    res = {"split": "validation", "alignment": align, "sealed_encoder_outputs_checked": len(sealed),
           "yu_cells_complete": len(YU_UNITS) * len(folds) * len(SEEDS) - len(yu_missing),
           "holm_pipeline_check_yu": holm_family(vv, HOLM_YU, "adapted Yu")
           if not yu_missing and len(vv["allpos"]["micro_f1"]) > 1 else [],
           "thresholds": threshold_summary(thr),
           "validation_micro_f1": {name: float(np.mean(list(x["micro_f1"].values()))) for name, x in vv.items()},
           "holm_pipeline_check": holm_family(vv) if len(vv["allpos"]["micro_f1"]) > 1 else []}
    root = (out or core.RESULTS) / "KUWANO_val"
    paths.write_json(root / "RESULTS.json", res)
    L = [f"# Idea 01 protocol {PROTOCOL_VERSION}: DRY RUN on VALIDATION (pipeline check, not a result)", "",
         "Thresholds are selected on these same validation windows (in-sample for both sides). No test target or "
         "test logit was read.", "",
         f"- Alignment: {align['conditions']} Kuwano conditions x {align['folds']} folds match EEMARL's test windows "
         f"(points per condition: {align['points_per_condition']}).",
         f"- Sealed encoder outputs present and unchanged: {len(sealed)}.",
         f"- Adapted Yu cells complete: {res['yu_cells_complete']} of {len(YU_UNITS) * len(folds) * len(SEEDS)}.", "",
         "| Model | Validation micro-F1 (variant folds, mean) |", "|---|---|"]
    L += [f"| {_name(k)} | {_f(x)} |" for k, x in res["validation_micro_f1"].items()]
    L += ["", "| Pipeline contrast | Mean diff | 95 % CI | Holm p |", "|---|---|---|---|"]
    L += [f"| {_name(c['a'])} − {_name(c['b'])} | {_d(c['mean_diff'])} | [{_d(c['ci95'][0])}, {_d(c['ci95'][1])}] | "
          f"{_p(c['p_holm'])} |" for c in res["holm_pipeline_check"] + res["holm_pipeline_check_yu"]]
    L += ["", "| Encoder | " + " | ".join(str(g) for g in GRID) + " | At a grid edge |", "|---" * (len(GRID) + 2) + "|"]
    L += [f"| {_name(a)} | " + " | ".join(str(t["counts"][str(g)]) for g in GRID) + f" | {t['at_grid_edge']} of "
          f"{t['cells']} |" for a, t in res["thresholds"].items()]
    paths.write_bytes(root / "REPORT.md", ("\n".join(L) + "\n").encode("utf-8"))
    return res


# ------------------------------------------------------------------------------------------------- freeze
def freeze(approved_on: str, path=FREEZE) -> dict:
    """The user's decision. Records the protocol, this code and its tests; refuses to overwrite."""
    path = Path(path)
    if path.exists():
        raise SystemExit(f"{path.name} exists: protocol {PROTOCOL_VERSION} is frozen; a change needs a new version")
    check_pinned()
    rec = {"protocol": PROTOCOL_VERSION, "approved_on": approved_on, "frozen_at": time.strftime("%Y-%m-%d %H:%M:%S"),
           "files": {rel: paths.sha_lf(COMP / rel) for rel in FROZEN_FILES}, "pinned": dict(PINNED)}
    paths.write_json(path, rec)
    return rec


def require_freeze(path=FREEZE) -> dict:
    path = Path(path)
    if not path.exists():
        raise SystemExit(f"refusing: protocol {PROTOCOL_VERSION} is not frozen (the user's decision: "
                         "`run_comparison.py kuwano-freeze --approved-on YYYY-MM-DD`)")
    rec = paths.read_json(path)
    changed = [rel for rel, h in rec["files"].items() if paths.sha_lf(COMP / rel) != h]
    if changed:
        raise SystemExit(f"refusing: frozen files changed since the freeze: {changed}")
    check_pinned()
    return rec


# ------------------------------------------------------------------------------------------------- opening
def open_test(eemarl_out=EEMARL_OUT, out=None, source=None, folds=None, freeze_path=FREEZE,
              kuwano_loader=kuwano_predictions, targets_of=test_targets, yu_source=None) -> Path:
    """Score the sealed test ONCE, after EEMARL's own opening. Every attempt is logged before any work; a retry
    after a crash may only rebuild the report from identical inputs."""
    root = (out or core.RESULTS) / "KUWANO"
    marker = root / "OPENED.json"
    if marker.exists():
        raise SystemExit("the Kuwano comparison was already opened; it is never scored again")
    require_freeze(freeze_path)
    opened = Path(eemarl_out) / "OPENED" / "OPENED.json"
    if not opened.exists():
        raise SystemExit("refusing: EEMARL's own test is not opened yet (run `run_eemarl.py open-test` first, "
                         "once, deliberately)")
    folds = folds or cells.folds()
    source = source or EncoderSource(eemarl_out)
    align = check_alignment(folds, kuwano_points())
    sealed = check_sealed(source, folds)
    thr, _, _ = select_thresholds(source, folds)         # validation only, before any test file is read
    yu_source = yu_source or YuSource()
    yu_freeze = yu_source.require_freeze()
    yu_sha, yu_thr, _, yu_missing = check_yu(yu_source, folds)
    if yu_missing:
        raise SystemExit(f"refusing: {len(yu_missing)} adapted Yu cells missing or changed, e.g. {yu_missing[:3]}")

    def inputs():
        return {"freeze_sha256": paths.sha_file(freeze_path), "protocol_sha256": paths.sha_lf(PROTOCOL),
                "code_sha256": paths.sha_lf(Path(__file__)), "pinned": check_pinned(),
                "eemarl_opened_sha256": paths.sha_file(opened), "sealed_encoder_outputs": sealed, "thresholds": thr,
                "yu_freeze": yu_freeze, "yu_sealed_outputs": yu_sha, "yu_thresholds": yu_thr}

    sha = paths.fingerprint(inputs())
    first = root / "OPENING_INPUTS.json"
    if first.exists():
        if paths.read_json(first)["sha256"] != sha:
            raise SystemExit("retry refused: inputs differ from those recorded at the first opening attempt")
    else:
        paths.write_json(first, {"first_attempt": time.strftime("%Y-%m-%d %H:%M:%S"), "sha256": sha,
                                 "inputs": inputs()})
    root.mkdir(parents=True, exist_ok=True)
    with open(root / "OPENING_ATTEMPTS.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"started": time.strftime("%Y-%m-%d %H:%M:%S"), "inputs_sha256": sha}) + "\n")
    sc = score(folds, thr, kuwano_loader(), source.test_logits, targets_of, labels(), yu_source.probs, yu_thr)
    res = analyse(sc)
    res.update({"split": "test", "alignment": align, "thresholds": threshold_summary(thr), "inputs_sha256": sha,
                "per_fold": sc})
    tmp, final = root / "OPENED.tmp", root / "OPENED"
    if tmp.exists():
        shutil.rmtree(tmp)
    paths.write_json(tmp / "RESULTS.json", res)
    paths.write_bytes(tmp / "REPORT.md", render(res, "TEST, opened once").encode("utf-8"))
    if paths.fingerprint(inputs()) != sha:
        raise RuntimeError("inputs changed while the report was being built; nothing published")
    if final.exists():
        shutil.rmtree(final)
    tmp.replace(final)
    paths.write_json(marker, {"opened": time.strftime("%Y-%m-%d %H:%M:%S"), "inputs_sha256": sha,
                              "results_sha256": paths.sha_file(final / "RESULTS.json"),
                              "report_sha256": paths.sha_file(final / "REPORT.md")})
    return final / "REPORT.md"
