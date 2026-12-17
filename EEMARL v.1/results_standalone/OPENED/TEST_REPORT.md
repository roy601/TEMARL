# EEMARL response revision results: TEST (opened once)

Dataset CAM-LDS; split test; folds 32; seeds 0-9; 20 repeats per run and seed (smoke: 2); unit = attack run (seeds and repeats pooled per run); primary = variant-held-out runs (n = 29); 95% bootstrap CI (10,000, seed 20261103).

## Table 2. Eight-arm CAM-LDS ablation

Levels, descriptive (the preregistered tests are Tables 6a-6c).

| Method | P1 | response_hit_rate | E1 | distinct_techniques | horizon_capped_target_score | normalised_response_cost | response_hit_rate | exposure_rate |
|---|---|---|---|---|---|---|---|---|
| allpos_MAPPO | 0.204 [0.146, 0.265] | 0.580 [0.496, 0.655] | 9.129 [7.682, 10.638] | 9.938 [8.137, 11.671] | 0.708 [0.664, 0.754] | 0.136 [0.115, 0.156] | 0.580 [0.496, 0.655] | 0.270 [0.247, 0.294] |
| allpos_IPPO | 0.239 [0.168, 0.311] | 0.590 [0.505, 0.665] | 9.617 [8.030, 11.246] | 10.183 [8.349, 11.956] | 0.723 [0.677, 0.769] | 0.143 [0.121, 0.164] | 0.590 [0.505, 0.665] | 0.274 [0.249, 0.300] |
| lstm_MAPPO | 0.243 [0.175, 0.311] | 0.585 [0.502, 0.660] | 9.576 [8.016, 11.195] | 10.117 [8.238, 11.939] | 0.721 [0.674, 0.767] | 0.141 [0.118, 0.162] | 0.585 [0.502, 0.660] | 0.270 [0.248, 0.292] |
| lstm_IPPO | 0.248 [0.179, 0.317] | 0.589 [0.503, 0.665] | 9.674 [8.087, 11.265] | 10.205 [8.347, 12.007] | 0.728 [0.686, 0.771] | 0.143 [0.120, 0.166] | 0.589 [0.503, 0.665] | 0.276 [0.254, 0.298] |
| gru_MAPPO | 0.238 [0.171, 0.305] | 0.585 [0.501, 0.660] | 9.452 [7.940, 10.949] | 10.123 [8.263, 11.916] | 0.721 [0.678, 0.765] | 0.140 [0.117, 0.162] | 0.585 [0.501, 0.660] | 0.270 [0.247, 0.294] |
| gru_IPPO | 0.227 [0.161, 0.293] | 0.589 [0.506, 0.662] | 9.454 [7.970, 10.970] | 10.070 [8.256, 11.826] | 0.717 [0.673, 0.762] | 0.142 [0.120, 0.162] | 0.589 [0.506, 0.662] | 0.273 [0.250, 0.297] |
| NoHistory_MAPPO | 0.168 [0.115, 0.223] | 0.532 [0.461, 0.595] | 8.101 [6.928, 9.371] | 9.028 [7.493, 10.486] | 0.694 [0.652, 0.738] | 0.128 [0.110, 0.146] | 0.532 [0.461, 0.595] | 0.262 [0.240, 0.286] |
| NoHistory_IPPO | 0.161 [0.108, 0.216] | 0.531 [0.459, 0.596] | 8.010 [6.807, 9.300] | 8.884 [7.385, 10.323] | 0.692 [0.650, 0.735] | 0.127 [0.107, 0.147] | 0.531 [0.459, 0.596] | 0.258 [0.233, 0.283] |
| allpos_concat_MAPPO | 0.257 [0.185, 0.330] | 0.598 [0.505, 0.680] | 9.800 [8.094, 11.514] | 10.315 [8.403, 12.149] | 0.725 [0.677, 0.773] | 0.143 [0.118, 0.167] | 0.598 [0.505, 0.680] | 0.274 [0.251, 0.297] |

## Table 2b. Scenario-balanced levels (each scenario weighted equally; scenarios are imbalanced)

Mean over scenarios of the per-scenario mean over runs. Descriptive.

| Method | P1 | response_hit_rate | E1 | distinct_techniques | horizon_capped_target_score | normalised_response_cost |
|---|---|---|---|---|---|---|
| allpos_MAPPO | 0.184 | 0.485 | 8.212 | 7.283 | 0.727 | 0.126 |
| allpos_IPPO | 0.207 | 0.492 | 8.597 | 7.459 | 0.738 | 0.133 |
| lstm_MAPPO | 0.208 | 0.490 | 8.516 | 7.340 | 0.731 | 0.130 |
| lstm_IPPO | 0.213 | 0.490 | 8.610 | 7.429 | 0.743 | 0.133 |
| gru_MAPPO | 0.206 | 0.488 | 8.401 | 7.366 | 0.736 | 0.130 |
| gru_IPPO | 0.200 | 0.491 | 8.467 | 7.360 | 0.734 | 0.133 |
| NoHistory_MAPPO | 0.171 | 0.454 | 7.596 | 6.774 | 0.722 | 0.126 |
| NoHistory_IPPO | 0.168 | 0.455 | 7.594 | 6.689 | 0.724 | 0.127 |
| ref:none | 0.000 | 0.045 | 0.706 | 0.973 | 0.651 | 0.000 |
| ref:random | 0.023 | 0.239 | 3.674 | 4.407 | 0.678 | 0.456 |
| ref:best_fixed | 0.307 | 0.466 | 8.705 | 5.315 | 0.794 | 0.432 |
| ref:greedy | 0.018 | 0.388 | 6.210 | 3.312 | 0.675 | 0.174 |
| ref:planner | 0.103 | 0.445 | 7.353 | 3.708 | 0.678 | 0.188 |
| ref:clairvoyant | 0.480 | 0.751 | 15.498 | 11.424 | 0.861 | 0.294 |
| ref:clairvoyant_local | 0.242 | 0.570 | 10.671 | 8.180 | 0.767 | 0.207 |

