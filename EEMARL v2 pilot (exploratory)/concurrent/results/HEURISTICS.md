# Concurrent simulator: independent vs coordinated heuristic (engineering check)

concurrent sim 0.1 (2026-12-18). Validation runs only: 1_autostart_localaccount, 2_cron, 3_ssh_apt, 6_macro_binary (4 distinct attacks, 6 pairs; P1-eligible: 1_autostart_localaccount, 2_cron, 3_ssh_apt, 6_macro_binary).
17 schedules per pair, 20 uniform draws per run. These reuse the same 4 traces many times: an engineering check of rules and workload, not evidence.
The *_privileged rows see the current command (sealed from learned policies): a ceiling reference only.

## primary: K=1, 1-tick hold, dead-end 0, partner capacity 1

| Heuristic | E1 per stream (together / alone) | P1 (together / alone) | Cost per episode | Budget denials per tick | Unserved high wants per tick | Partner found (share of engaged lures) | Handoffs engaged | Chains | Dead ends | Capacity blocks | Same-zone ticks |
|---|---|---|---|---|---|---|---|---|---|---|---|
| independent | 6.16 / 6.96 | 0.030 / 0.025 | 8.85 | 0.089 | 0.089 | 0.187 | 0.08 | 0.07 | 1.05 | 0.00 | 0.165 |
| coordinated | 6.26 / 6.94 | 0.025 / 0.025 | 10.52 | 0.000 | 0.091 | 0.883 | 0.54 | 0.26 | 0.05 | 0.05 | 0.157 |
| independent_privileged | 13.06 / 16.84 | 0.378 / 0.550 | 10.41 | 0.085 | 0.085 | 0.171 | 0.33 | 0.24 | 4.57 | 0.00 | 0.174 |
| coordinated_privileged | 13.39 / 17.10 | 0.379 / 0.550 | 13.35 | 0.000 | 0.092 | 0.917 | 4.00 | 1.33 | 0.26 | 0.26 | 0.171 |
| protection_first_privileged | 13.99 / 17.10 | 0.504 / 0.550 | 13.21 | 0.000 | 0.115 | 0.903 | 5.24 | 1.32 | 0.40 | 0.40 | 0.177 |

Allowed information: coordinated minus independent, matched by pair, schedule and draw (per-pair means; the 6 pairs are the real units):

- E1: +0.099 (pairs better 4/6, worse 2) - 1_autostart_localaccount + 2_cron: +0.007, 1_autostart_localaccount + 3_ssh_apt: -0.062, 1_autostart_localaccount + 6_macro_binary: +0.125, 2_cron + 3_ssh_apt: -0.172, 2_cron + 6_macro_binary: +0.231, 3_ssh_apt + 6_macro_binary: +0.465
- P1: -0.006 (pairs better 2/6, worse 2) - 1_autostart_localaccount + 2_cron: +0.000, 1_autostart_localaccount + 3_ssh_apt: -0.001, 1_autostart_localaccount + 6_macro_binary: +0.000, 2_cron + 3_ssh_apt: -0.044, 2_cron + 6_macro_binary: +0.004, 3_ssh_apt + 6_macro_binary: +0.007
- cost: +1.672 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +0.788, 1_autostart_localaccount + 3_ssh_apt: +1.978, 1_autostart_localaccount + 6_macro_binary: +0.724, 2_cron + 3_ssh_apt: +3.369, 2_cron + 6_macro_binary: +1.084, 3_ssh_apt + 6_macro_binary: +2.091

Privileged (ceiling reference): coordinated minus independent, matched by pair, schedule and draw (per-pair means; the 6 pairs are the real units):

- E1: +0.324 (pairs better 4/6, worse 2) - 1_autostart_localaccount + 2_cron: +0.538, 1_autostart_localaccount + 3_ssh_apt: -0.351, 1_autostart_localaccount + 6_macro_binary: +0.724, 2_cron + 3_ssh_apt: +0.882, 2_cron + 6_macro_binary: -0.235, 3_ssh_apt + 6_macro_binary: +0.385
- P1: +0.001 (pairs better 4/6, worse 2) - 1_autostart_localaccount + 2_cron: +0.032, 1_autostart_localaccount + 3_ssh_apt: -0.069, 1_autostart_localaccount + 6_macro_binary: +0.046, 2_cron + 3_ssh_apt: +0.029, 2_cron + 6_macro_binary: -0.040, 3_ssh_apt + 6_macro_binary: +0.007
- cost: +2.936 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +1.793, 1_autostart_localaccount + 3_ssh_apt: +3.569, 1_autostart_localaccount + 6_macro_binary: +1.233, 2_cron + 3_ssh_apt: +5.769, 2_cron + 6_macro_binary: +1.466, 3_ssh_apt + 6_macro_binary: +3.787

