# EEMARL v2 multi-front coordination pilot 0.1 (2026-12-21): held-out summary

400 cells (5 folds x 10 seeds). Exploratory: every run was already used in earlier studies of this project, the overlap of the three attacks is synthetic, and each fold tests new runs of attack families that were seen in training. Intervals cover training randomness only.

## Decision (criteria locked before the first cell)

Main contrast: **MAPPO_CF - IPPO**

### E1: **PASS**

+1.14 [1.00, 1.27], folds + 5/5, Holm p 0.0000; loss of P1 -0.022

By fold: MF1 +0.65, MF2 +1.55, MF3 +1.23, MF4 +0.87, MF5 +1.38. Mean over the folds not seen in the development check: +0.92

- yes: difference at least minimum
- yes: holm p below 0.05
- yes: folds same direction
- yes: other metric kept

- central critic (MAPPO_CF - IPPO_CF): +0.04 [-0.06, 0.13], folds + 2/5, Holm p 0.4654: FAIL
- counterfactual credit (MAPPO_CF - MAPPO): +1.24 [1.11, 1.37], folds + 5/5, Holm p 0.0000: PASS
- counterfactual, not only one-step (MAPPO_CF - MAPPO_TD): +0.37 [0.26, 0.48], folds + 4/5, Holm p 0.0000: PASS
- also better than one-step IPPO (MAPPO_CF - IPPO_TD): +0.13 [-0.01, 0.28], folds + 3/5, Holm p 0.1224: FAIL
- not only faster than IPPO (MAPPO_CF - IPPO_long): +0.56 [0.42, 0.71], folds + 5/5, Holm p 0.0000: PASS
- announcements (MAPPO_CF - MAPPO_CF_silent): +0.11 [0.02, 0.21], folds + 3/5, Holm p 0.0723: FAIL

### P1: **FAIL**

+0.022 [0.008, 0.036], folds + 4/5, Holm p 0.0023; loss of E1 -11.6%

By fold: MF1 +0.035, MF2 +0.016, MF3 -0.007, MF4 +0.005, MF5 +0.061. Mean over the folds not seen in the development check: +0.011

- NO: difference at least minimum
- yes: holm p below 0.05
- yes: folds same direction
- yes: other metric kept

- central critic (MAPPO_CF - IPPO_CF): +0.015 [0.008, 0.022], folds + 5/5, Holm p 0.0003: not decided (this endpoint failed)
- counterfactual credit (MAPPO_CF - MAPPO): +0.036 [0.021, 0.051], folds + 5/5, Holm p 0.0001: not decided (this endpoint failed)
- counterfactual, not only one-step (MAPPO_CF - MAPPO_TD): +0.005 [-0.003, 0.013], folds + 3/5, Holm p 0.5728: not decided (this endpoint failed)
- also better than one-step IPPO (MAPPO_CF - IPPO_TD): +0.052 [0.041, 0.063], folds + 5/5, Holm p 0.0000: not decided (this endpoint failed)
- not only faster than IPPO (MAPPO_CF - IPPO_long): +0.008 [-0.004, 0.019], folds + 3/5, Holm p 0.5728: not decided (this endpoint failed)
- announcements (MAPPO_CF - MAPPO_CF_silent): -0.002 [-0.011, 0.007], folds + 2/5, Holm p 0.6521: not decided (this endpoint failed)

**Conclusion:** The counterfactual credit rule gives better engagement (E1) than IPPO in this three-attack world, but the gain is not shown to need the central critic. It is a result about the credit rule, not about MAPPO over IPPO. It also gives better engagement (E1) than IPPO trained three times as long. Better protection (P1) than IPPO is not shown.

## primary

