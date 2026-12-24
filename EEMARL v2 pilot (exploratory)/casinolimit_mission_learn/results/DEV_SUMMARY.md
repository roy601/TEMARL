# CasinoLimit mission learning study: DEVELOPMENT summary (validation attackers)

Development result: the validation attackers chose checkpoints and every design value; not an independent evaluation.

## Final policy (after all updates), validation

| Arm | P1 | E1 | depth | cost_per_engaged |
|---|---:|---:|---:|---:|
| IPPO_silent | 0.002 | 16.194 | 6.560 | 0.174 |
| IPPO_comm | 0.171 | 18.049 | 6.923 | 0.319 |
| MAPPO_comm | 0.235 | 18.439 | 7.048 | 0.385 |
| IPPO_CF_comm | 0.008 | 16.135 | 6.566 | 0.172 |
| MAPPO_CF_comm | 0.099 | 17.080 | 6.755 | 0.235 |
| MAPPO_CF_silent | 0.002 | 16.714 | 6.727 | 0.183 |
| rule: best_fixed | 0.009 | 18.528 | 7.059 | 0.726 |
| rule: independent_patrol | 0.028 | 12.754 | 5.907 | 1.270 |
| rule: coordinated_messages | 0.315 | 20.141 | 7.385 | 0.492 |
| rule: centralized_rule | 0.336 | 19.717 | 7.448 | 0.536 |
| rule: oracle_reference | 0.427 | 20.020 | 7.415 | 0.874 |

Learned arms: mean over 5 folds x 5 seeds. Rules: pooled over the same bundles.

### MAPPO_CF_comm - IPPO_comm (central critic + CF credit vs plain IPPO (both with messages))

| Fold | P1 | E1 | depth | cost_per_engaged |
|---|---:|---:|---:|---:|
| CL1 | -0.073 | -0.444 | -0.115 | -0.087 |
| CL2 | -0.116 | -1.252 | -0.230 | -0.128 |
| CL3 | -0.144 | -1.191 | -0.254 | -0.110 |
| CL4 | +0.030 | +0.493 | +0.143 | -0.003 |
| CL5 | -0.062 | -2.452 | -0.385 | -0.092 |

### MAPPO_CF_comm - IPPO_CF_comm (central critic, same CF credit)

| Fold | P1 | E1 | depth | cost_per_engaged |
|---|---:|---:|---:|---:|
| CL1 | +0.092 | +0.806 | +0.122 | +0.077 |
| CL2 | +0.076 | +0.587 | +0.196 | +0.040 |
| CL3 | +0.072 | +0.531 | +0.109 | +0.028 |
| CL4 | +0.144 | +2.043 | +0.352 | +0.121 |
| CL5 | +0.067 | +0.756 | +0.163 | +0.049 |

### IPPO_CF_comm - IPPO_comm (CF credit, same local critic)

| Fold | P1 | E1 | depth | cost_per_engaged |
|---|---:|---:|---:|---:|
| CL1 | -0.165 | -1.250 | -0.237 | -0.164 |
| CL2 | -0.191 | -1.839 | -0.426 | -0.168 |
| CL3 | -0.215 | -1.722 | -0.363 | -0.139 |
| CL4 | -0.115 | -1.550 | -0.209 | -0.125 |
| CL5 | -0.128 | -3.207 | -0.548 | -0.141 |

### MAPPO_comm - IPPO_comm (central critic, same GAE credit)

| Fold | P1 | E1 | depth | cost_per_engaged |
|---|---:|---:|---:|---:|
| CL1 | +0.032 | -0.031 | +0.031 | +0.038 |
| CL2 | -0.071 | -1.113 | -0.209 | -0.065 |
| CL3 | +0.162 | +0.776 | +0.193 | +0.140 |
| CL4 | +0.056 | +0.654 | +0.150 | +0.059 |
| CL5 | +0.138 | +1.665 | +0.459 | +0.157 |

### IPPO_comm - IPPO_silent (messages, IPPO)

| Fold | P1 | E1 | depth | cost_per_engaged |
|---|---:|---:|---:|---:|
| CL1 | +0.171 | +1.743 | +0.376 | +0.173 |
| CL2 | +0.200 | +1.965 | +0.459 | +0.164 |
| CL3 | +0.215 | +1.767 | +0.350 | +0.146 |
| CL4 | +0.115 | +1.622 | +0.148 | +0.140 |
| CL5 | +0.143 | +2.178 | +0.483 | +0.103 |

### MAPPO_CF_comm - MAPPO_CF_silent (messages, MAPPO_CF)

