# EEMARL v3 Stage 1 headroom: casinolimit (goal: all)

**Development data only.** The select runs of folds CL1, CL4 on the exact bundles the frozen learner cells were scored on (seeds 10-19, 240 bundles each, uniform seed = seed + 5000). No evaluation run was read. Every run was already analysed in earlier studies.

Privileged rules see the simulator's present (the command about to execute, its zone, exposure, goal flags). They are references for what a better-informed team could reach; they are not policies and not proven upper bounds.

best_fixed on these data: **fixed low_network** (highest E1 of the five fixed responses). Best deployable rule: **fixed low_network** (highest E1 of every deployable rule; ties: P1, then cost).

## Levels (mean of the development-fold levels)

| Rule | Deployable | E1 | P1 | depth | cost_per_engaged | exposed | cost_per_bundle | useful_high_share | lure_engagements_per_bundle | dead_end_exposures_per_bundle |
|---|---|---|---|---|---|---|---|---|---|---|
| null | yes | 1.537 | 0.000 | 1.565 | 0.000 | 0.294 | 0.000 | - | 0.000 | 0.000 |
| fixed low_network | yes | 16.847 | 0.009 | 7.114 | 0.739 | 0.501 | 37.295 | - | 0.000 | 0.000 |
| fixed high_environment | yes | 2.784 | 0.000 | 2.587 | 11.062 | 0.385 | 92.427 | 0.293 | 0.000 | 0.000 |
| fixed lure_credential | yes | 2.057 | 0.000 | 1.992 | 5.982 | 0.940 | 36.949 | - | 6.171 | 2.452 |
| fixed lure_file | yes | 1.934 | 0.000 | 1.819 | 6.370 | 0.893 | 36.951 | - | 5.801 | 2.293 |
| fixed high_persona | yes | 3.061 | 0.001 | 2.615 | 10.046 | 0.382 | 92.422 | 0.293 | 0.000 | 0.000 |
| present low_network | yes | 15.487 | 0.001 | 6.896 | 0.229 | 0.471 | 10.598 | - | 0.000 | 0.000 |
| present high_environment | yes | 3.604 | 0.000 | 3.120 | 4.860 | 0.443 | 52.701 | 0.887 | 0.000 | 0.000 |
| present lure_credential | yes | 2.055 | 0.000 | 1.988 | 1.713 | 0.937 | 10.575 | - | 6.141 | 2.440 |
| present lure_file | yes | 1.919 | 0.000 | 1.806 | 1.839 | 0.883 | 10.576 | - | 5.719 | 2.258 |
| present high_persona | yes | 4.038 | 0.001 | 2.992 | 4.343 | 0.436 | 52.707 | 0.887 | 0.000 | 0.000 |
| independent:allowed | yes | 9.819 | 0.000 | 5.641 | 0.573 | 0.677 | 16.832 | 0.932 | 2.815 | 1.068 |
| independent:allowed_burn | yes | 10.011 | 0.000 | 5.663 | 0.213 | 0.637 | 6.394 | 0.971 | 2.361 | 0.923 |
| independent:allowed_sum | yes | 12.145 | 0.000 | 6.244 | 0.407 | 0.612 | 14.799 | 0.901 | 1.944 | 0.751 |
| independent:lookup | yes | 12.553 | 0.000 | 6.323 | 0.307 | 0.572 | 11.517 | 1.000 | 1.431 | 0.577 |
| independent:lookup_burn | yes | 12.262 | 0.000 | 6.218 | 0.130 | 0.545 | 4.786 | 1.000 | 1.199 | 0.485 |
| independent:lookup_sum | yes | 13.620 | 0.000 | 6.529 | 0.276 | 0.539 | 11.262 | 1.000 | 0.967 | 0.395 |
| independent:zone | no | 10.303 | 0.001 | 5.802 | 0.551 | 0.693 | 16.993 | 1.000 | 2.840 | 1.085 |
| independent:tech | no | 11.247 | 0.000 | 6.276 | 0.512 | 0.748 | 17.174 | 0.938 | 3.778 | 1.457 |
| independent:current | no | 11.809 | 0.010 | 6.499 | 0.501 | 0.800 | 17.643 | 1.000 | 4.218 | 1.601 |
| independent:current_burn | no | 12.968 | 0.010 | 6.819 | 0.158 | 0.784 | 6.142 | 1.000 | 3.923 | 1.527 |
| independent:current_goal | no | 14.587 | 0.019 | 7.249 | 0.361 | 0.709 | 15.743 | 1.000 | 3.023 | 1.132 |
| independent:current_goal_burn | no | 14.825 | 0.017 | 7.316 | 0.139 | 0.720 | 6.159 | 1.000 | 3.135 | 1.186 |
| joint:allowed | yes | 12.723 | 0.004 | 6.514 | 0.761 | 0.504 | 29.101 | 0.434 | 4.776 | 0.119 |
| joint:allowed_burn | yes | 12.522 | 0.004 | 6.445 | 0.341 | 0.491 | 12.822 | 0.531 | 4.212 | 0.120 |
| joint:allowed_sum | yes | 14.366 | 0.005 | 6.819 | 0.600 | 0.484 | 25.897 | 0.366 | 3.675 | 0.051 |
| joint:lookup | yes | 14.355 | 0.000 | 6.778 | 0.472 | 0.485 | 20.211 | 0.236 | 2.481 | 0.049 |
| joint:lookup_burn | yes | 13.837 | 0.000 | 6.652 | 0.199 | 0.472 | 8.227 | 0.241 | 2.130 | 0.047 |
| joint:lookup_sum | yes | 14.901 | 0.000 | 6.838 | 0.424 | 0.475 | 18.865 | 0.224 | 1.812 | 0.014 |
| joint:zone | no | 13.524 | 0.006 | 6.672 | 0.720 | 0.524 | 29.275 | 0.418 | 5.326 | 0.126 |
| joint:tech | no | 16.825 | 0.007 | 7.817 | 0.593 | 0.507 | 29.969 | 0.427 | 7.962 | 0.250 |
| joint:current | no | 19.402 | 0.070 | 8.429 | 0.534 | 0.556 | 31.141 | 0.428 | 10.319 | 0.302 |
| joint:current_burn | no | 20.177 | 0.071 | 8.568 | 0.242 | 0.552 | 14.662 | 0.524 | 10.162 | 0.297 |
| joint:current_goal | no | 20.933 | 0.075 | 8.677 | 0.442 | 0.527 | 27.829 | 0.374 | 8.391 | 0.127 |
| joint:current_goal_burn | no | 21.534 | 0.077 | 8.808 | 0.213 | 0.523 | 13.808 | 0.485 | 8.931 | 0.124 |
| independent:allowed+low | yes | 10.803 | 0.003 | 5.881 | 1.347 | 0.699 | 43.503 | 0.932 | 2.850 | 1.083 |
| independent:allowed_burn+low | yes | 11.696 | 0.004 | 6.109 | 1.137 | 0.677 | 39.787 | 0.971 | 2.486 | 0.971 |
| independent:allowed_sum+low | yes | 13.422 | 0.004 | 6.528 | 1.032 | 0.636 | 41.498 | 0.900 | 1.953 | 0.752 |
| independent:lookup+low | yes | 13.900 | 0.005 | 6.607 | 0.923 | 0.594 | 38.243 | 1.000 | 1.403 | 0.564 |
| independent:lookup_burn+low | yes | 14.393 | 0.007 | 6.691 | 0.876 | 0.582 | 37.542 | - | 1.209 | 0.489 |
| independent:lookup_sum+low | yes | 15.096 | 0.006 | 6.828 | 0.842 | 0.562 | 37.997 | 1.000 | 0.930 | 0.380 |
| joint:allowed+low | yes | 13.932 | 0.007 | 6.793 | 1.273 | 0.528 | 53.274 | 0.434 | 4.654 | 0.123 |
| joint:allowed_burn+low | yes | 14.437 | 0.008 | 6.893 | 1.015 | 0.525 | 44.004 | 0.538 | 4.224 | 0.123 |
| joint:allowed_sum+low | yes | 15.780 | 0.009 | 7.124 | 1.063 | 0.510 | 50.367 | 0.366 | 3.542 | 0.054 |
| joint:lookup+low | yes | 15.946 | 0.007 | 7.081 | 0.947 | 0.515 | 45.141 | 0.236 | 2.331 | 0.050 |
| joint:lookup_burn+low | yes | 16.146 | 0.009 | 7.108 | 0.820 | 0.514 | 39.593 | 0.242 | 2.029 | 0.047 |
| joint:lookup_sum+low | yes | 16.527 | 0.007 | 7.138 | 0.891 | 0.505 | 44.072 | 0.224 | 1.659 | 0.013 |

