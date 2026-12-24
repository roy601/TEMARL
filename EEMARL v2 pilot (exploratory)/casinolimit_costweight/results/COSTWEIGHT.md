# CasinoLimit cost-weight variant, W = 0.1 (casinolimit cost weight 0.1 (2026-12-24, exploratory))

EXPLORATORY: training cost weight changed after the CasinoLimit transfer test was opened; same held-out runs as the transfer run (second look); not a confirmation. Only change against the transfer run: training costs x W; evaluation uses real costs.

150 evaluated training cells, 50 reference cells; folds CL1, CL2, CL3, CL4, CL5, seeds 10-19. Configurations from the CAM-LDS tuning (not tuned here): {'strict_IPPO': 'C00', 'MAPPO_CF_silent': 'C10', 'IPPO_CF_strict': 'C10'}. P1 is not defined: CasinoLimit records no attacker goal. New seeds give new draws, not new attackers. Intervals cover training randomness only.

## Decision: MAPPO_CF_silent (C10) - strict_IPPO (C00), primary, folds CL1, CL2, CL3, CL4, CL5 (at least 4 with the better sign)

### E1 (higher is better): **FAIL**

Difference +0.132 [0.064, 0.200], Holm p 0.0008; minimum 0.500 (strict_IPPO level 21.028); guard: none

By fold: CL1 +0.106, CL2 +0.080, CL3 -0.000, CL4 +0.199, CL5 +0.277

- NO: difference reaches minimum
- yes: holm p below 0.05 right sign
- yes: enough folds right sign
- yes: guard holds

- central critic (MAPPO_CF_silent - IPPO_CF_strict): +1.221 [1.039, 1.402], Holm p 0.0000: not decided (this endpoint failed)
- counterfactual credit (IPPO_CF_strict - strict_IPPO): -1.088 [-1.289, -0.888], Holm p 0.0000: not decided (this endpoint failed)

### depth (higher is better): **FAIL**

Difference +0.051 [0.038, 0.064], Holm p 0.0000; minimum 0.500 (strict_IPPO level 7.766); guard: none

By fold: CL1 +0.053, CL2 +0.053, CL3 +0.013, CL4 +0.106, CL5 +0.030

- NO: difference reaches minimum
- yes: holm p below 0.05 right sign
- yes: enough folds right sign
- yes: guard holds

- central critic (MAPPO_CF_silent - IPPO_CF_strict): +0.192 [0.163, 0.221], Holm p 0.0000: not decided (this endpoint failed)
- counterfactual credit (IPPO_CF_strict - strict_IPPO): -0.141 [-0.172, -0.109], Holm p 0.0000: not decided (this endpoint failed)

### cost_per_engaged (lower is better): **FAIL**

Difference -0.0482 [-0.2650, 0.1686], Holm p 0.6539; minimum 0.0541 (strict_IPPO level 1.0818); guard: loss of E1 -0.6% (max 0.05)

By fold: CL1 -0.7006, CL2 +0.5824, CL3 +0.2010, CL4 -0.0543, CL5 -0.2698

- NO: difference reaches minimum
- NO: holm p below 0.05 right sign
- NO: enough folds right sign
- yes: guard holds

- central critic (MAPPO_CF_silent - IPPO_CF_strict): +0.3627 [0.1463, 0.5791], Holm p 0.0017: not decided (this endpoint failed)
- counterfactual credit (IPPO_CF_strict - strict_IPPO): -0.4109 [-0.5790, -0.2428], Holm p 0.0001: not decided (this endpoint failed)

**Conclusion:** On CasinoLimit, MAPPO_CF_silent and strict IPPO are not shown to differ.

## Descriptive (decides nothing)

### primary

