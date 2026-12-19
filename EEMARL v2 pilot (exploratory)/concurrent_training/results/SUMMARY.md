# EEMARL v2 concurrent coordination pilot 0.1 (2026-12-19): summary

Validation data only. Exploratory engineering pilot. 4 distinct attacks, 6 distinct pairs, 9 fold-pairs: pairs share attacks and repeats are simulation draws, so nothing here is an independent sample. The overlap of two attacks in time is synthetic.

Criteria: confirmed and locked at the first run (sha256 4dd76e608b3d).

## Engineering

| Arm | learned cells | pass | wall s/cell | updates | commands | best update | denied share (training) |
|---|---|---|---|---|---|---|---|
| allpos_MAPPO | 15/15 | True | 380 | 170.5 | 1027068 | 138.5 | 0.143 |
| allpos_IPPO | 15/15 | True | 376 | 170.7 | 1026829 | 139.9 | 0.134 |
| NoHistory_MAPPO | 15/15 | True | 304 | 170.1 | 1027283 | 127.1 | 0.130 |
| NoHistory_IPPO | 15/15 | True | 295 | 170.1 | 1027102 | 127.0 | 0.127 |

Engineering pass: **True**

## Setting primary_K1_dead0

| Arm | E1 | P1 | joint_protection | cost_per_bundle | cost_per_tick | cost_per_command | denial_rate | high_agent_ticks_per_bundle | handoffs_reserved_per_bundle | redirects_engaged_per_bundle | lure_chains_per_bundle | capacity_blocks_per_bundle | useful_high_share | exposed | depth | reward_per_bundle |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| allpos_MAPPO | 9.543 | 0.259 | 0.039 | 8.837 | 0.333 | 0.232 | 0.084 | 13.670 | 0.203 | 0.091 | 0.052 | 0.000 | 0.979 | 0.270 | 9.761 | 18.824 |
| allpos_IPPO | 9.702 | 0.270 | 0.038 | 8.920 | 0.332 | 0.230 | 0.087 | 14.355 | 0.256 | 0.105 | 0.058 | 0.000 | 0.984 | 0.286 | 9.698 | 18.863 |
| NoHistory_MAPPO | 8.109 | 0.217 | 0.029 | 8.987 | 0.345 | 0.238 | 0.070 | 14.130 | 0.287 | 0.105 | 0.089 | 0.000 | 0.986 | 0.279 | 6.729 | 14.191 |
| NoHistory_IPPO | 8.012 | 0.208 | 0.019 | 8.225 | 0.319 | 0.222 | 0.076 | 13.610 | 0.286 | 0.092 | 0.075 | 0.000 | 0.987 | 0.273 | 6.530 | 14.804 |

