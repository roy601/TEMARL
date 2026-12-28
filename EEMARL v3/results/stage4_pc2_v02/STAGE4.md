# Stage 4: multi-agent PPO from the behaviour-cloned joint rule (development pilot)

EEMARL v3 stage 4 0.2 (2026-12-27); written 2026-12-28T02:45:39. CAM-LDS, team inputs, folds MF1, MF4, seeds 10-14, the learners' own score bundles (select runs, 240 per seed). Development data, not an independent evaluation; values not tuned. `w` = warm-start scale of the BC logits.

| Arm | Cells | E1 | P1 | depth | cost per engaged | chosen = start | chosen = last update | final λ | minutes |
|---|---|---|---|---|---|---|---|---|---|
| start (Stage 3 BC = joint:predicted) | – | 10.583 | 0.258 | 8.191 | 0.641 | – | – | – | – |
| mappo_cf w0.125 | 10 | 10.914 | 0.308 | 8.703 | 0.614 | 0 | 3 | 0.00 | 30.8 |
| ippo w0.125 | 10 | 10.590 | 0.262 | 8.249 | 0.644 | 3 | 2 | 0.05 | 25.9 |
| ippo_cf w0.125 | 10 | 11.025 | 0.306 | 8.670 | 0.606 | 0 | 4 | 0.00 | 28.5 |

Paired differences (mean of fold means [95% interval] (folds with the difference > 0)); for cost per engaged, lower is better.

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| mappo_cf w0.125 - start | 0.331 [0.205, 0.457] (2/2) | 0.050 [0.025, 0.075] (2/2) | 0.512 [0.308, 0.715] (2/2) | -0.027 [-0.038, -0.015] (0/2) |
| ippo w0.125 - start | 0.007 [-0.025, 0.038] (1/2) | 0.004 [-0.004, 0.013] (1/2) | 0.057 [-0.002, 0.116] (1/2) | 0.003 [-0.003, 0.009] (2/2) |
| ippo_cf w0.125 - start | 0.442 [0.330, 0.555] (2/2) | 0.048 [0.039, 0.056] (2/2) | 0.479 [0.326, 0.631] (2/2) | -0.035 [-0.046, -0.024] (0/2) |
| mappo_cf w0.125 - ippo w0.125 | 0.325 [0.202, 0.447] (2/2) | 0.046 [0.023, 0.069] (2/2) | 0.454 [0.290, 0.619] (2/2) | -0.030 [-0.045, -0.015] (0/2) |
| mappo_cf w0.125 - ippo_cf w0.125 | -0.111 [-0.303, 0.081] (0/2) | 0.002 [-0.026, 0.031] (1/2) | 0.033 [-0.274, 0.340] (1/2) | 0.008 [-0.008, 0.025] (1/2) |
| ippo_cf w0.125 - ippo w0.125 | 0.436 [0.313, 0.558] (2/2) | 0.044 [0.032, 0.055] (2/2) | 0.422 [0.251, 0.592] (2/2) | -0.038 [-0.047, -0.030] (0/2) |
| mappo_cf w0.125 - comparator (a) | -0.155 [-0.326, 0.016] (0/2) | 0.048 [0.025, 0.071] (2/2) | 0.191 [-0.034, 0.417] (2/2) | -0.226 [-0.240, -0.213] (0/2) |

Comparator (a), PLAN 8.2 draft rule (highest E1 of 59 deployable rules on the same bundles; not yet the study owner's decision): `joint:predicted+low`: E1 11.069, P1 0.260, depth 8.512, cost_per_engaged 0.841.

Frozen learners on the same bundles (reference; other inputs and budget use):

| Learner | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| strict_IPPO C00 | 10.526 | 0.300 | 6.925 | 0.740 |
| MAPPO_CF_silent C10 | 10.956 | 0.381 | 8.750 | 0.729 |
| IPPO_CF_strict C10 | 10.444 | 0.329 | 7.886 | 0.799 |

Problems: none
