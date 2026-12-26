# EEMARL v3 Stage 2 gate (development data)

Development data only: the select runs of MF1, MF4 (CAM-LDS) and CL1, CL4 (CasinoLimit), on the Stage 1 score bundles (seeds 10–19 × 240 bundles), paired by seed. Encoder v3 is trained on each fold's training runs only. No evaluation run was read. Gate: PLAN.md section 5.2.

| Part | Test | Result | Verdict |
|---|---|---|---|
| G1 | camlds: joint:predicted − joint:lookup ≥ +1 E1 | +1.65 [1.56, 1.74] (independent: +1.47 [1.34, 1.60]) | **PASS** |
| G1 | cl_privesc: joint:predicted − joint:lookup ≥ +1 E1 | +0.56 [0.46, 0.67] (independent: +1.01 [0.90, 1.12]) | **FAIL** |
| G2 | cl_privesc: best predicted rule (joint:predicted_sum+low) ≥ best other deployable rule (fixed_1) on E1 | +0.14 [0.08, 0.20] | **PASS** |
| G3 | camlds MF1: held-out-scenario best-response accuracy, encoder > repeat_previous | 0.596 vs 0.615 (lookup 0.377; 668 commands) | **FAIL** |
| G3 | camlds MF4: held-out-scenario best-response accuracy, encoder > repeat_previous | 0.577 vs 0.611 (lookup 0.372; 674 commands) | **FAIL** |
| G4 | ECE on candidates ≤ 0.15 | camlds MF1 0.093, camlds MF4 0.104, casinolimit CL1 0.026, casinolimit CL4 0.020 | **PASS** |

Overall: G1 FAIL, G2 PASS, G3 FAIL, G4 PASS.

G2 on every endpoint (best predicted rule − best other deployable rule, CasinoLimit privesc): E1 +0.137 [0.078, 0.196]; P1 +0.001 [-0.000, 0.002]; depth +0.108 [0.096, 0.120]; cost_per_engaged +0.099 [0.096, 0.102].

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
| independent:predicted | 9.76 | 0.209 | 7.69 | 0.631 |
| independent:predicted_burn | 9.53 | 0.195 | 7.31 | 0.532 |
| independent:predicted_sum | 9.44 | 0.189 | 7.78 | 0.631 |
| independent:tech | 10.73 | 0.230 | 8.27 | 0.575 |
| joint:allowed | 7.56 | 0.025 | 4.60 | 0.817 |
| joint:lookup | 9.02 | 0.185 | 5.34 | 0.770 |
| joint:lookup_burn | 8.95 | 0.185 | 5.14 | 0.699 |
| joint:lookup_sum | 8.96 | 0.187 | 5.53 | 0.768 |
| joint:lookup2 | 9.64 | 0.210 | 6.22 | 0.712 |
| joint:lookup2_burn | 9.45 | 0.198 | 5.86 | 0.656 |
| joint:lookup2_sum | 9.62 | 0.200 | 6.43 | 0.706 |
| joint:predicted | 10.67 | 0.257 | 8.20 | 0.636 |
| joint:predicted_burn | 10.38 | 0.239 | 7.96 | 0.582 |
| joint:predicted_sum | 10.49 | 0.240 | 8.50 | 0.634 |
| joint:tech | 12.76 | 0.316 | 9.85 | 0.552 |
| independent:lookup+low | 8.65 | 0.187 | 4.96 | 1.065 |
| independent:lookup_burn+low | 8.97 | 0.199 | 5.07 | 0.965 |
| independent:lookup_sum+low | 8.42 | 0.186 | 4.99 | 1.080 |
| independent:lookup2+low | 8.63 | 0.178 | 5.24 | 1.024 |
| independent:lookup2_burn+low | 8.94 | 0.180 | 5.27 | 0.909 |
| independent:lookup2_sum+low | 8.35 | 0.167 | 5.24 | 1.041 |
| independent:predicted+low | 10.10 | 0.210 | 7.96 | 0.865 |
| independent:predicted_burn+low | 10.29 | 0.217 | 7.91 | 0.784 |
| independent:predicted_sum+low | 9.75 | 0.190 | 8.00 | 0.877 |
| joint:lookup+low | 9.37 | 0.184 | 5.62 | 1.012 |
| joint:lookup_burn+low | 9.51 | 0.197 | 5.61 | 0.945 |
| joint:lookup_sum+low | 9.31 | 0.185 | 5.80 | 1.010 |
| joint:lookup2+low | 10.03 | 0.207 | 6.48 | 0.934 |
| joint:lookup2_burn+low | 10.07 | 0.211 | 6.32 | 0.882 |
| joint:lookup2_sum+low | 10.00 | 0.198 | 6.68 | 0.927 |
| joint:predicted+low | 11.10 | 0.257 | 8.52 | 0.837 |
| joint:predicted_burn+low | 11.10 | 0.255 | 8.51 | 0.790 |
| joint:predicted_sum+low | 10.88 | 0.240 | 8.75 | 0.842 |
| learner IPPO_CF_strict C10 | 10.71 | 0.345 | 8.08 | 0.810 |
| learner MAPPO_CF_silent C10 | 11.05 | 0.376 | 8.84 | 0.714 |
| learner strict_IPPO C00 | 10.54 | 0.313 | 6.95 | 0.713 |

