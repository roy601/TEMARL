# Encoder test: extra metrics (re-analysis of the opened 2026-12-17 encoder test; descriptive)

Threshold 0.3 (frozen). Pooled test windows per seed, mean [min, max] over seeds [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]. Ranges are seed extrema, not confidence intervals. Brier/ECE over all (window, technique) entries (dominated by easy negatives). Macro over techniques present in the test windows. Scenario-held-out = whole CAM-LDS scenarios held out inside the known dataset, not unseen attack families.


## variant_held_out

| encoder | micro-P | micro-R | micro-F1 | macro-F1 | exact-set | macro-P | macro-R | Hamming loss ↓ | Brier ↓ | ECE ↓ | mean predicted / true labels | empty predictions % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| allpos | 0.863 [0.844, 0.880] | 0.889 [0.884, 0.891] | 0.876 [0.866, 0.885] | 0.785 [0.777, 0.796] | 0.835 [0.829, 0.843] | 0.801 [0.783, 0.819] | 0.797 [0.793, 0.802] | 0.005 [0.004, 0.005] | 0.003 [0.003, 0.003] | 0.002 [0.001, 0.002] | 1.51 / 1.47 | 2.5 |
| lstm_allpos | 0.893 [0.878, 0.903] | 0.885 [0.881, 0.889] | 0.889 [0.880, 0.895] | 0.798 [0.786, 0.806] | 0.856 [0.849, 0.863] | 0.832 [0.818, 0.841] | 0.791 [0.778, 0.801] | 0.004 [0.004, 0.004] | 0.003 [0.003, 0.004] | 0.001 [0.001, 0.001] | 1.45 / 1.47 | 3.1 |
| gru_allpos | 0.890 [0.879, 0.896] | 0.887 [0.883, 0.890] | 0.888 [0.881, 0.891] | 0.798 [0.789, 0.802] | 0.858 [0.852, 0.865] | 0.830 [0.815, 0.837] | 0.794 [0.788, 0.799] | 0.004 [0.004, 0.004] | 0.003 [0.003, 0.003] | 0.001 [0.001, 0.001] | 1.46 / 1.47 | 2.9 |

Frequency bands count each label's positives in the fold's training windows; labels with zero training positives are in no band (see the next section).

| encoder | rare (1-4 training positives) | mid (5-29) | frequent (30+) |
|---|---|---|---|
| allpos | 0.767 [0.754, 0.780] | 0.860 [0.843, 0.872] | 0.968 [0.962, 0.975] |
| lstm_allpos | 0.765 [0.752, 0.782] | 0.884 [0.874, 0.892] | 0.968 [0.963, 0.973] |
| gru_allpos | 0.758 [0.735, 0.780] | 0.882 [0.876, 0.891] | 0.972 [0.970, 0.976] |

## scenario_held_out

| encoder | micro-P | micro-R | micro-F1 | macro-F1 | exact-set | macro-P | macro-R | Hamming loss ↓ | Brier ↓ | ECE ↓ | mean predicted / true labels | empty predictions % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| allpos | 0.158 [0.128, 0.199] | 0.135 [0.114, 0.149] | 0.145 [0.121, 0.168] | 0.022 [0.016, 0.032] | 0.136 [0.115, 0.151] | 0.027 [0.017, 0.037] | 0.025 [0.017, 0.032] | 0.026 [0.023, 0.028] | 0.022 [0.019, 0.024] | 0.022 [0.020, 0.024] | 1.15 / 1.32 | 29.5 |
| lstm_allpos | 0.184 [0.138, 0.248] | 0.128 [0.094, 0.156] | 0.150 [0.119, 0.191] | 0.017 [0.010, 0.026] | 0.141 [0.112, 0.166] | 0.022 [0.007, 0.045] | 0.019 [0.015, 0.025] | 0.024 [0.021, 0.027] | 0.020 [0.018, 0.024] | 0.020 [0.018, 0.024] | 0.93 / 1.32 | 34.7 |
| gru_allpos | 0.147 [0.128, 0.166] | 0.130 [0.117, 0.142] | 0.138 [0.124, 0.152] | 0.016 [0.012, 0.022] | 0.144 [0.133, 0.154] | 0.022 [0.010, 0.046] | 0.018 [0.015, 0.025] | 0.027 [0.024, 0.029] | 0.022 [0.020, 0.025] | 0.022 [0.020, 0.025] | 1.18 / 1.32 | 34.7 |

