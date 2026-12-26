# EEMARL v3 Stage 2 decision rules (encoder v3 and count lookups): casinolimit (goal: none)

**Development data only.** The select runs of folds CL1, CL4 on the exact bundles the frozen learner cells were scored on (seeds 10-19, 240 bundles each, uniform seed = seed + 5000). No evaluation run was read. Every run was already analysed in earlier studies.

Privileged rules see the simulator's present (the command about to execute, its zone, exposure, goal flags). They are references for what a better-informed team could reach; they are not policies and not proven upper bounds.

best_fixed on these data: **fixed low_network** (highest E1 of the five fixed responses). Best deployable rule: **joint:predicted_sum+low** (highest E1 of every deployable rule; ties: P1, then cost).

## Levels (mean of the development-fold levels)

| Rule | Deployable | E1 | depth | cost_per_engaged | exposed | cost_per_bundle | useful_high_share | lure_engagements_per_bundle | dead_end_exposures_per_bundle |
|---|---|---|---|---|---|---|---|---|---|
| null | yes | 2.273 | 2.202 | 0.000 | 0.436 | 0.000 | - | 0.000 | 0.000 |
| fixed low_network | yes | 20.801 | 7.950 | 1.007 | 0.637 | 62.663 | - | 0.000 | 0.000 |
| fixed high_environment | yes | 3.945 | 3.452 | 13.231 | 0.537 | 156.656 | 0.327 | 0.000 | 0.000 |
| fixed lure_credential | yes | 2.149 | 2.040 | 9.720 | 0.981 | 62.663 | - | 6.448 | 2.561 |
| fixed lure_file | yes | 2.087 | 1.943 | 9.999 | 0.963 | 62.663 | - | 6.262 | 2.480 |
| fixed high_persona | yes | 4.256 | 3.448 | 12.266 | 0.533 | 156.656 | 0.327 | 0.000 | 0.000 |
| independent:allowed | yes | 11.222 | 6.124 | 0.978 | 0.811 | 32.786 | 0.927 | 3.629 | 1.320 |
| independent:lookup | yes | 15.394 | 7.104 | 0.468 | 0.721 | 21.484 | 0.980 | 1.831 | 0.735 |
| independent:lookup_burn | yes | 15.093 | 7.000 | 0.136 | 0.691 | 6.174 | 0.991 | 1.516 | 0.617 |
| independent:lookup_sum | yes | 16.914 | 7.371 | 0.418 | 0.694 | 21.145 | 0.974 | 1.316 | 0.533 |
| independent:lookup2 | yes | 12.802 | 6.526 | 0.630 | 0.774 | 24.179 | 0.929 | 2.856 | 1.088 |
| independent:lookup2_burn | yes | 12.962 | 6.530 | 0.165 | 0.735 | 6.404 | 0.930 | 2.324 | 0.912 |
| independent:lookup2_sum | yes | 15.600 | 7.127 | 0.495 | 0.728 | 23.156 | 0.907 | 1.944 | 0.757 |
| independent:predicted | yes | 16.394 | 7.266 | 0.467 | 0.706 | 22.925 | 0.923 | 1.625 | 0.643 |
| independent:predicted_burn | yes | 16.142 | 7.181 | 0.133 | 0.675 | 6.466 | 0.806 | 1.259 | 0.515 |
| independent:predicted_sum | yes | 18.104 | 7.581 | 0.419 | 0.681 | 22.674 | 0.900 | 1.058 | 0.424 |
| independent:tech | no | 12.121 | 6.561 | 0.915 | 0.847 | 33.031 | 0.951 | 4.471 | 1.683 |
| joint:allowed | yes | 16.271 | 7.525 | 1.163 | 0.660 | 56.592 | 0.422 | 7.085 | 0.152 |
| joint:lookup | yes | 18.608 | 7.830 | 0.683 | 0.641 | 37.673 | 0.194 | 3.193 | 0.061 |
| joint:lookup_burn | yes | 17.839 | 7.682 | 0.204 | 0.625 | 10.887 | 0.286 | 2.734 | 0.057 |
| joint:lookup_sum | yes | 19.315 | 7.902 | 0.622 | 0.632 | 35.683 | 0.176 | 2.335 | 0.020 |
| joint:lookup2 | yes | 17.279 | 7.615 | 0.876 | 0.651 | 45.345 | 0.234 | 5.320 | 0.103 |
| joint:lookup2_burn | yes | 16.640 | 7.487 | 0.274 | 0.635 | 13.675 | 0.390 | 4.580 | 0.100 |
| joint:lookup2_sum | yes | 18.845 | 7.853 | 0.744 | 0.636 | 41.968 | 0.207 | 3.840 | 0.031 |
| joint:predicted | yes | 19.272 | 7.894 | 0.591 | 0.635 | 34.052 | 0.278 | 3.588 | 0.050 |
| joint:predicted_burn | yes | 18.494 | 7.734 | 0.197 | 0.621 | 10.929 | 0.273 | 3.056 | 0.046 |
| joint:predicted_sum | yes | 19.953 | 7.987 | 0.539 | 0.629 | 32.138 | 0.274 | 2.665 | 0.007 |
| joint:tech | no | 21.325 | 8.864 | 0.896 | 0.651 | 57.280 | 0.416 | 11.007 | 0.314 |
| independent:lookup+low | yes | 16.242 | 7.199 | 1.324 | 0.724 | 64.008 | 0.980 | 1.779 | 0.712 |
| independent:lookup_burn+low | yes | 16.951 | 7.303 | 1.250 | 0.711 | 63.025 | - | 1.529 | 0.617 |
| independent:lookup_sum+low | yes | 17.819 | 7.464 | 1.197 | 0.697 | 63.669 | 0.974 | 1.264 | 0.510 |
| independent:lookup2+low | yes | 13.595 | 6.639 | 1.636 | 0.776 | 66.710 | 0.929 | 2.801 | 1.066 |
| independent:lookup2_burn+low | yes | 14.676 | 6.845 | 1.455 | 0.757 | 64.015 | 0.931 | 2.412 | 0.937 |
| independent:lookup2_sum+low | yes | 16.471 | 7.234 | 1.330 | 0.731 | 65.685 | 0.907 | 1.889 | 0.734 |
| independent:predicted+low | yes | 17.311 | 7.360 | 1.262 | 0.709 | 65.449 | 0.923 | 1.569 | 0.617 |
| independent:predicted_burn+low | yes | 17.993 | 7.460 | 1.169 | 0.697 | 63.029 | 0.798 | 1.278 | 0.517 |
| independent:predicted_sum+low | yes | 19.088 | 7.672 | 1.141 | 0.684 | 65.199 | 0.900 | 1.001 | 0.399 |
| joint:lookup+low | yes | 19.608 | 7.893 | 1.316 | 0.650 | 76.818 | 0.194 | 2.996 | 0.059 |
| joint:lookup_burn+low | yes | 19.861 | 7.917 | 1.105 | 0.648 | 65.497 | 0.286 | 2.594 | 0.054 |
| joint:lookup_sum+low | yes | 20.337 | 7.964 | 1.240 | 0.642 | 75.235 | 0.176 | 2.152 | 0.018 |
| joint:lookup2+low | yes | 18.283 | 7.707 | 1.523 | 0.658 | 83.432 | 0.234 | 5.054 | 0.100 |
| joint:lookup2_burn+low | yes | 18.691 | 7.760 | 1.216 | 0.655 | 68.100 | 0.397 | 4.428 | 0.094 |
| joint:lookup2_sum+low | yes | 19.886 | 7.935 | 1.354 | 0.643 | 80.654 | 0.207 | 3.600 | 0.030 |
| joint:predicted+low | yes | 20.219 | 7.980 | 1.227 | 0.642 | 74.209 | 0.279 | 3.344 | 0.048 |
| joint:predicted_burn+low | yes | 20.426 | 7.997 | 1.071 | 0.642 | 65.446 | 0.272 | 2.906 | 0.044 |
| joint:predicted_sum+low | yes | 20.906 | 8.065 | 1.163 | 0.637 | 72.716 | 0.275 | 2.439 | 0.007 |
| learner IPPO_CF_strict C10 | yes | 19.231 | 7.724 | 0.304 | 0.627 | 17.761 | - | 0.168 | 0.068 |
| learner MAPPO_CF_silent C10 | yes | 20.068 | 7.894 | 0.394 | 0.626 | 23.719 | - | 0.001 | 0.000 |
| learner strict_IPPO C00 | yes | 20.207 | 7.903 | 0.784 | 0.636 | 47.415 | - | 0.082 | 0.032 |

