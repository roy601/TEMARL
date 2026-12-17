# Idea 01 protocol 1.3: EEMARL encoders vs adapted Kuwano and adapted Yu (TEST, opened once)

Unit: the fold. 29 variant-held-out folds (18 are S1 variants, not independent; per-scenario means are shown). Encoders: per-fold micro-F1 = mean over seeds 0-9, each at its validation-selected threshold (0.1-0.5, ties to the smallest). Kuwano: the sealed 2026-11-03 predictions, deterministic. Statistics: 95 % bootstrap CI over folds (10,000 resamples, seed 20261103), two-sided Wilcoxon, Holm over five.

## Holm family: micro-F1, variant held out

| Contrast (A − B) | Mean diff | 95 % CI | Wilcoxon p | Holm p | Folds A>B / B>A / tie | S1 | S3 | S6 | Same sign in every scenario | Outcome |
|---|---|---|---|---|---|---|---|---|---|---|
| EEMARL Transformer (allpos) − K-A-val@W16 | +0.665 | [+0.600, +0.718] | 3.8e-06 | 1.5e-05 | 28 / 0 / 1 | +0.760 | +0.550 | +0.458 | yes | EEMARL encoder outperforms |
| EEMARL Transformer (allpos) − K-A-pub@W16 | +0.804 | [+0.727, +0.860] | 7.5e-09 | 3.7e-08 | 28 / 1 / 0 | +0.892 | +0.757 | +0.542 | yes | EEMARL encoder outperforms |
| EEMARL Transformer (allpos) − K-B-val@W16 | +0.753 | [+0.684, +0.809] | 3.8e-06 | 1.5e-05 | 28 / 0 / 1 | +0.849 | +0.671 | +0.505 | yes | EEMARL encoder outperforms |
| EEMARL GRU (allpos) − K-A-val@W16 | +0.669 | [+0.603, +0.725] | 3.8e-06 | 1.5e-05 | 28 / 0 / 1 | +0.771 | +0.550 | +0.447 | yes | EEMARL encoder outperforms |
| EEMARL LSTM (allpos) − K-A-val@W16 | +0.667 | [+0.598, +0.725] | 3.8e-06 | 1.5e-05 | 28 / 0 / 1 | +0.771 | +0.540 | +0.444 | yes | EEMARL encoder outperforms |

## Family Y: EEMARL encoders minus adapted Yu LSTM-seq2seq (micro-F1, variant held out; Holm over three; Yu per fold = mean over its seeds 0-9)

| Contrast (A − B) | Mean diff | 95 % CI | Wilcoxon p | Holm p | Folds A>B / B>A / tie | S1 | S3 | S6 | Same sign in every scenario | Outcome |
|---|---|---|---|---|---|---|---|---|---|---|
| EEMARL Transformer (allpos) − adapted Yu LSTM-seq2seq | +0.128 | [+0.083, +0.177] | 3.3e-07 | 3.7e-07 | 25 / 4 / 0 | +0.050 | +0.262 | +0.249 | yes | EEMARL encoder outperforms |
| EEMARL GRU (allpos) − adapted Yu LSTM-seq2seq | +0.133 | [+0.092, +0.178] | 1.6e-07 | 3.7e-07 | 25 / 4 / 0 | +0.061 | +0.262 | +0.238 | yes | EEMARL encoder outperforms |
| EEMARL LSTM (allpos) − adapted Yu LSTM-seq2seq | +0.131 | [+0.091, +0.172] | 1.2e-07 | 3.7e-07 | 26 / 3 / 0 | +0.061 | +0.252 | +0.235 | yes | EEMARL encoder outperforms |

## Descriptive contrasts (no test)

