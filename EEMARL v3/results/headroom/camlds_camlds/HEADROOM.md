# EEMARL v3 Stage 1 headroom: camlds (goal: camlds)

**Development data only.** The select runs of folds MF1, MF4 on the exact bundles the frozen learner cells were scored on (seeds 10-19, 240 bundles each, uniform seed = seed + 5000). No evaluation run was read. Every run was already analysed in earlier studies.

Privileged rules see the simulator's present (the command about to execute, its zone, exposure, goal flags). They are references for what a better-informed team could reach; they are not policies and not proven upper bounds.

best_fixed on these data: **fixed high_environment** (highest E1 of the five fixed responses). Best deployable rule: **joint:lookup_burn+low** (highest E1 of every deployable rule; ties: P1, then cost).

## Levels (mean of the development-fold levels)

| Rule | Deployable | E1 | P1 | depth | cost_per_engaged | exposed | cost_per_bundle | useful_high_share | lure_engagements_per_bundle | dead_end_exposures_per_bundle |
|---|---|---|---|---|---|---|---|---|---|---|
| null | yes | 0.781 | 0.000 | 1.025 | 0.000 | 0.146 | 0.000 | - | 0.000 | 0.000 |
| fixed low_network | yes | 3.553 | 0.000 | 5.947 | 1.066 | 0.313 | 11.387 | - | 0.000 | 0.000 |
| fixed high_environment | yes | 4.635 | 0.004 | 3.346 | 2.054 | 0.222 | 28.610 | 0.408 | 0.000 | 0.000 |
| fixed lure_credential | yes | 1.816 | 0.001 | 2.898 | 2.083 | 0.826 | 11.366 | - | 5.449 | 2.172 |
| fixed lure_file | yes | 1.890 | 0.005 | 3.104 | 2.016 | 0.867 | 11.452 | - | 5.669 | 2.239 |
| fixed high_persona | yes | 3.989 | 0.015 | 3.539 | 2.466 | 0.287 | 29.007 | 0.408 | 0.000 | 0.000 |
| present low_network | yes | 3.187 | 0.000 | 5.655 | 0.475 | 0.303 | 4.542 | - | 0.000 | 0.000 |
| present high_environment | yes | 6.903 | 0.018 | 3.876 | 0.989 | 0.289 | 20.520 | 0.982 | 0.000 | 0.000 |
| present lure_credential | yes | 1.795 | 0.001 | 2.951 | 0.840 | 0.816 | 4.520 | - | 5.322 | 2.137 |
| present lure_file | yes | 1.883 | 0.005 | 3.125 | 0.813 | 0.862 | 4.593 | - | 5.560 | 2.219 |
| present high_persona | yes | 7.018 | 0.193 | 4.602 | 1.089 | 0.388 | 22.418 | 0.984 | 0.000 | 0.000 |
| independent:allowed | yes | 6.928 | 0.024 | 3.875 | 0.801 | 0.376 | 16.507 | 0.987 | 1.627 | 0.420 |
| independent:allowed_burn | yes | 6.757 | 0.023 | 3.725 | 0.667 | 0.377 | 13.386 | 0.987 | 1.608 | 0.444 |
| independent:allowed_sum | yes | 6.170 | 0.021 | 3.760 | 0.824 | 0.448 | 15.143 | 0.992 | 2.821 | 0.726 |
| independent:lookup | yes | 8.294 | 0.188 | 4.681 | 0.802 | 0.345 | 19.977 | 0.988 | 1.236 | 0.258 |
| independent:lookup_burn | yes | 8.348 | 0.187 | 4.583 | 0.693 | 0.356 | 17.374 | 0.988 | 1.283 | 0.299 |
| independent:lookup_sum | yes | 8.092 | 0.187 | 4.737 | 0.807 | 0.371 | 19.613 | 0.988 | 1.534 | 0.370 |
| independent:zone | no | 6.976 | 0.024 | 3.863 | 0.823 | 0.398 | 17.037 | 1.000 | 2.102 | 0.473 |
| independent:tech | no | 10.726 | 0.230 | 8.273 | 0.575 | 0.567 | 18.516 | 0.987 | 4.077 | 0.964 |
| independent:current | no | 11.748 | 0.275 | 8.792 | 0.547 | 0.583 | 19.272 | 1.000 | 4.490 | 0.993 |
| independent:current_burn | no | 12.101 | 0.272 | 8.641 | 0.430 | 0.620 | 15.605 | 1.000 | 4.354 | 1.109 |
| independent:current_goal | no | 10.272 | 0.245 | 7.985 | 0.577 | 0.634 | 17.776 | 1.000 | 5.236 | 1.250 |
| independent:current_goal_burn | no | 11.344 | 0.260 | 8.263 | 0.423 | 0.659 | 14.402 | 1.000 | 4.917 | 1.304 |
| joint:allowed | yes | 7.560 | 0.025 | 4.595 | 0.817 | 0.281 | 18.401 | 0.895 | 1.858 | 0.018 |
| joint:allowed_burn | yes | 7.434 | 0.025 | 4.360 | 0.728 | 0.276 | 16.094 | 0.885 | 1.970 | 0.019 |
| joint:allowed_sum | yes | 7.421 | 0.024 | 4.818 | 0.821 | 0.289 | 18.122 | 0.854 | 3.384 | 0.050 |
| joint:lookup | yes | 9.019 | 0.185 | 5.343 | 0.770 | 0.285 | 20.879 | 0.965 | 1.803 | 0.011 |
| joint:lookup_burn | yes | 8.952 | 0.185 | 5.144 | 0.699 | 0.286 | 18.798 | 0.959 | 1.780 | 0.013 |
| joint:lookup_sum | yes | 8.964 | 0.187 | 5.531 | 0.768 | 0.289 | 20.691 | 0.956 | 2.294 | 0.028 |
| joint:zone | no | 7.846 | 0.025 | 4.751 | 0.820 | 0.296 | 19.071 | 0.902 | 2.708 | 0.017 |
| joint:tech | no | 12.764 | 0.316 | 9.852 | 0.552 | 0.349 | 21.155 | 0.868 | 6.474 | 0.106 |
| joint:current | no | 14.490 | 0.414 | 10.748 | 0.508 | 0.367 | 22.077 | 0.893 | 7.455 | 0.112 |
| joint:current_burn | no | 14.920 | 0.429 | 10.897 | 0.450 | 0.367 | 20.157 | 0.881 | 7.728 | 0.115 |
| joint:current_goal | no | 14.780 | 0.445 | 11.372 | 0.497 | 0.385 | 22.032 | 0.849 | 10.216 | 0.168 |
| joint:current_goal_burn | no | 15.080 | 0.445 | 11.424 | 0.440 | 0.386 | 19.936 | 0.839 | 10.273 | 0.170 |
| independent:allowed+low | yes | 7.245 | 0.024 | 4.128 | 1.095 | 0.389 | 23.597 | 0.987 | 1.566 | 0.403 |
| independent:allowed_burn+low | yes | 7.283 | 0.024 | 4.221 | 0.991 | 0.398 | 21.488 | 0.987 | 1.547 | 0.428 |
| independent:allowed_sum+low | yes | 6.445 | 0.022 | 3.959 | 1.158 | 0.458 | 22.237 | 0.991 | 2.736 | 0.700 |
| independent:lookup+low | yes | 8.646 | 0.187 | 4.957 | 1.065 | 0.359 | 27.692 | 0.988 | 1.188 | 0.245 |
| independent:lookup_burn+low | yes | 8.966 | 0.199 | 5.071 | 0.965 | 0.379 | 25.987 | 0.988 | 1.232 | 0.286 |
| independent:lookup_sum+low | yes | 8.424 | 0.186 | 4.989 | 1.080 | 0.383 | 27.334 | 0.988 | 1.474 | 0.352 |
| joint:allowed+low | yes | 7.887 | 0.025 | 4.867 | 1.068 | 0.300 | 25.147 | 0.895 | 1.790 | 0.017 |
| joint:allowed_burn+low | yes | 7.899 | 0.025 | 4.834 | 0.993 | 0.301 | 23.382 | 0.886 | 1.912 | 0.018 |
| joint:allowed_sum+low | yes | 7.698 | 0.024 | 5.054 | 1.075 | 0.306 | 24.644 | 0.854 | 3.290 | 0.048 |
| joint:lookup+low | yes | 9.370 | 0.184 | 5.625 | 1.012 | 0.304 | 28.495 | 0.965 | 1.741 | 0.011 |
| joint:lookup_burn+low | yes | 9.507 | 0.197 | 5.608 | 0.945 | 0.308 | 26.994 | 0.959 | 1.710 | 0.012 |
| joint:lookup_sum+low | yes | 9.306 | 0.185 | 5.804 | 1.010 | 0.307 | 28.252 | 0.956 | 2.218 | 0.026 |
| learner IPPO_CF_strict C10 | yes | 10.715 | 0.345 | 8.076 | 0.810 | 0.421 | 26.085 | 0.826 | 4.411 | 0.263 |
| learner MAPPO_CF_silent C10 | yes | 11.051 | 0.376 | 8.840 | 0.714 | 0.364 | 23.695 | 0.854 | 3.848 | 0.074 |
| learner strict_IPPO C00 | yes | 10.541 | 0.313 | 6.949 | 0.713 | 0.359 | 22.660 | 0.963 | 1.917 | 0.084 |

