# Coordination workload audit and reference comparison

No RL training. Natural command/zone paths preserved; stress scheduling uses geometry only. Privileged methods are diagnostics, not upper bounds. Results remain exploratory; repeated chains are dependent.

| Fold/split | Unique runs | All pairs | Eligible stress pairs | Reference pairs | Native overlap % | Native different defended-zone ticks % |
|---|---|---|---|---|---|---|
| S2/train | 29 | 406 | 185 | 16 | 61.56 | 19.28 |
| S2/validation | 3 | 3 | 3 | 3 | 67.18 | 47.39 |
| S3/train | 25 | 300 | 74 | 16 | 59.89 | 11.34 |
| S3/validation | 3 | 3 | 2 | 2 | 65.52 | 38.47 |
| S6/train | 26 | 325 | 100 | 16 | 65.95 | 12.77 |
| S6/validation | 3 | 3 | 2 | 2 | 63.64 | 13.43 |

## References (all four settings are in summary.json)

| Fold/split | Profile | Method | E1 | P1 | Cost | Actual different-zone tick % | Raw demand-conflict tick % |
|---|---|---|---|---|---|---|---|---|
| S2/train | base | ordinary | 0.838 | 0.0 | 0.000 | 20.65 | 0.00 |
| S2/train | base | independent | 7.194 | 0.0375 | 9.186 | 20.60 | 11.49 |
| S2/train | base | slot_priority | 7.256 | 0.03125 | 9.174 | 20.41 | 11.33 |
| S2/train | base | slot_cheap | 7.406 | 0.0375 | 9.504 | 20.47 | 11.22 |
| S2/train | base | slot_cheap_partner | 7.469 | 0.03125 | 11.635 | 22.09 | 11.42 |
| S2/train | base | privileged_independent | 13.738 | 0.40625 | 10.621 | 22.24 | 12.54 |
| S2/train | base | privileged_coordinated | 14.688 | 0.525 | 11.102 | 27.31 | 14.56 |
| S2/train | stress | ordinary | 0.838 | 0.0 | 0.000 | 25.06 | 0.00 |
| S2/train | stress | independent | 7.169 | 0.03125 | 9.473 | 23.91 | 11.07 |
| S2/train | stress | slot_priority | 7.181 | 0.03125 | 9.473 | 23.91 | 11.07 |
| S2/train | stress | slot_cheap | 7.356 | 0.03125 | 9.781 | 24.03 | 11.02 |
| S2/train | stress | slot_cheap_partner | 7.275 | 0.03125 | 11.836 | 24.84 | 11.06 |
| S2/train | stress | privileged_independent | 13.725 | 0.39375 | 10.984 | 27.25 | 12.02 |
| S2/train | stress | privileged_coordinated | 14.556 | 0.48125 | 11.284 | 30.99 | 13.82 |
| S2/validation | base | ordinary | 0.667 | 0.0 | 0.000 | 22.37 | 0.00 |
| S2/validation | base | independent | 7.433 | 0.06666666666666667 | 10.507 | 22.64 | 10.85 |
| S2/validation | base | slot_priority | 7.300 | 0.0 | 10.433 | 27.97 | 12.62 |
| S2/validation | base | slot_cheap | 7.400 | 0.0 | 10.773 | 27.97 | 12.62 |
| S2/validation | base | slot_cheap_partner | 7.633 | 0.0 | 12.540 | 27.72 | 12.13 |
| S2/validation | base | privileged_independent | 13.433 | 0.4 | 11.887 | 21.67 | 11.46 |
| S2/validation | base | privileged_coordinated | 15.500 | 0.6 | 12.427 | 36.64 | 19.64 |
| S2/validation | stress | ordinary | 0.667 | 0.0 | 0.000 | 34.33 | 0.00 |
| S2/validation | stress | independent | 7.500 | 0.1 | 9.413 | 29.90 | 15.46 |
| S2/validation | stress | slot_priority | 7.600 | 0.03333333333333333 | 9.507 | 34.66 | 16.93 |
| S2/validation | stress | slot_cheap | 7.600 | 0.03333333333333333 | 9.707 | 35.14 | 16.76 |
| S2/validation | stress | slot_cheap_partner | 7.800 | 0.03333333333333333 | 10.967 | 34.59 | 16.49 |
| S2/validation | stress | privileged_independent | 12.233 | 0.36666666666666664 | 10.213 | 33.17 | 20.76 |
| S2/validation | stress | privileged_coordinated | 14.333 | 0.6 | 10.713 | 47.37 | 28.83 |
| S3/train | base | ordinary | 0.869 | 0.0 | 0.000 | 16.97 | 0.00 |
| S3/train | base | independent | 7.419 | 0.0625 | 11.111 | 17.34 | 11.81 |
| S3/train | base | slot_priority | 7.400 | 0.0625 | 11.111 | 17.34 | 11.81 |
| S3/train | base | slot_cheap | 7.406 | 0.0625 | 11.490 | 17.48 | 11.87 |
| S3/train | base | slot_cheap_partner | 7.406 | 0.0625 | 11.965 | 17.36 | 11.87 |
| S3/train | base | privileged_independent | 13.338 | 0.375 | 13.335 | 20.35 | 12.56 |
| S3/train | base | privileged_coordinated | 14.350 | 0.4875 | 13.741 | 24.21 | 14.63 |
| S3/train | stress | ordinary | 0.869 | 0.0 | 0.000 | 16.05 | 0.00 |
| S3/train | stress | independent | 7.381 | 0.05625 | 11.576 | 16.41 | 8.76 |
| S3/train | stress | slot_priority | 7.362 | 0.05625 | 11.576 | 16.41 | 8.76 |
| S3/train | stress | slot_cheap | 7.513 | 0.0625 | 11.860 | 16.46 | 8.74 |
| S3/train | stress | slot_cheap_partner | 7.500 | 0.0625 | 12.285 | 16.46 | 8.74 |
| S3/train | stress | privileged_independent | 12.725 | 0.29375 | 13.385 | 20.60 | 10.41 |
| S3/train | stress | privileged_coordinated | 14.231 | 0.46875 | 13.973 | 27.76 | 12.99 |
| S3/validation | base | ordinary | 0.350 | 0.0 | 0.000 | 30.30 | 0.00 |
| S3/validation | base | independent | 6.000 | 0.05 | 8.930 | 37.62 | 13.81 |
| S3/validation | base | slot_priority | 6.050 | 0.05 | 8.930 | 37.62 | 13.81 |
| S3/validation | base | slot_cheap | 5.950 | 0.05 | 8.500 | 37.13 | 14.36 |
| S3/validation | base | slot_cheap_partner | 5.950 | 0.05 | 8.700 | 37.13 | 14.36 |
| S3/validation | base | privileged_independent | 13.350 | 0.45 | 10.900 | 27.49 | 3.98 |
| S3/validation | base | privileged_coordinated | 13.700 | 0.45 | 11.180 | 39.84 | 11.55 |
| S3/validation | stress | ordinary | 0.350 | 0.0 | 0.000 | 65.52 | 0.00 |
| S3/validation | stress | independent | 6.100 | 0.1 | 8.680 | 42.15 | 16.59 |
| S3/validation | stress | slot_priority | 6.000 | 0.05 | 8.730 | 42.27 | 16.36 |
| S3/validation | stress | slot_cheap | 5.600 | 0.05 | 8.050 | 43.63 | 17.65 |
| S3/validation | stress | slot_cheap_partner | 5.600 | 0.05 | 8.400 | 43.63 | 17.65 |
| S3/validation | stress | privileged_independent | 11.950 | 0.45 | 9.760 | 50.22 | 17.62 |
| S3/validation | stress | privileged_coordinated | 13.100 | 0.6 | 10.180 | 66.09 | 25.75 |
| S6/train | base | ordinary | 0.700 | 0.0 | 0.000 | 20.33 | 0.00 |
| S6/train | base | independent | 6.138 | 0.00625 | 6.545 | 19.83 | 10.64 |
| S6/train | base | slot_priority | 6.138 | 0.00625 | 6.545 | 19.83 | 10.64 |
| S6/train | base | slot_cheap | 6.263 | 0.00625 | 6.785 | 19.89 | 10.64 |
| S6/train | base | slot_cheap_partner | 6.388 | 0.00625 | 9.848 | 24.27 | 11.63 |
| S6/train | base | privileged_independent | 13.656 | 0.45 | 8.384 | 26.53 | 11.89 |
| S6/train | base | privileged_coordinated | 14.006 | 0.4875 | 8.587 | 28.37 | 12.72 |
| S6/train | stress | ordinary | 0.700 | 0.0 | 0.000 | 30.08 | 0.00 |
| S6/train | stress | independent | 5.919 | 0.00625 | 6.461 | 29.29 | 11.06 |
| S6/train | stress | slot_priority | 5.919 | 0.00625 | 6.461 | 29.29 | 11.06 |
| S6/train | stress | slot_cheap | 5.969 | 0.00625 | 6.681 | 29.35 | 11.06 |
| S6/train | stress | slot_cheap_partner | 6.019 | 0.00625 | 9.812 | 33.94 | 11.44 |
| S6/train | stress | privileged_independent | 13.544 | 0.475 | 8.124 | 32.52 | 12.80 |
| S6/train | stress | privileged_coordinated | 13.762 | 0.49375 | 8.291 | 32.96 | 12.78 |
| S6/validation | base | ordinary | 0.650 | 0.0 | 0.000 | 7.55 | 0.00 |
| S6/validation | base | independent | 8.850 | 0.25 | 8.370 | 8.36 | 2.91 |
| S6/validation | base | slot_priority | 8.600 | 0.2 | 8.150 | 7.92 | 2.26 |
| S6/validation | base | slot_cheap | 8.600 | 0.2 | 8.210 | 7.92 | 2.26 |
| S6/validation | base | slot_cheap_partner | 8.450 | 0.0 | 12.670 | 11.70 | 1.89 |
| S6/validation | base | privileged_independent | 12.250 | 0.35 | 8.730 | 6.83 | 3.41 |
| S6/validation | base | privileged_coordinated | 13.950 | 0.5 | 9.600 | 12.97 | 6.01 |
| S6/validation | stress | ordinary | 0.650 | 0.0 | 0.000 | 4.00 | 0.00 |
| S6/validation | stress | independent | 7.850 | 0.05 | 8.220 | 6.23 | 1.95 |
| S6/validation | stress | slot_priority | 7.750 | 0.0 | 8.100 | 4.40 | 0.40 |
| S6/validation | stress | slot_cheap | 7.750 | 0.0 | 8.110 | 4.40 | 0.40 |
| S6/validation | stress | slot_cheap_partner | 7.800 | 0.0 | 11.160 | 9.20 | 0.40 |
| S6/validation | stress | privileged_independent | 15.650 | 0.6 | 9.200 | 21.97 | 7.21 |
| S6/validation | stress | privileged_coordinated | 15.650 | 0.6 | 9.200 | 21.97 | 7.21 |

## Primary public slot-priority screening

NO SCREENING SIGNAL FOR THIS PUBLIC HEURISTIC

[{"fold": "S2", "E1": 0.1, "P1": -0.06666666666666667}, {"fold": "S3", "E1": -0.1, "P1": -0.05}, {"fold": "S6", "E1": -0.1, "P1": -0.05}]

Actual stress-overlap threshold met by public independent reference: {"S2": true, "S3": true, "S6": false}

Low absolute public-heuristic P1 means weak prediction may hide coordination benefits. No signal is not proof against communication. Multiple-part slot_cheap_partner comparisons cannot isolate slot allocation. All interventions share identical recorded inputs and uniforms; policy-dependent termination and redirects change the reached trajectories. Structural geometry ignores early termination and is not measured execution pressure. Training reference pairs are capped. P1 tables pool eligible streams; paired differences and screening weight cases equally within each fold. Current-goal diagnostics use forbidden deployment information and must not be trained as teachers from validation traces.