Frequency bands count each label's positives in the fold's training windows; labels with zero training positives are in no band (see the next section).

| encoder | rare (1-4 training positives) | mid (5-29) | frequent (30+) |
|---|---|---|---|
| allpos | 0.035 [0.000, 0.100] | 0.017 [0.007, 0.035] | 0.364 [0.308, 0.401] |
| lstm_allpos | 0.004 [0.000, 0.040] | 0.019 [0.000, 0.050] | 0.364 [0.308, 0.420] |
| gru_allpos | 0.006 [0.000, 0.032] | 0.012 [0.000, 0.036] | 0.368 [0.345, 0.397] |

## Seen vs unseen input context (exact 16-step history also present in the fold's training windows)

Compare with the count-based lookup in out/WINDOW_OVERLAP.md (variant folds: seen 0.927, unseen 0.636 micro-F1).

| encoder | family | seen windows | seen micro-F1 | seen exact-set | unseen windows | unseen micro-F1 | unseen exact-set |
|---|---|---|---|---|---|---|---|
| allpos | variant_held_out | 432 | 0.908 [0.893, 0.914] | 0.852 [0.838, 0.863] | 358 | 0.817 [0.801, 0.834] | 0.815 [0.799, 0.827] |
| allpos | scenario_held_out | 0 | — | — | 331 | 0.145 [0.121, 0.168] | 0.136 [0.115, 0.151] |
| lstm_allpos | variant_held_out | 432 | 0.926 [0.924, 0.928] | 0.890 [0.887, 0.894] | 358 | 0.821 [0.798, 0.837] | 0.815 [0.804, 0.830] |
| lstm_allpos | scenario_held_out | 0 | — | — | 331 | 0.150 [0.119, 0.191] | 0.141 [0.112, 0.166] |
| gru_allpos | variant_held_out | 432 | 0.926 [0.925, 0.928] | 0.890 [0.884, 0.894] | 358 | 0.820 [0.801, 0.830] | 0.819 [0.807, 0.832] |
| gru_allpos | scenario_held_out | 0 | — | — | 331 | 0.138 [0.124, 0.152] | 0.144 [0.133, 0.154] |

## Positive-label and per-label calibration

