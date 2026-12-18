# Concurrent simulator: heuristic comparison, version 0.2 (engineering check)

concurrent sim 0.2 (2026-12-18). Validation runs only: 1_autostart_localaccount, 2_cron, 3_ssh_apt, 6_macro_binary. 4 distinct attacks give 6 pairs that share attacks: the pairs are not independent samples. 17 synthetic overlap schedules per pair and 20 simulation draws per run; these are not new attacks. Response effects are simulated. Descriptive only.

Rules are info/slot/denied/partner (see heuristics.py). `current` and `current_goal` use privileged information (the current command; goal commands): privileged-information references, not policies and not proven upper bounds. No learned policy is involved.

## primary: K=1, 1-tick hold, dead-end 0, partner capacity 1

| Rule | E1 per stream (together / alone) | P1 per eligible stream (together / alone) | Joint protection | Cost per episode | Cost per tick | High agent-ticks per episode | Unserved high wants per tick | Capacity blocks | Handoffs reserved | Redirects engaged | Chains | Dead ends | Terminal lures |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| allowed/rotating/ordinary/none | 6.16 / 6.96 | 0.030 / 0.025 | 0.000 | 8.85 | 0.372 | 16.39 | 0.089 | 0.00 | 0.25 | 0.08 | 0.07 | 1.05 | 0.00 |
| allowed/rotating/ordinary/provide | 6.12 / 6.94 | 0.023 / 0.025 | 0.000 | 10.28 | 0.433 | 19.18 | 0.090 | 0.05 | 1.18 | 0.48 | 0.20 | 0.05 | 0.00 |
| allowed/rotating/cheap/none | 6.21 / 6.96 | 0.032 / 0.025 | 0.000 | 9.08 | 0.382 | 16.45 | 0.088 | 0.00 | 0.32 | 0.12 | 0.11 | 1.02 | 0.00 |
| allowed/rotating/cheap/provide | 6.17 / 6.94 | 0.025 / 0.025 | 0.000 | 10.50 | 0.442 | 19.21 | 0.090 | 0.05 | 1.23 | 0.52 | 0.24 | 0.05 | 0.00 |
| allowed/priority/ordinary/none | 6.24 / 6.96 | 0.030 / 0.025 | 0.000 | 8.91 | 0.374 | 16.51 | 0.092 | 0.00 | 0.27 | 0.09 | 0.07 | 1.02 | 0.00 |
| allowed/priority/ordinary/provide | 6.20 / 6.94 | 0.023 / 0.025 | 0.000 | 10.31 | 0.434 | 19.23 | 0.094 | 0.05 | 1.17 | 0.48 | 0.21 | 0.05 | 0.00 |
| allowed/priority/cheap/none | 6.30 / 6.96 | 0.031 / 0.025 | 0.000 | 9.12 | 0.384 | 16.53 | 0.089 | 0.00 | 0.37 | 0.15 | 0.13 | 1.01 | 0.00 |
| allowed/priority/cheap/provide | 6.26 / 6.94 | 0.025 / 0.025 | 0.000 | 10.52 | 0.443 | 19.24 | 0.091 | 0.05 | 1.26 | 0.54 | 0.26 | 0.05 | 0.00 |
| current/rotating/ordinary/none | 13.06 / 16.84 | 0.378 / 0.550 | 0.100 | 10.41 | 0.362 | 18.52 | 0.085 | 0.00 | 0.95 | 0.33 | 0.24 | 4.57 | 0.22 |
| current/rotating/ordinary/provide | 13.36 / 17.10 | 0.388 / 0.550 | 0.110 | 13.11 | 0.455 | 23.81 | 0.087 | 0.25 | 5.01 | 3.91 | 1.13 | 0.25 | 0.23 |
| current/rotating/cheap/none | 13.26 / 16.84 | 0.392 / 0.550 | 0.114 | 10.80 | 0.376 | 18.75 | 0.095 | 0.00 | 1.22 | 0.52 | 0.41 | 4.42 | 0.22 |
| current/rotating/cheap/provide | 13.56 / 17.10 | 0.402 / 0.550 | 0.126 | 13.43 | 0.467 | 23.89 | 0.097 | 0.25 | 5.14 | 3.98 | 1.29 | 0.25 | 0.22 |
| current/priority/ordinary/none | 12.81 / 16.84 | 0.352 / 0.550 | 0.078 | 10.31 | 0.360 | 18.38 | 0.081 | 0.00 | 0.88 | 0.30 | 0.23 | 4.58 | 0.23 |
| current/priority/ordinary/provide | 13.13 / 17.10 | 0.364 / 0.550 | 0.090 | 13.04 | 0.455 | 23.72 | 0.083 | 0.24 | 4.96 | 3.91 | 1.13 | 0.24 | 0.23 |
| current/priority/cheap/none | 13.06 / 16.84 | 0.366 / 0.550 | 0.096 | 10.71 | 0.375 | 18.66 | 0.090 | 0.00 | 1.24 | 0.54 | 0.45 | 4.38 | 0.22 |
| current/priority/cheap/provide | 13.39 / 17.10 | 0.379 / 0.550 | 0.109 | 13.35 | 0.466 | 23.80 | 0.092 | 0.24 | 5.13 | 4.00 | 1.33 | 0.24 | 0.23 |
| current_goal/rotating/ordinary/none | 13.10 / 16.84 | 0.437 / 0.550 | 0.175 | 9.20 | 0.322 | 15.49 | 0.086 | 0.00 | 0.96 | 0.74 | 0.20 | 5.81 | 0.21 |
| current_goal/rotating/ordinary/provide | 13.65 / 17.10 | 0.447 / 0.550 | 0.191 | 12.78 | 0.446 | 22.51 | 0.094 | 0.36 | 6.07 | 5.22 | 1.21 | 0.36 | 0.21 |
| current_goal/rotating/cheap/none | 13.29 / 16.84 | 0.450 / 0.550 | 0.192 | 9.56 | 0.335 | 15.64 | 0.097 | 0.00 | 1.24 | 0.88 | 0.30 | 5.68 | 0.20 |
| current_goal/rotating/cheap/provide | 13.84 / 17.10 | 0.462 / 0.550 | 0.209 | 13.10 | 0.458 | 22.52 | 0.105 | 0.36 | 6.22 | 5.28 | 1.32 | 0.36 | 0.20 |
| current_goal/priority/ordinary/none | 13.56 / 16.84 | 0.510 / 0.550 | 0.248 | 9.46 | 0.328 | 15.89 | 0.111 | 0.00 | 1.15 | 0.85 | 0.24 | 5.73 | 0.22 |
| current_goal/priority/ordinary/provide | 14.13 / 17.10 | 0.522 / 0.550 | 0.266 | 12.99 | 0.448 | 22.81 | 0.118 | 0.38 | 6.17 | 5.23 | 1.24 | 0.38 | 0.22 |
| current_goal/priority/cheap/none | 13.44 / 16.84 | 0.492 / 0.550 | 0.225 | 9.72 | 0.339 | 15.86 | 0.108 | 0.00 | 1.23 | 0.92 | 0.32 | 5.60 | 0.20 |
| current_goal/priority/cheap/provide | 13.99 / 17.10 | 0.504 / 0.550 | 0.243 | 13.21 | 0.460 | 22.65 | 0.115 | 0.37 | 6.13 | 5.24 | 1.32 | 0.37 | 0.20 |