Privileged, protection-first vs independent: coordinated minus independent, matched by pair, schedule and draw (per-pair means; the 6 pairs are the real units):

- E1: +0.927 (pairs better 5/6, worse 1) - 1_autostart_localaccount + 2_cron: +1.188, 1_autostart_localaccount + 3_ssh_apt: +0.828, 1_autostart_localaccount + 6_macro_binary: +1.512, 2_cron + 3_ssh_apt: +1.554, 2_cron + 6_macro_binary: -0.113, 3_ssh_apt + 6_macro_binary: +0.591
- P1: +0.126 (pairs better 5/6, worse 1) - 1_autostart_localaccount + 2_cron: +0.207, 1_autostart_localaccount + 3_ssh_apt: +0.094, 1_autostart_localaccount + 6_macro_binary: +0.181, 2_cron + 3_ssh_apt: +0.182, 2_cron + 6_macro_binary: -0.040, 3_ssh_apt + 6_macro_binary: +0.132
- cost: +2.802 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +1.585, 1_autostart_localaccount + 3_ssh_apt: +3.329, 1_autostart_localaccount + 6_macro_binary: +1.856, 2_cron + 3_ssh_apt: +5.072, 2_cron + 6_macro_binary: +1.229, 3_ssh_apt + 6_macro_binary: +3.742

## sensitivity: K=2

| Heuristic | E1 per stream (together / alone) | P1 (together / alone) | Cost per episode | Budget denials per tick | Unserved high wants per tick | Partner found (share of engaged lures) | Handoffs engaged | Chains | Dead ends | Capacity blocks | Same-zone ticks |
|---|---|---|---|---|---|---|---|---|---|---|---|
| independent | 6.87 / 6.96 | 0.031 / 0.025 | 10.25 | 0.000 | 0.000 | 0.210 | 0.09 | 0.08 | 1.01 | 0.00 | 0.165 |
| coordinated | 6.84 / 6.94 | 0.025 / 0.025 | 11.71 | 0.000 | 0.000 | 0.887 | 0.49 | 0.22 | 0.05 | 0.05 | 0.152 |
| independent_privileged | 14.73 / 16.84 | 0.457 / 0.550 | 12.27 | 0.000 | 0.000 | 0.205 | 0.46 | 0.34 | 4.47 | 0.00 | 0.178 |
| coordinated_privileged | 15.07 / 17.10 | 0.467 / 0.550 | 15.03 | 0.000 | 0.000 | 0.942 | 4.07 | 1.25 | 0.16 | 0.16 | 0.163 |
| protection_first_privileged | 15.45 / 17.10 | 0.531 / 0.550 | 14.82 | 0.000 | 0.000 | 0.927 | 5.51 | 1.42 | 0.27 | 0.27 | 0.173 |

Allowed information: coordinated minus independent, matched by pair, schedule and draw (per-pair means; the 6 pairs are the real units):

- E1: -0.037 (pairs better 3/6, worse 2) - 1_autostart_localaccount + 2_cron: +0.007, 1_autostart_localaccount + 3_ssh_apt: -0.082, 1_autostart_localaccount + 6_macro_binary: +0.000, 2_cron + 3_ssh_apt: -0.160, 2_cron + 6_macro_binary: +0.012, 3_ssh_apt + 6_macro_binary: +0.004
- P1: -0.007 (pairs better 1/6, worse 2) - 1_autostart_localaccount + 2_cron: +0.000, 1_autostart_localaccount + 3_ssh_apt: -0.001, 1_autostart_localaccount + 6_macro_binary: +0.000, 2_cron + 3_ssh_apt: -0.043, 2_cron + 6_macro_binary: +0.004, 3_ssh_apt + 6_macro_binary: +0.000
- cost: +1.463 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +0.793, 1_autostart_localaccount + 3_ssh_apt: +1.969, 1_autostart_localaccount + 6_macro_binary: +0.251, 2_cron + 3_ssh_apt: +3.619, 2_cron + 6_macro_binary: +0.911, 3_ssh_apt + 6_macro_binary: +1.237

