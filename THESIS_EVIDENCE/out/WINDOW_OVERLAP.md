# Train/test window overlap and a count-based lookup baseline (CAM-LDS folds; descriptive, post hoc)

Reads the dataset only. Input = recorded technique sets of the previous <= 16 commands; target = next command's technique set. Test labels were already opened with the encoder test (2026-12-17).

**Fold design.** Each variant fold trains only on the other variants of the *same* scenario (S1: [16] runs, S3: [4], S6: [3]). S4, S5 and S7 are never a test run in any of these 32 folds.

| family | test windows | context seen in training | (context, target) seen | lookup micro-F1 | lookup macro-F1 | lookup exact-set |
|---|---|---|---|---|---|---|
| variant_held_out | 790 | 0.547 | 0.511 | 0.823 | 0.728 | 0.696 |
| scenario_held_out | 331 | 0.000 | 0.000 | 0.226 | 0.051 | 0.181 |

Variant folds, lookup split by whether the context was seen:

| subset | windows | lookup micro-F1 | lookup exact-set |
|---|---|---|---|
| context seen in training | 432 | 0.927 | 0.889 |
| context not seen | 358 | 0.636 | 0.464 |

By scenario (test windows):

| family | scenario | windows | context seen | pair seen |
|---|---|---|---|---|
| variant_held_out | S1 | 504 | 0.702 | 0.667 |
| variant_held_out | S3 | 154 | 0.273 | 0.234 |
| variant_held_out | S6 | 132 | 0.273 | 0.242 |
| scenario_held_out | S2 | 45 | 0.000 | 0.000 |
| scenario_held_out | S3 | 154 | 0.000 | 0.000 |
| scenario_held_out | S6 | 132 | 0.000 | 0.000 |

**Reading.** Table 1T micro-F1: variant folds Transformer 0.876, LSTM 0.889, GRU 0.888; scenario-held-out 0.145, 0.150, 0.138. The count-based lookup reaches 0.823 on variant folds, because the sibling variants share most of their command sequence, and 0.226 on scenario-held-out folds, higher than all three encoders. Report variant-fold scores as within-scenario prediction for a new variant, not as generalisation to new attacks, and report the lookup beside the encoders. The baseline was defined after the encoder test was opened (one configuration, nothing tuned): it is descriptive, not a preregistered comparison.

The opened Kuwano/Yu comparison (EEMARL Comparison/results/KUWANO/OPENED/REPORT.md, a840bee5f) already had a context baseline frozen before opening: repeat_previous predicts the previous command's technique set. It scores micro-F1 0.393 on scenario-held-out folds against 0.107-0.116 for the encoders, and 0.370 against 0.861-0.866 on variant folds (mean over folds, with each encoder's validation-selected threshold). On a held-out scenario, repeating the last technique set beats every encoder. Cite repeat_previous first, because it was frozen before the test was opened; this lookup adds the variant-fold overlap view.
