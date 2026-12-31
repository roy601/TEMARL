# EEMARL v3 encoder study: casinolimit (EXPLORATORY, after the opening; decides nothing)

EEMARL v3 encoder study 0.2 (2026-12-30); written 2026-12-31T14:45:50. Decisive folds CL1, CL3, CL4, seeds 20-29, the same opening bundles for every encoder (checked). gru = the opened confirmation (CPU). Every encoder has its own comparator (a): the same rule on that encoder's predictions. (GPU) = Stage 4's PPO update on the GPU (v3_gpu.py), everything else as on the CPU; gru (GPU) - gru shows what the device alone changes.

## Levels (mean of the decisive fold means)

| Encoder | Arm | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|---|
| gru | a | 19.477 | 0.013 | 7.200 | 0.700 |
| gru | mappo_cf | 19.484 | 0.013 | 7.201 | 0.699 |
| gru | ippo | 19.477 | 0.013 | 7.200 | 0.700 |
| gru (GPU) | a | 19.477 | 0.013 | 7.200 | 0.700 |
| gru (GPU) | mappo_cf | 19.488 | 0.013 | 7.201 | 0.699 |
| gru (GPU) | ippo | 19.477 | 0.013 | 7.200 | 0.700 |
| lstm (GPU) | a | 19.554 | 0.015 | 7.216 | 0.692 |
| lstm (GPU) | mappo_cf | 19.525 | 0.014 | 7.209 | 0.649 |
| lstm (GPU) | ippo | 19.536 | 0.015 | 7.214 | 0.684 |
| transformer (GPU) | a | 19.546 | 0.016 | 7.247 | 0.711 |
| transformer (GPU) | mappo_cf | 19.497 | 0.016 | 7.240 | 0.647 |
| transformer (GPU) | ippo | 19.527 | 0.016 | 7.243 | 0.676 |

## Each encoder: arm − its own comparator (a): difference, P(better) (confirmation's rule as yardstick)

| Encoder | Arm | E1 | P1 | depth | cost per engaged | all 4 pass |
|---|---|---|---|---|---|---|
| gru | mappo_cf | +0.007 [-0.001, +0.015], P 0.57 (fail) | +0.000, P 0.50 (fail) | +0.001 [-0.000, +0.003], P 0.57 (fail) | -0.001 [-0.001, -0.000], P 0.58 (fail) | no |
| gru | ippo | +0.000, P 0.50 (fail) | +0.000, P 0.50 (fail) | +0.000, P 0.50 (fail) | -0.000 [-0.000, +0.000], P 0.55 (fail) | no |
| gru (GPU) | mappo_cf | +0.011 [+0.001, +0.022], P 0.58 (fail) | +0.000, P 0.50 (fail) | +0.002 [+0.000, +0.003], P 0.58 (fail) | -0.001 [-0.002, -0.000], P 0.60 (fail) | no |
| gru (GPU) | ippo | +0.000, P 0.50 (fail) | +0.000, P 0.50 (fail) | +0.000, P 0.50 (fail) | -0.000 [-0.000, +0.000], P 0.55 (fail) | no |
| lstm (GPU) | mappo_cf | -0.029 [-0.074, +0.016], P 0.48 (fail) | -0.001 [-0.002, +0.000], P 0.47 (fail) | -0.006 [-0.017, +0.005], P 0.48 (fail) | -0.043 [-0.107, +0.021], P 0.53 (fail) | no |
| lstm (GPU) | ippo | -0.018 [-0.059, +0.023], P 0.48 (fail) | +0.000, P 0.50 (fail) | -0.001 [-0.004, +0.002], P 0.48 (fail) | -0.008 [-0.025, +0.010], P 0.50 (fail) | no |
| transformer (GPU) | mappo_cf | -0.049 [-0.110, +0.013], P 0.45 (fail) | +0.000 [-0.002, +0.002], P 0.50 (fail) | -0.007 [-0.016, +0.002], P 0.45 (fail) | -0.064 [-0.139, +0.011], P 0.43 (fail) | no |
| transformer (GPU) | ippo | -0.018 [-0.046, +0.010], P 0.43 (fail) | +0.000 [-0.001, +0.001], P 0.50 (fail) | -0.004 [-0.009, +0.001], P 0.43 (fail) | -0.034 [-0.077, +0.009], P 0.42 (fail) | no |

## Other encoder − GRU (same arm, paired by fold and seed): difference [95% CI], P(better than GRU)

| Encoder | Arm | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|---|
| gru (GPU) | a | +0.000, P 0.50 | +0.000, P 0.50 | +0.000, P 0.50 | +0.000, P 0.50 |
| gru (GPU) | mappo_cf | +0.004 [-0.005, +0.014], P 0.48 | +0.000, P 0.50 | +0.000 [-0.001, +0.002], P 0.48 | -0.000 [-0.001, +0.000], P 0.55 |
| gru (GPU) | ippo | +0.000, P 0.50 | +0.000, P 0.50 | +0.000, P 0.50 | +0.000, P 0.50 |
| lstm (GPU) | a | +0.077 [+0.050, +0.104], P 0.63 | +0.002 [+0.001, +0.002], P 0.65 | +0.016 [+0.011, +0.021], P 0.67 | -0.008 [-0.009, -0.007], P 0.67 |
| lstm (GPU) | mappo_cf | +0.041 [-0.011, +0.093], P 0.60 | +0.001 [-0.000, +0.002], P 0.62 | +0.008 [-0.005, +0.022], P 0.63 | -0.050 [-0.114, +0.014], P 0.70 |
| lstm (GPU) | ippo | +0.059 [+0.011, +0.106], P 0.63 | +0.002 [+0.001, +0.002], P 0.65 | +0.015 [+0.009, +0.020], P 0.63 | -0.016 [-0.033, +0.001], P 0.70 |
| transformer (GPU) | a | +0.069 [+0.043, +0.094], P 0.60 | +0.003 [+0.002, +0.003], P 0.70 | +0.047 [+0.042, +0.053], P 0.88 | +0.011 [+0.010, +0.012], P 0.53 |
| transformer (GPU) | mappo_cf | +0.013 [-0.047, +0.072], P 0.57 | +0.003 [+0.001, +0.005], P 0.70 | +0.039 [+0.029, +0.049], P 0.82 | -0.053 [-0.128, +0.023], P 0.60 |
| transformer (GPU) | ippo | +0.050 [+0.011, +0.089], P 0.60 | +0.003 [+0.002, +0.004], P 0.67 | +0.043 [+0.035, +0.051], P 0.85 | -0.024 [-0.066, +0.019], P 0.60 |

P(better) counts ties as 1/2; lower cost is better. Exploratory: no multiple-testing correction across encoders; read as a sensitivity check of the confirmation to the encoder's architecture.
