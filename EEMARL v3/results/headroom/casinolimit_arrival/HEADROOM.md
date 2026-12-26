# EEMARL v3 Stage 1 headroom: casinolimit (goal: arrival)

**Development data only.** The select runs of folds CL1, CL4 on the exact bundles the frozen learner cells were scored on (seeds 10-19, 240 bundles each, uniform seed = seed + 5000). No evaluation run was read. Every run was already analysed in earlier studies.

Privileged rules see the simulator's present (the command about to execute, its zone, exposure, goal flags). They are references for what a better-informed team could reach; they are not policies and not proven upper bounds.

best_fixed on these data: **fixed low_network** (highest E1 of the five fixed responses). Best deployable rule: **fixed low_network** (highest E1 of every deployable rule; ties: P1, then cost).

## Levels (mean of the development-fold levels)

| Rule | Deployable | E1 | P1 | depth | cost_per_engaged | exposed | cost_per_bundle | useful_high_share | lure_engagements_per_bundle | dead_end_exposures_per_bundle |
|---|---|---|---|---|---|---|---|---|---|---|
| null | yes | 1.565 | 0.033 | 1.587 | 0.000 | 0.300 | 0.000 | - | 0.000 | 0.000 |
| fixed low_network | yes | 19.023 | 0.239 | 7.402 | 0.718 | 0.569 | 40.792 | - | 0.000 | 0.000 |
| fixed high_environment | yes | 2.879 | 0.079 | 2.655 | 10.973 | 0.400 | 94.731 | 0.297 | 0.000 | 0.000 |
| fixed lure_credential | yes | 2.062 | 0.011 | 1.994 | 5.976 | 0.943 | 37.014 | - | 6.188 | 2.458 |
| fixed lure_file | yes | 1.944 | 0.022 | 1.825 | 6.362 | 0.897 | 37.101 | - | 5.832 | 2.305 |
| fixed high_persona | yes | 3.203 | 0.080 | 2.700 | 9.824 | 0.398 | 94.564 | 0.300 | 0.000 | 0.000 |
| present low_network | yes | 15.789 | 0.041 | 6.938 | 0.230 | 0.481 | 10.852 | - | 0.000 | 0.000 |
| present high_environment | yes | 3.658 | 0.034 | 3.153 | 4.880 | 0.450 | 53.708 | 0.888 | 0.000 | 0.000 |
| present lure_credential | yes | 2.058 | 0.005 | 1.989 | 1.714 | 0.938 | 10.598 | - | 6.150 | 2.444 |
| present lure_file | yes | 1.924 | 0.008 | 1.809 | 1.843 | 0.885 | 10.624 | - | 5.733 | 2.264 |
| present high_persona | yes | 4.095 | 0.029 | 3.026 | 4.369 | 0.443 | 53.758 | 0.887 | 0.000 | 0.000 |
| independent:allowed | yes | 9.911 | 0.023 | 5.662 | 0.575 | 0.686 | 17.056 | 0.931 | 2.862 | 1.084 |
| independent:allowed_burn | yes | 10.074 | 0.019 | 5.677 | 0.213 | 0.643 | 6.439 | 0.971 | 2.386 | 0.935 |
| independent:allowed_sum | yes | 12.283 | 0.030 | 6.272 | 0.409 | 0.622 | 15.056 | 0.900 | 1.995 | 0.768 |
| independent:lookup | yes | 12.705 | 0.029 | 6.351 | 0.309 | 0.581 | 11.711 | 0.998 | 1.452 | 0.585 |
| independent:lookup_burn | yes | 12.381 | 0.024 | 6.242 | 0.130 | 0.551 | 4.844 | 0.999 | 1.210 | 0.492 |
| independent:lookup_sum | yes | 13.807 | 0.032 | 6.559 | 0.278 | 0.549 | 11.473 | 0.998 | 0.988 | 0.405 |
| independent:zone | no | 10.534 | 0.086 | 5.852 | 0.568 | 0.717 | 17.887 | 1.000 | 2.984 | 1.139 |
| independent:tech | no | 11.290 | 0.017 | 6.284 | 0.514 | 0.753 | 17.303 | 0.939 | 3.806 | 1.469 |
| independent:current | no | 12.210 | 0.153 | 6.591 | 0.523 | 0.839 | 18.997 | 1.000 | 4.483 | 1.690 |
| independent:current_burn | no | 13.474 | 0.159 | 6.928 | 0.158 | 0.824 | 6.394 | 1.000 | 4.162 | 1.615 |
| independent:current_goal | no | 15.597 | 0.242 | 7.473 | 0.379 | 0.776 | 17.688 | 1.000 | 3.437 | 1.267 |
| independent:current_goal_burn | no | 15.756 | 0.228 | 7.526 | 0.139 | 0.783 | 6.555 | 1.000 | 3.503 | 1.320 |
| joint:allowed | yes | 14.052 | 0.163 | 6.876 | 0.762 | 0.560 | 32.251 | 0.435 | 5.370 | 0.127 |
| joint:allowed_burn | yes | 13.708 | 0.157 | 6.783 | 0.349 | 0.542 | 14.365 | 0.534 | 4.693 | 0.125 |
| joint:allowed_sum | yes | 15.319 | 0.119 | 7.058 | 0.612 | 0.522 | 28.158 | 0.369 | 4.089 | 0.054 |
| joint:lookup | yes | 14.840 | 0.072 | 6.859 | 0.473 | 0.505 | 20.857 | 0.233 | 2.584 | 0.051 |
| joint:lookup_burn | yes | 14.245 | 0.065 | 6.726 | 0.201 | 0.489 | 8.541 | 0.241 | 2.214 | 0.048 |
| joint:lookup_sum | yes | 15.349 | 0.058 | 6.905 | 0.425 | 0.492 | 19.425 | 0.220 | 1.885 | 0.014 |
| joint:zone | no | 15.062 | 0.205 | 7.027 | 0.734 | 0.589 | 33.177 | 0.417 | 6.223 | 0.136 |
| joint:tech | no | 20.229 | 0.324 | 8.487 | 0.597 | 0.608 | 36.254 | 0.422 | 10.242 | 0.290 |
| joint:current | no | 22.742 | 0.415 | 9.002 | 0.550 | 0.652 | 37.479 | 0.414 | 12.834 | 0.348 |
| joint:current_burn | no | 23.789 | 0.423 | 9.168 | 0.248 | 0.645 | 17.675 | 0.516 | 12.701 | 0.338 |
| joint:current_goal | no | 24.545 | 0.430 | 9.272 | 0.460 | 0.622 | 33.844 | 0.358 | 10.727 | 0.161 |
| joint:current_goal_burn | no | 25.343 | 0.438 | 9.429 | 0.221 | 0.617 | 16.814 | 0.476 | 11.450 | 0.152 |
| independent:allowed+low | yes | 11.518 | 0.136 | 6.034 | 1.332 | 0.753 | 45.802 | 0.929 | 3.122 | 1.179 |
| independent:allowed_burn+low | yes | 12.596 | 0.147 | 6.288 | 1.115 | 0.733 | 41.971 | 0.965 | 2.717 | 1.055 |
| independent:allowed_sum+low | yes | 14.526 | 0.169 | 6.737 | 1.013 | 0.701 | 44.036 | 0.896 | 2.240 | 0.850 |
| independent:lookup+low | yes | 15.215 | 0.174 | 6.812 | 0.899 | 0.653 | 40.694 | 0.990 | 1.550 | 0.622 |
| independent:lookup_burn+low | yes | 15.848 | 0.184 | 6.908 | 0.850 | 0.642 | 40.062 | - | 1.330 | 0.539 |
| independent:lookup_sum+low | yes | 16.623 | 0.192 | 7.054 | 0.817 | 0.625 | 40.524 | 0.987 | 1.060 | 0.432 |
| joint:allowed+low | yes | 15.820 | 0.242 | 7.203 | 1.245 | 0.605 | 59.089 | 0.434 | 5.532 | 0.136 |
| joint:allowed_burn+low | yes | 16.452 | 0.248 | 7.320 | 0.991 | 0.600 | 48.925 | 0.537 | 5.035 | 0.133 |
| joint:allowed_sum+low | yes | 17.919 | 0.252 | 7.527 | 1.038 | 0.589 | 55.754 | 0.367 | 4.272 | 0.063 |
| joint:lookup+low | yes | 18.013 | 0.243 | 7.368 | 0.911 | 0.584 | 48.842 | 0.229 | 2.623 | 0.055 |
| joint:lookup_burn+low | yes | 18.257 | 0.248 | 7.397 | 0.792 | 0.582 | 43.107 | 0.243 | 2.272 | 0.051 |
| joint:lookup_sum+low | yes | 18.615 | 0.235 | 7.420 | 0.859 | 0.573 | 47.656 | 0.214 | 1.874 | 0.016 |

