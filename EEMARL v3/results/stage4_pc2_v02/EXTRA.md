# Stage 4 pilot: extra numbers (`results/stage4_pc2_v02`; development data)

EEMARL v3 stage 4 extra 0.2 (2026-12-27); written 2026-12-28T07:35:02. CAM-LDS, folds MF1, MF4, seeds 10-14; read from saved cells only. Paired differences: mean of fold means [95% interval] (folds with the difference > 0); for cost per engaged, lower is better.

## 1. ippo_cf - comparator (a) (`joint:predicted+low`)

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| ippo_cf w0.125 - comparator (a) | -0.044 [-0.230, +0.142] (0/2) | +0.046 [+0.038, +0.054] (2/2) | +0.158 [-0.015, +0.332] (2/2) | -0.235 [-0.249, -0.220] (0/2) |

## 2. This version - previous version (`stage4_pc2`), same starts and bundles

| Arm | version | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|---|
| mappo_cf w0.125 | this | 10.914 | 0.308 | 8.703 | 0.614 |
| mappo_cf w0.125 | previous | 10.840 | 0.307 | 8.685 | 0.614 |
| ippo w0.125 | this | 10.590 | 0.262 | 8.249 | 0.644 |
| ippo w0.125 | previous | 10.604 | 0.264 | 8.250 | 0.640 |
| ippo_cf w0.125 | this | 11.025 | 0.306 | 8.670 | 0.606 |
| ippo_cf w0.125 | previous | 10.940 | 0.304 | 8.598 | 0.600 |

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| mappo_cf w0.125: this - previous | +0.075 [-0.133, +0.282] (2/2) | +0.001 [-0.029, +0.032] (1/2) | +0.018 [-0.261, +0.296] (1/2) | +0.001 [-0.019, +0.020] (1/2) |
| ippo w0.125: this - previous | -0.014 [-0.062, +0.034] (1/2) | -0.002 [-0.017, +0.012] (0/2) | -0.002 [-0.109, +0.105] (1/2) | +0.005 [+0.000, +0.009] (2/2) |
| ippo_cf w0.125: this - previous | +0.086 [-0.031, +0.203] (2/2) | +0.001 [-0.008, +0.010] (1/2) | +0.072 [-0.054, +0.198] (2/2) | +0.006 [-0.009, +0.021] (1/2) |

mappo_cf w0.125: same start weights 10, start score 10, score bundles 10 of 10 cells; values changed (previous, this): {'kl_decay': (0.5, 0.25)}.

ippo w0.125: same start weights 10, start score 10, score bundles 10 of 10 cells; values changed (previous, this): {'kl_decay': (0.5, 0.25)}.

ippo_cf w0.125: same start weights 10, start score 10, score bundles 10 of 10 cells; values changed (previous, this): {'kl_decay': (0.5, 0.25)}.

## 3. Selection curves

Mean change of selection E1 from the start at each evaluation (120 selection bundles per cell, 10 cells).

| Arm | u0 | u17 | u34 | u51 | u68 | u85 | u102 | u119 | u136 | u153 | u170 | max λ | deviates from rule (last) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mappo_cf w0.125 | +0.00 | -0.00 | +0.00 | -0.17 | +0.10 | +0.05 | +0.08 | +0.15 | +0.16 | +0.20 | +0.22 | 0.99 | 0.126 |
| ippo w0.125 | +0.00 | -0.00 | -0.00 | -0.01 | -0.05 | -0.11 | -0.12 | -0.14 | -0.09 | -0.09 | -0.05 | 1.86 | 0.134 |
| ippo_cf w0.125 | +0.00 | -0.00 | +0.04 | +0.04 | +0.06 | +0.11 | +0.18 | +0.28 | +0.30 | +0.39 | +0.42 | 0.87 | 0.142 |

The KL anchor to the start reaches 0 at update [44].

Problems: none