Privileged (ceiling reference): coordinated minus independent, matched by pair, schedule and draw (per-pair means; the 6 pairs are the real units):

- E1: +0.344 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +0.585, 1_autostart_localaccount + 3_ssh_apt: +0.104, 1_autostart_localaccount + 6_macro_binary: +0.006, 2_cron + 3_ssh_apt: +1.003, 2_cron + 6_macro_binary: +0.276, 3_ssh_apt + 6_macro_binary: +0.090
- P1: +0.010 (pairs better 4/6, worse 1) - 1_autostart_localaccount + 2_cron: +0.035, 1_autostart_localaccount + 3_ssh_apt: +0.004, 1_autostart_localaccount + 6_macro_binary: +0.000, 2_cron + 3_ssh_apt: +0.015, 2_cron + 6_macro_binary: -0.001, 3_ssh_apt + 6_macro_binary: +0.009
- cost: +2.755 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +1.830, 1_autostart_localaccount + 3_ssh_apt: +3.647, 1_autostart_localaccount + 6_macro_binary: +0.356, 2_cron + 3_ssh_apt: +6.200, 2_cron + 6_macro_binary: +1.532, 3_ssh_apt + 6_macro_binary: +2.966

Privileged, protection-first vs independent: coordinated minus independent, matched by pair, schedule and draw (per-pair means; the 6 pairs are the real units):

- E1: +0.722 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +1.360, 1_autostart_localaccount + 3_ssh_apt: +0.572, 1_autostart_localaccount + 6_macro_binary: +0.160, 2_cron + 3_ssh_apt: +1.765, 2_cron + 6_macro_binary: +0.360, 3_ssh_apt + 6_macro_binary: +0.115
- P1: +0.074 (pairs better 5/6, worse 1) - 1_autostart_localaccount + 2_cron: +0.206, 1_autostart_localaccount + 3_ssh_apt: +0.043, 1_autostart_localaccount + 6_macro_binary: +0.013, 2_cron + 3_ssh_apt: +0.181, 2_cron + 6_macro_binary: -0.010, 3_ssh_apt + 6_macro_binary: +0.013
- cost: +2.549 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +1.802, 1_autostart_localaccount + 3_ssh_apt: +3.158, 1_autostart_localaccount + 6_macro_binary: +0.386, 2_cron + 3_ssh_apt: +5.737, 2_cron + 6_macro_binary: +1.292, 3_ssh_apt + 6_macro_binary: +2.918

## sensitivity: dead-end 0.4

| Heuristic | E1 per stream (together / alone) | P1 (together / alone) | Cost per episode | Budget denials per tick | Unserved high wants per tick | Partner found (share of engaged lures) | Handoffs engaged | Chains | Dead ends | Capacity blocks | Same-zone ticks |
|---|---|---|---|---|---|---|---|---|---|---|---|
| independent | 5.13 / 5.51 | 0.019 / 0.025 | 8.84 | 0.089 | 0.089 | 0.204 | 0.07 | 0.06 | 0.82 | 0.00 | 0.158 |
| coordinated | 6.22 / 6.94 | 0.024 / 0.025 | 10.52 | 0.000 | 0.091 | 0.884 | 0.53 | 0.26 | 0.05 | 0.05 | 0.157 |
| independent_privileged | 8.81 / 9.49 | 0.177 / 0.200 | 10.01 | 0.091 | 0.091 | 0.244 | 0.24 | 0.19 | 2.03 | 0.00 | 0.167 |
| coordinated_privileged | 12.95 / 17.10 | 0.359 / 0.550 | 13.24 | 0.000 | 0.093 | 0.920 | 3.80 | 1.30 | 0.22 | 0.22 | 0.169 |
| protection_first_privileged | 13.42 / 17.10 | 0.466 / 0.550 | 13.09 | 0.000 | 0.115 | 0.909 | 4.95 | 1.28 | 0.33 | 0.33 | 0.173 |

Allowed information: coordinated minus independent, matched by pair, schedule and draw (per-pair means; the 6 pairs are the real units):

