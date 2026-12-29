# EEMARL v3 Stage 4C: own-zone actors (EEMARL v3 stage 4C 0.1 (2026-12-29))

Written 2026-12-29T22:28:53. **Development data** (folds MF1, MF4, seeds 10, 11, 12, 13, 14; score bundles = Stage 4's). Every actor sees its own zone only; start = BC of `independent:predicted` (own-zone features), the same in every arm; Stage 4 0.3's values.

## Start (Stage 3's gate)

10 starts; within 2% of the rule: 10; exactly the rule: 0; lowest agreement 1.0000; the rule's score equals results/stage3 (PC 1) in 10/10 cells. **Gate PASS**.

## Levels (chosen checkpoints)

| Arm | critic | credit | config | E1 | P1 | depth | cost per engaged | chosen = start | chosen = last |
|---|---|---|---|---|---|---|---|---|---|
| start | – | – | – | 9.673 | 0.212 | 7.660 | 0.637 | – | – |
| mappo | central | gae | C00 | 10.615 | 0.305 | 8.580 | 0.566 | 0/10 | 4/10 |
| ippo | local | gae | C00 | 10.597 | 0.284 | 8.543 | 0.573 | 0/10 | 4/10 |
| mappo_cf | central | cf | C10 | 10.898 | 0.341 | 8.861 | 0.551 | 0/10 | 0/10 |
| ippo_cf | local | cf | C10 | 10.784 | 0.329 | 8.712 | 0.547 | 0/10 | 0/10 |

## What the central critic adds (paired: mean [95% CI] (folds better))

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| mappo - ippo | 0.018 [-0.209, 0.246] (1/2) | 0.021 [-0.007, 0.048] (2/2) | 0.037 [-0.116, 0.190] (2/2) | -0.007 [-0.023, 0.008] (1/2) |
| mappo_cf - ippo_cf | 0.113 [-0.073, 0.299] (1/2) | 0.013 [-0.002, 0.027] (2/2) | 0.149 [0.007, 0.290] (2/2) | 0.004 [-0.006, 0.014] (1/2) |

Provisional minima (PLAN 7: E1 +0.5, depth +0.5, P1 +0.03, cost -5%) against the local-critic arm:

- mappo - ippo: E1 no, P1 no, depth no, cost_per_engaged no
- mappo_cf - ippo_cf: E1 no, P1 no, depth no, cost_per_engaged no

## What the credit rule adds (also C10 vs C00)

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| ippo_cf - ippo | 0.187 [-0.068, 0.443] (1/2) | 0.044 [0.016, 0.073] (2/2) | 0.169 [0.010, 0.328] (2/2) | -0.026 [-0.044, -0.008] (0/2) |
| mappo_cf - mappo | 0.282 [0.042, 0.523] (2/2) | 0.036 [-0.011, 0.084] (2/2) | 0.281 [0.115, 0.447] (2/2) | -0.015 [-0.033, 0.003] (0/2) |

## Each arm against the start

| Arm | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| mappo | 0.943 [0.828, 1.057] (2/2) | 0.093 [0.067, 0.120] (2/2) | 0.920 [0.820, 1.021] (2/2) | -0.071 [-0.099, -0.042] (0/2) |
| ippo | 0.924 [0.669, 1.180] (2/2) | 0.073 [0.053, 0.093] (2/2) | 0.883 [0.686, 1.081] (2/2) | -0.064 [-0.093, -0.034] (0/2) |
| mappo_cf | 1.225 [0.992, 1.458] (2/2) | 0.130 [0.105, 0.154] (2/2) | 1.201 [1.007, 1.395] (2/2) | -0.086 [-0.106, -0.065] (0/2) |
| ippo_cf | 1.112 [0.750, 1.474] (2/2) | 0.117 [0.093, 0.141] (2/2) | 1.052 [0.824, 1.281] (2/2) | -0.089 [-0.106, -0.073] (0/2) |

## Training diagnostics (last tenth of the updates, mean over cells)

| Arm | explained variance | critic enters the credit (share of decisions) | mean abs value part | mean abs team credit | lambda |
|---|---|---|---|---|---|
| mappo | 0.386 | 0.000 | – | – | 0.000 |
| ippo | 0.184 | 0.000 | – | – | 0.018 |
| mappo_cf | 0.541 | 0.061 | 3.635 | 1.635 | 0.000 |
| ippo_cf | 0.360 | 0.061 | 2.639 | 1.437 | 0.000 |

## References (other starts: descriptive only)

Comparator (a) `joint:predicted_burn+low[DMZ,LAN,User]` (a joint rule: not reachable from own-zone features): E1 11.067, P1 0.258, depth 8.504, cost_per_engaged 0.701.

| Arm - comparator (a) | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| mappo | -0.451 [-0.610, -0.293] (0/2) | 0.047 [0.015, 0.079] (2/2) | 0.076 [-0.022, 0.173] (1/2) | -0.135 [-0.158, -0.111] (0/2) |
| ippo | -0.470 [-0.706, -0.233] (0/2) | 0.027 [0.003, 0.050] (1/2) | 0.039 [-0.115, 0.193] (1/2) | -0.128 [-0.153, -0.102] (0/2) |
| mappo_cf | -0.169 [-0.361, 0.023] (1/2) | 0.084 [0.064, 0.103] (2/2) | 0.357 [0.212, 0.501] (2/2) | -0.150 [-0.164, -0.136] (0/2) |
| ippo_cf | -0.282 [-0.586, 0.022] (0/2) | 0.071 [0.047, 0.096] (2/2) | 0.208 [0.005, 0.410] (2/2) | -0.154 [-0.166, -0.141] (0/2) |

Problems: none