## Table 3. CasinoLimit results

Not produced by EEMARL v.1 (BLOCKERS.md, B6).

## Table 4. Main same-environment comparison

P1, hit rate, E1, depth, horizon-capped target score: higher is better; normalised response cost: lower is better. Adapted paper baselines: not in v1 (BLOCKERS.md, B4). Descriptive.

| Method | P1 | response_hit_rate | E1 | distinct_techniques | horizon_capped_target_score | normalised_response_cost |
|---|---|---|---|---|---|---|
| allpos_MAPPO | 0.204 [0.146, 0.265] | 0.580 [0.496, 0.655] | 9.129 [7.682, 10.638] | 9.938 [8.137, 11.671] | 0.708 [0.664, 0.754] | 0.136 [0.115, 0.156] |
| allpos_IPPO | 0.239 [0.168, 0.311] | 0.590 [0.505, 0.665] | 9.617 [8.030, 11.246] | 10.183 [8.349, 11.956] | 0.723 [0.677, 0.769] | 0.143 [0.121, 0.164] |
| lstm_MAPPO | 0.243 [0.175, 0.311] | 0.585 [0.502, 0.660] | 9.576 [8.016, 11.195] | 10.117 [8.238, 11.939] | 0.721 [0.674, 0.767] | 0.141 [0.118, 0.162] |
| lstm_IPPO | 0.248 [0.179, 0.317] | 0.589 [0.503, 0.665] | 9.674 [8.087, 11.265] | 10.205 [8.347, 12.007] | 0.728 [0.686, 0.771] | 0.143 [0.120, 0.166] |
| gru_MAPPO | 0.238 [0.171, 0.305] | 0.585 [0.501, 0.660] | 9.452 [7.940, 10.949] | 10.123 [8.263, 11.916] | 0.721 [0.678, 0.765] | 0.140 [0.117, 0.162] |
| gru_IPPO | 0.227 [0.161, 0.293] | 0.589 [0.506, 0.662] | 9.454 [7.970, 10.970] | 10.070 [8.256, 11.826] | 0.717 [0.673, 0.762] | 0.142 [0.120, 0.162] |
| NoHistory_MAPPO | 0.168 [0.115, 0.223] | 0.532 [0.461, 0.595] | 8.101 [6.928, 9.371] | 9.028 [7.493, 10.486] | 0.694 [0.652, 0.738] | 0.128 [0.110, 0.146] |
| NoHistory_IPPO | 0.161 [0.108, 0.216] | 0.531 [0.459, 0.596] | 8.010 [6.807, 9.300] | 8.884 [7.385, 10.323] | 0.692 [0.650, 0.735] | 0.127 [0.107, 0.147] |
| ref:none | 0.001 [0.000, 0.001] | 0.044 [0.043, 0.046] | 0.615 [0.526, 0.708] | 0.976 [0.853, 1.091] | 0.617 [0.556, 0.672] | 0.000 [0.000, 0.000] |
| ref:random | 0.037 [0.021, 0.055] | 0.240 [0.230, 0.252] | 3.389 [3.040, 3.759] | 4.968 [4.503, 5.383] | 0.648 [0.591, 0.700] | 0.435 [0.397, 0.470] |
| ref:best_fixed | 0.289 [0.217, 0.359] | 0.463 [0.431, 0.495] | 7.916 [7.153, 8.919] | 4.839 [4.309, 5.399] | 0.758 [0.711, 0.802] | 0.379 [0.320, 0.450] |
| ref:greedy | 0.020 [0.012, 0.029] | 0.450 [0.394, 0.501] | 6.228 [5.357, 7.171] | 3.289 [2.922, 3.648] | 0.639 [0.580, 0.693] | 0.154 [0.134, 0.175] |
| ref:planner | 0.059 [0.017, 0.112] | 0.505 [0.441, 0.563] | 7.095 [5.937, 8.426] | 3.542 [3.067, 4.038] | 0.638 [0.576, 0.696] | 0.160 [0.135, 0.187] |
| ref:clairvoyant (nondeployable future-information reference) | 0.507 [0.470, 0.545] | 0.773 [0.752, 0.792] | 15.281 [14.440, 16.120] | 13.422 [12.045, 14.681] | 0.843 [0.817, 0.868] | 0.262 [0.241, 0.285] |
| ref:clairvoyant_local (nondeployable future-information reference) | 0.349 [0.266, 0.431] | 0.651 [0.565, 0.728] | 12.032 [10.171, 13.776] | 11.091 [9.080, 12.965] | 0.783 [0.730, 0.823] | 0.201 [0.182, 0.220] |

## Table 5. Response behaviour

Exposure down; response changes and high-interaction budget use are descriptive.  Descriptive.