Paired differences (second minus first, matched by pair, schedule and draw; in brackets the pairs higher / lower, out of 6 dependent pairs):

| Comparison | E1 | P1 | Joint protection | Cost per episode | High agent-ticks |
|---|---|---|---|---|---|
| allowed: slot allocation only (priority vs rotating) | +0.08 (4/0) | +0.000 (0/0) | +0.000 (0/0) | +0.06 (3/1) | +0.11 (3/1) |
| allowed: denied handling only (cheap vs ordinary) | +0.05 (4/0) | +0.002 (1/0) | +0.000 (0/0) | +0.23 (5/0) | +0.05 (3/0) |
| allowed: partner provision only (provide vs none) | -0.05 (2/3) | -0.007 (1/2) | +0.000 (0/0) | +1.43 (6/0) | +2.79 (6/0) |
| allowed: all three parts together (joint rule vs independent) | +0.10 (4/2) | -0.006 (2/2) | +0.000 (0/0) | +1.67 (6/0) | +2.85 (6/0) |
| current: slot allocation only (priority vs rotating) | -0.25 (0/4) | -0.026 (0/4) | -0.021 (0/3) | -0.10 (0/4) | -0.14 (0/4) |
| current: denied handling only (cheap vs ordinary) | +0.19 (3/2) | +0.013 (3/2) | +0.015 (3/2) | +0.39 (5/0) | +0.23 (4/0) |
| current: partner provision only (provide vs none) | +0.30 (5/0) | +0.010 (3/2) | +0.011 (3/2) | +2.70 (6/0) | +5.30 (6/0) |
| current: all three parts together (joint rule vs independent) | +0.32 (4/2) | +0.001 (4/2) | +0.010 (4/2) | +2.94 (6/0) | +5.28 (6/0) |
| current_goal: slot allocation only (priority vs rotating) | +0.46 (3/1) | +0.073 (4/0) | +0.073 (4/0) | +0.26 (4/0) | +0.40 (4/0) |
| current_goal: denied handling only (cheap vs ordinary) | +0.19 (3/2) | +0.013 (3/2) | +0.016 (3/2) | +0.36 (5/0) | +0.15 (4/0) |
| current_goal: partner provision only (provide vs none) | +0.55 (5/0) | +0.010 (5/0) | +0.015 (5/0) | +3.58 (6/0) | +7.02 (6/0) |
| current_goal: all three parts together (joint rule vs independent) | +0.89 (5/1) | +0.067 (5/1) | +0.068 (5/1) | +4.01 (6/0) | +7.17 (6/0) |
| information: current vs allowed (independent rule) | +6.90 (6/0) | +0.348 (6/0) | +0.099 (5/0) | +1.56 (6/0) | +2.12 (6/0) |
| information + local rule: current_goal vs current (independent rule) | +0.04 (5/1) | +0.059 (4/2) | +0.076 (4/1) | -1.21 (1/5) | -3.03 (1/5) |

