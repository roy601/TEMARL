# EEMARL v3 Stage 2 decision rules (encoder v3 and count lookups): camlds (goal: camlds)

**Development data only.** The select runs of folds MF1, MF4 on the exact bundles the frozen learner cells were scored on (seeds 10-19, 240 bundles each, uniform seed = seed + 5000). No evaluation run was read. Every run was already analysed in earlier studies.

Privileged rules see the simulator's present (the command about to execute, its zone, exposure, goal flags). They are references for what a better-informed team could reach; they are not policies and not proven upper bounds.

best_fixed on these data: **fixed high_environment** (highest E1 of the five fixed responses). Best deployable rule: **joint:predicted+low** (highest E1 of every deployable rule; ties: P1, then cost).

## Levels (mean of the development-fold levels)

| Rule | Deployable | E1 | P1 | depth | cost_per_engaged | exposed | cost_per_bundle | useful_high_share | lure_engagements_per_bundle | dead_end_exposures_per_bundle |
|---|---|---|---|---|---|---|---|---|---|---|
| null | yes | 0.781 | 0.000 | 1.025 | 0.000 | 0.146 | 0.000 | - | 0.000 | 0.000 |
| fixed low_network | yes | 3.553 | 0.000 | 5.947 | 1.066 | 0.313 | 11.387 | - | 0.000 | 0.000 |
| fixed high_environment | yes | 4.635 | 0.004 | 3.346 | 2.054 | 0.222 | 28.610 | 0.408 | 0.000 | 0.000 |
| fixed lure_credential | yes | 1.816 | 0.001 | 2.898 | 2.083 | 0.826 | 11.366 | - | 5.449 | 2.172 |
| fixed lure_file | yes | 1.890 | 0.005 | 3.104 | 2.016 | 0.867 | 11.452 | - | 5.669 | 2.239 |
| fixed high_persona | yes | 3.989 | 0.015 | 3.539 | 2.466 | 0.287 | 29.007 | 0.408 | 0.000 | 0.000 |
| independent:allowed | yes | 6.928 | 0.024 | 3.875 | 0.801 | 0.376 | 16.507 | 0.987 | 1.627 | 0.420 |
| independent:lookup | yes | 8.294 | 0.188 | 4.681 | 0.802 | 0.345 | 19.977 | 0.988 | 1.236 | 0.258 |
| independent:lookup_burn | yes | 8.348 | 0.187 | 4.583 | 0.693 | 0.356 | 17.374 | 0.988 | 1.283 | 0.299 |
| independent:lookup_sum | yes | 8.092 | 0.187 | 4.737 | 0.807 | 0.371 | 19.613 | 0.988 | 1.534 | 0.370 |
| independent:lookup2 | yes | 8.311 | 0.179 | 4.987 | 0.755 | 0.431 | 18.836 | 0.980 | 2.397 | 0.588 |
| independent:lookup2_burn | yes | 8.344 | 0.166 | 4.780 | 0.625 | 0.449 | 15.698 | 0.983 | 2.332 | 0.643 |
| independent:lookup2_sum | yes | 8.055 | 0.168 | 5.015 | 0.761 | 0.464 | 18.414 | 0.979 | 2.803 | 0.718 |
| independent:predicted | yes | 9.066 | 0.213 | 7.570 | 0.683 | 0.422 | 18.570 | 0.986 | 2.235 | 0.477 |
| independent:predicted_burn | yes | 8.948 | 0.216 | 7.270 | 0.555 | 0.459 | 14.881 | 0.988 | 2.249 | 0.614 |
| independent:predicted_sum | yes | 8.836 | 0.194 | 7.629 | 0.681 | 0.450 | 18.061 | 0.985 | 2.470 | 0.576 |
| independent:tech | no | 10.726 | 0.230 | 8.273 | 0.575 | 0.567 | 18.516 | 0.987 | 4.077 | 0.964 |
| joint:allowed | yes | 7.560 | 0.025 | 4.595 | 0.817 | 0.281 | 18.401 | 0.895 | 1.858 | 0.018 |
| joint:lookup | yes | 9.019 | 0.185 | 5.343 | 0.770 | 0.285 | 20.879 | 0.965 | 1.803 | 0.011 |
| joint:lookup_burn | yes | 8.952 | 0.185 | 5.144 | 0.699 | 0.286 | 18.798 | 0.959 | 1.780 | 0.013 |
| joint:lookup_sum | yes | 8.964 | 0.187 | 5.531 | 0.768 | 0.289 | 20.691 | 0.956 | 2.294 | 0.028 |
| joint:lookup2 | yes | 9.644 | 0.210 | 6.217 | 0.712 | 0.287 | 20.616 | 0.912 | 3.139 | 0.015 |
| joint:lookup2_burn | yes | 9.447 | 0.198 | 5.861 | 0.656 | 0.284 | 18.622 | 0.905 | 2.999 | 0.016 |
| joint:lookup2_sum | yes | 9.624 | 0.200 | 6.434 | 0.706 | 0.292 | 20.396 | 0.898 | 3.936 | 0.039 |
| joint:predicted | yes | 10.378 | 0.273 | 8.227 | 0.657 | 0.330 | 20.482 | 0.908 | 3.113 | 0.023 |
| joint:predicted_burn | yes | 10.089 | 0.253 | 7.980 | 0.597 | 0.323 | 18.038 | 0.895 | 2.989 | 0.024 |
| joint:predicted_sum | yes | 10.202 | 0.251 | 8.390 | 0.656 | 0.339 | 20.090 | 0.897 | 3.469 | 0.056 |
| joint:tech | no | 12.764 | 0.316 | 9.852 | 0.552 | 0.349 | 21.155 | 0.868 | 6.474 | 0.106 |
| independent:lookup+low | yes | 8.646 | 0.187 | 4.957 | 1.065 | 0.359 | 27.692 | 0.988 | 1.188 | 0.245 |
| independent:lookup_burn+low | yes | 8.966 | 0.199 | 5.071 | 0.965 | 0.379 | 25.987 | 0.988 | 1.232 | 0.286 |
| independent:lookup_sum+low | yes | 8.424 | 0.186 | 4.989 | 1.080 | 0.383 | 27.334 | 0.988 | 1.474 | 0.352 |
| independent:lookup2+low | yes | 8.631 | 0.178 | 5.244 | 1.024 | 0.445 | 26.530 | 0.980 | 2.320 | 0.569 |
| independent:lookup2_burn+low | yes | 8.944 | 0.180 | 5.269 | 0.909 | 0.472 | 24.451 | 0.983 | 2.278 | 0.624 |
| independent:lookup2_sum+low | yes | 8.351 | 0.167 | 5.241 | 1.041 | 0.476 | 26.108 | 0.979 | 2.715 | 0.693 |
| independent:predicted+low | yes | 9.459 | 0.214 | 7.870 | 0.926 | 0.436 | 26.305 | 0.985 | 2.149 | 0.458 |
| independent:predicted_burn+low | yes | 9.622 | 0.231 | 7.798 | 0.827 | 0.484 | 23.870 | 0.988 | 2.225 | 0.599 |
| independent:predicted_sum+low | yes | 9.205 | 0.194 | 7.893 | 0.933 | 0.463 | 25.783 | 0.985 | 2.374 | 0.553 |
| joint:lookup+low | yes | 9.370 | 0.184 | 5.625 | 1.012 | 0.304 | 28.495 | 0.965 | 1.741 | 0.011 |
| joint:lookup_burn+low | yes | 9.507 | 0.197 | 5.608 | 0.945 | 0.308 | 26.994 | 0.959 | 1.710 | 0.012 |
| joint:lookup_sum+low | yes | 9.306 | 0.185 | 5.804 | 1.010 | 0.307 | 28.252 | 0.956 | 2.218 | 0.026 |
| joint:lookup2+low | yes | 10.034 | 0.207 | 6.480 | 0.934 | 0.310 | 28.159 | 0.912 | 3.021 | 0.015 |
| joint:lookup2_burn+low | yes | 10.066 | 0.211 | 6.319 | 0.882 | 0.314 | 26.668 | 0.907 | 2.881 | 0.016 |
| joint:lookup2_sum+low | yes | 10.005 | 0.198 | 6.684 | 0.927 | 0.314 | 27.862 | 0.898 | 3.782 | 0.038 |
| joint:predicted+low | yes | 10.903 | 0.272 | 8.605 | 0.854 | 0.352 | 27.965 | 0.909 | 2.990 | 0.022 |
| joint:predicted_burn+low | yes | 10.896 | 0.266 | 8.595 | 0.801 | 0.354 | 26.190 | 0.897 | 2.957 | 0.023 |
| joint:predicted_sum+low | yes | 10.697 | 0.249 | 8.727 | 0.856 | 0.361 | 27.506 | 0.898 | 3.320 | 0.051 |
| learner IPPO_CF_strict C10 | yes | 10.715 | 0.345 | 8.076 | 0.810 | 0.421 | 26.085 | 0.826 | 4.411 | 0.263 |
| learner MAPPO_CF_silent C10 | yes | 11.051 | 0.376 | 8.840 | 0.714 | 0.364 | 23.695 | 0.854 | 3.848 | 0.074 |
| learner strict_IPPO C00 | yes | 10.541 | 0.313 | 6.949 | 0.713 | 0.359 | 22.660 | 0.963 | 1.917 | 0.084 |

