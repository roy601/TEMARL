# EEMARL v3 Stage 2 gate (development data)

Development data only: the select runs of MF1, MF4 (CAM-LDS) and CL1, CL4 (CasinoLimit), on the Stage 1 score bundles (seeds 10–19 × 240 bundles), paired by seed. Encoder v3 is trained on each fold's training runs only. No evaluation run was read. Gate: PLAN.md section 5.2.

| Part | Test | Result | Verdict |
|---|---|---|---|
| G1 | camlds: joint:predicted − joint:lookup ≥ +1 E1 | +1.36 [1.25, 1.47] (independent: +0.77 [0.62, 0.92]) | **PASS** |
| G1 | cl_privesc: joint:predicted − joint:lookup ≥ +1 E1 | +0.41 [0.29, 0.52] (independent: +1.15 [1.05, 1.26]) | **FAIL** |
| G2 | cl_privesc: best predicted rule (joint:predicted_sum+low) ≥ best other deployable rule (fixed_1) on E1 | +0.03 [-0.00, 0.06] | **PASS** |
| G3 | camlds MF1: held-out-scenario best-response accuracy, encoder > repeat_previous | 0.443 vs 0.615 (lookup 0.377; 668 commands) | **FAIL** |
| G3 | camlds MF4: held-out-scenario best-response accuracy, encoder > repeat_previous | 0.497 vs 0.611 (lookup 0.372; 674 commands) | **FAIL** |
| G4 | ECE on candidates ≤ 0.15 | camlds MF1 0.072, camlds MF4 0.058, casinolimit CL1 0.059, casinolimit CL4 0.052 | **PASS** |

Overall: G1 FAIL, G2 PASS, G3 FAIL, G4 PASS.

G2 on every endpoint (best predicted rule − best other deployable rule, CasinoLimit privesc): E1 +0.029 [-0.004, 0.062]; P1 +0.000 [-0.000, 0.000]; depth +0.031 [0.024, 0.039]; cost_per_engaged +0.073 [0.071, 0.074].

## Levels (mean of the development-fold levels)

### camlds

| Rule | E1 | P1 | depth | cost/engaged |
|---|---|---|---|---|
| fixed_2 | 4.64 | 0.004 | 3.35 | 2.054 |
| independent:allowed | 6.93 | 0.024 | 3.87 | 0.801 |
| independent:lookup | 8.29 | 0.188 | 4.68 | 0.802 |
| independent:lookup_burn | 8.35 | 0.187 | 4.58 | 0.693 |
| independent:lookup_sum | 8.09 | 0.187 | 4.74 | 0.807 |
| independent:lookup2 | 8.31 | 0.179 | 4.99 | 0.755 |
| independent:lookup2_burn | 8.34 | 0.166 | 4.78 | 0.625 |
| independent:lookup2_sum | 8.05 | 0.168 | 5.02 | 0.761 |
| independent:predicted | 9.07 | 0.213 | 7.57 | 0.683 |
| independent:predicted_burn | 8.95 | 0.216 | 7.27 | 0.555 |
| independent:predicted_sum | 8.84 | 0.194 | 7.63 | 0.681 |
| independent:tech | 10.73 | 0.230 | 8.27 | 0.575 |
| joint:allowed | 7.56 | 0.025 | 4.60 | 0.817 |
| joint:lookup | 9.02 | 0.185 | 5.34 | 0.770 |
| joint:lookup_burn | 8.95 | 0.185 | 5.14 | 0.699 |
| joint:lookup_sum | 8.96 | 0.187 | 5.53 | 0.768 |
| joint:lookup2 | 9.64 | 0.210 | 6.22 | 0.712 |
| joint:lookup2_burn | 9.45 | 0.198 | 5.86 | 0.656 |
| joint:lookup2_sum | 9.62 | 0.200 | 6.43 | 0.706 |
| joint:predicted | 10.38 | 0.273 | 8.23 | 0.657 |
| joint:predicted_burn | 10.09 | 0.253 | 7.98 | 0.597 |
| joint:predicted_sum | 10.20 | 0.251 | 8.39 | 0.656 |
| joint:tech | 12.76 | 0.316 | 9.85 | 0.552 |
| independent:lookup+low | 8.65 | 0.187 | 4.96 | 1.065 |
| independent:lookup_burn+low | 8.97 | 0.199 | 5.07 | 0.965 |
| independent:lookup_sum+low | 8.42 | 0.186 | 4.99 | 1.080 |
| independent:lookup2+low | 8.63 | 0.178 | 5.24 | 1.024 |
| independent:lookup2_burn+low | 8.94 | 0.180 | 5.27 | 0.909 |
| independent:lookup2_sum+low | 8.35 | 0.167 | 5.24 | 1.041 |
| independent:predicted+low | 9.46 | 0.214 | 7.87 | 0.926 |
| independent:predicted_burn+low | 9.62 | 0.231 | 7.80 | 0.827 |
| independent:predicted_sum+low | 9.20 | 0.194 | 7.89 | 0.933 |
| joint:lookup+low | 9.37 | 0.184 | 5.62 | 1.012 |
| joint:lookup_burn+low | 9.51 | 0.197 | 5.61 | 0.945 |
| joint:lookup_sum+low | 9.31 | 0.185 | 5.80 | 1.010 |
| joint:lookup2+low | 10.03 | 0.207 | 6.48 | 0.934 |
| joint:lookup2_burn+low | 10.07 | 0.211 | 6.32 | 0.882 |
| joint:lookup2_sum+low | 10.00 | 0.198 | 6.68 | 0.927 |
| joint:predicted+low | 10.90 | 0.272 | 8.61 | 0.854 |
| joint:predicted_burn+low | 10.90 | 0.266 | 8.59 | 0.801 |
| joint:predicted_sum+low | 10.70 | 0.249 | 8.73 | 0.856 |
| learner IPPO_CF_strict C10 | 10.71 | 0.345 | 8.08 | 0.810 |
| learner MAPPO_CF_silent C10 | 11.05 | 0.376 | 8.84 | 0.714 |
| learner strict_IPPO C00 | 10.54 | 0.313 | 6.95 | 0.713 |