| Arm | P1 | E1 | joint_protection | reward_per_bundle | cost_per_bundle | exposed | depth | denial_rate | useful_high_share | lure_engagements_per_bundle | handoffs_reserved_per_bundle | redirects_engaged_per_bundle | lure_chains_per_bundle | dead_ends_per_bundle | dead_end_exposures_per_bundle |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| IPPO | 0.347 | 9.819 | 0.045 | 18.024 | 20.762 | 0.365 | 6.487 | 0.010 | 0.962 | 2.165 | 1.821 | 0.740 | 0.709 | 0.207 | 0.079 |
| MAPPO | 0.334 | 9.714 | 0.039 | 17.354 | 21.163 | 0.358 | 6.639 | 0.012 | 0.951 | 2.124 | 1.779 | 0.705 | 0.671 | 0.219 | 0.088 |
| MAPPO_CF | 0.369 | 10.954 | 0.049 | 23.735 | 21.615 | 0.348 | 9.128 | 0.007 | 0.855 | 4.421 | 4.067 | 1.586 | 1.208 | 0.134 | 0.053 |
| IPPO_CF | 0.354 | 10.918 | 0.041 | 22.233 | 22.880 | 0.372 | 9.237 | 0.031 | 0.729 | 7.042 | 6.213 | 3.878 | 0.841 | 0.327 | 0.128 |
| MAPPO_CF_silent | 0.371 | 10.843 | 0.052 | 21.665 | 22.755 | 0.357 | 8.828 | 0.003 | 0.851 | 4.095 | 3.696 | 1.338 | 1.173 | 0.191 | 0.074 |
| IPPO_TD | 0.317 | 10.820 | 0.029 | 19.798 | 23.803 | 0.361 | 8.704 | 0.072 | 0.774 | 4.795 | 4.104 | 2.317 | 0.789 | 0.393 | 0.155 |
| MAPPO_TD | 0.364 | 10.585 | 0.050 | 18.696 | 24.302 | 0.354 | 7.873 | 0.012 | 0.875 | 3.410 | 3.037 | 1.190 | 0.965 | 0.169 | 0.067 |
| IPPO_long | 0.362 | 10.392 | 0.048 | 20.741 | 21.965 | 0.346 | 8.102 | 0.010 | 0.874 | 3.319 | 2.985 | 1.357 | 1.036 | 0.149 | 0.059 |

| Contrast | P1 | E1 | reward per bundle | cost per bundle |
|---|---|---|---|---|
| MAPPO_CF - IPPO | +0.022 [0.008, 0.036], folds + 4/5 | +1.14 [1.00, 1.27], folds + 5/5 | +5.71 [4.68, 6.75], folds + 5/5 | +0.85 [0.04, 1.67], folds + 4/5 |
| MAPPO_CF - IPPO_CF | +0.015 [0.008, 0.022], folds + 5/5 | +0.04 [-0.06, 0.13], folds + 2/5 | +1.50 [0.55, 2.46], folds + 4/5 | -1.26 [-2.00, -0.53], folds + 1/5 |
| MAPPO_CF - MAPPO | +0.036 [0.021, 0.051], folds + 5/5 | +1.24 [1.11, 1.37], folds + 5/5 | +6.38 [4.86, 7.90], folds + 5/5 | +0.45 [-0.75, 1.66], folds + 4/5 |
| MAPPO_CF - MAPPO_TD | +0.005 [-0.003, 0.013], folds + 3/5 | +0.37 [0.26, 0.48], folds + 4/5 | +5.04 [3.87, 6.21], folds + 5/5 | -2.69 [-3.70, -1.67], folds + 0/5 |
| MAPPO_CF - IPPO_TD | +0.052 [0.041, 0.063], folds + 5/5 | +0.13 [-0.01, 0.28], folds + 3/5 | +3.94 [2.99, 4.89], folds + 5/5 | -2.19 [-2.74, -1.64], folds + 0/5 |
| MAPPO_CF - IPPO_long | +0.008 [-0.004, 0.019], folds + 3/5 | +0.56 [0.42, 0.71], folds + 5/5 | +2.99 [1.55, 4.44], folds + 5/5 | -0.35 [-1.59, 0.89], folds + 2/5 |
| MAPPO_CF - MAPPO_CF_silent | -0.002 [-0.011, 0.007], folds + 2/5 | +0.11 [0.02, 0.21], folds + 3/5 | +2.07 [1.10, 3.04], folds + 3/5 | -1.14 [-2.09, -0.19], folds + 3/5 |
| MAPPO - IPPO | -0.014 [-0.030, 0.003], folds + 1/5 | -0.10 [-0.25, 0.04], folds + 1/5 | -0.67 [-2.04, 0.70], folds + 1/5 | +0.40 [-0.76, 1.57], folds + 3/5 |
| MAPPO_TD - IPPO_TD | +0.047 [0.035, 0.059], folds + 5/5 | -0.23 [-0.38, -0.08], folds + 1/5 | -1.10 [-2.41, 0.21], folds + 2/5 | +0.50 [-0.56, 1.56], folds + 4/5 |
| IPPO_CF - IPPO | +0.007 [-0.008, 0.022], folds + 3/5 | +1.10 [0.98, 1.22], folds + 5/5 | +4.21 [3.33, 5.08], folds + 5/5 | +2.12 [1.44, 2.79], folds + 4/5 |
| IPPO_TD - IPPO | -0.030 [-0.047, -0.013], folds + 1/5 | +1.00 [0.84, 1.16], folds + 5/5 | +1.77 [0.75, 2.80], folds + 4/5 | +3.04 [2.19, 3.89], folds + 5/5 |
| MAPPO_TD - MAPPO | +0.031 [0.016, 0.046], folds + 5/5 | +0.87 [0.71, 1.03], folds + 5/5 | +1.34 [-0.35, 3.04], folds + 4/5 | +3.14 [1.74, 4.54], folds + 5/5 |

