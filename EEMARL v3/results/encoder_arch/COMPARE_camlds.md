# EEMARL v3 encoder study: camlds (EXPLORATORY, after the opening; decides nothing)

EEMARL v3 encoder study 0.2 (2026-12-30); written 2026-12-31T12:55:38. Decisive folds MF1, MF3, MF4, seeds 20-29, the same opening bundles for every encoder (checked). gru = the opened confirmation (CPU). Every encoder has its own comparator (a): the same rule on that encoder's predictions. (GPU) = Stage 4's PPO update on the GPU (v3_gpu.py), everything else as on the CPU; gru (GPU) - gru shows what the device alone changes.

## Levels (mean of the decisive fold means)

| Encoder | Arm | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|---|
| gru | a | 9.954 | 0.251 | 8.215 | 0.732 |
| gru | mappo_cf | 10.321 | 0.326 | 8.908 | 0.565 |
| gru | ippo | 9.890 | 0.257 | 8.210 | 0.688 |
| gru (GPU) | a | 9.954 | 0.251 | 8.215 | 0.732 |
| gru (GPU) | mappo_cf | 10.331 | 0.327 | 8.915 | 0.563 |
| gru (GPU) | ippo | 9.861 | 0.257 | 8.200 | 0.676 |
| lstm (GPU) | a | 10.006 | 0.268 | 8.216 | 0.753 |
| lstm (GPU) | mappo_cf | 10.186 | 0.332 | 8.812 | 0.587 |
| lstm (GPU) | ippo | 9.993 | 0.280 | 8.234 | 0.710 |
| transformer (GPU) | a | 9.844 | 0.245 | 7.383 | 0.758 |
| transformer (GPU) | mappo_cf | 9.996 | 0.304 | 8.669 | 0.618 |
| transformer (GPU) | ippo | 9.810 | 0.249 | 7.430 | 0.737 |

## Each encoder: arm − its own comparator (a): difference, P(better) (confirmation's rule as yardstick)

| Encoder | Arm | E1 | P1 | depth | cost per engaged | all 4 pass |
|---|---|---|---|---|---|---|
| gru | mappo_cf | +0.367 [+0.302, +0.431], P 0.90 | +0.075 [+0.069, +0.081], P 1.00 | +0.693 [+0.627, +0.758], P 1.00 | -0.167 [-0.173, -0.162], P 1.00 | yes |
| gru | ippo | -0.064 [-0.102, -0.026], P 0.18 (fail) | +0.007 [+0.002, +0.012], P 0.62 (fail) | -0.005 [-0.034, +0.024], P 0.37 (fail) | -0.045 [-0.063, -0.026], P 0.78 | no |
| gru (GPU) | mappo_cf | +0.377 [+0.301, +0.452], P 0.90 | +0.077 [+0.071, +0.083], P 1.00 | +0.700 [+0.626, +0.775], P 1.00 | -0.169 [-0.175, -0.163], P 1.00 | yes |
| gru (GPU) | ippo | -0.093 [-0.144, -0.041], P 0.27 (fail) | +0.006 [+0.001, +0.011], P 0.67 (fail) | -0.015 [-0.041, +0.011], P 0.37 (fail) | -0.056 [-0.076, -0.036], P 0.87 | no |
| lstm (GPU) | mappo_cf | +0.180 [+0.049, +0.312], P 0.63 (fail) | +0.064 [+0.057, +0.072], P 0.97 | +0.595 [+0.514, +0.676], P 0.90 | -0.166 [-0.171, -0.162], P 1.00 | no |
| lstm (GPU) | ippo | -0.013 [-0.076, +0.050], P 0.45 (fail) | +0.012 [+0.005, +0.020], P 0.67 (fail) | +0.018 [-0.028, +0.063], P 0.52 (fail) | -0.043 [-0.064, -0.022], P 0.73 (fail) | no |
| transformer (GPU) | mappo_cf | +0.153 [+0.068, +0.237], P 0.60 (fail) | +0.059 [+0.049, +0.068], P 0.95 | +1.286 [+1.185, +1.387], P 0.97 | -0.140 [-0.161, -0.120], P 0.93 | no |
| transformer (GPU) | ippo | -0.033 [-0.059, -0.007], P 0.28 (fail) | +0.004 [-0.000, +0.008], P 0.62 (fail) | +0.046 [-0.027, +0.120], P 0.55 (fail) | -0.021 [-0.036, -0.006], P 0.63 (fail) | no |

## Other encoder − GRU (same arm, paired by fold and seed): difference [95% CI], P(better than GRU)

| Encoder | Arm | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|---|
| gru (GPU) | a | +0.000, P 0.50 | +0.000, P 0.50 | +0.000, P 0.50 | +0.000, P 0.50 |
| gru (GPU) | mappo_cf | +0.010 [-0.040, +0.061], P 0.60 | +0.002 [-0.001, +0.005], P 0.50 | +0.007 [-0.050, +0.064], P 0.50 | -0.002 [-0.008, +0.005], P 0.57 |
| gru (GPU) | ippo | -0.029 [-0.079, +0.020], P 0.38 | -0.001 [-0.007, +0.006], P 0.50 | -0.010 [-0.044, +0.024], P 0.48 | -0.012 [-0.027, +0.003], P 0.62 |
| lstm (GPU) | a | +0.052 [-0.001, +0.104], P 0.57 | +0.017 [+0.013, +0.021], P 0.75 | +0.001 [-0.044, +0.046], P 0.33 | +0.021 [+0.019, +0.023], P 0.20 |
| lstm (GPU) | mappo_cf | -0.135 [-0.258, -0.012], P 0.37 | +0.006 [-0.002, +0.015], P 0.60 | -0.096 [-0.186, -0.007], P 0.50 | +0.022 [+0.016, +0.029], P 0.13 |
| lstm (GPU) | ippo | +0.102 [+0.028, +0.177], P 0.60 | +0.023 [+0.015, +0.031], P 0.78 | +0.024 [-0.037, +0.084], P 0.47 | +0.022 [+0.008, +0.037], P 0.30 |
| transformer (GPU) | a | -0.111 [-0.151, -0.070], P 0.20 | -0.005 [-0.009, -0.001], P 0.37 | -0.832 [-0.867, -0.796], P 0.13 | +0.026 [+0.024, +0.028], P 0.00 |
| transformer (GPU) | mappo_cf | -0.325 [-0.430, -0.219], P 0.27 | -0.022 [-0.033, -0.010], P 0.20 | -0.239 [-0.355, -0.123], P 0.30 | +0.053 [+0.031, +0.076], P 0.03 |
| transformer (GPU) | ippo | -0.080 [-0.144, -0.016], P 0.33 | -0.008 [-0.015, -0.001], P 0.33 | -0.781 [-0.862, -0.700], P 0.17 | +0.049 [+0.031, +0.068], P 0.07 |

P(better) counts ties as 1/2; lower cost is better. Exploratory: no multiple-testing correction across encoders; read as a sensitivity check of the confirmation to the encoder's architecture.
