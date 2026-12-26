# EEMARL v3 Stage 2 decision rules (encoder v3 and count lookups): camlds (goal: camlds)

**Development data only.** The select runs of folds MF1, MF4 on the exact bundles the frozen learner cells were scored on (seeds 10-19, 240 bundles each, uniform seed = seed + 5000). No evaluation run was read. Every run was already analysed in earlier studies.

Privileged rules see the simulator's present (the command about to execute, its zone, exposure, goal flags). They are references for what a better-informed team could reach; they are not policies and not proven upper bounds.

best_fixed on these data: **fixed high_environment** (highest E1 of the five fixed responses). Best deployable rule: **joint:predicted_burn+low** (highest E1 of every deployable rule; ties: P1, then cost).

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
| independent:predicted | yes | 9.763 | 0.209 | 7.690 | 0.631 | 0.474 | 18.475 | 0.984 | 2.882 | 0.623 |
| independent:predicted_burn | yes | 9.533 | 0.195 | 7.306 | 0.532 | 0.491 | 15.198 | 0.987 | 2.722 | 0.693 |
| independent:predicted_sum | yes | 9.438 | 0.189 | 7.777 | 0.631 | 0.485 | 17.852 | 0.983 | 3.161 | 0.676 |
| independent:tech | no | 10.726 | 0.230 | 8.273 | 0.575 | 0.567 | 18.516 | 0.987 | 4.077 | 0.964 |
| joint:allowed | yes | 7.560 | 0.025 | 4.595 | 0.817 | 0.281 | 18.401 | 0.895 | 1.858 | 0.018 |
| joint:lookup | yes | 9.019 | 0.185 | 5.343 | 0.770 | 0.285 | 20.879 | 0.965 | 1.803 | 0.011 |
| joint:lookup_burn | yes | 8.952 | 0.185 | 5.144 | 0.699 | 0.286 | 18.798 | 0.959 | 1.780 | 0.013 |
| joint:lookup_sum | yes | 8.964 | 0.187 | 5.531 | 0.768 | 0.289 | 20.691 | 0.956 | 2.294 | 0.028 |
| joint:lookup2 | yes | 9.644 | 0.210 | 6.217 | 0.712 | 0.287 | 20.616 | 0.912 | 3.139 | 0.015 |
| joint:lookup2_burn | yes | 9.447 | 0.198 | 5.861 | 0.656 | 0.284 | 18.622 | 0.905 | 2.999 | 0.016 |
| joint:lookup2_sum | yes | 9.624 | 0.200 | 6.434 | 0.706 | 0.292 | 20.396 | 0.898 | 3.936 | 0.039 |
| joint:predicted | yes | 10.666 | 0.257 | 8.205 | 0.636 | 0.329 | 20.352 | 0.915 | 3.307 | 0.044 |
| joint:predicted_burn | yes | 10.383 | 0.239 | 7.956 | 0.582 | 0.321 | 18.097 | 0.909 | 3.058 | 0.042 |
| joint:predicted_sum | yes | 10.491 | 0.240 | 8.504 | 0.634 | 0.335 | 19.941 | 0.904 | 3.794 | 0.063 |
| joint:tech | no | 12.764 | 0.316 | 9.852 | 0.552 | 0.349 | 21.155 | 0.868 | 6.474 | 0.106 |
| independent:lookup+low | yes | 8.646 | 0.187 | 4.957 | 1.065 | 0.359 | 27.692 | 0.988 | 1.188 | 0.245 |
| independent:lookup_burn+low | yes | 8.966 | 0.199 | 5.071 | 0.965 | 0.379 | 25.987 | 0.988 | 1.232 | 0.286 |
| independent:lookup_sum+low | yes | 8.424 | 0.186 | 4.989 | 1.080 | 0.383 | 27.334 | 0.988 | 1.474 | 0.352 |
| independent:lookup2+low | yes | 8.631 | 0.178 | 5.244 | 1.024 | 0.445 | 26.530 | 0.980 | 2.320 | 0.569 |
| independent:lookup2_burn+low | yes | 8.944 | 0.180 | 5.269 | 0.909 | 0.472 | 24.451 | 0.983 | 2.278 | 0.624 |
| independent:lookup2_sum+low | yes | 8.351 | 0.167 | 5.241 | 1.041 | 0.476 | 26.108 | 0.979 | 2.715 | 0.693 |
| independent:predicted+low | yes | 10.102 | 0.210 | 7.957 | 0.865 | 0.487 | 26.223 | 0.984 | 2.795 | 0.603 |
| independent:predicted_burn+low | yes | 10.290 | 0.217 | 7.913 | 0.784 | 0.518 | 24.175 | 0.987 | 2.742 | 0.685 |
| independent:predicted_sum+low | yes | 9.750 | 0.190 | 8.003 | 0.877 | 0.497 | 25.621 | 0.983 | 3.052 | 0.654 |
| joint:lookup+low | yes | 9.370 | 0.184 | 5.625 | 1.012 | 0.304 | 28.495 | 0.965 | 1.741 | 0.011 |
| joint:lookup_burn+low | yes | 9.507 | 0.197 | 5.608 | 0.945 | 0.308 | 26.994 | 0.959 | 1.710 | 0.012 |
| joint:lookup_sum+low | yes | 9.306 | 0.185 | 5.804 | 1.010 | 0.307 | 28.252 | 0.956 | 2.218 | 0.026 |
| joint:lookup2+low | yes | 10.034 | 0.207 | 6.480 | 0.934 | 0.310 | 28.159 | 0.912 | 3.021 | 0.015 |
| joint:lookup2_burn+low | yes | 10.066 | 0.211 | 6.319 | 0.882 | 0.314 | 26.668 | 0.907 | 2.881 | 0.016 |
| joint:lookup2_sum+low | yes | 10.005 | 0.198 | 6.684 | 0.927 | 0.314 | 27.862 | 0.898 | 3.782 | 0.038 |
| joint:predicted+low | yes | 11.103 | 0.257 | 8.517 | 0.837 | 0.352 | 27.886 | 0.915 | 3.214 | 0.040 |
| joint:predicted_burn+low | yes | 11.105 | 0.255 | 8.511 | 0.790 | 0.353 | 26.280 | 0.911 | 3.029 | 0.039 |
| joint:predicted_sum+low | yes | 10.876 | 0.240 | 8.748 | 0.842 | 0.358 | 27.440 | 0.904 | 3.674 | 0.059 |
| learner IPPO_CF_strict C10 | yes | 10.715 | 0.345 | 8.076 | 0.810 | 0.421 | 26.085 | 0.826 | 4.411 | 0.263 |
| learner MAPPO_CF_silent C10 | yes | 11.051 | 0.376 | 8.840 | 0.714 | 0.364 | 23.695 | 0.854 | 3.848 | 0.074 |
| learner strict_IPPO C00 | yes | 10.541 | 0.313 | 6.949 | 0.713 | 0.359 | 22.660 | 0.963 | 1.917 | 0.084 |