| Fold | P1 | E1 | depth | cost_per_engaged |
|---|---:|---:|---:|---:|
| CL1 | +0.098 | +0.854 | +0.146 | +0.080 |
| CL2 | +0.084 | -0.154 | +0.006 | +0.038 |
| CL3 | +0.072 | +0.065 | -0.044 | +0.022 |
| CL4 | +0.144 | +1.470 | +0.026 | +0.125 |
| CL5 | +0.081 | -0.409 | +0.004 | -0.004 |

## Validation-selected checkpoint (updates >= 10; selection on the same data: optimistic)

| Arm | P1 | E1 | depth | cost_per_engaged |
|---|---:|---:|---:|---:|
| IPPO_silent | 0.002 | 16.631 | 6.616 | 0.207 |
| IPPO_comm | 0.300 | 20.166 | 7.386 | 0.484 |
| MAPPO_comm | 0.302 | 20.185 | 7.387 | 0.485 |
| IPPO_CF_comm | 0.279 | 19.816 | 7.326 | 0.467 |
| MAPPO_CF_comm | 0.284 | 19.767 | 7.327 | 0.461 |
| MAPPO_CF_silent | 0.002 | 17.073 | 6.751 | 0.210 |

Learned arms: mean over 5 folds x 5 seeds. Rules: pooled over the same bundles.

### MAPPO_CF_comm - IPPO_comm (central critic + CF credit vs plain IPPO (both with messages))

| Fold | P1 | E1 | depth | cost_per_engaged |
|---|---:|---:|---:|---:|
| CL1 | -0.022 | -0.213 | -0.063 | -0.012 |
| CL2 | -0.013 | -0.941 | -0.063 | -0.033 |
| CL3 | -0.041 | -0.552 | -0.065 | -0.035 |
| CL4 | +0.000 | -0.170 | -0.039 | -0.029 |
| CL5 | -0.007 | -0.117 | -0.065 | -0.005 |

### MAPPO_CF_comm - IPPO_CF_comm (central critic, same CF credit)

| Fold | P1 | E1 | depth | cost_per_engaged |
|---|---:|---:|---:|---:|
| CL1 | +0.006 | +0.026 | +0.002 | +0.001 |
| CL2 | -0.004 | -0.441 | -0.024 | -0.024 |
| CL3 | +0.013 | +0.117 | +0.009 | +0.010 |
| CL4 | +0.000 | -0.106 | -0.019 | -0.020 |
| CL5 | +0.010 | +0.159 | +0.033 | +0.004 |

### IPPO_CF_comm - IPPO_comm (CF credit, same local critic)

| Fold | P1 | E1 | depth | cost_per_engaged |
|---|---:|---:|---:|---:|
| CL1 | -0.029 | -0.239 | -0.065 | -0.012 |
| CL2 | -0.009 | -0.500 | -0.039 | -0.008 |
| CL3 | -0.054 | -0.669 | -0.074 | -0.044 |
| CL4 | +0.000 | -0.065 | -0.020 | -0.009 |
| CL5 | -0.017 | -0.276 | -0.098 | -0.009 |

### MAPPO_comm - IPPO_comm (central critic, same GAE credit)

| Fold | P1 | E1 | depth | cost_per_engaged |
|---|---:|---:|---:|---:|
| CL1 | +0.003 | +0.150 | +0.017 | +0.010 |
| CL2 | -0.004 | -0.078 | -0.004 | +0.003 |
| CL3 | +0.003 | -0.061 | +0.002 | -0.003 |
| CL4 | +0.000 | +0.031 | -0.020 | +0.002 |
| CL5 | +0.007 | +0.052 | +0.013 | -0.005 |

### IPPO_comm - IPPO_silent (messages, IPPO)

| Fold | P1 | E1 | depth | cost_per_engaged |
|---|---:|---:|---:|---:|
| CL1 | +0.314 | +3.037 | +0.619 | +0.308 |
| CL2 | +0.209 | +2.283 | +0.520 | +0.162 |
| CL3 | +0.397 | +3.248 | +0.661 | +0.360 |
| CL4 | +0.204 | +3.261 | +0.589 | +0.256 |
| CL5 | +0.365 | +5.846 | +1.459 | +0.301 |

### MAPPO_CF_comm - MAPPO_CF_silent (messages, MAPPO_CF)

