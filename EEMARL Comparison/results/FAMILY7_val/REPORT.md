# Family 7: EEMARL vs adapted baselines (VALIDATION dry run: pipeline check only; validation runs can recur across folds)

Each contrast is EEMARL arm minus adapted baseline, paired by attack run (seeds and repeats pooled per run). Primary: the variant-held-out runs. CI = unadjusted paired bootstrap 95 %; p = two-sided Wilcoxon; Holm over the 24 contrasts. '+ / - / =' = runs where EEMARL is higher / lower / tied. A contrast without a shown difference is not evidence of equivalence.

## Confirmatory (24 contrasts, one Holm family)

| EEMARL arm | Baseline | Outcome | Diff | 95 % CI | p | Holm p | + / - / = | Scenario-balanced | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| allpos_MAPPO | adapted_lin2026 | E1 | +0.825 | [-0.583, 2.186] | 0.4375 | 1.0000 | 3 / 3 / 0 | +0.825 | no difference shown |
| allpos_MAPPO | adapted_lin2026 | P1 | -0.050 | [-0.214, 0.119] | 0.4375 | 1.0000 | 1 / 4 / 1 | -0.050 | no difference shown |
| allpos_MAPPO | adapted_drdppo | E1 | -2.752 | [-6.644, 1.235] | 0.3125 | 1.0000 | 2 / 4 / 0 | -2.752 | no difference shown |
| allpos_MAPPO | adapted_drdppo | P1 | +0.030 | [-0.095, 0.156] | 0.8750 | 1.0000 | 2 / 2 / 2 | +0.030 | no difference shown |
| allpos_MAPPO | adapted_d3o_iiot_v2_1 | E1 | +0.491 | [-1.067, 2.019] | 0.6875 | 1.0000 | 3 / 3 / 0 | +0.491 | no difference shown |
| allpos_MAPPO | adapted_d3o_iiot_v2_1 | P1 | +0.114 | [0.001, 0.239] | 0.3125 | 1.0000 | 3 / 2 / 1 | +0.114 | no difference shown |
| allpos_MAPPO | adapted_asd_tgxai | E1 | +1.977 | [-0.786, 4.658] | 0.3125 | 1.0000 | 4 / 2 / 0 | +1.977 | no difference shown |
| allpos_MAPPO | adapted_asd_tgxai | P1 | +0.002 | [-0.152, 0.168] | 1.0000 | 1.0000 | 2 / 3 / 1 | +0.002 | no difference shown |
| lstm_MAPPO | adapted_lin2026 | E1 | +1.022 | [-0.427, 2.383] | 0.3125 | 1.0000 | 4 / 2 / 0 | +1.022 | no difference shown |
| lstm_MAPPO | adapted_lin2026 | P1 | -0.040 | [-0.198, 0.129] | 0.6250 | 1.0000 | 1 / 4 / 1 | -0.040 | no difference shown |
| lstm_MAPPO | adapted_drdppo | E1 | -2.555 | [-6.401, 1.300] | 0.3125 | 1.0000 | 2 / 4 / 0 | -2.555 | no difference shown |
| lstm_MAPPO | adapted_drdppo | P1 | +0.039 | [-0.090, 0.172] | 0.6250 | 1.0000 | 3 / 1 / 2 | +0.039 | no difference shown |
| lstm_MAPPO | adapted_d3o_iiot_v2_1 | E1 | +0.688 | [-0.701, 2.146] | 0.4375 | 1.0000 | 3 / 3 / 0 | +0.688 | no difference shown |
| lstm_MAPPO | adapted_d3o_iiot_v2_1 | P1 | +0.123 | [0.005, 0.259] | 0.4375 | 1.0000 | 3 / 3 / 0 | +0.123 | no difference shown |
| lstm_MAPPO | adapted_asd_tgxai | E1 | +2.173 | [-0.465, 4.811] | 0.1562 | 1.0000 | 4 / 2 / 0 | +2.173 | no difference shown |
| lstm_MAPPO | adapted_asd_tgxai | P1 | +0.012 | [-0.148, 0.183] | 1.0000 | 1.0000 | 3 / 3 / 0 | +0.012 | no difference shown |
| gru_MAPPO | adapted_lin2026 | E1 | +0.778 | [-0.652, 2.210] | 0.4375 | 1.0000 | 3 / 3 / 0 | +0.778 | no difference shown |
| gru_MAPPO | adapted_lin2026 | P1 | -0.047 | [-0.216, 0.126] | 0.4375 | 1.0000 | 1 / 4 / 1 | -0.047 | no difference shown |
| gru_MAPPO | adapted_drdppo | E1 | -2.799 | [-6.537, 1.120] | 0.4375 | 1.0000 | 2 / 4 / 0 | -2.799 | no difference shown |
| gru_MAPPO | adapted_drdppo | P1 | +0.033 | [-0.099, 0.169] | 0.7500 | 1.0000 | 2 / 1 / 3 | +0.033 | no difference shown |
| gru_MAPPO | adapted_d3o_iiot_v2_1 | E1 | +0.444 | [-1.109, 2.003] | 0.6875 | 1.0000 | 3 / 3 / 0 | +0.444 | no difference shown |
| gru_MAPPO | adapted_d3o_iiot_v2_1 | P1 | +0.116 | [-0.002, 0.249] | 0.4375 | 1.0000 | 3 / 3 / 0 | +0.116 | no difference shown |
| gru_MAPPO | adapted_asd_tgxai | E1 | +1.929 | [-0.892, 4.511] | 0.2188 | 1.0000 | 4 / 2 / 0 | +1.929 | no difference shown |
| gru_MAPPO | adapted_asd_tgxai | P1 | +0.005 | [-0.154, 0.175] | 0.8438 | 1.0000 | 2 / 4 / 0 | +0.005 | no difference shown |