best_fixed fixed_2; best deployable joint:predicted_burn+low.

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
| independent:predicted | 15.39 | 0.007 | 6.95 | 0.294 |
| independent:predicted_burn | 15.09 | 0.007 | 6.85 | 0.130 |
| independent:predicted_sum | 16.93 | 0.007 | 7.23 | 0.263 |
| independent:tech | 11.90 | 0.014 | 6.46 | 0.585 |
| joint:allowed | 14.83 | 0.059 | 7.09 | 0.768 |
| joint:lookup | 16.72 | 0.034 | 7.32 | 0.458 |
| joint:lookup_burn | 16.07 | 0.034 | 7.18 | 0.194 |
| joint:lookup_sum | 17.34 | 0.018 | 7.38 | 0.410 |
| joint:lookup2 | 15.55 | 0.035 | 7.11 | 0.589 |
| joint:lookup2_burn | 15.01 | 0.035 | 6.99 | 0.258 |
| joint:lookup2_sum | 16.92 | 0.015 | 7.31 | 0.485 |
| joint:predicted | 17.29 | 0.009 | 7.37 | 0.414 |
| joint:predicted_burn | 16.64 | 0.009 | 7.23 | 0.183 |
| joint:predicted_sum | 17.83 | 0.008 | 7.44 | 0.373 |
| joint:tech | 19.97 | 0.139 | 8.45 | 0.608 |
| independent:lookup+low | 15.25 | 0.010 | 6.88 | 0.928 |
| independent:lookup_burn+low | 15.85 | 0.010 | 6.97 | 0.876 |
| independent:lookup_sum+low | 16.67 | 0.010 | 7.12 | 0.840 |
| independent:lookup2+low | 12.87 | 0.009 | 6.35 | 1.142 |
| independent:lookup2_burn+low | 13.87 | 0.009 | 6.54 | 1.018 |
| independent:lookup2_sum+low | 15.55 | 0.010 | 6.90 | 0.926 |
| independent:predicted+low | 16.31 | 0.011 | 7.05 | 0.858 |
| independent:predicted_burn+low | 16.86 | 0.011 | 7.13 | 0.820 |
| independent:predicted_sum+low | 17.91 | 0.011 | 7.34 | 0.778 |
| joint:lookup+low | 17.74 | 0.038 | 7.41 | 0.929 |
| joint:lookup_burn+low | 17.96 | 0.038 | 7.43 | 0.809 |
| joint:lookup_sum+low | 18.38 | 0.022 | 7.47 | 0.873 |
| joint:lookup2+low | 16.55 | 0.038 | 7.22 | 1.073 |
| joint:lookup2_burn+low | 16.91 | 0.039 | 7.27 | 0.899 |
| joint:lookup2_sum+low | 17.96 | 0.019 | 7.42 | 0.946 |
| joint:predicted+low | 18.26 | 0.013 | 7.48 | 0.879 |
| joint:predicted_burn+low | 18.42 | 0.013 | 7.50 | 0.784 |
| joint:predicted_sum+low | 18.82 | 0.012 | 7.55 | 0.833 |

best_fixed fixed_1; best deployable joint:predicted_sum+low.

### cl_none

