# EEMARL v.1 validation-level report (no test number appears here)

## Table 1. Encoder prediction (CAM-LDS, validation)

Dataset CAM-LDS; 32 folds; seeds 0-9; encoders trained in this study under the protocol 1.2 rule. Validation numbers, mean over recorded cells, threshold 0.3. Test prediction scores of THESE encoders are sealed and appear only in the opened test report. Descriptive.

| Encoder | Validation Micro-F1 | Validation Macro-F1 | Validation exact-set | Best update (median) | Cells recorded |
|---|---|---|---|---|---|
| Transformer (all-position loss) | 0.880 | 0.852 | 0.851 | 4512 | 320 / 320 |
| LSTM (all-position loss) | 0.880 | 0.839 | 0.866 | 3008 | 320 / 320 |
| GRU (all-position loss) | 0.880 | 0.838 | 0.865 | 2880 | 320 / 320 |

## Table 1b. History reliability at the encoder level (validation, descriptive)

Per encoder cell, on its validation windows, mean over cells. Confidence = the bin factor alone; cap = confidence x recent-error factor (what the actor uses; recent errors from the previous windows of the same run). In-sample: bins fitted on the same windows, optimistic by construction (not calibration evidence). Cross-fitted: bins fitted on one half of each validation run and applied to the other, with a gap of one history window at the boundary; available only for runs long enough, and never independent attacks (29 of 32 folds have ONE validation run). Wrong histories keep the targets; other_run_history uses training-run windows. Fell = share of windows whose value fell below its recorded-history value; over-confidence = value minus actual set F1. Not a pass/fail rule.

| Encoder | History | Confidence | Cap | Mean set F1 | Over-confidence (cap) | Cap fell (share) |
|---|---|---|---|---|---|---|
| Transformer (all-position loss) | in_sample (320 of 320 cells) | 0.900 | 0.805 | 0.888 | - | - |
| Transformer (all-position loss) | cross_fitted (320 of 320 cells) | 0.731 | - | 0.942 | - | - |
| Transformer (all-position loss) | order_shuffled (320 of 320 cells) | 0.834 | 0.446 | 0.346 | 0.100 | 0.862 |
| Transformer (all-position loss) | other_run_history (320 of 320 cells) | 0.893 | 0.318 | 0.126 | 0.192 | 0.954 |
| Transformer (all-position loss) | random_techniques (320 of 320 cells) | 0.780 | 0.292 | 0.153 | 0.140 | 0.975 |
| Transformer (all-position loss) | last_command_only (320 of 320 cells) | 0.824 | 0.448 | 0.376 | 0.073 | 0.830 |
| Transformer (all-position loss) | bins: 1055 with 1-9 windows (shrunk, K = 10.0), 219 empty (score 0, state only) | | | | | |
| LSTM (all-position loss) | in_sample (320 of 320 cells) | 0.889 | 0.795 | 0.881 | - | - |
| LSTM (all-position loss) | cross_fitted (320 of 320 cells) | 0.683 | - | 0.943 | - | - |
| LSTM (all-position loss) | order_shuffled (320 of 320 cells) | 0.819 | 0.446 | 0.352 | 0.094 | 0.850 |
| LSTM (all-position loss) | other_run_history (320 of 320 cells) | 0.898 | 0.319 | 0.126 | 0.193 | 0.941 |
| LSTM (all-position loss) | random_techniques (320 of 320 cells) | 0.798 | 0.322 | 0.185 | 0.136 | 0.950 |
| LSTM (all-position loss) | last_command_only (320 of 320 cells) | 0.769 | 0.477 | 0.474 | 0.004 | 0.841 |
| LSTM (all-position loss) | bins: 1105 with 1-9 windows (shrunk, K = 10.0), 166 empty (score 0, state only) | | | | | |
| GRU (all-position loss) | in_sample (320 of 320 cells) | 0.888 | 0.792 | 0.880 | - | - |
| GRU (all-position loss) | cross_fitted (320 of 320 cells) | 0.682 | - | 0.946 | - | - |
| GRU (all-position loss) | order_shuffled (320 of 320 cells) | 0.826 | 0.439 | 0.335 | 0.105 | 0.856 |
| GRU (all-position loss) | other_run_history (320 of 320 cells) | 0.887 | 0.315 | 0.126 | 0.189 | 0.941 |
| GRU (all-position loss) | random_techniques (320 of 320 cells) | 0.811 | 0.330 | 0.192 | 0.137 | 0.952 |
| GRU (all-position loss) | last_command_only (320 of 320 cells) | 0.788 | 0.526 | 0.549 | -0.023 | 0.835 |
| GRU (all-position loss) | bins: 1132 with 1-9 windows (shrunk, K = 10.0), 144 empty (score 0, state only) | | | | | |