## Headroom against each comparator (paired by seed on identical bundles)

Gate (provisional, PLAN.md Stage 1): GO if the best rule's gain, with the frozen guard holding, is at least 2 x the frozen minimum (E1 0.5, depth 0.5, P1 0.03, cost per engaged 5% of the comparator).

### against best_fixed (fixed high_environment)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 4.635 | 0.500 | joint:tech | +8.129 [7.980, 8.278] | joint:predicted+low | +6.268 [6.110, 6.425] | **GO** |
| P1 | 0.004 | 0.030 | joint:tech | +0.312 [0.301, 0.323] | joint:predicted | +0.269 [0.258, 0.280] | **GO** |
| depth | 3.346 | 0.500 | joint:tech | +6.506 [6.408, 6.604] | joint:predicted_sum+low | +5.381 [5.306, 5.456] | **GO** |
| cost_per_engaged | 2.054 | 0.103 | joint:tech | -1.502 [-1.520, -1.484] | independent:predicted_burn | -1.499 [-1.520, -1.477] | **GO** |

Rules better than best_fixed on every metric by at least its minimum: joint:tech, joint:predicted+low (deployable), joint:predicted_burn+low (deployable), independent:tech, joint:predicted_sum+low (deployable), joint:predicted (deployable), joint:predicted_sum (deployable), joint:predicted_burn (deployable)

