# CasinoLimit transfer of the tuning-study design (casinolimit transfer 0.1 (2026-12-24))

CasinoLimit transfer: first EEMARL v2 run on these attackers; they were analysed before (CL 1.0 prediction, CL-D1.0 single-attack deception).

150 evaluated training cells, 50 reference cells; folds CL1, CL2, CL3, CL4, CL5, seeds 10-19. Configurations from the CAM-LDS tuning (not tuned here): {'strict_IPPO': 'C00', 'MAPPO_CF_silent': 'C10', 'IPPO_CF_strict': 'C10'}. P1 is not defined: CasinoLimit records no attacker goal. New seeds give new draws, not new attackers. Intervals cover training randomness only.

## Decision: MAPPO_CF_silent (C10) - strict_IPPO (C00), primary, folds CL1, CL2, CL3, CL4, CL5 (at least 4 with the better sign)

### E1 (higher is better): **FAIL**

Difference -0.096 [-0.245, 0.053], Holm p 0.4047; minimum 0.500 (strict_IPPO level 20.629); guard: none

By fold: CL1 -0.087, CL2 -0.014, CL3 -0.052, CL4 -0.057, CL5 -0.270

- NO: difference reaches minimum
- NO: holm p below 0.05 right sign
- NO: enough folds right sign
- yes: guard holds

- central critic (MAPPO_CF_silent - IPPO_CF_strict): +0.573 [0.395, 0.752], Holm p 0.0000: not decided (this endpoint failed)
- counterfactual credit (IPPO_CF_strict - strict_IPPO): -0.669 [-0.858, -0.480], Holm p 0.0000: not decided (this endpoint failed)

### depth (higher is better): **FAIL**

Difference +0.002 [-0.021, 0.025], Holm p 0.8772; minimum 0.500 (strict_IPPO level 7.708); guard: none

By fold: CL1 -0.012, CL2 +0.036, CL3 +0.003, CL4 +0.019, CL5 -0.036

- NO: difference reaches minimum
- NO: holm p below 0.05 right sign
- NO: enough folds right sign
- yes: guard holds

- central critic (MAPPO_CF_silent - IPPO_CF_strict): +0.104 [0.078, 0.131], Holm p 0.0000: not decided (this endpoint failed)
- counterfactual credit (IPPO_CF_strict - strict_IPPO): -0.103 [-0.134, -0.071], Holm p 0.0000: not decided (this endpoint failed)

### cost_per_engaged (lower is better): **PASS**

Difference -0.3146 [-0.4035, -0.2257], Holm p 0.0000; minimum 0.0358 (strict_IPPO level 0.7165); guard: loss of E1 +0.5% (max 0.05)

By fold: CL1 -0.4921, CL2 -0.2121, CL3 -0.2182, CL4 -0.3395, CL5 -0.3112

- yes: difference reaches minimum
- yes: holm p below 0.05 right sign
- yes: enough folds right sign
- yes: guard holds

- central critic (MAPPO_CF_silent - IPPO_CF_strict): +0.0390 [-0.0115, 0.0895], Holm p 0.1266: FAIL
- counterfactual credit (IPPO_CF_strict - strict_IPPO): -0.3536 [-0.4502, -0.2570], Holm p 0.0000: PASS

**Conclusion:** On CasinoLimit, better engagement (E1) than strict IPPO is not shown. On CasinoLimit, better interaction depth than strict IPPO is not shown. On CasinoLimit too, centralised training with counterfactual credit gives better cheaper engagement (cost per engaged command) than strict IPPO, but the gain is not shown to need the central critic (CasinoLimit, three attackers at once; follow-up on previously analysed folds). It is a result about the credit rule, not about MAPPO over IPPO.

## Descriptive (decides nothing)

### primary

| arm / reference | E1 | depth | cost_per_engaged | exposed | cost_per_bundle | denial_rate | same_zone_tick_share | multi_stream_tick_share |
|---|---|---|---|---|---|---|---|---|
| strict_IPPO C00 | 20.629 | 7.708 | 0.717 | 0.628 | 44.215 | - | 0.202 | 0.403 |
| MAPPO_CF_silent C10 | 20.533 | 7.710 | 0.402 | 0.621 | 24.700 | - | 0.202 | 0.403 |
| IPPO_CF_strict C10 | 19.960 | 7.606 | 0.363 | 0.621 | 21.857 | - | 0.202 | 0.403 |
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
| MAPPO_CF_silent - strict_IPPO | -0.096 [-0.245, 0.053] | +0.002 [-0.021, 0.025] | -0.3146 [-0.4035, -0.2257] | -0.007 [-0.011, -0.004] |
| MAPPO_CF_silent - IPPO_CF_strict | +0.573 [0.395, 0.752] | +0.104 [0.078, 0.131] | +0.0390 [-0.0115, 0.0895] | -0.000 [-0.006, 0.006] |
| IPPO_CF_strict - strict_IPPO | -0.669 [-0.858, -0.480] | -0.103 [-0.134, -0.071] | -0.3536 [-0.4502, -0.2570] | -0.007 [-0.013, -0.001] |