## Headroom against each comparator (paired by seed on identical bundles)

Gate (provisional, PLAN.md Stage 1): GO if the best rule's gain, with the frozen guard holding, is at least 2 x the frozen minimum (E1 0.5, depth 0.5, P1 0.03, cost per engaged 5% of the comparator).

### against best_fixed (fixed high_environment)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 4.635 | 0.500 | joint:current_goal_burn | +10.445 [10.295, 10.594] | joint:lookup_burn+low | +4.872 [4.759, 4.985] | **GO** |
| P1 | 0.004 | 0.030 | joint:current_goal_burn | +0.441 [0.428, 0.454] | independent:lookup_burn+low | +0.195 [0.187, 0.204] | **GO** |
| depth | 3.346 | 0.500 | joint:current_goal_burn | +8.078 [7.974, 8.183] | fixed low_network | +2.601 [2.522, 2.680] | **GO** |
| cost_per_engaged | 2.054 | 0.103 | independent:current_goal_burn | -1.630 [-1.651, -1.610] | independent:allowed_burn | -1.387 [-1.407, -1.367] | **GO** |

Rules better than best_fixed on every metric by at least its minimum: joint:current_goal_burn, joint:current_burn, joint:current_goal, joint:current, joint:tech, independent:current_burn, independent:current, independent:current_goal_burn

