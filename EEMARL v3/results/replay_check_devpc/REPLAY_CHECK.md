# Replay check of the value part (EEMARL v3 replay check 0.1 (2026-12-29))

Written 2026-12-29T14:21:21. **Development data** (training bundles only; MF1, MF4; seed 10). PLAN.md section 5.10.

Categories of a non-ordinary decision: **shortcut** (`same_attacks`: the code gives 0 without a replay), **equal** (replayed, attack states equal: the code drops the value part), **differs** (the code uses the value part). Value part = gamma x (V(s') - V(s'_cf)) from the cell's critic; MC = gamma x (G_real - G_cf) from playing both branches to the end with the same draws (mean of 4).

## Shares and sizes

| Job | update | EV | shortcut share | equal share | differs share | equal: mean abs team part | shortcut: abs value part | equal: abs value part | differs: abs value part | corr(coded, full credit) |
|---|---|---|---|---|---|---|---|---|---|---|
| mappo_cf MF1 | 44 | 0.489 | 0.157 | 0.256 | 0.084 | 1.275 | 0.489 | 0.573 | 3.584 | 0.985 |
| mappo_cf MF1 | 170 | 0.594 | 0.242 | 0.260 | 0.116 | 0.849 | 0.236 | 0.374 | 2.942 | 0.993 |
| mappo_cf MF1 | 340 | 0.596 | 0.201 | 0.247 | 0.116 | 0.939 | 0.146 | 0.309 | 2.899 | 0.997 |
| mappo_cf MF4 | 44 | 0.391 | 0.186 | 0.273 | 0.091 | 1.072 | 0.335 | 0.500 | 2.858 | 0.982 |
| mappo_cf MF4 | 170 | 0.503 | 0.243 | 0.265 | 0.131 | 0.957 | 0.249 | 0.357 | 2.848 | 0.994 |
| mappo_cf MF4 | 340 | 0.541 | 0.205 | 0.254 | 0.128 | 1.032 | 0.135 | 0.290 | 2.911 | 0.997 |
| ippo_cf MF1 | 44 | 0.369 | 0.162 | 0.264 | 0.087 | 1.182 | 0.373 | 0.956 | 2.577 | 0.928 |
| ippo_cf MF1 | 170 | 0.516 | 0.225 | 0.264 | 0.121 | 0.833 | 0.188 | 0.755 | 2.394 | 0.949 |
| ippo_cf MF1 | 340 | 0.555 | 0.160 | 0.251 | 0.122 | 0.892 | 0.146 | 0.704 | 2.517 | 0.958 |
| ippo_cf MF4 | 44 | 0.353 | 0.250 | 0.294 | 0.103 | 0.954 | 0.240 | 0.678 | 1.983 | 0.950 |
| ippo_cf MF4 | 170 | 0.458 | 0.221 | 0.283 | 0.126 | 0.896 | 0.202 | 0.769 | 2.598 | 0.956 |
| ippo_cf MF4 | 340 | 0.484 | 0.179 | 0.269 | 0.128 | 0.955 | 0.133 | 0.750 | 2.676 | 0.960 |

## Is the critic's value part real? (Monte Carlo sample)

Smaller MSE wins: 'critic' = use the critic's value part, 'zero' = drop it (what the code does for shortcut and equal).