| Method | high_response_budget_use | denied_request_share | response_change_rate | exposure_rate |
|---|---|---|---|---|
| allpos_MAPPO | 0.213 [0.174, 0.248] | 0.000 [0.000, 0.000] | 0.284 [0.268, 0.299] | 0.270 [0.247, 0.294] |
| allpos_IPPO | 0.218 [0.180, 0.252] | 0.000 [0.000, 0.000] | 0.291 [0.270, 0.311] | 0.274 [0.249, 0.300] |
| lstm_MAPPO | 0.216 [0.177, 0.251] | 0.000 [0.000, 0.000] | 0.294 [0.279, 0.311] | 0.270 [0.248, 0.292] |
| lstm_IPPO | 0.215 [0.176, 0.251] | 0.000 [0.000, 0.000] | 0.284 [0.262, 0.305] | 0.276 [0.254, 0.298] |
| gru_MAPPO | 0.215 [0.175, 0.251] | 0.000 [0.000, 0.000] | 0.294 [0.273, 0.312] | 0.270 [0.247, 0.294] |
| gru_IPPO | 0.218 [0.181, 0.252] | 0.000 [0.000, 0.000] | 0.297 [0.281, 0.313] | 0.273 [0.250, 0.297] |
| NoHistory_MAPPO | 0.200 [0.168, 0.230] | 0.000 [0.000, 0.000] | 0.276 [0.258, 0.294] | 0.262 [0.240, 0.286] |
| NoHistory_IPPO | 0.199 [0.163, 0.232] | 0.000 [0.000, 0.000] | 0.266 [0.246, 0.284] | 0.258 [0.233, 0.283] |
| ref:none | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.117 [0.099, 0.137] |
| ref:random | 0.607 [0.604, 0.609] | 0.031 [0.030, 0.032] | 0.999 [0.999, 0.999] | 0.338 [0.297, 0.381] |
| ref:best_fixed | 0.552 [0.500, 0.603] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.373 [0.340, 0.406] |
| ref:greedy | 0.258 [0.233, 0.281] | 0.000 [0.000, 0.000] | 0.307 [0.275, 0.342] | 0.355 [0.271, 0.449] |
| ref:planner | 0.267 [0.237, 0.298] | 0.000 [0.000, 0.000] | 0.271 [0.246, 0.298] | 0.412 [0.319, 0.513] |
| ref:clairvoyant (nondeployable future-information reference) | 0.347 [0.322, 0.373] | 0.000 [0.000, 0.000] | 0.468 [0.417, 0.525] | 0.340 [0.319, 0.362] |
| ref:clairvoyant_local (nondeployable future-information reference) | 0.273 [0.246, 0.298] | 0.000 [0.000, 0.000] | 0.375 [0.338, 0.406] | 0.643 [0.572, 0.717] |

## Table 5a. Supporting response and deception metrics

Descriptive (METRIC_SPEC.md gives every formula).

| Method | episode_hit_rate | response_cost |
|---|---|---|
| allpos_MAPPO | 0.989 [0.972, 1.000] | 4.707 [3.885, 5.583] |
| allpos_IPPO | 0.989 [0.971, 0.999] | 4.958 [4.079, 5.896] |
| lstm_MAPPO | 0.986 [0.961, 1.000] | 4.882 [3.999, 5.807] |
| lstm_IPPO | 0.993 [0.981, 1.000] | 4.938 [4.038, 5.870] |
| gru_MAPPO | 0.989 [0.971, 0.999] | 4.815 [3.959, 5.682] |
| gru_IPPO | 0.987 [0.965, 0.999] | 4.889 [4.050, 5.785] |
| NoHistory_MAPPO | 0.989 [0.971, 0.999] | 4.380 [3.662, 5.191] |
| NoHistory_IPPO | 0.994 [0.986, 0.999] | 4.354 [3.588, 5.222] |
| ref:none | 0.467 [0.413, 0.522] | 0.000 [0.000, 0.000] |
| ref:random | 0.960 [0.917, 0.984] | 14.982 [13.309, 16.833] |
| ref:best_fixed | 0.997 [0.990, 1.000] | 12.663 [10.712, 14.864] |
| ref:greedy | 0.967 [0.902, 1.000] | 5.300 [4.554, 6.144] |
| ref:planner | 0.967 [0.902, 1.000] | 5.497 [4.584, 6.560] |
| ref:clairvoyant (nondeployable future-information reference) | 0.997 [0.990, 1.000] | 8.743 [8.009, 9.554] |
| ref:clairvoyant_local (nondeployable future-information reference) | 0.997 [0.990, 1.000] | 6.925 [6.161, 7.704] |

## Table 5b. Interaction depth

Descriptive.

| Method | distinct_techniques | lure_chains | longest_engagement |
|---|---|---|---|
| allpos_MAPPO | 9.938 [8.137, 11.671] | 0.000 [0.000, 0.000] | 6.002 [5.086, 6.860] |
| allpos_IPPO | 10.183 [8.349, 11.956] | 0.000 [0.000, 0.000] | 6.233 [5.264, 7.149] |
| lstm_MAPPO | 10.117 [8.238, 11.939] | 0.000 [0.000, 0.000] | 6.179 [5.203, 7.123] |
| lstm_IPPO | 10.205 [8.347, 12.007] | 0.000 [0.000, 0.000] | 6.292 [5.289, 7.224] |
| gru_MAPPO | 10.123 [8.263, 11.916] | 0.000 [0.000, 0.000] | 6.153 [5.211, 7.042] |
| gru_IPPO | 10.070 [8.256, 11.826] | 0.000 [0.000, 0.000] | 6.195 [5.253, 7.095] |
| NoHistory_MAPPO | 9.028 [7.493, 10.486] | 0.000 [0.000, 0.000] | 5.211 [4.521, 5.868] |
| NoHistory_IPPO | 8.884 [7.385, 10.323] | 0.000 [0.000, 0.000] | 5.149 [4.437, 5.827] |