### against best_deployable (joint:lookup_burn+low)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 9.507 | 0.500 | joint:current_goal_burn | +5.573 [5.433, 5.712] | joint:lookup+low | -0.137 [-0.187, -0.088] | **GO** |
| P1 | 0.197 | 0.030 | joint:current_goal_burn | +0.248 [0.235, 0.261] | joint:lookup_sum+low | -0.012 [-0.017, -0.006] | **GO** |
| depth | 5.608 | 0.500 | joint:current_goal_burn | +5.816 [5.704, 5.927] | joint:lookup_sum+low | +0.196 [0.148, 0.244] | **GO** |
| cost_per_engaged | 0.945 | 0.047 | independent:current_goal_burn | -0.522 [-0.527, -0.517] | joint:lookup_sum+low | +0.065 [0.058, 0.072] | **GO** |

Rules better than best_deployable on every metric by at least its minimum: joint:current_goal_burn, joint:current_burn, joint:current_goal, joint:current, joint:tech, independent:current_burn, independent:current, independent:current_goal_burn

### against IPPO_CF_strict C10

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 10.715 | 0.500 | joint:current_goal_burn | +4.365 [4.156, 4.575] | - | - | **GO** |
| P1 | 0.345 | 0.030 | joint:current_goal_burn | +0.099 [0.082, 0.116] | - | - | **GO** |
| depth | 8.076 | 0.500 | joint:current_goal_burn | +3.348 [2.918, 3.778] | - | - | **GO** |
| cost_per_engaged | 0.810 | 0.040 | independent:current_goal_burn | -0.387 [-0.427, -0.346] | - | - | **GO** |