### against best_deployable (joint:predicted+low)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 10.903 | 0.500 | joint:tech | +1.862 [1.698, 2.025] | joint:predicted_burn+low | -0.007 [-0.077, 0.063] | **GO** |
| P1 | 0.272 | 0.030 | joint:tech | +0.044 [0.036, 0.051] | joint:predicted | +0.001 [-0.002, 0.003] | **NO-GO** |
| depth | 8.605 | 0.500 | joint:tech | +1.247 [1.142, 1.351] | joint:predicted_burn+low | -0.011 [-0.055, 0.034] | **GO** |
| cost_per_engaged | 0.854 | 0.043 | joint:tech | -0.302 [-0.311, -0.294] | joint:predicted | -0.197 [-0.202, -0.192] | **GO** |

Rules better than best_deployable on every metric by at least its minimum: joint:tech

### against IPPO_CF_strict C10

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 10.715 | 0.500 | - | - | - | - | **NO-GO** |
| P1 | 0.345 | 0.030 | joint:tech | -0.030 [-0.047, -0.013] | joint:predicted | -0.073 [-0.089, -0.057] | **NO-GO** |
| depth | 8.076 | 0.500 | - | - | - | - | **NO-GO** |
| cost_per_engaged | 0.810 | 0.040 | joint:tech | -0.258 [-0.298, -0.218] | joint:predicted_sum | -0.154 [-0.194, -0.113] | **GO** |

Rules better than IPPO_CF_strict C10 on every metric by at least its minimum: **none**

### against MAPPO_CF_silent C10

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 11.051 | 0.500 | - | - | - | - | **NO-GO** |
| P1 | 0.376 | 0.030 | joint:tech | -0.060 [-0.075, -0.045] | joint:predicted+low | -0.104 [-0.117, -0.090] | **NO-GO** |
| depth | 8.840 | 0.500 | - | - | - | - | **NO-GO** |
| cost_per_engaged | 0.714 | 0.036 | joint:tech | -0.162 [-0.202, -0.123] | joint:predicted_burn+low | +0.087 [0.048, 0.127] | **GO** |

Rules better than MAPPO_CF_silent C10 on every metric by at least its minimum: **none**

### against strict_IPPO C00

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 10.541 | 0.500 | joint:tech | +2.224 [2.028, 2.419] | - | - | **GO** |
| P1 | 0.313 | 0.030 | joint:tech | +0.002 [-0.019, 0.024] | joint:predicted | -0.041 [-0.065, -0.016] | **NO-GO** |
| depth | 6.949 | 0.500 | joint:tech | +2.903 [2.432, 3.374] | - | - | **GO** |
| cost_per_engaged | 0.713 | 0.036 | joint:tech | -0.161 [-0.217, -0.105] | joint:predicted_burn | -0.116 [-0.174, -0.058] | **GO** |

Rules better than strict_IPPO C00 on every metric by at least its minimum: **none**

## Value of information and of coordination (paired contrasts, mean of fold means)