## Table 6a. Learned versus fixed responses (TEMARL)

Family F4, preregistered, Holm within the family.

| A | B | Metric | Mean diff (A - B) | 95% CI | p (Holm) | dz | A better / B better / ties | n | Scenario-balanced diff | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| allpos_MAPPO:dynamic | allpos_MAPPO:best_fixed | E1 | 1.213 | [-0.116, 2.492] | 0.1468 | 0.33 | 20 / 9 / 0 | 29 | -0.494 | no difference shown |
| allpos_MAPPO:dynamic | allpos_MAPPO:best_fixed | P1 | -0.085 | [-0.169, -0.001] | 0.1468 | -0.36 | 10 / 17 / 2 | 29 | -0.122 | no difference shown |

## Table 6b. Interaction sensitivity: Delta E1(k), Delta P1(k) (TEMARL)

Family F5, preregistered, Holm across the 4 tests (2 interventions x E1, P1).

| A | B | Metric | Mean diff (A - B) | 95% CI | p (Holm) | dz | A better / B better / ties | n | Scenario-balanced diff | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| allpos_MAPPO:dynamic | allpos_MAPPO:knockout_lure | E1 | -0.001 | [-0.003, 0.000] | 1.0000 | -0.19 | 0 / 1 / 28 | 29 | -0.001 | no difference shown |
| allpos_MAPPO:dynamic | allpos_MAPPO:knockout_lure | P1 | 0.000 | [0.000, 0.000] | 1.0000 | n/a | 0 / 0 / 29 | 29 | 0.000 | no difference shown |
| allpos_MAPPO:dynamic | allpos_MAPPO:budget_off | E1 | 0.000 | [0.000, 0.000] | 1.0000 | n/a | 0 / 0 / 29 | 29 | 0.000 | no difference shown |
| allpos_MAPPO:dynamic | allpos_MAPPO:budget_off | P1 | 0.000 | [0.000, 0.000] | 1.0000 | n/a | 0 / 0 / 29 | 29 | 0.000 | no difference shown |

## Table 6c. Causal contrasts for every arm (dynamic minus condition)

Descriptive (only TEMARL's F4/F5 are preregistered). Mean difference [95% CI], E1 then P1.

| Arm | best_fixed | random_response | knockout_lure | budget_off | history_zero | history_shuffled |
|---|---|---|---|---|---|---|
| allpos_MAPPO | 1.213 [-0.116, 2.492] / -0.085 [-0.169, -0.001] | 5.639 [4.176, 7.049] / 0.164 [0.113, 0.217] | -0.001 [-0.003, 0.000] / 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] / 0.000 [0.000, 0.000] | 1.385 [0.939, 1.832] / -0.026 [-0.052, -0.006] | 0.698 [0.442, 0.986] / 0.006 [-0.002, 0.014] |
| allpos_IPPO | 1.701 [0.211, 3.126] / -0.050 [-0.145, 0.045] | 6.127 [4.528, 7.681] / 0.199 [0.137, 0.261] | 0.000 [0.000, 0.000] / 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] / 0.000 [0.000, 0.000] | 1.719 [1.237, 2.197] / -0.018 [-0.038, -0.001] | 0.814 [0.564, 1.105] / 0.015 [0.009, 0.022] |
| lstm_MAPPO | 1.660 [0.179, 3.093] / -0.046 [-0.139, 0.047] | 6.086 [4.489, 7.626] / 0.203 [0.143, 0.261] | 0.000 [0.000, 0.000] / 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] / 0.000 [0.000, 0.000] | 1.806 [1.272, 2.359] / -0.022 [-0.048, 0.002] | 0.846 [0.583, 1.148] / 0.014 [0.006, 0.023] |
| lstm_IPPO | 1.758 [0.241, 3.178] / -0.042 [-0.133, 0.050] | 6.184 [4.559, 7.717] / 0.207 [0.148, 0.266] | 0.000 [0.000, 0.000] / 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] / 0.000 [0.000, 0.000] | 1.875 [1.326, 2.426] / -0.024 [-0.051, -0.001] | 0.798 [0.536, 1.095] / 0.016 [0.006, 0.029] |
| gru_MAPPO | 1.536 [0.092, 2.919] / -0.051 [-0.139, 0.038] | 5.962 [4.430, 7.385] / 0.198 [0.141, 0.255] | 0.000 [0.000, 0.000] / 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] / 0.000 [0.000, 0.000] | 1.672 [1.175, 2.167] / -0.024 [-0.051, -0.002] | 0.764 [0.536, 1.022] / 0.012 [0.003, 0.022] |
| gru_IPPO | 1.538 [0.142, 2.891] / -0.062 [-0.151, 0.027] | 5.964 [4.477, 7.419] / 0.187 [0.128, 0.247] | 0.000 [0.000, 0.000] / 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] / 0.000 [0.000, 0.000] | 1.612 [1.157, 2.073] / -0.033 [-0.060, -0.009] | 0.753 [0.493, 1.050] / 0.013 [0.002, 0.027] |
| NoHistory_MAPPO | 0.185 [-0.875, 1.147] / -0.121 [-0.202, -0.042] | 4.611 [3.438, 5.743] / 0.128 [0.077, 0.181] | 0.000 [0.000, 0.000] / 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] / 0.000 [0.000, 0.000] | n/a | n/a |
| NoHistory_IPPO | 0.093 [-0.957, 1.045] / -0.129 [-0.207, -0.052] | 4.519 [3.318, 5.678] / 0.120 [0.072, 0.173] | 0.000 [0.000, 0.000] / 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] / 0.000 [0.000, 0.000] | n/a | n/a |
| allpos_concat_MAPPO | 1.884 [0.253, 3.414] / -0.032 [-0.121, 0.057] | 6.310 [4.576, 7.961] / 0.217 [0.155, 0.278] | 0.000 [0.000, 0.000] / 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] / 0.000 [0.000, 0.000] | 3.897 [2.548, 5.176] / 0.073 [0.027, 0.116] | 2.296 [1.640, 3.008] / 0.124 [0.088, 0.160] |

