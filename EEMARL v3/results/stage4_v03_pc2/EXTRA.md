# Stage 4 pilot: extra numbers (`results/stage4_v03_pc2`; development data)

EEMARL v3 stage 4 extra 0.3 (2026-12-28); written 2026-12-28T19:19:28. CAM-LDS, folds MF1, MF4, seeds 10-14; read from saved cells only. Paired differences: mean of fold means [95% interval] (folds with the difference > 0); for cost per engaged, lower is better.

## 1. ippo_cf - comparator (a) (`joint:predicted_burn+low[DMZ,LAN,User]`)

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| ippo_cf w0.125 - comparator (a) | +0.268 [+0.125, +0.412] (2/2) | +0.057 [+0.035, +0.079] (2/2) | +0.518 [+0.283, +0.752] (2/2) | -0.090 [-0.128, -0.051] (0/2) |

## 2. Selection curves

Mean change of selection E1 from the start at each evaluation (120 selection bundles per cell, 10 cells).

| Arm | u0 | u34 | u68 | u102 | u136 | u170 | u204 | u238 | u272 | u306 | u340 | max λ | deviates from rule (last) | critic explained variance (last tenth) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mappo_cf w0.125 | +0.00 | +0.00 | +0.01 | +0.15 | +0.18 | +0.25 | +0.22 | +0.20 | +0.26 | +0.27 | +0.35 | 1.26 | 0.472 | 0.575 |
| ippo w0.125 | +0.00 | +0.00 | -0.19 | -0.30 | -0.38 | -0.40 | -0.35 | -0.34 | -0.33 | -0.28 | -0.27 | 1.96 | 0.395 | 0.351 |
| ippo_cf w0.125 | +0.00 | +0.03 | +0.05 | +0.08 | +0.18 | +0.20 | +0.19 | +0.25 | +0.38 | +0.27 | +0.33 | 1.16 | 0.458 | 0.533 |

The KL anchor to the start reaches 0 at update [44].

Problems: none
