# Stage 4 pilot: extra numbers (`results/stage4_pc2`; development data)

EEMARL v3 stage 4 extra 0.2 (2026-12-27); written 2026-12-27T20:54:54. CAM-LDS, folds MF1, MF4, seeds 10-14; read from saved cells only. Paired differences: mean of fold means [95% interval] (folds with the difference > 0); for cost per engaged, lower is better.

## 1. ippo_cf - comparator (a) (`joint:predicted+low`)

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| ippo_cf w0.25 - comparator (a) | -0.249 [-0.455, -0.043] (0/2) | +0.027 [+0.012, +0.042] (2/2) | -0.060 [-0.244, +0.124] (0/2) | -0.187 [-0.197, -0.176] (0/2) |
| ippo_cf w0.125 - comparator (a) | -0.130 [-0.282, +0.023] (0/2) | +0.045 [+0.038, +0.051] (2/2) | +0.086 [-0.035, +0.208] (2/2) | -0.241 [-0.251, -0.230] (0/2) |

## 2. Second computer: mappo_cf in `stage4_pc2` (PC 2, rebuilt starts) vs `stage4` (PC 1)

| Arm | computer | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|---|
| mappo_cf w0.25 | PC 2 | 10.782 | 0.287 | 8.463 | 0.650 |
| mappo_cf w0.25 | PC 1 | 10.829 | 0.287 | 8.505 | 0.649 |
| mappo_cf w0.125 | PC 2 | 10.840 | 0.307 | 8.685 | 0.614 |
| mappo_cf w0.125 | PC 1 | 10.857 | 0.304 | 8.648 | 0.619 |

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| mappo_cf w0.25: PC 2 - PC 1 | -0.047 [-0.178, +0.085] (0/2) | +0.000 [-0.008, +0.009] (1/2) | -0.042 [-0.158, +0.074] (0/2) | +0.001 [-0.008, +0.010] (2/2) |
| mappo_cf w0.25 - start, PC 2 | +0.199 [+0.050, +0.349] (2/2) | +0.030 [+0.009, +0.050] (2/2) | +0.272 [+0.113, +0.431] (2/2) | +0.009 [+0.002, +0.015] (2/2) |
| mappo_cf w0.25 - start, PC 1 | +0.245 [+0.136, +0.355] (2/2) | +0.029 [+0.013, +0.045] (2/2) | +0.313 [+0.183, +0.444] (2/2) | +0.008 [-0.000, +0.015] (2/2) |
| mappo_cf w0.125: PC 2 - PC 1 | -0.017 [-0.171, +0.138] (0/2) | +0.002 [-0.020, +0.025] (1/2) | +0.038 [-0.175, +0.250] (1/2) | -0.005 [-0.020, +0.010] (0/2) |
| mappo_cf w0.125 - start, PC 2 | +0.257 [+0.125, +0.388] (2/2) | +0.049 [+0.031, +0.066] (2/2) | +0.494 [+0.373, +0.614] (2/2) | -0.028 [-0.043, -0.012] (0/2) |
| mappo_cf w0.125 - start, PC 1 | +0.273 [+0.160, +0.385] (2/2) | +0.046 [+0.025, +0.068] (2/2) | +0.456 [+0.280, +0.632] (2/2) | -0.023 [-0.038, -0.007] (0/2) |

mappo_cf w0.25: same score bundles True; start score equal in 8 of 10 cells; torch PC 1 ['2.4.1+cu124'], PC 2 ['2.6.0+cu124'].

mappo_cf w0.125: same score bundles True; start score equal in 8 of 10 cells; torch PC 1 ['2.4.1+cu124'], PC 2 ['2.6.0+cu124'].

## 3. Selection curves

Mean change of selection E1 from the start at each evaluation (120 selection bundles per cell, 10 cells).

| Arm | u0 | u17 | u34 | u51 | u68 | u85 | u102 | u119 | u136 | u153 | u170 | max λ | deviates from rule (last) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mappo_cf w0.25 | +0.00 | -0.00 | -0.00 | -0.00 | +0.00 | -0.07 | -0.02 | +0.17 | +0.18 | +0.20 | +0.20 | 0.14 | 0.111 |
| ippo w0.25 | +0.00 | -0.00 | -0.00 | -0.00 | +0.00 | +0.00 | -0.01 | -0.00 | -0.03 | +0.00 | -0.00 | 0.00 | 0.043 |
| ippo_cf w0.25 | +0.00 | -0.00 | -0.00 | -0.00 | +0.02 | -0.03 | -0.02 | +0.18 | +0.08 | +0.09 | +0.10 | 0.04 | 0.117 |
| mappo_cf w0.125 | +0.00 | -0.00 | -0.00 | +0.02 | +0.03 | -0.04 | +0.05 | +0.10 | +0.20 | +0.19 | +0.16 | 1.31 | 0.134 |
| ippo w0.125 | +0.00 | +0.00 | +0.00 | -0.00 | -0.00 | -0.01 | -0.08 | -0.10 | -0.09 | -0.06 | -0.07 | 3.09 | 0.117 |
| ippo_cf w0.125 | +0.00 | -0.00 | +0.01 | +0.04 | +0.02 | +0.07 | +0.14 | +0.27 | +0.31 | +0.37 | +0.37 | 1.10 | 0.152 |

The KL anchor to the start reaches 0 at update [86].

Problems: none
