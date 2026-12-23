# Tuning study 1.0: confirmation (second look at opened runs)

250 evaluated training cells, 50 reference cells; folds MF1, MF2, MF3, MF4, MF5, seeds 10-19. Tuned configs: {'strict_IPPO': 'C00', 'MAPPO_CF_silent': 'C10', 'IPPO_CF_strict': 'C10'}. Exploratory; new seeds give new draws, not new attacks. Intervals cover training randomness only.

## Family F1 (decides): MAPPO_CF_silent (C10) - strict_IPPO (C00), primary, decisive folds MF1, MF3, MF4

### E1 (higher is better): **FAIL**

Difference +0.397 [0.026, 0.768], Holm p 0.0373; minimum 0.500 (strict_IPPO level 9.320); guard: loss of P1 -0.058 (max 0.02)

By fold: MF1 +0.531, MF3 -0.091, MF4 +0.752

- NO: difference reaches minimum
- yes: holm p below 0.05 right sign
- NO: all decisive folds right sign
- yes: guard holds

- F2 central critic (MAPPO_CF_silent - IPPO_CF_strict): +0.247 [-0.122, 0.616], Holm p 0.3500: not decided (this endpoint failed)
- F2 counterfactual credit (IPPO_CF_strict - strict_IPPO): +0.150 [-0.230, 0.530], Holm p 0.4182: not decided (this endpoint failed)

### depth (higher is better): **PASS**

Difference +1.877 [1.551, 2.203], Holm p 0.0000; minimum 0.500 (strict_IPPO level 6.626); guard: loss of P1 -0.058 (max 0.02)

By fold: MF1 +1.567, MF3 +1.513, MF4 +2.550

- yes: difference reaches minimum
- yes: holm p below 0.05 right sign
- yes: all decisive folds right sign
- yes: guard holds

- F2 central critic (MAPPO_CF_silent - IPPO_CF_strict): +0.604 [0.330, 0.878], Holm p 0.0002: PASS
- F2 counterfactual credit (IPPO_CF_strict - strict_IPPO): +1.273 [0.949, 1.597], Holm p 0.0000: PASS

### P1 (higher is better): **PASS**

Difference +0.0576 [0.0232, 0.0919], Holm p 0.0072; minimum 0.0300 (strict_IPPO level 0.2943); guard: loss of E1 -4.3% (max 0.05)

By fold: MF1 +0.1094, MF3 +0.0209, MF4 +0.0424

- yes: difference reaches minimum
- yes: holm p below 0.05 right sign
- yes: all decisive folds right sign
- yes: guard holds

- F2 central critic (MAPPO_CF_silent - IPPO_CF_strict): +0.0169 [-0.0095, 0.0434], Holm p 0.1940: FAIL
- F2 counterfactual credit (IPPO_CF_strict - strict_IPPO): +0.0406 [0.0085, 0.0728], Holm p 0.0312: PASS

### cost_per_engaged (lower is better): **FAIL**

Difference +0.1124 [0.0379, 0.1868], Holm p 0.0115; minimum 0.0353 (strict_IPPO level 0.7055); guard: loss of E1 -4.3% (max 0.05)

By fold: MF1 +0.1162, MF3 +0.2664, MF4 -0.0455

- NO: difference reaches minimum
- NO: holm p below 0.05 right sign
- NO: all decisive folds right sign
- yes: guard holds

- F2 central critic (MAPPO_CF_silent - IPPO_CF_strict): -0.0710 [-0.1260, -0.0161], Holm p 0.0137: not decided (this endpoint failed)
- F2 counterfactual credit (IPPO_CF_strict - strict_IPPO): +0.1834 [0.1283, 0.2385], Holm p 0.0000: not decided (this endpoint failed)

**Conclusion:** Better engagement (E1) than strict IPPO is not shown. With equal tuning and identical strict local inputs, MAPPO with counterfactual credit gives better interaction depth than strict IPPO, and the central critic is needed for it (CAM-LDS multifront world; second look at opened runs). The method is named 'MAPPO with counterfactual credit', never plain MAPPO. Centralised training with counterfactual credit gives better protection (P1) than strict IPPO, but the gain is not shown to need the central critic (CAM-LDS multifront world; second look at opened runs). As in multifront, it is a result about the credit rule, not about MAPPO over IPPO. Better cheaper engagement (cost per engaged command) than strict IPPO is not shown.

## Descriptive (decides nothing; all five folds)

### primary

