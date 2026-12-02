# -*- coding: utf-8 -*-
"""Compare the final CAM-LDS and CasinoLimit encoders with Kuwano predictors.

CAM-LDS uses the Kuwano predictions already sealed by Idea-01. CasinoLimit applies the same
implementation to its frozen folds. No neural encoder is trained or modified here.
"""
from __future__ import annotations

import collections
import csv
import hashlib
import json
import os
import platform
import subprocess
import sys
from fractions import Fraction

import numpy as np
from scipy import __version__ as scipy_version
from scipy import stats as sps

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
RESULTS = os.path.join(HERE, "results")

sys.path[:0] = [os.path.join(REPO, "kuwano_repro"), os.path.join(REPO, "camlds_real"),
                os.path.join(REPO, "casinolimit_encoder"), os.path.join(REPO, "Temarl_Test_v1_L1")]
import kuwano as KW  # noqa: E402
import split_spec as CAM_SPLIT  # noqa: E402
import cl_split as CL_SPLIT  # noqa: E402
import metrics_cmd as MX  # noqa: E402

WINDOW = 16
K = 60
GRID = tuple(Fraction(x) for x in ("0.05", "0.10", "0.17", "0.25", "0.35", "0.50", "0.75", "1.00", "1.50"))
PUBLISHED_THRESHOLD = Fraction(17, 100)
BOOTSTRAP_RESAMPLES = 10_000
BOOTSTRAP_SEED = 20261103
ALPHA = 0.05

INPUTS = {
    "camlds_real/out/steps.jsonl": "2d0886115d8082ef9dba5d2d001cd65f241ef5a84e4c0bf16d173e71fa0bff42",
    "camlds_encoder/out_test/STAGE1_RESULTS.json": "050b80c2521055c46ebc28810a53539a9d5082781668747c6748d64dd59b2386",
    "idea01_kuwano/sealed/predictions.jsonl": "65f309988b61de24e1e3fe74f92079fe4edbbbe7fc2c7bd596b0b64ebfca1ccb",
    "idea01_kuwano/out/validation.json": "585ae1e84e694e3134cf1815a97c992fd4e1198131d46d91c1ec8a3977551b49",
    "casinolimit_real/out/steps.jsonl": "399ef563db0223a5fe85d8668ed6fce925fbd43240f79ef7c9b0bc9cbe823c2d",
    "casinolimit_encoder/out_test/CL_RESULTS.json": "0147505350834fcf3d0e75ecbca0f74948a25960e49e96a6109075d34cebbc8b",
    "kuwano_repro/data/derived/matrix_v11.0.csv": "9e81ad014faa190c3737647e669da047cb2b692214958127e2e54b86580edec0",
    "kuwano_repro/data/derived/groups_v11.0.csv": "211f31dae8f15bfed27acfbd72a0a08461d56f40fd3c7bfa4cb3c13e2abe0371",
    "kuwano_repro/data/derived/techniques_v11.0.csv": "f12314c0a969a5b5450fe0e95dd3e43e9109c6948d1c1d374d02e789d961a983",
}

ARM_NAMES = {"allpos": "Transformer", "gru_allpos": "GRU", "lstm_allpos": "LSTM"}
KUWANO_NAMES = {"K-A-val@W16": "Kuwano-ATT&CK (validation threshold)",
                "K-A-pub@W16": "Kuwano-ATT&CK (published 0.17)",
                "K-B-val@W16": "Kuwano-Dataset (validation threshold)"}


def read_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def read_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh]


def sha_lf(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read().replace(b"\r\n", b"\n")).hexdigest()


def check_inputs():
    bad = []
    for rel, expected in INPUTS.items():
        path = os.path.join(REPO, *rel.split("/"))
        got = sha_lf(path) if os.path.exists(path) else "MISSING"
        if got != expected:
            bad.append((rel, got, expected))
    if bad:
        lines = ["Pinned input check failed:"] + [f"  {p}: {g} (expected {e})" for p, g, e in bad]
        raise RuntimeError("\n".join(lines))


def load_labels(rel):
    return tuple(read_json(os.path.join(REPO, *rel.split("/")))["parent_techniques"])