Rules better than IPPO_CF_strict C10 on every metric by at least its minimum: joint:current_goal_burn, joint:current_burn, joint:current_goal, joint:current

### against MAPPO_CF_silent C10

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 11.051 | 0.500 | joint:current_goal_burn | +4.029 [3.845, 4.212] | - | - | **GO** |
| P1 | 0.376 | 0.030 | joint:current_goal_burn | +0.069 [0.056, 0.083] | - | - | **GO** |
| depth | 8.840 | 0.500 | joint:current_goal_burn | +2.584 [2.452, 2.716] | - | - | **GO** |
| cost_per_engaged | 0.714 | 0.036 | independent:current_goal_burn | -0.291 [-0.330, -0.252] | - | - | **GO** |

Rules better than MAPPO_CF_silent C10 on every metric by at least its minimum: joint:current_goal_burn, joint:current_burn, joint:current_goal, joint:current

### against strict_IPPO C00

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 10.541 | 0.500 | joint:current_goal_burn | +4.539 [4.323, 4.755] | - | - | **GO** |
| P1 | 0.313 | 0.030 | joint:current_goal_burn | +0.131 [0.109, 0.154] | - | - | **GO** |
| depth | 6.949 | 0.500 | joint:current_goal_burn | +4.475 [3.982, 4.967] | - | - | **GO** |
| cost_per_engaged | 0.713 | 0.036 | independent:current_goal_burn | -0.289 [-0.348, -0.231] | - | - | **GO** |

Rules better than strict_IPPO C00 on every metric by at least its minimum: joint:current_goal_burn, joint:current_burn, joint:current_goal, joint:current

## Value of information and of coordination (paired contrasts, mean of fold means)

