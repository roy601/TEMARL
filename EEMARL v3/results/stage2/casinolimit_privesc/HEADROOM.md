# EEMARL v3 Stage 2 decision rules (encoder v3 and count lookups): casinolimit (goal: privesc)

**Development data only.** The select runs of folds CL1, CL4 on the exact bundles the frozen learner cells were scored on (seeds 10-19, 240 bundles each, uniform seed = seed + 5000). No evaluation run was read. Every run was already analysed in earlier studies.

Privileged rules see the simulator's present (the command about to execute, its zone, exposure, goal flags). They are references for what a better-informed team could reach; they are not policies and not proven upper bounds.

best_fixed on these data: **fixed low_network** (highest E1 of the five fixed responses). Best deployable rule: **joint:predicted_sum+low** (highest E1 of every deployable rule; ties: P1, then cost).

## Levels (mean of the development-fold levels)

| Rule | Deployable | E1 | P1 | depth | cost_per_engaged | exposed | cost_per_bundle | useful_high_share | lure_engagements_per_bundle | dead_end_exposures_per_bundle |
|---|---|---|---|---|---|---|---|---|---|---|
| null | yes | 1.833 | 0.007 | 1.835 | 0.000 | 0.352 | 0.000 | - | 0.000 | 0.000 |
| fixed low_network | yes | 18.683 | 0.011 | 7.438 | 0.734 | 0.557 | 41.047 | - | 0.000 | 0.000 |
| fixed high_environment | yes | 3.412 | 0.074 | 3.107 | 10.166 | 0.470 | 104.064 | 0.322 | 0.000 | 0.000 |
| fixed lure_credential | yes | 2.101 | 0.003 | 2.017 | 6.507 | 0.960 | 41.002 | - | 6.303 | 2.506 |
| fixed lure_file | yes | 1.982 | 0.006 | 1.860 | 6.901 | 0.915 | 41.005 | - | 5.947 | 2.350 |
| fixed high_persona | yes | 3.656 | 0.014 | 3.059 | 9.423 | 0.455 | 103.282 | 0.319 | 0.000 | 0.000 |
| independent:allowed | yes | 10.791 | 0.005 | 5.949 | 0.618 | 0.755 | 19.922 | 0.919 | 3.227 | 1.212 |
| independent:lookup | yes | 14.380 | 0.006 | 6.769 | 0.321 | 0.643 | 13.810 | 0.988 | 1.553 | 0.624 |
| independent:lookup_burn | yes | 14.083 | 0.006 | 6.665 | 0.132 | 0.613 | 5.603 | 0.993 | 1.277 | 0.516 |
| independent:lookup_sum | yes | 15.751 | 0.006 | 7.014 | 0.287 | 0.611 | 13.501 | 0.984 | 1.039 | 0.422 |
| independent:lookup2 | yes | 12.092 | 0.005 | 6.227 | 0.434 | 0.698 | 15.703 | 0.943 | 2.484 | 0.947 |
| independent:lookup2_burn | yes | 12.239 | 0.005 | 6.220 | 0.161 | 0.659 | 5.908 | 0.940 | 2.013 | 0.785 |
| independent:lookup2_sum | yes | 14.687 | 0.006 | 6.781 | 0.336 | 0.643 | 14.794 | 0.922 | 1.565 | 0.607 |
| independent:predicted | yes | 15.392 | 0.007 | 6.945 | 0.294 | 0.627 | 13.572 | 0.806 | 1.299 | 0.515 |
| independent:predicted_burn | yes | 15.093 | 0.007 | 6.847 | 0.130 | 0.597 | 5.905 | 0.798 | 0.994 | 0.408 |
| independent:predicted_sum | yes | 16.929 | 0.007 | 7.231 | 0.263 | 0.600 | 13.346 | 0.742 | 0.763 | 0.308 |
| independent:tech | no | 11.896 | 0.014 | 6.457 | 0.585 | 0.819 | 20.716 | 0.944 | 4.213 | 1.616 |
| joint:allowed | yes | 14.831 | 0.059 | 7.091 | 0.768 | 0.591 | 34.091 | 0.429 | 5.852 | 0.145 |
| joint:lookup | yes | 16.725 | 0.034 | 7.318 | 0.458 | 0.562 | 22.826 | 0.235 | 2.647 | 0.057 |
| joint:lookup_burn | yes | 16.070 | 0.034 | 7.184 | 0.194 | 0.548 | 9.306 | 0.259 | 2.248 | 0.053 |
| joint:lookup_sum | yes | 17.341 | 0.018 | 7.380 | 0.410 | 0.550 | 21.193 | 0.222 | 1.849 | 0.017 |
| joint:lookup2 | yes | 15.553 | 0.035 | 7.106 | 0.589 | 0.574 | 27.468 | 0.289 | 4.250 | 0.094 |
| joint:lookup2_burn | yes | 15.014 | 0.035 | 6.991 | 0.258 | 0.560 | 11.594 | 0.374 | 3.628 | 0.091 |
| joint:lookup2_sum | yes | 16.925 | 0.015 | 7.309 | 0.485 | 0.554 | 24.609 | 0.259 | 2.832 | 0.024 |
| joint:predicted | yes | 17.285 | 0.009 | 7.373 | 0.414 | 0.553 | 21.369 | 0.200 | 2.650 | 0.045 |
| joint:predicted_burn | yes | 16.636 | 0.009 | 7.231 | 0.183 | 0.541 | 9.130 | 0.269 | 2.257 | 0.041 |
| joint:predicted_sum | yes | 17.826 | 0.008 | 7.442 | 0.373 | 0.545 | 19.858 | 0.187 | 1.855 | 0.005 |
| joint:tech | no | 19.970 | 0.139 | 8.455 | 0.608 | 0.608 | 36.203 | 0.436 | 9.888 | 0.293 |
| independent:lookup+low | yes | 15.246 | 0.010 | 6.878 | 0.928 | 0.649 | 42.160 | 0.988 | 1.513 | 0.605 |
| independent:lookup_burn+low | yes | 15.854 | 0.010 | 6.970 | 0.876 | 0.636 | 41.376 | - | 1.280 | 0.516 |
| independent:lookup_sum+low | yes | 16.674 | 0.010 | 7.122 | 0.840 | 0.619 | 41.850 | 0.984 | 1.001 | 0.406 |
| independent:lookup2+low | yes | 12.874 | 0.009 | 6.348 | 1.142 | 0.702 | 44.057 | 0.943 | 2.444 | 0.931 |
| independent:lookup2_burn+low | yes | 13.868 | 0.009 | 6.537 | 1.018 | 0.681 | 42.272 | 0.939 | 2.077 | 0.801 |
| independent:lookup2_sum+low | yes | 15.553 | 0.010 | 6.897 | 0.926 | 0.649 | 43.143 | 0.922 | 1.526 | 0.592 |
| independent:predicted+low | yes | 16.307 | 0.011 | 7.050 | 0.858 | 0.633 | 41.929 | 0.806 | 1.249 | 0.494 |
| independent:predicted_burn+low | yes | 16.860 | 0.011 | 7.130 | 0.820 | 0.621 | 41.394 | 0.793 | 1.002 | 0.407 |
| independent:predicted_sum+low | yes | 17.908 | 0.011 | 7.335 | 0.778 | 0.607 | 41.705 | 0.743 | 0.717 | 0.289 |
| joint:lookup+low | yes | 17.737 | 0.038 | 7.410 | 0.929 | 0.575 | 49.235 | 0.235 | 2.493 | 0.055 |
| joint:lookup_burn+low | yes | 17.956 | 0.038 | 7.435 | 0.809 | 0.572 | 43.455 | 0.260 | 2.139 | 0.051 |
| joint:lookup_sum+low | yes | 18.375 | 0.022 | 7.470 | 0.873 | 0.564 | 47.957 | 0.222 | 1.714 | 0.016 |
| joint:lookup2+low | yes | 16.551 | 0.038 | 7.220 | 1.073 | 0.585 | 53.273 | 0.289 | 4.066 | 0.092 |
| joint:lookup2_burn+low | yes | 16.911 | 0.039 | 7.270 | 0.899 | 0.583 | 45.600 | 0.380 | 3.511 | 0.087 |
| joint:lookup2_sum+low | yes | 17.959 | 0.019 | 7.416 | 0.946 | 0.566 | 50.954 | 0.258 | 2.676 | 0.024 |
| joint:predicted+low | yes | 18.260 | 0.013 | 7.482 | 0.879 | 0.566 | 48.072 | 0.200 | 2.471 | 0.043 |
| joint:predicted_burn+low | yes | 18.424 | 0.013 | 7.496 | 0.784 | 0.564 | 43.250 | 0.271 | 2.116 | 0.039 |
| joint:predicted_sum+low | yes | 18.820 | 0.012 | 7.546 | 0.833 | 0.558 | 46.905 | 0.187 | 1.693 | 0.005 |