| arm / reference | E1 | depth | cost_per_engaged | exposed | cost_per_bundle | denial_rate | same_zone_tick_share | multi_stream_tick_share |
|---|---|---|---|---|---|---|---|---|
| strict_IPPO C00 | 21.028 | 7.766 | 1.082 | 0.631 | 67.843 | - | 0.202 | 0.403 |
| MAPPO_CF_silent C10 | 21.161 | 7.817 | 1.034 | 0.629 | 65.416 | 0.002 | 0.202 | 0.403 |
| IPPO_CF_strict C10 | 19.940 | 7.625 | 0.671 | 0.654 | 39.895 | 0.000 | 0.202 | 0.403 |
| fixed_null_response | 2.262 | 2.147 | 0.000 | 0.429 | 0.000 | - | 0.202 | 0.403 |
| fixed_decoy_network_resource | 21.213 | 7.777 | 1.007 | 0.631 | 63.825 | - | 0.202 | 0.403 |
| fixed_decoy_environment | 4.016 | 3.418 | 13.253 | 0.532 | 159.561 | 0.500 | 0.202 | 0.403 |
| fixed_decoy_credential | 2.112 | 1.982 | 10.079 | 0.973 | 63.825 | - | 0.202 | 0.403 |
| fixed_decoy_file | 2.073 | 1.910 | 10.265 | 0.964 | 63.825 | - | 0.202 | 0.403 |
| fixed_decoy_persona | 4.046 | 3.309 | 13.189 | 0.526 | 159.561 | 0.500 | 0.202 | 0.403 |
| random | 5.941 | 4.286 | 7.221 | 0.769 | 128.481 | 0.093 | 0.197 | 0.403 |
| best_fixed | 21.213 | 7.777 | 1.007 | 0.631 | 63.825 | - | 0.202 | 0.403 |

| contrast | E1 | depth | cost_per_engaged | exposed |
|---|---|---|---|---|
| MAPPO_CF_silent - strict_IPPO | +0.132 [0.064, 0.200] | +0.051 [0.038, 0.064] | -0.0482 [-0.2650, 0.1686] | -0.002 [-0.003, -0.001] |
| MAPPO_CF_silent - IPPO_CF_strict | +1.221 [1.039, 1.402] | +0.192 [0.163, 0.221] | +0.3627 [0.1463, 0.5791] | -0.026 [-0.031, -0.021] |
| IPPO_CF_strict - strict_IPPO | -1.088 [-1.289, -0.888] | -0.141 [-0.172, -0.109] | -0.4109 [-0.5790, -0.2428] | +0.024 [0.019, 0.029] |

| arm, by fold | CL1 | CL2 | CL3 | CL4 | CL5 |
|---|---|---|---|---|---|
| strict_IPPO C00 E1 / depth | 19.95 / 7.32 | 20.17 / 7.91 | 22.54 / 7.86 | 21.24 / 7.73 | 21.25 / 8.01 |
| MAPPO_CF_silent C10 E1 / depth | 20.05 / 7.38 | 20.25 / 7.96 | 22.54 / 7.87 | 21.44 / 7.84 | 21.52 / 8.04 |
| IPPO_CF_strict C10 E1 / depth | 18.71 / 7.14 | 18.87 / 7.69 | 21.99 / 7.80 | 20.27 / 7.65 | 19.86 / 7.84 |

### one_high_slot

| arm / reference | E1 | depth | cost_per_engaged | exposed | cost_per_bundle | denial_rate | same_zone_tick_share | multi_stream_tick_share |
|---|---|---|---|---|---|---|---|---|
| strict_IPPO C00 | 21.066 | 7.776 | 1.015 | 0.629 | 63.842 | - | 0.205 | 0.409 |
| MAPPO_CF_silent C10 | 21.184 | 7.822 | 0.909 | 0.627 | 57.539 | 0.057 | 0.205 | 0.409 |
| IPPO_CF_strict C10 | 19.987 | 7.637 | 0.651 | 0.653 | 38.744 | 0.007 | 0.205 | 0.409 |
| fixed_null_response | 2.254 | 2.144 | 0.000 | 0.430 | 0.000 | - | 0.205 | 0.409 |
| fixed_decoy_network_resource | 21.247 | 7.791 | 0.998 | 0.630 | 63.323 | - | 0.205 | 0.409 |
| fixed_decoy_environment | 3.199 | 2.928 | 8.256 | 0.486 | 79.154 | 0.750 | 0.205 | 0.409 |
| fixed_decoy_credential | 2.114 | 1.982 | 9.995 | 0.974 | 63.323 | - | 0.205 | 0.409 |
| fixed_decoy_file | 2.074 | 1.911 | 10.184 | 0.965 | 63.323 | - | 0.205 | 0.409 |
| fixed_decoy_persona | 3.210 | 2.863 | 8.251 | 0.483 | 79.154 | 0.750 | 0.205 | 0.409 |
| random | 5.777 | 4.180 | 5.502 | 0.767 | 95.204 | 0.398 | 0.200 | 0.409 |
| best_fixed | 21.247 | 7.791 | 0.998 | 0.630 | 63.323 | - | 0.205 | 0.409 |