- E1: +1.088 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +0.084, 1_autostart_localaccount + 3_ssh_apt: +1.747, 1_autostart_localaccount + 6_macro_binary: +0.125, 2_cron + 3_ssh_apt: +2.538, 2_cron + 6_macro_binary: +0.285, 3_ssh_apt + 6_macro_binary: +1.750
- P1: +0.005 (pairs better 3/6, worse 1) - 1_autostart_localaccount + 2_cron: +0.000, 1_autostart_localaccount + 3_ssh_apt: -0.001, 1_autostart_localaccount + 6_macro_binary: +0.000, 2_cron + 3_ssh_apt: +0.018, 2_cron + 6_macro_binary: +0.004, 3_ssh_apt + 6_macro_binary: +0.007
- cost: +1.678 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +0.788, 1_autostart_localaccount + 3_ssh_apt: +1.980, 1_autostart_localaccount + 6_macro_binary: +0.724, 2_cron + 3_ssh_apt: +3.392, 2_cron + 6_macro_binary: +1.084, 3_ssh_apt + 6_macro_binary: +2.099

Privileged (ceiling reference): coordinated minus independent, matched by pair, schedule and draw (per-pair means; the 6 pairs are the real units):

- E1: +4.138 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +2.279, 1_autostart_localaccount + 3_ssh_apt: +4.904, 1_autostart_localaccount + 6_macro_binary: +1.354, 2_cron + 3_ssh_apt: +8.401, 2_cron + 6_macro_binary: +2.740, 3_ssh_apt + 6_macro_binary: +5.151
- P1: +0.181 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +0.099, 1_autostart_localaccount + 3_ssh_apt: +0.144, 1_autostart_localaccount + 6_macro_binary: +0.116, 2_cron + 3_ssh_apt: +0.266, 2_cron + 6_macro_binary: +0.240, 3_ssh_apt + 6_macro_binary: +0.222
- cost: +3.233 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +2.001, 1_autostart_localaccount + 3_ssh_apt: +3.894, 1_autostart_localaccount + 6_macro_binary: +1.444, 2_cron + 3_ssh_apt: +5.862, 2_cron + 6_macro_binary: +2.074, 3_ssh_apt + 6_macro_binary: +4.124

Privileged, protection-first vs independent: coordinated minus independent, matched by pair, schedule and draw (per-pair means; the 6 pairs are the real units):

- E1: +4.605 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +2.699, 1_autostart_localaccount + 3_ssh_apt: +6.072, 1_autostart_localaccount + 6_macro_binary: +2.143, 2_cron + 3_ssh_apt: +8.707, 2_cron + 6_macro_binary: +2.809, 3_ssh_apt + 6_macro_binary: +5.200
- P1: +0.289 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +0.259, 1_autostart_localaccount + 3_ssh_apt: +0.294, 1_autostart_localaccount + 6_macro_binary: +0.251, 2_cron + 3_ssh_apt: +0.369, 2_cron + 6_macro_binary: +0.231, 3_ssh_apt + 6_macro_binary: +0.328
- cost: +3.079 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +1.729, 1_autostart_localaccount + 3_ssh_apt: +3.681, 1_autostart_localaccount + 6_macro_binary: +2.068, 2_cron + 3_ssh_apt: +5.131, 2_cron + 6_macro_binary: +1.819, 3_ssh_apt + 6_macro_binary: +4.049

## sensitivity: K=2 and dead-end 0.4 (v.1 values)

| Heuristic | E1 per stream (together / alone) | P1 (together / alone) | Cost per episode | Budget denials per tick | Unserved high wants per tick | Partner found (share of engaged lures) | Handoffs engaged | Chains | Dead ends | Capacity blocks | Same-zone ticks |
|---|---|---|---|---|---|---|---|---|---|---|---|
| independent | 5.86 / 5.51 | 0.019 / 0.025 | 10.25 | 0.000 | 0.000 | 0.230 | 0.08 | 0.07 | 0.79 | 0.00 | 0.159 |
| coordinated | 6.79 / 6.94 | 0.023 / 0.025 | 11.71 | 0.000 | 0.000 | 0.887 | 0.49 | 0.22 | 0.05 | 0.05 | 0.152 |
| independent_privileged | 10.39 / 9.49 | 0.251 / 0.200 | 11.84 | 0.000 | 0.000 | 0.285 | 0.34 | 0.28 | 2.06 | 0.00 | 0.169 |
| coordinated_privileged | 14.79 / 17.10 | 0.453 / 0.550 | 14.94 | 0.000 | 0.000 | 0.942 | 3.94 | 1.23 | 0.15 | 0.15 | 0.162 |
| protection_first_privileged | 15.01 / 17.10 | 0.504 / 0.550 | 14.70 | 0.000 | 0.000 | 0.929 | 5.29 | 1.39 | 0.24 | 0.24 | 0.170 |