## Table 6d. History (TEMARL vs NoHistory MAPPO)

Family F1, preregistered, Holm within the family.

| A | B | Metric | Mean diff (A - B) | 95% CI | p (Holm) | dz | A better / B better / ties | n | Scenario-balanced diff | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| allpos_MAPPO | NoHistory_MAPPO | E1 | 1.029 | [0.584, 1.493] | 0.0008 | 0.82 | 21 / 8 / 0 | 29 | 0.615 | difference shown |
| allpos_MAPPO | NoHistory_MAPPO | P1 | 0.037 | [0.009, 0.068] | 0.0552 | 0.45 | 14 / 9 / 6 | 29 | 0.014 | no difference shown |

## Table 6e. Learner (TEMARL vs Transformer + IPPO)

Family F2, preregistered, Holm within the family.

| A | B | Metric | Mean diff (A - B) | 95% CI | p (Holm) | dz | A better / B better / ties | n | Scenario-balanced diff | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| allpos_MAPPO | allpos_IPPO | E1 | -0.488 | [-0.897, -0.117] | 0.0405 | -0.45 | 8 / 21 / 0 | 29 | -0.385 | difference shown |
| allpos_MAPPO | allpos_IPPO | P1 | -0.034 | [-0.067, -0.007] | 0.0405 | -0.41 | 5 / 17 / 7 | 29 | -0.022 | difference shown |

## Table 6f. Encoder (TEMARL vs LSTM / GRU MAPPO)

Family F3, preregistered, Holm within the family.

| A | B | Metric | Mean diff (A - B) | 95% CI | p (Holm) | dz | A better / B better / ties | n | Scenario-balanced diff | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| allpos_MAPPO | lstm_MAPPO | E1 | -0.447 | [-0.843, -0.124] | 0.0450 | -0.45 | 9 / 20 / 0 | 29 | -0.305 | difference shown |
| allpos_MAPPO | lstm_MAPPO | P1 | -0.039 | [-0.063, -0.018] | 0.0078 | -0.61 | 3 / 16 / 10 | 29 | -0.023 | difference shown |
| allpos_MAPPO | gru_MAPPO | E1 | -0.323 | [-0.616, -0.031] | 0.0693 | -0.39 | 10 / 19 / 0 | 29 | -0.190 | no difference shown |
| allpos_MAPPO | gru_MAPPO | P1 | -0.033 | [-0.055, -0.014] | 0.0105 | -0.59 | 4 / 17 / 8 | 29 | -0.021 | difference shown |

## Table 6g. Every arm versus random and fixed responses

Family F6, preregistered, Holm within the family.