| Contrast | E1 | P1 | depth | cost_per_engaged |
|---|---|---|---|---|
| independent:lookup - independent:allowed | +1.366 [1.319, 1.414] | +0.165 [0.155, 0.174] | +0.807 [0.778, 0.835] | +0.000 [-0.004, 0.005] |
| independent:tech - independent:lookup | +2.432 [2.283, 2.580] | +0.041 [0.033, 0.050] | +3.591 [3.490, 3.692] | -0.227 [-0.235, -0.219] |
| independent:lookup_burn - independent:lookup | +0.053 [-0.005, 0.112] | -0.002 [-0.007, 0.004] | -0.098 [-0.127, -0.069] | -0.108 [-0.117, -0.100] |
| independent:lookup_sum - independent:lookup | -0.202 [-0.222, -0.182] | -0.002 [-0.003, -0.000] | +0.055 [0.031, 0.080] | +0.005 [0.003, 0.007] |
| independent:lookup+low - independent:lookup | +0.352 [0.292, 0.413] | -0.001 [-0.004, 0.001] | +0.276 [0.249, 0.303] | +0.264 [0.257, 0.271] |
| independent:lookup_sum+low - independent:lookup_sum | +0.332 [0.273, 0.390] | -0.001 [-0.004, 0.001] | +0.252 [0.226, 0.278] | +0.273 [0.266, 0.280] |
| independent:lookup2 - independent:lookup | +0.017 [-0.070, 0.104] | -0.009 [-0.014, -0.004] | +0.306 [0.258, 0.353] | -0.047 [-0.055, -0.039] |
| independent:predicted - independent:lookup | +0.771 [0.625, 0.918] | +0.025 [0.019, 0.031] | +2.888 [2.817, 2.959] | -0.119 [-0.129, -0.109] |
| independent:predicted - independent:lookup2 | +0.755 [0.594, 0.916] | +0.034 [0.026, 0.042] | +2.583 [2.501, 2.664] | -0.072 [-0.084, -0.060] |
| independent:tech - independent:predicted | +1.660 [1.482, 1.839] | +0.017 [0.008, 0.025] | +0.703 [0.601, 0.805] | -0.108 [-0.118, -0.097] |
| independent:lookup2_sum - independent:lookup_sum | -0.038 [-0.129, 0.053] | -0.019 [-0.025, -0.013] | +0.279 [0.232, 0.326] | -0.046 [-0.054, -0.037] |
| independent:predicted_sum - independent:lookup_sum | +0.744 [0.609, 0.879] | +0.007 [0.002, 0.012] | +2.893 [2.831, 2.954] | -0.126 [-0.136, -0.115] |
| independent:predicted_sum - independent:lookup2_sum | +0.782 [0.629, 0.934] | +0.026 [0.019, 0.032] | +2.614 [2.535, 2.693] | -0.080 [-0.093, -0.067] |
| independent:lookup2_burn - independent:lookup_burn | -0.004 [-0.078, 0.070] | -0.021 [-0.026, -0.016] | +0.196 [0.149, 0.244] | -0.069 [-0.071, -0.066] |
| independent:predicted_burn - independent:lookup_burn | +0.601 [0.437, 0.764] | +0.029 [0.022, 0.037] | +2.687 [2.595, 2.779] | -0.138 [-0.141, -0.135] |
| independent:predicted_burn - independent:lookup2_burn | +0.604 [0.441, 0.768] | +0.050 [0.044, 0.057] | +2.491 [2.393, 2.588] | -0.070 [-0.073, -0.067] |
| independent:lookup2+low - independent:lookup+low | -0.015 [-0.096, 0.065] | -0.009 [-0.014, -0.005] | +0.286 [0.239, 0.334] | -0.042 [-0.052, -0.032] |
| independent:predicted+low - independent:lookup+low | +0.812 [0.662, 0.962] | +0.027 [0.020, 0.033] | +2.913 [2.835, 2.991] | -0.139 [-0.153, -0.126] |
| independent:predicted+low - independent:lookup2+low | +0.828 [0.666, 0.989] | +0.036 [0.028, 0.044] | +2.626 [2.539, 2.714] | -0.097 [-0.113, -0.081] |
| independent:lookup2_sum+low - independent:lookup_sum+low | -0.073 [-0.156, 0.011] | -0.018 [-0.024, -0.013] | +0.252 [0.204, 0.300] | -0.039 [-0.049, -0.028] |
| independent:predicted_sum+low - independent:lookup_sum+low | +0.781 [0.644, 0.918] | +0.008 [0.003, 0.013] | +2.905 [2.836, 2.974] | -0.147 [-0.160, -0.133] |
| independent:predicted_sum+low - independent:lookup2_sum+low | +0.854 [0.699, 1.008] | +0.027 [0.020, 0.033] | +2.652 [2.569, 2.736] | -0.108 [-0.125, -0.091] |
| independent:lookup2_burn+low - independent:lookup_burn+low | -0.022 [-0.105, 0.061] | -0.019 [-0.025, -0.013] | +0.197 [0.145, 0.250] | -0.056 [-0.061, -0.050] |
| independent:predicted_burn+low - independent:lookup_burn+low | +0.656 [0.501, 0.811] | +0.032 [0.024, 0.039] | +2.727 [2.619, 2.835] | -0.138 [-0.146, -0.130] |
| independent:predicted_burn+low - independent:lookup2_burn+low | +0.678 [0.511, 0.845] | +0.051 [0.043, 0.059] | +2.530 [2.416, 2.643] | -0.082 [-0.092, -0.073] |
| independent:tech - independent:allowed | +3.798 [3.648, 3.949] | +0.206 [0.196, 0.217] | +4.398 [4.291, 4.505] | -0.226 [-0.234, -0.218] |
| joint:lookup - joint:allowed | +1.459 [1.417, 1.501] | +0.161 [0.151, 0.170] | +0.748 [0.720, 0.776] | -0.047 [-0.050, -0.043] |
| joint:tech - joint:lookup | +3.745 [3.633, 3.857] | +0.130 [0.122, 0.139] | +4.509 [4.418, 4.600] | -0.218 [-0.224, -0.213] |
| joint:lookup_burn - joint:lookup | -0.068 [-0.127, -0.008] | -0.000 [-0.005, 0.005] | -0.200 [-0.232, -0.167] | -0.071 [-0.079, -0.064] |
| joint:lookup_sum - joint:lookup | -0.055 [-0.076, -0.035] | +0.002 [-0.001, 0.005] | +0.188 [0.162, 0.213] | -0.002 [-0.004, -0.001] |
| joint:lookup+low - joint:lookup | +0.351 [0.285, 0.416] | -0.002 [-0.004, 0.001] | +0.281 [0.251, 0.311] | +0.241 [0.235, 0.248] |
| joint:lookup_sum+low - joint:lookup_sum | +0.342 [0.275, 0.409] | -0.002 [-0.004, -0.000] | +0.273 [0.241, 0.304] | +0.242 [0.235, 0.249] |
| joint:lookup2 - joint:lookup | +0.625 [0.576, 0.673] | +0.025 [0.021, 0.028] | +0.873 [0.837, 0.910] | -0.059 [-0.061, -0.056] |
| joint:predicted - joint:lookup | +1.359 [1.251, 1.467] | +0.087 [0.078, 0.096] | +2.884 [2.803, 2.965] | -0.113 [-0.119, -0.106] |
| joint:predicted - joint:lookup2 | +0.734 [0.613, 0.855] | +0.063 [0.053, 0.072] | +2.010 [1.913, 2.108] | -0.054 [-0.061, -0.047] |
| joint:tech - joint:predicted | +2.386 [2.235, 2.538] | +0.043 [0.035, 0.051] | +1.625 [1.521, 1.729] | -0.106 [-0.112, -0.099] |
| joint:lookup2_sum - joint:lookup_sum | +0.660 [0.612, 0.708] | +0.013 [0.009, 0.017] | +0.902 [0.871, 0.934] | -0.062 [-0.065, -0.060] |
| joint:predicted_sum - joint:lookup_sum | +1.238 [1.124, 1.352] | +0.064 [0.054, 0.074] | +2.858 [2.787, 2.930] | -0.112 [-0.119, -0.105] |
| joint:predicted_sum - joint:lookup2_sum | +0.578 [0.462, 0.693] | +0.050 [0.041, 0.060] | +1.956 [1.869, 2.043] | -0.050 [-0.056, -0.043] |
| joint:lookup2_burn - joint:lookup_burn | +0.495 [0.430, 0.559] | +0.013 [0.005, 0.021] | +0.717 [0.663, 0.772] | -0.043 [-0.045, -0.040] |
| joint:predicted_burn - joint:lookup_burn | +1.137 [1.026, 1.248] | +0.068 [0.060, 0.077] | +2.837 [2.760, 2.913] | -0.102 [-0.105, -0.099] |
| joint:predicted_burn - joint:lookup2_burn | +0.642 [0.531, 0.753] | +0.055 [0.046, 0.064] | +2.119 [2.045, 2.193] | -0.060 [-0.062, -0.057] |
| joint:lookup2+low - joint:lookup+low | +0.664 [0.611, 0.716] | +0.023 [0.020, 0.027] | +0.856 [0.810, 0.902] | -0.078 [-0.082, -0.074] |
| joint:predicted+low - joint:lookup+low | +1.533 [1.407, 1.658] | +0.088 [0.079, 0.098] | +2.981 [2.889, 3.073] | -0.157 [-0.167, -0.148] |
| joint:predicted+low - joint:lookup2+low | +0.869 [0.734, 1.004] | +0.065 [0.055, 0.074] | +2.125 [2.023, 2.227] | -0.080 [-0.090, -0.070] |
| joint:lookup2_sum+low - joint:lookup_sum+low | +0.699 [0.647, 0.751] | +0.013 [0.009, 0.017] | +0.880 [0.838, 0.922] | -0.083 [-0.087, -0.079] |
| joint:predicted_sum+low - joint:lookup_sum+low | +1.391 [1.278, 1.504] | +0.064 [0.054, 0.074] | +2.923 [2.844, 3.001] | -0.154 [-0.162, -0.145] |
| joint:predicted_sum+low - joint:lookup2_sum+low | +0.692 [0.574, 0.810] | +0.051 [0.042, 0.060] | +2.043 [1.956, 2.129] | -0.071 [-0.080, -0.062] |
| joint:lookup2_burn+low - joint:lookup_burn+low | +0.559 [0.500, 0.617] | +0.014 [0.009, 0.019] | +0.710 [0.654, 0.767] | -0.063 [-0.066, -0.060] |
| joint:predicted_burn+low - joint:lookup_burn+low | +1.389 [1.275, 1.502] | +0.070 [0.061, 0.079] | +2.986 [2.899, 3.074] | -0.143 [-0.149, -0.138] |
| joint:predicted_burn+low - joint:lookup2_burn+low | +0.830 [0.717, 0.943] | +0.056 [0.047, 0.065] | +2.276 [2.189, 2.363] | -0.080 [-0.086, -0.075] |
| joint:tech - joint:allowed | +5.204 [5.091, 5.318] | +0.291 [0.278, 0.303] | +5.257 [5.164, 5.350] | -0.265 [-0.270, -0.260] |
| joint:allowed - independent:allowed | +0.633 [0.590, 0.675] | +0.001 [-0.001, 0.003] | +0.720 [0.697, 0.744] | +0.016 [0.010, 0.021] |
| joint:lookup - independent:lookup | +0.725 [0.676, 0.774] | -0.003 [-0.007, 0.001] | +0.662 [0.640, 0.684] | -0.031 [-0.035, -0.028] |
| joint:lookup_burn - independent:lookup_burn | +0.604 [0.563, 0.645] | -0.002 [-0.005, 0.002] | +0.560 [0.524, 0.597] | +0.005 [0.004, 0.007] |
| joint:lookup_sum - independent:lookup_sum | +0.871 [0.820, 0.923] | +0.000 [-0.005, 0.005] | +0.795 [0.761, 0.829] | -0.039 [-0.043, -0.035] |
| joint:lookup2 - independent:lookup2 | +1.333 [1.252, 1.414] | +0.030 [0.025, 0.035] | +1.230 [1.168, 1.292] | -0.043 [-0.050, -0.036] |
| joint:lookup2_burn - independent:lookup2_burn | +1.103 [1.027, 1.178] | +0.033 [0.025, 0.040] | +1.081 [1.013, 1.150] | +0.031 [0.029, 0.033] |
| joint:lookup2_sum - independent:lookup2_sum | +1.569 [1.481, 1.658] | +0.032 [0.027, 0.037] | +1.418 [1.352, 1.485] | -0.055 [-0.063, -0.048] |
| joint:predicted - independent:predicted | +1.312 [1.221, 1.403] | +0.059 [0.052, 0.067] | +0.658 [0.605, 0.711] | -0.025 [-0.031, -0.019] |
| joint:predicted_burn - independent:predicted_burn | +1.140 [1.029, 1.251] | +0.037 [0.031, 0.043] | +0.710 [0.645, 0.775] | +0.042 [0.039, 0.044] |
| joint:predicted_sum - independent:predicted_sum | +1.366 [1.274, 1.457] | +0.057 [0.050, 0.064] | +0.760 [0.706, 0.814] | -0.025 [-0.032, -0.018] |
| joint:tech - independent:tech | +2.038 [1.939, 2.137] | +0.086 [0.079, 0.092] | +1.579 [1.503, 1.655] | -0.023 [-0.029, -0.018] |