| A − B | Metric | Mean diff | 95 % CI | Folds A>B / B>A / tie |
|---|---|---|---|---|
| EEMARL Transformer (allpos) − K-A-val@W16 | exact_set_accuracy | +0.662 | [+0.604, +0.704] | 28 / 0 / 1 |
| EEMARL Transformer (allpos) − K-A-val@W16 | macro_f1 | +0.806 | [+0.719, +0.881] | 28 / 0 / 1 |
| EEMARL Transformer (allpos) − K-A-val@W16 | precision_at_1 | +0.580 | [+0.459, +0.662] | 28 / 1 / 0 |
| EEMARL Transformer (allpos) − K-A-val@W16 | recall_at_3 | +0.509 | [+0.426, +0.561] | 28 / 1 / 0 |
| EEMARL Transformer (allpos) − K-A-val@W16 | recall_at_5 | +0.518 | [+0.430, +0.580] | 28 / 1 / 0 |
| EEMARL Transformer (allpos) @0.3 − K-A-val@W16 | micro_f1 | +0.658 | [+0.594, +0.712] | 28 / 0 / 1 |
| EEMARL Transformer (allpos) − repeat_previous@n/a | micro_f1 | +0.491 | [+0.362, +0.586] | 28 / 1 / 0 |
| EEMARL Transformer (allpos) − label_prior@n/a | micro_f1 | +0.621 | [+0.563, +0.666] | 28 / 0 / 1 |
| EEMARL Transformer (allpos) − K-A-val@None | micro_f1 | +0.651 | [+0.589, +0.701] | 28 / 0 / 1 |
| EEMARL Transformer (allpos) − K-A-pub@None | micro_f1 | +0.803 | [+0.727, +0.860] | 28 / 1 / 0 |
| EEMARL Transformer (allpos) − K-B-val@None | micro_f1 | +0.757 | [+0.687, +0.812] | 28 / 0 / 1 |
| EEMARL GRU (allpos) − K-A-pub@W16 | micro_f1 | +0.809 | [+0.730, +0.868] | 28 / 1 / 0 |
| EEMARL GRU (allpos) − K-B-val@W16 | micro_f1 | +0.758 | [+0.686, +0.816] | 28 / 0 / 1 |
| EEMARL LSTM (allpos) − K-A-pub@W16 | micro_f1 | +0.807 | [+0.728, +0.866] | 28 / 1 / 0 |
| EEMARL LSTM (allpos) − K-B-val@W16 | micro_f1 | +0.756 | [+0.683, +0.815] | 28 / 0 / 1 |
| EEMARL Transformer (allpos) − adapted Yu LSTM-seq2seq | exact_set_accuracy | +0.161 | [+0.108, +0.221] | 25 / 3 / 1 |
| EEMARL Transformer (allpos) − adapted Yu LSTM-seq2seq | macro_f1 | +0.109 | [+0.042, +0.184] | 12 / 17 / 0 |
| EEMARL Transformer (allpos) − adapted Yu LSTM-seq2seq | precision_at_1 | +0.104 | [+0.051, +0.163] | 24 / 5 / 0 |
| EEMARL Transformer (allpos) − adapted Yu LSTM-seq2seq | recall_at_3 | +0.063 | [+0.030, +0.100] | 22 / 6 / 1 |
| EEMARL Transformer (allpos) − adapted Yu LSTM-seq2seq | recall_at_5 | +0.021 | [-0.001, +0.044] | 14 / 8 / 7 |
| adapted Yu LSTM-seq2seq − K-A-val@W16 | micro_f1 | +0.536 | [+0.445, +0.620] | 29 / 0 / 0 |
| adapted Yu GRU-seq2seq − K-A-val@W16 | micro_f1 | +0.583 | [+0.507, +0.651] | 29 / 0 / 0 |
| adapted Yu RNN-seq2seq − K-A-val@W16 | micro_f1 | +0.586 | [+0.513, +0.650] | 29 / 0 / 0 |

## Levels, variant folds (mean over folds)

Ceilings (share of test label instances out of reach): unseen in training 0.026 (encoders, K-B); used by no ATT&CK v11 group 0.010 (K-A).

| Model | Micro-F1 | Exact-set | Macro-F1 | P@1 | R@3 | R@5 |
|---|---|---|---|---|---|---|
| EEMARL Transformer (allpos) | 0.861 [0.851, 0.872] | 0.832 | 0.839 | 0.887 | 0.883 | 0.921 |
| EEMARL Transformer (allpos) @0.3 | 0.855 | 0.821 | 0.838 | 0.887 | 0.883 | 0.921 |
| EEMARL GRU (allpos) | 0.866 [0.860, 0.871] | 0.834 | 0.839 | 0.889 | 0.879 | 0.921 |
| EEMARL GRU (allpos) @0.3 | 0.863 | 0.840 | 0.843 | 0.889 | 0.879 | 0.921 |
| EEMARL LSTM (allpos) | 0.863 [0.858, 0.868] | 0.833 | 0.839 | 0.882 | 0.876 | 0.918 |
| EEMARL LSTM (allpos) @0.3 | 0.860 | 0.838 | 0.842 | 0.882 | 0.876 | 0.918 |
| K-A-val@W16 | 0.196 | 0.170 | 0.033 | 0.307 | 0.374 | 0.403 |
| K-A-pub@W16 | 0.057 | 0.000 | 0.096 | 0.307 | 0.374 | 0.403 |
| K-B-val@W16 | 0.108 | 0.000 | 0.109 | 0.030 | 0.106 | 0.261 |
| K-A-val@None | 0.210 | 0.163 | 0.032 | 0.296 | 0.371 | 0.392 |
| K-A-pub@None | 0.057 | 0.000 | 0.105 | 0.296 | 0.371 | 0.392 |
| K-B-val@None | 0.104 | 0.000 | 0.107 | 0.030 | 0.106 | 0.261 |
| repeat_previous@n/a | 0.370 | 0.394 | 0.189 | 0.423 | 0.506 | 0.513 |
| label_prior@n/a | 0.240 | 0.051 | 0.043 | 0.292 | 0.448 | 0.570 |
| adapted Yu LSTM-seq2seq | 0.733 [0.717, 0.761] | 0.671 | 0.729 | 0.783 | 0.820 | 0.899 |
| adapted Yu GRU-seq2seq | 0.780 [0.762, 0.792] | 0.721 | 0.798 | 0.830 | 0.850 | 0.916 |
| adapted Yu RNN-seq2seq | 0.782 [0.770, 0.793] | 0.725 | 0.799 | 0.841 | 0.851 | 0.916 |