## Levels (primary runs; mean over runs, bootstrap 95 % CI)

| Arm / baseline | E1 | P1 | Response hit rate | Distinct techniques | Exposure | Normalised cost |
|---|---|---|---|---|---|---|
| allpos_MAPPO | 7.546 [5.157, 9.761] | 0.143 [0.034, 0.270] | 0.494 [0.304, 0.682] | 7.081 [3.760, 10.510] | 0.261 [0.209, 0.308] | 0.129 [0.072, 0.184] |
| lstm_MAPPO | 7.743 [5.479, 9.914] | 0.152 [0.037, 0.284] | 0.502 [0.316, 0.680] | 7.047 [3.697, 10.557] | 0.260 [0.214, 0.303] | 0.131 [0.077, 0.186] |
| gru_MAPPO | 7.499 [5.146, 9.685] | 0.145 [0.031, 0.275] | 0.489 [0.299, 0.669] | 7.049 [3.693, 10.590] | 0.260 [0.206, 0.306] | 0.126 [0.069, 0.182] |
| allpos_IPPO | 7.549 [5.485, 9.525] | 0.137 [0.019, 0.266] | 0.494 [0.313, 0.670] | 7.149 [3.917, 10.565] | 0.261 [0.212, 0.309] | 0.129 [0.079, 0.179] |
| lstm_IPPO | 7.341 [5.240, 9.352] | 0.140 [0.033, 0.263] | 0.485 [0.299, 0.667] | 7.017 [3.706, 10.474] | 0.260 [0.208, 0.308] | 0.124 [0.072, 0.175] |
| gru_IPPO | 7.662 [5.512, 9.657] | 0.149 [0.037, 0.281] | 0.497 [0.309, 0.680] | 7.187 [3.886, 10.625] | 0.261 [0.209, 0.312] | 0.129 [0.076, 0.180] |
| NoHistory_IPPO | 6.740 [4.970, 8.392] | 0.121 [0.020, 0.250] | 0.455 [0.292, 0.615] | 6.534 [3.744, 9.384] | 0.251 [0.203, 0.301] | 0.122 [0.072, 0.174] |
| NoHistory_MAPPO | 6.944 [5.425, 8.342] | 0.127 [0.027, 0.252] | 0.461 [0.306, 0.611] | 6.743 [3.867, 9.736] | 0.260 [0.212, 0.304] | 0.126 [0.082, 0.173] |
| adapted_lin2026 | 6.721 [5.167, 8.098] | 0.192 [0.023, 0.368] | 0.364 [0.268, 0.456] | 6.378 [4.294, 8.821] | 0.512 [0.348, 0.682] | 0.232 [0.198, 0.267] |
| adapted_drdppo | 10.298 [8.164, 12.409] | 0.113 [0.003, 0.244] | 0.623 [0.595, 0.651] | 5.476 [3.815, 7.334] | 0.248 [0.186, 0.301] | 0.290 [0.213, 0.366] |
| adapted_d3o_iiot_v2_1 | 7.055 [6.048, 8.026] | 0.029 [0.021, 0.040] | 0.476 [0.325, 0.619] | 6.824 [4.147, 9.577] | 0.513 [0.277, 0.758] | 0.211 [0.155, 0.267] |
| adapted_asd_tgxai | 5.570 [4.671, 6.257] | 0.140 [0.069, 0.209] | 0.343 [0.259, 0.431] | 6.823 [4.542, 9.175] | 0.373 [0.275, 0.478] | 0.280 [0.257, 0.304] |