## Headroom against each comparator (paired by seed on identical bundles)

Gate (provisional, PLAN.md Stage 1): GO if the best rule's gain, with the frozen guard holding, is at least 2 x the frozen minimum (E1 0.5, depth 0.5, P1 0.03, cost per engaged 5% of the comparator).

### against best_fixed (fixed low_network)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 18.683 | 0.500 | joint:tech | +1.287 [1.019, 1.554] | joint:predicted_sum+low | +0.137 [0.078, 0.196] | **GO** |
| P1 | 0.011 | 0.030 | joint:tech | +0.128 [0.120, 0.137] | joint:lookup_burn+low | +0.027 [0.024, 0.029] | **GO** |
| depth | 7.438 | 0.500 | joint:tech | +1.017 [0.961, 1.072] | joint:predicted_sum+low | +0.108 [0.096, 0.120] | **GO** |
| cost_per_engaged | 0.734 | 0.037 | joint:predicted_sum | -0.361 [-0.365, -0.357] | joint:predicted_sum | -0.361 [-0.365, -0.357] | **GO** |

Rules better than best_fixed on every metric by at least its minimum: joint:tech

### against best_deployable (joint:predicted_sum+low)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 18.820 | 0.500 | joint:tech | +1.150 [0.888, 1.412] | fixed low_network | -0.137 [-0.196, -0.078] | **GO** |
| P1 | 0.012 | 0.030 | joint:tech | +0.127 [0.119, 0.136] | joint:lookup_burn+low | +0.026 [0.023, 0.028] | **GO** |
| depth | 7.546 | 0.500 | joint:tech | +0.909 [0.851, 0.966] | joint:predicted_burn+low | -0.050 [-0.065, -0.035] | **NO-GO** |
| cost_per_engaged | 0.833 | 0.042 | joint:tech | -0.225 [-0.233, -0.218] | fixed low_network | -0.099 [-0.102, -0.096] | **GO** |

