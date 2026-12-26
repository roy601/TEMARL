# EEMARL v3 Stage 1 headroom: casinolimit (goal: none)

**Development data only.** The select runs of folds CL1, CL4 on the exact bundles the frozen learner cells were scored on (seeds 10-19, 240 bundles each, uniform seed = seed + 5000). No evaluation run was read. Every run was already analysed in earlier studies.

Privileged rules see the simulator's present (the command about to execute, its zone, exposure, goal flags). They are references for what a better-informed team could reach; they are not policies and not proven upper bounds.

best_fixed on these data: **fixed low_network** (highest E1 of the five fixed responses). Best deployable rule: **fixed low_network** (highest E1 of every deployable rule; ties: P1, then cost).

## Levels (mean of the development-fold levels)

| Rule | Deployable | E1 | depth | cost_per_engaged | exposed | cost_per_bundle | useful_high_share | lure_engagements_per_bundle | dead_end_exposures_per_bundle |
|---|---|---|---|---|---|---|---|---|---|
| null | yes | 2.273 | 2.202 | 0.000 | 0.436 | 0.000 | - | 0.000 | 0.000 |
| fixed low_network | yes | 20.801 | 7.950 | 1.007 | 0.637 | 62.663 | - | 0.000 | 0.000 |
| fixed high_environment | yes | 3.945 | 3.452 | 13.231 | 0.537 | 156.656 | 0.327 | 0.000 | 0.000 |
| fixed lure_credential | yes | 2.149 | 2.040 | 9.720 | 0.981 | 62.663 | - | 6.448 | 2.561 |
| fixed lure_file | yes | 2.087 | 1.943 | 9.999 | 0.963 | 62.663 | - | 6.262 | 2.480 |
| fixed high_persona | yes | 4.256 | 3.448 | 12.266 | 0.533 | 156.656 | 0.327 | 0.000 | 0.000 |
| present low_network | yes | 20.103 | 7.938 | 0.337 | 0.630 | 20.255 | - | 0.000 | 0.000 |
| present high_environment | yes | 4.919 | 3.902 | 6.685 | 0.595 | 98.595 | 0.900 | 0.000 | 0.000 |
| present lure_credential | yes | 2.155 | 2.041 | 3.134 | 0.980 | 20.255 | - | 6.436 | 2.558 |
| present lure_file | yes | 2.090 | 1.946 | 3.230 | 0.961 | 20.255 | - | 6.221 | 2.462 |
| present high_persona | yes | 5.421 | 3.825 | 6.067 | 0.588 | 98.595 | 0.900 | 0.000 | 0.000 |
| independent:allowed | yes | 11.222 | 6.124 | 0.978 | 0.811 | 32.786 | 0.927 | 3.629 | 1.320 |
| independent:allowed_burn | yes | 11.562 | 6.180 | 0.223 | 0.769 | 7.729 | 0.941 | 3.002 | 1.152 |
| independent:allowed_sum | yes | 14.557 | 6.952 | 0.688 | 0.764 | 29.998 | 0.907 | 2.679 | 0.975 |
| independent:lookup | yes | 15.394 | 7.104 | 0.468 | 0.721 | 21.484 | 0.980 | 1.831 | 0.735 |
| independent:lookup_burn | yes | 15.093 | 7.000 | 0.136 | 0.691 | 6.174 | 0.991 | 1.516 | 0.617 |
| independent:lookup_sum | yes | 16.914 | 7.371 | 0.418 | 0.694 | 21.145 | 0.974 | 1.316 | 0.533 |
| independent:zone | no | 11.445 | 6.195 | 0.962 | 0.807 | 32.862 | 1.000 | 3.524 | 1.299 |
| independent:tech | no | 12.121 | 6.561 | 0.915 | 0.847 | 33.031 | 0.951 | 4.471 | 1.683 |
| independent:current | no | 12.159 | 6.572 | 0.918 | 0.853 | 33.185 | 1.000 | 4.637 | 1.726 |
| independent:current_burn | no | 13.603 | 6.962 | 0.159 | 0.834 | 6.461 | 1.000 | 4.231 | 1.640 |
| independent:current_goal | no | 15.869 | 7.546 | 0.639 | 0.792 | 30.337 | 1.000 | 3.577 | 1.292 |
| independent:current_goal_burn | no | 15.965 | 7.585 | 0.139 | 0.798 | 6.655 | 1.000 | 3.591 | 1.350 |
| joint:allowed | yes | 16.271 | 7.525 | 1.163 | 0.660 | 56.592 | 0.422 | 7.085 | 0.152 |
| joint:allowed_burn | yes | 16.022 | 7.458 | 0.368 | 0.642 | 17.659 | 0.542 | 6.253 | 0.150 |
| joint:allowed_sum | yes | 18.545 | 7.931 | 0.939 | 0.642 | 52.159 | 0.375 | 5.688 | 0.073 |
| joint:lookup | yes | 18.608 | 7.830 | 0.683 | 0.641 | 37.673 | 0.194 | 3.193 | 0.061 |
| joint:lookup_burn | yes | 17.839 | 7.682 | 0.204 | 0.625 | 10.887 | 0.286 | 2.734 | 0.057 |
| joint:lookup_sum | yes | 19.315 | 7.902 | 0.622 | 0.632 | 35.683 | 0.176 | 2.335 | 0.020 |
| joint:zone | no | 16.824 | 7.555 | 1.123 | 0.667 | 56.581 | 0.398 | 7.678 | 0.158 |
| joint:tech | no | 21.325 | 8.864 | 0.896 | 0.651 | 57.280 | 0.416 | 11.007 | 0.314 |
| joint:current | no | 22.796 | 9.039 | 0.837 | 0.661 | 57.211 | 0.399 | 13.011 | 0.356 |
| joint:current_burn | no | 24.041 | 9.231 | 0.248 | 0.651 | 17.884 | 0.535 | 12.887 | 0.343 |
| joint:current_goal | no | 24.809 | 9.347 | 0.709 | 0.632 | 52.757 | 0.356 | 10.888 | 0.169 |
| joint:current_goal_burn | no | 25.707 | 9.517 | 0.221 | 0.626 | 17.071 | 0.498 | 11.669 | 0.157 |
| independent:allowed+low | yes | 11.938 | 6.232 | 2.112 | 0.813 | 75.341 | 0.927 | 3.560 | 1.299 |
| independent:allowed_burn+low | yes | 13.184 | 6.517 | 1.670 | 0.791 | 65.865 | 0.942 | 3.063 | 1.170 |
| independent:allowed_sum+low | yes | 15.384 | 7.055 | 1.574 | 0.766 | 72.546 | 0.907 | 2.610 | 0.951 |
| independent:lookup+low | yes | 16.242 | 7.199 | 1.324 | 0.724 | 64.008 | 0.980 | 1.779 | 0.712 |
| independent:lookup_burn+low | yes | 16.951 | 7.303 | 1.250 | 0.711 | 63.025 | - | 1.529 | 0.617 |
| independent:lookup_sum+low | yes | 17.819 | 7.464 | 1.197 | 0.697 | 63.669 | 0.974 | 1.264 | 0.510 |
| joint:allowed+low | yes | 17.190 | 7.629 | 1.831 | 0.667 | 94.183 | 0.422 | 6.759 | 0.150 |
| joint:allowed_burn+low | yes | 17.943 | 7.752 | 1.339 | 0.661 | 71.921 | 0.549 | 6.120 | 0.147 |
| joint:allowed_sum+low | yes | 19.504 | 8.015 | 1.543 | 0.650 | 90.159 | 0.375 | 5.387 | 0.072 |
| joint:lookup+low | yes | 19.608 | 7.893 | 1.316 | 0.650 | 76.818 | 0.194 | 2.996 | 0.059 |
| joint:lookup_burn+low | yes | 19.861 | 7.917 | 1.105 | 0.648 | 65.497 | 0.286 | 2.594 | 0.054 |
| joint:lookup_sum+low | yes | 20.337 | 7.964 | 1.240 | 0.642 | 75.235 | 0.176 | 2.152 | 0.018 |
| learner IPPO_CF_strict C10 | yes | 19.231 | 7.724 | 0.304 | 0.627 | 17.761 | - | 0.168 | 0.068 |
| learner MAPPO_CF_silent C10 | yes | 20.068 | 7.894 | 0.394 | 0.626 | 23.719 | - | 0.001 | 0.000 |
| learner strict_IPPO C00 | yes | 20.207 | 7.903 | 0.784 | 0.636 | 47.415 | - | 0.082 | 0.032 |