def by_run(steps, order_key):
    out = collections.defaultdict(list)
    for step in steps:
        out[step["run"]].append(step)
    for seq in out.values():
        seq.sort(key=lambda s: s[order_key])
    return dict(out)


def points(seqs, run_names, window=WINDOW):
    out = []
    for run in sorted(run_names):
        seq = seqs[run]
        for pos in range(1, len(seq)):
            history = seq[max(0, pos - window):pos]
            out.append({
                "run": run,
                "pos": pos,
                "exec_index": seq[pos].get("exec_index"),
                "observed": frozenset(t for step in history for t in step["techniques_parent"]),
                "target": frozenset(seq[pos]["techniques_parent"]),
            })
    return out


def fitted_data(labels, steps, run_names):
    profiles = collections.defaultdict(set)
    wanted = set(run_names)
    for step in steps:
        if step["run"] in wanted:
            profiles[step["run"]].update(step["techniques_parent"])
    groups = {run: frozenset(ts) for run, ts in sorted(profiles.items())}
    return KW.Data(tuple(labels), {}, groups, {"name": {run: i for i, run in enumerate(groups)}})


def fast_scores(observed, data, labels, k=K):
    """Exact recommend_limit scores, calculated only for the dataset's target labels."""
    obs = frozenset(observed)
    sim = {g: KW.sdc(obs, profile) for g, profile in data.groups.items()}
    order = data.rank["name"]
    top = sorted(sim, key=lambda g: (-sim[g], order[g]))[:k]
    label_set = set(labels)
    n_identical = collections.Counter()
    support = collections.defaultdict(Fraction)
    for group in top:
        similarity = sim[group]
        if similarity == 0:
            continue
        for technique in data.groups[group] & label_set:
            if similarity == 1:
                n_identical[technique] += 1
            else:
                support[technique] += 1 / (1 - similarity)
    return {t: (n_identical[t], support[t] / k) for t in labels}


def decide(scores, threshold):
    return frozenset(t for t, (n, rate) in scores.items() if n > 0 or rate >= threshold)


def micro_f1(predictions, targets):
    tp = sum(len(p & t) for p, t in zip(predictions, targets))
    fp = sum(len(p - t) for p, t in zip(predictions, targets))
    fn = sum(len(t - p) for p, t in zip(predictions, targets))
    return MX._prf(float(tp), float(fp), float(fn))[2]


def select_threshold(score_rows, targets):
    best_t, best = None, -1.0
    curve = []
    for threshold in GRID:
        value = micro_f1([decide(s, threshold) for s in score_rows], targets)
        curve.append([str(threshold), value])
        if value > best + 1e-12:
            best_t, best = threshold, value
    return best_t, curve


def metric_block(point_rows, predictions, labels):
    label_id = {t: i for i, t in enumerate(labels)}
    y = np.zeros((len(point_rows), len(labels)), dtype=np.float64)
    pred = np.zeros_like(y)
    for i, (point, predicted) in enumerate(zip(point_rows, predictions)):
        for t in point["target"]:
            if t in label_id:
                y[i, label_id[t]] = 1
        for t in predicted:
            if t in label_id:
                pred[i, label_id[t]] = 1
    metrics = MX.threshold_metrics(pred, y, 0.5)
    per_owner = {}
    owners = np.array([p["run"] for p in point_rows], dtype=object)
    for owner in sorted(set(owners)):
        ix = owners == owner
        per_owner[owner] = MX.threshold_metrics(pred[ix], y[ix], 0.5)["micro_f1"]
    return {
        "n_points": len(point_rows),
        "micro_f1": metrics["micro_f1"],
        "macro_f1": metrics["macro_f1"],
        "exact_set_accuracy": metrics["exact_set_accuracy"],
        "mean_predicted_labels": metrics["mean_predicted_labels"],
        "per_owner_micro_f1": per_owner,
    }


def bootstrap_ci(values):
    values = np.asarray(values, dtype=np.float64)
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    means = values[rng.integers(0, len(values), (BOOTSTRAP_RESAMPLES, len(values)))].mean(axis=1)
    return [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]


def wilcoxon(values):
    values = np.asarray(values, dtype=np.float64)
    if np.count_nonzero(values) < 2:
        return None
    return float(sps.wilcoxon(values, zero_method="wilcox", correction=False,
                              alternative="two-sided", method="auto").pvalue)