| contrast | E1 | depth | cost_per_engaged | exposed |
|---|---|---|---|---|
| MAPPO_CF_silent - strict_IPPO | +0.118 [0.051, 0.186] | +0.046 [0.034, 0.058] | -0.1055 [-0.2508, 0.0399] | -0.002 [-0.004, -0.001] |
| MAPPO_CF_silent - IPPO_CF_strict | +1.197 [0.995, 1.400] | +0.185 [0.153, 0.217] | +0.2586 [0.1198, 0.3974] | -0.026 [-0.032, -0.021] |
| IPPO_CF_strict - strict_IPPO | -1.079 [-1.304, -0.854] | -0.139 [-0.173, -0.105] | -0.3641 [-0.4878, -0.2403] | +0.024 [0.018, 0.029] |

| arm, by fold | CL1 | CL2 | CL3 | CL4 | CL5 |
|---|---|---|---|---|---|
| strict_IPPO C00 E1 / depth | 19.95 / 7.34 | 20.15 / 7.92 | 22.54 / 7.84 | 21.41 / 7.79 | 21.28 / 7.99 |
| MAPPO_CF_silent C10 E1 / depth | 20.03 / 7.40 | 20.22 / 7.96 | 22.51 / 7.84 | 21.58 / 7.88 | 21.58 / 8.02 |
| IPPO_CF_strict C10 E1 / depth | 18.78 / 7.18 | 18.84 / 7.70 | 21.96 / 7.78 | 20.46 / 7.71 | 19.89 / 7.82 |

### no_dead_end_risk

| arm / reference | E1 | depth | cost_per_engaged | exposed | cost_per_bundle | denial_rate | same_zone_tick_share | multi_stream_tick_share |
|---|---|---|---|---|---|---|---|---|
| strict_IPPO C00 | 21.089 | 7.783 | 1.070 | 0.628 | 67.285 | - | 0.205 | 0.409 |
| MAPPO_CF_silent C10 | 21.196 | 7.830 | 1.025 | 0.627 | 64.902 | 0.002 | 0.205 | 0.409 |
| IPPO_CF_strict C10 | 21.009 | 7.823 | 0.633 | 0.626 | 39.545 | 0.000 | 0.205 | 0.409 |
| fixed_null_response | 2.254 | 2.144 | 0.000 | 0.430 | 0.000 | - | 0.205 | 0.409 |
| fixed_decoy_network_resource | 21.247 | 7.791 | 0.998 | 0.630 | 63.323 | - | 0.205 | 0.409 |
| fixed_decoy_environment | 4.007 | 3.418 | 13.189 | 0.531 | 158.307 | 0.500 | 0.205 | 0.409 |
| fixed_decoy_credential | 8.091 | 4.869 | 2.615 | 0.764 | 63.323 | - | 0.205 | 0.409 |
| fixed_decoy_file | 7.467 | 4.583 | 2.834 | 0.766 | 63.323 | - | 0.205 | 0.409 |
| fixed_decoy_persona | 4.030 | 3.299 | 13.148 | 0.526 | 158.307 | 0.500 | 0.205 | 0.409 |
| random | 8.536 | 5.406 | 4.985 | 0.662 | 127.389 | 0.093 | 0.199 | 0.409 |
| best_fixed | 21.247 | 7.791 | 0.998 | 0.630 | 63.323 | - | 0.205 | 0.409 |