## Headroom against each comparator (paired by seed on identical bundles)

Gate (provisional, PLAN.md Stage 1): GO if the best rule's gain, with the frozen guard holding, is at least 2 x the frozen minimum (E1 0.5, depth 0.5, P1 0.03, cost per engaged 5% of the comparator).

### against best_fixed (fixed low_network)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 20.801 | 0.500 | joint:current_goal_burn | +4.906 [4.690, 5.123] | joint:lookup_sum+low | -0.465 [-0.563, -0.366] | **GO** |
| depth | 7.950 | 0.500 | joint:current_goal_burn | +1.567 [1.519, 1.615] | joint:allowed_sum+low | +0.064 [0.026, 0.102] | **GO** |
| cost_per_engaged | 1.007 | 0.050 | joint:current_goal_burn | -0.786 [-0.796, -0.775] | present low_network | -0.670 [-0.678, -0.663] | **GO** |

Rules better than best_fixed on every metric by at least its minimum: joint:current_goal_burn, joint:current_goal, joint:current_burn, joint:current, joint:tech

### against best_deployable (fixed low_network)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 20.801 | 0.500 | joint:current_goal_burn | +4.906 [4.690, 5.123] | joint:lookup_sum+low | -0.465 [-0.563, -0.366] | **GO** |
| depth | 7.950 | 0.500 | joint:current_goal_burn | +1.567 [1.519, 1.615] | joint:allowed_sum+low | +0.064 [0.026, 0.102] | **GO** |
| cost_per_engaged | 1.007 | 0.050 | joint:current_goal_burn | -0.786 [-0.796, -0.775] | present low_network | -0.670 [-0.678, -0.663] | **GO** |