## Burn posterior (deployable, shared decoy logs): calibration under each rule

| Rule | Observations | Exposed share | Brier | Brier of the base rate | ECE |
|---|---|---|---|---|---|
| null | 245449 | 0.082 | 0.0625 | 0.0749 | 0.0033 |
| fixed low_network | 246600 | 0.219 | 0.0887 | 0.1709 | 0.0046 |
| fixed high_environment | 247976 | 0.116 | 0.0518 | 0.1026 | 0.0012 |
| fixed lure_credential | 245437 | 0.645 | 0.1048 | 0.2291 | 0.0022 |
| fixed lure_file | 248605 | 0.487 | 0.1180 | 0.2498 | 0.0051 |
| fixed high_persona | 252395 | 0.145 | 0.0722 | 0.1237 | 0.0037 |
| independent:allowed | 249495 | 0.217 | 0.0441 | 0.1701 | 0.0032 |
| independent:lookup | 268832 | 0.173 | 0.0478 | 0.1434 | 0.0038 |
| independent:lookup_burn | 270379 | 0.181 | 0.0668 | 0.1480 | 0.0052 |
| independent:lookup_sum | 268038 | 0.190 | 0.0489 | 0.1542 | 0.0040 |
| independent:lookup2 | 269318 | 0.227 | 0.0465 | 0.1754 | 0.0031 |
| independent:lookup2_burn | 269977 | 0.234 | 0.0675 | 0.1794 | 0.0054 |
| independent:lookup2_sum | 267954 | 0.249 | 0.0480 | 0.1871 | 0.0034 |
| independent:predicted | 279693 | 0.221 | 0.0394 | 0.1722 | 0.0028 |
| independent:predicted_burn | 280793 | 0.239 | 0.0596 | 0.1820 | 0.0046 |
| independent:predicted_sum | 277139 | 0.234 | 0.0421 | 0.1793 | 0.0026 |
| independent:tech | 283513 | 0.260 | 0.0414 | 0.1926 | 0.0014 |
| joint:allowed | 249952 | 0.154 | 0.0413 | 0.1303 | 0.0031 |
| joint:lookup | 268826 | 0.137 | 0.0427 | 0.1181 | 0.0026 |
| joint:lookup_burn | 270217 | 0.136 | 0.0585 | 0.1177 | 0.0029 |
| joint:lookup_sum | 268042 | 0.139 | 0.0433 | 0.1198 | 0.0022 |
| joint:lookup2 | 272722 | 0.134 | 0.0415 | 0.1162 | 0.0032 |
| joint:lookup2_burn | 272445 | 0.134 | 0.0570 | 0.1160 | 0.0036 |
| joint:lookup2_sum | 271676 | 0.138 | 0.0421 | 0.1193 | 0.0026 |
| joint:predicted | 289514 | 0.141 | 0.0385 | 0.1214 | 0.0022 |
| joint:predicted_burn | 287082 | 0.142 | 0.0554 | 0.1222 | 0.0030 |
| joint:predicted_sum | 286595 | 0.145 | 0.0405 | 0.1243 | 0.0016 |
| joint:tech | 295123 | 0.138 | 0.0362 | 0.1190 | 0.0019 |
| independent:lookup+low | 268609 | 0.192 | 0.0449 | 0.1550 | 0.0027 |
| independent:lookup_burn+low | 271828 | 0.201 | 0.0540 | 0.1604 | 0.0034 |
| independent:lookup_sum+low | 267814 | 0.208 | 0.0456 | 0.1648 | 0.0029 |
| independent:lookup2+low | 269067 | 0.244 | 0.0450 | 0.1846 | 0.0027 |
| independent:lookup2_burn+low | 271630 | 0.253 | 0.0558 | 0.1890 | 0.0033 |
| independent:lookup2_sum+low | 267736 | 0.266 | 0.0461 | 0.1950 | 0.0028 |
| independent:predicted+low | 279179 | 0.238 | 0.0407 | 0.1816 | 0.0019 |
| independent:predicted_burn+low | 282676 | 0.257 | 0.0493 | 0.1910 | 0.0028 |
| independent:predicted_sum+low | 276662 | 0.251 | 0.0431 | 0.1882 | 0.0017 |
| joint:lookup+low | 268582 | 0.158 | 0.0427 | 0.1330 | 0.0020 |
| joint:lookup_burn+low | 271584 | 0.158 | 0.0519 | 0.1331 | 0.0028 |
| joint:lookup_sum+low | 267792 | 0.160 | 0.0431 | 0.1347 | 0.0015 |
| joint:lookup2+low | 272328 | 0.158 | 0.0423 | 0.1329 | 0.0026 |
| joint:lookup2_burn+low | 274006 | 0.159 | 0.0515 | 0.1339 | 0.0029 |
| joint:lookup2_sum+low | 271271 | 0.162 | 0.0425 | 0.1357 | 0.0021 |
| joint:predicted+low | 288749 | 0.163 | 0.0403 | 0.1366 | 0.0008 |
| joint:predicted_burn+low | 288702 | 0.166 | 0.0481 | 0.1387 | 0.0018 |
| joint:predicted_sum+low | 285884 | 0.168 | 0.0420 | 0.1395 | 0.0009 |