| contrast | E1 | depth | cost_per_engaged | exposed |
|---|---|---|---|---|
| MAPPO_CF_silent - strict_IPPO | +0.107 [0.040, 0.174] | +0.047 [0.034, 0.060] | -0.0446 [-0.2600, 0.1708] | -0.001 [-0.002, 0.000] |
| MAPPO_CF_silent - IPPO_CF_strict | +0.187 [0.078, 0.296] | +0.007 [-0.006, 0.020] | +0.3922 [0.1770, 0.6075] | +0.001 [-0.000, 0.003] |
| IPPO_CF_strict - strict_IPPO | -0.080 [-0.210, 0.050] | +0.040 [0.025, 0.055] | -0.4368 [-0.6037, -0.2699] | -0.002 [-0.004, -0.000] |

| arm, by fold | CL1 | CL2 | CL3 | CL4 | CL5 |
|---|---|---|---|---|---|
| strict_IPPO C00 E1 / depth | 19.98 / 7.35 | 20.16 / 7.93 | 22.56 / 7.84 | 21.45 / 7.80 | 21.29 / 7.99 |
| MAPPO_CF_silent C10 E1 / depth | 20.03 / 7.40 | 20.27 / 7.99 | 22.51 / 7.85 | 21.59 / 7.90 | 21.58 / 8.02 |
| IPPO_CF_strict C10 E1 / depth | 19.85 / 7.40 | 20.18 / 7.96 | 22.46 / 7.85 | 21.52 / 7.91 | 21.04 / 7.99 |

### staggered_starts

| arm / reference | E1 | depth | cost_per_engaged | exposed | cost_per_bundle | denial_rate | same_zone_tick_share | multi_stream_tick_share |
|---|---|---|---|---|---|---|---|---|
| strict_IPPO C00 | 21.072 | 7.779 | 1.058 | 0.629 | 66.486 | - | 0.239 | 0.407 |
| MAPPO_CF_silent C10 | 21.195 | 7.829 | 1.013 | 0.627 | 64.161 | 0.002 | 0.239 | 0.407 |
| IPPO_CF_strict C10 | 20.057 | 7.654 | 0.654 | 0.651 | 39.020 | 0.000 | 0.239 | 0.407 |
| fixed_null_response | 2.254 | 2.144 | 0.000 | 0.430 | 0.000 | - | 0.239 | 0.407 |
| fixed_decoy_network_resource | 21.247 | 7.791 | 0.986 | 0.630 | 62.580 | - | 0.239 | 0.407 |
| fixed_decoy_environment | 4.009 | 3.421 | 13.023 | 0.531 | 156.450 | 0.500 | 0.239 | 0.407 |
| fixed_decoy_credential | 2.114 | 1.982 | 9.878 | 0.974 | 62.580 | - | 0.239 | 0.407 |
| fixed_decoy_file | 2.074 | 1.911 | 10.065 | 0.965 | 62.580 | - | 0.239 | 0.407 |
| fixed_decoy_persona | 4.037 | 3.306 | 12.975 | 0.526 | 156.450 | 0.500 | 0.239 | 0.407 |
| random | 5.827 | 4.229 | 7.215 | 0.777 | 126.028 | 0.093 | 0.233 | 0.407 |
| best_fixed | 21.247 | 7.791 | 0.986 | 0.630 | 62.580 | - | 0.239 | 0.407 |

| contrast | E1 | depth | cost_per_engaged | exposed |
|---|---|---|---|---|
| MAPPO_CF_silent - strict_IPPO | +0.123 [0.054, 0.192] | +0.050 [0.037, 0.063] | -0.0445 [-0.2572, 0.1683] | -0.002 [-0.004, -0.001] |
| MAPPO_CF_silent - IPPO_CF_strict | +1.138 [0.952, 1.324] | +0.175 [0.148, 0.202] | +0.3598 [0.1461, 0.5735] | -0.024 [-0.029, -0.019] |
| IPPO_CF_strict - strict_IPPO | -1.015 [-1.224, -0.806] | -0.125 [-0.155, -0.095] | -0.4043 [-0.5692, -0.2393] | +0.022 [0.017, 0.027] |

