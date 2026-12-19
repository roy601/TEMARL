# S3 decision diagnosis

Post-hoc validation diagnostic on frozen policies. All eligible goal-threatening decisions are recorded. Every N_fail decision receives six response replays, with exposed decisions separate. Repeats reuse source attacks. Alternative outcomes are hindsight diagnostics, not a deployable policy.

## allpos_MAPPO, seed 0

Goal decisions 1946, N_fail 243, unexposed N_fail 213.
Chosen response counts {1: 213}.
Mean prediction set F1 0.9953051643192489. Mean high-request probability 0.17069091136838382. Choice change with this stream's history zeroed 0.0892018779342723.

| Proposed response | denied | Î” target E1 | Î” target P1 | Î” bundle E1 | Î” cost | Î” return |
|---|---|---|---|---|---|---|---|---|
| 0 (ordinary) | 0.0000 | 0.0500 | -0.0972 | 0.0000 | 0.0000 | -0.0986 | -0.0662 | -0.0512 |
| 1 (low_network) | 0.0000 | 0.1000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| 2 (high_environment) | 0.2347 | 0.1178 | -0.4211 | 0.1972 | 0.0188 | -0.0657 | 0.2850 | -0.4728 |
| 3 (lure_credential) | 0.0000 | 0.8174 | 1.6854 | 0.8967 | 0.0000 | 0.7371 | 0.2986 | 1.2883 |
| 4 (lure_file) | 0.0000 | 0.8620 | 1.7042 | 1.1408 | 0.0376 | 1.0000 | 0.4714 | 1.3690 |
| 5 (high_persona) | 0.2347 | 0.1559 | -0.4023 | 0.5962 | 0.0610 | 0.3944 | 0.7169 | -0.2991 |

## allpos_MAPPO, seed 1

Goal decisions 1702, N_fail 505, unexposed N_fail 382.
Chosen response counts {0: 214, 1: 110, 4: 58}.
Mean prediction set F1 0.5759162303664922. Mean high-request probability 0.0856422742557226. Choice change with this stream's history zeroed 0.39267015706806285.

| Proposed response | denied | Î” target E1 | Î” target P1 | Î” bundle E1 | Î” cost | Î” return |
|---|---|---|---|---|---|---|---|---|
| 0 (ordinary) | 0.0000 | 0.0500 | -0.0476 | 0.0000 | 0.0000 | -0.0550 | -0.0440 | -0.0293 |
| 1 (low_network) | 0.0000 | 0.1000 | -0.0560 | 0.0000 | 0.0000 | 0.0000 | 0.0560 | -0.0560 |
| 2 (high_environment) | 0.2173 | 0.2284 | -0.3749 | 0.4031 | 0.0497 | 0.1675 | 0.4754 | -0.1639 |
| 3 (lure_credential) | 0.0000 | 0.4435 | 0.6325 | 0.3927 | 0.0026 | 0.2330 | -0.0045 | 0.5777 |
| 4 (lure_file) | 0.0000 | 0.6715 | 0.8209 | 1.1859 | 0.1230 | 0.9162 | 0.2636 | 1.4196 |
| 5 (high_persona) | 0.2173 | 0.4075 | 0.1277 | 1.6047 | 0.1571 | 1.1754 | 1.0351 | 0.7241 |

## allpos_MAPPO, seed 2

Goal decisions 1783, N_fail 477, unexposed N_fail 432.
Chosen response counts {3: 217, 1: 148, 0: 67}.
Mean prediction set F1 0.44907407407407407. Mean high-request probability 0.060400280768615595. Choice change with this stream's history zeroed 0.5208333333333334.

| Proposed response | denied | Î” target E1 | Î” target P1 | Î” bundle E1 | Î” cost | Î” return |
|---|---|---|---|---|---|---|---|---|
| 0 (ordinary) | 0.0000 | 0.0500 | 0.0266 | 0.0000 | 0.0000 | -0.0231 | -0.0900 | 0.0669 |
| 1 (low_network) | 0.0000 | 0.1000 | 0.0076 | 0.1111 | 0.0185 | 0.0671 | 0.0762 | 0.0257 |
| 2 (high_environment) | 0.1551 | 0.2324 | -0.3958 | 0.4606 | 0.0185 | 0.0347 | 0.5486 | -0.6366 |
| 3 (lure_credential) | 0.0000 | 0.2463 | 0.1164 | 0.3009 | 0.0370 | 0.1806 | 0.0387 | 0.2854 |
| 4 (lure_file) | 0.0000 | 0.6521 | 0.3618 | 2.0208 | 0.2824 | 1.6157 | 0.6769 | 1.5685 |
| 5 (high_persona) | 0.1551 | 0.4126 | 0.1991 | 1.9375 | 0.1435 | 1.4097 | 1.0988 | 1.2183 |