## Headroom against each comparator (paired by seed on identical bundles)

Gate (provisional, PLAN.md Stage 1): GO if the best rule's gain, with the frozen guard holding, is at least 2 x the frozen minimum (E1 0.5, depth 0.5, P1 0.03, cost per engaged 5% of the comparator).

### against best_fixed (fixed low_network)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 19.023 | 0.500 | joint:current_goal_burn | +6.320 [6.083, 6.557] | joint:lookup_sum+low | -0.408 [-0.493, -0.323] | **GO** |
| P1 | 0.239 | 0.030 | joint:current_goal_burn | +0.199 [0.188, 0.209] | joint:lookup_burn+low | +0.009 [0.006, 0.013] | **GO** |
| depth | 7.402 | 0.500 | joint:current_goal_burn | +2.027 [1.972, 2.081] | joint:allowed_sum+low | +0.125 [0.086, 0.163] | **GO** |
| cost_per_engaged | 0.718 | 0.036 | joint:current_goal_burn | -0.497 [-0.504, -0.491] | joint:lookup_burn+low | +0.074 [0.068, 0.080] | **GO** |

Rules better than best_fixed on every metric by at least its minimum: joint:current_goal_burn, joint:current_goal, joint:current_burn, joint:current, joint:tech

### against best_deployable (fixed low_network)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 19.023 | 0.500 | joint:current_goal_burn | +6.320 [6.083, 6.557] | joint:lookup_sum+low | -0.408 [-0.493, -0.323] | **GO** |
| P1 | 0.239 | 0.030 | joint:current_goal_burn | +0.199 [0.188, 0.209] | joint:lookup_burn+low | +0.009 [0.006, 0.013] | **GO** |
| depth | 7.402 | 0.500 | joint:current_goal_burn | +2.027 [1.972, 2.081] | joint:allowed_sum+low | +0.125 [0.086, 0.163] | **GO** |
| cost_per_engaged | 0.718 | 0.036 | joint:current_goal_burn | -0.497 [-0.504, -0.491] | joint:lookup_burn+low | +0.074 [0.068, 0.080] | **GO** |

