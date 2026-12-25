# Family 7: EEMARL vs adapted baselines (TEST (opened once))

Each contrast is EEMARL arm minus adapted baseline, paired by attack run (seeds and repeats pooled per run). Primary: the variant-held-out runs. CI = unadjusted paired bootstrap 95 %; p = two-sided Wilcoxon; Holm over the 24 contrasts. '+ / - / =' = runs where EEMARL is higher / lower / tied. A contrast without a shown difference is not evidence of equivalence.

## Confirmatory (24 contrasts, one Holm family)

| EEMARL arm | Baseline | Outcome | Diff | 95 % CI | p | Holm p | + / - / = | Scenario-balanced | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| allpos_MAPPO | adapted_lin2026 | E1 | +2.078 | [1.252, 2.890] | 0.0002 | 0.0025 | 22 / 7 / 0 | +1.079 | difference shown |
| allpos_MAPPO | adapted_lin2026 | P1 | -0.021 | [-0.086, 0.043] | 0.5095 | 1.0000 | 10 / 15 / 4 | +0.039 | no difference shown |
| allpos_MAPPO | adapted_drdppo | E1 | +0.128 | [-1.528, 1.693] | 0.7493 | 1.0000 | 18 / 11 / 0 | -2.050 | no difference shown |
| allpos_MAPPO | adapted_drdppo | P1 | +0.127 | [0.075, 0.183] | 0.0003 | 0.0029 | 19 / 3 / 7 | +0.059 | difference shown |
| allpos_MAPPO | adapted_d3o_iiot_v2_1 | E1 | +2.059 | [1.174, 3.001] | 0.0002 | 0.0025 | 21 / 8 / 0 | +1.749 | difference shown |
| allpos_MAPPO | adapted_d3o_iiot_v2_1 | P1 | +0.181 | [0.126, 0.237] | 0.0000 | 0.0005 | 23 / 3 / 3 | +0.168 | difference shown |
| allpos_MAPPO | adapted_asd_tgxai | E1 | +2.999 | [1.940, 4.081] | 0.0000 | 0.0000 | 23 / 6 / 0 | +2.691 | difference shown |
| allpos_MAPPO | adapted_asd_tgxai | P1 | +0.008 | [-0.053, 0.073] | 0.7703 | 1.0000 | 13 / 16 / 0 | +0.037 | no difference shown |
| lstm_MAPPO | adapted_lin2026 | E1 | +2.525 | [1.587, 3.422] | 0.0000 | 0.0006 | 22 / 7 / 0 | +1.384 | difference shown |
| lstm_MAPPO | adapted_lin2026 | P1 | +0.018 | [-0.045, 0.081] | 0.4431 | 1.0000 | 14 / 11 / 4 | +0.062 | no difference shown |
| lstm_MAPPO | adapted_drdppo | E1 | +0.575 | [-1.183, 2.242] | 0.5362 | 1.0000 | 18 / 11 / 0 | -1.745 | no difference shown |
| lstm_MAPPO | adapted_drdppo | P1 | +0.166 | [0.102, 0.231] | 0.0002 | 0.0023 | 21 / 2 / 6 | +0.082 | difference shown |
| lstm_MAPPO | adapted_d3o_iiot_v2_1 | E1 | +2.506 | [1.454, 3.617] | 0.0000 | 0.0007 | 21 / 8 / 0 | +2.054 | difference shown |
| lstm_MAPPO | adapted_d3o_iiot_v2_1 | P1 | +0.220 | [0.155, 0.283] | 0.0000 | 0.0006 | 22 / 4 / 3 | +0.191 | difference shown |
| lstm_MAPPO | adapted_asd_tgxai | E1 | +3.446 | [2.309, 4.612] | 0.0000 | 0.0001 | 23 / 6 / 0 | +2.996 | difference shown |
| lstm_MAPPO | adapted_asd_tgxai | P1 | +0.047 | [-0.014, 0.110] | 0.2501 | 1.0000 | 17 / 11 / 1 | +0.060 | no difference shown |
| gru_MAPPO | adapted_lin2026 | E1 | +2.401 | [1.486, 3.282] | 0.0000 | 0.0008 | 22 / 7 / 0 | +1.269 | difference shown |
| gru_MAPPO | adapted_lin2026 | P1 | +0.012 | [-0.048, 0.073] | 0.6786 | 1.0000 | 13 / 11 / 5 | +0.060 | no difference shown |
| gru_MAPPO | adapted_drdppo | E1 | +0.451 | [-1.313, 2.091] | 0.5793 | 1.0000 | 18 / 11 / 0 | -1.860 | no difference shown |
| gru_MAPPO | adapted_drdppo | P1 | +0.161 | [0.099, 0.227] | 0.0002 | 0.0025 | 19 / 3 / 7 | +0.080 | difference shown |
| gru_MAPPO | adapted_d3o_iiot_v2_1 | E1 | +2.382 | [1.427, 3.343] | 0.0001 | 0.0009 | 21 / 8 / 0 | +1.939 | difference shown |
| gru_MAPPO | adapted_d3o_iiot_v2_1 | P1 | +0.214 | [0.152, 0.277] | 0.0000 | 0.0004 | 23 / 3 / 3 | +0.189 | difference shown |
| gru_MAPPO | adapted_asd_tgxai | E1 | +3.321 | [2.223, 4.383] | 0.0000 | 0.0001 | 23 / 6 / 0 | +2.881 | difference shown |
| gru_MAPPO | adapted_asd_tgxai | P1 | +0.042 | [-0.019, 0.104] | 0.3811 | 1.0000 | 16 / 13 / 0 | +0.058 | no difference shown |