## Descriptive, no tests: IPPO arms and NoHistory_MAPPO minus each baseline (primary runs)

| Contrast | E1 diff | E1 CI | P1 diff | P1 CI |
|---|---|---|---|---|
| allpos_IPPO - adapted_lin2026 | +0.829 | [-0.383, 2.151] | -0.055 | [-0.238, 0.128] |
| allpos_IPPO - adapted_drdppo | -2.749 | [-6.424, 1.091] | +0.024 | [-0.107, 0.162] |
| allpos_IPPO - adapted_d3o_iiot_v2_1 | +0.494 | [-0.826, 1.947] | +0.108 | [-0.009, 0.239] |
| allpos_IPPO - adapted_asd_tgxai | +1.980 | [-0.520, 4.366] | -0.003 | [-0.163, 0.175] |
| lstm_IPPO - adapted_lin2026 | +0.620 | [-0.599, 1.918] | -0.052 | [-0.219, 0.115] |
| lstm_IPPO - adapted_drdppo | -2.957 | [-6.711, 0.942] | +0.027 | [-0.094, 0.152] |
| lstm_IPPO - adapted_d3o_iiot_v2_1 | +0.286 | [-1.065, 1.686] | +0.111 | [0.000, 0.233] |
| lstm_IPPO - adapted_asd_tgxai | +1.771 | [-0.703, 4.155] | -0.000 | [-0.152, 0.164] |
| gru_IPPO - adapted_lin2026 | +0.941 | [-0.373, 2.218] | -0.043 | [-0.203, 0.127] |
| gru_IPPO - adapted_drdppo | -2.636 | [-6.274, 1.279] | +0.037 | [-0.088, 0.163] |
| gru_IPPO - adapted_d3o_iiot_v2_1 | +0.607 | [-0.861, 2.040] | +0.120 | [0.005, 0.252] |
| gru_IPPO - adapted_asd_tgxai | +2.092 | [-0.514, 4.491] | +0.009 | [-0.148, 0.180] |
| NoHistory_IPPO - adapted_lin2026 | +0.019 | [-0.886, 0.793] | -0.071 | [-0.270, 0.117] |
| NoHistory_IPPO - adapted_drdppo | -3.558 | [-6.863, -0.253] | +0.008 | [-0.103, 0.108] |
| NoHistory_IPPO - adapted_d3o_iiot_v2_1 | -0.315 | [-1.189, 0.574] | +0.092 | [-0.010, 0.220] |
| NoHistory_IPPO - adapted_asd_tgxai | +1.171 | [-0.959, 3.290] | -0.019 | [-0.165, 0.164] |
| NoHistory_MAPPO - adapted_lin2026 | +0.224 | [-0.646, 0.923] | -0.065 | [-0.250, 0.113] |
| NoHistory_MAPPO - adapted_drdppo | -3.353 | [-6.524, -0.151] | +0.015 | [-0.096, 0.120] |
| NoHistory_MAPPO - adapted_d3o_iiot_v2_1 | -0.110 | [-0.843, 0.611] | +0.098 | [-0.005, 0.219] |
| NoHistory_MAPPO - adapted_asd_tgxai | +1.375 | [-0.493, 3.240] | -0.013 | [-0.158, 0.160] |