| Contrast | metric | mean | S2 / S3 / S6 | pairs + / - | verdict |
|---|---|---|---|---|---|
| MAPPO - IPPO | Transformer | E1 | -0.159 | 0.040 / -0.546 / 0.031 | 7 / 8 | MIXED |
| MAPPO - IPPO | Transformer | P1 | -0.011 | -0.007 / -0.049 / 0.023 | 9 / 6 | MIXED |
| MAPPO - IPPO | Transformer | joint_protection | 0.001 | 0.000 / -0.005 / 0.007 | 9 / 5 | MIXED |
| MAPPO - IPPO | Transformer | cost_per_bundle | -0.083 | -0.591 / 0.792 / -0.449 | 3 / 12 | descriptive |
| MAPPO - IPPO | Transformer | denial_rate | -0.003 | -0.013 / 0.022 / -0.017 | 7 / 8 | descriptive |
| MAPPO - IPPO | Transformer | handoffs_reserved_per_bundle | -0.053 | -0.036 / -0.105 / -0.019 | 5 / 8 | descriptive |
| MAPPO - IPPO | Transformer | redirects_engaged_per_bundle | -0.014 | -0.001 / -0.032 / -0.008 | 6 / 7 | descriptive |
| MAPPO - IPPO | NoHistory | E1 | 0.097 | -0.445 / 0.258 / 0.478 | 10 / 5 | MIXED |
| MAPPO - IPPO | NoHistory | P1 | 0.010 | -0.012 / 0.046 / -0.004 | 11 / 4 | MIXED |
| MAPPO - IPPO | NoHistory | joint_protection | 0.010 | 0.005 / 0.027 / -0.003 | 8 / 3 | MIXED |
| MAPPO - IPPO | NoHistory | cost_per_bundle | 0.762 | 0.216 / -0.373 / 2.443 | 8 / 7 | descriptive |
| MAPPO - IPPO | NoHistory | denial_rate | -0.006 | -0.011 / -0.019 / 0.012 | 6 / 9 | descriptive |
| MAPPO - IPPO | NoHistory | handoffs_reserved_per_bundle | 0.000 | -0.104 / 0.085 / 0.020 | 8 / 7 | descriptive |
| MAPPO - IPPO | NoHistory | redirects_engaged_per_bundle | 0.013 | 0.012 / 0.022 / 0.004 | 11 / 4 | descriptive |
| Transformer - NoHistory | MAPPO | E1 | 1.434 | 1.857 / 0.487 / 1.959 | 12 / 3 | CONSISTENT + |
| Transformer - NoHistory | MAPPO | P1 | 0.042 | 0.069 / -0.058 / 0.114 | 10 / 5 | MIXED |
| Transformer - NoHistory | MAPPO | joint_protection | 0.011 | 0.015 / -0.038 / 0.055 | 8 / 5 | MIXED |
| Transformer - NoHistory | MAPPO | cost_per_bundle | -0.150 | -0.649 / 1.014 / -0.817 | 6 / 9 | descriptive |
| Transformer - NoHistory | MAPPO | denial_rate | 0.014 | 0.009 / 0.034 / -0.001 | 8 / 7 | descriptive |
| Transformer - NoHistory | MAPPO | handoffs_reserved_per_bundle | -0.084 | -0.028 / -0.216 / -0.007 | 5 / 9 | descriptive |
| Transformer - NoHistory | MAPPO | redirects_engaged_per_bundle | -0.014 | 0.023 / -0.067 / 0.003 | 6 / 8 | descriptive |
| Transformer - NoHistory | IPPO | E1 | 1.690 | 1.372 / 1.292 / 2.407 | 14 / 1 | CONSISTENT + |
| Transformer - NoHistory | IPPO | P1 | 0.063 | 0.063 / 0.037 / 0.087 | 11 / 4 | CONSISTENT + |
| Transformer - NoHistory | IPPO | joint_protection | 0.019 | 0.020 / -0.006 / 0.045 | 10 / 3 | MIXED |
| Transformer - NoHistory | IPPO | cost_per_bundle | 0.694 | 0.158 / -0.151 / 2.076 | 11 / 4 | descriptive |
| Transformer - NoHistory | IPPO | denial_rate | 0.010 | 0.010 / -0.008 / 0.029 | 11 / 4 | descriptive |
| Transformer - NoHistory | IPPO | handoffs_reserved_per_bundle | -0.031 | -0.096 / -0.027 / 0.031 | 6 / 9 | descriptive |
| Transformer - NoHistory | IPPO | redirects_engaged_per_bundle | 0.013 | 0.036 / -0.013 / 0.015 | 8 / 7 | descriptive |
| interaction (TM - TI) - (NM - NI) | E1 | -0.256 | 0.485 / -0.805 / -0.447 | 6 / 9 | MIXED |
| interaction (TM - TI) - (NM - NI) | P1 | -0.021 | 0.006 / -0.095 / 0.027 | 6 / 9 | MIXED |
| interaction (TM - TI) - (NM - NI) | joint_protection | -0.009 | -0.005 / -0.032 / 0.010 | 5 / 9 | MIXED |

## Setting K2_dead0

| Arm | E1 | P1 | joint_protection | cost_per_bundle | cost_per_tick | cost_per_command | denial_rate | high_agent_ticks_per_bundle | handoffs_reserved_per_bundle | redirects_engaged_per_bundle | lure_chains_per_bundle | capacity_blocks_per_bundle | useful_high_share | exposed | depth | reward_per_bundle |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| allpos_MAPPO | 10.200 | 0.283 | 0.053 | 9.825 | 0.367 | 0.253 | 0.000 | 15.663 | 0.203 | 0.102 | 0.065 | 0.000 | 0.977 | 0.278 | 9.987 | 19.417 |
| allpos_IPPO | 10.484 | 0.297 | 0.061 | 10.141 | 0.373 | 0.256 | 0.000 | 16.703 | 0.254 | 0.125 | 0.083 | 0.000 | 0.978 | 0.296 | 10.001 | 19.558 |
| NoHistory_MAPPO | 8.704 | 0.242 | 0.043 | 10.074 | 0.382 | 0.261 | 0.000 | 16.306 | 0.279 | 0.122 | 0.107 | 0.001 | 0.983 | 0.293 | 6.971 | 14.509 |
| NoHistory_IPPO | 8.749 | 0.238 | 0.037 | 9.432 | 0.359 | 0.247 | 0.000 | 16.038 | 0.301 | 0.115 | 0.103 | 0.000 | 0.983 | 0.288 | 6.811 | 15.375 |