def holm_adjust(contrasts):
    valid = [(i, c["p_raw"]) for i, c in enumerate(contrasts) if c["p_raw"] is not None]
    order = sorted(valid, key=lambda x: x[1])
    running = 0.0
    for rank, (idx, p) in enumerate(order):
        running = max(running, min(1.0, (len(order) - rank) * p))
        contrasts[idx]["p_holm"] = running
    for c in contrasts:
        c.setdefault("p_holm", None)
        significant = (c["ci"][0] > 0 or c["ci"][1] < 0) and c["p_holm"] is not None and c["p_holm"] < ALPHA
        c["verdict"] = (f"{c['a']} higher" if c["mean_difference"] > 0 else f"{c['b']} higher") if significant else "no difference shown"
    return contrasts


def make_contrast(a_name, b_name, a_values, b_values):
    units = sorted(set(a_values) & set(b_values))
    differences = [a_values[u] - b_values[u] for u in units]
    return {
        "a": a_name, "b": b_name, "n_units": len(units),
        "mean_difference": float(np.mean(differences)), "ci": bootstrap_ci(differences),
        "p_raw": wilcoxon(differences), "a_higher_units": sum(d > 0 for d in differences),
    }


def cam_truth():
    steps = CAM_SPLIT.load(REPO)
    seqs = by_run(steps, "start")
    folds = [("variant", f) for f in CAM_SPLIT.folds(steps, CAM_SPLIT.FAMILY_PRIMARY)
             if f["fold"] not in ("2_cron", "2_rootkit")]
    folds += [("scenario", f) for f in CAM_SPLIT.folds(steps, CAM_SPLIT.FAMILY_SECONDARY)]
    truth = {}
    fold_points = {}
    for family, fold in folds:
        run_names = sorted({s["run"] for s in fold["test"]})
        rows = points(seqs, run_names)
        fold_points[(family, fold["fold"])] = rows
        for point in rows:
            truth[(family, fold["fold"], point["run"], point["exec_index"], point["pos"])] = point
    return truth, fold_points


def camlds_results():
    labels = load_labels("camlds_real/out/vocab.json")
    truth, fold_points = cam_truth()
    sealed = read_jsonl(os.path.join(REPO, "idea01_kuwano", "sealed", "predictions.jsonl"))
    wanted = tuple(KUWANO_NAMES)
    predictions = collections.defaultdict(dict)
    for row in sealed:
        if row["condition"] not in wanted:
            continue
        key = (row["family"], row["fold"], row["run"], row["exec_index"], row["pos"])
        if key not in truth:
            raise RuntimeError(f"CAM-LDS sealed prediction has no matching target: {key}")
        predictions[row["condition"]][key] = frozenset(row["predicted"])

    per_condition = {}
    for condition in wanted:
        per_fold = {}
        for (family, fold), rows in fold_points.items():
            keys = [(family, fold, p["run"], p["exec_index"], p["pos"]) for p in rows]
            missing = [k for k in keys if k not in predictions[condition]]
            if missing:
                raise RuntimeError(f"{condition} is missing {len(missing)} CAM-LDS predictions in {fold}")
            per_fold[fold] = {"family": family, **metric_block(rows, [predictions[condition][k] for k in keys], labels)}
        primary = {f: r for f, r in per_fold.items() if r["family"] == "variant"}
        aggregate = {metric: float(np.mean([r[metric] for r in primary.values()]))
                     for metric in ("micro_f1", "macro_f1", "exact_set_accuracy", "mean_predicted_labels")}
        per_condition[condition] = {"aggregate_29_variant_folds": aggregate, "per_fold": per_fold}

    encoder_file = read_json(os.path.join(REPO, "camlds_encoder", "out_test", "STAGE1_RESULTS.json"))
    enc_table = {}
    for arm, name in ARM_NAMES.items():
        row = encoder_file["summary"]["encoders"]["main"][arm]
        enc_table[name] = {"micro_f1": row["micro_f1|all"], "macro_f1": row["macro_f1|all"],
                           "exact_set_accuracy": row["exact_set_accuracy|all"]}
    for condition, name in KUWANO_NAMES.items():
        enc_table[name] = per_condition[condition]["aggregate_29_variant_folds"]

    encoder_units = {}
    for arm, name in ARM_NAMES.items():
        encoder_units[name] = {}
        for fold, row in encoder_file["results"]["main"].items():
            if row["family"] != CAM_SPLIT.FAMILY_PRIMARY or fold in ("2_cron", "2_rootkit"):
                continue
            encoder_units[name][fold] = float(np.mean([seed["all"]["micro_f1"] for seed in row["arms"][arm]]))
    kuwano_units = {KUWANO_NAMES[c]: {f: row["micro_f1"] for f, row in d["per_fold"].items() if row["family"] == "variant"}
                    for c, d in per_condition.items()}
    comparisons = [
        ("Transformer", "Kuwano-ATT&CK (validation threshold)"),
        ("Transformer", "Kuwano-ATT&CK (published 0.17)"),
        ("Transformer", "Kuwano-Dataset (validation threshold)"),
        ("GRU", "Kuwano-ATT&CK (validation threshold)"),
        ("LSTM", "Kuwano-ATT&CK (validation threshold)"),
    ]
    contrasts = holm_adjust([make_contrast(a, b, encoder_units[a], kuwano_units[b]) for a, b in comparisons])
    scenarios = {name: {f: row["micro_f1"] for f, row in per_condition[c]["per_fold"].items() if row["family"] == "scenario"}
                 for c, name in KUWANO_NAMES.items()}
    return {"labels": len(labels), "table": enc_table, "contrasts": contrasts,
            "kuwano": per_condition, "unseen_scenarios_descriptive": scenarios}


