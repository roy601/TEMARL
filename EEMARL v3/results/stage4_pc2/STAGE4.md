# Stage 4: multi-agent PPO from the behaviour-cloned joint rule (development pilot)

EEMARL v3 stage 4 0.1 (2026-12-27); written 2026-12-27T16:43:22. CAM-LDS, team inputs, folds MF1, MF4, seeds 10-14, the learners' own score bundles (select runs, 240 per seed). Development data, not an independent evaluation; values not tuned. `w` = warm-start scale of the BC logits.

| Arm | Cells | E1 | P1 | depth | cost per engaged | chosen = start | chosen = last update | final λ | minutes |
|---|---|---|---|---|---|---|---|---|---|
| start (Stage 3 BC = joint:predicted) | – | 10.583 | 0.258 | 8.191 | 0.641 | – | – | – | – |
| mappo_cf w0.25 | 10 | 10.782 | 0.287 | 8.463 | 0.650 | 1 | 2 | 0.00 | 23.3 |
| mappo_cf w0.125 | 10 | 10.840 | 0.307 | 8.685 | 0.614 | 0 | 1 | 0.00 | 23.2 |
| ippo w0.25 | 10 | 10.590 | 0.258 | 8.198 | 0.644 | 1 | 1 | 0.00 | 18.7 |
| ippo w0.125 | 10 | 10.604 | 0.264 | 8.250 | 0.640 | 2 | 1 | 0.12 | 18.6 |
| ippo_cf w0.25 | 10 | 10.821 | 0.287 | 8.452 | 0.654 | 1 | 0 | 0.00 | 21.0 |
| ippo_cf w0.125 | 10 | 10.940 | 0.304 | 8.598 | 0.600 | 0 | 2 | 0.00 | 20.7 |

Paired differences (mean of fold means [95% interval] (folds with the difference > 0)); for cost per engaged, lower is better.

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| mappo_cf w0.25 - start | 0.199 [0.050, 0.349] (2/2) | 0.030 [0.009, 0.050] (2/2) | 0.272 [0.113, 0.431] (2/2) | 0.009 [0.002, 0.015] (2/2) |
| mappo_cf w0.125 - start | 0.257 [0.125, 0.388] (2/2) | 0.049 [0.031, 0.066] (2/2) | 0.494 [0.373, 0.614] (2/2) | -0.028 [-0.043, -0.012] (0/2) |
| ippo w0.25 - start | 0.007 [-0.006, 0.020] (1/2) | 0.001 [-0.001, 0.002] (1/2) | 0.006 [-0.015, 0.027] (1/2) | 0.002 [-0.001, 0.006] (2/2) |
| ippo w0.125 - start | 0.021 [-0.007, 0.049] (2/2) | 0.007 [-0.003, 0.016] (1/2) | 0.059 [-0.022, 0.140] (2/2) | -0.001 [-0.004, 0.002] (0/2) |
| ippo_cf w0.25 - start | 0.237 [0.099, 0.376] (2/2) | 0.029 [0.015, 0.042] (2/2) | 0.261 [0.118, 0.403] (2/2) | 0.013 [0.004, 0.022] (2/2) |
| ippo_cf w0.125 - start | 0.356 [0.260, 0.453] (2/2) | 0.047 [0.040, 0.053] (2/2) | 0.407 [0.317, 0.496] (2/2) | -0.041 [-0.049, -0.033] (0/2) |
| mappo_cf w0.25 - ippo w0.25 | 0.192 [0.045, 0.340] (2/2) | 0.029 [0.010, 0.048] (2/2) | 0.265 [0.108, 0.423] (2/2) | 0.006 [0.001, 0.012] (2/2) |
| mappo_cf w0.25 - ippo_cf w0.25 | -0.038 [-0.088, 0.012] (1/2) | 0.001 [-0.009, 0.011] (2/2) | 0.011 [-0.033, 0.055] (1/2) | -0.004 [-0.010, 0.002] (0/2) |
| ippo_cf w0.25 - ippo w0.25 | 0.230 [0.093, 0.368] (2/2) | 0.028 [0.016, 0.041] (2/2) | 0.254 [0.109, 0.400] (2/2) | 0.010 [0.002, 0.019] (2/2) |
| mappo_cf w0.25 - comparator (a) | -0.287 [-0.508, -0.065] (0/2) | 0.028 [0.007, 0.049] (2/2) | -0.049 [-0.250, 0.152] (1/2) | -0.191 [-0.199, -0.183] (0/2) |
| mappo_cf w0.125 - ippo w0.125 | 0.236 [0.109, 0.363] (2/2) | 0.042 [0.026, 0.059] (2/2) | 0.435 [0.302, 0.567] (2/2) | -0.026 [-0.040, -0.013] (0/2) |
| mappo_cf w0.125 - ippo_cf w0.125 | -0.100 [-0.210, 0.010] (0/2) | 0.002 [-0.014, 0.018] (1/2) | 0.087 [-0.093, 0.267] (2/2) | 0.014 [-0.006, 0.033] (2/2) |
| ippo_cf w0.125 - ippo w0.125 | 0.336 [0.255, 0.416] (2/2) | 0.040 [0.032, 0.048] (2/2) | 0.348 [0.246, 0.449] (2/2) | -0.040 [-0.049, -0.031] (0/2) |
| mappo_cf w0.125 - comparator (a) | -0.229 [-0.401, -0.058] (0/2) | 0.047 [0.032, 0.062] (2/2) | 0.173 [0.051, 0.296] (2/2) | -0.227 [-0.242, -0.212] (0/2) |

Comparator (a), PLAN 8.2 draft rule (highest E1 of 59 deployable rules on the same bundles; not yet the study owner's decision): `joint:predicted+low`: E1 11.069, P1 0.260, depth 8.512, cost_per_engaged 0.841.

Frozen learners on the same bundles (reference; other inputs and budget use):

| Learner | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| strict_IPPO C00 | 10.526 | 0.300 | 6.925 | 0.740 |
| MAPPO_CF_silent C10 | 10.956 | 0.381 | 8.750 | 0.729 |
| IPPO_CF_strict C10 | 10.444 | 0.329 | 7.886 | 0.799 |

Problems: none