## Levels, scenario folds (mean over folds)

Ceilings (share of test label instances out of reach): unseen in training 0.426 (encoders, K-B); used by no ATT&CK v11 group 0.027 (K-A).

| Model | Micro-F1 | Exact-set | Macro-F1 | P@1 | R@3 | R@5 |
|---|---|---|---|---|---|---|
| EEMARL Transformer (allpos) | 0.115 [0.096, 0.133] | 0.105 | 0.028 | 0.145 | 0.199 | 0.222 |
| EEMARL Transformer (allpos) @0.3 | 0.118 | 0.107 | 0.032 | 0.145 | 0.199 | 0.222 |
| EEMARL GRU (allpos) | 0.107 [0.098, 0.116] | 0.111 | 0.022 | 0.144 | 0.168 | 0.193 |
| EEMARL GRU (allpos) @0.3 | 0.107 | 0.112 | 0.023 | 0.144 | 0.168 | 0.193 |
| EEMARL LSTM (allpos) | 0.116 [0.088, 0.151] | 0.108 | 0.024 | 0.143 | 0.180 | 0.206 |
| EEMARL LSTM (allpos) @0.3 | 0.116 | 0.111 | 0.025 | 0.143 | 0.180 | 0.206 |
| K-A-val@W16 | 0.147 | 0.059 | 0.030 | 0.227 | 0.267 | 0.343 |
| K-A-pub@W16 | 0.058 | 0.000 | 0.095 | 0.227 | 0.267 | 0.343 |
| K-B-val@W16 | 0.020 | 0.000 | 0.006 | 0.100 | 0.260 | 0.293 |
| K-A-val@None | 0.140 | 0.039 | 0.028 | 0.194 | 0.259 | 0.321 |
| K-A-pub@None | 0.057 | 0.000 | 0.094 | 0.194 | 0.259 | 0.321 |
| K-B-val@None | 0.021 | 0.000 | 0.006 | 0.100 | 0.267 | 0.293 |
| repeat_previous@n/a | 0.393 | 0.301 | 0.257 | 0.362 | 0.437 | 0.462 |
| label_prior@n/a | 0.148 | 0.143 | 0.013 | 0.170 | 0.228 | 0.228 |
| adapted Yu LSTM-seq2seq | 0.083 [0.060, 0.113] | 0.073 | 0.031 | 0.094 | 0.151 | 0.185 |
| adapted Yu GRU-seq2seq | 0.080 [0.050, 0.132] | 0.072 | 0.029 | 0.092 | 0.141 | 0.177 |
| adapted Yu RNN-seq2seq | 0.084 [0.050, 0.149] | 0.081 | 0.028 | 0.100 | 0.149 | 0.188 |

## Transformer seed variance per fold (micro-F1)