| Job | update | category | n | mean abs MC | mean abs critic | corr(critic, MC) | MSE critic | MSE zero | MC noise (mean s.e.) |
|---|---|---|---|---|---|---|---|---|---|
| mappo_cf MF1 | 44 | shortcut | 80 | 0.014 | 0.533 | -0.033 | 0.514 | 0.003 | 0.015 |
| mappo_cf MF1 | 44 | equal_state | 80 | 0.251 | 0.553 | -0.070 | 0.857 | 0.284 | 0.040 |
| mappo_cf MF1 | 44 | differs | 56 | 5.020 | 2.735 | 0.646 | 33.368 | 60.521 | 1.446 |
| mappo_cf MF1 | 170 | shortcut | 80 | 0.225 | 0.217 | -0.064 | 3.325 | 3.200 | 0.142 |
| mappo_cf MF1 | 170 | equal_state | 80 | 0.446 | 0.364 | 0.053 | 4.629 | 4.478 | 0.083 |
| mappo_cf MF1 | 170 | differs | 78 | 5.497 | 3.242 | 0.523 | 46.824 | 68.543 | 0.957 |
| mappo_cf MF1 | 340 | shortcut | 80 | 0.021 | 0.159 | 0.106 | 0.045 | 0.004 | 0.021 |
| mappo_cf MF1 | 340 | equal_state | 80 | 0.416 | 0.382 | -0.047 | 2.027 | 1.754 | 0.236 |
| mappo_cf MF1 | 340 | differs | 78 | 5.456 | 3.523 | 0.677 | 37.630 | 79.087 | 0.947 |
| mappo_cf MF4 | 44 | shortcut | 80 | 0.054 | 0.334 | 0.039 | 0.232 | 0.035 | 0.056 |
| mappo_cf MF4 | 44 | equal_state | 80 | 0.287 | 0.658 | 0.123 | 1.420 | 0.701 | 0.079 |
| mappo_cf MF4 | 44 | differs | 58 | 3.733 | 2.425 | 0.657 | 21.097 | 36.414 | 1.332 |
| mappo_cf MF4 | 170 | shortcut | 80 | 0.091 | 0.252 | 0.053 | 0.374 | 0.301 | 0.096 |
| mappo_cf MF4 | 170 | equal_state | 80 | 0.427 | 0.383 | 0.156 | 2.413 | 2.485 | 0.077 |
| mappo_cf MF4 | 170 | differs | 80 | 5.624 | 2.703 | 0.483 | 61.040 | 80.385 | 1.102 |
| mappo_cf MF4 | 340 | shortcut | 80 | 0.015 | 0.131 | -0.012 | 0.032 | 0.004 | 0.015 |
| mappo_cf MF4 | 340 | equal_state | 80 | 0.357 | 0.264 | 0.114 | 1.108 | 1.094 | 0.111 |
| mappo_cf MF4 | 340 | differs | 80 | 4.186 | 2.702 | 0.568 | 28.551 | 44.884 | 0.869 |
| ippo_cf MF1 | 44 | shortcut | 80 | 0.017 | 0.401 | 0.085 | 0.277 | 0.005 | 0.017 |
| ippo_cf MF1 | 44 | equal_state | 80 | 0.255 | 1.044 | -0.086 | 2.807 | 0.519 | 0.125 |
| ippo_cf MF1 | 44 | differs | 53 | 5.494 | 2.552 | 0.339 | 45.428 | 60.875 | 1.371 |
| ippo_cf MF1 | 170 | shortcut | 80 | 0.100 | 0.198 | 0.114 | 0.317 | 0.279 | 0.102 |
| ippo_cf MF1 | 170 | equal_state | 80 | 0.305 | 1.015 | -0.186 | 4.975 | 0.742 | 0.127 |
| ippo_cf MF1 | 170 | differs | 80 | 4.621 | 2.566 | 0.221 | 45.279 | 51.715 | 1.125 |
| ippo_cf MF1 | 340 | shortcut | 80 | 0.013 | 0.136 | -0.000 | 0.035 | 0.003 | 0.013 |
| ippo_cf MF1 | 340 | equal_state | 80 | 0.443 | 0.772 | -0.190 | 5.558 | 2.664 | 0.125 |
| ippo_cf MF1 | 340 | differs | 80 | 5.320 | 2.913 | 0.326 | 56.784 | 71.407 | 0.773 |
| ippo_cf MF4 | 44 | shortcut | 80 | 0.015 | 0.249 | -0.069 | 0.100 | 0.001 | 0.014 |
| ippo_cf MF4 | 44 | equal_state | 80 | 0.676 | 0.786 | 0.113 | 11.358 | 10.167 | 0.213 |
| ippo_cf MF4 | 44 | differs | 56 | 5.321 | 1.752 | 0.290 | 51.738 | 57.678 | 1.219 |
| ippo_cf MF4 | 170 | shortcut | 80 | 0.010 | 0.185 | -0.022 | 0.060 | 0.001 | 0.010 |
| ippo_cf MF4 | 170 | equal_state | 80 | 0.201 | 0.722 | 0.192 | 1.075 | 0.196 | 0.062 |
| ippo_cf MF4 | 170 | differs | 80 | 5.289 | 2.179 | 0.347 | 50.491 | 56.631 | 0.681 |
| ippo_cf MF4 | 340 | shortcut | 80 | 0.082 | 0.146 | 0.018 | 0.437 | 0.404 | 0.081 |
| ippo_cf MF4 | 340 | equal_state | 80 | 0.316 | 0.906 | 0.038 | 3.885 | 1.069 | 0.202 |
| ippo_cf MF4 | 340 | differs | 80 | 5.974 | 3.036 | 0.390 | 66.513 | 84.802 | 0.583 |

Problems: none