## one_high_slot

| Arm | P1 | E1 | joint_protection | reward_per_bundle | cost_per_bundle | exposed | depth | denial_rate | useful_high_share | lure_engagements_per_bundle | handoffs_reserved_per_bundle | redirects_engaged_per_bundle | lure_chains_per_bundle | dead_ends_per_bundle | dead_end_exposures_per_bundle |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| IPPO | 0.254 | 7.793 | 0.005 | 15.665 | 15.937 | 0.332 | 5.916 | 0.204 | 0.956 | 2.216 | 1.814 | 0.644 | 0.601 | 0.265 | 0.107 |
| MAPPO | 0.245 | 7.784 | 0.005 | 15.166 | 16.355 | 0.331 | 6.065 | 0.204 | 0.952 | 2.114 | 1.688 | 0.598 | 0.552 | 0.297 | 0.122 |
| MAPPO_CF | 0.281 | 8.746 | 0.007 | 20.668 | 16.659 | 0.319 | 8.458 | 0.197 | 0.830 | 4.466 | 4.046 | 1.530 | 1.112 | 0.217 | 0.089 |
| IPPO_CF | 0.257 | 8.745 | 0.004 | 20.031 | 17.023 | 0.339 | 8.551 | 0.277 | 0.718 | 6.856 | 5.989 | 3.653 | 0.613 | 0.382 | 0.155 |
| MAPPO_CF_silent | 0.270 | 8.473 | 0.007 | 18.469 | 16.838 | 0.339 | 7.996 | 0.207 | 0.844 | 4.123 | 3.542 | 1.237 | 1.008 | 0.392 | 0.165 |
| IPPO_TD | 0.242 | 8.292 | 0.003 | 17.926 | 16.571 | 0.329 | 8.043 | 0.351 | 0.779 | 4.759 | 4.006 | 2.050 | 0.498 | 0.463 | 0.181 |
| MAPPO_TD | 0.274 | 8.361 | 0.005 | 16.595 | 18.407 | 0.318 | 7.172 | 0.221 | 0.878 | 3.504 | 3.065 | 1.065 | 0.807 | 0.243 | 0.098 |
| IPPO_long | 0.275 | 8.316 | 0.005 | 18.156 | 16.944 | 0.312 | 7.448 | 0.212 | 0.859 | 3.366 | 2.984 | 1.158 | 0.766 | 0.189 | 0.075 |