| Contrast | E1 | P1 | depth | cost_per_engaged |
|---|---|---|---|---|
| independent:lookup - independent:allowed | +1.366 [1.319, 1.414] | +0.165 [0.155, 0.174] | +0.807 [0.778, 0.835] | +0.000 [-0.004, 0.005] |
| independent:tech - independent:lookup | +2.432 [2.283, 2.580] | +0.041 [0.033, 0.050] | +3.591 [3.490, 3.692] | -0.227 [-0.235, -0.219] |
| independent:lookup_burn - independent:lookup | +0.053 [-0.005, 0.112] | -0.002 [-0.007, 0.004] | -0.098 [-0.127, -0.069] | -0.108 [-0.117, -0.100] |
| independent:allowed_sum - independent:allowed | -0.758 [-0.790, -0.726] | -0.002 [-0.003, -0.002] | -0.115 [-0.148, -0.081] | +0.023 [0.019, 0.027] |
| independent:lookup_sum - independent:lookup | -0.202 [-0.222, -0.182] | -0.002 [-0.003, -0.000] | +0.055 [0.031, 0.080] | +0.005 [0.003, 0.007] |
| independent:allowed+low - independent:allowed | +0.318 [0.264, 0.372] | +0.000 [-0.000, 0.001] | +0.253 [0.231, 0.275] | +0.293 [0.286, 0.301] |
| independent:lookup+low - independent:lookup | +0.352 [0.292, 0.413] | -0.001 [-0.004, 0.001] | +0.276 [0.249, 0.303] | +0.264 [0.257, 0.271] |
| independent:lookup_sum+low - independent:lookup_sum | +0.332 [0.273, 0.390] | -0.001 [-0.004, 0.001] | +0.252 [0.226, 0.278] | +0.273 [0.266, 0.280] |
| independent:zone - independent:allowed | +0.048 [0.019, 0.076] | +0.000 [-0.001, 0.001] | -0.012 [-0.029, 0.005] | +0.022 [0.018, 0.026] |
| independent:tech - independent:allowed | +3.798 [3.648, 3.949] | +0.206 [0.196, 0.217] | +4.398 [4.291, 4.505] | -0.226 [-0.234, -0.218] |
| independent:current - independent:allowed | +4.820 [4.656, 4.984] | +0.252 [0.238, 0.266] | +4.917 [4.805, 5.029] | -0.254 [-0.262, -0.246] |
| independent:allowed_burn - independent:allowed | -0.171 [-0.207, -0.134] | -0.001 [-0.002, 0.001] | -0.149 [-0.174, -0.125] | -0.135 [-0.143, -0.126] |
| independent:current_burn - independent:current | +0.354 [0.278, 0.429] | -0.003 [-0.008, 0.001] | -0.151 [-0.189, -0.113] | -0.117 [-0.125, -0.110] |
| independent:current_goal - independent:current | -1.476 [-1.564, -1.387] | -0.030 [-0.036, -0.024] | -0.807 [-0.873, -0.741] | +0.030 [0.025, 0.034] |
| independent:current_goal_burn - independent:current_goal | +1.072 [0.972, 1.173] | +0.015 [0.009, 0.020] | +0.278 [0.220, 0.335] | -0.154 [-0.162, -0.145] |
| joint:lookup - joint:allowed | +1.459 [1.417, 1.501] | +0.161 [0.151, 0.170] | +0.748 [0.720, 0.776] | -0.047 [-0.050, -0.043] |
| joint:tech - joint:lookup | +3.745 [3.633, 3.857] | +0.130 [0.122, 0.139] | +4.509 [4.418, 4.600] | -0.218 [-0.224, -0.213] |
| joint:lookup_burn - joint:lookup | -0.068 [-0.127, -0.008] | -0.000 [-0.005, 0.005] | -0.200 [-0.232, -0.167] | -0.071 [-0.079, -0.064] |
| joint:allowed_sum - joint:allowed | -0.140 [-0.177, -0.102] | -0.001 [-0.002, -0.000] | +0.222 [0.179, 0.265] | +0.004 [0.000, 0.008] |
| joint:lookup_sum - joint:lookup | -0.055 [-0.076, -0.035] | +0.002 [-0.001, 0.005] | +0.188 [0.162, 0.213] | -0.002 [-0.004, -0.001] |
| joint:allowed+low - joint:allowed | +0.327 [0.269, 0.384] | +0.000 [-0.001, 0.001] | +0.272 [0.246, 0.297] | +0.251 [0.243, 0.258] |
| joint:lookup+low - joint:lookup | +0.351 [0.285, 0.416] | -0.002 [-0.004, 0.001] | +0.281 [0.251, 0.311] | +0.241 [0.235, 0.248] |
| joint:lookup_sum+low - joint:lookup_sum | +0.342 [0.275, 0.409] | -0.002 [-0.004, -0.000] | +0.273 [0.241, 0.304] | +0.242 [0.235, 0.249] |
| joint:zone - joint:allowed | +0.286 [0.254, 0.318] | +0.001 [-0.000, 0.002] | +0.155 [0.136, 0.175] | +0.003 [-0.000, 0.007] |
| joint:tech - joint:allowed | +5.204 [5.091, 5.318] | +0.291 [0.278, 0.303] | +5.257 [5.164, 5.350] | -0.265 [-0.270, -0.260] |
| joint:current - joint:allowed | +6.929 [6.797, 7.062] | +0.389 [0.374, 0.404] | +6.153 [6.057, 6.249] | -0.309 [-0.315, -0.303] |
| joint:allowed_burn - joint:allowed | -0.127 [-0.164, -0.089] | +0.000 [-0.001, 0.001] | -0.235 [-0.263, -0.207] | -0.089 [-0.097, -0.080] |
| joint:current_burn - joint:current | +0.430 [0.398, 0.463] | +0.015 [0.013, 0.017] | +0.149 [0.127, 0.171] | -0.057 [-0.062, -0.053] |
| joint:current_goal - joint:current | +0.291 [0.229, 0.353] | +0.031 [0.026, 0.036] | +0.625 [0.572, 0.677] | -0.011 [-0.013, -0.009] |
| joint:current_goal_burn - joint:current_goal | +0.300 [0.270, 0.329] | +0.000 [-0.001, 0.002] | +0.052 [0.033, 0.070] | -0.056 [-0.061, -0.052] |
| joint:allowed - independent:allowed | +0.633 [0.590, 0.675] | +0.001 [-0.001, 0.003] | +0.720 [0.697, 0.744] | +0.016 [0.010, 0.021] |
| joint:allowed_burn - independent:allowed_burn | +0.676 [0.641, 0.711] | +0.002 [-0.000, 0.004] | +0.635 [0.600, 0.669] | +0.062 [0.060, 0.063] |
| joint:allowed_sum - independent:allowed_sum | +1.251 [1.168, 1.333] | +0.002 [0.001, 0.004] | +1.057 [0.993, 1.122] | -0.003 [-0.013, 0.007] |
| joint:lookup - independent:lookup | +0.725 [0.676, 0.774] | -0.003 [-0.007, 0.001] | +0.662 [0.640, 0.684] | -0.031 [-0.035, -0.028] |
| joint:lookup_burn - independent:lookup_burn | +0.604 [0.563, 0.645] | -0.002 [-0.005, 0.002] | +0.560 [0.524, 0.597] | +0.005 [0.004, 0.007] |
| joint:lookup_sum - independent:lookup_sum | +0.871 [0.820, 0.923] | +0.000 [-0.005, 0.005] | +0.795 [0.761, 0.829] | -0.039 [-0.043, -0.035] |
| joint:zone - independent:zone | +0.871 [0.827, 0.915] | +0.002 [0.000, 0.003] | +0.888 [0.853, 0.923] | -0.003 [-0.009, 0.002] |
| joint:tech - independent:tech | +2.038 [1.939, 2.137] | +0.086 [0.079, 0.092] | +1.579 [1.503, 1.655] | -0.023 [-0.029, -0.018] |
| joint:current - independent:current | +2.742 [2.650, 2.833] | +0.138 [0.131, 0.146] | +1.956 [1.885, 2.027] | -0.039 [-0.044, -0.035] |
| joint:current_burn - independent:current_burn | +2.819 [2.693, 2.944] | +0.157 [0.149, 0.165] | +2.256 [2.164, 2.347] | +0.021 [0.019, 0.022] |
| joint:current_goal - independent:current_goal | +4.508 [4.361, 4.656] | +0.199 [0.191, 0.207] | +3.388 [3.282, 3.493] | -0.080 [-0.088, -0.073] |
| joint:current_goal_burn - independent:current_goal_burn | +3.736 [3.586, 3.885] | +0.185 [0.175, 0.194] | +3.161 [3.047, 3.275] | +0.017 [0.015, 0.020] |