Raw-bin standard errors are stored per encoder record (`bin_se_raw`); they describe the raw bin mean, not the uncertainty of the shrunk score.

## Environment gate (validation only)

| Criterion | Pass |
|---|---|
| EG1_protection_measurable | True |
| EG2_actions_change_outcomes | True |
| EG3_headroom | True |
| EG4_room_above_random | True |

## Table 1c. History reliability fallback at the actor level (validation, descriptive)

Complete history cells, mean over cells. Probe (primary): along the normal-history validation episodes, the same saved state is evaluated with own history, a borrowed (training-run) history with its own recent-error factor, and zero history; history weight = 1 - effective gate, decision changed = share of decisions that differ from the own-history decision. Closed loop (secondary): the saved counterfactual traces compared only at steps with identical observations; coverage = matched steps / intervention steps, so a low coverage means few comparable steps. Zero history must give weight 0.

| Arm | Cells | Probe decisions | Probe weight: own | borrowed | zero | Probe changed: borrowed | zero | Closed-loop changed: borrowed (coverage, matched of total steps) |
|---|---|---|---|---|---|---|---|---|
| allpos_MAPPO | 320 | 574152 | 0.155 | 0.118 | 0.000 | 0.023 | 0.048 | 0.016 (0.903, 125235 of 141857) |
| allpos_IPPO | 320 | 584316 | 0.160 | 0.121 | 0.000 | 0.024 | 0.053 | 0.017 (0.899, 126525 of 143916) |
| lstm_MAPPO | 320 | 573196 | 0.161 | 0.123 | 0.000 | 0.025 | 0.058 | 0.018 (0.896, 124148 of 141630) |
| lstm_IPPO | 320 | 569548 | 0.159 | 0.122 | 0.000 | 0.024 | 0.059 | 0.017 (0.901, 124152 of 140779) |
| gru_MAPPO | 320 | 580876 | 0.162 | 0.124 | 0.000 | 0.024 | 0.056 | 0.018 (0.899, 125718 of 143186) |
| gru_IPPO | 320 | 574300 | 0.163 | 0.125 | 0.000 | 0.025 | 0.058 | 0.018 (0.902, 124529 of 141850) |

## Table 8. Learning diagnostics (validation; complete full-budget cells only)

Dataset CAM-LDS; 32 folds x seeds 0-9 per arm; 20 validation repeats per run. Unit: cell. Descriptive.

| Arm | Cells | Val E1 (mean) | Best update (median of 488) | Constant validation policy | Distinct joint actions (mean) | Actor moved from init (share) | Explained variance (last, mean) |
|---|---|---|---|---|---|---|---|
| allpos_MAPPO | 320 | 8.727 | 244 | 0 / 320 | 3.8 | 1.00 | 0.355 |
| allpos_IPPO | 320 | 9.178 | 293 | 0 / 320 | 3.9 | 1.00 | 0.223 |
| lstm_MAPPO | 320 | 8.842 | 293 | 0 / 320 | 3.9 | 1.00 | 0.350 |
| lstm_IPPO | 320 | 8.694 | 244 | 0 / 320 | 3.8 | 1.00 | 0.219 |
| gru_MAPPO | 320 | 8.987 | 244 | 0 / 320 | 3.9 | 1.00 | 0.347 |
| gru_IPPO | 320 | 8.919 | 293 | 0 / 320 | 3.9 | 1.00 | 0.223 |
| NoHistory_MAPPO | 320 | 7.622 | 342 | 0 / 320 | 3.6 | 1.00 | 0.350 |
| NoHistory_IPPO | 320 | 7.469 | 342 | 0 / 320 | 3.5 | 1.00 | 0.208 |
| allpos_concat_MAPPO | 320 | 8.933 | 342 | 0 / 320 | 3.9 | 1.00 | 0.349 |

## Table 8 (part). Cell completion

| Arm | Complete / expected | Counterfactual (test) |
|---|---|---|
| allpos_MAPPO | 320 / 320 | 320 |
| allpos_IPPO | 320 / 320 | 320 |
| lstm_MAPPO | 320 / 320 | 320 |
| lstm_IPPO | 320 / 320 | 320 |
| gru_MAPPO | 320 / 320 | 320 |
| gru_IPPO | 320 / 320 | 320 |
| NoHistory_MAPPO | 320 / 320 | 320 |
| NoHistory_IPPO | 320 / 320 | 320 |
| allpos_concat_MAPPO | 320 / 320 | 320 |
| references | 320 / 320 | None |