## sensitivity: K=2

| Rule | E1 per stream (together / alone) | P1 per eligible stream (together / alone) | Joint protection | Cost per episode | Cost per tick | High agent-ticks per episode | Unserved high wants per tick | Capacity blocks | Handoffs reserved | Redirects engaged | Chains | Dead ends | Terminal lures |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| allowed/rotating/ordinary/none | 6.87 / 6.96 | 0.031 / 0.025 | 0.000 | 10.25 | 0.428 | 19.15 | 0.000 | 0.00 | 0.28 | 0.09 | 0.08 | 1.01 | 0.00 |
| allowed/rotating/ordinary/provide | 6.83 / 6.94 | 0.025 / 0.025 | 0.000 | 11.71 | 0.490 | 22.01 | 0.000 | 0.04 | 1.17 | 0.49 | 0.22 | 0.04 | 0.00 |
| allowed/rotating/cheap/none | 6.87 / 6.96 | 0.031 / 0.025 | 0.000 | 10.25 | 0.428 | 19.15 | 0.000 | 0.00 | 0.28 | 0.09 | 0.08 | 1.01 | 0.00 |
| allowed/rotating/cheap/provide | 6.83 / 6.94 | 0.025 / 0.025 | 0.000 | 11.71 | 0.490 | 22.01 | 0.000 | 0.04 | 1.17 | 0.49 | 0.22 | 0.04 | 0.00 |
| allowed/priority/ordinary/none | 6.87 / 6.96 | 0.031 / 0.025 | 0.000 | 10.25 | 0.428 | 19.15 | 0.000 | 0.00 | 0.28 | 0.09 | 0.08 | 1.01 | 0.00 |
| allowed/priority/ordinary/provide | 6.83 / 6.94 | 0.025 / 0.025 | 0.000 | 11.71 | 0.490 | 22.01 | 0.000 | 0.04 | 1.17 | 0.49 | 0.22 | 0.04 | 0.00 |
| allowed/priority/cheap/none | 6.87 / 6.96 | 0.031 / 0.025 | 0.000 | 10.25 | 0.428 | 19.15 | 0.000 | 0.00 | 0.28 | 0.09 | 0.08 | 1.01 | 0.00 |
| allowed/priority/cheap/provide | 6.83 / 6.94 | 0.025 / 0.025 | 0.000 | 11.71 | 0.490 | 22.01 | 0.000 | 0.04 | 1.17 | 0.49 | 0.22 | 0.04 | 0.00 |
| current/rotating/ordinary/none | 14.73 / 16.84 | 0.457 / 0.550 | 0.182 | 12.27 | 0.422 | 22.13 | 0.000 | 0.00 | 1.16 | 0.46 | 0.34 | 4.47 | 0.22 |
| current/rotating/ordinary/provide | 15.07 / 17.10 | 0.467 / 0.550 | 0.195 | 15.03 | 0.515 | 27.53 | 0.000 | 0.15 | 5.23 | 4.07 | 1.25 | 0.15 | 0.23 |
| current/rotating/cheap/none | 14.73 / 16.84 | 0.457 / 0.550 | 0.182 | 12.27 | 0.422 | 22.13 | 0.000 | 0.00 | 1.16 | 0.46 | 0.34 | 4.47 | 0.22 |
| current/rotating/cheap/provide | 15.07 / 17.10 | 0.467 / 0.550 | 0.195 | 15.03 | 0.515 | 27.53 | 0.000 | 0.15 | 5.23 | 4.07 | 1.25 | 0.15 | 0.23 |
| current/priority/ordinary/none | 14.73 / 16.84 | 0.457 / 0.550 | 0.182 | 12.27 | 0.422 | 22.13 | 0.000 | 0.00 | 1.16 | 0.46 | 0.34 | 4.47 | 0.22 |
| current/priority/ordinary/provide | 15.07 / 17.10 | 0.467 / 0.550 | 0.195 | 15.03 | 0.515 | 27.53 | 0.000 | 0.15 | 5.23 | 4.07 | 1.25 | 0.15 | 0.23 |
| current/priority/cheap/none | 14.73 / 16.84 | 0.457 / 0.550 | 0.182 | 12.27 | 0.422 | 22.13 | 0.000 | 0.00 | 1.16 | 0.46 | 0.34 | 4.47 | 0.22 |
| current/priority/cheap/provide | 15.07 / 17.10 | 0.467 / 0.550 | 0.195 | 15.03 | 0.515 | 27.53 | 0.000 | 0.15 | 5.23 | 4.07 | 1.25 | 0.15 | 0.23 |
| current_goal/rotating/ordinary/none | 14.80 / 16.84 | 0.520 / 0.550 | 0.269 | 11.07 | 0.383 | 19.10 | 0.000 | 0.00 | 1.17 | 0.86 | 0.25 | 5.74 | 0.21 |
| current_goal/rotating/ordinary/provide | 15.45 / 17.10 | 0.531 / 0.550 | 0.286 | 14.82 | 0.511 | 26.46 | 0.000 | 0.24 | 6.34 | 5.51 | 1.42 | 0.24 | 0.21 |
| current_goal/rotating/cheap/none | 14.80 / 16.84 | 0.520 / 0.550 | 0.269 | 11.07 | 0.383 | 19.10 | 0.000 | 0.00 | 1.17 | 0.86 | 0.25 | 5.74 | 0.21 |
| current_goal/rotating/cheap/provide | 15.45 / 17.10 | 0.531 / 0.550 | 0.286 | 14.82 | 0.511 | 26.46 | 0.000 | 0.24 | 6.34 | 5.51 | 1.42 | 0.24 | 0.21 |
| current_goal/priority/ordinary/none | 14.80 / 16.84 | 0.520 / 0.550 | 0.269 | 11.07 | 0.383 | 19.10 | 0.000 | 0.00 | 1.17 | 0.86 | 0.25 | 5.74 | 0.21 |
| current_goal/priority/ordinary/provide | 15.45 / 17.10 | 0.531 / 0.550 | 0.286 | 14.82 | 0.511 | 26.46 | 0.000 | 0.24 | 6.34 | 5.51 | 1.42 | 0.24 | 0.21 |
| current_goal/priority/cheap/none | 14.80 / 16.84 | 0.520 / 0.550 | 0.269 | 11.07 | 0.383 | 19.10 | 0.000 | 0.00 | 1.17 | 0.86 | 0.25 | 5.74 | 0.21 |
| current_goal/priority/cheap/provide | 15.45 / 17.10 | 0.531 / 0.550 | 0.286 | 14.82 | 0.511 | 26.46 | 0.000 | 0.24 | 6.34 | 5.51 | 1.42 | 0.24 | 0.21 |