## Headroom against each comparator (paired by seed on identical bundles)

Gate (provisional, PLAN.md Stage 1): GO if the best rule's gain, with the frozen guard holding, is at least 2 x the frozen minimum (E1 0.5, depth 0.5, P1 0.03, cost per engaged 5% of the comparator).

### against best_fixed (fixed high_environment)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 4.635 | 0.500 | joint:tech | +8.129 [7.980, 8.278] | joint:predicted_burn+low | +6.470 [6.324, 6.615] | **GO** |
| P1 | 0.004 | 0.030 | joint:tech | +0.312 [0.301, 0.323] | joint:predicted | +0.254 [0.244, 0.264] | **GO** |
| depth | 3.346 | 0.500 | joint:tech | +6.506 [6.408, 6.604] | joint:predicted_sum+low | +5.402 [5.331, 5.472] | **GO** |
| cost_per_engaged | 2.054 | 0.103 | independent:predicted_burn | -1.522 [-1.543, -1.500] | independent:predicted_burn | -1.522 [-1.543, -1.500] | **GO** |

Rules better than best_fixed on every metric by at least its minimum: joint:tech, joint:predicted_burn+low (deployable), joint:predicted+low (deployable), joint:predicted_sum+low (deployable), independent:tech, joint:predicted (deployable), joint:predicted_sum (deployable), joint:predicted_burn (deployable)