| arm / reference | E1 | P1 | depth | cost_per_engaged | exposed | cost_per_bundle | joint_protection | denial_rate |
|---|---|---|---|---|---|---|---|---|
| strict_IPPO C00 | 9.878 | 0.295 | 6.900 | 0.679 | 0.365 | 20.465 | 0.027 | 0.014 |
| MAPPO_CF_silent C10 | 10.439 | 0.364 | 8.630 | 0.778 | 0.364 | 24.268 | 0.051 | 0.012 |
| MAPPO_CF_silent C00 | 10.456 | 0.378 | 8.536 | 0.798 | 0.360 | 24.883 | 0.053 | 0.007 |
| IPPO_CF_strict C10 | 10.161 | 0.342 | 8.048 | 0.840 | 0.408 | 25.649 | 0.040 | 0.010 |
| IPPO_CF_strict C00 | 9.558 | 0.328 | 6.900 | 0.873 | 0.432 | 25.341 | 0.037 | 0.006 |
| fixed_null_response | 0.710 | 0.001 | 0.974 | 0.000 | 0.134 | 0.000 | 0.000 | - |
| fixed_decoy_network_resource | 3.118 | 0.002 | 5.536 | 1.209 | 0.294 | 11.220 | 0.000 | - |
| fixed_decoy_environment | 4.193 | 0.005 | 3.118 | 2.248 | 0.209 | 28.367 | 0.000 | 0.500 |
| fixed_decoy_credential | 1.685 | 0.011 | 2.764 | 2.197 | 0.768 | 11.211 | 0.000 | - |
| fixed_decoy_file | 1.835 | 0.013 | 3.092 | 2.053 | 0.844 | 11.343 | 0.000 | - |
| fixed_decoy_persona | 3.697 | 0.019 | 3.411 | 2.697 | 0.271 | 29.139 | 0.000 | 0.500 |
| random | 3.666 | 0.027 | 4.241 | 2.110 | 0.391 | 23.279 | 0.000 | 0.093 |
| best_fixed | 4.067 | 0.013 | 3.209 | 2.434 | 0.229 | 28.630 | 0.000 | 0.500 |

| contrast | E1 | depth | P1 | cost per engaged |
|---|---|---|---|---|
| MAPPO_CF_silent - strict_IPPO (tuned) | +0.561 [0.320, 0.801] | +1.730 [1.424, 2.036] | +0.0692 [0.0470, 0.0915] | +0.0988 [0.0484, 0.1493] |
| MAPPO_CF_silent - IPPO_CF_strict (tuned) | +0.278 [0.049, 0.508] | +0.582 [0.348, 0.816] | +0.0220 [0.0047, 0.0392] | -0.0622 [-0.1044, -0.0200] |
| IPPO_CF_strict - strict_IPPO (tuned) | +0.282 [0.048, 0.517] | +1.148 [0.856, 1.440] | +0.0473 [0.0247, 0.0698] | +0.1610 [0.1196, 0.2025] |
| MAPPO_CF_silent - strict_IPPO (C00) | +0.578 [0.355, 0.801] | +1.636 [1.342, 1.929] | +0.0829 [0.0632, 0.1027] | +0.1187 [0.0734, 0.1641] |
| MAPPO_CF_silent - IPPO_CF_strict (C00) | +0.898 [0.686, 1.110] | +1.636 [1.311, 1.961] | +0.0501 [0.0334, 0.0667] | -0.0752 [-0.1252, -0.0252] |
| IPPO_CF_strict - strict_IPPO (C00) | -0.320 [-0.514, -0.126] | -0.000 [-0.341, 0.341] | +0.0328 [0.0133, 0.0524] | +0.1939 [0.1386, 0.2493] |
| MAPPO_CF_silent: C10 - C00 (tuning effect) | -0.017 [-0.247, 0.213] | +0.094 [-0.181, 0.370] | -0.0137 [-0.0315, 0.0041] | -0.0199 [-0.0632, 0.0234] |
| IPPO_CF_strict: C10 - C00 (tuning effect) | +0.602 [0.378, 0.826] | +1.148 [0.831, 1.465] | +0.0144 [-0.0021, 0.0310] | -0.0329 [-0.0808, 0.0150] |

### one_high_slot