def casino_folds(steps):
    return CL_SPLIT.folds(steps)


def casino_kuwano():
    steps = read_jsonl(os.path.join(REPO, "casinolimit_real", "out", "steps.jsonl"))
    labels = load_labels("casinolimit_real/out/vocab.json")
    seqs = by_run(steps, "exec_index")
    attack_data = KW.load(os.path.join(REPO, "kuwano_repro", "data", "derived"), "11.0")
    conditions = ("K-A-val@W16", "K-A-pub@W16", "K-B-val@W16")
    collected = {c: {"points": [], "predictions": [], "per_fold": {}, "thresholds": {}} for c in conditions}

    for fold in casino_folds(steps):
        validation = points(seqs, fold["val_runs"])
        test = points(seqs, fold["test_runs"])
        fitted = fitted_data(labels, steps, fold["train_runs"])
        datasets = {"K-A-val@W16": attack_data, "K-A-pub@W16": attack_data, "K-B-val@W16": fitted}
        for condition in conditions:
            cache = {}

            def score(point):
                if point["observed"] not in cache:
                    cache[point["observed"]] = fast_scores(point["observed"], datasets[condition], labels)
                return cache[point["observed"]]

            val_scores = [score(p) for p in validation]
            if condition == "K-A-pub@W16":
                threshold, curve = PUBLISHED_THRESHOLD, [[str(PUBLISHED_THRESHOLD), micro_f1(
                    [decide(s, PUBLISHED_THRESHOLD) for s in val_scores], [p["target"] for p in validation])]]
            else:
                threshold, curve = select_threshold(val_scores, [p["target"] for p in validation])
            test_predictions = [decide(score(p), threshold) for p in test]
            block = metric_block(test, test_predictions, labels)
            collected[condition]["per_fold"][fold["fold"]] = block
            collected[condition]["thresholds"][fold["fold"]] = {"threshold": str(threshold), "validation_curve": curve}
            collected[condition]["points"].extend(test)
            collected[condition]["predictions"].extend(test_predictions)

    for condition in conditions:
        block = metric_block(collected[condition].pop("points"), collected[condition].pop("predictions"), labels)
        collected[condition]["aggregate"] = block

    encoder_file = read_json(os.path.join(REPO, "casinolimit_encoder", "out_test", "CL_RESULTS.json"))
    primary = encoder_file["conditions"]["main"]["subsets"]["all"]
    table = {}
    for arm, name in ARM_NAMES.items():
        row = primary["models"][arm]
        table[name] = {"micro_f1": row["pooled_micro_f1"], "unit_mean_micro_f1": row["attacker_mean_micro_f1"],
                       "macro_f1": row["macro_f1"], "exact_set_accuracy": row["exact_set_accuracy"]}
    for condition, name in KUWANO_NAMES.items():
        row = collected[condition]["aggregate"]
        table[name] = {"micro_f1": row["micro_f1"],
                       "unit_mean_micro_f1": float(np.mean(list(row["per_owner_micro_f1"].values()))),
                       "macro_f1": row["macro_f1"], "exact_set_accuracy": row["exact_set_accuracy"]}

    encoder_units = {name: primary["per_attacker"][arm] for arm, name in ARM_NAMES.items()}
    kuwano_units = {KUWANO_NAMES[c]: d["aggregate"]["per_owner_micro_f1"] for c, d in collected.items()}
    comparisons = [(a, b) for a in ARM_NAMES.values() for b in
                   ("Kuwano-ATT&CK (validation threshold)", "Kuwano-Dataset (validation threshold)")]
    contrasts = holm_adjust([make_contrast(a, b, encoder_units[a], kuwano_units[b]) for a, b in comparisons])

    attack_labels = set(attack_data.techniques)
    missing = sorted(set(labels) - attack_labels)
    missing_instances = collections.Counter(t for s in steps for t in s["techniques_parent"] if t in missing)
    return {"labels": len(labels), "table": table, "contrasts_exploratory": contrasts,
            "kuwano": collected, "attack_v11_missing_labels": missing,
            "attack_v11_missing_instances": dict(missing_instances)}