## allpos_MAPPO, seed 3

Goal decisions 1666, N_fail 420, unexposed N_fail 249.
Chosen response counts {1: 52, 3: 95, 0: 102}.
Mean prediction set F1 0.4859437751004016. Mean high-request probability 0.05331495242460068. Choice change with this stream's history zeroed 0.3855421686746988.

| Proposed response | denied | Î” target E1 | Î” target P1 | Î” bundle E1 | Î” cost | Î” return |
|---|---|---|---|---|---|---|---|---|
| 0 (ordinary) | 0.0000 | 0.0500 | -0.0213 | 0.0000 | 0.0000 | -0.0361 | -0.0530 | 0.0530 |
| 1 (low_network) | 0.0000 | 0.1000 | -0.0410 | 0.0000 | 0.0000 | 0.0000 | 0.0414 | -0.0414 |
| 2 (high_environment) | 0.0602 | 0.2572 | -0.2301 | 1.1566 | 0.1044 | 0.6787 | 0.7478 | 0.4932 |
| 3 (lure_credential) | 0.0000 | 0.2157 | 0.0594 | 0.0924 | 0.0000 | -0.0080 | 0.0309 | 0.0092 |
| 4 (lure_file) | 0.0000 | 0.6687 | 0.5775 | 2.4177 | 0.3373 | 2.0843 | 1.0924 | 2.2731 |
| 5 (high_persona) | 0.0602 | 0.4633 | 0.2920 | 3.4137 | 0.2329 | 2.8072 | 1.6867 | 2.6707 |

## allpos_MAPPO, seed 4

Goal decisions 1567, N_fail 415, unexposed N_fail 387.
Chosen response counts {1: 381, 0: 6}.
Mean prediction set F1 0.6175710594315246. Mean high-request probability 0.12605900106407045. Choice change with this stream's history zeroed 0.2713178294573643.

| Proposed response | denied | Î” target E1 | Î” target P1 | Î” bundle E1 | Î” cost | Î” return |
|---|---|---|---|---|---|---|---|---|
| 0 (ordinary) | 0.0000 | 0.0500 | -0.0618 | 0.0000 | 0.0000 | -0.0904 | -0.1307 | -0.0036 |
| 1 (low_network) | 0.0000 | 0.1000 | -0.0016 | 0.0000 | 0.0000 | -0.0052 | -0.0010 | -0.0093 |
| 2 (high_environment) | 0.1550 | 0.2270 | -0.0966 | 0.9845 | 0.0594 | 0.8140 | 0.7718 | 0.1920 |
| 3 (lure_credential) | 0.0000 | 0.5610 | 1.0501 | 0.8605 | 0.0517 | 0.8165 | 0.1313 | 1.4398 |
| 4 (lure_file) | 0.0000 | 0.7174 | 1.4171 | 1.9561 | 0.1292 | 1.8191 | 0.6742 | 2.1475 |
| 5 (high_persona) | 0.1550 | 0.4003 | 0.0765 | 2.1189 | 0.1835 | 1.7907 | 1.3845 | 0.9928 |

## allpos_IPPO, seed 0

Goal decisions 1820, N_fail 286, unexposed N_fail 236.
Chosen response counts {1: 236}.
Mean prediction set F1 0.7796610169491526. Mean high-request probability 0.19801841300000364. Choice change with this stream's history zeroed 0.15677966101694915.