| Contrast | metric | mean | S2 / S3 / S6 | pairs + / - | verdict |
|---|---|---|---|---|---|
| MAPPO - IPPO | Transformer | E1 | -0.283 | -0.274 / -0.546 / -0.029 | 6 / 9 | descriptive |
| MAPPO - IPPO | Transformer | P1 | -0.014 | -0.015 / -0.051 / 0.024 | 7 / 8 | descriptive |
| MAPPO - IPPO | Transformer | joint_protection | -0.007 | -0.012 / -0.019 / 0.009 | 7 / 8 | descriptive |
| MAPPO - IPPO | Transformer | cost_per_bundle | -0.316 | -1.033 / 0.785 / -0.701 | 4 / 11 | descriptive |
| MAPPO - IPPO | Transformer | denial_rate | 0.000 | 0.000 / 0.000 / 0.000 | 0 / 0 | descriptive |
| MAPPO - IPPO | Transformer | handoffs_reserved_per_bundle | -0.051 | -0.036 / -0.102 / -0.015 | 6 / 8 | descriptive |
| MAPPO - IPPO | Transformer | redirects_engaged_per_bundle | -0.023 | -0.022 / -0.035 / -0.012 | 5 / 8 | descriptive |
| MAPPO - IPPO | NoHistory | E1 | -0.045 | -0.662 / 0.049 / 0.477 | 7 / 8 | descriptive |
| MAPPO - IPPO | NoHistory | P1 | 0.004 | -0.021 / 0.039 / -0.006 | 10 / 5 | descriptive |
| MAPPO - IPPO | NoHistory | joint_protection | 0.006 | -0.001 / 0.025 / -0.005 | 8 / 4 | descriptive |
| MAPPO - IPPO | NoHistory | cost_per_bundle | 0.642 | -0.109 / -0.490 / 2.525 | 8 / 7 | descriptive |
| MAPPO - IPPO | NoHistory | denial_rate | 0.000 | 0.000 / 0.000 / 0.000 | 0 / 0 | descriptive |
| MAPPO - IPPO | NoHistory | handoffs_reserved_per_bundle | -0.022 | -0.136 / 0.049 / 0.020 | 9 / 6 | descriptive |
| MAPPO - IPPO | NoHistory | redirects_engaged_per_bundle | 0.007 | -0.003 / 0.013 / 0.012 | 11 / 4 | descriptive |
| Transformer - NoHistory | MAPPO | E1 | 1.497 | 1.819 / 0.659 / 2.013 | 14 / 1 | descriptive |
| Transformer - NoHistory | MAPPO | P1 | 0.041 | 0.063 / -0.060 / 0.121 | 10 / 5 | descriptive |
| Transformer - NoHistory | MAPPO | joint_protection | 0.010 | 0.009 / -0.040 / 0.062 | 8 / 7 | descriptive |
| Transformer - NoHistory | MAPPO | cost_per_bundle | -0.249 | -0.837 / 1.002 / -0.911 | 7 / 8 | descriptive |
| Transformer - NoHistory | MAPPO | denial_rate | 0.000 | 0.000 / 0.000 / 0.000 | 0 / 0 | descriptive |
| Transformer - NoHistory | MAPPO | handoffs_reserved_per_bundle | -0.076 | -0.022 / -0.197 / -0.008 | 6 / 9 | descriptive |
| Transformer - NoHistory | MAPPO | redirects_engaged_per_bundle | -0.021 | 0.016 / -0.073 / -0.004 | 6 / 9 | descriptive |
| Transformer - NoHistory | IPPO | E1 | 1.735 | 1.431 / 1.254 / 2.518 | 14 / 1 | descriptive |
| Transformer - NoHistory | IPPO | P1 | 0.059 | 0.057 / 0.030 / 0.091 | 12 / 3 | descriptive |
| Transformer - NoHistory | IPPO | joint_protection | 0.024 | 0.020 / 0.004 / 0.047 | 11 / 4 | descriptive |
| Transformer - NoHistory | IPPO | cost_per_bundle | 0.709 | 0.087 / -0.273 / 2.315 | 9 / 6 | descriptive |
| Transformer - NoHistory | IPPO | denial_rate | 0.000 | 0.000 / 0.000 / 0.000 | 0 / 0 | descriptive |
| Transformer - NoHistory | IPPO | handoffs_reserved_per_bundle | -0.047 | -0.122 / -0.046 / 0.027 | 6 / 9 | descriptive |
| Transformer - NoHistory | IPPO | redirects_engaged_per_bundle | 0.010 | 0.034 / -0.025 / 0.020 | 9 / 5 | descriptive |
| interaction (TM - TI) - (NM - NI) | E1 | -0.238 | 0.387 / -0.595 / -0.506 | 5 / 10 | descriptive |
| interaction (TM - TI) - (NM - NI) | P1 | -0.018 | 0.006 / -0.090 / 0.029 | 6 / 9 | descriptive |
| interaction (TM - TI) - (NM - NI) | joint_protection | -0.014 | -0.011 / -0.045 / 0.015 | 6 / 9 | descriptive |