| Rule | E1 | P1 | depth | cost/engaged |
|---|---|---|---|---|
| fixed_1 | 20.80 | - | 7.95 | 1.007 |
| independent:allowed | 11.22 | - | 6.12 | 0.978 |
| independent:lookup | 15.39 | - | 7.10 | 0.468 |
| independent:lookup_burn | 15.09 | - | 7.00 | 0.136 |
| independent:lookup_sum | 16.91 | - | 7.37 | 0.418 |
| independent:lookup2 | 12.80 | - | 6.53 | 0.630 |
| independent:lookup2_burn | 12.96 | - | 6.53 | 0.165 |
| independent:lookup2_sum | 15.60 | - | 7.13 | 0.495 |
| independent:predicted | 16.39 | - | 7.27 | 0.467 |
| independent:predicted_burn | 16.14 | - | 7.18 | 0.133 |
| independent:predicted_sum | 18.10 | - | 7.58 | 0.419 |
| independent:tech | 12.12 | - | 6.56 | 0.915 |
| joint:allowed | 16.27 | - | 7.53 | 1.163 |
| joint:lookup | 18.61 | - | 7.83 | 0.683 |
| joint:lookup_burn | 17.84 | - | 7.68 | 0.204 |
| joint:lookup_sum | 19.32 | - | 7.90 | 0.622 |
| joint:lookup2 | 17.28 | - | 7.62 | 0.876 |
| joint:lookup2_burn | 16.64 | - | 7.49 | 0.274 |
| joint:lookup2_sum | 18.85 | - | 7.85 | 0.744 |
| joint:predicted | 19.27 | - | 7.89 | 0.591 |
| joint:predicted_burn | 18.49 | - | 7.73 | 0.197 |
| joint:predicted_sum | 19.95 | - | 7.99 | 0.539 |
| joint:tech | 21.32 | - | 8.86 | 0.896 |
| independent:lookup+low | 16.24 | - | 7.20 | 1.324 |
| independent:lookup_burn+low | 16.95 | - | 7.30 | 1.250 |
| independent:lookup_sum+low | 17.82 | - | 7.46 | 1.197 |
| independent:lookup2+low | 13.59 | - | 6.64 | 1.636 |
| independent:lookup2_burn+low | 14.68 | - | 6.85 | 1.455 |
| independent:lookup2_sum+low | 16.47 | - | 7.23 | 1.330 |
| independent:predicted+low | 17.31 | - | 7.36 | 1.262 |
| independent:predicted_burn+low | 17.99 | - | 7.46 | 1.169 |
| independent:predicted_sum+low | 19.09 | - | 7.67 | 1.141 |
| joint:lookup+low | 19.61 | - | 7.89 | 1.316 |
| joint:lookup_burn+low | 19.86 | - | 7.92 | 1.105 |
| joint:lookup_sum+low | 20.34 | - | 7.96 | 1.240 |
| joint:lookup2+low | 18.28 | - | 7.71 | 1.523 |
| joint:lookup2_burn+low | 18.69 | - | 7.76 | 1.216 |
| joint:lookup2_sum+low | 19.89 | - | 7.94 | 1.354 |
| joint:predicted+low | 20.22 | - | 7.98 | 1.227 |
| joint:predicted_burn+low | 20.43 | - | 8.00 | 1.071 |
| joint:predicted_sum+low | 20.91 | - | 8.07 | 1.163 |
| learner IPPO_CF_strict C10 | 19.23 | - | 7.72 | 0.304 |
| learner MAPPO_CF_silent C10 | 20.07 | - | 7.89 | 0.394 |
| learner strict_IPPO C00 | 20.21 | - | 7.90 | 0.784 |

best_fixed fixed_1; best deployable joint:predicted_sum+low.

## Contrasts (paired, mean of fold means, 95% interval)

### camlds

| Contrast | E1 | P1 | depth | cost/engaged |
|---|---|---|---|---|
| joint:predicted - joint:lookup2 | +1.02 [0.93, 1.11] | +0.047 [0.040, 0.055] | +1.988 [1.922, 2.054] | -0.076 [-0.081, -0.071] |
| independent:predicted - independent:lookup2 | +1.45 [1.32, 1.59] | +0.029 [0.023, 0.036] | +2.703 [2.617, 2.788] | -0.124 [-0.134, -0.113] |
| joint:lookup2 - joint:lookup | +0.62 [0.58, 0.67] | +0.025 [0.021, 0.028] | +0.873 [0.837, 0.910] | -0.059 [-0.061, -0.056] |
| joint:tech - joint:predicted | +2.10 [1.98, 2.22] | +0.058 [0.051, 0.066] | +1.647 [1.572, 1.723] | -0.084 [-0.089, -0.079] |
| joint:predicted_sum+low - joint:lookup_sum+low | +1.57 [1.47, 1.67] | +0.055 [0.045, 0.065] | +2.943 [2.861, 3.026] | -0.168 [-0.175, -0.160] |
| joint:predicted_burn+low - joint:lookup_burn+low | +1.60 [1.49, 1.70] | +0.058 [0.049, 0.068] | +2.903 [2.814, 2.992] | -0.155 [-0.160, -0.149] |
| joint:predicted_sum+low - joint:lookup2_sum+low | +0.87 [0.77, 0.97] | +0.042 [0.034, 0.051] | +2.063 [1.983, 2.144] | -0.085 [-0.092, -0.077] |
| joint:predicted+low - joint:lookup+low | +1.73 [1.63, 1.83] | +0.073 [0.065, 0.082] | +2.893 [2.821, 2.965] | -0.174 [-0.182, -0.167] |