### against best_deployable (joint:predicted_burn+low)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 11.105 | 0.500 | joint:tech | +1.659 [1.529, 1.790] | joint:predicted+low | -0.002 [-0.057, 0.053] | **GO** |
| P1 | 0.255 | 0.030 | joint:tech | +0.061 [0.052, 0.069] | joint:predicted | +0.002 [-0.003, 0.007] | **GO** |
| depth | 8.511 | 0.500 | joint:tech | +1.341 [1.260, 1.421] | joint:predicted_sum+low | +0.236 [0.179, 0.293] | **GO** |
| cost_per_engaged | 0.790 | 0.039 | joint:tech | -0.238 [-0.243, -0.233] | joint:predicted | -0.154 [-0.159, -0.149] | **GO** |

Rules better than best_deployable on every metric by at least its minimum: joint:tech

### against IPPO_CF_strict C10

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 10.715 | 0.500 | - | - | - | - | **NO-GO** |
| P1 | 0.345 | 0.030 | joint:tech | -0.030 [-0.047, -0.013] | joint:predicted | -0.088 [-0.105, -0.072] | **NO-GO** |
| depth | 8.076 | 0.500 | - | - | - | - | **NO-GO** |
| cost_per_engaged | 0.810 | 0.040 | joint:tech | -0.258 [-0.298, -0.218] | joint:predicted_burn | -0.228 [-0.267, -0.188] | **GO** |

Rules better than IPPO_CF_strict C10 on every metric by at least its minimum: **none**

### against MAPPO_CF_silent C10

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 11.051 | 0.500 | - | - | - | - | **NO-GO** |
| P1 | 0.376 | 0.030 | joint:tech | -0.060 [-0.075, -0.045] | joint:predicted | -0.118 [-0.132, -0.105] | **NO-GO** |
| depth | 8.840 | 0.500 | - | - | - | - | **NO-GO** |
| cost_per_engaged | 0.714 | 0.036 | joint:tech | -0.162 [-0.202, -0.123] | joint:predicted | -0.078 [-0.116, -0.040] | **GO** |

Rules better than MAPPO_CF_silent C10 on every metric by at least its minimum: **none**