## Headroom against each comparator (paired by seed on identical bundles)

Gate (provisional, PLAN.md Stage 1): GO if the best rule's gain, with the frozen guard holding, is at least 2 x the frozen minimum (E1 0.5, depth 0.5, P1 0.03, cost per engaged 5% of the comparator).

### against best_fixed (fixed low_network)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 20.801 | 0.500 | joint:tech | +0.523 [0.255, 0.791] | joint:predicted_sum+low | +0.105 [0.048, 0.162] | **NO-GO** |
| depth | 7.950 | 0.500 | joint:tech | +0.914 [0.857, 0.970] | joint:predicted_sum+low | +0.115 [0.101, 0.129] | **NO-GO** |
| cost_per_engaged | 1.007 | 0.050 | joint:predicted_sum | -0.467 [-0.474, -0.461] | joint:predicted_sum | -0.467 [-0.474, -0.461] | **GO** |

Rules better than best_fixed on every metric by at least its minimum: joint:tech

### against best_deployable (joint:predicted_sum+low)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 20.906 | 0.500 | joint:tech | +0.418 [0.175, 0.662] | fixed low_network | -0.105 [-0.162, -0.048] | **NO-GO** |
| depth | 8.065 | 0.500 | joint:tech | +0.799 [0.740, 0.858] | joint:predicted_burn+low | -0.068 [-0.084, -0.051] | **NO-GO** |
| cost_per_engaged | 1.163 | 0.058 | joint:predicted_sum | -0.624 [-0.631, -0.616] | joint:predicted_sum | -0.624 [-0.631, -0.616] | **GO** |

