# EEMARL v3 Stage 1 headroom: casinolimit (goal: privesc)

**Development data only.** The select runs of folds CL1, CL4 on the exact bundles the frozen learner cells were scored on (seeds 10-19, 240 bundles each, uniform seed = seed + 5000). No evaluation run was read. Every run was already analysed in earlier studies.

Privileged rules see the simulator's present (the command about to execute, its zone, exposure, goal flags). They are references for what a better-informed team could reach; they are not policies and not proven upper bounds.

best_fixed on these data: **fixed low_network** (highest E1 of the five fixed responses). Best deployable rule: **fixed low_network** (highest E1 of every deployable rule; ties: P1, then cost).

## Levels (mean of the development-fold levels)

| Rule | Deployable | E1 | P1 | depth | cost_per_engaged | exposed | cost_per_bundle | useful_high_share | lure_engagements_per_bundle | dead_end_exposures_per_bundle |
|---|---|---|---|---|---|---|---|---|---|---|
| null | yes | 1.833 | 0.007 | 1.835 | 0.000 | 0.352 | 0.000 | - | 0.000 | 0.000 |
| fixed low_network | yes | 18.683 | 0.011 | 7.438 | 0.734 | 0.557 | 41.047 | - | 0.000 | 0.000 |
| fixed high_environment | yes | 3.412 | 0.074 | 3.107 | 10.166 | 0.470 | 104.064 | 0.322 | 0.000 | 0.000 |
| fixed lure_credential | yes | 2.101 | 0.003 | 2.017 | 6.507 | 0.960 | 41.002 | - | 6.303 | 2.506 |
| fixed lure_file | yes | 1.982 | 0.006 | 1.860 | 6.901 | 0.915 | 41.005 | - | 5.947 | 2.350 |
| fixed high_persona | yes | 3.656 | 0.014 | 3.059 | 9.423 | 0.455 | 103.282 | 0.319 | 0.000 | 0.000 |
| present low_network | yes | 17.955 | 0.007 | 7.405 | 0.238 | 0.545 | 12.795 | - | 0.000 | 0.000 |
| present high_environment | yes | 4.439 | 0.085 | 3.629 | 4.929 | 0.543 | 65.648 | 0.889 | 0.000 | 0.000 |
| present lure_credential | yes | 2.103 | 0.002 | 2.015 | 2.025 | 0.958 | 12.768 | - | 6.282 | 2.500 |
| present lure_file | yes | 1.972 | 0.003 | 1.852 | 2.162 | 0.908 | 12.771 | - | 5.872 | 2.321 |
| present high_persona | yes | 4.772 | 0.009 | 3.448 | 4.460 | 0.512 | 63.711 | 0.889 | 0.000 | 0.000 |
| independent:allowed | yes | 10.791 | 0.005 | 5.949 | 0.618 | 0.755 | 19.922 | 0.919 | 3.227 | 1.212 |
| independent:allowed_burn | yes | 11.147 | 0.005 | 6.011 | 0.215 | 0.711 | 7.195 | 0.951 | 2.688 | 1.040 |
| independent:allowed_sum | yes | 13.850 | 0.007 | 6.700 | 0.423 | 0.697 | 17.546 | 0.882 | 2.269 | 0.858 |
| independent:lookup | yes | 14.380 | 0.006 | 6.769 | 0.321 | 0.643 | 13.810 | 0.988 | 1.553 | 0.624 |
| independent:lookup_burn | yes | 14.083 | 0.006 | 6.665 | 0.132 | 0.613 | 5.603 | 0.993 | 1.277 | 0.516 |
| independent:lookup_sum | yes | 15.751 | 0.006 | 7.014 | 0.287 | 0.611 | 13.501 | 0.984 | 1.039 | 0.422 |
| independent:zone | no | 11.043 | 0.008 | 6.022 | 0.608 | 0.755 | 20.031 | 1.000 | 3.158 | 1.196 |
| independent:tech | no | 11.896 | 0.014 | 6.457 | 0.585 | 0.819 | 20.716 | 0.944 | 4.213 | 1.616 |
| independent:current | no | 12.105 | 0.054 | 6.548 | 0.584 | 0.845 | 21.057 | 1.000 | 4.523 | 1.708 |
| independent:current_burn | no | 13.538 | 0.051 | 6.937 | 0.158 | 0.827 | 6.424 | 1.000 | 4.180 | 1.622 |
| independent:current_goal | no | 15.683 | 0.094 | 7.487 | 0.403 | 0.780 | 18.907 | 1.000 | 3.446 | 1.267 |
| independent:current_goal_burn | no | 15.857 | 0.087 | 7.545 | 0.139 | 0.786 | 6.606 | 1.000 | 3.507 | 1.320 |
| joint:allowed | yes | 14.831 | 0.059 | 7.091 | 0.768 | 0.591 | 34.091 | 0.429 | 5.852 | 0.145 |
| joint:allowed_burn | yes | 14.623 | 0.062 | 7.030 | 0.343 | 0.574 | 15.015 | 0.530 | 5.168 | 0.143 |
| joint:allowed_sum | yes | 16.818 | 0.042 | 7.424 | 0.595 | 0.566 | 29.976 | 0.362 | 4.379 | 0.068 |
| joint:lookup | yes | 16.725 | 0.034 | 7.318 | 0.458 | 0.562 | 22.826 | 0.235 | 2.647 | 0.057 |
| joint:lookup_burn | yes | 16.070 | 0.034 | 7.184 | 0.194 | 0.548 | 9.306 | 0.259 | 2.248 | 0.053 |
| joint:lookup_sum | yes | 17.341 | 0.018 | 7.380 | 0.410 | 0.550 | 21.193 | 0.222 | 1.849 | 0.017 |
| joint:zone | no | 15.271 | 0.039 | 7.085 | 0.739 | 0.593 | 33.819 | 0.416 | 6.193 | 0.145 |
| joint:tech | no | 19.970 | 0.139 | 8.455 | 0.608 | 0.608 | 36.203 | 0.436 | 9.888 | 0.293 |
| joint:current | no | 22.278 | 0.200 | 8.920 | 0.558 | 0.643 | 37.300 | 0.430 | 12.450 | 0.345 |
| joint:current_burn | no | 23.378 | 0.205 | 9.095 | 0.246 | 0.635 | 17.242 | 0.524 | 12.282 | 0.335 |
| joint:current_goal | no | 24.220 | 0.211 | 9.218 | 0.460 | 0.615 | 33.413 | 0.378 | 10.331 | 0.158 |
| joint:current_goal_burn | no | 25.021 | 0.215 | 9.376 | 0.219 | 0.611 | 16.435 | 0.486 | 11.071 | 0.151 |
| independent:allowed+low | yes | 11.502 | 0.008 | 6.065 | 1.405 | 0.759 | 48.288 | 0.919 | 3.176 | 1.197 |
| independent:allowed_burn+low | yes | 12.679 | 0.008 | 6.346 | 1.159 | 0.736 | 43.938 | 0.951 | 2.743 | 1.060 |
| independent:allowed_sum+low | yes | 14.666 | 0.011 | 6.811 | 1.046 | 0.701 | 45.906 | 0.882 | 2.221 | 0.841 |
| independent:lookup+low | yes | 15.246 | 0.010 | 6.878 | 0.928 | 0.649 | 42.160 | 0.988 | 1.513 | 0.605 |
| independent:lookup_burn+low | yes | 15.854 | 0.010 | 6.970 | 0.876 | 0.636 | 41.376 | - | 1.280 | 0.516 |
| independent:lookup_sum+low | yes | 16.674 | 0.010 | 7.122 | 0.840 | 0.619 | 41.850 | 0.984 | 1.001 | 0.406 |
| joint:allowed+low | yes | 15.772 | 0.061 | 7.218 | 1.258 | 0.601 | 59.440 | 0.429 | 5.643 | 0.143 |
| joint:allowed_burn+low | yes | 16.415 | 0.063 | 7.334 | 0.995 | 0.596 | 48.924 | 0.539 | 5.076 | 0.140 |
| joint:allowed_sum+low | yes | 17.782 | 0.044 | 7.531 | 1.047 | 0.577 | 55.775 | 0.362 | 4.174 | 0.066 |
| joint:lookup+low | yes | 17.737 | 0.038 | 7.410 | 0.929 | 0.575 | 49.235 | 0.235 | 2.493 | 0.055 |
| joint:lookup_burn+low | yes | 17.956 | 0.038 | 7.435 | 0.809 | 0.572 | 43.455 | 0.260 | 2.139 | 0.051 |
| joint:lookup_sum+low | yes | 18.375 | 0.022 | 7.470 | 0.873 | 0.564 | 47.957 | 0.222 | 1.714 | 0.016 |