| Contrast | P1 | E1 | reward per bundle | cost per bundle |
|---|---|---|---|---|
| MAPPO_CF - IPPO | +0.027 [0.015, 0.040], folds + 4/5 | +0.95 [0.83, 1.07], folds + 5/5 | +5.00 [3.99, 6.02], folds + 5/5 | +0.72 [0.04, 1.41], folds + 4/5 |
| MAPPO_CF - IPPO_CF | +0.023 [0.016, 0.030], folds + 5/5 | +0.00 [-0.09, 0.09], folds + 3/5 | +0.64 [-0.14, 1.42], folds + 4/5 | -0.36 [-0.83, 0.10], folds + 2/5 |
| MAPPO_CF - MAPPO | +0.035 [0.022, 0.049], folds + 4/5 | +0.96 [0.84, 1.08], folds + 5/5 | +5.50 [4.16, 6.84], folds + 5/5 | +0.30 [-0.53, 1.13], folds + 4/5 |
| MAPPO_CF - MAPPO_TD | +0.007 [-0.001, 0.016], folds + 2/5 | +0.38 [0.26, 0.51], folds + 4/5 | +4.07 [3.05, 5.09], folds + 5/5 | -1.75 [-2.44, -1.06], folds + 0/5 |
| MAPPO_CF - IPPO_TD | +0.038 [0.030, 0.047], folds + 5/5 | +0.45 [0.29, 0.62], folds + 4/5 | +2.74 [1.68, 3.80], folds + 5/5 | +0.09 [-0.40, 0.57], folds + 2/5 |
| MAPPO_CF - IPPO_long | +0.005 [-0.002, 0.013], folds + 4/5 | +0.43 [0.31, 0.55], folds + 5/5 | +2.51 [1.34, 3.69], folds + 5/5 | -0.29 [-1.07, 0.50], folds + 2/5 |
| MAPPO_CF - MAPPO_CF_silent | +0.011 [0.005, 0.017], folds + 4/5 | +0.27 [0.18, 0.36], folds + 5/5 | +2.20 [1.47, 2.93], folds + 5/5 | -0.18 [-0.68, 0.33], folds + 3/5 |
| MAPPO - IPPO | -0.008 [-0.024, 0.007], folds + 2/5 | -0.01 [-0.12, 0.10], folds + 3/5 | -0.50 [-1.77, 0.77], folds + 2/5 | +0.42 [-0.53, 1.36], folds + 3/5 |
| MAPPO_TD - IPPO_TD | +0.031 [0.021, 0.042], folds + 5/5 | +0.07 [-0.09, 0.23], folds + 2/5 | -1.33 [-2.58, -0.08], folds + 2/5 | +1.84 [1.01, 2.67], folds + 5/5 |
| IPPO_CF - IPPO | +0.004 [-0.011, 0.019], folds + 3/5 | +0.95 [0.83, 1.07], folds + 5/5 | +4.37 [3.45, 5.28], folds + 5/5 | +1.09 [0.55, 1.62], folds + 5/5 |
| IPPO_TD - IPPO | -0.011 [-0.028, 0.005], folds + 1/5 | +0.50 [0.34, 0.65], folds + 4/5 | +2.26 [1.23, 3.29], folds + 4/5 | +0.63 [-0.02, 1.29], folds + 4/5 |
| MAPPO_TD - MAPPO | +0.028 [0.012, 0.044], folds + 5/5 | +0.58 [0.41, 0.75], folds + 5/5 | +1.43 [-0.12, 2.98], folds + 4/5 | +2.05 [1.08, 3.02], folds + 5/5 |

## no_dead_end_risk