## Levels (primary runs; mean over runs, bootstrap 95 % CI)

| Arm / baseline | E1 | P1 | Response hit rate | Distinct techniques | Exposure | Normalised cost |
|---|---|---|---|---|---|---|
| allpos_MAPPO | 9.129 [7.682, 10.638] | 0.204 [0.146, 0.265] | 0.580 [0.496, 0.655] | 9.938 [8.137, 11.671] | 0.270 [0.247, 0.294] | 0.136 [0.115, 0.156] |
| lstm_MAPPO | 9.576 [8.016, 11.195] | 0.243 [0.175, 0.311] | 0.585 [0.502, 0.660] | 10.117 [8.238, 11.939] | 0.270 [0.248, 0.292] | 0.141 [0.118, 0.162] |
| gru_MAPPO | 9.452 [7.940, 10.949] | 0.238 [0.171, 0.305] | 0.585 [0.501, 0.660] | 10.123 [8.263, 11.916] | 0.270 [0.247, 0.294] | 0.140 [0.117, 0.162] |
| allpos_IPPO | 9.617 [8.030, 11.246] | 0.239 [0.168, 0.311] | 0.590 [0.505, 0.665] | 10.183 [8.349, 11.956] | 0.274 [0.249, 0.300] | 0.143 [0.121, 0.164] |
| lstm_IPPO | 9.674 [8.087, 11.265] | 0.248 [0.179, 0.317] | 0.589 [0.503, 0.665] | 10.205 [8.347, 12.007] | 0.276 [0.254, 0.298] | 0.143 [0.120, 0.166] |
| gru_IPPO | 9.454 [7.970, 10.970] | 0.227 [0.161, 0.293] | 0.589 [0.506, 0.662] | 10.070 [8.256, 11.826] | 0.273 [0.250, 0.297] | 0.142 [0.120, 0.162] |
| NoHistory_IPPO | 8.010 [6.807, 9.300] | 0.161 [0.108, 0.216] | 0.531 [0.459, 0.596] | 8.884 [7.385, 10.323] | 0.258 [0.233, 0.283] | 0.127 [0.107, 0.147] |
| NoHistory_MAPPO | 8.101 [6.928, 9.371] | 0.168 [0.115, 0.223] | 0.532 [0.461, 0.595] | 9.028 [7.493, 10.486] | 0.262 [0.240, 0.286] | 0.128 [0.110, 0.146] |
| adapted_lin2026 | 7.051 [6.105, 8.128] | 0.226 [0.156, 0.297] | 0.407 [0.368, 0.442] | 7.234 [6.241, 8.251] | 0.397 [0.329, 0.475] | 0.190 [0.174, 0.207] |
| adapted_drdppo | 9.002 [7.925, 10.261] | 0.077 [0.032, 0.129] | 0.606 [0.590, 0.621] | 4.570 [3.971, 5.239] | 0.241 [0.216, 0.268] | 0.231 [0.198, 0.267] |
| adapted_d3o_iiot_v2_1 | 7.070 [6.176, 7.910] | 0.023 [0.016, 0.032] | 0.520 [0.450, 0.585] | 8.498 [6.980, 10.021] | 0.404 [0.308, 0.511] | 0.159 [0.140, 0.179] |
| adapted_asd_tgxai | 6.131 [5.378, 6.871] | 0.196 [0.135, 0.263] | 0.395 [0.352, 0.435] | 8.475 [7.211, 9.671] | 0.351 [0.304, 0.401] | 0.277 [0.253, 0.301] |