Paired differences (second minus first, matched by pair, schedule and draw; in brackets the pairs higher / lower, out of 6 dependent pairs):

| Comparison | E1 | P1 | Joint protection | Cost per episode | High agent-ticks |
|---|---|---|---|---|---|
| allowed: slot allocation only (priority vs rotating) | +0.00 (0/0) | +0.000 (0/0) | +0.000 (0/0) | +0.00 (0/0) | +0.00 (0/0) |
| allowed: denied handling only (cheap vs ordinary) | +0.00 (0/0) | +0.000 (0/0) | +0.000 (0/0) | +0.00 (0/0) | +0.00 (0/0) |
| allowed: partner provision only (provide vs none) | -0.04 (3/2) | -0.007 (1/2) | +0.000 (0/0) | +1.46 (6/0) | +2.86 (6/0) |
| allowed: all three parts together (joint rule vs independent) | -0.04 (3/2) | -0.007 (1/2) | +0.000 (0/0) | +1.46 (6/0) | +2.86 (6/0) |
| current: slot allocation only (priority vs rotating) | +0.00 (0/0) | +0.000 (0/0) | +0.000 (0/0) | +0.00 (0/0) | +0.00 (0/0) |
| current: denied handling only (cheap vs ordinary) | +0.00 (0/0) | +0.000 (0/0) | +0.000 (0/0) | +0.00 (0/0) | +0.00 (0/0) |
| current: partner provision only (provide vs none) | +0.34 (6/0) | +0.010 (4/1) | +0.013 (4/0) | +2.76 (6/0) | +5.39 (6/0) |
| current: all three parts together (joint rule vs independent) | +0.34 (6/0) | +0.010 (4/1) | +0.013 (4/0) | +2.76 (6/0) | +5.39 (6/0) |
| current_goal: slot allocation only (priority vs rotating) | +0.00 (0/0) | +0.000 (0/0) | +0.000 (0/0) | +0.00 (0/0) | +0.00 (0/0) |
| current_goal: denied handling only (cheap vs ordinary) | +0.00 (0/0) | +0.000 (0/0) | +0.000 (0/0) | +0.00 (0/0) | +0.00 (0/0) |
| current_goal: partner provision only (provide vs none) | +0.65 (6/0) | +0.012 (5/0) | +0.017 (5/0) | +3.75 (6/0) | +7.36 (6/0) |
| current_goal: all three parts together (joint rule vs independent) | +0.65 (6/0) | +0.012 (5/0) | +0.017 (5/0) | +3.75 (6/0) | +7.36 (6/0) |
| information: current vs allowed (independent rule) | +7.86 (6/0) | +0.426 (6/0) | +0.182 (6/0) | +2.02 (6/0) | +2.98 (6/0) |
| information + local rule: current_goal vs current (independent rule) | +0.07 (6/0) | +0.062 (5/1) | +0.087 (6/0) | -1.20 (1/5) | -3.03 (0/6) |

