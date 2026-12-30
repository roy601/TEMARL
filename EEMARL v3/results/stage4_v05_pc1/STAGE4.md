# Stage 4: multi-agent PPO from the behaviour-cloned comparator (a) (development pilot)

EEMARL v3 stage 4 0.5 (2026-12-29); written 2026-12-30T02:51:22. CAM-LDS, team inputs, folds MF1, MF4, seeds 10-14, the learners' own score bundles (select runs, 240 per seed). Development data, not an independent evaluation. Each arm uses its tuned configuration from the frozen tuning study (mappo_cf C10, ippo C00, ippo_cf C10, mappo_cf_priv C10). `w` = warm-start scale of the BC logits.

| Arm | Cells | E1 | P1 | depth | cost per engaged | chosen = start | chosen = last update | final λ | minutes |
|---|---|---|---|---|---|---|---|---|---|
| start (Stage 3b BC = joint:predicted_burn+low[DMZ,LAN,User]) | – | 11.066 | 0.258 | 8.504 | 0.701 | – | – | – | – |
| mappo_cf_priv w0.125 | 10 | 11.294 | 0.318 | 9.067 | 0.583 | 0 | 3 | 0.00 | 77.1 |
| mappo_cf w0.125 | 10 | 11.322 | 0.330 | 9.134 | 0.578 | 0 | 2 | 0.00 | 69.4 |

Paired differences (mean of fold means [95% interval] (folds with the difference > 0)); for cost per engaged, lower is better.

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| mappo_cf_priv w0.125 - start | 0.228 [0.083, 0.373] (2/2) | 0.060 [0.032, 0.089] (2/2) | 0.562 [0.358, 0.766] (2/2) | -0.118 [-0.153, -0.083] (0/2) |
| mappo_cf w0.125 - start | 0.255 [0.185, 0.326] (2/2) | 0.072 [0.065, 0.079] (2/2) | 0.629 [0.550, 0.709] (2/2) | -0.122 [-0.136, -0.109] (0/2) |
| mappo_cf_priv w0.125 - mappo_cf w0.125 | -0.027 [-0.142, 0.087] (0/2) | -0.012 [-0.045, 0.021] (0/2) | -0.067 [-0.240, 0.106] (1/2) | 0.004 [-0.035, 0.043] (1/2) |
| mappo_cf w0.125 - comparator (a) | 0.255 [0.185, 0.325] (2/2) | 0.072 [0.065, 0.079] (2/2) | 0.629 [0.550, 0.708] (2/2) | -0.122 [-0.136, -0.109] (0/2) |
| mappo_cf_priv w0.125 - comparator (a) | 0.228 [0.084, 0.372] (2/2) | 0.060 [0.032, 0.088] (2/2) | 0.562 [0.360, 0.764] (2/2) | -0.118 [-0.153, -0.083] (0/2) |

Comparator (a) (the study owner's decision of 2026-12-28; scored on the same bundles by the Stage 1 zone-standing addendum): `joint:predicted_burn+low[DMZ,LAN,User]`: E1 11.067, P1 0.258, depth 8.504, cost_per_engaged 0.701.

Provisional minima (E1 +0.5, depth +0.5, P1 +0.03, cost per engaged −5% of the comparator; the frozen tuning-study minima): does the mean difference reach it with the better sign? (development data; the decision needs Holm, the decisive folds and the confirmation)

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| mappo_cf w0.125 - comparator (a) | no | yes | yes | yes |
| mappo_cf_priv w0.125 - comparator (a) | no | yes | yes | yes |

0.5 stop rule (PLAN 5.9): mappo_cf_priv w0.125 - comparator (a), E1 0.228 [0.084, 0.372] (2/2); the minimum +0.5 is not reached: stop here and go to the confirmation (A) with 0.3's settings.

Frozen learners on the same bundles (reference; other inputs and budget use):

| Learner | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| strict_IPPO C00 | 10.526 | 0.300 | 6.925 | 0.740 |
| MAPPO_CF_silent C10 | 10.956 | 0.381 | 8.750 | 0.729 |
| IPPO_CF_strict C10 | 10.444 | 0.329 | 7.886 | 0.799 |

Problems: none