## Descriptive, no tests: IPPO arms and NoHistory_MAPPO minus each baseline (primary runs)

| Contrast | E1 diff | E1 CI | P1 diff | P1 CI |
|---|---|---|---|---|
| allpos_IPPO - adapted_lin2026 | +2.566 | [1.590, 3.493] | +0.013 | [-0.056, 0.081] |
| allpos_IPPO - adapted_drdppo | +0.616 | [-1.153, 2.288] | +0.162 | [0.097, 0.231] |
| allpos_IPPO - adapted_d3o_iiot_v2_1 | +2.547 | [1.472, 3.677] | +0.216 | [0.148, 0.284] |
| allpos_IPPO - adapted_asd_tgxai | +3.487 | [2.364, 4.641] | +0.043 | [-0.017, 0.106] |
| lstm_IPPO - adapted_lin2026 | +2.623 | [1.623, 3.546] | +0.022 | [-0.041, 0.084] |
| lstm_IPPO - adapted_drdppo | +0.672 | [-1.131, 2.360] | +0.171 | [0.106, 0.237] |
| lstm_IPPO - adapted_d3o_iiot_v2_1 | +2.603 | [1.550, 3.683] | +0.224 | [0.159, 0.288] |
| lstm_IPPO - adapted_asd_tgxai | +3.543 | [2.391, 4.693] | +0.052 | [-0.009, 0.114] |
| gru_IPPO - adapted_lin2026 | +2.403 | [1.520, 3.267] | +0.002 | [-0.062, 0.065] |
| gru_IPPO - adapted_drdppo | +0.452 | [-1.257, 2.055] | +0.150 | [0.091, 0.214] |
| gru_IPPO - adapted_d3o_iiot_v2_1 | +2.384 | [1.422, 3.376] | +0.204 | [0.142, 0.265] |
| gru_IPPO - adapted_asd_tgxai | +3.323 | [2.261, 4.393] | +0.031 | [-0.035, 0.098] |
| NoHistory_IPPO - adapted_lin2026 | +0.959 | [0.262, 1.635] | -0.065 | [-0.137, 0.010] |
| NoHistory_IPPO - adapted_drdppo | -0.992 | [-2.416, 0.306] | +0.084 | [0.047, 0.123] |
| NoHistory_IPPO - adapted_d3o_iiot_v2_1 | +0.939 | [0.238, 1.711] | +0.137 | [0.087, 0.190] |
| NoHistory_IPPO - adapted_asd_tgxai | +1.879 | [0.942, 2.888] | -0.036 | [-0.104, 0.039] |
| NoHistory_MAPPO - adapted_lin2026 | +1.050 | [0.376, 1.700] | -0.058 | [-0.127, 0.013] |
| NoHistory_MAPPO - adapted_drdppo | -0.901 | [-2.299, 0.384] | +0.091 | [0.053, 0.133] |
| NoHistory_MAPPO - adapted_d3o_iiot_v2_1 | +1.031 | [0.348, 1.752] | +0.144 | [0.094, 0.197] |
| NoHistory_MAPPO - adapted_asd_tgxai | +1.970 | [1.088, 2.929] | -0.028 | [-0.100, 0.048] |