## sensitivity: dead-end 0.4

| Rule | E1 per stream (together / alone) | P1 per eligible stream (together / alone) | Joint protection | Cost per episode | Cost per tick | High agent-ticks per episode | Unserved high wants per tick | Capacity blocks | Handoffs reserved | Redirects engaged | Chains | Dead ends | Terminal lures |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| allowed/rotating/ordinary/none | 5.13 / 5.51 | 0.019 / 0.025 | 0.000 | 8.84 | 0.372 | 16.39 | 0.089 | 0.00 | 0.22 | 0.07 | 0.06 | 0.82 | 0.00 |
| allowed/rotating/ordinary/provide | 6.07 / 6.94 | 0.022 / 0.025 | 0.000 | 10.28 | 0.433 | 19.18 | 0.090 | 0.05 | 1.16 | 0.48 | 0.20 | 0.05 | 0.00 |
| allowed/rotating/cheap/none | 5.23 / 5.51 | 0.021 / 0.025 | 0.000 | 9.08 | 0.382 | 16.44 | 0.089 | 0.00 | 0.28 | 0.11 | 0.09 | 0.80 | 0.00 |
| allowed/rotating/cheap/provide | 6.13 / 6.94 | 0.024 / 0.025 | 0.000 | 10.50 | 0.442 | 19.21 | 0.090 | 0.05 | 1.21 | 0.52 | 0.24 | 0.05 | 0.00 |
| allowed/priority/ordinary/none | 5.25 / 5.51 | 0.019 / 0.025 | 0.000 | 8.90 | 0.375 | 16.50 | 0.092 | 0.00 | 0.23 | 0.08 | 0.06 | 0.80 | 0.00 |
| allowed/priority/ordinary/provide | 6.15 / 6.94 | 0.022 / 0.025 | 0.000 | 10.31 | 0.434 | 19.23 | 0.094 | 0.05 | 1.16 | 0.48 | 0.20 | 0.05 | 0.00 |
| allowed/priority/cheap/none | 5.34 / 5.51 | 0.020 / 0.025 | 0.000 | 9.12 | 0.384 | 16.52 | 0.090 | 0.00 | 0.32 | 0.13 | 0.11 | 0.79 | 0.00 |
| allowed/priority/cheap/provide | 6.22 / 6.94 | 0.024 / 0.025 | 0.000 | 10.52 | 0.443 | 19.24 | 0.091 | 0.05 | 1.24 | 0.54 | 0.26 | 0.05 | 0.00 |
| current/rotating/ordinary/none | 8.81 / 9.49 | 0.177 / 0.200 | 0.015 | 10.01 | 0.380 | 18.23 | 0.091 | 0.00 | 0.66 | 0.24 | 0.19 | 2.03 | 0.01 |
| current/rotating/ordinary/provide | 12.92 / 17.10 | 0.367 / 0.550 | 0.087 | 13.01 | 0.454 | 23.65 | 0.087 | 0.21 | 4.77 | 3.70 | 1.10 | 0.21 | 0.21 |
| current/rotating/cheap/none | 9.13 / 9.49 | 0.197 / 0.200 | 0.024 | 10.42 | 0.395 | 18.47 | 0.103 | 0.00 | 0.89 | 0.40 | 0.34 | 2.01 | 0.01 |
| current/rotating/cheap/provide | 13.13 / 17.10 | 0.381 / 0.550 | 0.105 | 13.33 | 0.466 | 23.74 | 0.097 | 0.22 | 4.91 | 3.78 | 1.26 | 0.22 | 0.20 |
| current/priority/ordinary/none | 8.62 / 9.49 | 0.153 / 0.200 | 0.013 | 9.92 | 0.381 | 18.10 | 0.088 | 0.00 | 0.62 | 0.23 | 0.18 | 2.00 | 0.01 |
| current/priority/ordinary/provide | 12.70 / 17.10 | 0.344 / 0.550 | 0.070 | 12.94 | 0.454 | 23.56 | 0.083 | 0.21 | 4.73 | 3.71 | 1.09 | 0.21 | 0.21 |
| current/priority/cheap/none | 9.01 / 9.49 | 0.174 / 0.200 | 0.017 | 10.33 | 0.394 | 18.38 | 0.098 | 0.00 | 0.91 | 0.42 | 0.35 | 1.98 | 0.01 |
| current/priority/cheap/provide | 12.95 / 17.10 | 0.359 / 0.550 | 0.088 | 13.24 | 0.466 | 23.65 | 0.093 | 0.21 | 4.90 | 3.80 | 1.30 | 0.21 | 0.21 |
| current_goal/rotating/ordinary/none | 7.98 / 9.49 | 0.163 / 0.200 | 0.009 | 9.10 | 0.350 | 16.03 | 0.093 | 0.00 | 0.57 | 0.42 | 0.16 | 2.26 | 0.00 |
| current_goal/rotating/ordinary/provide | 13.08 / 17.10 | 0.412 / 0.550 | 0.141 | 12.66 | 0.445 | 22.36 | 0.094 | 0.30 | 5.75 | 4.93 | 1.17 | 0.30 | 0.19 |
| current_goal/rotating/cheap/none | 8.27 / 9.49 | 0.182 / 0.200 | 0.017 | 9.48 | 0.363 | 16.19 | 0.105 | 0.00 | 0.79 | 0.54 | 0.24 | 2.25 | 0.01 |
| current_goal/rotating/cheap/provide | 13.28 / 17.10 | 0.427 / 0.550 | 0.160 | 12.98 | 0.457 | 22.39 | 0.105 | 0.30 | 5.91 | 4.99 | 1.28 | 0.30 | 0.18 |
| current_goal/priority/ordinary/none | 8.59 / 9.49 | 0.228 / 0.200 | 0.027 | 9.37 | 0.354 | 16.45 | 0.117 | 0.00 | 0.70 | 0.49 | 0.19 | 2.28 | 0.00 |
| current_goal/priority/ordinary/provide | 13.54 / 17.10 | 0.481 / 0.550 | 0.207 | 12.86 | 0.448 | 22.66 | 0.118 | 0.31 | 5.84 | 4.93 | 1.20 | 0.31 | 0.19 |
| current_goal/priority/cheap/none | 8.57 / 9.49 | 0.221 / 0.200 | 0.027 | 9.64 | 0.366 | 16.41 | 0.116 | 0.00 | 0.75 | 0.54 | 0.23 | 2.24 | 0.00 |
| current_goal/priority/cheap/provide | 13.42 / 17.10 | 0.466 / 0.550 | 0.190 | 13.09 | 0.459 | 22.51 | 0.115 | 0.30 | 5.81 | 4.95 | 1.28 | 0.30 | 0.18 |