## Headroom against each comparator (paired by seed on identical bundles)

Gate (provisional, PLAN.md Stage 1): GO if the best rule's gain, with the frozen guard holding, is at least 2 x the frozen minimum (E1 0.5, depth 0.5, P1 0.03, cost per engaged 5% of the comparator).

### against best_fixed (fixed low_network)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 18.683 | 0.500 | joint:current_goal_burn | +6.338 [6.091, 6.585] | joint:lookup_sum+low | -0.307 [-0.385, -0.230] | **GO** |
| P1 | 0.011 | 0.030 | joint:current_goal_burn | +0.204 [0.196, 0.212] | joint:allowed_sum+low | +0.032 [0.029, 0.036] | **GO** |
| depth | 7.438 | 0.500 | joint:current_goal_burn | +1.938 [1.878, 1.998] | joint:allowed_sum+low | +0.093 [0.059, 0.127] | **GO** |
| cost_per_engaged | 0.734 | 0.037 | joint:current_goal_burn | -0.515 [-0.522, -0.508] | present low_network | -0.496 [-0.500, -0.491] | **GO** |

Rules better than best_fixed on every metric by at least its minimum: joint:current_goal_burn, joint:current_goal, joint:current_burn, joint:current, joint:tech

### against best_deployable (fixed low_network)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 18.683 | 0.500 | joint:current_goal_burn | +6.338 [6.091, 6.585] | joint:lookup_sum+low | -0.307 [-0.385, -0.230] | **GO** |
| P1 | 0.011 | 0.030 | joint:current_goal_burn | +0.204 [0.196, 0.212] | joint:allowed_sum+low | +0.032 [0.029, 0.036] | **GO** |
| depth | 7.438 | 0.500 | joint:current_goal_burn | +1.938 [1.878, 1.998] | joint:allowed_sum+low | +0.093 [0.059, 0.127] | **GO** |
| cost_per_engaged | 0.734 | 0.037 | joint:current_goal_burn | -0.515 [-0.522, -0.508] | present low_network | -0.496 [-0.500, -0.491] | **GO** |