Rules better than best_deployable on every metric by at least its minimum: **none**

### against IPPO_CF_strict C10

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 19.231 | 0.500 | joint:tech | +2.094 [1.685, 2.502] | joint:predicted_sum+low | +1.675 [1.368, 1.983] | **GO** |
| depth | 7.724 | 0.500 | joint:tech | +1.140 [1.055, 1.225] | joint:predicted_sum+low | +0.341 [0.282, 0.400] | **GO** |
| cost_per_engaged | 0.304 | 0.015 | joint:predicted_burn | -0.107 [-0.173, -0.041] | joint:predicted_burn | -0.107 [-0.173, -0.041] | **GO** |

Rules better than IPPO_CF_strict C10 on every metric by at least its minimum: **none**

### against MAPPO_CF_silent C10

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 20.068 | 0.500 | joint:tech | +1.257 [0.984, 1.529] | joint:predicted_sum+low | +0.838 [0.648, 1.029] | **GO** |
| depth | 7.894 | 0.500 | joint:tech | +0.970 [0.917, 1.022] | joint:predicted_sum+low | +0.171 [0.141, 0.201] | **NO-GO** |
| cost_per_engaged | 0.394 | 0.020 | joint:predicted_sum | +0.146 [0.096, 0.196] | joint:predicted_sum | +0.146 [0.096, 0.196] | **NO-GO** |

Rules better than MAPPO_CF_silent C10 on every metric by at least its minimum: **none**

### against strict_IPPO C00

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 20.207 | 0.500 | joint:tech | +1.117 [0.794, 1.441] | joint:predicted_sum+low | +0.699 [0.470, 0.928] | **GO** |
| depth | 7.903 | 0.500 | joint:tech | +0.961 [0.904, 1.018] | joint:predicted_sum+low | +0.162 [0.123, 0.202] | **NO-GO** |
| cost_per_engaged | 0.784 | 0.039 | joint:predicted_sum | -0.245 [-0.392, -0.097] | joint:predicted_sum | -0.245 [-0.392, -0.097] | **GO** |

Rules better than strict_IPPO C00 on every metric by at least its minimum: **none**

## Value of information and of coordination (paired contrasts, mean of fold means)