| Arm | P1 | E1 | joint_protection | reward_per_bundle | cost_per_bundle | exposed | depth | denial_rate | useful_high_share | lure_engagements_per_bundle | handoffs_reserved_per_bundle | redirects_engaged_per_bundle | lure_chains_per_bundle | dead_ends_per_bundle | dead_end_exposures_per_bundle |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| IPPO | 0.364 | 9.920 | 0.049 | 18.855 | 20.813 | 0.343 | 6.577 | 0.010 | 0.961 | 2.318 | 1.906 | 0.774 | 0.740 | 0.268 | 0.000 |
| MAPPO | 0.348 | 9.818 | 0.045 | 18.176 | 21.227 | 0.336 | 6.711 | 0.012 | 0.950 | 2.258 | 1.853 | 0.736 | 0.699 | 0.263 | 0.000 |
| MAPPO_CF | 0.383 | 11.068 | 0.056 | 24.504 | 21.704 | 0.334 | 9.224 | 0.007 | 0.854 | 4.562 | 4.188 | 1.645 | 1.251 | 0.144 | 0.000 |
| IPPO_CF | 0.374 | 11.142 | 0.050 | 23.763 | 23.010 | 0.342 | 9.430 | 0.031 | 0.727 | 7.340 | 6.453 | 4.020 | 0.893 | 0.353 | 0.000 |
| MAPPO_CF_silent | 0.384 | 10.949 | 0.057 | 22.426 | 22.838 | 0.342 | 8.912 | 0.003 | 0.849 | 4.248 | 3.819 | 1.396 | 1.210 | 0.206 | 0.000 |
| IPPO_TD | 0.337 | 11.110 | 0.035 | 21.775 | 23.913 | 0.325 | 8.950 | 0.072 | 0.772 | 5.109 | 4.333 | 2.430 | 0.833 | 0.449 | 0.000 |
| MAPPO_TD | 0.379 | 10.670 | 0.052 | 19.360 | 24.388 | 0.335 | 7.939 | 0.012 | 0.874 | 3.511 | 3.117 | 1.230 | 1.000 | 0.186 | 0.000 |
| IPPO_long | 0.371 | 10.475 | 0.052 | 21.289 | 22.012 | 0.333 | 8.170 | 0.010 | 0.873 | 3.399 | 3.047 | 1.375 | 1.046 | 0.155 | 0.000 |

| Contrast | P1 | E1 | reward per bundle | cost per bundle |
|---|---|---|---|---|
| MAPPO_CF - IPPO | +0.019 [0.006, 0.033], folds + 4/5 | +1.15 [1.02, 1.28], folds + 5/5 | +5.65 [4.66, 6.64], folds + 5/5 | +0.89 [0.09, 1.69], folds + 4/5 |
| MAPPO_CF - IPPO_CF | +0.008 [0.001, 0.015], folds + 4/5 | -0.07 [-0.17, 0.02], folds + 1/5 | +0.74 [-0.12, 1.60], folds + 4/5 | -1.31 [-2.04, -0.57], folds + 1/5 |
| MAPPO_CF - MAPPO | +0.035 [0.020, 0.050], folds + 5/5 | +1.25 [1.13, 1.37], folds + 5/5 | +6.33 [4.94, 7.72], folds + 5/5 | +0.48 [-0.74, 1.69], folds + 4/5 |
| MAPPO_CF - MAPPO_TD | +0.004 [-0.005, 0.013], folds + 3/5 | +0.40 [0.28, 0.52], folds + 4/5 | +5.14 [3.97, 6.31], folds + 5/5 | -2.68 [-3.71, -1.66], folds + 0/5 |
| MAPPO_CF - IPPO_TD | +0.046 [0.034, 0.058], folds + 5/5 | -0.04 [-0.16, 0.08], folds + 3/5 | +2.73 [1.99, 3.47], folds + 5/5 | -2.21 [-2.76, -1.66], folds + 0/5 |
| MAPPO_CF - IPPO_long | +0.012 [0.000, 0.024], folds + 4/5 | +0.59 [0.45, 0.74], folds + 5/5 | +3.22 [1.72, 4.71], folds + 5/5 | -0.31 [-1.54, 0.92], folds + 2/5 |
| MAPPO_CF - MAPPO_CF_silent | -0.001 [-0.008, 0.007], folds + 3/5 | +0.12 [0.04, 0.20], folds + 4/5 | +2.08 [1.06, 3.09], folds + 4/5 | -1.13 [-2.08, -0.19], folds + 3/5 |
| MAPPO - IPPO | -0.016 [-0.032, 0.000], folds + 1/5 | -0.10 [-0.24, 0.04], folds + 2/5 | -0.68 [-1.98, 0.62], folds + 1/5 | +0.41 [-0.75, 1.58], folds + 2/5 |
| MAPPO_TD - IPPO_TD | +0.042 [0.030, 0.054], folds + 5/5 | -0.44 [-0.58, -0.30], folds + 0/5 | -2.41 [-3.63, -1.20], folds + 0/5 | +0.47 [-0.60, 1.55], folds + 4/5 |
| IPPO_CF - IPPO | +0.011 [-0.004, 0.025], folds + 2/5 | +1.22 [1.11, 1.34], folds + 5/5 | +4.91 [4.09, 5.73], folds + 5/5 | +2.20 [1.52, 2.87], folds + 5/5 |
| IPPO_TD - IPPO | -0.027 [-0.043, -0.010], folds + 1/5 | +1.19 [1.06, 1.32], folds + 5/5 | +2.92 [1.86, 3.98], folds + 4/5 | +3.10 [2.26, 3.94], folds + 5/5 |
| MAPPO_TD - MAPPO | +0.031 [0.015, 0.047], folds + 5/5 | +0.85 [0.68, 1.02], folds + 5/5 | +1.18 [-0.47, 2.84], folds + 4/5 | +3.16 [1.75, 4.58], folds + 5/5 |