Rules better than best_deployable on every metric by at least its minimum: joint:current_goal_burn, joint:current_goal, joint:current_burn, joint:current, joint:tech

## Value of information and of coordination (paired contrasts, mean of fold means)

| Contrast | E1 | P1 | depth | cost_per_engaged |
|---|---|---|---|---|
| independent:lookup - independent:allowed | +3.589 [3.445, 3.733] | +0.001 [0.000, 0.002] | +0.820 [0.776, 0.865] | -0.297 [-0.302, -0.292] |
| independent:tech - independent:lookup | -2.484 [-2.675, -2.293] | +0.008 [0.006, 0.011] | -0.313 [-0.366, -0.259] | +0.263 [0.256, 0.271] |
| independent:lookup_burn - independent:lookup | -0.297 [-0.398, -0.197] | +0.000 [-0.000, 0.001] | -0.104 [-0.127, -0.081] | -0.189 [-0.193, -0.185] |
| independent:allowed_sum - independent:allowed | +3.059 [2.943, 3.175] | +0.002 [0.001, 0.003] | +0.750 [0.723, 0.778] | -0.195 [-0.200, -0.190] |
| independent:lookup_sum - independent:lookup | +1.371 [1.297, 1.446] | +0.000 [-0.000, 0.001] | +0.244 [0.221, 0.267] | -0.035 [-0.037, -0.033] |
| independent:allowed+low - independent:allowed | +0.711 [0.660, 0.762] | +0.004 [0.002, 0.005] | +0.116 [0.101, 0.131] | +0.787 [0.776, 0.799] |
| independent:lookup+low - independent:lookup | +0.866 [0.794, 0.938] | +0.004 [0.002, 0.006] | +0.109 [0.089, 0.129] | +0.607 [0.598, 0.615] |
| independent:lookup_sum+low - independent:lookup_sum | +0.922 [0.847, 0.998] | +0.005 [0.003, 0.006] | +0.108 [0.086, 0.129] | +0.554 [0.548, 0.560] |
| independent:zone - independent:allowed | +0.252 [0.181, 0.322] | +0.004 [0.002, 0.005] | +0.073 [0.049, 0.097] | -0.010 [-0.014, -0.007] |
| independent:tech - independent:allowed | +1.105 [1.000, 1.211] | +0.009 [0.007, 0.012] | +0.507 [0.470, 0.544] | -0.033 [-0.039, -0.027] |
| independent:current - independent:allowed | +1.314 [1.201, 1.427] | +0.049 [0.043, 0.055] | +0.599 [0.555, 0.643] | -0.034 [-0.041, -0.028] |
| independent:allowed_burn - independent:allowed | +0.356 [0.240, 0.472] | +0.000 [-0.000, 0.001] | +0.062 [0.033, 0.090] | -0.403 [-0.409, -0.396] |
| independent:current_burn - independent:current | +1.433 [1.324, 1.542] | -0.003 [-0.005, -0.001] | +0.389 [0.355, 0.423] | -0.426 [-0.432, -0.419] |
| independent:current_goal - independent:current | +3.579 [3.429, 3.728] | +0.040 [0.035, 0.045] | +0.939 [0.894, 0.983] | -0.181 [-0.187, -0.175] |
| independent:current_goal_burn - independent:current_goal | +0.173 [0.070, 0.276] | -0.007 [-0.011, -0.003] | +0.058 [0.033, 0.084] | -0.264 [-0.268, -0.260] |
| joint:lookup - joint:allowed | +1.894 [1.760, 2.028] | -0.025 [-0.029, -0.021] | +0.228 [0.184, 0.272] | -0.310 [-0.316, -0.303] |
| joint:tech - joint:lookup | +3.245 [2.957, 3.533] | +0.105 [0.097, 0.113] | +1.136 [1.076, 1.196] | +0.149 [0.141, 0.157] |
| joint:lookup_burn - joint:lookup | -0.654 [-0.734, -0.575] | +0.000 [-0.001, 0.001] | -0.134 [-0.153, -0.115] | -0.265 [-0.270, -0.259] |
| joint:allowed_sum - joint:allowed | +1.987 [1.860, 2.114] | -0.017 [-0.021, -0.014] | +0.334 [0.298, 0.369] | -0.173 [-0.178, -0.168] |
| joint:lookup_sum - joint:lookup | +0.616 [0.524, 0.709] | -0.016 [-0.018, -0.015] | +0.061 [0.038, 0.084] | -0.048 [-0.051, -0.045] |
| joint:allowed+low - joint:allowed | +0.941 [0.835, 1.047] | +0.002 [-0.000, 0.003] | +0.128 [0.102, 0.154] | +0.490 [0.481, 0.500] |
| joint:lookup+low - joint:lookup | +1.013 [0.924, 1.102] | +0.003 [0.001, 0.005] | +0.091 [0.069, 0.113] | +0.471 [0.464, 0.478] |
| joint:lookup_sum+low - joint:lookup_sum | +1.035 [0.941, 1.128] | +0.004 [0.002, 0.006] | +0.091 [0.067, 0.115] | +0.463 [0.457, 0.468] |
| joint:zone - joint:allowed | +0.440 [0.350, 0.530] | -0.021 [-0.024, -0.017] | -0.006 [-0.035, 0.023] | -0.028 [-0.033, -0.023] |
| joint:tech - joint:allowed | +5.139 [4.842, 5.436] | +0.080 [0.071, 0.090] | +1.364 [1.295, 1.433] | -0.160 [-0.170, -0.150] |
| joint:current - joint:allowed | +7.448 [7.179, 7.716] | +0.141 [0.132, 0.150] | +1.830 [1.766, 1.893] | -0.209 [-0.219, -0.200] |
| joint:allowed_burn - joint:allowed | -0.208 [-0.299, -0.117] | +0.002 [0.000, 0.005] | -0.061 [-0.081, -0.041] | -0.425 [-0.434, -0.416] |
| joint:current_burn - joint:current | +1.100 [0.954, 1.246] | +0.005 [0.003, 0.008] | +0.175 [0.145, 0.204] | -0.313 [-0.319, -0.307] |
| joint:current_goal - joint:current | +1.942 [1.682, 2.201] | +0.011 [0.005, 0.017] | +0.298 [0.257, 0.338] | -0.098 [-0.104, -0.092] |
| joint:current_goal_burn - joint:current_goal | +0.801 [0.648, 0.954] | +0.004 [0.001, 0.008] | +0.158 [0.133, 0.183] | -0.241 [-0.247, -0.236] |
| joint:allowed - independent:allowed | +4.040 [3.925, 4.155] | +0.054 [0.051, 0.058] | +1.141 [1.100, 1.183] | +0.150 [0.144, 0.155] |
| joint:allowed_burn - independent:allowed_burn | +3.476 [3.347, 3.605] | +0.057 [0.052, 0.061] | +1.019 [0.967, 1.071] | +0.127 [0.124, 0.130] |
| joint:allowed_sum - independent:allowed_sum | +2.968 [2.856, 3.080] | +0.035 [0.031, 0.038] | +0.725 [0.696, 0.753] | +0.172 [0.168, 0.176] |
| joint:lookup - independent:lookup | +2.344 [2.222, 2.467] | +0.029 [0.026, 0.031] | +0.549 [0.521, 0.577] | +0.137 [0.134, 0.140] |
| joint:lookup_burn - independent:lookup_burn | +1.987 [1.868, 2.107] | +0.029 [0.026, 0.031] | +0.519 [0.494, 0.544] | +0.061 [0.059, 0.063] |
| joint:lookup_sum - independent:lookup_sum | +1.589 [1.487, 1.691] | +0.012 [0.009, 0.014] | +0.366 [0.344, 0.388] | +0.124 [0.121, 0.126] |
| joint:zone - independent:zone | +4.228 [4.116, 4.340] | +0.030 [0.028, 0.033] | +1.062 [1.024, 1.100] | +0.132 [0.126, 0.138] |
| joint:tech - independent:tech | +8.073 [7.824, 8.323] | +0.126 [0.118, 0.134] | +1.998 [1.948, 2.049] | +0.023 [0.017, 0.029] |
| joint:current - independent:current | +10.174 [9.940, 10.407] | +0.146 [0.139, 0.153] | +2.372 [2.306, 2.439] | -0.026 [-0.031, -0.020] |
| joint:current_burn - independent:current_burn | +9.841 [9.619, 10.062] | +0.155 [0.147, 0.162] | +2.158 [2.092, 2.225] | +0.087 [0.086, 0.089] |
| joint:current_goal - independent:current_goal | +8.537 [8.306, 8.767] | +0.117 [0.110, 0.123] | +1.731 [1.684, 1.778] | +0.057 [0.053, 0.062] |
| joint:current_goal_burn - independent:current_goal_burn | +9.164 [8.919, 9.410] | +0.128 [0.121, 0.135] | +1.831 [1.774, 1.887] | +0.080 [0.078, 0.082] |