## Setting K1_dead0.4

| Arm | E1 | P1 | joint_protection | cost_per_bundle | cost_per_tick | cost_per_command | denial_rate | high_agent_ticks_per_bundle | handoffs_reserved_per_bundle | redirects_engaged_per_bundle | lure_chains_per_bundle | capacity_blocks_per_bundle | useful_high_share | exposed | depth | reward_per_bundle |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| allpos_MAPPO | 6.609 | 0.140 | 0.001 | 8.694 | 0.344 | 0.241 | 0.083 | 13.823 | 0.125 | 0.056 | 0.036 | 0.000 | 0.980 | 0.534 | 7.226 | 6.406 |
| allpos_IPPO | 6.951 | 0.154 | 0.003 | 8.718 | 0.340 | 0.237 | 0.086 | 14.386 | 0.164 | 0.063 | 0.045 | 0.000 | 0.983 | 0.531 | 7.276 | 7.299 |
| NoHistory_MAPPO | 6.054 | 0.130 | 0.006 | 8.832 | 0.350 | 0.244 | 0.070 | 14.068 | 0.215 | 0.078 | 0.069 | 0.000 | 0.987 | 0.504 | 4.775 | 5.068 |
| NoHistory_IPPO | 5.900 | 0.112 | 0.002 | 8.008 | 0.322 | 0.225 | 0.077 | 13.419 | 0.216 | 0.070 | 0.057 | 0.000 | 0.987 | 0.501 | 4.564 | 5.467 |