### against strict_IPPO C00

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 10.541 | 0.500 | joint:tech | +2.224 [2.028, 2.419] | - | - | **GO** |
| P1 | 0.313 | 0.030 | joint:tech | +0.002 [-0.019, 0.024] | joint:predicted | -0.056 [-0.078, -0.034] | **NO-GO** |
| depth | 6.949 | 0.500 | joint:tech | +2.903 [2.432, 3.374] | - | - | **GO** |
| cost_per_engaged | 0.713 | 0.036 | joint:tech | -0.161 [-0.217, -0.105] | joint:predicted_burn | -0.131 [-0.188, -0.073] | **GO** |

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
| independent:predicted - independent:lookup | +1.469 [1.338, 1.601] | +0.020 [0.012, 0.028] | +3.008 [2.926, 3.091] | -0.171 [-0.180, -0.162] |
| independent:predicted - independent:lookup2 | +1.452 [1.315, 1.589] | +0.029 [0.023, 0.036] | +2.703 [2.617, 2.788] | -0.124 [-0.134, -0.113] |
| independent:tech - independent:predicted | +0.963 [0.837, 1.089] | +0.021 [0.016, 0.026] | +0.583 [0.487, 0.679] | -0.056 [-0.063, -0.049] |
| independent:lookup2_sum - independent:lookup_sum | -0.038 [-0.129, 0.053] | -0.019 [-0.025, -0.013] | +0.279 [0.232, 0.326] | -0.046 [-0.054, -0.037] |
| independent:predicted_sum - independent:lookup_sum | +1.345 [1.230, 1.460] | +0.002 [-0.005, 0.010] | +3.040 [2.963, 3.118] | -0.176 [-0.184, -0.168] |
| independent:predicted_sum - independent:lookup2_sum | +1.383 [1.243, 1.523] | +0.021 [0.016, 0.027] | +2.762 [2.672, 2.851] | -0.130 [-0.142, -0.119] |
| independent:lookup2_burn - independent:lookup_burn | -0.004 [-0.078, 0.070] | -0.021 [-0.026, -0.016] | +0.196 [0.149, 0.244] | -0.069 [-0.071, -0.066] |
| independent:predicted_burn - independent:lookup_burn | +1.185 [1.060, 1.311] | +0.008 [0.002, 0.015] | +2.722 [2.635, 2.810] | -0.162 [-0.166, -0.157] |
| independent:predicted_burn - independent:lookup2_burn | +1.189 [1.068, 1.310] | +0.030 [0.024, 0.035] | +2.526 [2.443, 2.609] | -0.093 [-0.096, -0.090] |
| independent:lookup2+low - independent:lookup+low | -0.015 [-0.096, 0.065] | -0.009 [-0.014, -0.005] | +0.286 [0.239, 0.334] | -0.042 [-0.052, -0.032] |
| independent:predicted+low - independent:lookup+low | +1.455 [1.309, 1.601] | +0.022 [0.015, 0.030] | +3.000 [2.906, 3.093] | -0.200 [-0.213, -0.187] |
| independent:predicted+low - independent:lookup2+low | +1.471 [1.326, 1.615] | +0.032 [0.025, 0.038] | +2.713 [2.619, 2.807] | -0.158 [-0.173, -0.144] |
| independent:lookup2_sum+low - independent:lookup_sum+low | -0.073 [-0.156, 0.011] | -0.018 [-0.024, -0.013] | +0.252 [0.204, 0.300] | -0.039 [-0.049, -0.028] |
| independent:predicted_sum+low - independent:lookup_sum+low | +1.326 [1.200, 1.453] | +0.004 [-0.003, 0.011] | +3.014 [2.927, 3.101] | -0.202 [-0.214, -0.191] |
| independent:predicted_sum+low - independent:lookup2_sum+low | +1.399 [1.255, 1.543] | +0.023 [0.017, 0.029] | +2.762 [2.664, 2.860] | -0.164 [-0.180, -0.147] |
| independent:lookup2_burn+low - independent:lookup_burn+low | -0.022 [-0.105, 0.061] | -0.019 [-0.025, -0.013] | +0.197 [0.145, 0.250] | -0.056 [-0.061, -0.050] |
| independent:predicted_burn+low - independent:lookup_burn+low | +1.324 [1.172, 1.475] | +0.018 [0.009, 0.027] | +2.841 [2.738, 2.945] | -0.182 [-0.190, -0.173] |
| independent:predicted_burn+low - independent:lookup2_burn+low | +1.345 [1.198, 1.493] | +0.037 [0.029, 0.045] | +2.644 [2.547, 2.741] | -0.126 [-0.135, -0.117] |
| independent:tech - independent:allowed | +3.798 [3.648, 3.949] | +0.206 [0.196, 0.217] | +4.398 [4.291, 4.505] | -0.226 [-0.234, -0.218] |
| joint:lookup - joint:allowed | +1.459 [1.417, 1.501] | +0.161 [0.151, 0.170] | +0.748 [0.720, 0.776] | -0.047 [-0.050, -0.043] |
| joint:tech - joint:lookup | +3.745 [3.633, 3.857] | +0.130 [0.122, 0.139] | +4.509 [4.418, 4.600] | -0.218 [-0.224, -0.213] |
| joint:lookup_burn - joint:lookup | -0.068 [-0.127, -0.008] | -0.000 [-0.005, 0.005] | -0.200 [-0.232, -0.167] | -0.071 [-0.079, -0.064] |
| joint:lookup_sum - joint:lookup | -0.055 [-0.076, -0.035] | +0.002 [-0.001, 0.005] | +0.188 [0.162, 0.213] | -0.002 [-0.004, -0.001] |
| joint:lookup+low - joint:lookup | +0.351 [0.285, 0.416] | -0.002 [-0.004, 0.001] | +0.281 [0.251, 0.311] | +0.241 [0.235, 0.248] |
| joint:lookup_sum+low - joint:lookup_sum | +0.342 [0.275, 0.409] | -0.002 [-0.004, -0.000] | +0.273 [0.241, 0.304] | +0.242 [0.235, 0.249] |
| joint:lookup2 - joint:lookup | +0.625 [0.576, 0.673] | +0.025 [0.021, 0.028] | +0.873 [0.837, 0.910] | -0.059 [-0.061, -0.056] |
| joint:predicted - joint:lookup | +1.647 [1.557, 1.736] | +0.072 [0.064, 0.080] | +2.861 [2.800, 2.923] | -0.134 [-0.139, -0.129] |
| joint:predicted - joint:lookup2 | +1.022 [0.931, 1.113] | +0.047 [0.040, 0.055] | +1.988 [1.922, 2.054] | -0.076 [-0.081, -0.071] |
| joint:tech - joint:predicted | +2.098 [1.979, 2.218] | +0.058 [0.051, 0.066] | +1.647 [1.572, 1.723] | -0.084 [-0.089, -0.079] |
| joint:lookup2_sum - joint:lookup_sum | +0.660 [0.612, 0.708] | +0.013 [0.009, 0.017] | +0.902 [0.871, 0.934] | -0.062 [-0.065, -0.060] |
| joint:predicted_sum - joint:lookup_sum | +1.527 [1.429, 1.625] | +0.053 [0.044, 0.063] | +2.973 [2.897, 3.049] | -0.134 [-0.140, -0.129] |
| joint:predicted_sum - joint:lookup2_sum | +0.867 [0.774, 0.959] | +0.040 [0.032, 0.048] | +2.071 [1.990, 2.151] | -0.072 [-0.077, -0.067] |
| joint:lookup2_burn - joint:lookup_burn | +0.495 [0.430, 0.559] | +0.013 [0.005, 0.021] | +0.717 [0.663, 0.772] | -0.043 [-0.045, -0.040] |
| joint:predicted_burn - joint:lookup_burn | +1.431 [1.319, 1.543] | +0.054 [0.045, 0.063] | +2.813 [2.731, 2.894] | -0.117 [-0.121, -0.113] |
| joint:predicted_burn - joint:lookup2_burn | +0.936 [0.853, 1.020] | +0.041 [0.034, 0.048] | +2.095 [2.031, 2.160] | -0.074 [-0.077, -0.072] |
| joint:lookup2+low - joint:lookup+low | +0.664 [0.611, 0.716] | +0.023 [0.020, 0.027] | +0.856 [0.810, 0.902] | -0.078 [-0.082, -0.074] |
| joint:predicted+low - joint:lookup+low | +1.733 [1.635, 1.831] | +0.073 [0.065, 0.082] | +2.893 [2.821, 2.965] | -0.174 [-0.182, -0.167] |
| joint:predicted+low - joint:lookup2+low | +1.069 [0.960, 1.178] | +0.050 [0.041, 0.058] | +2.037 [1.963, 2.111] | -0.097 [-0.105, -0.089] |
| joint:lookup2_sum+low - joint:lookup_sum+low | +0.699 [0.647, 0.751] | +0.013 [0.009, 0.017] | +0.880 [0.838, 0.922] | -0.083 [-0.087, -0.079] |
| joint:predicted_sum+low - joint:lookup_sum+low | +1.570 [1.471, 1.669] | +0.055 [0.045, 0.065] | +2.943 [2.861, 3.026] | -0.168 [-0.175, -0.160] |
| joint:predicted_sum+low - joint:lookup2_sum+low | +0.871 [0.773, 0.969] | +0.042 [0.034, 0.051] | +2.063 [1.983, 2.144] | -0.085 [-0.092, -0.077] |
| joint:lookup2_burn+low - joint:lookup_burn+low | +0.559 [0.500, 0.617] | +0.014 [0.009, 0.019] | +0.710 [0.654, 0.767] | -0.063 [-0.066, -0.060] |
| joint:predicted_burn+low - joint:lookup_burn+low | +1.598 [1.494, 1.701] | +0.058 [0.049, 0.068] | +2.903 [2.814, 2.992] | -0.155 [-0.160, -0.149] |
| joint:predicted_burn+low - joint:lookup2_burn+low | +1.039 [0.937, 1.141] | +0.044 [0.035, 0.054] | +2.193 [2.108, 2.277] | -0.092 [-0.097, -0.086] |
| joint:tech - joint:allowed | +5.204 [5.091, 5.318] | +0.291 [0.278, 0.303] | +5.257 [5.164, 5.350] | -0.265 [-0.270, -0.260] |
| joint:allowed - independent:allowed | +0.633 [0.590, 0.675] | +0.001 [-0.001, 0.003] | +0.720 [0.697, 0.744] | +0.016 [0.010, 0.021] |
| joint:lookup - independent:lookup | +0.725 [0.676, 0.774] | -0.003 [-0.007, 0.001] | +0.662 [0.640, 0.684] | -0.031 [-0.035, -0.028] |
| joint:lookup_burn - independent:lookup_burn | +0.604 [0.563, 0.645] | -0.002 [-0.005, 0.002] | +0.560 [0.524, 0.597] | +0.005 [0.004, 0.007] |
| joint:lookup_sum - independent:lookup_sum | +0.871 [0.820, 0.923] | +0.000 [-0.005, 0.005] | +0.795 [0.761, 0.829] | -0.039 [-0.043, -0.035] |
| joint:lookup2 - independent:lookup2 | +1.333 [1.252, 1.414] | +0.030 [0.025, 0.035] | +1.230 [1.168, 1.292] | -0.043 [-0.050, -0.036] |
| joint:lookup2_burn - independent:lookup2_burn | +1.103 [1.027, 1.178] | +0.033 [0.025, 0.040] | +1.081 [1.013, 1.150] | +0.031 [0.029, 0.033] |
| joint:lookup2_sum - independent:lookup2_sum | +1.569 [1.481, 1.658] | +0.032 [0.027, 0.037] | +1.418 [1.352, 1.485] | -0.055 [-0.063, -0.048] |
| joint:predicted - independent:predicted | +0.903 [0.811, 0.994] | +0.048 [0.043, 0.054] | +0.515 [0.447, 0.584] | +0.005 [-0.000, 0.011] |
| joint:predicted_burn - independent:predicted_burn | +0.850 [0.778, 0.922] | +0.044 [0.038, 0.050] | +0.650 [0.591, 0.709] | +0.050 [0.047, 0.052] |
| joint:predicted_sum - independent:predicted_sum | +1.053 [0.955, 1.151] | +0.051 [0.044, 0.058] | +0.727 [0.657, 0.798] | +0.003 [-0.003, 0.009] |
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
| independent:predicted | 278659 | 0.204 | 0.0441 | 0.1623 | 0.0026 |
| independent:predicted_burn | 277812 | 0.213 | 0.0676 | 0.1678 | 0.0043 |
| independent:predicted_sum | 276154 | 0.215 | 0.0445 | 0.1686 | 0.0025 |
| independent:tech | 283513 | 0.260 | 0.0414 | 0.1926 | 0.0014 |
| joint:allowed | 249952 | 0.154 | 0.0413 | 0.1303 | 0.0031 |
| joint:lookup | 268826 | 0.137 | 0.0427 | 0.1181 | 0.0026 |
| joint:lookup_burn | 270217 | 0.136 | 0.0585 | 0.1177 | 0.0029 |
| joint:lookup_sum | 268042 | 0.139 | 0.0433 | 0.1198 | 0.0022 |
| joint:lookup2 | 272722 | 0.134 | 0.0415 | 0.1162 | 0.0032 |
| joint:lookup2_burn | 272445 | 0.134 | 0.0570 | 0.1160 | 0.0036 |
| joint:lookup2_sum | 271676 | 0.138 | 0.0421 | 0.1193 | 0.0026 |
| joint:predicted | 284866 | 0.138 | 0.0390 | 0.1188 | 0.0015 |
| joint:predicted_burn | 283146 | 0.138 | 0.0548 | 0.1188 | 0.0040 |
| joint:predicted_sum | 283355 | 0.142 | 0.0397 | 0.1219 | 0.0012 |
| joint:tech | 295123 | 0.138 | 0.0362 | 0.1190 | 0.0019 |
| independent:lookup+low | 268609 | 0.192 | 0.0449 | 0.1550 | 0.0027 |
| independent:lookup_burn+low | 271828 | 0.201 | 0.0540 | 0.1604 | 0.0034 |
| independent:lookup_sum+low | 267814 | 0.208 | 0.0456 | 0.1648 | 0.0029 |
| independent:lookup2+low | 269067 | 0.244 | 0.0450 | 0.1846 | 0.0027 |
| independent:lookup2_burn+low | 271630 | 0.253 | 0.0558 | 0.1890 | 0.0033 |
| independent:lookup2_sum+low | 267736 | 0.266 | 0.0461 | 0.1950 | 0.0028 |
| independent:predicted+low | 278296 | 0.222 | 0.0439 | 0.1726 | 0.0023 |
| independent:predicted_burn+low | 280662 | 0.232 | 0.0534 | 0.1779 | 0.0037 |
| independent:predicted_sum+low | 275772 | 0.233 | 0.0445 | 0.1786 | 0.0019 |
| joint:lookup+low | 268582 | 0.158 | 0.0427 | 0.1330 | 0.0020 |
| joint:lookup_burn+low | 271584 | 0.158 | 0.0519 | 0.1331 | 0.0028 |
| joint:lookup_sum+low | 267792 | 0.160 | 0.0431 | 0.1347 | 0.0015 |
| joint:lookup2+low | 272328 | 0.158 | 0.0423 | 0.1329 | 0.0026 |
| joint:lookup2_burn+low | 274006 | 0.159 | 0.0515 | 0.1339 | 0.0029 |
| joint:lookup2_sum+low | 271271 | 0.162 | 0.0425 | 0.1357 | 0.0021 |
| joint:predicted+low | 284497 | 0.158 | 0.0398 | 0.1333 | 0.0011 |
| joint:predicted_burn+low | 285083 | 0.160 | 0.0476 | 0.1342 | 0.0024 |
| joint:predicted_sum+low | 282923 | 0.163 | 0.0408 | 0.1364 | 0.0015 |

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
| independent:predicted | 18198 | 5054 | 6340 | 467 |
| independent:predicted_burn | 16511 | 5097 | 6492 | 259 |
| independent:predicted_sum | 16842 | 5162 | 6510 | 393 |
| independent:tech | 18390 | 3583 | 7506 | 2073 |
| joint:allowed | 2828 | 10020 | 4024 | 279 |
| joint:lookup | 15625 | 7781 | 3951 | 777 |
| joint:lookup_burn | 15602 | 7798 | 3936 | 682 |
| joint:lookup_sum | 15114 | 7701 | 4005 | 866 |
| joint:lookup2 | 16859 | 7430 | 3949 | 1074 |
| joint:lookup2_burn | 16241 | 7651 | 3895 | 878 |
| joint:lookup2_sum | 16243 | 7495 | 4021 | 1210 |
| joint:predicted | 20342 | 6217 | 4480 | 1883 |
| joint:predicted_burn | 19203 | 6582 | 4374 | 1357 |
| joint:predicted_sum | 19456 | 6370 | 4568 | 1872 |
| joint:tech | 21894 | 5142 | 4714 | 8016 |
| independent:lookup+low | 15949 | 6713 | 4989 | 166 |
| independent:lookup_burn+low | 16711 | 6313 | 5221 | 145 |
| independent:lookup_sum+low | 15345 | 6390 | 5338 | 123 |
| independent:lookup2+low | 15057 | 5756 | 6080 | 143 |
| independent:lookup2_burn+low | 15277 | 5428 | 6379 | 108 |
| independent:lookup2_sum+low | 14318 | 5464 | 6530 | 125 |
| independent:predicted+low | 17961 | 4863 | 6515 | 441 |
| independent:predicted_burn+low | 18178 | 4417 | 6855 | 313 |
| independent:predicted_sum+low | 16586 | 4989 | 6677 | 371 |
| joint:lookup+low | 15419 | 7541 | 4214 | 769 |
| joint:lookup_burn+low | 16408 | 7321 | 4249 | 656 |
| joint:lookup_sum+low | 14887 | 7471 | 4267 | 852 |
| joint:lookup2+low | 16548 | 7139 | 4279 | 1048 |
| joint:lookup2_burn+low | 17027 | 7059 | 4308 | 845 |
| joint:lookup2_sum+low | 15922 | 7207 | 4345 | 1145 |
| joint:predicted+low | 20108 | 5917 | 4785 | 1818 |
| joint:predicted_burn+low | 20200 | 5937 | 4792 | 1386 |
| joint:predicted_sum+low | 19192 | 6068 | 4872 | 1798 |

Encoder v3 weights used (sha256 of the arrays): MF1 `31ac1685245b`, MF4 `f14eaa356523`

## Run

- code identity: `e61db581c163206e`
- jobs: 20, seconds per job (median): 45
- written 2026-12-26T13:21:50