def fmt(x):
    return f"{x:.3f}"


def p_fmt(x):
    return "-" if x is None else ("<0.0001" if x < 0.0001 else f"{x:.4f}")


def table_md(rows, unit_name):
    out = [f"| Model | Micro-F1 | {unit_name} micro-F1 | Macro-F1 | Exact set |",
           "|---|---:|---:|---:|---:|"]
    for name, row in rows.items():
        unit = row.get("unit_mean_micro_f1", row["micro_f1"])
        out.append(f"| {name} | {fmt(row['micro_f1'])} | {fmt(unit)} | {fmt(row['macro_f1'])} | {fmt(row['exact_set_accuracy'])} |")
    return "\n".join(out)


def cam_table_md(rows):
    out = ["| Model | Fold-mean micro-F1 | Fold-mean macro-F1 | Fold-mean exact set |",
           "|---|---:|---:|---:|"]
    for name, row in rows.items():
        out.append(f"| {name} | {fmt(row['micro_f1'])} | {fmt(row['macro_f1'])} | {fmt(row['exact_set_accuracy'])} |")
    return "\n".join(out)


def contrast_md(rows):
    out = ["| Comparison | Difference [95% CI] | Holm p | Units | Verdict |",
           "|---|---:|---:|---:|---|"]
    for r in rows:
        lo, hi = r["ci"]
        out.append(f"| {r['a']} − {r['b']} | {r['mean_difference']:+.3f} [{lo:+.3f}, {hi:+.3f}] | {p_fmt(r['p_holm'])} | {r['n_units']} | {r['verdict']} |")
    return "\n".join(out)