| Contrast | metric | mean | S2 / S3 / S6 | pairs + / - | verdict |
|---|---|---|---|---|---|
| MAPPO - IPPO | Transformer | E1 | -0.343 | -0.725 / -0.304 / 0.001 | 6 / 9 | descriptive |
| MAPPO - IPPO | Transformer | P1 | -0.014 | -0.027 / -0.027 / 0.013 | 7 / 8 | descriptive |
| MAPPO - IPPO | Transformer | joint_protection | -0.002 | -0.001 / -0.001 / -0.003 | 2 / 6 | descriptive |
| MAPPO - IPPO | Transformer | cost_per_bundle | -0.024 | -0.679 / 0.859 / -0.252 | 5 / 10 | descriptive |
| MAPPO - IPPO | Transformer | denial_rate | -0.004 | -0.012 / 0.022 / -0.021 | 7 / 8 | descriptive |
| MAPPO - IPPO | Transformer | handoffs_reserved_per_bundle | -0.039 | -0.033 / -0.075 / -0.009 | 4 / 9 | descriptive |
| MAPPO - IPPO | Transformer | redirects_engaged_per_bundle | -0.007 | 0.005 / -0.025 / -0.002 | 4 / 8 | descriptive |
| MAPPO - IPPO | NoHistory | E1 | 0.154 | -0.004 / -0.040 / 0.505 | 6 / 9 | descriptive |
| MAPPO - IPPO | NoHistory | P1 | 0.018 | -0.011 / 0.024 / 0.040 | 10 / 4 | descriptive |
| MAPPO - IPPO | NoHistory | joint_protection | 0.004 | 0.000 / 0.011 / 0.001 | 5 / 2 | descriptive |
| MAPPO - IPPO | NoHistory | cost_per_bundle | 0.824 | 0.308 / -0.456 / 2.622 | 8 / 7 | descriptive |
| MAPPO - IPPO | NoHistory | denial_rate | -0.008 | -0.015 / -0.020 / 0.012 | 6 / 9 | descriptive |
| MAPPO - IPPO | NoHistory | handoffs_reserved_per_bundle | -0.001 | -0.063 / 0.055 / 0.006 | 8 / 6 | descriptive |
| MAPPO - IPPO | NoHistory | redirects_engaged_per_bundle | 0.009 | 0.013 / 0.014 / -0.000 | 7 / 5 | descriptive |
| Transformer - NoHistory | MAPPO | E1 | 0.555 | 0.028 / 0.916 / 0.721 | 11 / 4 | descriptive |
| Transformer - NoHistory | MAPPO | P1 | 0.011 | 0.005 / -0.003 / 0.031 | 8 / 7 | descriptive |
| Transformer - NoHistory | MAPPO | joint_protection | -0.005 | 0.000 / -0.013 / -0.001 | 2 / 4 | descriptive |
| Transformer - NoHistory | MAPPO | cost_per_bundle | -0.139 | -0.814 / 1.170 / -0.772 | 5 / 10 | descriptive |
| Transformer - NoHistory | MAPPO | denial_rate | 0.013 | 0.008 / 0.033 / -0.002 | 8 / 7 | descriptive |
| Transformer - NoHistory | MAPPO | handoffs_reserved_per_bundle | -0.090 | -0.089 / -0.176 / -0.004 | 3 / 10 | descriptive |
| Transformer - NoHistory | MAPPO | redirects_engaged_per_bundle | -0.023 | -0.016 / -0.053 / 0.002 | 4 / 8 | descriptive |
| Transformer - NoHistory | IPPO | E1 | 1.051 | 0.749 / 1.180 / 1.226 | 14 / 1 | descriptive |
| Transformer - NoHistory | IPPO | P1 | 0.042 | 0.021 / 0.048 / 0.058 | 12 / 3 | descriptive |
| Transformer - NoHistory | IPPO | joint_protection | 0.001 | 0.002 / -0.002 / 0.003 | 6 / 2 | descriptive |
| Transformer - NoHistory | IPPO | cost_per_bundle | 0.710 | 0.173 / -0.146 / 2.101 | 11 / 4 | descriptive |
| Transformer - NoHistory | IPPO | denial_rate | 0.009 | 0.005 / -0.009 / 0.030 | 9 / 6 | descriptive |
| Transformer - NoHistory | IPPO | handoffs_reserved_per_bundle | -0.052 | -0.120 / -0.046 / 0.011 | 6 / 9 | descriptive |
| Transformer - NoHistory | IPPO | redirects_engaged_per_bundle | -0.007 | -0.009 / -0.015 / 0.004 | 9 / 6 | descriptive |
| interaction (TM - TI) - (NM - NI) | E1 | -0.496 | -0.721 / -0.263 / -0.505 | 7 / 8 | descriptive |
| interaction (TM - TI) - (NM - NI) | P1 | -0.032 | -0.016 / -0.051 / -0.027 | 6 / 9 | descriptive |
| interaction (TM - TI) - (NM - NI) | joint_protection | -0.006 | -0.001 / -0.012 / -0.004 | 2 / 8 | descriptive |

## Setting K2_dead0.4