## staggered_starts

| Arm | P1 | E1 | joint_protection | reward_per_bundle | cost_per_bundle | exposed | depth | denial_rate | useful_high_share | lure_engagements_per_bundle | handoffs_reserved_per_bundle | redirects_engaged_per_bundle | lure_chains_per_bundle | dead_ends_per_bundle | dead_end_exposures_per_bundle |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| IPPO | 0.323 | 9.703 | 0.037 | 16.796 | 20.705 | 0.387 | 6.342 | 0.005 | 0.952 | 2.029 | 1.485 | 0.573 | 0.540 | 0.439 | 0.173 |
| MAPPO | 0.313 | 9.655 | 0.034 | 16.185 | 21.168 | 0.382 | 6.493 | 0.005 | 0.946 | 1.967 | 1.434 | 0.530 | 0.498 | 0.428 | 0.174 |
| MAPPO_CF | 0.363 | 10.669 | 0.045 | 22.547 | 20.798 | 0.363 | 8.741 | 0.002 | 0.885 | 4.031 | 3.582 | 1.276 | 1.037 | 0.252 | 0.097 |
| IPPO_CF | 0.351 | 10.767 | 0.038 | 21.908 | 21.883 | 0.377 | 8.862 | 0.022 | 0.774 | 6.369 | 5.489 | 3.206 | 0.703 | 0.395 | 0.157 |
| MAPPO_CF_silent | 0.356 | 10.596 | 0.044 | 20.550 | 22.027 | 0.373 | 8.489 | 0.001 | 0.872 | 3.695 | 3.204 | 1.101 | 0.947 | 0.303 | 0.119 |
| IPPO_TD | 0.312 | 10.873 | 0.027 | 20.041 | 22.924 | 0.368 | 8.409 | 0.050 | 0.819 | 4.300 | 3.613 | 1.890 | 0.670 | 0.395 | 0.152 |
| MAPPO_TD | 0.354 | 10.427 | 0.042 | 17.864 | 23.780 | 0.365 | 7.582 | 0.005 | 0.879 | 3.227 | 2.768 | 1.010 | 0.813 | 0.270 | 0.106 |
| IPPO_long | 0.356 | 10.232 | 0.043 | 19.984 | 21.578 | 0.352 | 7.891 | 0.005 | 0.877 | 3.133 | 2.748 | 1.183 | 0.878 | 0.204 | 0.078 |