## Headroom against each comparator (paired by seed on identical bundles)

Gate (provisional, PLAN.md Stage 1): GO if the best rule's gain, with the frozen guard holding, is at least 2 x the frozen minimum (E1 0.5, depth 0.5, P1 0.03, cost per engaged 5% of the comparator).

### against best_fixed (fixed low_network)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 16.847 | 0.500 | joint:current_goal_burn | +4.686 [4.491, 4.882] | joint:lookup_sum+low | -0.321 [-0.402, -0.240] | **GO** |
| P1 | 0.009 | 0.030 | joint:current_goal_burn | +0.068 [0.063, 0.072] | joint:lookup_burn+low | -0.001 [-0.001, 0.000] | **GO** |
| depth | 7.114 | 0.500 | joint:current_goal_burn | +1.694 [1.649, 1.739] | joint:lookup_sum+low | +0.024 [0.009, 0.038] | **GO** |
| cost_per_engaged | 0.739 | 0.037 | joint:current_goal_burn | -0.526 [-0.533, -0.519] | joint:lookup_burn+low | +0.081 [0.076, 0.086] | **GO** |

Rules better than best_fixed on every metric by at least its minimum: joint:current_goal_burn, joint:current_goal, joint:current_burn, joint:current

### against best_deployable (fixed low_network)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 16.847 | 0.500 | joint:current_goal_burn | +4.686 [4.491, 4.882] | joint:lookup_sum+low | -0.321 [-0.402, -0.240] | **GO** |
| P1 | 0.009 | 0.030 | joint:current_goal_burn | +0.068 [0.063, 0.072] | joint:lookup_burn+low | -0.001 [-0.001, 0.000] | **GO** |
| depth | 7.114 | 0.500 | joint:current_goal_burn | +1.694 [1.649, 1.739] | joint:lookup_sum+low | +0.024 [0.009, 0.038] | **GO** |
| cost_per_engaged | 0.739 | 0.037 | joint:current_goal_burn | -0.526 [-0.533, -0.519] | joint:lookup_burn+low | +0.081 [0.076, 0.086] | **GO** |