## Descriptive, no tests: unseen-scenario folds

| Contrast | E1 diff | E1 CI | P1 diff | P1 CI | Runs |
|---|---|---|---|---|---|
| allpos_MAPPO - adapted_lin2026 | +2.823 | [1.210, 4.436] | +0.009 | [-0.051, 0.077] | 4 |
| allpos_MAPPO - adapted_drdppo | +0.640 | [-1.204, 2.890] | +0.048 | [-0.081, 0.221] | 4 |
| allpos_MAPPO - adapted_d3o_iiot_v2_1 | +2.270 | [1.115, 3.426] | +0.084 | [-0.035, 0.203] | 4 |
| allpos_MAPPO - adapted_asd_tgxai | +3.897 | [2.164, 5.314] | +0.034 | [-0.073, 0.140] | 4 |
| lstm_MAPPO - adapted_lin2026 | +2.695 | [0.946, 4.490] | -0.020 | [-0.091, 0.030] | 4 |
| lstm_MAPPO - adapted_drdppo | +0.512 | [-1.328, 2.610] | +0.019 | [-0.128, 0.181] | 4 |
| lstm_MAPPO - adapted_d3o_iiot_v2_1 | +2.143 | [0.851, 3.434] | +0.055 | [-0.035, 0.162] | 4 |
| lstm_MAPPO - adapted_asd_tgxai | +3.770 | [2.024, 4.802] | +0.005 | [-0.073, 0.083] | 4 |
| gru_MAPPO - adapted_lin2026 | +3.448 | [1.423, 5.474] | +0.023 | [-0.009, 0.078] | 4 |
| gru_MAPPO - adapted_drdppo | +1.265 | [-0.584, 3.781] | +0.062 | [-0.080, 0.263] | 4 |
| gru_MAPPO - adapted_d3o_iiot_v2_1 | +2.896 | [1.327, 4.464] | +0.098 | [-0.035, 0.243] | 4 |
| gru_MAPPO - adapted_asd_tgxai | +4.523 | [2.309, 5.925] | +0.048 | [-0.073, 0.169] | 4 |

## Robustness (descriptive): sign of the E1 difference per seed

| Contrast | Seeds with EEMARL higher | Lowest seed diff | Highest seed diff |
|---|---|---|---|
| allpos_MAPPO - adapted_lin2026 | 9 of 10 | -0.897 | +2.155 |
| allpos_MAPPO - adapted_drdppo | 0 of 10 | -3.380 | -1.892 |
| allpos_MAPPO - adapted_d3o_iiot_v2_1 | 7 of 10 | -0.509 | +1.580 |
| allpos_MAPPO - adapted_asd_tgxai | 10 of 10 | +1.197 | +3.120 |
| lstm_MAPPO - adapted_lin2026 | 10 of 10 | +0.007 | +1.715 |
| lstm_MAPPO - adapted_drdppo | 0 of 10 | -3.483 | -1.263 |
| lstm_MAPPO - adapted_d3o_iiot_v2_1 | 8 of 10 | -0.186 | +1.569 |
| lstm_MAPPO - adapted_asd_tgxai | 10 of 10 | +1.102 | +3.041 |
| gru_MAPPO - adapted_lin2026 | 8 of 10 | -1.299 | +2.233 |
| gru_MAPPO - adapted_drdppo | 0 of 10 | -3.669 | -1.762 |
| gru_MAPPO - adapted_d3o_iiot_v2_1 | 9 of 10 | -0.911 | +1.433 |
| gru_MAPPO - adapted_asd_tgxai | 10 of 10 | +0.795 | +3.465 |

Checks: 3840 traces hash-checked and replayed (1713534 steps), same episodes as EEMARL's allpos_MAPPO in every cell; sealed-record E1 matched for 0 baseline test cells.