| A | B | Metric | Mean diff (A - B) | 95% CI | p (Holm) | dz | A better / B better / ties | n | Scenario-balanced diff | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| allpos_MAPPO | ref:random | E1 | 5.740 | [4.290, 7.148] | 0.0000 | 1.42 | 23 / 6 / 0 | 29 | 4.538 | difference shown |
| allpos_MAPPO | ref:random | P1 | 0.167 | [0.116, 0.220] | 0.0004 | 1.13 | 23 / 4 / 2 | 29 | 0.161 | difference shown |
| allpos_MAPPO | ref:best_fixed | E1 | 1.213 | [-0.116, 2.492] | 0.8958 | 0.33 | 20 / 9 / 0 | 29 | -0.494 | no difference shown |
| allpos_MAPPO | ref:best_fixed | P1 | -0.085 | [-0.169, -0.001] | 0.6607 | -0.36 | 10 / 17 / 2 | 29 | -0.122 | no difference shown |
| allpos_IPPO | ref:random | E1 | 6.228 | [4.646, 7.770] | 0.0000 | 1.41 | 24 / 5 / 0 | 29 | 4.923 | difference shown |
| allpos_IPPO | ref:random | P1 | 0.202 | [0.142, 0.263] | 0.0004 | 1.17 | 24 / 4 / 1 | 29 | 0.184 | difference shown |
| allpos_IPPO | ref:best_fixed | E1 | 1.701 | [0.211, 3.126] | 0.5571 | 0.41 | 21 / 8 / 0 | 29 | -0.108 | no difference shown |
| allpos_IPPO | ref:best_fixed | P1 | -0.050 | [-0.145, 0.045] | 1.0000 | -0.19 | 12 / 16 / 1 | 29 | -0.100 | no difference shown |
| lstm_MAPPO | ref:random | E1 | 6.187 | [4.617, 7.714] | 0.0000 | 1.40 | 24 / 5 / 0 | 29 | 4.843 | difference shown |
| lstm_MAPPO | ref:random | P1 | 0.206 | [0.146, 0.264] | 0.0004 | 1.24 | 23 / 4 / 2 | 29 | 0.185 | difference shown |
| lstm_MAPPO | ref:best_fixed | E1 | 1.660 | [0.179, 3.093] | 0.5174 | 0.40 | 21 / 8 / 0 | 29 | -0.189 | no difference shown |
| lstm_MAPPO | ref:best_fixed | P1 | -0.046 | [-0.139, 0.047] | 1.0000 | -0.18 | 10 / 16 / 3 | 29 | -0.099 | no difference shown |
| lstm_IPPO | ref:random | E1 | 6.284 | [4.683, 7.827] | 0.0005 | 1.42 | 23 / 6 / 0 | 29 | 4.937 | difference shown |
| lstm_IPPO | ref:random | P1 | 0.211 | [0.151, 0.269] | 0.0004 | 1.26 | 23 / 4 / 2 | 29 | 0.190 | difference shown |
| lstm_IPPO | ref:best_fixed | E1 | 1.758 | [0.241, 3.178] | 0.3837 | 0.42 | 21 / 8 / 0 | 29 | -0.095 | no difference shown |
| lstm_IPPO | ref:best_fixed | P1 | -0.042 | [-0.133, 0.050] | 1.0000 | -0.16 | 12 / 15 / 2 | 29 | -0.094 | no difference shown |
| gru_MAPPO | ref:random | E1 | 6.063 | [4.544, 7.483] | 0.0000 | 1.45 | 24 / 5 / 0 | 29 | 4.728 | difference shown |
| gru_MAPPO | ref:random | P1 | 0.201 | [0.144, 0.258] | 0.0004 | 1.24 | 23 / 4 / 2 | 29 | 0.183 | difference shown |
| gru_MAPPO | ref:best_fixed | E1 | 1.536 | [0.092, 2.919] | 0.6229 | 0.39 | 20 / 9 / 0 | 29 | -0.304 | no difference shown |
| gru_MAPPO | ref:best_fixed | P1 | -0.051 | [-0.139, 0.038] | 1.0000 | -0.21 | 10 / 17 / 2 | 29 | -0.101 | no difference shown |
| gru_IPPO | ref:random | E1 | 6.064 | [4.588, 7.505] | 0.0000 | 1.46 | 25 / 4 / 0 | 29 | 4.793 | difference shown |
| gru_IPPO | ref:random | P1 | 0.190 | [0.132, 0.249] | 0.0004 | 1.15 | 23 / 3 / 3 | 29 | 0.177 | difference shown |
| gru_IPPO | ref:best_fixed | E1 | 1.538 | [0.142, 2.891] | 0.5022 | 0.40 | 21 / 8 / 0 | 29 | -0.238 | no difference shown |
| gru_IPPO | ref:best_fixed | P1 | -0.062 | [-0.151, 0.027] | 1.0000 | -0.25 | 11 / 17 / 1 | 29 | -0.106 | no difference shown |
| NoHistory_MAPPO | ref:random | E1 | 4.711 | [3.559, 5.851] | 0.0000 | 1.45 | 24 / 5 / 0 | 29 | 3.922 | difference shown |
| NoHistory_MAPPO | ref:random | P1 | 0.131 | [0.081, 0.184] | 0.0011 | 0.91 | 21 / 6 / 2 | 29 | 0.148 | difference shown |
| NoHistory_MAPPO | ref:best_fixed | E1 | 0.185 | [-0.875, 1.147] | 1.0000 | 0.07 | 19 / 10 / 0 | 29 | -1.109 | no difference shown |
| NoHistory_MAPPO | ref:best_fixed | P1 | -0.121 | [-0.202, -0.042] | 0.1991 | -0.54 | 9 / 17 / 3 | 29 | -0.136 | no difference shown |
| NoHistory_IPPO | ref:random | E1 | 4.620 | [3.427, 5.786] | 0.0000 | 1.39 | 24 / 5 / 0 | 29 | 3.920 | difference shown |
| NoHistory_IPPO | ref:random | P1 | 0.124 | [0.077, 0.175] | 0.0005 | 0.90 | 22 / 4 / 3 | 29 | 0.145 | difference shown |
| NoHistory_IPPO | ref:best_fixed | E1 | 0.093 | [-0.957, 1.045] | 1.0000 | 0.03 | 21 / 8 / 0 | 29 | -1.111 | no difference shown |
| NoHistory_IPPO | ref:best_fixed | P1 | -0.129 | [-0.207, -0.052] | 0.1840 | -0.58 | 10 / 16 / 3 | 29 | -0.139 | no difference shown |

## Supporting contrasts (descriptive)

| Contrast | Mean diff | 95% CI | n |
|---|---|---|---|
| gated_minus_concat_E1 | -0.671 | [-1.073, -0.279] | 29 |
| gated_minus_concat_P1 | -0.052 | [-0.083, -0.025] | 29 |

## Robustness of the preregistered contrasts (descriptive)