Allowed information: coordinated minus independent, matched by pair, schedule and draw (per-pair means; the 6 pairs are the real units):

- E1: +0.930 (pairs better 5/6, worse 0) - 1_autostart_localaccount + 2_cron: +0.084, 1_autostart_localaccount + 3_ssh_apt: +1.794, 1_autostart_localaccount + 6_macro_binary: +0.000, 2_cron + 3_ssh_apt: +2.568, 2_cron + 6_macro_binary: +0.079, 3_ssh_apt + 6_macro_binary: +1.056
- P1: +0.004 (pairs better 3/6, worse 1) - 1_autostart_localaccount + 2_cron: +0.000, 1_autostart_localaccount + 3_ssh_apt: -0.001, 1_autostart_localaccount + 6_macro_binary: +0.000, 2_cron + 3_ssh_apt: +0.018, 2_cron + 6_macro_binary: +0.004, 3_ssh_apt + 6_macro_binary: +0.003
- cost: +1.459 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +0.793, 1_autostart_localaccount + 3_ssh_apt: +1.970, 1_autostart_localaccount + 6_macro_binary: +0.251, 2_cron + 3_ssh_apt: +3.636, 2_cron + 6_macro_binary: +0.911, 3_ssh_apt + 6_macro_binary: +1.194

Privileged (ceiling reference): coordinated minus independent, matched by pair, schedule and draw (per-pair means; the 6 pairs are the real units):

- E1: +4.398 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +2.316, 1_autostart_localaccount + 3_ssh_apt: +5.637, 1_autostart_localaccount + 6_macro_binary: +0.553, 2_cron + 3_ssh_apt: +9.362, 2_cron + 6_macro_binary: +3.538, 3_ssh_apt + 6_macro_binary: +4.984
- P1: +0.201 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +0.100, 1_autostart_localaccount + 3_ssh_apt: +0.216, 1_autostart_localaccount + 6_macro_binary: +0.051, 2_cron + 3_ssh_apt: +0.290, 2_cron + 6_macro_binary: +0.299, 3_ssh_apt + 6_macro_binary: +0.253
- cost: +3.100 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +2.030, 1_autostart_localaccount + 3_ssh_apt: +4.007, 1_autostart_localaccount + 6_macro_binary: +0.511, 2_cron + 3_ssh_apt: +6.468, 2_cron + 6_macro_binary: +2.237, 3_ssh_apt + 6_macro_binary: +3.344

Privileged, protection-first vs independent: coordinated minus independent, matched by pair, schedule and draw (per-pair means; the 6 pairs are the real units):

- E1: +4.625 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +2.869, 1_autostart_localaccount + 3_ssh_apt: +6.172, 1_autostart_localaccount + 6_macro_binary: +0.707, 2_cron + 3_ssh_apt: +9.601, 2_cron + 6_macro_binary: +3.574, 3_ssh_apt + 6_macro_binary: +4.826
- P1: +0.252 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +0.257, 1_autostart_localaccount + 3_ssh_apt: +0.254, 1_autostart_localaccount + 6_macro_binary: +0.065, 2_cron + 3_ssh_apt: +0.407, 2_cron + 6_macro_binary: +0.284, 3_ssh_apt + 6_macro_binary: +0.247
- cost: +2.859 (pairs better 6/6, worse 0) - 1_autostart_localaccount + 2_cron: +1.942, 1_autostart_localaccount + 3_ssh_apt: +3.600, 1_autostart_localaccount + 6_macro_binary: +0.541, 2_cron + 3_ssh_apt: +5.865, 2_cron + 6_macro_binary: +1.972, 3_ssh_apt + 6_macro_binary: +3.237