### cl_privesc

| Contrast | E1 | P1 | depth | cost/engaged |
|---|---|---|---|---|
| joint:predicted - joint:lookup2 | +1.73 [1.60, 1.87] | -0.026 [-0.028, -0.024] | +0.267 [0.239, 0.295] | -0.175 [-0.179, -0.172] |
| independent:predicted - independent:lookup2 | +3.30 [3.16, 3.44] | +0.002 [0.001, 0.003] | +0.718 [0.682, 0.755] | -0.139 [-0.144, -0.135] |
| joint:lookup2 - joint:lookup | -1.17 [-1.29, -1.05] | +0.001 [-0.001, 0.003] | -0.212 [-0.237, -0.188] | +0.131 [0.126, 0.135] |
| joint:tech - joint:predicted | +2.68 [2.39, 2.98] | +0.131 [0.122, 0.139] | +1.082 [1.022, 1.141] | +0.194 [0.187, 0.202] |
| joint:predicted_sum+low - joint:lookup_sum+low | +0.44 [0.37, 0.52] | -0.010 [-0.012, -0.008] | +0.075 [0.060, 0.090] | -0.040 [-0.043, -0.037] |
| joint:predicted_burn+low - joint:lookup_burn+low | +0.47 [0.39, 0.55] | -0.025 [-0.027, -0.022] | +0.061 [0.042, 0.080] | -0.025 [-0.029, -0.022] |
| joint:predicted_sum+low - joint:lookup2_sum+low | +0.86 [0.72, 1.00] | -0.007 [-0.009, -0.005] | +0.129 [0.105, 0.154] | -0.114 [-0.120, -0.107] |
| joint:predicted+low - joint:lookup+low | +0.52 [0.43, 0.62] | -0.025 [-0.027, -0.022] | +0.072 [0.052, 0.092] | -0.050 [-0.056, -0.044] |

### cl_none

| Contrast | E1 | P1 | depth | cost/engaged |
|---|---|---|---|---|
| joint:predicted - joint:lookup2 | +1.99 [1.86, 2.12] | - | +0.279 [0.255, 0.303] | -0.285 [-0.291, -0.279] |
| independent:predicted - independent:lookup2 | +3.59 [3.44, 3.74] | - | +0.740 [0.699, 0.781] | -0.163 [-0.170, -0.156] |
| joint:lookup2 - joint:lookup | -1.33 [-1.45, -1.21] | - | -0.214 [-0.234, -0.195] | +0.193 [0.187, 0.200] |
| joint:tech - joint:predicted | +2.05 [1.77, 2.33] | - | +0.970 [0.911, 1.029] | +0.305 [0.294, 0.316] |
| joint:predicted_sum+low - joint:lookup_sum+low | +0.57 [0.47, 0.66] | - | +0.101 [0.085, 0.117] | -0.077 [-0.083, -0.071] |
| joint:predicted_burn+low - joint:lookup_burn+low | +0.56 [0.47, 0.66] | - | +0.081 [0.061, 0.100] | -0.034 [-0.040, -0.029] |
| joint:predicted_sum+low - joint:lookup2_sum+low | +1.02 [0.88, 1.16] | - | +0.130 [0.110, 0.150] | -0.191 [-0.200, -0.182] |
| joint:predicted+low - joint:lookup+low | +0.61 [0.50, 0.72] | - | +0.087 [0.067, 0.107] | -0.089 [-0.097, -0.080] |

## Regression against Stage 1

- camlds: 440 identical rule summaries, 0 different
- cl_privesc: 440 identical rule summaries, 0 different
- cl_none: 440 identical rule summaries, 0 different

Encoder weights: camlds: MF1 `31ac1685245b`, MF4 `f14eaa356523`; cl_privesc: CL1 `a8af1e3711b3`, CL4 `238a2952bd35`; cl_none: CL1 `a8af1e3711b3`, CL4 `238a2952bd35`

- script `1da955edc696d630`; written 2026-12-26T13:43:12