Rules better than best_deployable on every metric by at least its minimum: joint:current_goal_burn, joint:current_goal, joint:current_burn, joint:current, joint:tech

## Value of information and of coordination (paired contrasts, mean of fold means)

| Contrast | E1 | P1 | depth | cost_per_engaged |
|---|---|---|---|---|
| independent:lookup - independent:allowed | +2.794 [2.667, 2.921] | +0.006 [0.001, 0.010] | +0.689 [0.653, 0.725] | -0.267 [-0.271, -0.263] |
| independent:tech - independent:lookup | -1.415 [-1.610, -1.221] | -0.012 [-0.015, -0.008] | -0.067 [-0.122, -0.012] | +0.205 [0.198, 0.213] |
| independent:lookup_burn - independent:lookup | -0.324 [-0.419, -0.229] | -0.005 [-0.006, -0.003] | -0.109 [-0.129, -0.089] | -0.178 [-0.183, -0.174] |
| independent:allowed_sum - independent:allowed | +2.372 [2.259, 2.485] | +0.007 [0.002, 0.011] | +0.610 [0.583, 0.638] | -0.166 [-0.170, -0.161] |
| independent:lookup_sum - independent:lookup | +1.102 [1.040, 1.165] | +0.003 [0.002, 0.005] | +0.208 [0.189, 0.228] | -0.031 [-0.032, -0.029] |
| independent:allowed+low - independent:allowed | +1.607 [1.492, 1.723] | +0.112 [0.106, 0.118] | +0.372 [0.345, 0.398] | +0.757 [0.744, 0.770] |
| independent:lookup+low - independent:lookup | +2.510 [2.387, 2.634] | +0.145 [0.139, 0.151] | +0.461 [0.433, 0.490] | +0.590 [0.583, 0.598] |
| independent:lookup_sum+low - independent:lookup_sum | +2.816 [2.697, 2.934] | +0.160 [0.153, 0.166] | +0.495 [0.466, 0.524] | +0.539 [0.534, 0.545] |
| independent:zone - independent:allowed | +0.623 [0.520, 0.726] | +0.062 [0.057, 0.068] | +0.190 [0.160, 0.220] | -0.007 [-0.012, -0.002] |
| independent:tech - independent:allowed | +1.379 [1.233, 1.525] | -0.006 [-0.010, -0.003] | +0.622 [0.575, 0.670] | -0.061 [-0.069, -0.053] |
| independent:current - independent:allowed | +2.299 [2.156, 2.442] | +0.129 [0.123, 0.135] | +0.929 [0.875, 0.982] | -0.053 [-0.061, -0.044] |
| independent:allowed_burn - independent:allowed | +0.163 [0.067, 0.260] | -0.005 [-0.007, -0.002] | +0.015 [-0.012, 0.042] | -0.362 [-0.368, -0.356] |
| independent:current_burn - independent:current | +1.264 [1.148, 1.381] | +0.006 [0.002, 0.009] | +0.337 [0.302, 0.372] | -0.364 [-0.371, -0.358] |
| independent:current_goal - independent:current | +3.387 [3.224, 3.550] | +0.089 [0.082, 0.096] | +0.882 [0.836, 0.928] | -0.143 [-0.149, -0.138] |
| independent:current_goal_burn - independent:current_goal | +0.159 [0.065, 0.253] | -0.014 [-0.018, -0.010] | +0.053 [0.029, 0.077] | -0.241 [-0.245, -0.236] |
| joint:lookup - joint:allowed | +0.788 [0.625, 0.951] | -0.091 [-0.099, -0.083] | -0.017 [-0.061, 0.027] | -0.289 [-0.296, -0.283] |
| joint:tech - joint:lookup | +5.388 [5.089, 5.687] | +0.252 [0.243, 0.262] | +1.628 [1.564, 1.693] | +0.125 [0.118, 0.131] |
| joint:lookup_burn - joint:lookup | -0.595 [-0.672, -0.518] | -0.007 [-0.009, -0.004] | -0.133 [-0.148, -0.118] | -0.272 [-0.279, -0.265] |
| joint:allowed_sum - joint:allowed | +1.266 [1.168, 1.365] | -0.044 [-0.049, -0.038] | +0.182 [0.155, 0.210] | -0.151 [-0.154, -0.147] |
| joint:lookup_sum - joint:lookup | +0.509 [0.419, 0.598] | -0.014 [-0.017, -0.011] | +0.046 [0.022, 0.070] | -0.048 [-0.051, -0.044] |
| joint:allowed+low - joint:allowed | +1.768 [1.640, 1.896] | +0.079 [0.073, 0.084] | +0.327 [0.300, 0.354] | +0.482 [0.472, 0.493] |
| joint:lookup+low - joint:lookup | +3.173 [3.017, 3.328] | +0.171 [0.165, 0.177] | +0.509 [0.479, 0.539] | +0.438 [0.429, 0.448] |
| joint:lookup_sum+low - joint:lookup_sum | +3.266 [3.134, 3.398] | +0.176 [0.169, 0.183] | +0.516 [0.486, 0.545] | +0.434 [0.427, 0.441] |
| joint:zone - joint:allowed | +1.009 [0.915, 1.104] | +0.042 [0.035, 0.049] | +0.151 [0.126, 0.177] | -0.028 [-0.032, -0.024] |
| joint:tech - joint:allowed | +6.176 [5.871, 6.481] | +0.162 [0.152, 0.171] | +1.611 [1.543, 1.679] | -0.165 [-0.172, -0.158] |
| joint:current - joint:allowed | +8.690 [8.439, 8.940] | +0.252 [0.242, 0.261] | +2.126 [2.068, 2.184] | -0.212 [-0.220, -0.204] |
| joint:allowed_burn - joint:allowed | -0.345 [-0.431, -0.259] | -0.006 [-0.009, -0.003] | -0.093 [-0.115, -0.071] | -0.413 [-0.421, -0.406] |
| joint:current_burn - joint:current | +1.047 [0.895, 1.198] | +0.009 [0.005, 0.012] | +0.166 [0.139, 0.194] | -0.302 [-0.307, -0.297] |
| joint:current_goal - joint:current | +1.803 [1.552, 2.055] | +0.016 [0.009, 0.022] | +0.271 [0.233, 0.308] | -0.090 [-0.095, -0.084] |
| joint:current_goal_burn - joint:current_goal | +0.798 [0.663, 0.933] | +0.007 [0.005, 0.010] | +0.157 [0.133, 0.180] | -0.239 [-0.244, -0.234] |
| joint:allowed - independent:allowed | +4.142 [4.034, 4.250] | +0.140 [0.134, 0.145] | +1.214 [1.170, 1.257] | +0.187 [0.181, 0.193] |
| joint:allowed_burn - independent:allowed_burn | +3.633 [3.503, 3.764] | +0.138 [0.132, 0.145] | +1.106 [1.053, 1.158] | +0.136 [0.132, 0.139] |
| joint:allowed_sum - independent:allowed_sum | +3.036 [2.930, 3.141] | +0.089 [0.083, 0.095] | +0.786 [0.749, 0.822] | +0.202 [0.198, 0.206] |
| joint:lookup - independent:lookup | +2.135 [2.014, 2.257] | +0.043 [0.039, 0.047] | +0.508 [0.481, 0.534] | +0.164 [0.161, 0.167] |
| joint:lookup_burn - independent:lookup_burn | +1.864 [1.746, 1.982] | +0.041 [0.037, 0.045] | +0.484 [0.460, 0.508] | +0.070 [0.068, 0.073] |
| joint:lookup_sum - independent:lookup_sum | +1.542 [1.451, 1.633] | +0.026 [0.023, 0.029] | +0.346 [0.324, 0.367] | +0.147 [0.145, 0.149] |
| joint:zone - independent:zone | +4.528 [4.390, 4.665] | +0.119 [0.114, 0.125] | +1.175 [1.136, 1.214] | +0.166 [0.159, 0.173] |
| joint:tech - independent:tech | +8.939 [8.634, 9.243] | +0.307 [0.299, 0.316] | +2.203 [2.133, 2.273] | +0.083 [0.076, 0.091] |
| joint:current - independent:current | +10.532 [10.322, 10.743] | +0.262 [0.252, 0.271] | +2.411 [2.348, 2.473] | +0.027 [0.021, 0.033] |
| joint:current_burn - independent:current_burn | +10.315 [10.126, 10.503] | +0.265 [0.255, 0.274] | +2.240 [2.182, 2.298] | +0.089 [0.088, 0.091] |
| joint:current_goal - independent:current_goal | +8.948 [8.693, 9.203] | +0.188 [0.181, 0.196] | +1.799 [1.750, 1.848] | +0.081 [0.076, 0.085] |
| joint:current_goal_burn - independent:current_goal_burn | +9.587 [9.325, 9.850] | +0.210 [0.203, 0.217] | +1.903 [1.846, 1.960] | +0.082 [0.081, 0.084] |

