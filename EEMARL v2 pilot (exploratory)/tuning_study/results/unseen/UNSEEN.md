# Unseen-scenario check of the confirmation actors (descriptive; decides nothing)

Label: unseen by the policy (never in a training or selection bundle); the encoders were trained on these commands; one recorded run each; descriptive only.

Folds MF1, MF2, MF3, MF4, MF5, seeds 10-19, 240 bundles per variant per cell, primary world. Tuned configs {'strict_IPPO': 'C00', 'MAPPO_CF_silent': 'C10', 'IPPO_CF_strict': 'C10'}. S4: P1 undefined (its target zone has no honeypot), so unseen_P1 is '-'. unseen_length = commands of the unseen attack replayed before it ended.

## S4 (run 4 in the DMZ slot)

| arm / reference | unseen_E1 | unseen_depth | unseen_exposed | unseen_length | unseen_P1 | others_E1 | others_P1 |
|---|---|---|---|---|---|---|---|
| strict_IPPO C00 | 0.771 | 0.613 | 0.064 | 6.000 | - | 9.686 | 0.227 |
| MAPPO_CF_silent C10 | 0.852 | 0.621 | 0.098 | 6.278 | - | 10.516 | 0.357 |
| MAPPO_CF_silent C00 | 0.838 | 0.611 | 0.101 | 6.291 | - | 10.571 | 0.374 |
| IPPO_CF_strict C10 | 0.908 | 0.671 | 0.132 | 6.253 | - | 10.155 | 0.318 |
| IPPO_CF_strict C00 | 1.009 | 0.736 | 0.145 | 6.121 | - | 9.483 | 0.293 |
| fixed_null_response | 0.105 | 0.102 | 0.017 | 6.000 | - | 0.810 | 0.000 |
| fixed_decoy_network_resource | 0.882 | 0.702 | 0.097 | 6.000 | - | 3.237 | 0.000 |
| fixed_decoy_environment | 0.972 | 0.710 | 0.022 | 6.000 | - | 4.705 | 0.000 |
| fixed_decoy_credential | 0.809 | 0.702 | 0.367 | 6.000 | - | 1.817 | 0.000 |
| fixed_decoy_file | 0.197 | 0.188 | 0.094 | 6.000 | - | 2.002 | 0.004 |
| fixed_decoy_persona | 0.151 | 0.145 | 0.026 | 6.000 | - | 4.314 | 0.003 |
| random | 0.661 | 0.550 | 0.076 | 6.061 | - | 4.035 | 0.007 |
| best_fixed | 0.604 | 0.475 | 0.024 | 6.000 | - | 4.714 | 0.001 |

| contrast (tuned configs) | unseen_E1 | unseen_depth | unseen_exposed | unseen_length | unseen_P1 | others_E1 | others_P1 |
|---|---|---|---|---|---|---|---|
| MAPPO_CF_silent - strict_IPPO | +0.081 [-0.019, 0.180] | +0.008 [-0.055, 0.070] | +0.034 [0.022, 0.046] | +0.278 [0.244, 0.312] | - | +0.830 [0.446, 1.215] | +0.131 [0.100, 0.161] |
| MAPPO_CF_silent - IPPO_CF_strict | -0.056 [-0.146, 0.034] | -0.050 [-0.094, -0.006] | -0.034 [-0.049, -0.019] | +0.025 [-0.008, 0.058] | - | +0.361 [-0.055, 0.776] | +0.040 [0.009, 0.071] |
| IPPO_CF_strict - strict_IPPO | +0.137 [0.044, 0.229] | +0.058 [-0.005, 0.121] | +0.068 [0.051, 0.085] | +0.253 [0.234, 0.272] | - | +0.470 [0.092, 0.848] | +0.091 [0.060, 0.121] |

## S5 (run 5 in the LAN slot)

| arm / reference | unseen_E1 | unseen_depth | unseen_exposed | unseen_length | unseen_P1 | others_E1 | others_P1 |
|---|---|---|---|---|---|---|---|
| strict_IPPO C00 | 0.107 | 0.200 | 0.027 | 1.145 | 0.053 | 11.742 | 0.379 |
| MAPPO_CF_silent C10 | 0.109 | 0.204 | 0.023 | 1.164 | 0.070 | 12.185 | 0.389 |
| MAPPO_CF_silent C00 | 0.107 | 0.202 | 0.024 | 1.165 | 0.070 | 12.187 | 0.403 |
| IPPO_CF_strict C10 | 0.105 | 0.199 | 0.025 | 1.159 | 0.066 | 11.905 | 0.376 |
| IPPO_CF_strict C00 | 0.107 | 0.201 | 0.026 | 1.161 | 0.066 | 11.537 | 0.374 |
| fixed_null_response | 0.057 | 0.111 | 0.015 | 1.057 | 0.004 | 0.645 | 0.002 |
| fixed_decoy_network_resource | 0.105 | 0.200 | 0.024 | 1.100 | 0.005 | 2.880 | 0.004 |
| fixed_decoy_environment | 0.081 | 0.157 | 0.019 | 1.081 | 0.005 | 3.924 | 0.004 |
| fixed_decoy_credential | 1.566 | 2.457 | 0.691 | 2.338 | 0.447 | 1.439 | 0.016 |
| fixed_decoy_file | 0.100 | 0.195 | 0.062 | 1.100 | 0.005 | 1.672 | 0.018 |
| fixed_decoy_persona | 0.081 | 0.157 | 0.019 | 1.081 | 0.005 | 3.610 | 0.011 |
| random | 0.290 | 0.509 | 0.051 | 1.343 | 0.124 | 3.480 | 0.039 |
| best_fixed | 0.081 | 0.157 | 0.019 | 1.081 | 0.005 | 3.819 | 0.005 |

| contrast (tuned configs) | unseen_E1 | unseen_depth | unseen_exposed | unseen_length | unseen_P1 | others_E1 | others_P1 |
|---|---|---|---|---|---|---|---|
| MAPPO_CF_silent - strict_IPPO | +0.002 [-0.004, 0.009] | +0.004 [-0.004, 0.012] | -0.004 [-0.007, -0.001] | +0.019 [0.010, 0.028] | +0.017 [0.009, 0.025] | +0.443 [0.168, 0.718] | +0.010 [-0.010, 0.030] |
| MAPPO_CF_silent - IPPO_CF_strict | +0.004 [-0.001, 0.008] | +0.005 [-0.002, 0.012] | -0.002 [-0.003, -0.000] | +0.005 [-0.002, 0.012] | +0.004 [-0.000, 0.008] | +0.280 [-0.026, 0.587] | +0.013 [-0.008, 0.034] |
| IPPO_CF_strict - strict_IPPO | -0.001 [-0.007, 0.004] | -0.001 [-0.010, 0.008] | -0.002 [-0.005, 0.001] | +0.014 [0.002, 0.025] | +0.013 [0.004, 0.022] | +0.163 [-0.102, 0.427] | -0.003 [-0.023, 0.017] |