The pooled Brier/ECE above are dominated by easy negatives. Here: Brier and mean probability on **positive** (true technique) and negative entries separately; the 10-bin ECE renormalised over *candidate* entries (q ≥ 0.1); and the classwise ECE (each label's own 10-bin ECE) over labels with ≥ 10 positives in the family's pooled test windows. Mean [min, max] over seeds.

| encoder | family | Brier on positives ↓ | mean q on positives | Brier on negatives ↓ | mean q on negatives | candidate share | ECE on candidates ↓ | classwise ECE mean ↓ | classwise ECE max ↓ | labels |
|---|---|---|---|---|---|---|---|---|---|---|
| allpos | variant_held_out | 0.111 [0.107, 0.114] | 0.854 [0.850, 0.862] | 0.001 [0.001, 0.001] | 0.003 [0.003, 0.003] | 0.022 [0.021, 0.022] | 0.059 [0.047, 0.067] | 0.006 [0.005, 0.006] | 0.030 [0.026, 0.045] | 33 |
| allpos | scenario_held_out | 0.859 [0.845, 0.875] | 0.126 [0.111, 0.136] | 0.008 [0.006, 0.010] | 0.012 [0.009, 0.015] | 0.020 [0.017, 0.024] | 0.458 [0.380, 0.510] | 0.066 [0.062, 0.072] | 0.234 [0.166, 0.327] | 14 |
| lstm_allpos | variant_held_out | 0.116 [0.112, 0.121] | 0.850 [0.844, 0.855] | 0.001 [0.001, 0.001] | 0.003 [0.003, 0.004] | 0.020 [0.020, 0.021] | 0.045 [0.036, 0.063] | 0.005 [0.005, 0.006] | 0.032 [0.028, 0.041] | 33 |
| lstm_allpos | scenario_held_out | 0.868 [0.843, 0.897] | 0.120 [0.088, 0.146] | 0.006 [0.004, 0.010] | 0.009 [0.007, 0.013] | 0.017 [0.013, 0.022] | 0.429 [0.362, 0.545] | 0.067 [0.061, 0.071] | 0.264 [0.171, 0.318] | 14 |
| gru_allpos | variant_held_out | 0.115 [0.113, 0.118] | 0.849 [0.843, 0.854] | 0.001 [0.001, 0.001] | 0.003 [0.003, 0.004] | 0.021 [0.020, 0.021] | 0.039 [0.032, 0.048] | 0.005 [0.005, 0.006] | 0.030 [0.026, 0.036] | 33 |
| gru_allpos | scenario_held_out | 0.864 [0.853, 0.879] | 0.125 [0.109, 0.138] | 0.008 [0.006, 0.011] | 0.012 [0.009, 0.015] | 0.021 [0.018, 0.024] | 0.481 [0.414, 0.581] | 0.067 [0.064, 0.074] | 0.252 [0.213, 0.322] | 14 |

Reliability, allpos, variant_held_out (entries pooled over seeds):

| q bin | entries | mean q | observed positive rate |
|---|---|---|---|
| 0.0–0.1 | 625774 | 0.001 | 0.002 |
| 0.1–0.2 | 1344 | 0.149 | 0.208 |
| 0.2–0.3 | 856 | 0.244 | 0.074 |
| 0.3–0.4 | 271 | 0.346 | 0.151 |
| 0.4–0.5 | 343 | 0.455 | 0.222 |
| 0.5–0.6 | 502 | 0.552 | 0.271 |
| 0.6–0.7 | 379 | 0.651 | 0.509 |
| 0.7–0.8 | 404 | 0.754 | 0.713 |
| 0.8–0.9 | 847 | 0.858 | 0.809 |
| 0.9–1.0 | 9180 | 0.986 | 0.966 |

Reliability, allpos, scenario_held_out (entries pooled over seeds):

| q bin | entries | mean q | observed positive rate |
|---|---|---|---|
| 0.0–0.1 | 262622 | 0.002 | 0.014 |
| 0.1–0.2 | 1113 | 0.142 | 0.057 |
| 0.2–0.3 | 579 | 0.248 | 0.066 |
| 0.3–0.4 | 366 | 0.349 | 0.079 |
| 0.4–0.5 | 329 | 0.448 | 0.061 |
| 0.5–0.6 | 302 | 0.550 | 0.103 |
| 0.6–0.7 | 349 | 0.648 | 0.080 |
| 0.7–0.8 | 330 | 0.748 | 0.088 |
| 0.8–0.9 | 447 | 0.853 | 0.092 |
| 0.9–1.0 | 1673 | 0.971 | 0.247 |

Worst-calibrated labels, allpos, variant_held_out (classwise ECE, mean over seeds; top 5):

| label | test positive rate | mean q | ECE |
|---|---|---|---|
| T1105 | 0.092 | 0.103 | 0.030 |
| T1059 | 0.295 | 0.302 | 0.022 |
| T1056 | 0.015 | 0.001 | 0.014 |
| T1115 | 0.016 | 0.007 | 0.012 |
| T1219 | 0.049 | 0.058 | 0.011 |

Worst-calibrated labels, allpos, scenario_held_out (classwise ECE, mean over seeds; top 5):

| label | test positive rate | mean q | ECE |
|---|---|---|---|
| T1059 | 0.224 | 0.352 | 0.234 |
| T1105 | 0.109 | 0.098 | 0.151 |
| T1219 | 0.118 | 0.001 | 0.117 |
| T1053 | 0.054 | 0.006 | 0.057 |
| T1115 | 0.039 | 0.012 | 0.049 |

Per-label ECE with few positives is noisy; labels below the minimum are left out, so scenario-held-out folds cover fewer labels. Calibration is descriptive and does not change any thresholded result.

Check: recomputed micro-F1 equals Table 1T for every encoder and family: **PASS**

## Test labels never positive in the fold's training windows

| family | test positive labels | never in training | share |
|---|---|---|---|
| variant_held_out | 1158 | 30 | 0.026 |
| scenario_held_out | 437 | 196 | 0.449 |

Interpretation: close micro-precision and recall do not rule out systematic errors in particular runs. Training-unseen shares count positive label occurrences, not unique technique IDs. One minus that share is a recall ceiling only under the assumption that unseen labels cannot be predicted correctly. Frequency bands use training-window positive counts and exclude zero-training-support labels. Small pooled Brier/ECE are not sufficient evidence of reliable positive predictions. Overlapping windows and reused runs are not independent samples. No architecture-superiority test is performed.

## Error categories (allpos Transformer, seed 0, variant folds; windows)

| category | windows |
|---|---|
| correct (exact set) | 657 |
| missed label(s) (incomplete set) | 22 |
| wrong set (missed and extra) | 53 |
| extra label(s) predicted | 36 |
| missed a label never seen in training | 22 |

## Examples

| fold | window | true | predicted | category |
|---|---|---|---|---|
| 1_autostart_localaccount | 0 | T1592, T1595 | T1592, T1595 | correct (exact set) |
| 1_autostart_localaccount | 1 | T1595 | T1595 | correct (exact set) |
| 1_autostart_localaccount | 2 | T1595 | T1595 | correct (exact set) |
| 1_autostart_localaccount | 3 | T1059, T1190 | T1059, T1190 | correct (exact set) |
| 1_autostart_sshkey | 21 | T1033 | T1003, T1033 | extra label(s) predicted |
| 1_racecondition_localaccount | 12 | T1059 | T1007, T1016, T1033, T1049, T1057, T1059, T1069, T1082, T1083, T1087, T1201, T1518, T1614, T1615 | extra label(s) predicted |
| 1_racecondition_pam | 12 | T1059 | T1007, T1016, T1033, T1049, T1057, T1059, T1069, T1082, T1083, T1087, T1201, T1518, T1614, T1615 | extra label(s) predicted |
| 1_racecondition_pam | 21 | T1059 | T1059, T1546 | extra label(s) predicted |
| 3_ssh_healthcheck | 7 | T1080 | T1059, T1072, T1105 | missed a label never seen in training |
| 3_ssh_healthcheck | 8 | T1080 | T1059 | missed a label never seen in training |
| 3_vnc_apt | 6 | T1083 | T1021, T1053, T1059, T1071, T1105 | missed a label never seen in training |
| 3_vnc_apt | 8 | T1036, T1564 | T1059 | missed a label never seen in training |
| 1_autostart_localaccount | 13 | T1547 |  | missed label(s) (incomplete set) |
| 1_autostart_pam | 13 | T1547 |  | missed label(s) (incomplete set) |
| 1_autostart_sshkey | 13 | T1547 |  | missed label(s) (incomplete set) |
| 1_cron_localaccount | 13 | T1053 |  | missed label(s) (incomplete set) |
| 1_autostart_localaccount | 19 | T1105, T1136 | T1098, T1105 | wrong set (missed and extra) |
| 1_autostart_pam | 19 | T1105, T1556 | T1098, T1105 | wrong set (missed and extra) |
| 1_autostart_sshkey | 19 | T1098, T1105 | T1105, T1556 | wrong set (missed and extra) |
| 1_cron_localaccount | 20 | T1105, T1136 | T1098, T1105, T1556 | wrong set (missed and extra) |