Paired differences (second minus first, matched by pair, schedule and draw; in brackets the pairs higher / lower, out of 6 dependent pairs):

| Comparison | E1 | P1 | Joint protection | Cost per episode | High agent-ticks |
|---|---|---|---|---|---|
| allowed: slot allocation only (priority vs rotating) | +0.12 (3/1) | +0.000 (0/0) | +0.000 (0/0) | +0.06 (3/1) | +0.11 (3/1) |
| allowed: denied handling only (cheap vs ordinary) | +0.10 (4/0) | +0.002 (1/0) | +0.000 (0/0) | +0.23 (5/0) | +0.05 (3/0) |
| allowed: partner provision only (provide vs none) | +0.94 (5/0) | +0.003 (2/1) | +0.000 (0/0) | +1.43 (6/0) | +2.80 (6/0) |
| allowed: all three parts together (joint rule vs independent) | +1.09 (6/0) | +0.005 (3/1) | +0.000 (0/0) | +1.68 (6/0) | +2.86 (6/0) |
| current: slot allocation only (priority vs rotating) | -0.19 (0/4) | -0.025 (0/4) | -0.002 (0/2) | -0.09 (0/4) | -0.13 (0/4) |
| current: denied handling only (cheap vs ordinary) | +0.32 (4/0) | +0.019 (3/0) | +0.009 (2/1) | +0.41 (5/0) | +0.24 (4/0) |
| current: partner provision only (provide vs none) | +4.10 (6/0) | +0.189 (6/0) | +0.072 (5/0) | +3.00 (6/0) | +5.43 (6/0) |
| current: all three parts together (joint rule vs independent) | +4.14 (6/0) | +0.181 (6/0) | +0.074 (6/0) | +3.23 (6/0) | +5.42 (6/0) |
| current_goal: slot allocation only (priority vs rotating) | +0.61 (4/0) | +0.065 (4/0) | +0.019 (3/0) | +0.27 (4/0) | +0.42 (4/0) |
| current_goal: denied handling only (cheap vs ordinary) | +0.30 (4/0) | +0.019 (4/0) | +0.008 (1/1) | +0.38 (5/0) | +0.16 (4/0) |
| current_goal: partner provision only (provide vs none) | +5.11 (6/0) | +0.249 (6/0) | +0.132 (5/0) | +3.56 (6/0) | +6.33 (6/0) |
| current_goal: all three parts together (joint rule vs independent) | +5.44 (6/0) | +0.303 (6/0) | +0.181 (6/0) | +3.99 (6/0) | +6.48 (6/0) |
| information: current vs allowed (independent rule) | +3.68 (6/0) | +0.159 (5/1) | +0.014 (4/0) | +1.17 (6/0) | +1.84 (5/0) |
| information + local rule: current_goal vs current (independent rule) | -0.84 (1/5) | -0.014 (2/4) | -0.006 (0/3) | -0.91 (1/5) | -2.20 (1/5) |