| Contrast | P1 | E1 | reward per bundle | cost per bundle |
|---|---|---|---|---|
| MAPPO_CF - IPPO | +0.040 [0.027, 0.053], folds + 4/5 | +0.97 [0.80, 1.13], folds + 5/5 | +5.75 [4.73, 6.78], folds + 5/5 | +0.09 [-0.84, 1.03], folds + 3/5 |
| MAPPO_CF - IPPO_CF | +0.012 [0.005, 0.019], folds + 4/5 | -0.10 [-0.22, 0.02], folds + 2/5 | +0.64 [-0.29, 1.57], folds + 4/5 | -1.09 [-1.87, -0.30], folds + 1/5 |
| MAPPO_CF - MAPPO | +0.050 [0.037, 0.064], folds + 5/5 | +1.01 [0.90, 1.13], folds + 5/5 | +6.36 [4.99, 7.73], folds + 5/5 | -0.37 [-1.64, 0.90], folds + 3/5 |
| MAPPO_CF - MAPPO_TD | +0.009 [-0.002, 0.019], folds + 4/5 | +0.24 [0.10, 0.39], folds + 4/5 | +4.68 [3.53, 5.84], folds + 5/5 | -2.98 [-4.02, -1.94], folds + 0/5 |
| MAPPO_CF - IPPO_TD | +0.051 [0.038, 0.064], folds + 5/5 | -0.20 [-0.36, -0.04], folds + 0/5 | +2.51 [1.69, 3.33], folds + 5/5 | -2.13 [-2.69, -1.56], folds + 1/5 |
| MAPPO_CF - IPPO_long | +0.008 [-0.004, 0.019], folds + 3/5 | +0.44 [0.29, 0.59], folds + 4/5 | +2.56 [1.16, 3.96], folds + 5/5 | -0.78 [-1.89, 0.33], folds + 0/5 |
| MAPPO_CF - MAPPO_CF_silent | +0.007 [0.001, 0.013], folds + 3/5 | +0.07 [-0.04, 0.19], folds + 3/5 | +2.00 [1.14, 2.86], folds + 4/5 | -1.23 [-1.91, -0.55], folds + 2/5 |
| MAPPO - IPPO | -0.010 [-0.025, 0.004], folds + 1/5 | -0.05 [-0.19, 0.10], folds + 2/5 | -0.61 [-1.71, 0.49], folds + 2/5 | +0.46 [-0.61, 1.54], folds + 2/5 |
| MAPPO_TD - IPPO_TD | +0.042 [0.026, 0.058], folds + 5/5 | -0.45 [-0.63, -0.26], folds + 0/5 | -2.18 [-3.41, -0.95], folds + 1/5 | +0.86 [-0.16, 1.88], folds + 4/5 |
| IPPO_CF - IPPO | +0.028 [0.012, 0.044], folds + 4/5 | +1.06 [0.92, 1.20], folds + 5/5 | +5.11 [4.33, 5.89], folds + 5/5 | +1.18 [0.52, 1.84], folds + 4/5 |
| IPPO_TD - IPPO | -0.011 [-0.028, 0.006], folds + 2/5 | +1.17 [1.00, 1.33], folds + 5/5 | +3.24 [2.27, 4.22], folds + 5/5 | +2.22 [1.43, 3.01], folds + 5/5 |
| MAPPO_TD - MAPPO | +0.042 [0.026, 0.057], folds + 5/5 | +0.77 [0.62, 0.93], folds + 5/5 | +1.68 [0.07, 3.29], folds + 4/5 | +2.61 [1.24, 3.99], folds + 5/5 |

## muted

| Arm | P1 | E1 | joint_protection | reward_per_bundle | cost_per_bundle | exposed | depth | denial_rate | useful_high_share | lure_engagements_per_bundle | handoffs_reserved_per_bundle | redirects_engaged_per_bundle | lure_chains_per_bundle | dead_ends_per_bundle | dead_end_exposures_per_bundle |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| IPPO | 0.348 | 9.847 | 0.046 | 17.766 | 21.042 | 0.370 | 6.480 | 0.015 | 0.957 | 2.138 | 1.786 | 0.730 | 0.699 | 0.218 | 0.086 |
| MAPPO | 0.337 | 9.765 | 0.044 | 16.980 | 21.624 | 0.363 | 6.619 | 0.016 | 0.945 | 2.101 | 1.752 | 0.693 | 0.660 | 0.217 | 0.088 |
| MAPPO_CF | 0.359 | 10.813 | 0.047 | 22.488 | 21.821 | 0.363 | 8.978 | 0.011 | 0.846 | 4.285 | 3.796 | 1.466 | 1.148 | 0.289 | 0.116 |
| IPPO_CF | 0.324 | 10.553 | 0.033 | 20.241 | 22.088 | 0.417 | 8.880 | 0.042 | 0.756 | 6.394 | 5.205 | 3.275 | 0.727 | 0.811 | 0.313 |
| MAPPO_CF_silent | 0.369 | 10.823 | 0.052 | 21.445 | 22.756 | 0.364 | 8.786 | 0.003 | 0.850 | 4.083 | 3.685 | 1.336 | 1.168 | 0.189 | 0.081 |
| IPPO_TD | 0.300 | 10.461 | 0.027 | 17.844 | 23.432 | 0.391 | 8.420 | 0.077 | 0.785 | 4.435 | 3.468 | 1.912 | 0.697 | 0.725 | 0.279 |
| MAPPO_TD | 0.353 | 10.465 | 0.045 | 17.775 | 24.294 | 0.366 | 7.739 | 0.017 | 0.878 | 3.207 | 2.716 | 1.020 | 0.901 | 0.318 | 0.124 |
| IPPO_long | 0.327 | 9.844 | 0.041 | 17.146 | 21.424 | 0.398 | 7.518 | 0.019 | 0.908 | 2.655 | 1.862 | 0.796 | 0.664 | 0.681 | 0.276 |