## Burn posterior (deployable, shared decoy logs): calibration under each rule

| Rule | Observations | Exposed share | Brier | Brier of the base rate | ECE |
|---|---|---|---|---|---|
| null | 245449 | 0.082 | 0.0625 | 0.0749 | 0.0033 |
| fixed low_network | 246600 | 0.219 | 0.0887 | 0.1709 | 0.0046 |
| fixed high_environment | 247976 | 0.116 | 0.0518 | 0.1026 | 0.0012 |
| fixed lure_credential | 245437 | 0.645 | 0.1048 | 0.2291 | 0.0022 |
| fixed lure_file | 248605 | 0.487 | 0.1180 | 0.2498 | 0.0051 |
| fixed high_persona | 252395 | 0.145 | 0.0722 | 0.1237 | 0.0037 |
| present low_network | 246613 | 0.209 | 0.1012 | 0.1651 | 0.0042 |
| present high_environment | 252490 | 0.145 | 0.0541 | 0.1238 | 0.0041 |
| present lure_credential | 245542 | 0.623 | 0.1093 | 0.2348 | 0.0035 |
| present lure_file | 249114 | 0.467 | 0.1211 | 0.2489 | 0.0050 |
| present high_persona | 272613 | 0.171 | 0.0735 | 0.1417 | 0.0028 |
| independent:allowed | 249495 | 0.217 | 0.0441 | 0.1701 | 0.0032 |
| independent:allowed_burn | 249399 | 0.224 | 0.0697 | 0.1736 | 0.0069 |
| independent:allowed_sum | 248608 | 0.277 | 0.0499 | 0.2004 | 0.0021 |
| independent:lookup | 268832 | 0.173 | 0.0478 | 0.1434 | 0.0038 |
| independent:lookup_burn | 270379 | 0.181 | 0.0668 | 0.1480 | 0.0052 |
| independent:lookup_sum | 268038 | 0.190 | 0.0489 | 0.1542 | 0.0040 |
| independent:zone | 249589 | 0.247 | 0.0462 | 0.1861 | 0.0025 |
| independent:tech | 283513 | 0.260 | 0.0414 | 0.1926 | 0.0014 |
| independent:current | 285422 | 0.265 | 0.0411 | 0.1947 | 0.0013 |
| independent:current_burn | 287053 | 0.280 | 0.1497 | 0.2015 | 0.1562 |
| independent:current_goal | 279762 | 0.334 | 0.0408 | 0.2223 | 0.0017 |
| independent:current_goal_burn | 284862 | 0.336 | 0.1540 | 0.2231 | 0.1704 |
| joint:allowed | 249952 | 0.154 | 0.0413 | 0.1303 | 0.0031 |
| joint:allowed_burn | 249951 | 0.153 | 0.0597 | 0.1295 | 0.0065 |
| joint:allowed_sum | 249591 | 0.161 | 0.0436 | 0.1350 | 0.0039 |
| joint:lookup | 268826 | 0.137 | 0.0427 | 0.1181 | 0.0026 |
| joint:lookup_burn | 270217 | 0.136 | 0.0585 | 0.1177 | 0.0029 |
| joint:lookup_sum | 268042 | 0.139 | 0.0433 | 0.1198 | 0.0022 |
| joint:zone | 250718 | 0.165 | 0.0434 | 0.1377 | 0.0024 |
| joint:tech | 295123 | 0.138 | 0.0362 | 0.1190 | 0.0019 |
| joint:current | 299554 | 0.139 | 0.0359 | 0.1197 | 0.0015 |
| joint:current_burn | 302423 | 0.138 | 0.1209 | 0.1187 | 0.1034 |
| joint:current_goal | 306899 | 0.146 | 0.0363 | 0.1249 | 0.0035 |
| joint:current_goal_burn | 306857 | 0.146 | 0.1269 | 0.1249 | 0.1060 |
| independent:allowed+low | 249509 | 0.237 | 0.0442 | 0.1807 | 0.0034 |
| independent:allowed_burn+low | 249598 | 0.246 | 0.0544 | 0.1857 | 0.0052 |
| independent:allowed_sum+low | 248688 | 0.294 | 0.0493 | 0.2077 | 0.0022 |
| independent:lookup+low | 268609 | 0.192 | 0.0449 | 0.1550 | 0.0027 |
| independent:lookup_burn+low | 271828 | 0.201 | 0.0540 | 0.1604 | 0.0034 |
| independent:lookup_sum+low | 267814 | 0.208 | 0.0456 | 0.1648 | 0.0029 |
| joint:allowed+low | 250005 | 0.177 | 0.0428 | 0.1457 | 0.0026 |
| joint:allowed_burn+low | 250191 | 0.178 | 0.0520 | 0.1466 | 0.0039 |
| joint:allowed_sum+low | 249636 | 0.182 | 0.0446 | 0.1491 | 0.0022 |
| joint:lookup+low | 268582 | 0.158 | 0.0427 | 0.1330 | 0.0020 |
| joint:lookup_burn+low | 271584 | 0.158 | 0.0519 | 0.1331 | 0.0028 |
| joint:lookup_sum+low | 267792 | 0.160 | 0.0431 | 0.1347 | 0.0015 |