## sensitivity: K=2 and dead-end 0.4 (v.1 values)

| Rule | E1 per stream (together / alone) | P1 per eligible stream (together / alone) | Joint protection | Cost per episode | Cost per tick | High agent-ticks per episode | Unserved high wants per tick | Capacity blocks | Handoffs reserved | Redirects engaged | Chains | Dead ends | Terminal lures |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| allowed/rotating/ordinary/none | 5.86 / 5.51 | 0.019 / 0.025 | 0.000 | 10.25 | 0.429 | 19.16 | 0.000 | 0.00 | 0.24 | 0.08 | 0.07 | 0.79 | 0.00 |
| allowed/rotating/ordinary/provide | 6.79 / 6.94 | 0.023 / 0.025 | 0.000 | 11.71 | 0.490 | 22.01 | 0.000 | 0.04 | 1.16 | 0.49 | 0.22 | 0.04 | 0.00 |
| allowed/rotating/cheap/none | 5.86 / 5.51 | 0.019 / 0.025 | 0.000 | 10.25 | 0.429 | 19.16 | 0.000 | 0.00 | 0.24 | 0.08 | 0.07 | 0.79 | 0.00 |
| allowed/rotating/cheap/provide | 6.79 / 6.94 | 0.023 / 0.025 | 0.000 | 11.71 | 0.490 | 22.01 | 0.000 | 0.04 | 1.16 | 0.49 | 0.22 | 0.04 | 0.00 |
| allowed/priority/ordinary/none | 5.86 / 5.51 | 0.019 / 0.025 | 0.000 | 10.25 | 0.429 | 19.16 | 0.000 | 0.00 | 0.24 | 0.08 | 0.07 | 0.79 | 0.00 |
| allowed/priority/ordinary/provide | 6.79 / 6.94 | 0.023 / 0.025 | 0.000 | 11.71 | 0.490 | 22.01 | 0.000 | 0.04 | 1.16 | 0.49 | 0.22 | 0.04 | 0.00 |
| allowed/priority/cheap/none | 5.86 / 5.51 | 0.019 / 0.025 | 0.000 | 10.25 | 0.429 | 19.16 | 0.000 | 0.00 | 0.24 | 0.08 | 0.07 | 0.79 | 0.00 |
| allowed/priority/cheap/provide | 6.79 / 6.94 | 0.023 / 0.025 | 0.000 | 11.71 | 0.490 | 22.01 | 0.000 | 0.04 | 1.16 | 0.49 | 0.22 | 0.04 | 0.00 |
| current/rotating/ordinary/none | 10.39 / 9.49 | 0.251 / 0.200 | 0.056 | 11.84 | 0.442 | 21.77 | 0.000 | 0.00 | 0.83 | 0.34 | 0.28 | 2.06 | 0.01 |
| current/rotating/ordinary/provide | 14.79 / 17.10 | 0.453 / 0.550 | 0.181 | 14.94 | 0.515 | 27.39 | 0.000 | 0.14 | 5.08 | 3.94 | 1.23 | 0.14 | 0.21 |
| current/rotating/cheap/none | 10.39 / 9.49 | 0.251 / 0.200 | 0.056 | 11.84 | 0.442 | 21.77 | 0.000 | 0.00 | 0.83 | 0.34 | 0.28 | 2.06 | 0.01 |
| current/rotating/cheap/provide | 14.79 / 17.10 | 0.453 / 0.550 | 0.181 | 14.94 | 0.515 | 27.39 | 0.000 | 0.14 | 5.08 | 3.94 | 1.23 | 0.14 | 0.21 |
| current/priority/ordinary/none | 10.39 / 9.49 | 0.251 / 0.200 | 0.056 | 11.84 | 0.442 | 21.77 | 0.000 | 0.00 | 0.83 | 0.34 | 0.28 | 2.06 | 0.01 |
| current/priority/ordinary/provide | 14.79 / 17.10 | 0.453 / 0.550 | 0.181 | 14.94 | 0.515 | 27.39 | 0.000 | 0.14 | 5.08 | 3.94 | 1.23 | 0.14 | 0.21 |
| current/priority/cheap/none | 10.39 / 9.49 | 0.251 / 0.200 | 0.056 | 11.84 | 0.442 | 21.77 | 0.000 | 0.00 | 0.83 | 0.34 | 0.28 | 2.06 | 0.01 |
| current/priority/cheap/provide | 14.79 / 17.10 | 0.453 / 0.550 | 0.181 | 14.94 | 0.515 | 27.39 | 0.000 | 0.14 | 5.08 | 3.94 | 1.23 | 0.14 | 0.21 |
| current_goal/rotating/ordinary/none | 9.48 / 9.49 | 0.240 / 0.200 | 0.056 | 10.93 | 0.413 | 19.57 | 0.000 | 0.00 | 0.73 | 0.51 | 0.20 | 2.29 | 0.00 |
| current_goal/rotating/ordinary/provide | 15.01 / 17.10 | 0.504 / 0.550 | 0.248 | 14.70 | 0.509 | 26.30 | 0.000 | 0.21 | 6.09 | 5.29 | 1.39 | 0.21 | 0.20 |
| current_goal/rotating/cheap/none | 9.48 / 9.49 | 0.240 / 0.200 | 0.056 | 10.93 | 0.413 | 19.57 | 0.000 | 0.00 | 0.73 | 0.51 | 0.20 | 2.29 | 0.00 |
| current_goal/rotating/cheap/provide | 15.01 / 17.10 | 0.504 / 0.550 | 0.248 | 14.70 | 0.509 | 26.30 | 0.000 | 0.21 | 6.09 | 5.29 | 1.39 | 0.21 | 0.20 |
| current_goal/priority/ordinary/none | 9.48 / 9.49 | 0.240 / 0.200 | 0.056 | 10.93 | 0.413 | 19.57 | 0.000 | 0.00 | 0.73 | 0.51 | 0.20 | 2.29 | 0.00 |
| current_goal/priority/ordinary/provide | 15.01 / 17.10 | 0.504 / 0.550 | 0.248 | 14.70 | 0.509 | 26.30 | 0.000 | 0.21 | 6.09 | 5.29 | 1.39 | 0.21 | 0.20 |
| current_goal/priority/cheap/none | 9.48 / 9.49 | 0.240 / 0.200 | 0.056 | 10.93 | 0.413 | 19.57 | 0.000 | 0.00 | 0.73 | 0.51 | 0.20 | 2.29 | 0.00 |
| current_goal/priority/cheap/provide | 15.01 / 17.10 | 0.504 / 0.550 | 0.248 | 14.70 | 0.509 | 26.30 | 0.000 | 0.21 | 6.09 | 5.29 | 1.39 | 0.21 | 0.20 |