| arm / reference | E1 | P1 | depth | cost_per_engaged | exposed | cost_per_bundle | joint_protection | denial_rate |
|---|---|---|---|---|---|---|---|---|
| strict_IPPO C00 | 7.776 | 0.198 | 6.335 | 0.658 | 0.338 | 15.617 | 0.002 | 0.211 |
| MAPPO_CF_silent C10 | 7.627 | 0.241 | 7.673 | 0.784 | 0.313 | 17.548 | 0.005 | 0.263 |
| MAPPO_CF_silent C00 | 7.638 | 0.249 | 7.592 | 0.822 | 0.306 | 18.235 | 0.006 | 0.240 |
| IPPO_CF_strict C10 | 7.268 | 0.210 | 7.125 | 0.851 | 0.355 | 18.264 | 0.004 | 0.283 |
| IPPO_CF_strict C00 | 7.056 | 0.208 | 6.062 | 0.867 | 0.380 | 18.297 | 0.003 | 0.272 |
| fixed_null_response | 0.698 | 0.001 | 0.967 | 0.000 | 0.134 | 0.000 | 0.000 | - |
| fixed_decoy_network_resource | 3.111 | 0.002 | 5.546 | 1.213 | 0.292 | 11.215 | 0.000 | - |
| fixed_decoy_environment | 2.442 | 0.001 | 2.497 | 1.913 | 0.172 | 14.055 | 0.000 | 0.750 |
| fixed_decoy_credential | 1.695 | 0.012 | 2.787 | 2.189 | 0.768 | 11.214 | 0.000 | - |
| fixed_decoy_file | 1.852 | 0.014 | 3.124 | 2.036 | 0.842 | 11.340 | 0.000 | - |
| fixed_decoy_persona | 2.203 | 0.002 | 2.529 | 2.187 | 0.205 | 14.199 | 0.000 | 0.750 |
| random | 3.059 | 0.023 | 3.939 | 1.876 | 0.368 | 17.266 | 0.000 | 0.397 |
| best_fixed | 2.401 | 0.002 | 2.532 | 2.003 | 0.182 | 14.114 | 0.000 | 0.750 |

| contrast | E1 | depth | P1 | cost per engaged |
|---|---|---|---|---|
| MAPPO_CF_silent - strict_IPPO (tuned) | -0.149 [-0.336, 0.039] | +1.338 [1.032, 1.645] | +0.0434 [0.0242, 0.0625] | +0.1263 [0.0724, 0.1802] |
| MAPPO_CF_silent - IPPO_CF_strict (tuned) | +0.359 [0.191, 0.527] | +0.548 [0.325, 0.770] | +0.0307 [0.0156, 0.0458] | -0.0673 [-0.1137, -0.0210] |
| IPPO_CF_strict - strict_IPPO (tuned) | -0.508 [-0.671, -0.344] | +0.791 [0.493, 1.088] | +0.0127 [-0.0038, 0.0292] | +0.1937 [0.1466, 0.2407] |
| MAPPO_CF_silent - strict_IPPO (C00) | -0.138 [-0.306, 0.030] | +1.257 [0.970, 1.544] | +0.0517 [0.0351, 0.0683] | +0.1641 [0.1170, 0.2111] |
| MAPPO_CF_silent - IPPO_CF_strict (C00) | +0.581 [0.372, 0.791] | +1.530 [1.207, 1.853] | +0.0407 [0.0251, 0.0564] | -0.0455 [-0.1007, 0.0096] |
| IPPO_CF_strict - strict_IPPO (C00) | -0.719 [-0.921, -0.517] | -0.273 [-0.619, 0.073] | +0.0109 [-0.0062, 0.0281] | +0.2096 [0.1564, 0.2628] |
| MAPPO_CF_silent: C10 - C00 (tuning effect) | -0.010 [-0.188, 0.167] | +0.081 [-0.168, 0.330] | -0.0083 [-0.0234, 0.0068] | -0.0377 [-0.0829, 0.0074] |
| IPPO_CF_strict: C10 - C00 (tuning effect) | +0.212 [0.043, 0.380] | +1.063 [0.750, 1.377] | +0.0017 [-0.0112, 0.0147] | -0.0159 [-0.0668, 0.0349] |

### no_dead_end_risk