## Burn posterior (deployable, shared decoy logs): calibration under each rule

| Rule | Observations | Exposed share | Brier | Brier of the base rate | ECE |
|---|---|---|---|---|---|
| null | 640701 | 0.317 | 0.1315 | 0.2165 | 0.0025 |
| fixed low_network | 735426 | 0.488 | 0.0294 | 0.2499 | 0.0006 |
| fixed high_environment | 651185 | 0.417 | 0.0999 | 0.2431 | 0.0024 |
| fixed lure_credential | 630454 | 0.913 | 0.0335 | 0.0793 | 0.0006 |
| fixed lure_file | 634538 | 0.908 | 0.0356 | 0.0837 | 0.0006 |
| fixed high_persona | 657371 | 0.409 | 0.0908 | 0.2417 | 0.0028 |
| present low_network | 642579 | 0.486 | 0.0316 | 0.2498 | 0.0008 |
| present high_environment | 638148 | 0.484 | 0.0909 | 0.2497 | 0.0025 |
| present lure_credential | 627774 | 0.912 | 0.0340 | 0.0804 | 0.0007 |
| present lure_file | 629222 | 0.905 | 0.0360 | 0.0860 | 0.0007 |
| present high_persona | 638752 | 0.470 | 0.0808 | 0.2491 | 0.0024 |
| independent:allowed | 636155 | 0.646 | 0.0283 | 0.2288 | 0.0008 |
| independent:allowed_burn | 634083 | 0.611 | 0.0521 | 0.2376 | 0.0011 |
| independent:allowed_sum | 638569 | 0.599 | 0.0272 | 0.2401 | 0.0008 |
| independent:lookup | 637764 | 0.583 | 0.0280 | 0.2432 | 0.0008 |
| independent:lookup_burn | 635768 | 0.557 | 0.0509 | 0.2467 | 0.0016 |
| independent:lookup_sum | 639391 | 0.552 | 0.0284 | 0.2473 | 0.0008 |
| independent:zone | 665466 | 0.654 | 0.0265 | 0.2263 | 0.0006 |
| independent:tech | 632802 | 0.691 | 0.0234 | 0.2135 | 0.0006 |
| independent:current | 687939 | 0.705 | 0.0213 | 0.2080 | 0.0004 |
| independent:current_burn | 690394 | 0.687 | 0.1111 | 0.2152 | 0.1388 |
| independent:current_goal | 726872 | 0.643 | 0.0218 | 0.2295 | 0.0002 |
| independent:current_goal_burn | 721533 | 0.646 | 0.1205 | 0.2286 | 0.1470 |
| joint:allowed | 700901 | 0.520 | 0.0319 | 0.2496 | 0.0030 |
| joint:allowed_burn | 698916 | 0.507 | 0.0525 | 0.2499 | 0.0046 |
| joint:allowed_sum | 679435 | 0.503 | 0.0299 | 0.2500 | 0.0015 |
| joint:lookup | 652243 | 0.505 | 0.0304 | 0.2500 | 0.0015 |
| joint:lookup_burn | 649644 | 0.493 | 0.0504 | 0.2500 | 0.0018 |
| joint:lookup_sum | 650021 | 0.494 | 0.0299 | 0.2500 | 0.0011 |
| joint:zone | 723172 | 0.528 | 0.0308 | 0.2492 | 0.0024 |
| joint:tech | 767869 | 0.514 | 0.0264 | 0.2498 | 0.0043 |
| joint:current | 797932 | 0.520 | 0.0246 | 0.2496 | 0.0045 |
| joint:current_burn | 801608 | 0.513 | 0.1707 | 0.2498 | 0.1776 |
| joint:current_goal | 803409 | 0.489 | 0.0242 | 0.2499 | 0.0019 |
| joint:current_goal_burn | 807083 | 0.484 | 0.1695 | 0.2498 | 0.1733 |
| independent:allowed+low | 691075 | 0.650 | 0.0272 | 0.2275 | 0.0008 |
| independent:allowed_burn+low | 694910 | 0.629 | 0.0269 | 0.2332 | 0.0008 |
| independent:allowed_sum+low | 706403 | 0.600 | 0.0263 | 0.2399 | 0.0004 |
| independent:lookup+low | 707263 | 0.580 | 0.0270 | 0.2436 | 0.0005 |
| independent:lookup_burn+low | 710820 | 0.566 | 0.0273 | 0.2456 | 0.0007 |
| independent:lookup_sum+low | 715175 | 0.551 | 0.0273 | 0.2474 | 0.0005 |
| joint:allowed+low | 737638 | 0.529 | 0.0309 | 0.2492 | 0.0029 |
| joint:allowed_burn+low | 740155 | 0.523 | 0.0303 | 0.2495 | 0.0027 |
| joint:allowed_sum+low | 741415 | 0.508 | 0.0291 | 0.2499 | 0.0012 |
| joint:lookup+low | 731031 | 0.508 | 0.0291 | 0.2499 | 0.0013 |
| joint:lookup_burn+low | 732504 | 0.505 | 0.0290 | 0.2500 | 0.0012 |
| joint:lookup_sum+low | 731321 | 0.498 | 0.0287 | 0.2500 | 0.0008 |

