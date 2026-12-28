# Stage 4 pilot: extra numbers (`results/stage4_v04_pc2`; development data)

EEMARL v3 stage 4 extra 0.3 (2026-12-28); written 2026-12-29T03:56:30. CAM-LDS, folds MF1, MF4, seeds 10-14; read from saved cells only. Paired differences: mean of fold means [95% interval] (folds with the difference > 0); for cost per engaged, lower is better.

## 1. ippo_cf - comparator (a) (`joint:predicted_burn+low[DMZ,LAN,User]`)

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| ippo_cf w0.125 - comparator (a) | +0.374 [+0.218, +0.530] (2/2) | +0.078 [+0.068, +0.089] (2/2) | +0.831 [+0.650, +1.012] (2/2) | -0.071 [-0.085, -0.057] (0/2) |

## 2. This version - previous version (`stage4_v03_pc2`), same starts and bundles

| Arm | version | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|---|
| mappo_cf w0.125 | this | 11.396 | 0.336 | 9.133 | 0.581 |
| mappo_cf w0.125 | previous | 11.319 | 0.326 | 9.049 | 0.586 |
| ippo w0.125 | this | 11.030 | 0.272 | 8.655 | 0.643 |
| ippo w0.125 | previous | 11.006 | 0.257 | 8.512 | 0.675 |
| ippo_cf w0.125 | this | 11.440 | 0.336 | 9.335 | 0.629 |
| ippo_cf w0.125 | previous | 11.335 | 0.315 | 9.022 | 0.611 |

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| mappo_cf w0.125: this - previous | +0.077 [-0.070, +0.224] (2/2) | +0.010 [-0.010, +0.029] (2/2) | +0.084 [-0.114, +0.282] (1/2) | -0.004 [-0.050, +0.041] (1/2) |
| ippo w0.125: this - previous | +0.024 [-0.148, +0.196] (1/2) | +0.015 [+0.005, +0.025] (2/2) | +0.143 [+0.007, +0.280] (2/2) | -0.033 [-0.077, +0.012] (1/2) |
| ippo_cf w0.125: this - previous | +0.105 [-0.166, +0.376] (1/2) | +0.021 [-0.002, +0.045] (2/2) | +0.313 [-0.021, +0.647] (2/2) | +0.018 [-0.025, +0.061] (2/2) |

mappo_cf w0.125: same start weights 10, start score 10, score bundles 10 of 10 cells; values changed (previous, this): {'budget_ticks': (1392640, 4177920), 'kl_decay': (0.125, 0.041666666666666664)}.

ippo w0.125: same start weights 10, start score 10, score bundles 10 of 10 cells; values changed (previous, this): {'budget_ticks': (1392640, 4177920), 'kl_decay': (0.125, 0.041666666666666664)}.

ippo_cf w0.125: same start weights 10, start score 10, score bundles 10 of 10 cells; values changed (previous, this): {'budget_ticks': (1392640, 4177920), 'kl_decay': (0.125, 0.041666666666666664)}.

## 3. Selection curves

Mean change of selection E1 from the start at each evaluation (120 selection bundles per cell, 10 cells).

| Arm | u0 | u102 | u204 | u306 | u408 | u510 | u612 | u714 | u816 | u918 | u1020 | max λ | deviates from rule (last) | critic explained variance (last tenth) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mappo_cf w0.125 | +0.00 | +0.11 | +0.25 | +0.17 | +0.26 | +0.16 | +0.18 | +0.06 | +0.26 | +0.28 | +0.36 | 1.30 | 0.512 | 0.607 |
| ippo w0.125 | +0.00 | -0.34 | -0.38 | -0.34 | -0.34 | -0.43 | -0.28 | -0.23 | -0.20 | -0.09 | -0.13 | 1.99 | 0.425 | 0.399 |
| ippo_cf w0.125 | +0.00 | +0.03 | +0.10 | +0.18 | +0.08 | +0.04 | +0.16 | +0.24 | +0.30 | +0.20 | +0.27 | 1.13 | 0.511 | 0.582 |

The KL anchor to the start reaches 0 at update [44].

Problems: none