Rules better than best_deployable on every metric by at least its minimum: joint:tech

## Value of information and of coordination (paired contrasts, mean of fold means)

| Contrast | E1 | P1 | depth | cost_per_engaged |
|---|---|---|---|---|
| independent:lookup - independent:allowed | +3.589 [3.445, 3.733] | +0.001 [0.000, 0.002] | +0.820 [0.776, 0.865] | -0.297 [-0.302, -0.292] |
| independent:tech - independent:lookup | -2.484 [-2.675, -2.293] | +0.008 [0.006, 0.011] | -0.313 [-0.366, -0.259] | +0.263 [0.256, 0.271] |
| independent:lookup_burn - independent:lookup | -0.297 [-0.398, -0.197] | +0.000 [-0.000, 0.001] | -0.104 [-0.127, -0.081] | -0.189 [-0.193, -0.185] |
| independent:lookup_sum - independent:lookup | +1.371 [1.297, 1.446] | +0.000 [-0.000, 0.001] | +0.244 [0.221, 0.267] | -0.035 [-0.037, -0.033] |
| independent:lookup+low - independent:lookup | +0.866 [0.794, 0.938] | +0.004 [0.002, 0.006] | +0.109 [0.089, 0.129] | +0.607 [0.598, 0.615] |
| independent:lookup_sum+low - independent:lookup_sum | +0.922 [0.847, 0.998] | +0.005 [0.003, 0.006] | +0.108 [0.086, 0.129] | +0.554 [0.548, 0.560] |
| independent:lookup2 - independent:lookup | -2.288 [-2.437, -2.139] | -0.000 [-0.001, 0.000] | -0.543 [-0.580, -0.505] | +0.112 [0.107, 0.117] |
| independent:predicted - independent:lookup | +1.012 [0.901, 1.124] | +0.001 [0.001, 0.002] | +0.176 [0.143, 0.208] | -0.027 [-0.030, -0.024] |
| independent:predicted - independent:lookup2 | +3.300 [3.165, 3.436] | +0.002 [0.001, 0.003] | +0.718 [0.682, 0.755] | -0.139 [-0.144, -0.135] |
| independent:tech - independent:predicted | -3.496 [-3.664, -3.328] | +0.007 [0.004, 0.009] | -0.488 [-0.534, -0.442] | +0.291 [0.284, 0.297] |
| independent:lookup2_sum - independent:lookup_sum | -1.065 [-1.181, -0.948] | -0.000 [-0.001, 0.000] | -0.233 [-0.271, -0.196] | +0.050 [0.047, 0.052] |
| independent:predicted_sum - independent:lookup_sum | +1.177 [1.070, 1.285] | +0.001 [0.000, 0.002] | +0.217 [0.193, 0.242] | -0.023 [-0.025, -0.021] |
| independent:predicted_sum - independent:lookup2_sum | +2.242 [2.113, 2.371] | +0.002 [0.001, 0.003] | +0.451 [0.412, 0.490] | -0.073 [-0.076, -0.070] |
| independent:lookup2_burn - independent:lookup_burn | -1.844 [-1.961, -1.727] | -0.000 [-0.001, 0.000] | -0.445 [-0.480, -0.410] | +0.029 [0.028, 0.029] |
| independent:predicted_burn - independent:lookup_burn | +1.010 [0.914, 1.106] | +0.001 [0.001, 0.002] | +0.182 [0.154, 0.210] | -0.002 [-0.002, -0.002] |
| independent:predicted_burn - independent:lookup2_burn | +2.854 [2.745, 2.962] | +0.002 [0.001, 0.003] | +0.627 [0.595, 0.658] | -0.031 [-0.031, -0.030] |
| independent:lookup2+low - independent:lookup+low | -2.372 [-2.523, -2.222] | -0.001 [-0.002, 0.000] | -0.531 [-0.566, -0.495] | +0.215 [0.202, 0.227] |
| independent:predicted+low - independent:lookup+low | +1.061 [0.951, 1.171] | +0.002 [0.000, 0.003] | +0.172 [0.140, 0.203] | -0.070 [-0.078, -0.062] |
| independent:predicted+low - independent:lookup2+low | +3.433 [3.304, 3.563] | +0.002 [0.001, 0.004] | +0.702 [0.667, 0.738] | -0.284 [-0.297, -0.272] |
| independent:lookup2_sum+low - independent:lookup_sum+low | -1.121 [-1.243, -0.999] | -0.000 [-0.001, 0.000] | -0.225 [-0.257, -0.192] | +0.086 [0.079, 0.093] |
| independent:predicted_sum+low - independent:lookup_sum+low | +1.234 [1.128, 1.341] | +0.001 [-0.000, 0.001] | +0.214 [0.192, 0.235] | -0.062 [-0.068, -0.057] |
| independent:predicted_sum+low - independent:lookup2_sum+low | +2.355 [2.228, 2.483] | +0.001 [-0.000, 0.002] | +0.438 [0.404, 0.473] | -0.148 [-0.156, -0.141] |
| independent:lookup2_burn+low - independent:lookup_burn+low | -1.986 [-2.113, -1.858] | -0.001 [-0.002, 0.000] | -0.433 [-0.466, -0.400] | +0.142 [0.134, 0.149] |
| independent:predicted_burn+low - independent:lookup_burn+low | +1.006 [0.892, 1.121] | +0.002 [0.000, 0.003] | +0.161 [0.130, 0.191] | -0.056 [-0.064, -0.049] |
| independent:predicted_burn+low - independent:lookup2_burn+low | +2.992 [2.885, 3.099] | +0.002 [0.001, 0.004] | +0.594 [0.562, 0.625] | -0.198 [-0.205, -0.191] |
| independent:tech - independent:allowed | +1.105 [1.000, 1.211] | +0.009 [0.007, 0.012] | +0.507 [0.470, 0.544] | -0.033 [-0.039, -0.027] |
| joint:lookup - joint:allowed | +1.894 [1.760, 2.028] | -0.025 [-0.029, -0.021] | +0.228 [0.184, 0.272] | -0.310 [-0.316, -0.303] |
| joint:tech - joint:lookup | +3.245 [2.957, 3.533] | +0.105 [0.097, 0.113] | +1.136 [1.076, 1.196] | +0.149 [0.141, 0.157] |
| joint:lookup_burn - joint:lookup | -0.654 [-0.734, -0.575] | +0.000 [-0.001, 0.001] | -0.134 [-0.153, -0.115] | -0.265 [-0.270, -0.259] |
| joint:lookup_sum - joint:lookup | +0.616 [0.524, 0.709] | -0.016 [-0.018, -0.015] | +0.061 [0.038, 0.084] | -0.048 [-0.051, -0.045] |
| joint:lookup+low - joint:lookup | +1.013 [0.924, 1.102] | +0.003 [0.001, 0.005] | +0.091 [0.069, 0.113] | +0.471 [0.464, 0.478] |
| joint:lookup_sum+low - joint:lookup_sum | +1.035 [0.941, 1.128] | +0.004 [0.002, 0.006] | +0.091 [0.067, 0.115] | +0.463 [0.457, 0.468] |
| joint:lookup2 - joint:lookup | -1.171 [-1.293, -1.049] | +0.001 [-0.001, 0.003] | -0.212 [-0.237, -0.188] | +0.131 [0.126, 0.135] |
| joint:predicted - joint:lookup | +0.561 [0.455, 0.667] | -0.026 [-0.028, -0.024] | +0.054 [0.032, 0.077] | -0.045 [-0.048, -0.042] |
| joint:predicted - joint:lookup2 | +1.732 [1.597, 1.867] | -0.026 [-0.028, -0.024] | +0.267 [0.239, 0.295] | -0.175 [-0.179, -0.172] |
| joint:tech - joint:predicted | +2.684 [2.387, 2.981] | +0.131 [0.122, 0.139] | +1.082 [1.022, 1.141] | +0.194 [0.187, 0.202] |
| joint:lookup2_sum - joint:lookup_sum | -0.416 [-0.523, -0.309] | -0.003 [-0.005, -0.001] | -0.071 [-0.093, -0.048] | +0.075 [0.073, 0.078] |
| joint:predicted_sum - joint:lookup_sum | +0.485 [0.421, 0.549] | -0.010 [-0.012, -0.007] | +0.062 [0.047, 0.078] | -0.037 [-0.038, -0.036] |
| joint:predicted_sum - joint:lookup2_sum | +0.901 [0.768, 1.034] | -0.007 [-0.009, -0.005] | +0.133 [0.106, 0.160] | -0.112 [-0.115, -0.109] |
| joint:lookup2_burn - joint:lookup_burn | -1.056 [-1.153, -0.959] | +0.001 [-0.001, 0.003] | -0.193 [-0.221, -0.165] | +0.064 [0.062, 0.066] |
| joint:predicted_burn - joint:lookup_burn | +0.565 [0.473, 0.658] | -0.025 [-0.027, -0.023] | +0.047 [0.024, 0.069] | -0.011 [-0.012, -0.009] |
| joint:predicted_burn - joint:lookup2_burn | +1.621 [1.500, 1.742] | -0.026 [-0.029, -0.024] | +0.240 [0.212, 0.269] | -0.074 [-0.077, -0.072] |
| joint:lookup2+low - joint:lookup+low | -1.186 [-1.320, -1.051] | +0.000 [-0.001, 0.002] | -0.189 [-0.212, -0.166] | +0.144 [0.135, 0.153] |
| joint:predicted+low - joint:lookup+low | +0.522 [0.425, 0.619] | -0.025 [-0.027, -0.022] | +0.072 [0.052, 0.092] | -0.050 [-0.056, -0.044] |
| joint:predicted+low - joint:lookup2+low | +1.708 [1.584, 1.832] | -0.025 [-0.028, -0.023] | +0.261 [0.233, 0.289] | -0.194 [-0.202, -0.186] |
| joint:lookup2_sum+low - joint:lookup_sum+low | -0.416 [-0.535, -0.297] | -0.003 [-0.005, -0.002] | -0.054 [-0.074, -0.034] | +0.073 [0.067, 0.079] |
| joint:predicted_sum+low - joint:lookup_sum+low | +0.444 [0.373, 0.516] | -0.010 [-0.012, -0.008] | +0.075 [0.060, 0.090] | -0.040 [-0.043, -0.037] |
| joint:predicted_sum+low - joint:lookup2_sum+low | +0.860 [0.724, 0.997] | -0.007 [-0.009, -0.005] | +0.129 [0.105, 0.154] | -0.114 [-0.120, -0.107] |
| joint:lookup2_burn+low - joint:lookup_burn+low | -1.046 [-1.165, -0.927] | +0.001 [-0.001, 0.003] | -0.164 [-0.187, -0.141] | +0.090 [0.084, 0.096] |
| joint:predicted_burn+low - joint:lookup_burn+low | +0.468 [0.388, 0.548] | -0.025 [-0.027, -0.022] | +0.061 [0.042, 0.080] | -0.025 [-0.029, -0.022] |
| joint:predicted_burn+low - joint:lookup2_burn+low | +1.513 [1.403, 1.624] | -0.026 [-0.029, -0.023] | +0.225 [0.200, 0.251] | -0.115 [-0.120, -0.110] |
| joint:tech - joint:allowed | +5.139 [4.842, 5.436] | +0.080 [0.071, 0.090] | +1.364 [1.295, 1.433] | -0.160 [-0.170, -0.150] |
| joint:allowed - independent:allowed | +4.040 [3.925, 4.155] | +0.054 [0.051, 0.058] | +1.141 [1.100, 1.183] | +0.150 [0.144, 0.155] |
| joint:lookup - independent:lookup | +2.344 [2.222, 2.467] | +0.029 [0.026, 0.031] | +0.549 [0.521, 0.577] | +0.137 [0.134, 0.140] |
| joint:lookup_burn - independent:lookup_burn | +1.987 [1.868, 2.107] | +0.029 [0.026, 0.031] | +0.519 [0.494, 0.544] | +0.061 [0.059, 0.063] |
| joint:lookup_sum - independent:lookup_sum | +1.589 [1.487, 1.691] | +0.012 [0.009, 0.014] | +0.366 [0.344, 0.388] | +0.124 [0.121, 0.126] |
| joint:lookup2 - independent:lookup2 | +3.461 [3.322, 3.601] | +0.030 [0.027, 0.033] | +0.880 [0.842, 0.917] | +0.155 [0.150, 0.160] |
| joint:lookup2_burn - independent:lookup2_burn | +2.775 [2.659, 2.891] | +0.030 [0.027, 0.033] | +0.771 [0.739, 0.803] | +0.097 [0.094, 0.099] |
| joint:lookup2_sum - independent:lookup2_sum | +2.238 [2.111, 2.365] | +0.009 [0.007, 0.011] | +0.528 [0.497, 0.560] | +0.149 [0.146, 0.152] |
| joint:predicted - independent:predicted | +1.893 [1.779, 2.007] | +0.002 [0.000, 0.003] | +0.428 [0.401, 0.454] | +0.119 [0.116, 0.122] |
| joint:predicted_burn - independent:predicted_burn | +1.543 [1.455, 1.630] | +0.002 [0.001, 0.003] | +0.384 [0.362, 0.407] | +0.053 [0.051, 0.055] |
| joint:predicted_sum - independent:predicted_sum | +0.897 [0.838, 0.956] | +0.001 [0.000, 0.002] | +0.210 [0.196, 0.225] | +0.110 [0.108, 0.112] |
| joint:tech - independent:tech | +8.073 [7.824, 8.323] | +0.126 [0.118, 0.134] | +1.998 [1.948, 2.049] | +0.023 [0.017, 0.029] |