Rules better than best_deployable on every metric by at least its minimum: joint:current_goal_burn, joint:current_goal, joint:current_burn, joint:current, joint:tech

### against IPPO_CF_strict C10

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 19.231 | 0.500 | joint:current_goal_burn | +6.476 [6.097, 6.856] | fixed low_network | +1.570 [1.298, 1.843] | **GO** |
| depth | 7.724 | 0.500 | joint:current_goal_burn | +1.793 [1.706, 1.880] | joint:allowed_sum+low | +0.290 [0.215, 0.366] | **GO** |
| cost_per_engaged | 0.304 | 0.015 | joint:current_goal_burn | -0.083 [-0.148, -0.018] | present low_network | +0.033 [-0.034, 0.099] | **GO** |

Rules better than IPPO_CF_strict C10 on every metric by at least its minimum: joint:current_goal_burn, joint:current_burn

### against MAPPO_CF_silent C10

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 20.068 | 0.500 | joint:current_goal_burn | +5.640 [5.405, 5.874] | fixed low_network | +0.733 [0.532, 0.934] | **GO** |
| depth | 7.894 | 0.500 | joint:current_goal_burn | +1.623 [1.573, 1.672] | joint:allowed_sum+low | +0.120 [0.068, 0.173] | **GO** |
| cost_per_engaged | 0.394 | 0.020 | joint:current_goal_burn | -0.172 [-0.224, -0.121] | present low_network | -0.057 [-0.107, -0.007] | **GO** |

Rules better than MAPPO_CF_silent C10 on every metric by at least its minimum: joint:current_goal_burn, joint:current_burn

### against strict_IPPO C00

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 20.207 | 0.500 | joint:current_goal_burn | +5.500 [5.207, 5.793] | fixed low_network | +0.594 [0.368, 0.820] | **GO** |
| depth | 7.903 | 0.500 | joint:current_goal_burn | +1.614 [1.551, 1.677] | joint:allowed_sum+low | +0.112 [0.055, 0.169] | **GO** |
| cost_per_engaged | 0.784 | 0.039 | joint:current_goal_burn | -0.563 [-0.711, -0.415] | present low_network | -0.448 [-0.595, -0.300] | **GO** |

Rules better than strict_IPPO C00 on every metric by at least its minimum: joint:current_goal_burn, joint:current_goal, joint:current_burn

