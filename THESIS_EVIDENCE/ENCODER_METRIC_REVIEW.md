# Review of encoder extra metrics (commit b3c5a09c9)

## Evidence checked

- Reviewed `pc1_encoder_metrics.py`, the frozen threshold metric implementation, sealed-logit reader and saved extra-metric JSON.
- All 18 mean micro-F1, supported-label macro-F1 and exact-set values (three architectures, two families) match the original `EEMARL v.1/results_standalone/OPENED/RESULTS.json` within 1e-6.
- Five regression tests pass, including hand-counted confusion counts, calibration examples, sigmoid extremes, invalid seed requests and saved-report consistency.
- Raw `sealed_test_logits.npy` files are absent on this computer. Precision/recall, frequency-band, Brier/ECE and error-example totals were inspected for definition and internal consistency, but could not be independently recomputed from raw predictions here. The PC1 script retains sealed-file/checkpoint hash checks. This review is not a new raw-logit verification.

## Fixed implementation issues

1. A failed Table 1T comparison previously printed FAIL and still saved reports. It now raises before overwriting the existing reports.
2. Logit shapes were concatenated without per-fold target-shape checks. Mismatched folds/windows/label dimensions now stop the analysis.
3. Micro metrics were silently overwritten by the original metric function. Independent confusion-count calculations must now agree first.
4. The naive sigmoid could overflow for large finite negative logits and accepted nonfinite logits. The stable version handles extremes and rejects nonfinite values.
5. Empty/duplicate seed selections and one-shot seed iterators were unsafe. Seeds and architectures are materialized and validated. New outputs record the actual aggregation request.
6. Report wording now identifies seed ranges as extrema, not confidence intervals, and clarifies the interpretation of unseen labels, frequency bands and calibration.

Existing numeric results are retained. The Markdown report was regenerated from the existing JSON with clarified wording; no new prediction scores were manufactured.

## Thesis-ready descriptive table

Variant-held-out windows pooled within each seed, then averaged across ten seeds. Threshold 0.3, fixed before this re-analysis. Macro-F1 averages only techniques with positive test support.

| Encoder | Micro precision | Micro recall | Micro-F1 | Supported-label macro-F1 | Exact-set accuracy |
|---|---:|---:|---:|---:|---:|
| Transformer | 0.863 | 0.889 | 0.876 | 0.785 | 0.835 |
| LSTM | 0.893 | 0.885 | 0.889 | 0.798 | 0.856 |
| GRU | 0.890 | 0.887 | 0.888 | 0.798 | 0.858 |

On whole-scenario-held-out folds, micro-F1 is 0.145 / 0.150 / 0.138 respectively. This supports a substantial generalization limitation within CAM-LDS. The architectures have not been shown statistically equivalent or significantly different by these means alone.

Training-unseen shares count positive label occurrences, not unique technique IDs. The often-quoted 0.55 recall ceiling is conditional on never predicting a training-unseen label correctly, not an unconditional mathematical bound. Frequency bands use positive training-window counts, not independent attack counts, and exclude training-unseen labels. Close micro precision and recall do not exclude severe errors in individual runs. Small all-entry Brier/ECE do not establish reliable positive-label calibration.

These are descriptive re-analyses of previously opened tests. Seed minima/maxima are not confidence intervals. Overlapping windows and repeated runs are dependent. Do not claim Transformer superiority, generalization to unseen attack families, or new independent confirmation.

## Reproduce on PC1

From the repository root, using its existing thesis environment:

```powershell
& .\thesis_env\Scripts\python.exe -m unittest discover -s THESIS_EVIDENCE -p test_encoder_metrics.py -v
& .\thesis_env\Scripts\python.exe THESIS_EVIDENCE\pc1_encoder_metrics.py
```

The second command needs the original sealed logits locally. No retraining or threshold tuning is performed.