## Descriptive, no tests: unseen-scenario folds

| Contrast | E1 diff | E1 CI | P1 diff | P1 CI | Runs |
|---|---|---|---|---|---|
| allpos_MAPPO - adapted_lin2026 | -1.817 | [-3.414, -0.402] | -0.043 | [-0.082, -0.011] | 13 |
| allpos_MAPPO - adapted_drdppo | +2.097 | [1.576, 2.578] | -0.007 | [-0.018, 0.000] | 13 |
| allpos_MAPPO - adapted_d3o_iiot_v2_1 | -0.286 | [-1.420, 0.760] | -0.005 | [-0.008, -0.002] | 13 |
| allpos_MAPPO - adapted_asd_tgxai | +1.526 | [1.023, 1.987] | -0.005 | [-0.012, 0.000] | 13 |
| lstm_MAPPO - adapted_lin2026 | -1.163 | [-2.322, -0.148] | -0.024 | [-0.045, -0.006] | 13 |
| lstm_MAPPO - adapted_drdppo | +2.750 | [1.983, 3.539] | +0.012 | [-0.008, 0.033] | 13 |
| lstm_MAPPO - adapted_d3o_iiot_v2_1 | +0.368 | [-0.354, 1.065] | +0.015 | [0.002, 0.030] | 13 |
| lstm_MAPPO - adapted_asd_tgxai | +2.180 | [1.477, 2.871] | +0.015 | [-0.004, 0.034] | 13 |
| gru_MAPPO - adapted_lin2026 | -1.103 | [-2.184, -0.184] | -0.025 | [-0.048, -0.007] | 13 |
| gru_MAPPO - adapted_drdppo | +2.810 | [1.931, 3.727] | +0.011 | [-0.008, 0.031] | 13 |
| gru_MAPPO - adapted_d3o_iiot_v2_1 | +0.428 | [-0.205, 1.034] | +0.013 | [0.001, 0.027] | 13 |
| gru_MAPPO - adapted_asd_tgxai | +2.240 | [1.453, 3.053] | +0.013 | [-0.004, 0.032] | 13 |

## Robustness (descriptive): sign of the E1 difference per seed

| Contrast | Seeds with EEMARL higher | Lowest seed diff | Highest seed diff |
|---|---|---|---|
| allpos_MAPPO - adapted_lin2026 | 9 of 10 | -0.226 | +3.588 |
| allpos_MAPPO - adapted_drdppo | 3 of 10 | -0.503 | +1.178 |
| allpos_MAPPO - adapted_d3o_iiot_v2_1 | 10 of 10 | +1.364 | +3.164 |
| allpos_MAPPO - adapted_asd_tgxai | 10 of 10 | +2.091 | +4.012 |
| lstm_MAPPO - adapted_lin2026 | 10 of 10 | +0.521 | +3.695 |
| lstm_MAPPO - adapted_drdppo | 7 of 10 | -0.374 | +2.091 |
| lstm_MAPPO - adapted_d3o_iiot_v2_1 | 10 of 10 | +1.652 | +3.576 |
| lstm_MAPPO - adapted_asd_tgxai | 10 of 10 | +2.669 | +4.583 |
| gru_MAPPO - adapted_lin2026 | 10 of 10 | +0.255 | +4.026 |
| gru_MAPPO - adapted_drdppo | 5 of 10 | -0.416 | +1.616 |
| gru_MAPPO - adapted_d3o_iiot_v2_1 | 10 of 10 | +1.393 | +3.602 |
| gru_MAPPO - adapted_asd_tgxai | 10 of 10 | +2.326 | +4.450 |

Checks: 3840 traces hash-checked and replayed (2002742 steps), same episodes as EEMARL's allpos_MAPPO in every cell; sealed-record E1 matched for 1280 baseline test cells.