| Fold | P1 | E1 | depth | cost_per_engaged |
|---|---:|---:|---:|---:|
| CL1 | +0.292 | +2.878 | +0.576 | +0.301 |
| CL2 | +0.196 | +0.593 | +0.265 | +0.132 |
| CL3 | +0.356 | +2.378 | +0.470 | +0.322 |
| CL4 | +0.204 | +2.511 | +0.257 | +0.232 |
| CL5 | +0.358 | +5.115 | +1.307 | +0.269 |

## Behaviour clone of the coordinated rule, before PPO

| Arm | P1 | E1 | depth | cost_per_engaged |
|---|---:|---:|---:|---:|
| IPPO_silent | 0.002 | 16.680 | 6.613 | 0.222 |
| IPPO_comm | 0.299 | 20.156 | 7.388 | 0.492 |
| MAPPO_comm | 0.299 | 20.156 | 7.388 | 0.492 |
| IPPO_CF_comm | 0.299 | 20.156 | 7.388 | 0.492 |
| MAPPO_CF_comm | 0.299 | 20.156 | 7.388 | 0.492 |
| MAPPO_CF_silent | 0.002 | 16.680 | 6.613 | 0.222 |

Learned arms: mean over 5 folds x 5 seeds. Rules: pooled over the same bundles.

### MAPPO_CF_comm - IPPO_comm (central critic + CF credit vs plain IPPO (both with messages))

| Fold | P1 | E1 | depth | cost_per_engaged |
|---|---:|---:|---:|---:|
| CL1 | +0.000 | +0.000 | +0.000 | +0.000 |
| CL2 | +0.000 | +0.000 | +0.000 | +0.000 |
| CL3 | +0.000 | +0.000 | +0.000 | +0.000 |
| CL4 | +0.000 | +0.000 | +0.000 | +0.000 |
| CL5 | +0.000 | +0.000 | +0.000 | +0.000 |

### MAPPO_CF_comm - IPPO_CF_comm (central critic, same CF credit)

| Fold | P1 | E1 | depth | cost_per_engaged |
|---|---:|---:|---:|---:|
| CL1 | +0.000 | +0.000 | +0.000 | +0.000 |
| CL2 | +0.000 | +0.000 | +0.000 | +0.000 |
| CL3 | +0.000 | +0.000 | +0.000 | +0.000 |
| CL4 | +0.000 | +0.000 | +0.000 | +0.000 |
| CL5 | +0.000 | +0.000 | +0.000 | +0.000 |

### IPPO_CF_comm - IPPO_comm (CF credit, same local critic)

| Fold | P1 | E1 | depth | cost_per_engaged |
|---|---:|---:|---:|---:|
| CL1 | +0.000 | +0.000 | +0.000 | +0.000 |
| CL2 | +0.000 | +0.000 | +0.000 | +0.000 |
| CL3 | +0.000 | +0.000 | +0.000 | +0.000 |
| CL4 | +0.000 | +0.000 | +0.000 | +0.000 |
| CL5 | +0.000 | +0.000 | +0.000 | +0.000 |

### MAPPO_comm - IPPO_comm (central critic, same GAE credit)

| Fold | P1 | E1 | depth | cost_per_engaged |
|---|---:|---:|---:|---:|
| CL1 | +0.000 | +0.000 | +0.000 | +0.000 |
| CL2 | +0.000 | +0.000 | +0.000 | +0.000 |
| CL3 | +0.000 | +0.000 | +0.000 | +0.000 |
| CL4 | +0.000 | +0.000 | +0.000 | +0.000 |
| CL5 | +0.000 | +0.000 | +0.000 | +0.000 |

### IPPO_comm - IPPO_silent (messages, IPPO)

| Fold | P1 | E1 | depth | cost_per_engaged |
|---|---:|---:|---:|---:|
| CL1 | +0.317 | +3.287 | +0.648 | +0.314 |
| CL2 | +0.200 | +2.046 | +0.481 | +0.171 |
| CL3 | +0.397 | +3.274 | +0.657 | +0.364 |
| CL4 | +0.204 | +3.315 | +0.620 | +0.262 |
| CL5 | +0.363 | +5.459 | +1.467 | +0.239 |

### MAPPO_CF_comm - MAPPO_CF_silent (messages, MAPPO_CF)

| Fold | P1 | E1 | depth | cost_per_engaged |
|---|---:|---:|---:|---:|
| CL1 | +0.317 | +3.287 | +0.648 | +0.314 |
| CL2 | +0.200 | +2.046 | +0.481 | +0.171 |
| CL3 | +0.397 | +3.274 | +0.657 | +0.364 |
| CL4 | +0.204 | +3.315 | +0.620 | +0.262 |
| CL5 | +0.363 | +5.459 | +1.467 | +0.239 |