| arm, by fold | CL1 | CL2 | CL3 | CL4 | CL5 |
|---|---|---|---|---|---|
| strict_IPPO C00 E1 / depth | 19.45 / 7.21 | 19.82 / 7.87 | 22.19 / 7.84 | 20.87 / 7.68 | 20.81 / 7.94 |
| MAPPO_CF_silent C10 E1 / depth | 19.37 / 7.20 | 19.81 / 7.91 | 22.14 / 7.84 | 20.81 / 7.70 | 20.54 / 7.91 |
| IPPO_CF_strict C10 E1 / depth | 18.38 / 7.01 | 19.45 / 7.80 | 22.01 / 7.82 | 20.28 / 7.61 | 19.68 / 7.78 |

### one_high_slot

| arm / reference | E1 | depth | cost_per_engaged | exposed | cost_per_bundle | denial_rate | same_zone_tick_share | multi_stream_tick_share |
|---|---|---|---|---|---|---|---|---|
| strict_IPPO C00 | 20.634 | 7.716 | 0.705 | 0.627 | 43.535 | - | 0.205 | 0.409 |
| MAPPO_CF_silent C10 | 20.557 | 7.723 | 0.398 | 0.620 | 24.484 | - | 0.205 | 0.409 |
| IPPO_CF_strict C10 | 19.980 | 7.613 | 0.359 | 0.620 | 21.672 | - | 0.205 | 0.409 |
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
| MAPPO_CF_silent - strict_IPPO | -0.077 [-0.227, 0.072] | +0.007 [-0.017, 0.030] | -0.3067 [-0.3914, -0.2221] | -0.008 [-0.012, -0.004] |
| MAPPO_CF_silent - IPPO_CF_strict | +0.577 [0.398, 0.756] | +0.110 [0.082, 0.138] | +0.0388 [-0.0112, 0.0889] | -0.001 [-0.007, 0.006] |
| IPPO_CF_strict - strict_IPPO | -0.654 [-0.851, -0.457] | -0.103 [-0.136, -0.071] | -0.3455 [-0.4383, -0.2528] | -0.007 [-0.013, -0.002] |

| arm, by fold | CL1 | CL2 | CL3 | CL4 | CL5 |
|---|---|---|---|---|---|
| strict_IPPO C00 E1 / depth | 19.41 / 7.22 | 19.77 / 7.88 | 22.17 / 7.82 | 20.97 / 7.73 | 20.84 / 7.92 |
| MAPPO_CF_silent C10 E1 / depth | 19.39 / 7.23 | 19.82 / 7.93 | 22.11 / 7.82 | 20.94 / 7.76 | 20.51 / 7.88 |
| IPPO_CF_strict C10 E1 / depth | 18.40 / 7.04 | 19.42 / 7.81 | 22.03 / 7.80 | 20.40 / 7.66 | 19.65 / 7.75 |

### no_dead_end_risk

| arm / reference | E1 | depth | cost_per_engaged | exposed | cost_per_bundle | denial_rate | same_zone_tick_share | multi_stream_tick_share |
|---|---|---|---|---|---|---|---|---|
| strict_IPPO C00 | 20.720 | 7.737 | 0.706 | 0.623 | 43.833 | - | 0.205 | 0.409 |
| MAPPO_CF_silent C10 | 20.568 | 7.724 | 0.398 | 0.619 | 24.485 | - | 0.205 | 0.409 |
| IPPO_CF_strict C10 | 20.156 | 7.648 | 0.356 | 0.613 | 21.687 | - | 0.205 | 0.409 |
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
| MAPPO_CF_silent - strict_IPPO | -0.152 [-0.306, 0.001] | -0.012 [-0.035, 0.010] | -0.3080 [-0.3945, -0.2216] | -0.004 [-0.007, -0.001] |
| MAPPO_CF_silent - IPPO_CF_strict | +0.412 [0.224, 0.601] | +0.076 [0.048, 0.105] | +0.0421 [-0.0070, 0.0912] | +0.006 [0.002, 0.009] |
| IPPO_CF_strict - strict_IPPO | -0.565 [-0.763, -0.366] | -0.089 [-0.122, -0.055] | -0.3501 [-0.4443, -0.2560] | -0.010 [-0.013, -0.006] |