## Goal commands of eligible attacks (in the target zone, as recorded)

| Rule | engaged | missed_unexposed | missed_exposed | redirected_away |
|---|---|---|---|---|
| null | 593 | 12297 | 2102 | 0 |
| fixed low_network | 1445 | 9892 | 4501 | 0 |
| fixed high_environment | 2350 | 11173 | 3176 | 0 |
| fixed lure_credential | 465 | 2500 | 11889 | 0 |
| fixed lure_file | 2579 | 1897 | 12438 | 0 |
| fixed high_persona | 4774 | 10071 | 4106 | 0 |
| independent:allowed | 2673 | 8704 | 5356 | 57 |
| independent:lookup | 16113 | 6894 | 4792 | 178 |
| independent:lookup_burn | 15876 | 6802 | 4909 | 150 |
| independent:lookup_sum | 15517 | 6544 | 5164 | 136 |
| independent:lookup2 | 15238 | 5935 | 5881 | 152 |
| independent:lookup2_burn | 14203 | 5941 | 6073 | 106 |
| independent:lookup2_sum | 14484 | 5617 | 6363 | 137 |
| independent:predicted | 19381 | 5720 | 5607 | 501 |
| independent:predicted_burn | 18842 | 5253 | 6034 | 341 |
| independent:predicted_sum | 17716 | 5587 | 6024 | 460 |
| independent:tech | 18390 | 3583 | 7506 | 2073 |
| joint:allowed | 2828 | 10020 | 4024 | 279 |
| joint:lookup | 15625 | 7781 | 3951 | 777 |
| joint:lookup_burn | 15602 | 7798 | 3936 | 682 |
| joint:lookup_sum | 15114 | 7701 | 4005 | 866 |
| joint:lookup2 | 16859 | 7430 | 3949 | 1074 |
| joint:lookup2_burn | 16241 | 7651 | 3895 | 878 |
| joint:lookup2_sum | 16243 | 7495 | 4021 | 1210 |
| joint:predicted | 21963 | 6007 | 4467 | 3148 |
| joint:predicted_burn | 20763 | 6387 | 4365 | 2410 |
| joint:predicted_sum | 20046 | 6184 | 4606 | 3005 |
| joint:tech | 21894 | 5142 | 4714 | 8016 |
| independent:lookup+low | 15949 | 6713 | 4989 | 166 |
| independent:lookup_burn+low | 16711 | 6313 | 5221 | 145 |
| independent:lookup_sum+low | 15345 | 6390 | 5338 | 123 |
| independent:lookup2+low | 15057 | 5756 | 6080 | 143 |
| independent:lookup2_burn+low | 15277 | 5428 | 6379 | 108 |
| independent:lookup2_sum+low | 14318 | 5464 | 6530 | 125 |
| independent:predicted+low | 19074 | 5508 | 5811 | 477 |
| independent:predicted_burn+low | 19859 | 4707 | 6368 | 387 |
| independent:predicted_sum+low | 17440 | 5394 | 6213 | 433 |
| joint:lookup+low | 15419 | 7541 | 4214 | 769 |
| joint:lookup_burn+low | 16408 | 7321 | 4249 | 656 |
| joint:lookup_sum+low | 14887 | 7471 | 4267 | 852 |
| joint:lookup2+low | 16548 | 7139 | 4279 | 1048 |
| joint:lookup2_burn+low | 17027 | 7059 | 4308 | 845 |
| joint:lookup2_sum+low | 15922 | 7207 | 4345 | 1145 |
| joint:predicted+low | 21609 | 5720 | 4764 | 2957 |
| joint:predicted_burn+low | 21579 | 5773 | 4790 | 2390 |
| joint:predicted_sum+low | 19722 | 5915 | 4905 | 2826 |

Encoder v3 weights used (sha256 of the arrays): MF1 `269097d26044`, MF4 `029aaf06e88e`

## Run

- code identity: `df04252766e3c90a`
- jobs: 20, seconds per job (median): 29
- written 2026-12-26T11:45:29