| arm / reference | E1 | P1 | depth | cost_per_engaged | exposed | cost_per_bundle | joint_protection | denial_rate |
|---|---|---|---|---|---|---|---|---|
| strict_IPPO C00 | 9.938 | 0.314 | 7.005 | 0.675 | 0.327 | 20.485 | 0.028 | 0.014 |
| MAPPO_CF_silent C10 | 10.611 | 0.383 | 8.845 | 0.766 | 0.329 | 24.324 | 0.055 | 0.012 |
| MAPPO_CF_silent C00 | 10.582 | 0.388 | 8.711 | 0.787 | 0.338 | 24.916 | 0.056 | 0.007 |
| IPPO_CF_strict C10 | 10.694 | 0.381 | 8.587 | 0.804 | 0.341 | 25.830 | 0.053 | 0.011 |
| IPPO_CF_strict C00 | 10.361 | 0.371 | 7.681 | 0.814 | 0.354 | 25.492 | 0.050 | 0.006 |
| fixed_null_response | 0.698 | 0.001 | 0.967 | 0.000 | 0.134 | 0.000 | 0.000 | - |
| fixed_decoy_network_resource | 3.111 | 0.002 | 5.546 | 1.213 | 0.292 | 11.215 | 0.000 | - |
| fixed_decoy_environment | 4.190 | 0.005 | 3.104 | 2.248 | 0.210 | 28.330 | 0.000 | 0.500 |
| fixed_decoy_credential | 3.496 | 0.034 | 4.549 | 1.087 | 0.312 | 11.397 | 0.000 | - |
| fixed_decoy_file | 4.316 | 0.169 | 5.658 | 0.945 | 0.358 | 12.100 | 0.002 | - |
| fixed_decoy_persona | 3.678 | 0.019 | 3.394 | 2.715 | 0.272 | 29.101 | 0.000 | 0.500 |
| random | 3.966 | 0.032 | 4.522 | 1.960 | 0.293 | 23.375 | 0.000 | 0.094 |
| best_fixed | 4.057 | 0.012 | 3.192 | 2.445 | 0.228 | 28.581 | 0.000 | 0.500 |

| contrast | E1 | depth | P1 | cost per engaged |
|---|---|---|---|---|
| MAPPO_CF_silent - strict_IPPO (tuned) | +0.673 [0.457, 0.889] | +1.840 [1.550, 2.130] | +0.0696 [0.0469, 0.0923] | +0.0901 [0.0370, 0.1432] |
| MAPPO_CF_silent - IPPO_CF_strict (tuned) | -0.083 [-0.270, 0.104] | +0.258 [0.027, 0.490] | +0.0022 [-0.0123, 0.0167] | -0.0385 [-0.0865, 0.0095] |
| IPPO_CF_strict - strict_IPPO (tuned) | +0.756 [0.560, 0.952] | +1.582 [1.240, 1.923] | +0.0674 [0.0471, 0.0877] | +0.1286 [0.0800, 0.1772] |
| MAPPO_CF_silent - strict_IPPO (C00) | +0.644 [0.482, 0.805] | +1.706 [1.400, 2.012] | +0.0738 [0.0547, 0.0930] | +0.1119 [0.0631, 0.1608] |
| MAPPO_CF_silent - IPPO_CF_strict (C00) | +0.221 [0.039, 0.402] | +1.031 [0.681, 1.381] | +0.0163 [0.0038, 0.0288] | -0.0261 [-0.0827, 0.0304] |
| IPPO_CF_strict - strict_IPPO (C00) | +0.423 [0.214, 0.632] | +0.675 [0.313, 1.038] | +0.0576 [0.0365, 0.0786] | +0.1381 [0.0798, 0.1964] |
| MAPPO_CF_silent: C10 - C00 (tuning effect) | +0.030 [-0.182, 0.241] | +0.134 [-0.114, 0.382] | -0.0043 [-0.0196, 0.0110] | -0.0218 [-0.0681, 0.0245] |
| IPPO_CF_strict: C10 - C00 (tuning effect) | +0.333 [0.125, 0.541] | +0.906 [0.536, 1.277] | +0.0098 [-0.0025, 0.0221] | -0.0095 [-0.0661, 0.0471] |

### staggered_starts

| arm / reference | E1 | P1 | depth | cost_per_engaged | exposed | cost_per_bundle | joint_protection | denial_rate |
|---|---|---|---|---|---|---|---|---|
| strict_IPPO C00 | 9.679 | 0.277 | 6.638 | 0.680 | 0.405 | 20.096 | 0.020 | 0.009 |
| MAPPO_CF_silent C10 | 10.276 | 0.366 | 8.217 | 0.797 | 0.364 | 24.496 | 0.050 | 0.011 |
| MAPPO_CF_silent C00 | 10.258 | 0.373 | 8.136 | 0.815 | 0.360 | 24.922 | 0.050 | 0.007 |
| IPPO_CF_strict C10 | 10.089 | 0.344 | 7.678 | 0.854 | 0.401 | 25.887 | 0.042 | 0.010 |
| IPPO_CF_strict C00 | 9.708 | 0.334 | 6.949 | 0.864 | 0.413 | 25.337 | 0.040 | 0.004 |
| fixed_null_response | 0.698 | 0.001 | 0.967 | 0.000 | 0.134 | 0.000 | 0.000 | - |
| fixed_decoy_network_resource | 3.111 | 0.002 | 5.546 | 1.227 | 0.292 | 11.388 | 0.000 | - |
| fixed_decoy_environment | 4.184 | 0.004 | 3.074 | 2.263 | 0.206 | 28.621 | 0.000 | 0.500 |
| fixed_decoy_credential | 1.695 | 0.012 | 2.787 | 2.214 | 0.768 | 11.379 | 0.000 | - |
| fixed_decoy_file | 1.852 | 0.014 | 3.124 | 2.060 | 0.842 | 11.493 | 0.000 | - |
| fixed_decoy_persona | 3.595 | 0.015 | 3.348 | 2.778 | 0.271 | 29.227 | 0.000 | 0.500 |
| random | 3.646 | 0.026 | 4.257 | 2.123 | 0.391 | 23.402 | 0.000 | 0.094 |
| best_fixed | 3.999 | 0.010 | 3.163 | 2.505 | 0.228 | 28.835 | 0.000 | 0.500 |