| Arm | E1 | P1 | joint_protection | cost_per_bundle | cost_per_tick | cost_per_command | denial_rate | high_agent_ticks_per_bundle | handoffs_reserved_per_bundle | redirects_engaged_per_bundle | lure_chains_per_bundle | capacity_blocks_per_bundle | useful_high_share | exposed | depth | reward_per_bundle |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| allpos_MAPPO | 7.212 | 0.162 | 0.011 | 9.644 | 0.376 | 0.262 | 0.000 | 15.747 | 0.123 | 0.065 | 0.048 | 0.000 | 0.978 | 0.540 | 7.436 | 6.920 |
| allpos_IPPO | 7.660 | 0.183 | 0.023 | 9.936 | 0.382 | 0.264 | 0.000 | 16.725 | 0.158 | 0.082 | 0.068 | 0.000 | 0.976 | 0.537 | 7.566 | 7.883 |
| NoHistory_MAPPO | 6.667 | 0.155 | 0.020 | 9.934 | 0.389 | 0.268 | 0.000 | 16.291 | 0.207 | 0.094 | 0.086 | 0.000 | 0.984 | 0.515 | 5.021 | 5.449 |
| NoHistory_IPPO | 6.686 | 0.147 | 0.017 | 9.238 | 0.363 | 0.251 | 0.000 | 15.891 | 0.231 | 0.096 | 0.088 | 0.000 | 0.983 | 0.504 | 4.880 | 6.303 |

| Contrast | metric | mean | S2 / S3 / S6 | pairs + / - | verdict |
|---|---|---|---|---|---|
| MAPPO - IPPO | Transformer | E1 | -0.448 | -0.999 / -0.329 / -0.016 | 6 / 9 | descriptive |
| MAPPO - IPPO | Transformer | P1 | -0.021 | -0.040 / -0.035 / 0.012 | 8 / 7 | descriptive |
| MAPPO - IPPO | Transformer | joint_protection | -0.012 | -0.014 / -0.017 / -0.003 | 4 / 8 | descriptive |
| MAPPO - IPPO | Transformer | cost_per_bundle | -0.292 | -1.125 / 0.833 / -0.584 | 5 / 10 | descriptive |
| MAPPO - IPPO | Transformer | denial_rate | 0.000 | 0.000 / 0.000 / 0.000 | 0 / 0 | descriptive |
| MAPPO - IPPO | Transformer | handoffs_reserved_per_bundle | -0.035 | -0.027 / -0.071 / -0.007 | 4 / 10 | descriptive |
| MAPPO - IPPO | Transformer | redirects_engaged_per_bundle | -0.017 | -0.018 / -0.028 / -0.004 | 4 / 10 | descriptive |
| MAPPO - IPPO | NoHistory | E1 | -0.019 | -0.355 / -0.242 / 0.540 | 6 / 9 | descriptive |
| MAPPO - IPPO | NoHistory | P1 | 0.008 | -0.034 / 0.012 / 0.044 | 9 / 5 | descriptive |
| MAPPO - IPPO | NoHistory | joint_protection | 0.003 | 0.002 / 0.007 / 0.001 | 6 / 4 | descriptive |
| MAPPO - IPPO | NoHistory | cost_per_bundle | 0.697 | -0.021 / -0.593 / 2.704 | 8 / 7 | descriptive |
| MAPPO - IPPO | NoHistory | denial_rate | 0.000 | 0.000 / 0.000 / 0.000 | 0 / 0 | descriptive |
| MAPPO - IPPO | NoHistory | handoffs_reserved_per_bundle | -0.024 | -0.102 / 0.021 / 0.009 | 9 / 5 | descriptive |
| MAPPO - IPPO | NoHistory | redirects_engaged_per_bundle | -0.002 | -0.009 / 0.002 / 0.001 | 9 / 5 | descriptive |
| Transformer - NoHistory | MAPPO | E1 | 0.545 | -0.082 / 1.032 / 0.687 | 11 / 4 | descriptive |
| Transformer - NoHistory | MAPPO | P1 | 0.007 | -0.002 / -0.006 / 0.030 | 8 / 7 | descriptive |
| Transformer - NoHistory | MAPPO | joint_protection | -0.009 | -0.012 / -0.013 / -0.001 | 5 / 6 | descriptive |
| Transformer - NoHistory | MAPPO | cost_per_bundle | -0.290 | -1.102 / 1.147 / -0.916 | 7 / 8 | descriptive |
| Transformer - NoHistory | MAPPO | denial_rate | 0.000 | 0.000 / 0.000 / 0.000 | 0 / 0 | descriptive |
| Transformer - NoHistory | MAPPO | handoffs_reserved_per_bundle | -0.084 | -0.087 / -0.157 / -0.008 | 4 / 11 | descriptive |
| Transformer - NoHistory | MAPPO | redirects_engaged_per_bundle | -0.029 | -0.029 / -0.056 / -0.000 | 4 / 10 | descriptive |
| Transformer - NoHistory | IPPO | E1 | 0.974 | 0.561 / 1.119 / 1.242 | 13 / 2 | descriptive |
| Transformer - NoHistory | IPPO | P1 | 0.036 | 0.005 / 0.041 / 0.062 | 12 / 3 | descriptive |
| Transformer - NoHistory | IPPO | joint_protection | 0.006 | 0.004 / 0.011 / 0.003 | 6 / 5 | descriptive |
| Transformer - NoHistory | IPPO | cost_per_bundle | 0.698 | 0.002 / -0.279 / 2.372 | 9 / 6 | descriptive |
| Transformer - NoHistory | IPPO | denial_rate | 0.000 | 0.000 / 0.000 / 0.000 | 0 / 0 | descriptive |
| Transformer - NoHistory | IPPO | handoffs_reserved_per_bundle | -0.073 | -0.162 / -0.065 / 0.009 | 6 / 9 | descriptive |
| Transformer - NoHistory | IPPO | redirects_engaged_per_bundle | -0.014 | -0.020 / -0.027 / 0.005 | 10 / 4 | descriptive |
| interaction (TM - TI) - (NM - NI) | E1 | -0.429 | -0.644 / -0.087 / -0.556 | 9 / 6 | descriptive |
| interaction (TM - TI) - (NM - NI) | P1 | -0.029 | -0.007 / -0.047 / -0.032 | 6 / 9 | descriptive |
| interaction (TM - TI) - (NM - NI) | joint_protection | -0.015 | -0.016 / -0.024 / -0.004 | 4 / 8 | descriptive |