Paired differences (second minus first, matched by pair, schedule and draw; in brackets the pairs higher / lower, out of 6 dependent pairs):

| Comparison | E1 | P1 | Joint protection | Cost per episode | High agent-ticks |
|---|---|---|---|---|---|
| allowed: slot allocation only (priority vs rotating) | +0.00 (0/0) | +0.000 (0/0) | +0.000 (0/0) | +0.00 (0/0) | +0.00 (0/0) |
| allowed: denied handling only (cheap vs ordinary) | +0.00 (0/0) | +0.000 (0/0) | +0.000 (0/0) | +0.00 (0/0) | +0.00 (0/0) |
| allowed: partner provision only (provide vs none) | +0.93 (5/0) | +0.004 (3/1) | +0.000 (0/0) | +1.46 (6/0) | +2.85 (6/0) |
| allowed: all three parts together (joint rule vs independent) | +0.93 (5/0) | +0.004 (3/1) | +0.000 (0/0) | +1.46 (6/0) | +2.85 (6/0) |
| current: slot allocation only (priority vs rotating) | +0.00 (0/0) | +0.000 (0/0) | +0.000 (0/0) | +0.00 (0/0) | +0.00 (0/0) |
| current: denied handling only (cheap vs ordinary) | +0.00 (0/0) | +0.000 (0/0) | +0.000 (0/0) | +0.00 (0/0) | +0.00 (0/0) |
| current: partner provision only (provide vs none) | +4.40 (6/0) | +0.201 (6/0) | +0.125 (6/0) | +3.10 (6/0) | +5.62 (6/0) |
| current: all three parts together (joint rule vs independent) | +4.40 (6/0) | +0.201 (6/0) | +0.125 (6/0) | +3.10 (6/0) | +5.62 (6/0) |
| current_goal: slot allocation only (priority vs rotating) | +0.00 (0/0) | +0.000 (0/0) | +0.000 (0/0) | +0.00 (0/0) | +0.00 (0/0) |
| current_goal: denied handling only (cheap vs ordinary) | +0.00 (0/0) | +0.000 (0/0) | +0.000 (0/0) | +0.00 (0/0) | +0.00 (0/0) |
| current_goal: partner provision only (provide vs none) | +5.53 (6/0) | +0.264 (6/0) | +0.191 (6/0) | +3.77 (6/0) | +6.73 (6/0) |
| current_goal: all three parts together (joint rule vs independent) | +5.53 (6/0) | +0.264 (6/0) | +0.191 (6/0) | +3.77 (6/0) | +6.73 (6/0) |
| information: current vs allowed (independent rule) | +4.52 (6/0) | +0.232 (5/1) | +0.055 (5/0) | +1.60 (6/0) | +2.61 (6/0) |
| information + local rule: current_goal vs current (independent rule) | -0.91 (1/5) | -0.011 (3/3) | +0.000 (1/3) | -0.91 (1/5) | -2.20 (0/6) |