## Burn posterior (deployable, shared decoy logs): calibration under each rule

| Rule | Observations | Exposed share | Brier | Brier of the base rate | ECE |
|---|---|---|---|---|---|
| null | 760431 | 0.324 | 0.1375 | 0.2189 | 0.0035 |
| fixed low_network | 760366 | 0.515 | 0.0282 | 0.2498 | 0.0005 |
| fixed high_environment | 778328 | 0.421 | 0.1057 | 0.2438 | 0.0026 |
| fixed lure_credential | 758451 | 0.926 | 0.0288 | 0.0687 | 0.0005 |
| fixed lure_file | 758845 | 0.919 | 0.0308 | 0.0741 | 0.0005 |
| fixed high_persona | 766390 | 0.417 | 0.0957 | 0.2431 | 0.0030 |
| independent:allowed | 759090 | 0.677 | 0.0262 | 0.2186 | 0.0007 |
| independent:lookup | 759413 | 0.602 | 0.0267 | 0.2397 | 0.0008 |
| independent:lookup_burn | 759454 | 0.574 | 0.0501 | 0.2446 | 0.0014 |
| independent:lookup_sum | 759429 | 0.568 | 0.0273 | 0.2453 | 0.0008 |
| independent:lookup2 | 759237 | 0.654 | 0.0260 | 0.2262 | 0.0008 |
| independent:lookup2_burn | 759240 | 0.618 | 0.0497 | 0.2361 | 0.0021 |
| independent:lookup2_sum | 759404 | 0.597 | 0.0268 | 0.2407 | 0.0007 |
| independent:predicted | 759554 | 0.579 | 0.0267 | 0.2437 | 0.0007 |
| independent:predicted_burn | 759594 | 0.552 | 0.0497 | 0.2473 | 0.0015 |
| independent:predicted_sum | 759583 | 0.540 | 0.0278 | 0.2484 | 0.0006 |
| independent:tech | 762591 | 0.726 | 0.0217 | 0.1989 | 0.0006 |
| joint:allowed | 767461 | 0.544 | 0.0305 | 0.2481 | 0.0033 |
| joint:lookup | 761270 | 0.524 | 0.0293 | 0.2494 | 0.0015 |
| joint:lookup_burn | 761362 | 0.511 | 0.0492 | 0.2499 | 0.0027 |
| joint:lookup_sum | 760457 | 0.513 | 0.0290 | 0.2498 | 0.0010 |
| joint:lookup2 | 762741 | 0.538 | 0.0302 | 0.2486 | 0.0024 |
| joint:lookup2_burn | 762701 | 0.525 | 0.0502 | 0.2494 | 0.0044 |
| joint:lookup2_sum | 761189 | 0.517 | 0.0294 | 0.2497 | 0.0014 |
| joint:predicted | 760802 | 0.517 | 0.0286 | 0.2497 | 0.0012 |
| joint:predicted_burn | 760631 | 0.504 | 0.0482 | 0.2500 | 0.0024 |
| joint:predicted_sum | 760470 | 0.506 | 0.0285 | 0.2500 | 0.0006 |
| joint:tech | 791393 | 0.534 | 0.0258 | 0.2488 | 0.0047 |
| independent:lookup+low | 759877 | 0.607 | 0.0254 | 0.2385 | 0.0006 |
| independent:lookup_burn+low | 759906 | 0.593 | 0.0258 | 0.2414 | 0.0006 |
| independent:lookup_sum+low | 759914 | 0.575 | 0.0260 | 0.2444 | 0.0005 |
| independent:lookup2+low | 759674 | 0.658 | 0.0250 | 0.2252 | 0.0008 |
| independent:lookup2_burn+low | 759697 | 0.636 | 0.0250 | 0.2314 | 0.0009 |
| independent:lookup2_sum+low | 759869 | 0.602 | 0.0255 | 0.2396 | 0.0006 |
| independent:predicted+low | 760047 | 0.586 | 0.0253 | 0.2426 | 0.0006 |
| independent:predicted_burn+low | 760062 | 0.572 | 0.0260 | 0.2448 | 0.0004 |
| independent:predicted_sum+low | 760090 | 0.548 | 0.0262 | 0.2477 | 0.0004 |
| joint:lookup+low | 761690 | 0.535 | 0.0278 | 0.2488 | 0.0014 |
| joint:lookup_burn+low | 761812 | 0.532 | 0.0277 | 0.2490 | 0.0013 |
| joint:lookup_sum+low | 760941 | 0.524 | 0.0274 | 0.2494 | 0.0008 |
| joint:lookup2+low | 762959 | 0.548 | 0.0287 | 0.2477 | 0.0021 |
| joint:lookup2_burn+low | 762941 | 0.545 | 0.0284 | 0.2480 | 0.0021 |
| joint:lookup2_sum+low | 761524 | 0.528 | 0.0277 | 0.2492 | 0.0010 |
| joint:predicted+low | 761183 | 0.528 | 0.0273 | 0.2492 | 0.0011 |
| joint:predicted_burn+low | 761037 | 0.526 | 0.0274 | 0.2493 | 0.0012 |
| joint:predicted_sum+low | 760915 | 0.517 | 0.0270 | 0.2497 | 0.0004 |