Rules better than best_deployable on every metric by at least its minimum: joint:current_goal_burn, joint:current_goal, joint:current_burn, joint:current

## Value of information and of coordination (paired contrasts, mean of fold means)

| Contrast | E1 | P1 | depth | cost_per_engaged |
|---|---|---|---|---|
| independent:lookup - independent:allowed | +2.734 [2.619, 2.849] | +0.000 [-0.000, 0.000] | +0.683 [0.650, 0.715] | -0.266 [-0.270, -0.261] |
| independent:tech - independent:lookup | -1.307 [-1.501, -1.113] | +0.000 [-0.000, 0.000] | -0.047 [-0.099, 0.005] | +0.205 [0.197, 0.212] |
| independent:lookup_burn - independent:lookup | -0.291 [-0.382, -0.200] | -0.000 [-0.000, 0.000] | -0.105 [-0.124, -0.086] | -0.177 [-0.181, -0.173] |
| independent:allowed_sum - independent:allowed | +2.325 [2.222, 2.429] | +0.000 [-0.000, 0.000] | +0.603 [0.578, 0.629] | -0.166 [-0.170, -0.162] |
| independent:lookup_sum - independent:lookup | +1.066 [1.002, 1.130] | +0.000 [-0.000, 0.000] | +0.205 [0.186, 0.225] | -0.031 [-0.032, -0.029] |
| independent:allowed+low - independent:allowed | +0.984 [0.921, 1.047] | +0.003 [0.002, 0.004] | +0.241 [0.221, 0.260] | +0.774 [0.763, 0.785] |
| independent:lookup+low - independent:lookup | +1.347 [1.258, 1.435] | +0.005 [0.003, 0.006] | +0.284 [0.261, 0.307] | +0.616 [0.606, 0.626] |
| independent:lookup_sum+low - independent:lookup_sum | +1.476 [1.380, 1.573] | +0.006 [0.004, 0.007] | +0.300 [0.275, 0.324] | +0.566 [0.558, 0.574] |
| independent:zone - independent:allowed | +0.484 [0.407, 0.560] | +0.001 [0.000, 0.001] | +0.162 [0.136, 0.188] | -0.022 [-0.025, -0.018] |
| independent:tech - independent:allowed | +1.427 [1.285, 1.569] | +0.000 [-0.000, 0.000] | +0.636 [0.590, 0.681] | -0.061 [-0.069, -0.053] |
| independent:current - independent:allowed | +1.990 [1.849, 2.131] | +0.010 [0.008, 0.011] | +0.858 [0.807, 0.909] | -0.071 [-0.079, -0.064] |
| independent:allowed_burn - independent:allowed | +0.191 [0.094, 0.289] | +0.000 | +0.023 [-0.003, 0.049] | -0.360 [-0.366, -0.354] |
| independent:current_burn - independent:current | +1.158 [1.058, 1.259] | +0.000 [-0.001, 0.001] | +0.320 [0.286, 0.355] | -0.343 [-0.349, -0.338] |
| independent:current_goal - independent:current | +2.777 [2.647, 2.907] | +0.009 [0.007, 0.011] | +0.750 [0.711, 0.789] | -0.140 [-0.145, -0.136] |
| independent:current_goal_burn - independent:current_goal | +0.238 [0.166, 0.310] | -0.002 [-0.003, -0.001] | +0.067 [0.045, 0.089] | -0.222 [-0.226, -0.219] |
| joint:lookup - joint:allowed | +1.632 [1.496, 1.769] | -0.004 [-0.005, -0.004] | +0.264 [0.227, 0.301] | -0.289 [-0.295, -0.282] |
| joint:tech - joint:lookup | +2.469 [2.229, 2.709] | +0.007 [0.006, 0.008] | +1.040 [0.989, 1.091] | +0.121 [0.113, 0.129] |
| joint:lookup_burn - joint:lookup | -0.519 [-0.589, -0.449] | +0.000 | -0.125 [-0.140, -0.110] | -0.273 [-0.280, -0.266] |
| joint:allowed_sum - joint:allowed | +1.643 [1.541, 1.745] | +0.001 [-0.001, 0.002] | +0.305 [0.278, 0.331] | -0.161 [-0.166, -0.156] |
| joint:lookup_sum - joint:lookup | +0.545 [0.464, 0.626] | +0.000 | +0.060 [0.038, 0.083] | -0.048 [-0.051, -0.045] |
| joint:allowed+low - joint:allowed | +1.209 [1.098, 1.319] | +0.003 [0.001, 0.004] | +0.279 [0.253, 0.305] | +0.512 [0.500, 0.524] |
| joint:lookup+low - joint:lookup | +1.591 [1.483, 1.698] | +0.007 [0.005, 0.009] | +0.304 [0.278, 0.330] | +0.475 [0.467, 0.484] |
| joint:lookup_sum+low - joint:lookup_sum | +1.626 [1.513, 1.739] | +0.007 [0.005, 0.009] | +0.300 [0.272, 0.328] | +0.467 [0.460, 0.474] |
| joint:zone - joint:allowed | +0.801 [0.722, 0.879] | +0.002 [0.001, 0.003] | +0.158 [0.132, 0.184] | -0.040 [-0.044, -0.036] |
| joint:tech - joint:allowed | +4.102 [3.883, 4.320] | +0.002 [0.001, 0.004] | +1.303 [1.244, 1.363] | -0.168 [-0.175, -0.160] |
| joint:current - joint:allowed | +6.679 [6.412, 6.945] | +0.066 [0.061, 0.070] | +1.915 [1.852, 1.977] | -0.227 [-0.235, -0.219] |
| joint:allowed_burn - joint:allowed | -0.201 [-0.277, -0.126] | -0.000 [-0.001, 0.001] | -0.069 [-0.092, -0.047] | -0.420 [-0.428, -0.411] |
| joint:current_burn - joint:current | +0.775 [0.668, 0.882] | +0.001 [-0.001, 0.003] | +0.139 [0.116, 0.163] | -0.292 [-0.299, -0.284] |
| joint:current_goal - joint:current | +1.531 [1.373, 1.690] | +0.005 [0.003, 0.008] | +0.248 [0.214, 0.283] | -0.092 [-0.097, -0.087] |
| joint:current_goal_burn - joint:current_goal | +0.601 [0.491, 0.710] | +0.002 [-0.000, 0.003] | +0.131 [0.112, 0.151] | -0.228 [-0.234, -0.223] |
| joint:allowed - independent:allowed | +2.904 [2.798, 3.010] | +0.004 [0.004, 0.005] | +0.873 [0.838, 0.908] | +0.188 [0.183, 0.193] |
| joint:allowed_burn - independent:allowed_burn | +2.511 [2.398, 2.624] | +0.004 [0.004, 0.005] | +0.781 [0.738, 0.824] | +0.128 [0.125, 0.131] |
| joint:allowed_sum - independent:allowed_sum | +2.221 [2.131, 2.312] | +0.005 [0.003, 0.006] | +0.575 [0.545, 0.604] | +0.193 [0.190, 0.196] |
| joint:lookup - independent:lookup | +1.802 [1.697, 1.907] | -0.000 [-0.000, 0.000] | +0.455 [0.428, 0.481] | +0.165 [0.162, 0.168] |
| joint:lookup_burn - independent:lookup_burn | +1.575 [1.484, 1.665] | +0.000 | +0.434 [0.413, 0.455] | +0.069 [0.067, 0.071] |
| joint:lookup_sum - independent:lookup_sum | +1.281 [1.192, 1.370] | -0.000 [-0.000, 0.000] | +0.310 [0.287, 0.332] | +0.148 [0.145, 0.150] |
| joint:zone - independent:zone | +3.221 [3.119, 3.323] | +0.005 [0.004, 0.007] | +0.870 [0.841, 0.899] | +0.169 [0.164, 0.175] |
| joint:tech - independent:tech | +5.578 [5.365, 5.791] | +0.007 [0.006, 0.008] | +1.541 [1.493, 1.589] | +0.081 [0.075, 0.088] |
| joint:current - independent:current | +7.592 [7.336, 7.849] | +0.060 [0.056, 0.065] | +1.930 [1.869, 1.991] | +0.032 [0.026, 0.039] |
| joint:current_burn - independent:current_burn | +7.209 [6.986, 7.432] | +0.061 [0.058, 0.065] | +1.749 [1.693, 1.805] | +0.084 [0.082, 0.085] |
| joint:current_goal - independent:current_goal | +6.346 [6.159, 6.534] | +0.057 [0.052, 0.061] | +1.428 [1.387, 1.469] | +0.081 [0.077, 0.084] |
| joint:current_goal_burn - independent:current_goal_burn | +6.709 [6.541, 6.877] | +0.060 [0.056, 0.065] | +1.492 [1.452, 1.532] | +0.075 [0.073, 0.076] |