## Burn posterior (deployable, shared decoy logs): calibration under each rule

| Rule | Observations | Exposed share | Brier | Brier of the base rate | ECE |
|---|---|---|---|---|---|
| null | 760431 | 0.324 | 0.1375 | 0.2189 | 0.0035 |
| fixed low_network | 760366 | 0.515 | 0.0282 | 0.2498 | 0.0005 |
| fixed high_environment | 778328 | 0.421 | 0.1057 | 0.2438 | 0.0026 |
| fixed lure_credential | 758451 | 0.926 | 0.0288 | 0.0687 | 0.0005 |
| fixed lure_file | 758845 | 0.919 | 0.0308 | 0.0741 | 0.0005 |
| fixed high_persona | 766390 | 0.417 | 0.0957 | 0.2431 | 0.0030 |
| present low_network | 759750 | 0.505 | 0.0305 | 0.2500 | 0.0006 |
| present high_environment | 786069 | 0.484 | 0.0951 | 0.2498 | 0.0020 |
| present lure_credential | 758406 | 0.925 | 0.0292 | 0.0696 | 0.0005 |
| present lure_file | 758553 | 0.917 | 0.0314 | 0.0762 | 0.0005 |
| present high_persona | 764120 | 0.480 | 0.0833 | 0.2496 | 0.0024 |
| independent:allowed | 759090 | 0.677 | 0.0262 | 0.2186 | 0.0007 |
| independent:allowed_burn | 759159 | 0.638 | 0.0506 | 0.2310 | 0.0013 |
| independent:allowed_sum | 759352 | 0.621 | 0.0259 | 0.2354 | 0.0007 |
| independent:lookup | 759413 | 0.602 | 0.0267 | 0.2397 | 0.0008 |
| independent:lookup_burn | 759454 | 0.574 | 0.0501 | 0.2446 | 0.0014 |
| independent:lookup_sum | 759429 | 0.568 | 0.0273 | 0.2453 | 0.0008 |
| independent:zone | 759528 | 0.682 | 0.0248 | 0.2169 | 0.0006 |
| independent:tech | 762591 | 0.726 | 0.0217 | 0.1989 | 0.0006 |
| independent:current | 768703 | 0.737 | 0.0193 | 0.1938 | 0.0004 |
| independent:current_burn | 768189 | 0.717 | 0.1097 | 0.2030 | 0.1412 |
| independent:current_goal | 778671 | 0.664 | 0.0205 | 0.2230 | 0.0002 |
| independent:current_goal_burn | 777092 | 0.669 | 0.1208 | 0.2213 | 0.1498 |
| joint:allowed | 767461 | 0.544 | 0.0305 | 0.2481 | 0.0033 |
| joint:allowed_burn | 767887 | 0.527 | 0.0506 | 0.2493 | 0.0054 |
| joint:allowed_sum | 764572 | 0.523 | 0.0287 | 0.2495 | 0.0016 |
| joint:lookup | 761270 | 0.524 | 0.0293 | 0.2494 | 0.0015 |
| joint:lookup_burn | 761362 | 0.511 | 0.0492 | 0.2499 | 0.0027 |
| joint:lookup_sum | 760457 | 0.513 | 0.0290 | 0.2498 | 0.0010 |
| joint:zone | 763364 | 0.554 | 0.0290 | 0.2471 | 0.0028 |
| joint:tech | 791393 | 0.534 | 0.0258 | 0.2488 | 0.0047 |
| joint:current | 813640 | 0.539 | 0.0238 | 0.2485 | 0.0045 |
| joint:current_burn | 815104 | 0.530 | 0.1612 | 0.2491 | 0.1677 |
| joint:current_goal | 816542 | 0.503 | 0.0236 | 0.2500 | 0.0019 |
| joint:current_goal_burn | 818179 | 0.498 | 0.1590 | 0.2500 | 0.1619 |
| independent:allowed+low | 759520 | 0.682 | 0.0249 | 0.2170 | 0.0006 |
| independent:allowed_burn+low | 759579 | 0.659 | 0.0249 | 0.2246 | 0.0007 |
| independent:allowed_sum+low | 759871 | 0.626 | 0.0245 | 0.2342 | 0.0004 |
| independent:lookup+low | 759877 | 0.607 | 0.0254 | 0.2385 | 0.0006 |
| independent:lookup_burn+low | 759906 | 0.593 | 0.0258 | 0.2414 | 0.0006 |
| independent:lookup_sum+low | 759914 | 0.575 | 0.0260 | 0.2444 | 0.0005 |
| joint:allowed+low | 767520 | 0.554 | 0.0292 | 0.2471 | 0.0031 |
| joint:allowed_burn+low | 767782 | 0.547 | 0.0288 | 0.2478 | 0.0030 |
| joint:allowed_sum+low | 764498 | 0.533 | 0.0275 | 0.2489 | 0.0013 |
| joint:lookup+low | 761690 | 0.535 | 0.0278 | 0.2488 | 0.0014 |
| joint:lookup_burn+low | 761812 | 0.532 | 0.0277 | 0.2490 | 0.0013 |
| joint:lookup_sum+low | 760941 | 0.524 | 0.0274 | 0.2494 | 0.0008 |

