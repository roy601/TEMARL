# EEMARL v.1 validation-level report (no test number appears here)

## Table 1. Encoder prediction (CAM-LDS)

Dataset CAM-LDS; 32 folds; seeds 0-9. Test numbers: the already opened protocol 1.2 Stage 1 file (2026-11-10), read, never re-scored; unit and interval as in Stage 1 (pooled windows of the 32 folds). Validation numbers: the encoder records used by EEMARL (mean over recorded cells). Threshold 0.3 (validation-selected in protocol 1.2). Descriptive.

| Encoder | Test Micro-F1 | Test Macro-F1 | Test exact-set | Validation Micro-F1 (mean of cells) | Best update (median) | Cells recorded |
|---|---|---|---|---|---|---|
| Transformer (all-position loss) | 0.861 | 0.839 | 0.832 | pending | pending | 0 / 320 |
| LSTM (all-position loss) | 0.863 | 0.839 | 0.833 | pending | pending | 0 / 320 |
| GRU (all-position loss) | 0.866 | 0.839 | 0.834 | pending | pending | 0 / 320 |

## Environment gate (validation only)

| Criterion | Pass |
|---|---|
| EG1_protection_measurable | True |
| EG2_actions_change_outcomes | True |
| EG3_headroom | True |
| EG4_room_above_random | True |

## Table 8. Learning diagnostics (validation; complete full-budget cells only)

Dataset CAM-LDS; 32 folds x seeds 0-9 per arm; 20 validation repeats per run. Unit: cell. Descriptive.

| Arm | Cells | Val E1 (mean) | Best update (median of 488) | Constant validation policy | Distinct joint actions (mean) | Actor moved from init (share) | Explained variance (last, mean) |
|---|---|---|---|---|---|---|---|
| allpos_MAPPO | 0 | pending | pending | pending | pending | pending | pending |
| allpos_IPPO | 0 | pending | pending | pending | pending | pending | pending |
| lstm_MAPPO | 0 | pending | pending | pending | pending | pending | pending |
| lstm_IPPO | 0 | pending | pending | pending | pending | pending | pending |
| gru_MAPPO | 0 | pending | pending | pending | pending | pending | pending |
| gru_IPPO | 0 | pending | pending | pending | pending | pending | pending |
| NoHistory_MAPPO | 0 | pending | pending | pending | pending | pending | pending |
| NoHistory_IPPO | 0 | pending | pending | pending | pending | pending | pending |
| allpos_concat_MAPPO | 0 | pending | pending | pending | pending | pending | pending |

## Table 8 (part). Cell completion

| Arm | Complete / expected | Counterfactual (test) |
|---|---|---|
| allpos_MAPPO | 0 / 320 | 0 |
| allpos_IPPO | 0 / 320 | 0 |
| lstm_MAPPO | 0 / 320 | 0 |
| lstm_IPPO | 0 / 320 | 0 |
| gru_MAPPO | 0 / 320 | 0 |
| gru_IPPO | 0 / 320 | 0 |
| NoHistory_MAPPO | 0 / 320 | 0 |
| NoHistory_IPPO | 0 / 320 | 0 |
| allpos_concat_MAPPO | 0 / 320 | 0 |
| references | 0 / 320 | None |