def write_outputs(cam, casino):
    os.makedirs(RESULTS, exist_ok=True)
    result = {"camlds": cam, "casinolimit": casino}
    with open(os.path.join(RESULTS, "results.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(result, fh, indent=2, sort_keys=True)

    cam_table = {**{k: v for k, v in cam["table"].items() if k in ARM_NAMES.values()},
                 **{k: v for k, v in cam["table"].items() if k not in ARM_NAMES.values()}}
    # CAM-LDS reports the mean over its 29 primary folds; it is therefore also the unit mean.
    for row in cam_table.values():
        row["unit_mean_micro_f1"] = row["micro_f1"]

    lines = [
        "# Kuwano compared with the final prediction encoders",
        "",
        "## What was compared",
        "",
        "The neural encoders are the already opened final runs; they were not retrained. "
        "Kuwano-ATT&CK uses the paper's ATT&CK group database. Kuwano-Dataset uses only each fold's training attacks as its reference profiles. Both select their threshold on validation.",
        "",
        "## CAM-LDS — primary 29 known-campaign variant folds",
        "",
        cam_table_md(cam_table),
        "",
        "Scores are means over the same 29 variant-held-out folds. These folds test new variants of known campaigns; they do not establish unseen-campaign generalisation.",
        "",
        "### CAM-LDS pre-declared contrasts",
        "",
        contrast_md(cam["contrasts"]),
        "",
        "### CAM-LDS unseen campaigns — descriptive only",
        "",
        "| Model | S2 | S3 | S6 |",
        "|---|---:|---:|---:|",
    ]
    enc_json = read_json(os.path.join(REPO, "camlds_encoder", "out_test", "STAGE1_RESULTS.json"))
    for arm, name in ARM_NAMES.items():
        values = {}
        for fold in ("S2", "S3", "S6"):
            cells = enc_json["results"]["main"][fold]["arms"][arm]
            values[fold] = float(np.mean([cell["all"]["micro_f1"] for cell in cells]))
        lines.append(f"| {name} | {fmt(values['S2'])} | {fmt(values['S3'])} | {fmt(values['S6'])} |")
    for name, values in cam["unseen_scenarios_descriptive"].items():
        lines.append(f"| {name} | {fmt(values.get('S2', 0.0))} | {fmt(values.get('S3', 0.0))} | {fmt(values.get('S6', 0.0))} |")
    lines += [
        "",
        "The unseen-scenario table has only three folds and is descriptive. A zero or low score can also reflect labels absent from that fold's training/reference data.",
        "",
        "## CasinoLimit — held-out human attackers",
        "",
        table_md(casino["table"], "Per-attacker mean"),
        "",
        "CasinoLimit contains 114 attackers; 113 have at least one next-command prediction point and therefore enter the per-attacker metric.",
        "",
        "### CasinoLimit validation-selected thresholds",
        "",
        "| Kuwano condition | F1 | F2 | F3 | F4 | F5 |",
        "|---|---:|---:|---:|---:|---:|",
        "| Kuwano-ATT&CK | " + " | ".join(casino["kuwano"]["K-A-val@W16"]["thresholds"][f"F{i}"]["threshold"] for i in range(1, 6)) + " |",
        "| Kuwano-Dataset | " + " | ".join(casino["kuwano"]["K-B-val@W16"]["thresholds"][f"F{i}"]["threshold"] for i in range(1, 6)) + " |",
        "",
        "Kuwano-Dataset selected the inherited grid's upper edge (1.50) in four folds. The grid was not extended after observing this result. This is a limitation: its best validation threshold may be higher than the tested range.",
        "",
        "### CasinoLimit exploratory contrasts",
        "",
        contrast_md(casino["contrasts_exploratory"]),
        "",
        "These CasinoLimit contrasts are post-hoc: Kuwano was added after the CasinoLimit test had already been opened. They are useful external-baseline evidence, but not a pre-registered confirmatory claim.",
        "",
        f"ATT&CK v11 does not contain {', '.join(casino['attack_v11_missing_labels'])} ({sum(casino['attack_v11_missing_instances'].values())} command-label instances); therefore Kuwano-ATT&CK cannot predict those CasinoLimit labels. Kuwano-Dataset does not have this version mismatch when the labels occur in training.",
        "",
        "## Direct verdict",
        "",
        "Kuwano is a prediction baseline only. It is compared with Transformer, GRU and LSTM on identical data splits and metrics. It does not evaluate MAPPO/IPPO, placement, engagement or protection.",
    ]
    with open(os.path.join(RESULTS, "RESULTS.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")

    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()
    except Exception:
        commit = "unknown"
    manifest = {"repository_commit_at_run": commit, "python": sys.version, "platform": platform.platform(),
                "numpy": np.__version__, "scipy": scipy_version,
                "inputs_sha256_lf": {p: sha_lf(os.path.join(REPO, *p.split("/"))) for p in INPUTS},
                "result_sha256_lf": sha_lf(os.path.join(RESULTS, "results.json"))}
    with open(os.path.join(RESULTS, "MANIFEST.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(manifest, fh, indent=2, sort_keys=True)


def main():
    check_inputs()
    cam = camlds_results()
    casino = casino_kuwano()
    write_outputs(cam, casino)
    print(os.path.join(RESULTS, "RESULTS.md"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