## Burn posterior (deployable, shared decoy logs): calibration under each rule

| Rule | Observations | Exposed share | Brier | Brier of the base rate | ECE |
|---|---|---|---|---|---|
| null | 626809 | 0.315 | 0.1300 | 0.2157 | 0.0024 |
| fixed low_network | 643091 | 0.485 | 0.0291 | 0.2498 | 0.0007 |
| fixed high_environment | 627429 | 0.417 | 0.0987 | 0.2431 | 0.0023 |
| fixed lure_credential | 626561 | 0.913 | 0.0335 | 0.0795 | 0.0006 |
| fixed lure_file | 626713 | 0.907 | 0.0356 | 0.0841 | 0.0006 |
| fixed high_persona | 627860 | 0.408 | 0.0899 | 0.2415 | 0.0027 |
| present low_network | 628162 | 0.485 | 0.0316 | 0.2498 | 0.0007 |
| present high_environment | 626866 | 0.483 | 0.0905 | 0.2497 | 0.0023 |
| present lure_credential | 626466 | 0.912 | 0.0339 | 0.0804 | 0.0006 |
| present lure_file | 626516 | 0.905 | 0.0359 | 0.0860 | 0.0006 |
| present high_persona | 626944 | 0.469 | 0.0802 | 0.2490 | 0.0023 |
| independent:allowed | 627158 | 0.644 | 0.0282 | 0.2293 | 0.0009 |
| independent:allowed_burn | 627064 | 0.610 | 0.0516 | 0.2378 | 0.0012 |
| independent:allowed_sum | 627349 | 0.597 | 0.0272 | 0.2406 | 0.0008 |
| independent:lookup | 627293 | 0.581 | 0.0279 | 0.2434 | 0.0007 |
| independent:lookup_burn | 627158 | 0.556 | 0.0508 | 0.2468 | 0.0015 |
| independent:lookup_sum | 627540 | 0.551 | 0.0284 | 0.2474 | 0.0007 |
| independent:zone | 629559 | 0.643 | 0.0269 | 0.2295 | 0.0007 |
| independent:tech | 627216 | 0.690 | 0.0234 | 0.2141 | 0.0006 |
| independent:current | 636488 | 0.692 | 0.0218 | 0.2130 | 0.0005 |
| independent:current_burn | 636941 | 0.674 | 0.1071 | 0.2199 | 0.1304 |
| independent:current_goal | 644511 | 0.625 | 0.0221 | 0.2344 | 0.0002 |
| independent:current_goal_burn | 643235 | 0.628 | 0.1160 | 0.2337 | 0.1380 |
| joint:allowed | 629784 | 0.520 | 0.0316 | 0.2496 | 0.0031 |
| joint:allowed_burn | 629644 | 0.506 | 0.0515 | 0.2500 | 0.0043 |
| joint:allowed_sum | 628931 | 0.502 | 0.0296 | 0.2500 | 0.0016 |
| joint:lookup | 628022 | 0.505 | 0.0301 | 0.2500 | 0.0015 |
| joint:lookup_burn | 627805 | 0.494 | 0.0496 | 0.2500 | 0.0020 |
| joint:lookup_sum | 627965 | 0.494 | 0.0296 | 0.2500 | 0.0011 |
| joint:zone | 635817 | 0.524 | 0.0302 | 0.2494 | 0.0027 |
| joint:tech | 635555 | 0.517 | 0.0259 | 0.2497 | 0.0042 |
| joint:current | 661970 | 0.508 | 0.0242 | 0.2499 | 0.0042 |
| joint:current_burn | 663367 | 0.502 | 0.1496 | 0.2500 | 0.1555 |
| joint:current_goal | 664365 | 0.474 | 0.0237 | 0.2493 | 0.0016 |
| joint:current_goal_burn | 665372 | 0.470 | 0.1497 | 0.2491 | 0.1523 |
| independent:allowed+low | 635138 | 0.643 | 0.0272 | 0.2295 | 0.0008 |
| independent:allowed_burn+low | 636647 | 0.625 | 0.0268 | 0.2345 | 0.0008 |
| independent:allowed_sum+low | 638359 | 0.593 | 0.0261 | 0.2414 | 0.0006 |
| independent:lookup+low | 638733 | 0.577 | 0.0268 | 0.2440 | 0.0006 |
| independent:lookup_burn+low | 639965 | 0.564 | 0.0271 | 0.2459 | 0.0007 |
| independent:lookup_sum+low | 640472 | 0.547 | 0.0271 | 0.2478 | 0.0006 |
| joint:allowed+low | 638679 | 0.526 | 0.0303 | 0.2493 | 0.0031 |
| joint:allowed_burn+low | 639404 | 0.520 | 0.0298 | 0.2496 | 0.0030 |
| joint:allowed_sum+low | 641010 | 0.506 | 0.0284 | 0.2500 | 0.0013 |
| joint:lookup+low | 641872 | 0.507 | 0.0288 | 0.2500 | 0.0015 |
| joint:lookup_burn+low | 642616 | 0.504 | 0.0287 | 0.2500 | 0.0014 |
| joint:lookup_sum+low | 642144 | 0.496 | 0.0283 | 0.2500 | 0.0010 |