## Goal commands of eligible attacks (in the target zone, as recorded)

| Rule | engaged | missed_unexposed | missed_exposed | redirected_away |
|---|---|---|---|---|
| null | 205 | 3889 | 2900 | 0 |
| fixed low_network | 263 | 2369 | 4395 | 0 |
| fixed high_environment | 2377 | 2535 | 3797 | 0 |
| fixed lure_credential | 42 | 357 | 6464 | 0 |
| fixed lure_file | 98 | 897 | 5902 | 0 |
| fixed high_persona | 684 | 3075 | 3664 | 0 |
| present low_network | 202 | 2525 | 4268 | 0 |
| present high_environment | 3206 | 1934 | 4311 | 0 |
| present lure_credential | 34 | 379 | 6447 | 0 |
| present lure_file | 72 | 990 | 5827 | 0 |
| present high_persona | 642 | 2757 | 4021 | 0 |
| independent:allowed | 131 | 1281 | 5527 | 0 |
| independent:allowed_burn | 143 | 1445 | 5361 | 0 |
| independent:allowed_sum | 180 | 1549 | 5245 | 0 |
| independent:lookup | 167 | 1836 | 4966 | 0 |
| independent:lookup_burn | 176 | 2007 | 4794 | 0 |
| independent:lookup_sum | 173 | 2004 | 4795 | 0 |
| independent:zone | 165 | 1164 | 5618 | 0 |
| independent:tech | 663 | 596 | 6148 | 23 |
| independent:current | 1263 | 168 | 6298 | 24 |
| independent:current_burn | 1205 | 139 | 6349 | 13 |
| independent:current_goal | 2233 | 248 | 5938 | 36 |
| independent:current_goal_burn | 2071 | 214 | 6020 | 31 |
| joint:allowed | 634 | 1933 | 4506 | 315 |
| joint:allowed_burn | 679 | 2038 | 4384 | 310 |
| joint:allowed_sum | 389 | 2164 | 4397 | 242 |
| joint:lookup | 200 | 2248 | 4367 | 201 |
| joint:lookup_burn | 197 | 2330 | 4285 | 208 |
| joint:lookup_sum | 217 | 2398 | 4323 | 91 |
| joint:zone | 267 | 1994 | 4591 | 304 |
| joint:tech | 2349 | 1212 | 4658 | 863 |
| joint:current | 3715 | 459 | 5005 | 1268 |
| joint:current_burn | 3741 | 447 | 4981 | 1329 |
| joint:current_goal | 4268 | 448 | 4939 | 1027 |
| joint:current_goal_burn | 4273 | 454 | 4904 | 1115 |
| independent:allowed+low | 169 | 1232 | 5550 | 0 |
| independent:allowed_burn+low | 177 | 1266 | 5516 | 0 |
| independent:allowed_sum+low | 233 | 1493 | 5273 | 0 |
| independent:lookup+low | 214 | 1753 | 5021 | 0 |
| independent:lookup_burn+low | 219 | 1797 | 4977 | 0 |
| independent:lookup_sum+low | 222 | 1905 | 4863 | 0 |
| joint:allowed+low | 688 | 1838 | 4590 | 300 |
| joint:allowed_burn+low | 712 | 1843 | 4570 | 299 |
| joint:allowed_sum+low | 450 | 2055 | 4493 | 222 |
| joint:lookup+low | 240 | 2102 | 4490 | 199 |
| joint:lookup_burn+low | 240 | 2107 | 4485 | 207 |
| joint:lookup_sum+low | 264 | 2244 | 4448 | 90 |

## Run

- code identity: `5a5dc6d6f011a1aa`
- jobs: 20, seconds per job (median): 114
- written 2026-12-26T10:23:22