best_fixed fixed_2; best deployable joint:predicted+low.

### cl_privesc

| Rule | E1 | P1 | depth | cost/engaged |
|---|---|---|---|---|
| fixed_1 | 18.68 | 0.011 | 7.44 | 0.734 |
| independent:allowed | 10.79 | 0.005 | 5.95 | 0.618 |
| independent:lookup | 14.38 | 0.006 | 6.77 | 0.321 |
| independent:lookup_burn | 14.08 | 0.006 | 6.67 | 0.132 |
| independent:lookup_sum | 15.75 | 0.006 | 7.01 | 0.287 |
| independent:lookup2 | 12.09 | 0.005 | 6.23 | 0.434 |
| independent:lookup2_burn | 12.24 | 0.005 | 6.22 | 0.161 |
| independent:lookup2_sum | 14.69 | 0.006 | 6.78 | 0.336 |
| independent:predicted | 15.53 | 0.006 | 6.93 | 0.280 |
| independent:predicted_burn | 15.15 | 0.006 | 6.82 | 0.128 |
| independent:predicted_sum | 17.11 | 0.006 | 7.24 | 0.252 |
| independent:tech | 11.90 | 0.014 | 6.46 | 0.585 |
| joint:allowed | 14.83 | 0.059 | 7.09 | 0.768 |
| joint:lookup | 16.72 | 0.034 | 7.32 | 0.458 |
| joint:lookup_burn | 16.07 | 0.034 | 7.18 | 0.194 |
| joint:lookup_sum | 17.34 | 0.018 | 7.38 | 0.410 |
| joint:lookup2 | 15.55 | 0.035 | 7.11 | 0.589 |
| joint:lookup2_burn | 15.01 | 0.035 | 6.99 | 0.258 |
| joint:lookup2_sum | 16.92 | 0.015 | 7.31 | 0.485 |
| joint:predicted | 17.13 | 0.007 | 7.29 | 0.374 |
| joint:predicted_burn | 16.47 | 0.007 | 7.15 | 0.167 |
| joint:predicted_sum | 17.70 | 0.007 | 7.37 | 0.336 |
| joint:tech | 19.97 | 0.139 | 8.45 | 0.608 |
| independent:lookup+low | 15.25 | 0.010 | 6.88 | 0.928 |
| independent:lookup_burn+low | 15.85 | 0.010 | 6.97 | 0.876 |
| independent:lookup_sum+low | 16.67 | 0.010 | 7.12 | 0.840 |
| independent:lookup2+low | 12.87 | 0.009 | 6.35 | 1.142 |
| independent:lookup2_burn+low | 13.87 | 0.009 | 6.54 | 1.018 |
| independent:lookup2_sum+low | 15.55 | 0.010 | 6.90 | 0.926 |
| independent:predicted+low | 16.45 | 0.011 | 7.03 | 0.839 |
| independent:predicted_burn+low | 16.93 | 0.011 | 7.10 | 0.812 |
| independent:predicted_sum+low | 18.09 | 0.011 | 7.34 | 0.762 |
| joint:lookup+low | 17.74 | 0.038 | 7.41 | 0.929 |
| joint:lookup_burn+low | 17.96 | 0.038 | 7.43 | 0.809 |
| joint:lookup_sum+low | 18.38 | 0.022 | 7.47 | 0.873 |
| joint:lookup2+low | 16.55 | 0.038 | 7.22 | 1.073 |
| joint:lookup2_burn+low | 16.91 | 0.039 | 7.27 | 0.899 |
| joint:lookup2_sum+low | 17.96 | 0.019 | 7.42 | 0.946 |
| joint:predicted+low | 18.14 | 0.012 | 7.40 | 0.851 |
| joint:predicted_burn+low | 18.30 | 0.011 | 7.41 | 0.777 |
| joint:predicted_sum+low | 18.71 | 0.011 | 7.47 | 0.807 |