| Proposed response | denied | Î” target E1 | Î” target P1 | Î” bundle E1 | Î” cost | Î” return |
|---|---|---|---|---|---|---|---|---|
| 0 (ordinary) | 0.0000 | 0.0500 | -0.0059 | 0.0000 | 0.0000 | -0.0720 | -0.0953 | 0.0233 |
| 1 (low_network) | 0.0000 | 0.1000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| 2 (high_environment) | 0.1229 | 0.1739 | -0.1669 | 0.8263 | 0.0636 | 0.5042 | 0.5873 | 0.3534 |
| 3 (lure_credential) | 0.0000 | 0.6085 | 1.1780 | 0.6356 | 0.0000 | 0.4746 | 0.0458 | 1.0263 |
| 4 (lure_file) | 0.0000 | 0.7970 | 1.3814 | 2.1314 | 0.1992 | 1.4873 | 0.3475 | 2.2161 |
| 5 (high_persona) | 0.1229 | 0.2769 | -0.0568 | 1.2500 | 0.1229 | 0.9237 | 0.7987 | 0.8750 |

## allpos_IPPO, seed 1

Goal decisions 1786, N_fail 408, unexposed N_fail 296.
Chosen response counts {1: 16, 4: 214, 3: 22, 0: 44}.
Mean prediction set F1 0.32094594594594594. Mean high-request probability 0.039169870699012295. Choice change with this stream's history zeroed 0.05405405405405406.

| Proposed response | denied | Î” target E1 | Î” target P1 | Î” bundle E1 | Î” cost | Î” return |
|---|---|---|---|---|---|---|---|---|
| 0 (ordinary) | 0.0000 | 0.0500 | 0.0209 | 0.0000 | 0.0000 | -0.0372 | -0.0834 | 0.0429 |
| 1 (low_network) | 0.0000 | 0.1000 | -0.0149 | 0.0000 | 0.0000 | 0.0034 | 0.0199 | -0.0132 |
| 2 (high_environment) | 0.1554 | 0.3015 | -0.4402 | 0.0068 | 0.0000 | -0.3649 | 0.1861 | -0.7030 |
| 3 (lure_credential) | 0.0000 | 0.1865 | 0.0291 | 0.0845 | 0.0068 | 0.0642 | 0.0280 | 0.0970 |
| 4 (lure_file) | 0.0000 | 0.5716 | 0.1270 | 0.7196 | 0.1115 | 0.6892 | 0.1155 | 0.9723 |
| 5 (high_persona) | 0.1554 | 0.5706 | 0.6443 | 2.5878 | 0.1047 | 1.8547 | 1.4534 | 1.6953 |

## allpos_IPPO, seed 2

Goal decisions 1823, N_fail 330, unexposed N_fail 270.
Chosen response counts {1: 218, 4: 50, 0: 2}.
Mean prediction set F1 0.7814814814814814. Mean high-request probability 0.16372003221091896. Choice change with this stream's history zeroed 0.2037037037037037.

| Proposed response | denied | Î” target E1 | Î” target P1 | Î” bundle E1 | Î” cost | Î” return |
|---|---|---|---|---|---|---|---|---|
| 0 (ordinary) | 0.0000 | 0.0500 | -0.0304 | 0.0000 | 0.0000 | 0.1556 | -0.4363 | 0.6881 |
| 1 (low_network) | 0.0000 | 0.1000 | -0.0156 | 0.0000 | 0.0000 | -0.0074 | 0.0000 | -0.0148 |
| 2 (high_environment) | 0.3667 | 0.1374 | -0.3878 | 0.0889 | 0.0037 | 0.0444 | -0.0311 | 0.0793 |
| 3 (lure_credential) | 0.0000 | 0.6778 | 0.9844 | 1.6963 | 0.2259 | 1.3593 | -0.0711 | 2.5378 |
| 4 (lure_file) | 0.0000 | 0.7783 | 0.9956 | 1.9111 | 0.2481 | 1.4704 | -0.0122 | 2.6196 |
| 5 (high_persona) | 0.3667 | 0.2091 | -0.1470 | 0.8259 | 0.0630 | 0.5667 | 0.2048 | 0.5952 |

## allpos_IPPO, seed 3

Goal decisions 1841, N_fail 403, unexposed N_fail 212.
Chosen response counts {3: 20, 1: 20, 4: 131, 0: 41}.
Mean prediction set F1 0.4811320754716981. Mean high-request probability 0.04803068655669428. Choice change with this stream's history zeroed 0.14150943396226415.