## Goal commands of eligible attacks (in the target zone, as recorded)

| Rule | engaged | missed_unexposed | missed_exposed | redirected_away |
|---|---|---|---|---|
| null | 335 | 6326 | 3394 | 0 |
| fixed low_network | 12053 | 3991 | 5638 | 0 |
| fixed high_environment | 906 | 5385 | 4334 | 0 |
| fixed lure_credential | 119 | 645 | 9075 | 0 |
| fixed lure_file | 242 | 1233 | 8487 | 0 |
| fixed high_persona | 923 | 5444 | 4271 | 0 |
| present low_network | 1378 | 4492 | 5217 | 0 |
| present high_environment | 404 | 4831 | 4889 | 0 |
| present lure_credential | 54 | 695 | 9025 | 0 |
| present lure_file | 92 | 1370 | 8350 | 0 |
| present high_persona | 427 | 4941 | 4773 | 0 |
| independent:allowed | 540 | 2593 | 7127 | 1 |
| independent:allowed_burn | 463 | 2894 | 6826 | 0 |
| independent:allowed_sum | 694 | 3091 | 6628 | 3 |
| independent:lookup | 671 | 3375 | 6344 | 0 |
| independent:lookup_burn | 562 | 3657 | 6063 | 0 |
| independent:lookup_sum | 893 | 3662 | 6056 | 0 |
| independent:zone | 2295 | 2213 | 7500 | 48 |
| independent:tech | 576 | 1720 | 7999 | 6 |
| independent:current | 7117 | 926 | 8698 | 90 |
| independent:current_burn | 7473 | 922 | 8702 | 48 |
| independent:current_goal | 13089 | 1559 | 7976 | 82 |
| independent:current_goal_burn | 12175 | 1422 | 8133 | 69 |
| joint:allowed | 1377 | 4147 | 5532 | 1384 |
| joint:allowed_burn | 1325 | 4285 | 5395 | 1313 |
| joint:allowed_sum | 1168 | 4335 | 5339 | 904 |
| joint:lookup | 1005 | 4372 | 5348 | 346 |
| joint:lookup_burn | 840 | 4504 | 5216 | 324 |
| joint:lookup_sum | 1097 | 4459 | 5261 | 216 |
| joint:zone | 4894 | 3855 | 5806 | 1995 |
| joint:tech | 4262 | 4085 | 5569 | 3122 |
| joint:current | 21855 | 2829 | 6215 | 6041 |
| joint:current_burn | 22580 | 2853 | 6181 | 6388 |
| joint:current_goal | 25044 | 2978 | 6015 | 4957 |
| joint:current_goal_burn | 25313 | 3018 | 5960 | 5480 |
| independent:allowed+low | 6177 | 2263 | 7426 | 4 |
| independent:allowed_burn+low | 7280 | 2353 | 7323 | 2 |
| independent:allowed_sum+low | 8282 | 2721 | 6960 | 5 |
| independent:lookup+low | 8651 | 3026 | 6648 | 0 |
| independent:lookup_burn+low | 9597 | 3105 | 6549 | 0 |
| independent:lookup_sum+low | 9934 | 3281 | 6382 | 0 |
| joint:allowed+low | 7642 | 3812 | 5842 | 1478 |
| joint:allowed_burn+low | 8225 | 3818 | 5826 | 1445 |
| joint:allowed_sum+low | 9721 | 3941 | 5692 | 997 |
| joint:lookup+low | 10908 | 3885 | 5765 | 377 |
| joint:lookup_burn+low | 11550 | 3878 | 5757 | 325 |
| joint:lookup_sum+low | 11174 | 3961 | 5687 | 224 |

## Run

- code identity: `32a294d5bf38a060`
- jobs: 20, seconds per job (median): 105
- written 2026-12-26T10:46:45