| arm, by fold | CL1 | CL2 | CL3 | CL4 | CL5 |
|---|---|---|---|---|---|
| strict_IPPO C00 E1 / depth | 19.48 / 7.24 | 19.87 / 7.91 | 22.18 / 7.82 | 21.11 / 7.77 | 20.97 / 7.95 |
| MAPPO_CF_silent C10 E1 / depth | 19.39 / 7.23 | 19.82 / 7.93 | 22.11 / 7.82 | 20.95 / 7.76 | 20.56 / 7.89 |
| IPPO_CF_strict C10 E1 / depth | 18.55 / 7.07 | 19.55 / 7.84 | 22.09 / 7.81 | 20.58 / 7.70 | 20.01 / 7.81 |

### staggered_starts

| arm / reference | E1 | depth | cost_per_engaged | exposed | cost_per_bundle | denial_rate | same_zone_tick_share | multi_stream_tick_share |
|---|---|---|---|---|---|---|---|---|
| strict_IPPO C00 | 20.647 | 7.719 | 0.700 | 0.627 | 43.237 | - | 0.239 | 0.407 |
| MAPPO_CF_silent C10 | 20.569 | 7.723 | 0.386 | 0.619 | 23.748 | - | 0.239 | 0.407 |
| IPPO_CF_strict C10 | 20.019 | 7.619 | 0.347 | 0.620 | 21.001 | - | 0.239 | 0.407 |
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
| MAPPO_CF_silent - strict_IPPO | -0.078 [-0.225, 0.069] | +0.004 [-0.019, 0.027] | -0.3140 [-0.4016, -0.2264] | -0.008 [-0.012, -0.004] |
| MAPPO_CF_silent - IPPO_CF_strict | +0.550 [0.379, 0.720] | +0.104 [0.078, 0.130] | +0.0385 [-0.0123, 0.0894] | -0.001 [-0.007, 0.005] |
| IPPO_CF_strict - strict_IPPO | -0.628 [-0.820, -0.436] | -0.100 [-0.133, -0.068] | -0.3525 [-0.4482, -0.2568] | -0.007 [-0.013, -0.002] |

| arm, by fold | CL1 | CL2 | CL3 | CL4 | CL5 |
|---|---|---|---|---|---|
| strict_IPPO C00 E1 / depth | 19.42 / 7.22 | 19.82 / 7.89 | 22.17 / 7.83 | 20.98 / 7.74 | 20.85 / 7.92 |
| MAPPO_CF_silent C10 E1 / depth | 19.39 / 7.23 | 19.88 / 7.93 | 22.13 / 7.83 | 20.90 / 7.75 | 20.54 / 7.88 |
| IPPO_CF_strict C10 E1 / depth | 18.44 / 7.05 | 19.53 / 7.83 | 21.99 / 7.80 | 20.41 / 7.66 | 19.72 / 7.75 |

Best fixed response chosen per (fold, seed): CL1/s10 decoy_network_resource, CL2/s10 decoy_network_resource, CL3/s10 decoy_network_resource, CL4/s10 decoy_network_resource, CL5/s10 decoy_network_resource, CL1/s11 decoy_network_resource, CL2/s11 decoy_network_resource, CL3/s11 decoy_network_resource, CL4/s11 decoy_network_resource, CL5/s11 decoy_network_resource, CL1/s12 decoy_network_resource, CL2/s12 decoy_network_resource, CL3/s12 decoy_network_resource, CL4/s12 decoy_network_resource, CL5/s12 decoy_network_resource, CL1/s13 decoy_network_resource, CL2/s13 decoy_network_resource, CL3/s13 decoy_network_resource, CL4/s13 decoy_network_resource, CL5/s13 decoy_network_resource, CL1/s14 decoy_network_resource, CL2/s14 decoy_network_resource, CL3/s14 decoy_network_resource, CL4/s14 decoy_network_resource, CL5/s14 decoy_network_resource, CL1/s15 decoy_network_resource, CL2/s15 decoy_network_resource, CL3/s15 decoy_network_resource, CL4/s15 decoy_network_resource, CL5/s15 decoy_network_resource, CL1/s16 decoy_network_resource, CL2/s16 decoy_network_resource, CL3/s16 decoy_network_resource, CL4/s16 decoy_network_resource, CL5/s16 decoy_network_resource, CL1/s17 decoy_network_resource, CL2/s17 decoy_network_resource, CL3/s17 decoy_network_resource, CL4/s17 decoy_network_resource, CL5/s17 decoy_network_resource, CL1/s18 decoy_network_resource, CL2/s18 decoy_network_resource, CL3/s18 decoy_network_resource, CL4/s18 decoy_network_resource, CL5/s18 decoy_network_resource, CL1/s19 decoy_network_resource, CL2/s19 decoy_network_resource, CL3/s19 decoy_network_resource, CL4/s19 decoy_network_resource, CL5/s19 decoy_network_resource