| Contrast | E1 | depth | cost_per_engaged |
|---|---|---|---|
| independent:lookup - independent:allowed | +4.172 [3.993, 4.351] | +0.981 [0.928, 1.033] | -0.511 [-0.521, -0.500] |
| independent:tech - independent:lookup | -3.273 [-3.522, -3.024] | -0.544 [-0.619, -0.469] | +0.448 [0.434, 0.461] |
| independent:lookup_burn - independent:lookup | -0.301 [-0.404, -0.197] | -0.105 [-0.131, -0.079] | -0.332 [-0.338, -0.325] |
| independent:lookup_sum - independent:lookup | +1.520 [1.442, 1.597] | +0.267 [0.244, 0.289] | -0.049 [-0.052, -0.047] |
| independent:lookup+low - independent:lookup | +0.848 [0.759, 0.936] | +0.094 [0.073, 0.116] | +0.856 [0.844, 0.869] |
| independent:lookup_sum+low - independent:lookup_sum | +0.905 [0.807, 1.002] | +0.093 [0.069, 0.117] | +0.779 [0.770, 0.788] |
| independent:lookup2 - independent:lookup | -2.592 [-2.743, -2.441] | -0.578 [-0.617, -0.539] | +0.162 [0.156, 0.169] |
| independent:predicted - independent:lookup | +1.000 [0.887, 1.113] | +0.162 [0.130, 0.194] | -0.001 [-0.004, 0.003] |
| independent:predicted - independent:lookup2 | +3.592 [3.444, 3.740] | +0.740 [0.699, 0.781] | -0.163 [-0.170, -0.156] |
| independent:tech - independent:predicted | -4.272 [-4.484, -4.061] | -0.706 [-0.773, -0.639] | +0.448 [0.435, 0.461] |
| independent:lookup2_sum - independent:lookup_sum | -1.313 [-1.434, -1.193] | -0.244 [-0.283, -0.205] | +0.077 [0.073, 0.080] |
| independent:predicted_sum - independent:lookup_sum | +1.191 [1.078, 1.303] | +0.210 [0.184, 0.235] | +0.000 [-0.002, 0.003] |
| independent:predicted_sum - independent:lookup2_sum | +2.504 [2.373, 2.635] | +0.453 [0.417, 0.490] | -0.076 [-0.080, -0.072] |
| independent:lookup2_burn - independent:lookup_burn | -2.131 [-2.240, -2.022] | -0.469 [-0.506, -0.433] | +0.029 [0.028, 0.029] |
| independent:predicted_burn - independent:lookup_burn | +1.049 [0.943, 1.155] | +0.181 [0.155, 0.207] | -0.003 [-0.003, -0.002] |
| independent:predicted_burn - independent:lookup2_burn | +3.180 [3.066, 3.295] | +0.650 [0.617, 0.684] | -0.031 [-0.032, -0.031] |
| independent:lookup2+low - independent:lookup+low | -2.647 [-2.803, -2.490] | -0.559 [-0.597, -0.522] | +0.312 [0.294, 0.331] |
| independent:predicted+low - independent:lookup+low | +1.069 [0.951, 1.187] | +0.161 [0.132, 0.191] | -0.062 [-0.073, -0.052] |
| independent:predicted+low - independent:lookup2+low | +3.716 [3.574, 3.857] | +0.720 [0.680, 0.761] | -0.375 [-0.393, -0.357] |
| independent:lookup2_sum+low - independent:lookup_sum+low | -1.347 [-1.473, -1.222] | -0.230 [-0.264, -0.196] | +0.133 [0.123, 0.142] |
| independent:predicted_sum+low - independent:lookup_sum+low | +1.269 [1.154, 1.385] | +0.208 [0.185, 0.230] | -0.056 [-0.064, -0.049] |
| independent:predicted_sum+low - independent:lookup2_sum+low | +2.617 [2.489, 2.744] | +0.438 [0.404, 0.471] | -0.189 [-0.199, -0.179] |
| independent:lookup2_burn+low - independent:lookup_burn+low | -2.275 [-2.412, -2.138] | -0.458 [-0.495, -0.421] | +0.205 [0.194, 0.216] |
| independent:predicted_burn+low - independent:lookup_burn+low | +1.043 [0.918, 1.168] | +0.157 [0.128, 0.186] | -0.080 [-0.090, -0.070] |
| independent:predicted_burn+low - independent:lookup2_burn+low | +3.318 [3.201, 3.434] | +0.615 [0.579, 0.650] | -0.285 [-0.296, -0.275] |
| independent:tech - independent:allowed | +0.900 [0.760, 1.039] | +0.437 [0.391, 0.483] | -0.063 [-0.076, -0.051] |
| joint:lookup - joint:allowed | +2.337 [2.154, 2.520] | +0.305 [0.254, 0.356] | -0.480 [-0.491, -0.468] |
| joint:tech - joint:lookup | +2.716 [2.441, 2.991] | +1.034 [0.972, 1.096] | +0.213 [0.202, 0.225] |
| joint:lookup_burn - joint:lookup | -0.769 [-0.858, -0.680] | -0.148 [-0.169, -0.127] | -0.479 [-0.489, -0.469] |
| joint:lookup_sum - joint:lookup | +0.707 [0.603, 0.810] | +0.072 [0.048, 0.096] | -0.061 [-0.066, -0.057] |
| joint:lookup+low - joint:lookup | +1.000 [0.865, 1.135] | +0.063 [0.038, 0.088] | +0.633 [0.620, 0.645] |
| joint:lookup_sum+low - joint:lookup_sum | +1.022 [0.874, 1.169] | +0.062 [0.035, 0.090] | +0.618 [0.608, 0.628] |
| joint:lookup2 - joint:lookup | -1.329 [-1.454, -1.205] | -0.214 [-0.234, -0.195] | +0.193 [0.187, 0.200] |
| joint:predicted - joint:lookup | +0.664 [0.544, 0.783] | +0.064 [0.040, 0.088] | -0.092 [-0.096, -0.087] |
| joint:predicted - joint:lookup2 | +1.993 [1.861, 2.125] | +0.279 [0.255, 0.303] | -0.285 [-0.291, -0.279] |
| joint:tech - joint:predicted | +2.053 [1.772, 2.333] | +0.970 [0.911, 1.029] | +0.305 [0.294, 0.316] |
| joint:lookup2_sum - joint:lookup_sum | -0.470 [-0.599, -0.340] | -0.049 [-0.069, -0.029] | +0.122 [0.117, 0.127] |
| joint:predicted_sum - joint:lookup_sum | +0.638 [0.556, 0.720] | +0.086 [0.070, 0.102] | -0.082 [-0.085, -0.080] |
| joint:predicted_sum - joint:lookup2_sum | +1.108 [0.967, 1.249] | +0.135 [0.112, 0.158] | -0.204 [-0.209, -0.200] |
| joint:lookup2_burn - joint:lookup_burn | -1.199 [-1.289, -1.110] | -0.195 [-0.220, -0.170] | +0.070 [0.068, 0.072] |
| joint:predicted_burn - joint:lookup_burn | +0.655 [0.560, 0.750] | +0.052 [0.030, 0.075] | -0.007 [-0.009, -0.006] |
| joint:predicted_burn - joint:lookup2_burn | +1.854 [1.739, 1.970] | +0.247 [0.220, 0.275] | -0.077 [-0.080, -0.074] |
| joint:lookup2+low - joint:lookup+low | -1.326 [-1.465, -1.186] | -0.186 [-0.205, -0.168] | +0.208 [0.197, 0.219] |
| joint:predicted+low - joint:lookup+low | +0.610 [0.503, 0.718] | +0.087 [0.067, 0.107] | -0.089 [-0.097, -0.080] |
| joint:predicted+low - joint:lookup2+low | +1.936 [1.827, 2.045] | +0.274 [0.249, 0.298] | -0.297 [-0.306, -0.287] |
| joint:lookup2_sum+low - joint:lookup_sum+low | -0.451 [-0.581, -0.321] | -0.029 [-0.047, -0.011] | +0.114 [0.105, 0.123] |
| joint:predicted_sum+low - joint:lookup_sum+low | +0.570 [0.474, 0.665] | +0.101 [0.085, 0.117] | -0.077 [-0.083, -0.071] |
| joint:predicted_sum+low - joint:lookup2_sum+low | +1.020 [0.884, 1.156] | +0.130 [0.110, 0.150] | -0.191 [-0.200, -0.182] |
| joint:lookup2_burn+low - joint:lookup_burn+low | -1.171 [-1.303, -1.038] | -0.157 [-0.177, -0.136] | +0.111 [0.104, 0.119] |
| joint:predicted_burn+low - joint:lookup_burn+low | +0.565 [0.470, 0.659] | +0.081 [0.061, 0.100] | -0.034 [-0.040, -0.029] |
| joint:predicted_burn+low - joint:lookup2_burn+low | +1.735 [1.626, 1.845] | +0.237 [0.215, 0.260] | -0.145 [-0.152, -0.139] |
| joint:tech - joint:allowed | +5.053 [4.756, 5.351] | +1.339 [1.266, 1.412] | -0.266 [-0.283, -0.250] |
| joint:allowed - independent:allowed | +5.049 [4.894, 5.205] | +1.401 [1.352, 1.451] | +0.184 [0.173, 0.195] |
| joint:lookup - independent:lookup | +3.214 [3.059, 3.370] | +0.726 [0.694, 0.757] | +0.215 [0.210, 0.221] |
| joint:lookup_burn - independent:lookup_burn | +2.746 [2.596, 2.896] | +0.682 [0.655, 0.710] | +0.068 [0.066, 0.071] |
| joint:lookup_sum - independent:lookup_sum | +2.401 [2.281, 2.521] | +0.531 [0.507, 0.555] | +0.203 [0.199, 0.207] |
| joint:lookup2 - independent:lookup2 | +4.477 [4.297, 4.657] | +1.089 [1.045, 1.133] | +0.247 [0.238, 0.256] |
| joint:lookup2_burn - independent:lookup2_burn | +3.677 [3.540, 3.815] | +0.957 [0.917, 0.996] | +0.109 [0.106, 0.113] |
| joint:lookup2_sum - independent:lookup2_sum | +3.245 [3.095, 3.395] | +0.726 [0.693, 0.758] | +0.249 [0.243, 0.255] |
| joint:predicted - independent:predicted | +2.878 [2.716, 3.041] | +0.628 [0.592, 0.663] | +0.125 [0.119, 0.130] |
| joint:predicted_burn - independent:predicted_burn | +2.352 [2.228, 2.475] | +0.554 [0.525, 0.582] | +0.064 [0.061, 0.066] |
| joint:predicted_sum - independent:predicted_sum | +1.849 [1.770, 1.928] | +0.407 [0.386, 0.428] | +0.121 [0.118, 0.123] |
| joint:tech - independent:tech | +9.203 [8.975, 9.431] | +2.304 [2.242, 2.365] | -0.019 [-0.030, -0.008] |

