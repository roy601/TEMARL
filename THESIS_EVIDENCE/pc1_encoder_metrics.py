"""Extra encoder prediction metrics from the SEALED test logits (PC 1 only: the .npy files are not in git).

  python pc1_encoder_metrics.py            -> THESIS_EVIDENCE/out_pc1/ENCODER_EXTRA.md + encoder_extra.json

Re-analysis of the encoder test that was opened once on 2026-12-17 (Table 1T): descriptive only, no new test,
no threshold change (the frozen 0.3 of protocol 1.2; Table 1T used the same). The logits are read through
`encoders.sealed.logits`, which refuses files whose bytes or checkpoint differ from the sealed records.

Metrics per encoder and fold family, pooled over the family's test windows per seed, then mean [min, max] over
seeds 0-9 (as Table 1T): micro / macro precision and recall, micro-F1 (check against Table 1T), Hamming loss,
Brier score and 10-bin ECE over all (window, technique) entries, F1 by training-frequency band, the share of test
positive labels never positive in the fold's training windows (a model cannot learn those), and example correct /
failed predictions (allpos, seed 0) with an error category, and micro-F1 / exact-set on test windows whose exact
16-step input context does or does not occur in the fold's training windows (same definition as overlap.py), and
positive-label / per-label calibration: Brier and mean probability on positive and negative entries separately,
ECE over candidate entries (q >= 0.1), classwise ECE over labels with >= 10 test positives, a reliability table
and the worst-calibrated labels.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
V1 = HERE.parent / "EEMARL v.1"
sys.path.insert(0, str(V1))

from eemarl import cells, paths  # noqa: E402
from eemarl.encoders.registry import data as D, THRESHOLD, ARCHS  # noqa: E402
from eemarl.encoders import sealed as SE  # noqa: E402
from eemarl.encoders.registry import port  # noqa: E402

TM = sys.modules[port.Mx.evaluate.__module__].threshold_metrics   # the metric code behind Table 1T

OUT = HERE / "out_pc1"
BANDS = (("rare (1-4 training positives)", 1, 4), ("mid (5-29)", 5, 29), ("frequent (30+)", 30, 10 ** 9))
NAMES = {i: t for t, i in D.LABEL_ID.items()}


def sig(x):
    x = np.asarray(x, dtype=np.float64)
    if not np.isfinite(x).all():
        raise ValueError("Nonfinite encoder logits")
    return np.exp(-np.logaddexp(0.0, -x))


def prf(y, p):
    tp = (y & p).sum(0).astype(float)
    fp = (~y & p).sum(0).astype(float)
    fn = (y & ~p).sum(0).astype(float)
    micro_p = tp.sum() / max(tp.sum() + fp.sum(), 1)
    micro_r = tp.sum() / max(tp.sum() + fn.sum(), 1)
    micro_f = 2 * tp.sum() / max(2 * tp.sum() + fp.sum() + fn.sum(), 1)
    present = y.sum(0) > 0                                  # macro over labels present in these test windows
    with np.errstate(divide="ignore", invalid="ignore"):
        lp = np.where(tp + fp > 0, tp / (tp + fp), 0.0)
        lr = np.where(tp + fn > 0, tp / (tp + fn), 0.0)
    return dict(micro_precision=micro_p, micro_recall=micro_r, micro_f1=micro_f,
                macro_precision=float(lp[present].mean()) if present.any() else float("nan"),
                macro_recall=float(lr[present].mean()) if present.any() else float("nan"),
                hamming_loss=float((y != p).mean()))


def ece(y, q, bins=10):
    y, q = y.ravel().astype(float), q.ravel()
    idx = np.minimum((q * bins).astype(int), bins - 1)
    e = 0.0
    for b in range(bins):
        m = idx == b
        if m.any():
            e += m.mean() * abs(q[m].mean() - y[m].mean())
    return float(e)


CAND_Q = 0.1          # "candidate" entries: predicted probability at least this (leaves out the easy-negative bin)
MIN_POS = 10          # per-label calibration only for labels with at least this many positives in the family


def calibration(y, q):
    """Positive-label and per-label calibration. Pooled Brier/ECE are dominated by the ~98% easy negatives,
    so they say little about the probabilities given to the true techniques.

    Returns scalars: Brier on positive / negative entries, mean probability on positive / negative entries,
    the share of entries with q >= CAND_Q and the 10-bin ECE renormalised over those entries, and the
    classwise ECE (each label's own 10-bin ECE; Kull et al. 2019) over labels with >= MIN_POS positives:
    mean, max and number of labels. Also returns the per-label values {label: (ece, mean q, observed rate)}."""
    y = np.asarray(y, bool); q = np.asarray(q, np.float64)
    if y.shape != q.shape or not y.any() or y.all():
        raise ValueError("calibration needs matching shapes and both positive and negative entries")
    cand = q >= CAND_Q
    per = {}
    for k in np.flatnonzero(y.sum(0) >= MIN_POS):
        per[int(k)] = (ece(y[:, k], q[:, k]), float(q[:, k].mean()), float(y[:, k].mean()))
    cw = [v[0] for v in per.values()]
    out = dict(brier_pos=float(((1.0 - q[y]) ** 2).mean()), brier_neg=float((q[~y] ** 2).mean()),
               mean_q_pos=float(q[y].mean()), mean_q_neg=float(q[~y].mean()),
               candidate_share=float(cand.mean()),
               ece_candidates=ece(y[cand], q[cand]) if cand.any() else float("nan"),
               classwise_ece_mean=float(np.mean(cw)) if cw else float("nan"),
               classwise_ece_max=float(np.max(cw)) if cw else float("nan"),
               classwise_labels=len(cw))
    return out, per


def reliability(y, q, bins=10):
    """Per-bin counts for a reliability table: entries, sum of q, sum of positives (pool by adding)."""
    y, q = np.asarray(y, bool).ravel(), np.asarray(q, np.float64).ravel()
    idx = np.minimum((q * bins).astype(int), bins - 1)
    return np.stack([np.bincount(idx, minlength=bins), np.bincount(idx, q, bins), np.bincount(idx, y, bins)]).astype(float)


def band_f1(y, p, train_counts):
    out = {}
    for name, lo, hi in BANDS:
        cols = (train_counts >= lo) & (train_counts <= hi)
        yy, pp = y[:, cols], p[:, cols]
        tp, fp, fn = (yy & pp).sum(), (~yy & pp).sum(), (yy & ~pp).sum()
        out[name] = dict(f1=float(2 * tp / max(2 * tp + fp + fn, 1)), test_positives=int(yy.sum()))
    return out


def main(out_root=None, seeds=range(10), archs=None):
    seeds = tuple(seeds)
    archs = tuple(ARCHS if archs is None else archs)
    if not seeds or len(set(seeds)) != len(seeds) or not archs:
        raise ValueError("Nonempty, unique seeds and nonempty architectures required")
    out_root = Path(out_root) if out_root else paths.RESULTS
    OUT.mkdir(exist_ok=True)
    folds = list(cells.folds())
    tgt, tr_counts, unseen, seen_ctx = {}, {}, {}, {}
    for f in folds:
        X, M, y, own, _ = D.windows(f["_steps"], f["test_runs"], D.W)
        Xtr, Mtr, ytr, _, _ = D.windows(f["_steps"], f["train_runs"], D.W)
        y = np.asarray(y) > 0.5
        cnt = (np.asarray(ytr) > 0.5).sum(0)
        tgt[f["fold"]], tr_counts[f["fold"]] = y, cnt
        train_ctx = {(x * m[:, None]).astype(np.uint8).tobytes() for x, m in zip(Xtr, Mtr)}   # as overlap.py
        seen_ctx[f["fold"]] = np.array([(x * m[:, None]).astype(np.uint8).tobytes() in train_ctx for x, m in zip(X, M)])
        unseen[f["fold"]] = (int((y[:, cnt == 0]).sum()), int(y.sum()))
    groups = {"variant_held_out": [f for f in folds if f["family"] == "variant_held_out"],
              "scenario_held_out": [f for f in folds if f["family"] == "scenario_held_out"]}
    res, examples, perlab, relsum = {}, [], {}, {}
    for arch in (archs or ARCHS):
        res[arch] = {}
        for g, fs in groups.items():
            per_seed = []
            for s in seeds:
                parts = []
                for f in fs:
                    part = SE.logits(arch, f["fold"], s, out_root / "encoders")
                    if part.shape != tgt[f["fold"]].shape:
                        raise ValueError(f"Logit/target shape mismatch: {arch}/{f['fold']}/s{s}")
                    parts.append(part)
                lg = np.concatenate(parts)
                y = np.concatenate([tgt[f["fold"]] for f in fs])
                q = sig(np.asarray(lg, np.float64))
                tm = TM(q, y.astype(np.float64), THRESHOLD)
                p = q >= THRESHOLD
                m = prf(y, p)
                for key in ("micro_precision", "micro_recall", "micro_f1"):
                    if not np.isclose(m[key], tm[key], atol=1e-12, rtol=0):
                        raise ValueError("Independent confusion-count metric disagrees: " + key)
                m.update({k: float(tm[k]) for k in ("micro_precision", "micro_recall", "micro_f1", "macro_f1",
                                                     "exact_set_accuracy", "mean_predicted_labels",
                                                     "mean_true_labels", "empty_prediction_pct")})
                m["brier"] = float(((q - y) ** 2).mean())
                m["ece_10bin"] = ece(y, q)
                cal, per = calibration(y, q)
                m.update(cal)
                for k, v in per.items():
                    perlab.setdefault(arch, {}).setdefault(g, {}).setdefault(k, []).append(v)
                rel = reliability(y, q)
                relsum.setdefault(arch, {})[g] = relsum.get(arch, {}).get(g, 0) + rel
                cnt = np.concatenate([np.repeat(tr_counts[f["fold"]][None, :], len(tgt[f["fold"]]), 0) for f in fs])
                # band F1 uses each window's own fold training counts
                bands = {}
                for name, lo, hi in BANDS:
                    cols = (cnt >= lo) & (cnt <= hi)
                    tp = (y & p & cols).sum(); fp = (~y & p & cols).sum(); fn = (y & ~p & cols).sum()
                    bands[name] = float(2 * tp / max(2 * tp + fp + fn, 1))
                m["band_f1"] = bands
                seen = np.concatenate([seen_ctx[f["fold"]] for f in fs])
                for name, mask in (("seen_context", seen), ("unseen_context", ~seen)):
                    if mask.any():
                        yy, pp = y[mask], p[mask]
                        tp, fp, fn = (yy & pp).sum(), (~yy & pp).sum(), (yy & ~pp).sum()
                        m[name + "_micro_f1"] = float(2 * tp / max(2 * tp + fp + fn, 1))
                        m[name + "_exact_set"] = float(np.mean(np.all(yy == pp, 1)))
                        m[name + "_windows"] = int(mask.sum())
                per_seed.append(m)
                if arch == (archs or ARCHS)[0] and s == list(seeds)[0] and g == "variant_held_out":
                    examples = pick_examples(fs, tgt, tr_counts, p, y)
            keys = [k for k in per_seed[0] if k != "band_f1"]
            res[arch][g] = {k: summary([x[k] for x in per_seed]) for k in keys}
            res[arch][g]["band_f1"] = {b: summary([x["band_f1"][b] for x in per_seed]) for b in per_seed[0]["band_f1"]}
    for g, fs in groups.items():
        a = sum(unseen[f["fold"]][0] for f in fs); b = sum(unseen[f["fold"]][1] for f in fs)
        res.setdefault("_unseen_labels", {})[g] = dict(test_positives=b, never_in_training=a, share=a / max(b, 1))
    res["_examples"] = examples
    # per-label calibration (mean over seeds; label eligibility does not depend on the seed) and pooled reliability
    res["_per_label_calibration"] = {
        a: {g: sorted(({"label": NAMES.get(k, str(k)), "test_positive_rate": float(np.mean([v[2] for v in vs])),
                        "mean_q": float(np.mean([v[1] for v in vs])), "ece": float(np.mean([v[0] for v in vs])),
                        "seeds": len(vs)} for k, vs in by.items()), key=lambda r: -r["ece"])
            for g, by in d.items()} for a, d in perlab.items()}
    res["_reliability"] = {a: {g: {"entries": r[0].tolist(), "mean_q": (r[1] / np.maximum(r[0], 1)).tolist(),
                                   "observed_rate": (r[2] / np.maximum(r[0], 1)).tolist()} for g, r in d.items()}
                           for a, d in relsum.items()}
    opened = json.loads((out_root / "OPENED" / "RESULTS.json").read_text(encoding="utf-8"))["encoder_test"]
    checks = []
    for a in [k for k in res if not k.startswith("_")]:
        for g in groups:
            ref = opened.get(a, {}).get(g, {}).get("micro_f1", {}).get("mean")
            now = res[a][g]["micro_f1"]["mean"]
            checks.append(dict(encoder=a, family=g, table_1T=ref, recomputed=now,
                               match=ref is not None and abs(ref - now) < 1e-6))
    res["_check_against_table_1T"] = checks
    ok = all(c["match"] for c in checks)
    print("micro-F1 equals Table 1T for every encoder and family:", "PASS" if ok else "FAIL", checks if not ok else "")
    if not ok:
        raise RuntimeError("Table 1T mismatch: existing reports retained, no new report accepted")
    res["_aggregation"] = dict(seeds=list(seeds), architectures=list(archs), threshold=THRESHOLD,
        unit="pooled test windows within family per seed", dispersion="seed minimum/maximum, not confidence interval")
    (OUT / "encoder_extra.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    write_md(res)
    print("wrote", OUT / "ENCODER_EXTRA.md")


def summary(v):
    return dict(mean=float(np.mean(v)), min=float(np.min(v)), max=float(np.max(v)))


def pick_examples(fs, tgt, tr_counts, p, y, k=4):
    rows, i = [], 0
    for f in fs:
        n = len(tgt[f["fold"]])
        for j in range(n):
            t = set(np.flatnonzero(y[i + j])); pr = set(np.flatnonzero(p[i + j]))
            unseen = {c for c in t if tr_counts[f["fold"]][c] == 0}
            if t == pr:
                cat = "correct (exact set)"
            elif unseen and unseen - pr:
                cat = "missed a label never seen in training"
            elif t - pr and not pr - t:
                cat = "missed label(s) (incomplete set)"
            elif pr - t and not t - pr:
                cat = "extra label(s) predicted"
            else:
                cat = "wrong set (missed and extra)"
            rows.append(dict(fold=f["fold"], window=j, true=sorted(NAMES[c] for c in t),
                             predicted=sorted(NAMES[c] for c in pr), category=cat))
        i += n
    out, counts = [], {}
    for r in rows:
        counts[r["category"]] = counts.get(r["category"], 0) + 1
    for cat in sorted(counts):
        out += [r for r in rows if r["category"] == cat][:k]
    return dict(category_counts=counts, examples=out)


def fmt(d):
    return f"{d['mean']:.3f} [{d['min']:.3f}, {d['max']:.3f}]"


def write_md(res):
    seed_ids = res.get("_aggregation", {}).get("seeds", list(range(10)))
    L = ["# Encoder test: extra metrics (re-analysis of the opened 2026-12-17 encoder test; descriptive)\n",
         f"Threshold {THRESHOLD} (frozen). Pooled test windows per seed, mean [min, max] over seeds {seed_ids}. Ranges are seed extrema, not confidence intervals. Brier/ECE over "
         "all (window, technique) entries (dominated by easy negatives). Macro over techniques present in the test windows. "
         "Scenario-held-out = whole CAM-LDS scenarios held out inside the known dataset, not unseen attack families.\n"]
    for g in ("variant_held_out", "scenario_held_out"):
        L += [f"\n## {g}\n", "| encoder | micro-P | micro-R | micro-F1 | macro-F1 | exact-set | macro-P | macro-R | Hamming loss ↓ | Brier ↓ | ECE ↓ | mean predicted / true labels | empty predictions % |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for a in [k for k in res if not k.startswith("_")]:
            m = res[a][g]
            L.append(f"| {a} | {fmt(m['micro_precision'])} | {fmt(m['micro_recall'])} | {fmt(m['micro_f1'])} | {fmt(m['macro_f1'])} | "
                     f"{fmt(m['exact_set_accuracy'])} | {fmt(m['macro_precision'])} | {fmt(m['macro_recall'])} | {fmt(m['hamming_loss'])} | "
                     f"{fmt(m['brier'])} | {fmt(m['ece_10bin'])} | {m['mean_predicted_labels']['mean']:.2f} / {m['mean_true_labels']['mean']:.2f} | "
                     f"{m['empty_prediction_pct']['mean']:.1f} |")
        L += ["", "Frequency bands count each label's positives in the fold's training windows; labels with zero training "
              "positives are in no band (see the next section).", "",
              "| encoder | " + " | ".join(b for b, _, _ in BANDS) + " |", "|---|" + "---|" * len(BANDS)]
        for a in [k for k in res if not k.startswith("_")]:
            L.append(f"| {a} | " + " | ".join(fmt(res[a][g]["band_f1"][b]) for b, _, _ in BANDS) + " |")
    L += ["\n## Seen vs unseen input context (exact 16-step history also present in the fold's training windows)\n",
          "Compare with the count-based lookup in out/WINDOW_OVERLAP.md (variant folds: seen 0.927, unseen 0.636 micro-F1).\n",
          "| encoder | family | seen windows | seen micro-F1 | seen exact-set | unseen windows | unseen micro-F1 | unseen exact-set |",
          "|---|---|---|---|---|---|---|---|"]
    for a in [k for k in res if not k.startswith("_")]:
        for g in ("variant_held_out", "scenario_held_out"):
            m = res[a][g]
            sw = f"{m['seen_context_windows']['mean']:.0f}" if "seen_context_windows" in m else "0"
            sf = fmt(m["seen_context_micro_f1"]) if "seen_context_micro_f1" in m else "—"
            se = fmt(m["seen_context_exact_set"]) if "seen_context_exact_set" in m else "—"
            L.append(f"| {a} | {g} | {sw} | {sf} | {se} | {m['unseen_context_windows']['mean']:.0f} | "
                     f"{fmt(m['unseen_context_micro_f1'])} | {fmt(m['unseen_context_exact_set'])} |")
    archs_ = [k for k in res if not k.startswith("_")]
    if archs_ and "brier_pos" in res[archs_[0]]["variant_held_out"]:
        L += ["\n## Positive-label and per-label calibration\n",
              "The pooled Brier/ECE above are dominated by easy negatives. Here: Brier and mean probability on "
              "**positive** (true technique) and negative entries separately; the 10-bin ECE renormalised over "
              f"*candidate* entries (q ≥ {CAND_Q}); and the classwise ECE (each label's own 10-bin ECE) over labels "
              f"with ≥ {MIN_POS} positives in the family's pooled test windows. Mean [min, max] over seeds.\n",
              "| encoder | family | Brier on positives ↓ | mean q on positives | Brier on negatives ↓ | mean q on negatives | "
              "candidate share | ECE on candidates ↓ | classwise ECE mean ↓ | classwise ECE max ↓ | labels |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        for a in archs_:
            for g in ("variant_held_out", "scenario_held_out"):
                m = res[a][g]
                L.append(f"| {a} | {g} | {fmt(m['brier_pos'])} | {fmt(m['mean_q_pos'])} | {fmt(m['brier_neg'])} | "
                         f"{fmt(m['mean_q_neg'])} | {fmt(m['candidate_share'])} | {fmt(m['ece_candidates'])} | "
                         f"{fmt(m['classwise_ece_mean'])} | {fmt(m['classwise_ece_max'])} | {m['classwise_labels']['mean']:.0f} |")
        rel = res.get("_reliability", {}).get(archs_[0], {})
        for g, r in rel.items():
            L += [f"\nReliability, {archs_[0]}, {g} (entries pooled over seeds):\n",
                  "| q bin | entries | mean q | observed positive rate |", "|---|---|---|---|"]
            for b, (n, mq, o) in enumerate(zip(r["entries"], r["mean_q"], r["observed_rate"])):
                if n:
                    L.append(f"| {b / 10:.1f}–{(b + 1) / 10:.1f} | {n:.0f} | {mq:.3f} | {o:.3f} |")
        pl = res.get("_per_label_calibration", {}).get(archs_[0], {})
        for g, rows in pl.items():
            L += [f"\nWorst-calibrated labels, {archs_[0]}, {g} (classwise ECE, mean over seeds; top 5):\n",
                  "| label | test positive rate | mean q | ECE |", "|---|---|---|---|"]
            L += [f"| {r['label']} | {r['test_positive_rate']:.3f} | {r['mean_q']:.3f} | {r['ece']:.3f} |" for r in rows[:5]]
        L += ["", "Per-label ECE with few positives is noisy; labels below the minimum are left out, so scenario-held-out "
              "folds cover fewer labels. Calibration is descriptive and does not change any thresholded result."]
    L.append("\nCheck: recomputed micro-F1 equals Table 1T for every encoder and family: **" +
             ("PASS" if all(c["match"] for c in res["_check_against_table_1T"]) else "FAIL") + "**")
    L += ["\n## Test labels never positive in the fold's training windows\n", "| family | test positive labels | never in training | share |", "|---|---|---|---|"]
    for g, u in res["_unseen_labels"].items():
        L.append(f"| {g} | {u['test_positives']} | {u['never_in_training']} | {u['share']:.3f} |")
    L += ["", "Interpretation: close micro-precision and recall do not rule out systematic errors in particular runs. "
          "Training-unseen shares count positive label occurrences, not unique technique IDs. "
          "One minus that share is a recall ceiling only under the assumption that unseen labels cannot be predicted correctly. "
          "Frequency bands use training-window positive counts and exclude zero-training-support labels. "
          "Small pooled Brier/ECE are not sufficient evidence of reliable positive predictions. "
          "Overlapping windows and reused runs are not independent samples. No architecture-superiority test is performed."]
    ex = res["_examples"]
    L += ["\n## Error categories (allpos Transformer, seed 0, variant folds; windows)\n",
          "| category | windows |", "|---|---|"] + [f"| {c} | {n} |" for c, n in ex["category_counts"].items()]
    L += ["\n## Examples\n", "| fold | window | true | predicted | category |", "|---|---|---|---|---|"]
    for r in ex["examples"]:
        L.append(f"| {r['fold']} | {r['window']} | {', '.join(r['true'])} | {', '.join(r['predicted'])} | {r['category']} |")
    (OUT / "ENCODER_EXTRA.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