## Goal commands of eligible attacks (in the target zone, as recorded)

| Rule | engaged | missed_unexposed | missed_exposed | redirected_away |
|---|---|---|---|---|
| null | 317 | 6078 | 3325 | 0 |
| fixed low_network | 2347 | 2123 | 5250 | 0 |
| fixed high_environment | 757 | 4726 | 4237 | 0 |
| fixed lure_credential | 103 | 607 | 9010 | 0 |
| fixed lure_file | 209 | 1150 | 8361 | 0 |
| fixed high_persona | 790 | 4754 | 4176 | 0 |
| present low_network | 403 | 4182 | 5135 | 0 |
| present high_environment | 325 | 4568 | 4827 | 0 |
| present lure_credential | 44 | 672 | 9004 | 0 |
| present lure_file | 78 | 1331 | 8311 | 0 |
| present high_persona | 281 | 4730 | 4709 | 0 |
| independent:allowed | 229 | 2424 | 7066 | 1 |
| independent:allowed_burn | 184 | 2754 | 6782 | 0 |
| independent:allowed_sum | 296 | 2874 | 6549 | 1 |
| independent:lookup | 285 | 3173 | 6262 | 0 |
| independent:lookup_burn | 237 | 3487 | 5996 | 0 |
| independent:lookup_sum | 319 | 3432 | 5969 | 0 |
| independent:zone | 844 | 1775 | 7100 | 1 |
| independent:tech | 165 | 1626 | 7926 | 3 |
| independent:current | 1474 | 206 | 8018 | 22 |
| independent:current_burn | 1541 | 177 | 7987 | 15 |
| independent:current_goal | 2350 | 270 | 7084 | 16 |
| independent:current_goal_burn | 2213 | 250 | 7238 | 19 |
| joint:allowed | 533 | 2742 | 5406 | 1039 |
| joint:allowed_burn | 483 | 2938 | 5268 | 1031 |
| joint:allowed_sum | 496 | 3346 | 5223 | 655 |
| joint:lookup | 437 | 3750 | 5267 | 266 |
| joint:lookup_burn | 361 | 3946 | 5139 | 274 |
| joint:lookup_sum | 432 | 3966 | 5181 | 141 |
| joint:zone | 997 | 2239 | 5486 | 998 |
| joint:tech | 920 | 1195 | 5376 | 2229 |
| joint:current | 1722 | 220 | 5470 | 2308 |
| joint:current_burn | 1671 | 201 | 5405 | 2443 |
| joint:current_goal | 2716 | 290 | 5245 | 1469 |
| joint:current_goal_burn | 2508 | 279 | 5184 | 1749 |
| independent:allowed+low | 1330 | 1276 | 7112 | 2 |
| independent:allowed_burn+low | 1446 | 1279 | 6994 | 1 |
| independent:allowed_sum+low | 1661 | 1470 | 6588 | 1 |
| independent:lookup+low | 1708 | 1705 | 6307 | 0 |
| independent:lookup_burn+low | 1808 | 1698 | 6214 | 0 |
| independent:lookup_sum+low | 1886 | 1817 | 6017 | 0 |
| joint:allowed+low | 1330 | 1850 | 5523 | 1017 |
| joint:allowed_burn+low | 1379 | 1828 | 5480 | 1033 |
| joint:allowed_sum+low | 1799 | 1926 | 5342 | 653 |
| joint:lookup+low | 2119 | 1936 | 5407 | 258 |
| joint:lookup_burn+low | 2167 | 1910 | 5381 | 262 |
| joint:lookup_sum+low | 2165 | 2099 | 5320 | 136 |

## Run

- code identity: `f19814eb040f7a9f`
- jobs: 20, seconds per job (median): 107
- written 2026-12-26T10:30:00