| Proposed response | denied | Î” target E1 | Î” target P1 | Î” bundle E1 | Î” cost | Î” return |
|---|---|---|---|---|---|---|---|---|
| 0 (ordinary) | 0.0000 | 0.0500 | -0.0278 | 0.0000 | 0.0000 | -0.0660 | -0.0840 | 0.0085 |
| 1 (low_network) | 0.0000 | 0.1000 | -0.0288 | 0.0000 | 0.0000 | -0.0142 | 0.0113 | -0.0396 |
| 2 (high_environment) | 0.1934 | 0.2323 | -0.4665 | 0.1274 | 0.0142 | -0.4670 | 0.1679 | -0.7906 |
| 3 (lure_credential) | 0.0000 | 0.2434 | 0.0184 | 0.1698 | 0.0142 | 0.0472 | 0.0259 | 0.0024 |
| 4 (lure_file) | 0.0000 | 0.6453 | 0.2212 | 1.1462 | 0.1934 | 0.9670 | 0.2009 | 1.0962 |
| 5 (high_persona) | 0.1934 | 0.4149 | 0.1561 | 2.7830 | 0.1745 | 1.8208 | 1.0524 | 1.9807 |

## allpos_IPPO, seed 4

Goal decisions 1862, N_fail 242, unexposed N_fail 236.
Chosen response counts {1: 236}.
Mean prediction set F1 0.9449152542372882. Mean high-request probability 0.1645534850945797. Choice change with this stream's history zeroed 0.03389830508474576.

| Proposed response | denied | Î” target E1 | Î” target P1 | Î” bundle E1 | Î” cost | Î” return |
|---|---|---|---|---|---|---|---|---|
| 0 (ordinary) | 0.0000 | 0.0500 | -0.0907 | 0.0000 | 0.0000 | -0.1144 | -0.1000 | -0.0483 |
| 1 (low_network) | 0.0000 | 0.1000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| 2 (high_environment) | 0.3475 | 0.1138 | -0.4169 | 0.2881 | 0.0212 | -0.1610 | 0.1356 | -0.3517 |
| 3 (lure_credential) | 0.0000 | 0.8288 | 1.7119 | 1.3263 | 0.0890 | 1.0127 | 0.1403 | 1.8597 |
| 4 (lure_file) | 0.0000 | 0.8600 | 1.7669 | 1.5975 | 0.1102 | 1.0466 | 0.1669 | 1.8076 |
| 5 (high_persona) | 0.3475 | 0.1538 | -0.3746 | 0.5424 | 0.0466 | -0.0254 | 0.1924 | -0.1839 |

## Paired selection coverage

[
  {
    "seed": 0,
    "both_reached_goal_command": 1706,
    "MAPPO_only": 240,
    "IPPO_only": 114,
    "MAPPO_N_fail_IPPO_engaged": 16,
    "IPPO_N_fail_MAPPO_engaged": 48,
    "mean_high_probability_difference": 0.01624090437295417
  },
  {
    "seed": 1,
    "both_reached_goal_command": 1553,
    "MAPPO_only": 149,
    "IPPO_only": 233,
    "MAPPO_N_fail_IPPO_engaged": 174,
    "IPPO_N_fail_MAPPO_engaged": 68,
    "mean_high_probability_difference": 0.0026119703125874754
  },
  {
    "seed": 2,
    "both_reached_goal_command": 1487,
    "MAPPO_only": 296,
    "IPPO_only": 336,
    "MAPPO_N_fail_IPPO_engaged": 139,
    "IPPO_N_fail_MAPPO_engaged": 160,
    "mean_high_probability_difference": -0.10868425483017748
  },
  {
    "seed": 3,
    "both_reached_goal_command": 1647,
    "MAPPO_only": 19,
    "IPPO_only": 194,
    "MAPPO_N_fail_IPPO_engaged": 96,
    "IPPO_N_fail_MAPPO_engaged": 5,
    "mean_high_probability_difference": 0.05630128658426809
  },
  {
    "seed": 4,
    "both_reached_goal_command": 1532,
    "MAPPO_only": 35,
    "IPPO_only": 330,
    "MAPPO_N_fail_IPPO_engaged": 121,
    "IPPO_N_fail_MAPPO_engaged": 24,
    "mean_high_probability_difference": -0.17110270349191575
  }
]

A zero-history switch changes a trained policy's input at one decision. It does not reproduce a NoHistory-trained policy. Prediction set F1 concerns technique labels, not goal or zone prediction. Per-decision counterfactual deltas must not be summed into an episode improvement. Return includes future policy responses and shared costs; it does not isolate the reward objective.