| Fold | Family | Mean | SD | K-A-val | Seeds above K-A-val |
|---|---|---|---|---|---|
| 1_autostart_localaccount | variant | 0.964 | 0.000 | 0.213 | 100% |
| 1_autostart_pam | variant | 0.963 | 0.004 | 0.204 | 100% |
| 1_autostart_sshkey | variant | 0.962 | 0.005 | 0.204 | 100% |
| 1_cron_localaccount | variant | 0.955 | 0.000 | 0.214 | 100% |
| 1_cron_pam | variant | 0.958 | 0.007 | 0.214 | 100% |
| 1_cron_sshkey | variant | 0.956 | 0.003 | 0.214 | 100% |
| 1_pwnkit_localaccount | variant | 0.952 | 0.008 | 0.176 | 100% |
| 1_pwnkit_pam | variant | 0.956 | 0.007 | 0.170 | 100% |
| 1_pwnkit_sshkey | variant | 0.955 | 0.004 | 0.168 | 100% |
| 1_racecondition_localaccount | variant | 0.917 | 0.053 | 0.225 | 100% |
| 1_racecondition_pam | variant | 0.912 | 0.052 | 0.225 | 100% |
| 1_racecondition_sshkey | variant | 0.918 | 0.040 | 0.225 | 100% |
| 1_sudo_localaccount | variant | 0.956 | 0.009 | 0.159 | 100% |
| 1_sudo_pam | variant | 0.956 | 0.006 | 0.156 | 100% |
| 1_sudo_sshkey | variant | 0.955 | 0.005 | 0.156 | 100% |
| 1_validaccount_localaccount | variant | 0.957 | 0.008 | 0.179 | 100% |
| 1_validaccount_pam | variant | 0.958 | 0.008 | 0.171 | 100% |
| 1_validaccount_sshkey | variant | 0.958 | 0.010 | 0.156 | 100% |
| 3_ssh_apt | variant | 0.820 | 0.015 | 0.185 | 100% |
| 3_ssh_healthcheck | variant | 0.849 | 0.024 | 0.240 | 100% |
| 3_ssh_puppet | variant | 0.848 | 0.010 | 0.353 | 100% |
| 3_vnc_apt | variant | 0.618 | 0.033 | 0.170 | 100% |
| 3_vnc_healthcheck | variant | 0.805 | 0.028 | 0.219 | 100% |
| 3_vnc_puppet | variant | 0.830 | 0.028 | 0.300 | 100% |
| 6_macro_binary | variant | 0.646 | 0.051 | 0.196 | 100% |
| 6_macro_cron | variant | 0.758 | 0.042 | 0.180 | 100% |
| 6_plugin | variant | 0.000 | 0.000 | 0.000 | 0% |
| 6_screensharing_binary | variant | 0.811 | 0.020 | 0.202 | 100% |
| 6_screensharing_cron | variant | 0.874 | 0.019 | 0.220 | 100% |
| S2 | scenario | 0.000 | 0.000 | 0.014 | 0% |
| S3 | scenario | 0.135 | 0.029 | 0.226 | 0% |
| S6 | scenario | 0.209 | 0.012 | 0.202 | 70% |

## Scenario-held-out folds (descriptive only, n = 3)

| Fold | EEMARL Transformer (allpos) | EEMARL GRU (allpos) | EEMARL LSTM (allpos) | adapted Yu LSTM-seq2seq | adapted Yu GRU-seq2seq | adapted Yu RNN-seq2seq | K-A-val@W16 | K-A-pub@W16 | K-B-val@W16 | K-A-val@None | K-A-pub@None | K-B-val@None | repeat_previous@n/a | label_prior@n/a | Unseen-label rate | Unsupported share |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S2 | 0.000 ± 0.000 | 0.002 ± 0.008 | 0.005 ± 0.010 | 0.022 ± 0.023 | 0.028 ± 0.021 | 0.027 ± 0.022 | 0.014 | 0.053 | 0.050 | 0.026 | 0.052 | 0.054 | 0.164 | 0.000 | 0.226 | 0.000 |
| S3 | 0.135 ± 0.029 | 0.139 ± 0.017 | 0.164 ± 0.046 | 0.095 ± 0.039 | 0.097 ± 0.069 | 0.090 ± 0.050 | 0.226 | 0.038 | 0.010 | 0.219 | 0.037 | 0.010 | 0.362 | 0.268 | 0.339 | 0.063 |
| S6 | 0.209 ± 0.012 | 0.180 ± 0.017 | 0.181 ± 0.016 | 0.133 ± 0.028 | 0.116 ± 0.038 | 0.134 ± 0.037 | 0.202 | 0.082 | 0.000 | 0.176 | 0.082 | 0.000 | 0.653 | 0.176 | 0.581 | 0.000 |

## Thresholds selected on validation

| Encoder | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | At a grid edge |
|---|---|---|---|---|---|---|
| EEMARL Transformer (allpos) | 1 | 8 | 116 | 71 | 124 | 125 of 320 |
| EEMARL GRU (allpos) | 16 | 31 | 73 | 43 | 157 | 173 of 320 |
| EEMARL LSTM (allpos) | 11 | 33 | 56 | 45 | 175 | 186 of 320 |