| arm, by fold | CL1 | CL2 | CL3 | CL4 | CL5 |
|---|---|---|---|---|---|
| strict_IPPO C00 E1 / depth | 19.95 / 7.34 | 20.15 / 7.92 | 22.54 / 7.84 | 21.41 / 7.79 | 21.32 / 8.00 |
| MAPPO_CF_silent C10 E1 / depth | 20.06 / 7.40 | 20.24 / 7.98 | 22.51 / 7.85 | 21.59 / 7.89 | 21.57 / 8.02 |
| IPPO_CF_strict C10 E1 / depth | 18.81 / 7.18 | 18.96 / 7.74 | 22.01 / 7.79 | 20.50 / 7.72 | 20.01 / 7.84 |

Best fixed response chosen per (fold, seed): CL1/s10 decoy_network_resource, CL2/s10 decoy_network_resource, CL3/s10 decoy_network_resource, CL4/s10 decoy_network_resource, CL5/s10 decoy_network_resource, CL1/s11 decoy_network_resource, CL2/s11 decoy_network_resource, CL3/s11 decoy_network_resource, CL4/s11 decoy_network_resource, CL5/s11 decoy_network_resource, CL1/s12 decoy_network_resource, CL2/s12 decoy_network_resource, CL3/s12 decoy_network_resource, CL4/s12 decoy_network_resource, CL5/s12 decoy_network_resource, CL1/s13 decoy_network_resource, CL2/s13 decoy_network_resource, CL3/s13 decoy_network_resource, CL4/s13 decoy_network_resource, CL5/s13 decoy_network_resource, CL1/s14 decoy_network_resource, CL2/s14 decoy_network_resource, CL3/s14 decoy_network_resource, CL4/s14 decoy_network_resource, CL5/s14 decoy_network_resource, CL1/s15 decoy_network_resource, CL2/s15 decoy_network_resource, CL3/s15 decoy_network_resource, CL4/s15 decoy_network_resource, CL5/s15 decoy_network_resource, CL1/s16 decoy_network_resource, CL2/s16 decoy_network_resource, CL3/s16 decoy_network_resource, CL4/s16 decoy_network_resource, CL5/s16 decoy_network_resource, CL1/s17 decoy_network_resource, CL2/s17 decoy_network_resource, CL3/s17 decoy_network_resource, CL4/s17 decoy_network_resource, CL5/s17 decoy_network_resource, CL1/s18 decoy_network_resource, CL2/s18 decoy_network_resource, CL3/s18 decoy_network_resource, CL4/s18 decoy_network_resource, CL5/s18 decoy_network_resource, CL1/s19 decoy_network_resource, CL2/s19 decoy_network_resource, CL3/s19 decoy_network_resource, CL4/s19 decoy_network_resource, CL5/s19 decoy_network_resource


## Side by side with the transfer run (W = 1), primary, descriptive

| arm | E1 W=1 | E1 W | depth W=1 | depth W | cost/engaged W=1 | cost/engaged W |
|---|---|---|---|---|---|---|
| strict_IPPO C00 | 20.629 | 21.028 | 7.708 | 7.766 | 0.717 | 1.082 |
| MAPPO_CF_silent C10 | 20.533 | 21.161 | 7.710 | 7.817 | 0.402 | 1.034 |
| IPPO_CF_strict C10 | 19.960 | 19.940 | 7.606 | 7.625 | 0.363 | 0.671 |
| best_fixed (same in both) | 21.213 | - | 7.777 | - | 1.007 | - |

Transfer-run decision (W = 1): E1 -0.096 FAIL, depth +0.002 FAIL, cost_per_engaged -0.315 PASS
