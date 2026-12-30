# Stage 4 pilot: extra numbers (`results/stage4_v05_pc1`; development data)

EEMARL v3 stage 4 extra 0.4 (2026-12-29); written 2026-12-30T02:51:24. CAM-LDS, folds MF1, MF4, seeds 10-14; read from saved cells only. Paired differences: mean of fold means [95% interval] (folds with the difference > 0); for cost per engaged, lower is better.

## 1. ippo_cf - comparator (a) (`joint:predicted_burn+low[DMZ,LAN,User]`)

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|

## 2. Selection curves

Mean change of selection E1 from the start at each evaluation (120 selection bundles per cell, 10 cells).

| Arm | u0 | u34 | u68 | u102 | u136 | u170 | u204 | u238 | u272 | u306 | u340 | max λ | deviates from rule (last) | critic explained variance (last tenth) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mappo_cf w0.125 | +0.00 | +0.00 | -0.17 | +0.11 | +0.11 | +0.17 | +0.13 | +0.21 | +0.26 | +0.31 | +0.34 | 1.43 | 0.470 | 0.574 |
| mappo_cf_priv w0.125 | +0.00 | -0.00 | -0.06 | +0.03 | +0.08 | +0.14 | +0.17 | +0.21 | +0.15 | +0.28 | +0.34 | 1.44 | 0.472 | 0.601 |

The KL anchor to the start reaches 0 at update [44].

Problems: none