## Value of information and of coordination (paired contrasts, mean of fold means)

| Contrast | E1 | depth | cost_per_engaged |
|---|---|---|---|
| independent:lookup - independent:allowed | +4.172 [3.993, 4.351] | +0.981 [0.928, 1.033] | -0.511 [-0.521, -0.500] |
| independent:tech - independent:lookup | -3.273 [-3.522, -3.024] | -0.544 [-0.619, -0.469] | +0.448 [0.434, 0.461] |
| independent:lookup_burn - independent:lookup | -0.301 [-0.404, -0.197] | -0.105 [-0.131, -0.079] | -0.332 [-0.338, -0.325] |
| independent:allowed_sum - independent:allowed | +3.335 [3.210, 3.461] | +0.829 [0.796, 0.861] | -0.290 [-0.299, -0.281] |
| independent:lookup_sum - independent:lookup | +1.520 [1.442, 1.597] | +0.267 [0.244, 0.289] | -0.049 [-0.052, -0.047] |
| independent:allowed+low - independent:allowed | +0.716 [0.661, 0.771] | +0.108 [0.092, 0.124] | +1.134 [1.115, 1.153] |
| independent:lookup+low - independent:lookup | +0.848 [0.759, 0.936] | +0.094 [0.073, 0.116] | +0.856 [0.844, 0.869] |
| independent:lookup_sum+low - independent:lookup_sum | +0.905 [0.807, 1.002] | +0.093 [0.069, 0.117] | +0.779 [0.770, 0.788] |
| independent:zone - independent:allowed | +0.224 [0.156, 0.291] | +0.071 [0.044, 0.098] | -0.016 [-0.022, -0.011] |
| independent:tech - independent:allowed | +0.900 [0.760, 1.039] | +0.437 [0.391, 0.483] | -0.063 [-0.076, -0.051] |
| independent:current - independent:allowed | +0.937 [0.808, 1.066] | +0.448 [0.409, 0.488] | -0.060 [-0.071, -0.049] |
| independent:allowed_burn - independent:allowed | +0.340 [0.213, 0.467] | +0.056 [0.025, 0.088] | -0.755 [-0.768, -0.743] |
| independent:current_burn - independent:current | +1.444 [1.325, 1.563] | +0.390 [0.352, 0.427] | -0.760 [-0.770, -0.749] |
| independent:current_goal - independent:current | +3.711 [3.543, 3.878] | +0.974 [0.924, 1.024] | -0.279 [-0.289, -0.268] |
| independent:current_goal_burn - independent:current_goal | +0.095 [-0.007, 0.197] | +0.039 [0.012, 0.066] | -0.500 [-0.507, -0.493] |
| joint:lookup - joint:allowed | +2.337 [2.154, 2.520] | +0.305 [0.254, 0.356] | -0.480 [-0.491, -0.468] |
| joint:tech - joint:lookup | +2.716 [2.441, 2.991] | +1.034 [0.972, 1.096] | +0.213 [0.202, 0.225] |
| joint:lookup_burn - joint:lookup | -0.769 [-0.858, -0.680] | -0.148 [-0.169, -0.127] | -0.479 [-0.489, -0.469] |
| joint:allowed_sum - joint:allowed | +2.274 [2.136, 2.412] | +0.406 [0.373, 0.439] | -0.223 [-0.231, -0.215] |
| joint:lookup_sum - joint:lookup | +0.707 [0.603, 0.810] | +0.072 [0.048, 0.096] | -0.061 [-0.066, -0.057] |
| joint:allowed+low - joint:allowed | +0.918 [0.799, 1.038] | +0.104 [0.077, 0.131] | +0.668 [0.652, 0.685] |
| joint:lookup+low - joint:lookup | +1.000 [0.865, 1.135] | +0.063 [0.038, 0.088] | +0.633 [0.620, 0.645] |
| joint:lookup_sum+low - joint:lookup_sum | +1.022 [0.874, 1.169] | +0.062 [0.035, 0.090] | +0.618 [0.608, 0.628] |
| joint:zone - joint:allowed | +0.553 [0.477, 0.630] | +0.030 [0.008, 0.052] | -0.039 [-0.044, -0.034] |
| joint:tech - joint:allowed | +5.053 [4.756, 5.351] | +1.339 [1.266, 1.412] | -0.266 [-0.283, -0.250] |
| joint:current - joint:allowed | +6.525 [6.251, 6.799] | +1.514 [1.449, 1.578] | -0.325 [-0.341, -0.310] |
| joint:allowed_burn - joint:allowed | -0.250 [-0.351, -0.148] | -0.068 [-0.089, -0.046] | -0.795 [-0.811, -0.779] |
| joint:current_burn - joint:current | +1.245 [1.114, 1.376] | +0.192 [0.165, 0.219] | -0.589 [-0.598, -0.581] |
| joint:current_goal - joint:current | +2.013 [1.722, 2.305] | +0.308 [0.268, 0.348] | -0.128 [-0.137, -0.119] |
| joint:current_goal_burn - joint:current_goal | +0.898 [0.743, 1.053] | +0.170 [0.145, 0.196] | -0.488 [-0.498, -0.478] |
| joint:allowed - independent:allowed | +5.049 [4.894, 5.205] | +1.401 [1.352, 1.451] | +0.184 [0.173, 0.195] |
| joint:allowed_burn - independent:allowed_burn | +4.460 [4.285, 4.634] | +1.277 [1.215, 1.340] | +0.145 [0.141, 0.148] |
| joint:allowed_sum - independent:allowed_sum | +3.988 [3.841, 4.135] | +0.978 [0.942, 1.014] | +0.251 [0.244, 0.259] |
| joint:lookup - independent:lookup | +3.214 [3.059, 3.370] | +0.726 [0.694, 0.757] | +0.215 [0.210, 0.221] |
| joint:lookup_burn - independent:lookup_burn | +2.746 [2.596, 2.896] | +0.682 [0.655, 0.710] | +0.068 [0.066, 0.071] |
| joint:lookup_sum - independent:lookup_sum | +2.401 [2.281, 2.521] | +0.531 [0.507, 0.555] | +0.203 [0.199, 0.207] |
| joint:zone - independent:zone | +5.379 [5.225, 5.532] | +1.360 [1.311, 1.410] | +0.161 [0.150, 0.173] |
| joint:tech - independent:tech | +9.203 [8.975, 9.431] | +2.304 [2.242, 2.365] | -0.019 [-0.030, -0.008] |
| joint:current - independent:current | +10.637 [10.441, 10.834] | +2.467 [2.403, 2.530] | -0.081 [-0.090, -0.072] |
| joint:current_burn - independent:current_burn | +10.439 [10.243, 10.634] | +2.269 [2.209, 2.329] | +0.089 [0.088, 0.091] |
| joint:current_goal - independent:current_goal | +8.940 [8.657, 9.222] | +1.801 [1.748, 1.854] | +0.070 [0.061, 0.079] |
| joint:current_goal_burn - independent:current_goal_burn | +9.743 [9.470, 10.015] | +1.932 [1.872, 1.993] | +0.082 [0.081, 0.084] |

