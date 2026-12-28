# Stage 4: multi-agent PPO from the behaviour-cloned comparator (a) (development pilot)

EEMARL v3 stage 4 0.4 (2026-12-28); written 2026-12-29T03:56:23. CAM-LDS, team inputs, folds MF1, MF4, seeds 10-14, the learners' own score bundles (select runs, 240 per seed). Development data, not an independent evaluation. Each arm uses its tuned configuration from the frozen tuning study (mappo_cf C10, ippo C00, ippo_cf C10). `w` = warm-start scale of the BC logits.

| Arm | Cells | E1 | P1 | depth | cost per engaged | chosen = start | chosen = last update | final λ | minutes |
|---|---|---|---|---|---|---|---|---|---|
| start (Stage 3b BC = joint:predicted_burn+low[DMZ,LAN,User]) | – | 11.066 | 0.258 | 8.504 | 0.701 | – | – | – | – |
| mappo_cf w0.125 | 10 | 11.396 | 0.336 | 9.133 | 0.581 | 0 | 2 | 0.00 | 258.2 |
| ippo w0.125 | 10 | 11.030 | 0.272 | 8.655 | 0.643 | 4 | 3 | 0.00 | 162.8 |
| ippo_cf w0.125 | 10 | 11.440 | 0.336 | 9.335 | 0.629 | 0 | 1 | 0.00 | 242.3 |

Paired differences (mean of fold means [95% interval] (folds with the difference > 0)); for cost per engaged, lower is better.

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| mappo_cf w0.125 - start | 0.330 [0.195, 0.466] (2/2) | 0.079 [0.066, 0.091] (2/2) | 0.628 [0.528, 0.729] (2/2) | -0.119 [-0.130, -0.109] (0/2) |
| ippo w0.125 - start | -0.036 [-0.176, 0.105] (1/2) | 0.015 [0.005, 0.024] (2/2) | 0.151 [0.027, 0.275] (2/2) | -0.058 [-0.094, -0.022] (0/2) |
| ippo_cf w0.125 - start | 0.374 [0.219, 0.530] (2/2) | 0.078 [0.068, 0.089] (2/2) | 0.831 [0.649, 1.012] (2/2) | -0.071 [-0.085, -0.057] (0/2) |
| mappo_cf w0.125 - ippo w0.125 | 0.366 [0.201, 0.531] (2/2) | 0.064 [0.048, 0.080] (2/2) | 0.478 [0.323, 0.632] (2/2) | -0.062 [-0.104, -0.020] (0/2) |
| mappo_cf w0.125 - ippo_cf w0.125 | -0.044 [-0.136, 0.048] (1/2) | 0.000 [-0.018, 0.018] (1/2) | -0.202 [-0.422, 0.017] (0/2) | -0.048 [-0.070, -0.026] (0/2) |
| ippo_cf w0.125 - ippo w0.125 | 0.410 [0.224, 0.596] (2/2) | 0.064 [0.045, 0.082] (2/2) | 0.680 [0.392, 0.968] (2/2) | -0.013 [-0.048, 0.021] (0/2) |
| mappo_cf w0.125 - comparator (a) | 0.330 [0.193, 0.466] (2/2) | 0.079 [0.066, 0.091] (2/2) | 0.628 [0.529, 0.728] (2/2) | -0.119 [-0.130, -0.109] (0/2) |
| ippo_cf w0.125 - comparator (a) | 0.374 [0.218, 0.530] (2/2) | 0.078 [0.068, 0.089] (2/2) | 0.831 [0.650, 1.012] (2/2) | -0.071 [-0.085, -0.057] (0/2) |
| ippo w0.125 - comparator (a) | -0.036 [-0.178, 0.105] (1/2) | 0.015 [0.005, 0.024] (2/2) | 0.151 [0.026, 0.275] (2/2) | -0.058 [-0.094, -0.022] (0/2) |

Comparator (a) (the study owner's decision of 2026-12-28; scored on the same bundles by the Stage 1 zone-standing addendum): `joint:predicted_burn+low[DMZ,LAN,User]`: E1 11.067, P1 0.258, depth 8.504, cost_per_engaged 0.701.

Provisional minima (E1 +0.5, depth +0.5, P1 +0.03, cost per engaged −5% of the comparator; the frozen tuning-study minima): does the mean difference reach it with the better sign? (development data; the decision needs Holm, the decisive folds and the confirmation)

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| mappo_cf w0.125 - ippo w0.125 | no | yes | no | yes |
| ippo_cf w0.125 - ippo w0.125 | no | yes | yes | no |
| mappo_cf w0.125 - comparator (a) | no | yes | yes | yes |
| ippo_cf w0.125 - comparator (a) | no | yes | yes | yes |
| ippo w0.125 - comparator (a) | no | no | no | yes |

Frozen learners on the same bundles (reference; other inputs and budget use):

| Learner | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| strict_IPPO C00 | 10.526 | 0.300 | 6.925 | 0.740 |
| MAPPO_CF_silent C10 | 10.956 | 0.381 | 8.750 | 0.729 |
| IPPO_CF_strict C10 | 10.444 | 0.329 | 7.886 | 0.799 |

Problems: none