Per seed: the contrast from that seed's episodes only (mean difference over runs). Per scenario: the contrast over that scenario's runs. Shows whether a result is carried by one seed or one scenario.

| Contrast | Metric | Seeds with A > B | Per-seed range | Per scenario: mean diff (runs) |
|---|---|---|---|---|
| allpos_MAPPO - NoHistory_MAPPO | E1 | 10 / 10 | 0.228 to 1.850 | S1: 1.618 (18); S3: -0.429 (6); S6: 0.658 (5) |
| allpos_MAPPO - NoHistory_MAPPO | P1 | 7 / 10 | -0.045 to 0.126 | S1: 0.066 (18); S3: 0.000 (6); S6: -0.024 (5) |
| allpos_MAPPO - allpos_IPPO | E1 | 2 / 10 | -1.209 to 0.153 | S1: -0.622 (18); S3: -0.283 (6); S6: -0.250 (5) |
| allpos_MAPPO - allpos_IPPO | P1 | 2 / 10 | -0.076 to 0.021 | S1: -0.051 (18); S3: -0.001 (6); S6: -0.015 (5) |
| allpos_MAPPO - gru_MAPPO | E1 | 2 / 10 | -1.286 to 0.274 | S1: -0.500 (18); S3: -0.006 (6); S6: -0.064 (5) |
| allpos_MAPPO - gru_MAPPO | P1 | 1 / 10 | -0.086 to 0.009 | S1: -0.050 (18); S3: 0.000 (6); S6: -0.014 (5) |
| allpos_MAPPO - lstm_MAPPO | E1 | 1 / 10 | -1.078 to 0.038 | S1: -0.638 (18); S3: -0.092 (6); S6: -0.185 (5) |
| allpos_MAPPO - lstm_MAPPO | P1 | 1 / 10 | -0.098 to 0.028 | S1: -0.060 (18); S3: 0.000 (6); S6: -0.010 (5) |
| allpos_MAPPO:dynamic - allpos_MAPPO:best_fixed | E1 | 10 / 10 | 0.148 to 2.391 | S1: 3.619 (18); S3: -4.457 (6); S6: -0.642 (5) |
| allpos_MAPPO:dynamic - allpos_MAPPO:best_fixed | P1 | 1 / 10 | -0.212 to 0.007 | S1: -0.026 (18); S3: -0.284 (6); S6: -0.056 (5) |

## Table 7. Gate diagnostics (g weights the current state, 1 - g weights history)

Every traced step and agent; descriptive.

| Arm | Subset | mean g | std g | p5 / p50 / p95 | below 0.05 | above 0.95 | steps |
|---|---|---|---|---|---|---|---|
| allpos_MAPPO | known | 0.850 | 0.060 | 0.76 / 0.84 / 0.99 | 0.000 | 0.478 | 117398 |
| allpos_MAPPO | unseen | 0.921 | 0.063 | 0.80 / 0.94 / 0.99 | 0.000 | 0.625 | 49663 |
| allpos_IPPO | known | 0.845 | 0.061 | 0.76 / 0.84 / 0.99 | 0.000 | 0.478 | 119832 |
| allpos_IPPO | unseen | 0.919 | 0.064 | 0.79 / 0.94 / 0.99 | 0.000 | 0.620 | 49979 |
| lstm_MAPPO | known | 0.842 | 0.062 | 0.76 / 0.83 / 0.99 | 0.000 | 0.473 | 119852 |
| lstm_MAPPO | unseen | 0.924 | 0.064 | 0.79 / 0.95 / 0.99 | 0.000 | 0.640 | 49886 |
| lstm_IPPO | known | 0.846 | 0.061 | 0.76 / 0.84 / 0.99 | 0.000 | 0.482 | 120421 |
| lstm_IPPO | unseen | 0.923 | 0.064 | 0.79 / 0.94 / 0.99 | 0.000 | 0.638 | 49575 |
| gru_MAPPO | known | 0.843 | 0.063 | 0.74 / 0.83 / 0.99 | 0.000 | 0.469 | 119370 |
| gru_MAPPO | unseen | 0.918 | 0.068 | 0.78 / 0.94 / 0.99 | 0.000 | 0.617 | 50082 |
| gru_IPPO | known | 0.843 | 0.063 | 0.74 / 0.83 / 0.99 | 0.000 | 0.473 | 118807 |
| gru_IPPO | unseen | 0.918 | 0.068 | 0.78 / 0.94 / 0.99 | 0.000 | 0.617 | 49853 |
| NoHistory_MAPPO | known | 0.918 | 0.012 | 0.90 / 0.92 / 0.94 | 0.000 | 0.434 | 114842 |
| NoHistory_MAPPO | unseen | 0.920 | 0.012 | 0.90 / 0.93 / 0.94 | 0.000 | 0.439 | 49770 |
| NoHistory_IPPO | known | 0.918 | 0.011 | 0.90 / 0.92 / 0.94 | 0.000 | 0.435 | 114102 |
| NoHistory_IPPO | unseen | 0.923 | 0.011 | 0.91 / 0.93 / 0.94 | 0.000 | 0.456 | 49897 |
| allpos_concat_MAPPO | known | n/a (no gate or no steps) | | | | | |
| allpos_concat_MAPPO | unseen | n/a (no gate or no steps) | | | | | |

## Unseen-scenario folds (descriptive, few scenario units)

S2, S3, S6 test runs; descriptive only.

