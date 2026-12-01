# Comparison rules

## Fixed inputs

- CAM-LDS encoder output: protocol 1.2, commit `1457dd59`.
- CAM-LDS Kuwano output: the sealed Idea-01 predictions from commit `d6f29fa0`.
- CasinoLimit encoder output: protocol CL 1.0, commit `ccbbe406`.
- Kuwano implementation and ATT&CK v11 matrix: the validated `kuwano_repro/` implementation.

The runner checks the normalized SHA-256 of these files and stops if they differ.

## Fair-comparison rules

1. Use the same parent-technique target space as each encoder study: 81 labels for CAM-LDS and 66
   for CasinoLimit.
2. Use the same 16-command context and the same train/validation/test assignments.
3. Select Kuwano thresholds using validation targets only; never select on test.
4. Use the existing encoder test numbers; do not retrain or rescore their checkpoints.
5. Primary metric is micro-F1. Macro-F1 and exact-set accuracy are secondary.
6. CAM-LDS primary unit is the 29 variant-held-out folds. The three unseen-scenario folds are
   descriptive because `n=3`.
7. CasinoLimit primary unit is the attacker, matching protocol CL 1.0.
8. “Outperforms” requires both a 95% bootstrap interval excluding zero and a Holm-adjusted
   two-sided Wilcoxon `p < 0.05`.

## Interpretation limits

- CAM-LDS Idea-01 was declared before its test was opened. This folder only completes its table
  from the already sealed predictions.
- Adding Kuwano to CasinoLimit was decided after the CasinoLimit test was opened. Its statistical
  comparisons are exploratory and cannot be described as pre-registered confirmation.
- `K-A-val` uses public ATT&CK knowledge, not the dataset's training attacks. `K-B-val` is the fair
  answer to “fit Kuwano on this dataset,” but it is an adaptation rather than the unchanged
  published method.
- ATT&CK v11 lacks CasinoLimit labels T1649 and T1654, so `K-A` can never predict them. This ceiling
  is reported. `K-B` can predict them when they occur in a fold's training runs.