| Contrast | P1 | E1 | reward per bundle | cost per bundle |
|---|---|---|---|---|
| MAPPO_CF - IPPO | +0.012 [-0.003, 0.027], folds + 3/5 | +0.97 [0.80, 1.13], folds + 5/5 | +4.72 [3.72, 5.72], folds + 4/5 | +0.78 [-0.21, 1.77], folds + 4/5 |
| MAPPO_CF - IPPO_CF | +0.035 [0.022, 0.049], folds + 5/5 | +0.26 [0.10, 0.42], folds + 5/5 | +2.25 [1.45, 3.04], folds + 4/5 | -0.27 [-1.25, 0.72], folds + 2/5 |
| MAPPO_CF - MAPPO | +0.023 [0.005, 0.041], folds + 4/5 | +1.05 [0.89, 1.21], folds + 5/5 | +5.51 [4.11, 6.91], folds + 5/5 | +0.20 [-1.17, 1.57], folds + 3/5 |
| MAPPO_CF - MAPPO_TD | +0.006 [-0.006, 0.019], folds + 3/5 | +0.35 [0.19, 0.50], folds + 5/5 | +4.71 [3.72, 5.70], folds + 5/5 | -2.47 [-3.56, -1.38], folds + 0/5 |
| MAPPO_CF - IPPO_TD | +0.060 [0.045, 0.074], folds + 5/5 | +0.35 [0.18, 0.52], folds + 5/5 | +4.64 [3.71, 5.58], folds + 5/5 | -1.61 [-2.39, -0.83], folds + 0/5 |
| MAPPO_CF - IPPO_long | +0.032 [0.013, 0.051], folds + 5/5 | +0.97 [0.74, 1.19], folds + 5/5 | +5.34 [3.85, 6.83], folds + 5/5 | +0.40 [-1.13, 1.92], folds + 3/5 |
| MAPPO_CF - MAPPO_CF_silent | -0.010 [-0.020, 0.001], folds + 1/5 | -0.01 [-0.14, 0.12], folds + 2/5 | +1.04 [0.13, 1.95], folds + 2/5 | -0.93 [-1.88, 0.01], folds + 4/5 |
| MAPPO - IPPO | -0.011 [-0.028, 0.006], folds + 2/5 | -0.08 [-0.22, 0.06], folds + 1/5 | -0.79 [-2.20, 0.63], folds + 1/5 | +0.58 [-0.59, 1.76], folds + 3/5 |
| MAPPO_TD - IPPO_TD | +0.053 [0.040, 0.066], folds + 5/5 | +0.00 [-0.16, 0.17], folds + 2/5 | -0.07 [-1.40, 1.26], folds + 2/5 | +0.86 [-0.24, 1.96], folds + 5/5 |
| IPPO_CF - IPPO | -0.024 [-0.040, -0.007], folds + 0/5 | +0.71 [0.55, 0.86], folds + 4/5 | +2.48 [1.39, 3.56], folds + 4/5 | +1.05 [0.27, 1.83], folds + 4/5 |
| IPPO_TD - IPPO | -0.048 [-0.066, -0.029], folds + 0/5 | +0.61 [0.45, 0.78], folds + 4/5 | +0.08 [-1.12, 1.27], folds + 4/5 | +2.39 [1.49, 3.29], folds + 5/5 |
| MAPPO_TD - MAPPO | +0.016 [0.001, 0.032], folds + 5/5 | +0.70 [0.54, 0.86], folds + 5/5 | +0.80 [-0.82, 2.41], folds + 2/5 | +2.67 [1.04, 4.30], folds + 5/5 |