## Burn posterior (deployable, shared decoy logs): calibration under each rule

| Rule | Observations | Exposed share | Brier | Brier of the base rate | ECE |
|---|---|---|---|---|---|
| null | 1140840 | 0.440 | 0.1277 | 0.2464 | 0.0026 |
| fixed low_network | 1140840 | 0.631 | 0.0221 | 0.2327 | 0.0003 |
| fixed high_environment | 1140840 | 0.546 | 0.0855 | 0.2479 | 0.0019 |
| fixed lure_credential | 1140840 | 0.949 | 0.0199 | 0.0482 | 0.0004 |
| fixed lure_file | 1140840 | 0.943 | 0.0221 | 0.0540 | 0.0003 |
| fixed high_persona | 1140840 | 0.537 | 0.0800 | 0.2486 | 0.0024 |
| present low_network | 1140840 | 0.622 | 0.0242 | 0.2352 | 0.0004 |
| present high_environment | 1140840 | 0.605 | 0.0731 | 0.2389 | 0.0018 |
| present lure_credential | 1140840 | 0.948 | 0.0203 | 0.0491 | 0.0005 |
| present lure_file | 1140840 | 0.940 | 0.0230 | 0.0565 | 0.0004 |
| present high_persona | 1140840 | 0.593 | 0.0676 | 0.2413 | 0.0018 |
| independent:allowed | 1140840 | 0.773 | 0.0191 | 0.1753 | 0.0005 |
| independent:allowed_burn | 1140840 | 0.742 | 0.0401 | 0.1915 | 0.0013 |
| independent:allowed_sum | 1140840 | 0.731 | 0.0191 | 0.1968 | 0.0005 |
| independent:lookup | 1140840 | 0.712 | 0.0201 | 0.2052 | 0.0004 |
| independent:lookup_burn | 1140840 | 0.687 | 0.0409 | 0.2152 | 0.0013 |
| independent:lookup_sum | 1140840 | 0.687 | 0.0207 | 0.2152 | 0.0004 |
| independent:zone | 1140840 | 0.777 | 0.0179 | 0.1731 | 0.0004 |
| independent:tech | 1140840 | 0.813 | 0.0151 | 0.1522 | 0.0005 |
| independent:current | 1140840 | 0.822 | 0.0132 | 0.1465 | 0.0003 |
| independent:current_burn | 1140840 | 0.808 | 0.0822 | 0.1549 | 0.1126 |
| independent:current_goal | 1140840 | 0.768 | 0.0143 | 0.1782 | 0.0002 |
| independent:current_goal_burn | 1140840 | 0.773 | 0.0917 | 0.1753 | 0.1207 |
| joint:allowed | 1140840 | 0.655 | 0.0237 | 0.2259 | 0.0022 |
| joint:allowed_burn | 1140840 | 0.639 | 0.0417 | 0.2306 | 0.0040 |
| joint:allowed_sum | 1140840 | 0.637 | 0.0225 | 0.2312 | 0.0010 |
| joint:lookup | 1140840 | 0.638 | 0.0230 | 0.2309 | 0.0010 |
| joint:lookup_burn | 1140840 | 0.626 | 0.0409 | 0.2342 | 0.0025 |
| joint:lookup_sum | 1140840 | 0.629 | 0.0229 | 0.2333 | 0.0006 |
| joint:zone | 1140840 | 0.663 | 0.0227 | 0.2234 | 0.0020 |
| joint:tech | 1140840 | 0.654 | 0.0195 | 0.2264 | 0.0036 |
| joint:current | 1140840 | 0.663 | 0.0177 | 0.2236 | 0.0034 |
| joint:current_burn | 1140840 | 0.654 | 0.1462 | 0.2262 | 0.1624 |
| joint:current_goal | 1140840 | 0.635 | 0.0175 | 0.2317 | 0.0015 |
| joint:current_goal_burn | 1140840 | 0.630 | 0.1457 | 0.2331 | 0.1598 |
| independent:allowed+low | 1140840 | 0.777 | 0.0180 | 0.1735 | 0.0004 |
| independent:allowed_burn+low | 1140840 | 0.761 | 0.0181 | 0.1818 | 0.0004 |
| independent:allowed_sum+low | 1140840 | 0.735 | 0.0181 | 0.1950 | 0.0002 |
| independent:lookup+low | 1140840 | 0.717 | 0.0191 | 0.2031 | 0.0004 |
| independent:lookup_burn+low | 1140840 | 0.705 | 0.0194 | 0.2079 | 0.0004 |
| independent:lookup_sum+low | 1140840 | 0.692 | 0.0196 | 0.2130 | 0.0003 |
| joint:allowed+low | 1140840 | 0.665 | 0.0225 | 0.2228 | 0.0020 |
| joint:allowed_burn+low | 1140840 | 0.659 | 0.0222 | 0.2247 | 0.0020 |
| joint:allowed_sum+low | 1140840 | 0.647 | 0.0214 | 0.2284 | 0.0008 |
| joint:lookup+low | 1140840 | 0.649 | 0.0217 | 0.2279 | 0.0009 |
| joint:lookup_burn+low | 1140840 | 0.646 | 0.0216 | 0.2285 | 0.0009 |
| joint:lookup_sum+low | 1140840 | 0.640 | 0.0215 | 0.2304 | 0.0005 |

## Run

- code identity: `11de493228f80511`
- jobs: 20, seconds per job (median): 171
- written 2026-12-26T10:40:32