best_fixed fixed_1; best deployable joint:predicted_sum+low.

## Contrasts (paired, mean of fold means, 95% interval)

### camlds

| Contrast | E1 | P1 | depth | cost/engaged |
|---|---|---|---|---|
| joint:predicted - joint:lookup2 | +0.73 [0.61, 0.86] | +0.063 [0.053, 0.072] | +2.010 [1.913, 2.108] | -0.054 [-0.061, -0.047] |
| independent:predicted - independent:lookup2 | +0.75 [0.59, 0.92] | +0.034 [0.026, 0.042] | +2.583 [2.501, 2.664] | -0.072 [-0.084, -0.060] |
| joint:lookup2 - joint:lookup | +0.62 [0.58, 0.67] | +0.025 [0.021, 0.028] | +0.873 [0.837, 0.910] | -0.059 [-0.061, -0.056] |
| joint:tech - joint:predicted | +2.39 [2.23, 2.54] | +0.043 [0.035, 0.051] | +1.625 [1.521, 1.729] | -0.106 [-0.112, -0.099] |
| joint:predicted_sum+low - joint:lookup_sum+low | +1.39 [1.28, 1.50] | +0.064 [0.054, 0.074] | +2.923 [2.844, 3.001] | -0.154 [-0.162, -0.145] |
| joint:predicted_burn+low - joint:lookup_burn+low | +1.39 [1.28, 1.50] | +0.070 [0.061, 0.079] | +2.986 [2.899, 3.074] | -0.143 [-0.149, -0.138] |
| joint:predicted_sum+low - joint:lookup2_sum+low | +0.69 [0.57, 0.81] | +0.051 [0.042, 0.060] | +2.043 [1.956, 2.129] | -0.071 [-0.080, -0.062] |
| joint:predicted+low - joint:lookup+low | +1.53 [1.41, 1.66] | +0.088 [0.079, 0.098] | +2.981 [2.889, 3.073] | -0.157 [-0.167, -0.148] |

### cl_privesc

| Contrast | E1 | P1 | depth | cost/engaged |
|---|---|---|---|---|
| joint:predicted - joint:lookup2 | +1.58 [1.47, 1.68] | -0.028 [-0.031, -0.025] | +0.187 [0.157, 0.217] | -0.215 [-0.218, -0.213] |
| independent:predicted - independent:lookup2 | +3.44 [3.30, 3.58] | +0.001 [0.000, 0.002] | +0.701 [0.664, 0.737] | -0.154 [-0.158, -0.149] |
| joint:lookup2 - joint:lookup | -1.17 [-1.29, -1.05] | +0.001 [-0.001, 0.003] | -0.212 [-0.237, -0.188] | +0.131 [0.126, 0.135] |
| joint:tech - joint:predicted | +2.84 [2.54, 3.13] | +0.132 [0.124, 0.141] | +1.162 [1.104, 1.219] | +0.234 [0.227, 0.241] |
| joint:predicted_sum+low - joint:lookup_sum+low | +0.34 [0.27, 0.40] | -0.011 [-0.013, -0.009] | -0.001 [-0.013, 0.011] | -0.066 [-0.070, -0.063] |
| joint:predicted_burn+low - joint:lookup_burn+low | +0.34 [0.26, 0.42] | -0.026 [-0.029, -0.024] | -0.024 [-0.041, -0.007] | -0.033 [-0.036, -0.029] |
| joint:predicted_sum+low - joint:lookup2_sum+low | +0.75 [0.64, 0.87] | -0.008 [-0.010, -0.006] | +0.053 [0.029, 0.076] | -0.140 [-0.146, -0.134] |
| joint:predicted+low - joint:lookup+low | +0.40 [0.31, 0.49] | -0.026 [-0.029, -0.024] | -0.012 [-0.033, 0.009] | -0.078 [-0.084, -0.072] |

## Regression against Stage 1

- camlds: 440 identical rule summaries, 0 different
- cl_privesc: 440 identical rule summaries, 0 different

Encoder weights: camlds: MF1 `269097d26044`, MF4 `029aaf06e88e`; cl_privesc: CL1 `99a3fe8c5228`, CL4 `931e1f985e78`

- script `1da955edc696d630`; written 2026-12-26T12:06:02