## Goal commands of eligible attacks (in the target zone, as recorded)

| Rule | engaged | missed_unexposed | missed_exposed | redirected_away |
|---|---|---|---|---|
| null | 205 | 3889 | 2900 | 0 |
| fixed low_network | 263 | 2369 | 4395 | 0 |
| fixed high_environment | 2377 | 2535 | 3797 | 0 |
| fixed lure_credential | 42 | 357 | 6464 | 0 |
| fixed lure_file | 98 | 897 | 5902 | 0 |
| fixed high_persona | 684 | 3075 | 3664 | 0 |
| independent:allowed | 131 | 1281 | 5527 | 0 |
| independent:lookup | 167 | 1836 | 4966 | 0 |
| independent:lookup_burn | 176 | 2007 | 4794 | 0 |
| independent:lookup_sum | 173 | 2004 | 4795 | 0 |
| independent:lookup2 | 181 | 1598 | 5207 | 1 |
| independent:lookup2_burn | 191 | 1785 | 5019 | 0 |
| independent:lookup2_sum | 187 | 1869 | 4933 | 2 |
| independent:predicted | 185 | 1942 | 4850 | 0 |
| independent:predicted_burn | 190 | 2134 | 4657 | 0 |
| independent:predicted_sum | 192 | 2053 | 4738 | 0 |
| independent:tech | 663 | 596 | 6148 | 23 |
| joint:allowed | 634 | 1933 | 4506 | 315 |
| joint:lookup | 200 | 2248 | 4367 | 201 |
| joint:lookup_burn | 197 | 2330 | 4285 | 208 |
| joint:lookup_sum | 217 | 2398 | 4323 | 91 |
| joint:lookup2 | 268 | 2153 | 4455 | 277 |
| joint:lookup2_burn | 266 | 2246 | 4360 | 279 |
| joint:lookup2_sum | 257 | 2387 | 4353 | 113 |
| joint:predicted | 255 | 2448 | 4332 | 76 |
| joint:predicted_burn | 254 | 2531 | 4247 | 54 |
| joint:predicted_sum | 246 | 2506 | 4278 | 52 |
| joint:tech | 2349 | 1212 | 4658 | 863 |
| independent:lookup+low | 214 | 1753 | 5021 | 0 |
| independent:lookup_burn+low | 219 | 1797 | 4977 | 0 |
| independent:lookup_sum+low | 222 | 1905 | 4863 | 0 |
| independent:lookup2+low | 227 | 1548 | 5231 | 1 |
| independent:lookup2_burn+low | 236 | 1616 | 5164 | 0 |
| independent:lookup2_sum+low | 236 | 1791 | 4980 | 1 |
| independent:predicted+low | 235 | 1864 | 4899 | 0 |
| independent:predicted_burn+low | 239 | 1919 | 4844 | 0 |
| independent:predicted_sum+low | 243 | 1952 | 4811 | 0 |
| joint:lookup+low | 240 | 2102 | 4490 | 199 |
| joint:lookup_burn+low | 240 | 2107 | 4485 | 207 |
| joint:lookup_sum+low | 264 | 2244 | 4448 | 90 |
| joint:lookup2+low | 304 | 2023 | 4564 | 263 |
| joint:lookup2_burn+low | 301 | 2031 | 4553 | 266 |
| joint:lookup2_sum+low | 304 | 2244 | 4468 | 101 |
| joint:predicted+low | 298 | 2300 | 4452 | 66 |
| joint:predicted_burn+low | 294 | 2308 | 4444 | 53 |
| joint:predicted_sum+low | 294 | 2347 | 4410 | 44 |

Encoder v3 weights used (sha256 of the arrays): CL1 `a8af1e3711b3`, CL4 `238a2952bd35`

## Run

- code identity: `9796bf9671d7217c`
- jobs: 20, seconds per job (median): 125
- written 2026-12-26T13:32:03