## Burn posterior (deployable, shared decoy logs): calibration under each rule

| Rule | Observations | Exposed share | Brier | Brier of the base rate | ECE |
|---|---|---|---|---|---|
| null | 1140840 | 0.440 | 0.1277 | 0.2464 | 0.0026 |
| fixed low_network | 1140840 | 0.631 | 0.0221 | 0.2327 | 0.0003 |
| fixed high_environment | 1140840 | 0.546 | 0.0855 | 0.2479 | 0.0019 |
| fixed lure_credential | 1140840 | 0.949 | 0.0199 | 0.0482 | 0.0004 |
| fixed lure_file | 1140840 | 0.943 | 0.0221 | 0.0540 | 0.0003 |
| fixed high_persona | 1140840 | 0.537 | 0.0800 | 0.2486 | 0.0024 |
| independent:allowed | 1140840 | 0.773 | 0.0191 | 0.1753 | 0.0005 |
| independent:lookup | 1140840 | 0.712 | 0.0201 | 0.2052 | 0.0004 |
| independent:lookup_burn | 1140840 | 0.687 | 0.0409 | 0.2152 | 0.0013 |
| independent:lookup_sum | 1140840 | 0.687 | 0.0207 | 0.2152 | 0.0004 |
| independent:lookup2 | 1140840 | 0.754 | 0.0193 | 0.1856 | 0.0006 |
| independent:lookup2_burn | 1140840 | 0.723 | 0.0402 | 0.2003 | 0.0016 |
| independent:lookup2_sum | 1140840 | 0.712 | 0.0199 | 0.2052 | 0.0005 |
| independent:predicted | 1140840 | 0.698 | 0.0200 | 0.2108 | 0.0003 |
| independent:predicted_burn | 1140840 | 0.672 | 0.0405 | 0.2204 | 0.0011 |
| independent:predicted_sum | 1140840 | 0.668 | 0.0210 | 0.2217 | 0.0003 |
| independent:tech | 1140840 | 0.813 | 0.0151 | 0.1522 | 0.0005 |
| joint:allowed | 1140840 | 0.655 | 0.0237 | 0.2259 | 0.0022 |
| joint:lookup | 1140840 | 0.638 | 0.0230 | 0.2309 | 0.0010 |
| joint:lookup_burn | 1140840 | 0.626 | 0.0409 | 0.2342 | 0.0025 |
| joint:lookup_sum | 1140840 | 0.629 | 0.0229 | 0.2333 | 0.0006 |
| joint:lookup2 | 1140840 | 0.651 | 0.0235 | 0.2273 | 0.0018 |
| joint:lookup2_burn | 1140840 | 0.637 | 0.0414 | 0.2311 | 0.0035 |
| joint:lookup2_sum | 1140840 | 0.634 | 0.0231 | 0.2321 | 0.0011 |
| joint:predicted | 1140840 | 0.633 | 0.0226 | 0.2324 | 0.0008 |
| joint:predicted_burn | 1140840 | 0.620 | 0.0404 | 0.2356 | 0.0022 |
| joint:predicted_sum | 1140840 | 0.622 | 0.0226 | 0.2351 | 0.0004 |
| joint:tech | 1140840 | 0.654 | 0.0195 | 0.2264 | 0.0036 |
| independent:lookup+low | 1140840 | 0.717 | 0.0191 | 0.2031 | 0.0004 |
| independent:lookup_burn+low | 1140840 | 0.705 | 0.0194 | 0.2079 | 0.0004 |
| independent:lookup_sum+low | 1140840 | 0.692 | 0.0196 | 0.2130 | 0.0003 |
| independent:lookup2+low | 1140840 | 0.757 | 0.0185 | 0.1842 | 0.0006 |
| independent:lookup2_burn+low | 1140840 | 0.741 | 0.0185 | 0.1920 | 0.0006 |
| independent:lookup2_sum+low | 1140840 | 0.716 | 0.0189 | 0.2035 | 0.0004 |
| independent:predicted+low | 1140840 | 0.703 | 0.0189 | 0.2087 | 0.0004 |
| independent:predicted_burn+low | 1140840 | 0.692 | 0.0195 | 0.2133 | 0.0003 |
| independent:predicted_sum+low | 1140840 | 0.674 | 0.0197 | 0.2196 | 0.0003 |
| joint:lookup+low | 1140840 | 0.649 | 0.0217 | 0.2279 | 0.0009 |
| joint:lookup_burn+low | 1140840 | 0.646 | 0.0216 | 0.2285 | 0.0009 |
| joint:lookup_sum+low | 1140840 | 0.640 | 0.0215 | 0.2304 | 0.0005 |
| joint:lookup2+low | 1140840 | 0.660 | 0.0221 | 0.2243 | 0.0015 |
| joint:lookup2_burn+low | 1140840 | 0.657 | 0.0220 | 0.2252 | 0.0015 |
| joint:lookup2_sum+low | 1140840 | 0.644 | 0.0215 | 0.2293 | 0.0006 |
| joint:predicted+low | 1140840 | 0.643 | 0.0213 | 0.2295 | 0.0007 |
| joint:predicted_burn+low | 1140840 | 0.641 | 0.0214 | 0.2301 | 0.0007 |
| joint:predicted_sum+low | 1140840 | 0.634 | 0.0212 | 0.2322 | 0.0003 |

Encoder v3 weights used (sha256 of the arrays): CL1 `a8af1e3711b3`, CL4 `238a2952bd35`

## Run

- code identity: `15c8de43ab6c044e`
- jobs: 20, seconds per job (median): 185
- written 2026-12-26T13:43:04
