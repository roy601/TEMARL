# Stage 4: multi-agent PPO from the behaviour-cloned comparator (a) (development pilot)

EEMARL v3 stage 4 0.3 (2026-12-28); written 2026-12-28T16:32:15. CAM-LDS, team inputs, folds MF1, MF4, seeds 10-14, the learners' own score bundles (select runs, 240 per seed). Development data, not an independent evaluation. Each arm uses its tuned configuration from the frozen tuning study (mappo_cf C10, ippo C00, ippo_cf C10). `w` = warm-start scale of the BC logits.

| Arm | Cells | E1 | P1 | depth | cost per engaged | chosen = start | chosen = last update | final λ | minutes |
|---|---|---|---|---|---|---|---|---|---|
| start (Stage 3b BC = joint:predicted_burn+low[DMZ,LAN,User]) | – | 11.066 | 0.258 | 8.504 | 0.701 | – | – | – | – |
| mappo_cf w0.125 | 10 | 11.319 | 0.326 | 9.049 | 0.586 | 1 | 3 | 0.00 | 80.5 |
| ippo w0.125 | 10 | 11.006 | 0.257 | 8.512 | 0.675 | 5 | 1 | 0.00 | 52.8 |
| ippo_cf w0.125 | 10 | 11.335 | 0.315 | 9.022 | 0.611 | 1 | 0 | 0.00 | 75.8 |

Paired differences (mean of fold means [95% interval] (folds with the difference > 0)); for cost per engaged, lower is better.

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| mappo_cf w0.125 - start | 0.253 [0.144, 0.363] (2/2) | 0.069 [0.057, 0.081] (2/2) | 0.544 [0.384, 0.705] (2/2) | -0.115 [-0.155, -0.075] (0/2) |
| ippo w0.125 - start | -0.060 [-0.128, 0.009] (0/2) | -0.001 [-0.002, 0.000] (0/2) | 0.007 [-0.029, 0.044] (1/2) | -0.025 [-0.058, 0.008] (0/2) |
| ippo_cf w0.125 - start | 0.269 [0.125, 0.414] (2/2) | 0.057 [0.035, 0.080] (2/2) | 0.518 [0.282, 0.753] (2/2) | -0.090 [-0.128, -0.051] (0/2) |
| mappo_cf w0.125 - ippo w0.125 | 0.313 [0.165, 0.461] (2/2) | 0.069 [0.058, 0.081] (2/2) | 0.537 [0.378, 0.696] (2/2) | -0.090 [-0.132, -0.048] (0/2) |
| mappo_cf w0.125 - ippo_cf w0.125 | -0.016 [-0.181, 0.150] (1/2) | 0.012 [-0.008, 0.032] (2/2) | 0.027 [-0.106, 0.160] (1/2) | -0.026 [-0.050, -0.001] (0/2) |
| ippo_cf w0.125 - ippo w0.125 | 0.329 [0.159, 0.498] (2/2) | 0.058 [0.035, 0.081] (2/2) | 0.510 [0.276, 0.744] (2/2) | -0.064 [-0.104, -0.024] (0/2) |
| mappo_cf w0.125 - comparator (a) | 0.253 [0.143, 0.362] (2/2) | 0.069 [0.057, 0.081] (2/2) | 0.544 [0.385, 0.704] (2/2) | -0.115 [-0.155, -0.075] (0/2) |
| ippo_cf w0.125 - comparator (a) | 0.268 [0.125, 0.412] (2/2) | 0.057 [0.035, 0.079] (2/2) | 0.518 [0.283, 0.752] (2/2) | -0.090 [-0.128, -0.051] (0/2) |
| ippo w0.125 - comparator (a) | -0.060 [-0.129, 0.008] (0/2) | -0.001 [-0.002, 0.001] (0/2) | 0.007 [-0.029, 0.043] (1/2) | -0.025 [-0.058, 0.008] (0/2) |

Comparator (a) (the study owner's decision of 2026-12-28; scored on the same bundles by the Stage 1 zone-standing addendum): `joint:predicted_burn+low[DMZ,LAN,User]`: E1 11.067, P1 0.258, depth 8.504, cost_per_engaged 0.701.

Provisional minima (E1 +0.5, depth +0.5, P1 +0.03, cost per engaged −5% of the comparator; the frozen tuning-study minima): does the mean difference reach it with the better sign? (development data; the decision needs Holm, the decisive folds and the confirmation)

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| mappo_cf w0.125 - ippo w0.125 | no | yes | yes | yes |
| ippo_cf w0.125 - ippo w0.125 | no | yes | yes | yes |
| mappo_cf w0.125 - comparator (a) | no | yes | yes | yes |
| ippo_cf w0.125 - comparator (a) | no | yes | yes | yes |
| ippo w0.125 - comparator (a) | no | no | no | no |

Frozen learners on the same bundles (reference; other inputs and budget use):

| Learner | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| strict_IPPO C00 | 10.526 | 0.300 | 6.925 | 0.740 |
| MAPPO_CF_silent C10 | 10.956 | 0.381 | 8.750 | 0.729 |
| IPPO_CF_strict C10 | 10.444 | 0.329 | 7.886 | 0.799 |

Problems: none