| Method | E1 | P1 | episode_hit_rate | response_hit_rate |
|---|---|---|---|---|
| allpos_MAPPO | 3.728 [2.947, 4.374] | 0.001 [0.000, 0.002] | 0.888 [0.734, 0.979] | 0.219 [0.174, 0.260] |
| allpos_IPPO | 4.430 [3.532, 5.138] | 0.007 [0.002, 0.015] | 0.909 [0.757, 0.992] | 0.256 [0.204, 0.302] |
| lstm_MAPPO | 4.382 [3.499, 5.087] | 0.020 [0.006, 0.038] | 0.913 [0.762, 0.994] | 0.253 [0.202, 0.298] |
| lstm_IPPO | 4.442 [3.571, 5.090] | 0.002 [0.000, 0.003] | 0.917 [0.765, 0.997] | 0.262 [0.209, 0.310] |
| gru_MAPPO | 4.442 [3.508, 5.220] | 0.019 [0.005, 0.035] | 0.919 [0.768, 0.997] | 0.253 [0.202, 0.299] |
| gru_IPPO | 4.507 [3.590, 5.236] | 0.002 [0.000, 0.004] | 0.923 [0.774, 1.000] | 0.260 [0.209, 0.305] |
| NoHistory_MAPPO | 3.813 [3.087, 4.308] | 0.001 [0.000, 0.002] | 0.904 [0.750, 0.990] | 0.223 [0.178, 0.265] |
| NoHistory_IPPO | 4.447 [3.585, 5.102] | 0.002 [0.000, 0.003] | 0.908 [0.758, 0.992] | 0.257 [0.209, 0.300] |
| ref:none | 0.778 [0.604, 0.935] | 0.000 [0.000, 0.001] | 0.552 [0.442, 0.642] | 0.045 [0.040, 0.048] |
| ref:random | 3.955 [3.240, 4.605] | 0.018 [0.007, 0.032] | 0.948 [0.858, 0.997] | 0.242 [0.223, 0.270] |
| ref:best_fixed | 2.843 [1.730, 4.037] | 0.001 [0.000, 0.002] | 0.808 [0.638, 0.946] | 0.161 [0.104, 0.219] |
| ref:greedy | 5.738 [3.767, 7.893] | 0.022 [0.008, 0.037] | 0.924 [0.773, 1.000] | 0.306 [0.224, 0.386] |
| ref:planner | 5.971 [4.058, 8.112] | 0.013 [0.001, 0.030] | 0.925 [0.774, 1.000] | 0.324 [0.246, 0.400] |
| ref:clairvoyant (nondeployable future-information reference) | 15.078 [13.332, 16.745] | 0.460 [0.415, 0.511] | 0.994 [0.983, 1.000] | 0.713 [0.682, 0.746] |
| ref:clairvoyant_local (nondeployable future-information reference) | 8.061 [4.969, 11.458] | 0.103 [0.037, 0.176] | 0.994 [0.983, 1.000] | 0.448 [0.322, 0.579] |



## Table 1T. Encoder prediction on TEST (encoders trained in this study; opened once)

Pooled test windows of the listed folds per seed, then mean [min, max] over seeds 0-9. Threshold 0.3 (validation-selected in protocol 1.2). Descriptive.

| Encoder | Folds | Micro-F1 | Macro-F1 | Exact-set | Precision@1 | Windows per seed |
|---|---|---|---|---|---|---|
| Transformer (all-position loss) | all_32_folds | 0.687 [0.673, 0.704] | 0.522 [0.509, 0.539] | 0.628 [0.625, 0.637] | 0.693 [0.682, 0.700] | 1121 |
| Transformer (all-position loss) | variant_held_out | 0.876 [0.866, 0.885] | 0.785 [0.777, 0.796] | 0.835 [0.829, 0.843] | 0.906 [0.901, 0.913] | 790 |
| Transformer (all-position loss) | scenario_held_out | 0.145 [0.121, 0.168] | 0.022 [0.016, 0.032] | 0.136 [0.115, 0.151] | 0.185 [0.148, 0.199] | 331 |
| LSTM (all-position loss) | all_32_folds | 0.708 [0.690, 0.721] | 0.539 [0.523, 0.561] | 0.645 [0.634, 0.652] | 0.689 [0.676, 0.696] | 1121 |
| LSTM (all-position loss) | variant_held_out | 0.889 [0.880, 0.895] | 0.798 [0.786, 0.806] | 0.856 [0.849, 0.863] | 0.902 [0.896, 0.908] | 790 |
| LSTM (all-position loss) | scenario_held_out | 0.150 [0.119, 0.191] | 0.017 [0.010, 0.026] | 0.141 [0.112, 0.166] | 0.180 [0.151, 0.208] | 331 |
| GRU (all-position loss) | all_32_folds | 0.691 [0.676, 0.704] | 0.521 [0.506, 0.534] | 0.647 [0.640, 0.650] | 0.694 [0.682, 0.702] | 1121 |
| GRU (all-position loss) | variant_held_out | 0.888 [0.881, 0.891] | 0.798 [0.789, 0.802] | 0.858 [0.852, 0.865] | 0.907 [0.901, 0.913] | 790 |
| GRU (all-position loss) | scenario_held_out | 0.138 [0.124, 0.152] | 0.016 [0.012, 0.022] | 0.144 [0.133, 0.154] | 0.184 [0.157, 0.205] | 331 |