## Attack pairs (primary setting; per-stream E1 and P1 pooled over the folds and seeds where the pair appears)

- 1_autostart_localaccount + 2_cron (folds S3, S6): NoHistory_IPPO E1 7.049, NoHistory_IPPO P1 0.289, NoHistory_MAPPO E1 7.488, NoHistory_MAPPO P1 0.353, allpos_IPPO E1 9.046, allpos_IPPO P1 0.354, allpos_MAPPO E1 8.807, allpos_MAPPO P1 0.363
- 1_autostart_localaccount + 3_ssh_apt (folds S2, S6): NoHistory_IPPO E1 9.076, NoHistory_IPPO P1 0.133, NoHistory_MAPPO E1 9.188, NoHistory_MAPPO P1 0.141, allpos_IPPO E1 11.202, allpos_IPPO P1 0.246, allpos_MAPPO E1 11.382, allpos_MAPPO P1 0.236
- 1_autostart_localaccount + 6_macro_binary (folds S2, S3): NoHistory_IPPO E1 8.067, NoHistory_IPPO P1 0.234, NoHistory_MAPPO E1 7.861, NoHistory_MAPPO P1 0.214, allpos_IPPO E1 9.395, allpos_IPPO P1 0.254, allpos_MAPPO E1 9.106, allpos_MAPPO P1 0.248
- 2_cron + 3_ssh_apt (folds S6): NoHistory_IPPO E1 8.547, NoHistory_IPPO P1 0.349, NoHistory_MAPPO E1 8.802, NoHistory_MAPPO P1 0.291, allpos_IPPO E1 10.816, allpos_IPPO P1 0.408, allpos_MAPPO E1 10.826, allpos_MAPPO P1 0.421
- 2_cron + 6_macro_binary (folds S3): NoHistory_IPPO E1 6.398, NoHistory_IPPO P1 0.121, NoHistory_MAPPO E1 6.834, NoHistory_MAPPO P1 0.178, allpos_IPPO E1 7.101, allpos_IPPO P1 0.183, allpos_MAPPO E1 6.045, allpos_MAPPO P1 0.066
- 3_ssh_apt + 6_macro_binary (folds S2): NoHistory_IPPO E1 8.775, NoHistory_IPPO P1 0.087, NoHistory_MAPPO E1 8.268, NoHistory_MAPPO P1 0.074, allpos_IPPO E1 10.111, allpos_IPPO P1 0.132, allpos_MAPPO E1 10.424, allpos_MAPPO P1 0.153