## Goal commands of eligible attacks (in the target zone, as recorded)

| Rule | engaged | missed_unexposed | missed_exposed | redirected_away |
|---|---|---|---|---|
| null | 593 | 12297 | 2102 | 0 |
| fixed low_network | 1445 | 9892 | 4501 | 0 |
| fixed high_environment | 2350 | 11173 | 3176 | 0 |
| fixed lure_credential | 465 | 2500 | 11889 | 0 |
| fixed lure_file | 2579 | 1897 | 12438 | 0 |
| fixed high_persona | 4774 | 10071 | 4106 | 0 |
| present low_network | 1458 | 10031 | 4362 | 0 |
| present high_environment | 5297 | 10048 | 4098 | 0 |
| present lure_credential | 527 | 2648 | 11740 | 0 |
| present lure_file | 2907 | 1970 | 12364 | 0 |
| present high_persona | 16792 | 6233 | 5381 | 0 |
| independent:allowed | 2673 | 8704 | 5356 | 57 |
| independent:allowed_burn | 2538 | 8699 | 5372 | 51 |
| independent:allowed_sum | 2264 | 7689 | 6407 | 20 |
| independent:lookup | 16113 | 6894 | 4792 | 178 |
| independent:lookup_burn | 15876 | 6802 | 4909 | 150 |
| independent:lookup_sum | 15517 | 6544 | 5164 | 136 |
| independent:zone | 2721 | 8383 | 5676 | 68 |
| independent:tech | 18390 | 3583 | 7506 | 2073 |
| independent:current | 19095 | 2867 | 7568 | 2426 |
| independent:current_burn | 19482 | 2498 | 7985 | 1667 |
| independent:current_goal | 16549 | 2480 | 8385 | 1264 |
| independent:current_goal_burn | 18153 | 2102 | 8554 | 788 |
| joint:allowed | 2828 | 10020 | 4024 | 279 |
| joint:allowed_burn | 2769 | 10095 | 3947 | 261 |
| joint:allowed_sum | 2734 | 9922 | 4139 | 164 |
| joint:lookup | 15625 | 7781 | 3951 | 777 |
| joint:lookup_burn | 15602 | 7798 | 3936 | 682 |
| joint:lookup_sum | 15114 | 7701 | 4005 | 866 |
| joint:zone | 3258 | 9801 | 4234 | 248 |
| joint:tech | 21894 | 5142 | 4714 | 8016 |
| joint:current | 23870 | 3547 | 4897 | 9138 |
| joint:current_burn | 24852 | 3347 | 4881 | 9092 |
| joint:current_goal | 26003 | 2940 | 5059 | 9024 |
| joint:current_goal_burn | 25952 | 2928 | 5068 | 9072 |
| independent:allowed+low | 2642 | 8516 | 5538 | 52 |
| independent:allowed_burn+low | 2651 | 8381 | 5672 | 47 |
| independent:allowed_sum+low | 2278 | 7539 | 6551 | 19 |
| independent:lookup+low | 15949 | 6713 | 4989 | 166 |
| independent:lookup_burn+low | 16711 | 6313 | 5221 | 145 |
| independent:lookup_sum+low | 15345 | 6390 | 5338 | 123 |
| joint:allowed+low | 2811 | 9756 | 4284 | 275 |
| joint:allowed_burn+low | 2859 | 9732 | 4301 | 258 |
| joint:allowed_sum+low | 2721 | 9673 | 4383 | 164 |
| joint:lookup+low | 15419 | 7541 | 4214 | 769 |
| joint:lookup_burn+low | 16408 | 7321 | 4249 | 656 |
| joint:lookup_sum+low | 14887 | 7471 | 4267 | 852 |

## Run

- code identity: `42048d922d25ac40`
- jobs: 20, seconds per job (median): 35
- written 2026-12-26T10:15:59