| contrast | E1 | depth | P1 | cost per engaged |
|---|---|---|---|---|
| MAPPO_CF_silent - strict_IPPO (tuned) | +0.597 [0.374, 0.820] | +1.579 [1.302, 1.856] | +0.0894 [0.0684, 0.1105] | +0.1168 [0.0686, 0.1650] |
| MAPPO_CF_silent - IPPO_CF_strict (tuned) | +0.187 [-0.014, 0.387] | +0.539 [0.326, 0.751] | +0.0218 [0.0025, 0.0410] | -0.0571 [-0.1023, -0.0119] |
| IPPO_CF_strict - strict_IPPO (tuned) | +0.410 [0.218, 0.602] | +1.040 [0.757, 1.324] | +0.0677 [0.0492, 0.0862] | +0.1739 [0.1336, 0.2141] |
| MAPPO_CF_silent - strict_IPPO (C00) | +0.579 [0.422, 0.736] | +1.498 [1.241, 1.756] | +0.0965 [0.0807, 0.1123] | +0.1349 [0.0889, 0.1809] |
| MAPPO_CF_silent - IPPO_CF_strict (C00) | +0.549 [0.401, 0.698] | +1.188 [0.944, 1.431] | +0.0390 [0.0252, 0.0528] | -0.0485 [-0.1003, 0.0033] |
| IPPO_CF_strict - strict_IPPO (C00) | +0.029 [-0.147, 0.205] | +0.311 [0.004, 0.618] | +0.0574 [0.0414, 0.0735] | +0.1834 [0.1305, 0.2363] |
| MAPPO_CF_silent: C10 - C00 (tuning effect) | +0.018 [-0.188, 0.225] | +0.081 [-0.113, 0.274] | -0.0070 [-0.0240, 0.0099] | -0.0181 [-0.0593, 0.0230] |
| IPPO_CF_strict: C10 - C00 (tuning effect) | +0.381 [0.221, 0.541] | +0.730 [0.439, 1.020] | +0.0102 [-0.0031, 0.0236] | -0.0095 [-0.0579, 0.0388] |

Best fixed response chosen per (fold, seed): MF1/s10 decoy_environment, MF2/s10 decoy_environment, MF3/s10 decoy_persona, MF4/s10 decoy_persona, MF5/s10 decoy_environment, MF1/s11 decoy_environment, MF2/s11 decoy_environment, MF3/s11 decoy_persona, MF4/s11 decoy_persona, MF5/s11 decoy_environment, MF1/s12 decoy_environment, MF2/s12 decoy_environment, MF3/s12 decoy_persona, MF4/s12 decoy_persona, MF5/s12 decoy_environment, MF1/s13 decoy_environment, MF2/s13 decoy_environment, MF3/s13 decoy_persona, MF4/s13 decoy_persona, MF5/s13 decoy_environment, MF1/s14 decoy_environment, MF2/s14 decoy_environment, MF3/s14 decoy_persona, MF4/s14 decoy_persona, MF5/s14 decoy_environment, MF1/s15 decoy_environment, MF2/s15 decoy_environment, MF3/s15 decoy_persona, MF4/s15 decoy_persona, MF5/s15 decoy_environment, MF1/s16 decoy_environment, MF2/s16 decoy_environment, MF3/s16 decoy_persona, MF4/s16 decoy_persona, MF5/s16 decoy_environment, MF1/s17 decoy_environment, MF2/s17 decoy_environment, MF3/s17 decoy_persona, MF4/s17 decoy_persona, MF5/s17 decoy_environment, MF1/s18 decoy_environment, MF2/s18 decoy_environment, MF3/s18 decoy_persona, MF4/s18 decoy_environment, MF5/s18 decoy_environment, MF1/s19 decoy_environment, MF2/s19 decoy_environment, MF3/s19 decoy_persona, MF4/s19 decoy_environment, MF5/s19 decoy_environment

