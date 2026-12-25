# Mission v1.2.1 corrected rule frontier (previously opened test attackers)

B = best_fixed cost per bundle in the same setting. P1 at a budget = upper concave hull of (cost per bundle, P1) over the family's thresholds plus the null policy (mixing thresholds across bundles is a policy; budget met in expectation). Thresholds and budgets read on these same attackers: optimistic. oracle / oracle_ever = REFERENCES (use the future). random = control signal. Main table: idle response 0 (a zone with no observed session answers null). Intervals resample eligible recorded attacker clusters with mixture weights fixed. Repeated encounters are grouped within attacker. Peer-interaction dependence and threshold-selection noise are not modelled. Use TEST_FIXED.md for validation-chosen mixtures applied to the previously opened test set.


## Summary (independent structure; P1 from the hull)

| setting | B | best_fixed P1 | random @B | seq @B | bag @B | oracle @B | oracle_ever @B | random @0.75B | seq @0.75B | bag @0.75B | oracle @0.75B | max abs(centralized − independent) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| primary | 40.3 | 0.012 | 0.357 | 0.347 | 0.352 | 0.309 | 0.350 | 0.324 | 0.315 | 0.314 | 0.309 | 0.007 |
| K2 | 40.3 | 0.012 | 0.480 | 0.481 | 0.476 | 0.460 | 0.496 | 0.360 | 0.361 | 0.358 | 0.392 | 0.001 |
| K3 | 40.3 | 0.012 | 0.496 | 0.486 | 0.492 | 0.497 | 0.520 | 0.372 | 0.365 | 0.369 | 0.398 | 0.000 |
| harden10 | 40.3 | 0.012 | 0.441 | 0.436 | 0.441 | 0.368 | 0.439 | 0.380 | 0.376 | 0.379 | 0.368 | 0.009 |
| harden60 | 40.3 | 0.012 | 0.301 | 0.294 | 0.301 | 0.260 | 0.299 | 0.272 | 0.266 | 0.272 | 0.260 | 0.007 |
| beta0.4 | 40.1 | 0.005 | 0.265 | 0.262 | 0.263 | 0.212 | 0.262 | 0.265 | 0.262 | 0.263 | 0.212 | 0.005 |
| release | 40.3 | 0.012 | 0.390 | 0.381 | 0.385 | 0.318 | 0.388 | 0.379 | 0.378 | 0.371 | 0.318 | 0.005 |
| K3_release | 40.3 | 0.012 | 0.535 | 0.544 | 0.551 | 0.497 | 0.582 | 0.403 | 0.413 | 0.423 | 0.492 | 0.000 |


## primary  ({"beta":0.2,"harden_minutes":30.0,"k":1,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.012, E1 17.86, depth 7.13, cost/bundle 40.3 (= B), cost/engaged 0.751; null: P1 0.002, E1 1.69

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.217 | 0.324 | 0.357 | 1.00x thr 0.5 | 19.43 | 7.55 | 0.571 | 0.48 | 0.357 (33.3) |
| independent | tactic | 0.205 | 0.275 | 0.275 | 1.00x thr 0.5 | 20.37 | 7.69 | 0.443 | 0.26 | 0.275 (27.1) |
| independent | bag | 0.210 | 0.314 | 0.352 | 1.00x thr 0.02 | 19.68 | 7.63 | 0.576 | 0.48 | 0.352 (34.0) |
| independent | seq | 0.211 | 0.315 | 0.347 | 1.00x thr 0.02 | 19.70 | 7.63 | 0.575 | 0.48 | 0.347 (34.0) |
| independent | oracle | 0.224 | 0.309 | 0.309 | 1.00x thr 0.5 | 20.69 | 7.88 | 0.448 | 0.33 | 0.309 (27.8) |
| independent | oracle_ever | 0.216 | 0.323 | 0.350 | 1.00x thr 0.5 | 19.73 | 7.61 | 0.554 | 0.44 | 0.350 (32.8) |
| centralized | random | 0.216 | 0.323 | 0.356 | 1.00x thr 0.5 | 19.42 | 7.54 | 0.571 | 0.48 | 0.356 (33.3) |
| centralized | tactic | 0.205 | 0.275 | 0.275 | 1.00x thr 0.5 | 20.37 | 7.69 | 0.443 | 0.26 | 0.275 (27.1) |
| centralized | bag | 0.208 | 0.312 | 0.345 | 1.00x thr 0.02 | 19.50 | 7.59 | 0.575 | 0.48 | 0.345 (33.6) |
| centralized | seq | 0.210 | 0.315 | 0.345 | 1.00x thr 0.02 | 19.66 | 7.62 | 0.574 | 0.47 | 0.345 (33.8) |
| centralized | oracle | 0.224 | 0.309 | 0.309 | 1.00x thr 0.5 | 20.69 | 7.88 | 0.448 | 0.33 | 0.309 (27.8) |
| centralized | oracle_ever | 0.218 | 0.326 | 0.354 | 1.00x thr 0.5 | 19.76 | 7.62 | 0.554 | 0.44 | 0.354 (32.8) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.362 at cost 69.9, independent seq 0.357 at cost 69.6, centralized random 0.359 at cost 69.8, centralized seq 0.352 at cost 69.3

Differences (95% interval):

- @0.75B independent: tactic − random -0.049 [-0.095, -0.002]
- @0.75B independent: bag − random -0.010 [-0.026, +0.007]
- @0.75B independent: seq − random -0.009 [-0.034, +0.016]
- @0.75B independent: oracle − random -0.015 [-0.057, +0.027]
- @0.75B independent: oracle_ever − random -0.001 [-0.019, +0.016]
- @0.75B centralized: tactic − random -0.048 [-0.094, -0.000]
- @0.75B centralized: bag − random -0.011 [-0.028, +0.007]
- @0.75B centralized: seq − random -0.008 [-0.033, +0.017]
- @0.75B centralized: oracle − random -0.013 [-0.056, +0.028]
- @0.75B centralized: oracle_ever − random +0.003 [-0.014, +0.019]
- @0.75B centralized − independent (random) -0.001 [-0.004, +0.000]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) -0.002 [-0.008, +0.002]
- @0.75B centralized − independent (seq) -0.000 [-0.004, +0.001]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.003 [-0.004, +0.011]
- @0.75B independent: seq − bag +0.001 [-0.020, +0.021]
- @1.0B independent: tactic − random -0.082 [-0.130, -0.032]
- @1.0B independent: bag − random -0.005 [-0.024, +0.014]
- @1.0B independent: seq − random -0.010 [-0.029, +0.009]
- @1.0B independent: oracle − random -0.048 [-0.091, -0.005]
- @1.0B independent: oracle_ever − random -0.007 [-0.027, +0.012]
- @1.0B centralized: tactic − random -0.080 [-0.128, -0.031]
- @1.0B centralized: bag − random -0.010 [-0.029, +0.010]
- @1.0B centralized: seq − random -0.010 [-0.029, +0.009]
- @1.0B centralized: oracle − random -0.046 [-0.089, -0.005]
- @1.0B centralized: oracle_ever − random -0.002 [-0.021, +0.015]
- @1.0B centralized − independent (random) -0.002 [-0.005, +0.000]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) -0.007 [-0.017, +0.002]
- @1.0B centralized − independent (seq) -0.002 [-0.005, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.003 [-0.003, +0.012]
- @1.0B independent: seq − bag -0.005 [-0.012, +0.002]
- @B independent random (no information) − best_fixed +0.345 [+0.296, +0.393]

## K2  ({"beta":0.2,"harden_minutes":30.0,"k":2,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.012, E1 17.86, depth 7.13, cost/bundle 40.3 (= B), cost/engaged 0.751; null: P1 0.002, E1 1.69

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.241 | 0.360 | 0.480 | 0.10x thr null + 0.90x thr 0.5 | 20.03 | 7.61 | 0.670 | 0.13 | 0.540 (45.8) |
| independent | tactic | 0.234 | 0.350 | 0.373 | 1.00x thr 0.5 | 21.98 | 8.14 | 0.488 | 0.04 | 0.373 (32.2) |
| independent | bag | 0.239 | 0.358 | 0.476 | 0.10x thr null + 0.90x thr 0.07 | 19.73 | 7.57 | 0.680 | 0.14 | 0.540 (45.8) |
| independent | seq | 0.241 | 0.361 | 0.481 | 0.10x thr null + 0.90x thr 0.05 | 20.75 | 7.81 | 0.646 | 0.12 | 0.542 (45.5) |
| independent | oracle | 0.262 | 0.392 | 0.460 | 1.00x thr 0.5 | 23.26 | 8.49 | 0.508 | 0.07 | 0.460 (35.5) |
| independent | oracle_ever | 0.249 | 0.373 | 0.496 | 0.07x thr null + 0.93x thr 0.5 | 20.70 | 7.76 | 0.648 | 0.12 | 0.535 (43.4) |
| centralized | random | 0.241 | 0.361 | 0.480 | 0.10x thr null + 0.90x thr 0.5 | 20.03 | 7.61 | 0.670 | 0.13 | 0.542 (45.8) |
| centralized | tactic | 0.234 | 0.350 | 0.373 | 1.00x thr 0.5 | 21.96 | 8.14 | 0.488 | 0.04 | 0.373 (32.1) |
| centralized | bag | 0.239 | 0.358 | 0.476 | 0.10x thr null + 0.90x thr 0.07 | 19.73 | 7.57 | 0.680 | 0.14 | 0.538 (45.7) |
| centralized | seq | 0.241 | 0.361 | 0.481 | 0.10x thr null + 0.90x thr 0.05 | 20.76 | 7.81 | 0.646 | 0.12 | 0.542 (45.5) |
| centralized | oracle | 0.262 | 0.392 | 0.460 | 1.00x thr 0.5 | 23.26 | 8.49 | 0.508 | 0.07 | 0.460 (35.5) |
| centralized | oracle_ever | 0.249 | 0.373 | 0.496 | 0.07x thr null + 0.93x thr 0.5 | 20.70 | 7.76 | 0.648 | 0.12 | 0.535 (43.4) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.530 at cost 84.7, independent seq 0.532 at cost 84.2, centralized random 0.530 at cost 84.7, centralized seq 0.532 at cost 84.2

Differences (95% interval):

- @0.75B independent: tactic − random -0.011 [-0.063, +0.036]
- @0.75B independent: bag − random -0.003 [-0.015, +0.010]
- @0.75B independent: seq − random +0.001 [-0.018, +0.018]
- @0.75B independent: oracle − random +0.031 [-0.011, +0.072]
- @0.75B independent: oracle_ever − random +0.012 [-0.001, +0.025]
- @0.75B centralized: tactic − random -0.010 [-0.063, +0.037]
- @0.75B centralized: bag − random -0.003 [-0.015, +0.009]
- @0.75B centralized: seq − random +0.000 [-0.017, +0.018]
- @0.75B centralized: oracle − random +0.031 [-0.010, +0.071]
- @0.75B centralized: oracle_ever − random +0.012 [-0.001, +0.025]
- @0.75B centralized − independent (random) +0.000 [-0.003, +0.004]
- @0.75B centralized − independent (tactic) +0.001 [+0.000, +0.001]
- @0.75B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @0.75B independent: seq − bag +0.004 [-0.011, +0.019]
- @1.0B independent: tactic − random -0.107 [-0.166, -0.053]
- @1.0B independent: bag − random -0.004 [-0.019, +0.013]
- @1.0B independent: seq − random +0.001 [-0.024, +0.024]
- @1.0B independent: oracle − random -0.020 [-0.071, +0.029]
- @1.0B independent: oracle_ever − random +0.016 [-0.001, +0.034]
- @1.0B centralized: tactic − random -0.108 [-0.166, -0.053]
- @1.0B centralized: bag − random -0.004 [-0.020, +0.012]
- @1.0B centralized: seq − random +0.001 [-0.022, +0.024]
- @1.0B centralized: oracle − random -0.021 [-0.070, +0.027]
- @1.0B centralized: oracle_ever − random +0.016 [-0.001, +0.033]
- @1.0B centralized − independent (random) +0.000 [-0.004, +0.005]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @1.0B independent: seq − bag +0.005 [-0.015, +0.025]
- @B independent random (no information) − best_fixed +0.468 [+0.413, +0.519]

## K3  ({"beta":0.2,"harden_minutes":30.0,"k":3,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.012, E1 17.86, depth 7.13, cost/bundle 40.3 (= B), cost/engaged 0.751; null: P1 0.002, E1 1.69

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.249 | 0.372 | 0.496 | 0.19x thr null + 0.81x thr 0.3 | 19.20 | 7.30 | 0.699 | 0.00 | 0.612 (49.7) |
| independent | tactic | 0.234 | 0.350 | 0.381 | 1.00x thr 0.5 | 22.24 | 8.20 | 0.493 | 0.00 | 0.381 (32.9) |
| independent | bag | 0.247 | 0.369 | 0.492 | 0.19x thr null + 0.81x thr 0.02 | 19.16 | 7.26 | 0.700 | 0.00 | 0.610 (50.0) |
| independent | seq | 0.244 | 0.365 | 0.486 | 0.19x thr null + 0.81x thr 0.02 | 19.25 | 7.29 | 0.697 | 0.00 | 0.600 (49.7) |
| independent | oracle | 0.266 | 0.398 | 0.497 | 1.00x thr 0.5 | 23.98 | 8.65 | 0.525 | 0.00 | 0.497 (37.7) |
| independent | oracle_ever | 0.261 | 0.390 | 0.520 | 0.14x thr null + 0.86x thr 0.5 | 20.19 | 7.54 | 0.665 | 0.00 | 0.605 (46.9) |
| centralized | random | 0.249 | 0.372 | 0.496 | 0.19x thr null + 0.81x thr 0.3 | 19.20 | 7.30 | 0.699 | 0.00 | 0.612 (49.7) |
| centralized | tactic | 0.234 | 0.350 | 0.381 | 1.00x thr 0.5 | 22.24 | 8.20 | 0.493 | 0.00 | 0.381 (32.9) |
| centralized | bag | 0.247 | 0.369 | 0.492 | 0.19x thr null + 0.81x thr 0.02 | 19.16 | 7.26 | 0.700 | 0.00 | 0.610 (50.0) |
| centralized | seq | 0.244 | 0.365 | 0.486 | 0.19x thr null + 0.81x thr 0.02 | 19.25 | 7.29 | 0.697 | 0.00 | 0.600 (49.7) |
| centralized | oracle | 0.266 | 0.398 | 0.497 | 1.00x thr 0.5 | 23.98 | 8.65 | 0.525 | 0.00 | 0.497 (37.7) |
| centralized | oracle_ever | 0.261 | 0.390 | 0.520 | 0.14x thr null + 0.86x thr 0.5 | 20.19 | 7.54 | 0.665 | 0.00 | 0.605 (46.9) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.598 at cost 90.9, independent seq 0.586 at cost 90.7, centralized random 0.598 at cost 90.9, centralized seq 0.586 at cost 90.7

Differences (95% interval):

- @0.75B independent: tactic − random -0.022 [-0.075, +0.023]
- @0.75B independent: bag − random -0.003 [-0.007, +0.001]
- @0.75B independent: seq − random -0.007 [-0.017, -0.000]
- @0.75B independent: oracle − random +0.026 [-0.013, +0.063]
- @0.75B independent: oracle_ever − random +0.018 [+0.011, +0.024]
- @0.75B centralized: tactic − random -0.022 [-0.075, +0.023]
- @0.75B centralized: bag − random -0.003 [-0.007, +0.001]
- @0.75B centralized: seq − random -0.007 [-0.017, -0.000]
- @0.75B centralized: oracle − random +0.026 [-0.013, +0.063]
- @0.75B centralized: oracle_ever − random +0.018 [+0.011, +0.024]
- @0.75B centralized − independent (random) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @0.75B independent: seq − bag -0.004 [-0.013, +0.001]
- @1.0B independent: tactic − random -0.115 [-0.174, -0.062]
- @1.0B independent: bag − random -0.004 [-0.010, +0.002]
- @1.0B independent: seq − random -0.010 [-0.022, -0.000]
- @1.0B independent: oracle − random +0.001 [-0.048, +0.048]
- @1.0B independent: oracle_ever − random +0.024 [+0.014, +0.033]
- @1.0B centralized: tactic − random -0.115 [-0.174, -0.062]
- @1.0B centralized: bag − random -0.004 [-0.010, +0.002]
- @1.0B centralized: seq − random -0.010 [-0.022, -0.000]
- @1.0B centralized: oracle − random +0.001 [-0.048, +0.048]
- @1.0B centralized: oracle_ever − random +0.024 [+0.014, +0.033]
- @1.0B centralized − independent (random) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @1.0B independent: seq − bag -0.006 [-0.017, +0.001]
- @B independent random (no information) − best_fixed +0.484 [+0.434, +0.532]

## harden10  ({"beta":0.2,"harden_minutes":10.0,"k":1,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.012, E1 17.86, depth 7.13, cost/bundle 40.3 (= B), cost/engaged 0.751; null: P1 0.002, E1 1.69

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.254 | 0.380 | 0.441 | 1.00x thr 0.0 | 19.69 | 7.64 | 0.595 | 0.48 | 0.441 (35.1) |
| independent | tactic | 0.240 | 0.330 | 0.330 | 1.00x thr 0.5 | 20.37 | 7.69 | 0.454 | 0.26 | 0.330 (27.8) |
| independent | bag | 0.254 | 0.379 | 0.441 | 1.00x thr 0.02 | 19.68 | 7.63 | 0.595 | 0.48 | 0.441 (35.1) |
| independent | seq | 0.251 | 0.376 | 0.436 | 1.00x thr 0.02 | 19.70 | 7.63 | 0.594 | 0.48 | 0.436 (35.1) |
| independent | oracle | 0.259 | 0.368 | 0.368 | 1.00x thr 0.5 | 20.69 | 7.88 | 0.461 | 0.33 | 0.368 (28.6) |
| independent | oracle_ever | 0.262 | 0.392 | 0.439 | 1.00x thr 0.5 | 19.73 | 7.61 | 0.572 | 0.44 | 0.439 (33.9) |
| centralized | random | 0.255 | 0.381 | 0.439 | 1.00x thr 0.3 | 19.79 | 7.63 | 0.591 | 0.48 | 0.439 (35.1) |
| centralized | tactic | 0.240 | 0.330 | 0.330 | 1.00x thr 0.5 | 20.37 | 7.69 | 0.454 | 0.26 | 0.330 (27.8) |
| centralized | bag | 0.251 | 0.376 | 0.432 | 1.00x thr 0.02 | 19.50 | 7.59 | 0.593 | 0.48 | 0.432 (34.7) |
| centralized | seq | 0.251 | 0.376 | 0.434 | 1.00x thr 0.02 | 19.66 | 7.62 | 0.592 | 0.47 | 0.434 (34.9) |
| centralized | oracle | 0.259 | 0.368 | 0.368 | 1.00x thr 0.5 | 20.69 | 7.88 | 0.461 | 0.33 | 0.368 (28.6) |
| centralized | oracle_ever | 0.262 | 0.392 | 0.439 | 1.00x thr 0.5 | 19.76 | 7.62 | 0.571 | 0.44 | 0.439 (33.9) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.448 at cost 73.4, independent seq 0.444 at cost 73.1, centralized random 0.444 at cost 72.7, centralized seq 0.441 at cost 72.9

Differences (95% interval):

- @0.75B independent: tactic − random -0.050 [-0.098, -0.000]
- @0.75B independent: bag − random -0.000 [-0.021, +0.023]
- @0.75B independent: seq − random -0.003 [-0.022, +0.018]
- @0.75B independent: oracle − random -0.012 [-0.054, +0.031]
- @0.75B independent: oracle_ever − random +0.012 [-0.009, +0.037]
- @0.75B centralized: tactic − random -0.052 [-0.102, -0.004]
- @0.75B centralized: bag − random -0.005 [-0.017, +0.008]
- @0.75B centralized: seq − random -0.005 [-0.019, +0.009]
- @0.75B centralized: oracle − random -0.014 [-0.055, +0.027]
- @0.75B centralized: oracle_ever − random +0.010 [-0.001, +0.024]
- @0.75B centralized − independent (random) +0.002 [-0.019, +0.024]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) -0.003 [-0.012, +0.005]
- @0.75B centralized − independent (seq) +0.000 [-0.003, +0.002]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) -0.000 [-0.008, +0.009]
- @0.75B independent: seq − bag -0.003 [-0.011, +0.005]
- @1.0B independent: tactic − random -0.111 [-0.164, -0.060]
- @1.0B independent: bag − random +0.000 [+0.000, +0.000]
- @1.0B independent: seq − random -0.005 [-0.012, +0.002]
- @1.0B independent: oracle − random -0.074 [-0.116, -0.031]
- @1.0B independent: oracle_ever − random -0.002 [-0.005, +0.000]
- @1.0B centralized: tactic − random -0.109 [-0.162, -0.058]
- @1.0B centralized: bag − random -0.007 [-0.026, +0.010]
- @1.0B centralized: seq − random -0.005 [-0.024, +0.012]
- @1.0B centralized: oracle − random -0.072 [-0.115, -0.031]
- @1.0B centralized: oracle_ever − random +0.000 [-0.014, +0.015]
- @1.0B centralized − independent (random) -0.002 [-0.021, +0.017]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) -0.009 [-0.019, +0.000]
- @1.0B centralized − independent (seq) -0.002 [-0.005, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.000 [-0.009, +0.010]
- @1.0B independent: seq − bag -0.005 [-0.012, +0.002]
- @B independent random (no information) − best_fixed +0.429 [+0.373, +0.480]

## harden60  ({"beta":0.2,"harden_minutes":60.0,"k":1,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.012, E1 17.86, depth 7.13, cost/bundle 40.3 (= B), cost/engaged 0.751; null: P1 0.002, E1 1.69

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.182 | 0.272 | 0.301 | 1.00x thr 0.0 | 19.69 | 7.64 | 0.566 | 0.48 | 0.301 (33.4) |
| independent | tactic | 0.169 | 0.222 | 0.222 | 1.00x thr 0.5 | 20.37 | 7.69 | 0.435 | 0.26 | 0.222 (26.6) |
| independent | bag | 0.182 | 0.272 | 0.301 | 1.00x thr 0.02 | 19.68 | 7.63 | 0.565 | 0.48 | 0.301 (33.4) |
| independent | seq | 0.178 | 0.266 | 0.294 | 1.00x thr 0.02 | 19.70 | 7.63 | 0.564 | 0.48 | 0.294 (33.3) |
| independent | oracle | 0.192 | 0.260 | 0.260 | 1.00x thr 0.5 | 20.69 | 7.88 | 0.439 | 0.33 | 0.260 (27.3) |
| independent | oracle_ever | 0.188 | 0.281 | 0.299 | 1.00x thr 0.5 | 19.73 | 7.61 | 0.543 | 0.44 | 0.299 (32.1) |
| centralized | random | 0.183 | 0.274 | 0.299 | 1.00x thr 0.0 | 19.50 | 7.61 | 0.564 | 0.48 | 0.299 (33.0) |
| centralized | tactic | 0.169 | 0.222 | 0.222 | 1.00x thr 0.5 | 20.37 | 7.69 | 0.435 | 0.26 | 0.222 (26.6) |
| centralized | bag | 0.180 | 0.269 | 0.294 | 1.00x thr 0.02 | 19.50 | 7.59 | 0.564 | 0.48 | 0.294 (33.0) |
| centralized | seq | 0.178 | 0.266 | 0.292 | 1.00x thr 0.02 | 19.66 | 7.62 | 0.563 | 0.47 | 0.292 (33.2) |
| centralized | oracle | 0.192 | 0.260 | 0.260 | 1.00x thr 0.5 | 20.69 | 7.88 | 0.439 | 0.33 | 0.260 (27.3) |
| centralized | oracle_ever | 0.188 | 0.281 | 0.299 | 1.00x thr 0.5 | 19.76 | 7.62 | 0.542 | 0.44 | 0.299 (32.1) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.309 at cost 67.6, independent seq 0.304 at cost 67.4, centralized random 0.303 at cost 66.9, centralized seq 0.297 at cost 67.1

Differences (95% interval):

- @0.75B independent: tactic − random -0.050 [-0.093, -0.008]
- @0.75B independent: bag − random +0.000 [+0.000, +0.000]
- @0.75B independent: seq − random -0.005 [-0.012, -0.001]
- @0.75B independent: oracle − random -0.012 [-0.046, +0.021]
- @0.75B independent: oracle_ever − random +0.009 [+0.005, +0.012]
- @0.75B centralized: tactic − random -0.052 [-0.096, -0.009]
- @0.75B centralized: bag − random -0.005 [-0.016, +0.005]
- @0.75B centralized: seq − random -0.008 [-0.019, +0.003]
- @0.75B centralized: oracle − random -0.014 [-0.046, +0.015]
- @0.75B centralized: oracle_ever − random +0.007 [-0.001, +0.015]
- @0.75B centralized − independent (random) +0.002 [-0.007, +0.012]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) -0.003 [-0.012, +0.005]
- @0.75B centralized − independent (seq) -0.000 [-0.004, +0.001]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.000 [-0.005, +0.005]
- @0.75B independent: seq − bag -0.006 [-0.012, -0.001]
- @1.0B independent: tactic − random -0.079 [-0.125, -0.034]
- @1.0B independent: bag − random +0.000 [+0.000, +0.000]
- @1.0B independent: seq − random -0.007 [-0.014, -0.002]
- @1.0B independent: oracle − random -0.041 [-0.077, -0.007]
- @1.0B independent: oracle_ever − random -0.002 [-0.005, +0.000]
- @1.0B centralized: tactic − random -0.077 [-0.125, -0.031]
- @1.0B centralized: bag − random -0.005 [-0.015, +0.005]
- @1.0B centralized: seq − random -0.007 [-0.019, +0.005]
- @1.0B centralized: oracle − random -0.039 [-0.072, -0.009]
- @1.0B centralized: oracle_ever − random +0.000 [-0.009, +0.009]
- @1.0B centralized − independent (random) -0.002 [-0.012, +0.009]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) -0.007 [-0.015, +0.000]
- @1.0B centralized − independent (seq) -0.002 [-0.005, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.000 [-0.005, +0.005]
- @1.0B independent: seq − bag -0.007 [-0.014, -0.002]
- @B independent random (no information) − best_fixed +0.289 [+0.241, +0.342]

## beta0.4  ({"beta":0.4,"harden_minutes":30.0,"k":1,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.005, E1 12.86, depth 6.04, cost/bundle 40.1 (= B), cost/engaged 1.040; null: P1 0.000, E1 1.25

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.210 | 0.265 | 0.265 | 1.00x thr 0.3 | 12.19 | 5.79 | 0.699 | 0.39 | 0.265 (25.6) |
| independent | tactic | 0.173 | 0.174 | 0.174 | 1.00x thr 0.5 | 13.41 | 6.24 | 0.501 | 0.19 | 0.174 (20.2) |
| independent | bag | 0.207 | 0.263 | 0.263 | 1.00x thr 0.02 | 12.03 | 5.74 | 0.705 | 0.39 | 0.263 (25.4) |
| independent | seq | 0.206 | 0.262 | 0.262 | 1.00x thr 0.02 | 12.06 | 5.76 | 0.703 | 0.38 | 0.262 (25.4) |
| independent | oracle | 0.205 | 0.212 | 0.212 | 1.00x thr 0.5 | 13.31 | 6.24 | 0.520 | 0.23 | 0.212 (20.8) |
| independent | oracle_ever | 0.214 | 0.262 | 0.262 | 1.00x thr 0.5 | 12.08 | 5.73 | 0.675 | 0.36 | 0.262 (24.5) |
| centralized | random | 0.211 | 0.267 | 0.267 | 1.00x thr 0.0 | 12.05 | 5.75 | 0.701 | 0.38 | 0.267 (25.3) |
| centralized | tactic | 0.173 | 0.174 | 0.174 | 1.00x thr 0.5 | 13.49 | 6.25 | 0.500 | 0.19 | 0.174 (20.3) |
| centralized | bag | 0.206 | 0.260 | 0.260 | 1.00x thr 0.02 | 12.00 | 5.73 | 0.703 | 0.38 | 0.260 (25.3) |
| centralized | seq | 0.204 | 0.256 | 0.256 | 1.00x thr 0.02 | 11.95 | 5.72 | 0.702 | 0.38 | 0.256 (25.2) |
| centralized | oracle | 0.205 | 0.212 | 0.212 | 1.00x thr 0.5 | 13.31 | 6.25 | 0.520 | 0.23 | 0.212 (20.8) |
| centralized | oracle_ever | 0.216 | 0.263 | 0.263 | 1.00x thr 0.5 | 12.08 | 5.73 | 0.675 | 0.35 | 0.263 (24.5) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.265 at cost 58.0, independent seq 0.263 at cost 57.8, centralized random 0.267 at cost 57.6, centralized seq 0.253 at cost 57.2

Differences (95% interval):

- @0.75B independent: tactic − random -0.091 [-0.133, -0.051]
- @0.75B independent: bag − random -0.002 [-0.014, +0.009]
- @0.75B independent: seq − random -0.003 [-0.015, +0.009]
- @0.75B independent: oracle − random -0.053 [-0.089, -0.017]
- @0.75B independent: oracle_ever − random -0.003 [-0.015, +0.009]
- @0.75B centralized: tactic − random -0.092 [-0.133, -0.051]
- @0.75B centralized: bag − random -0.007 [-0.019, +0.005]
- @0.75B centralized: seq − random -0.010 [-0.022, +0.002]
- @0.75B centralized: oracle − random -0.055 [-0.089, -0.024]
- @0.75B centralized: oracle_ever − random -0.003 [-0.012, +0.005]
- @0.75B centralized − independent (random) +0.002 [-0.012, +0.015]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) -0.003 [-0.009, +0.000]
- @0.75B centralized − independent (seq) -0.005 [-0.012, +0.000]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.002 [-0.003, +0.009]
- @0.75B independent: seq − bag -0.002 [-0.007, +0.003]
- @1.0B independent: tactic − random -0.091 [-0.133, -0.051]
- @1.0B independent: bag − random -0.002 [-0.014, +0.009]
- @1.0B independent: seq − random -0.003 [-0.015, +0.009]
- @1.0B independent: oracle − random -0.053 [-0.089, -0.017]
- @1.0B independent: oracle_ever − random -0.003 [-0.015, +0.009]
- @1.0B centralized: tactic − random -0.092 [-0.133, -0.051]
- @1.0B centralized: bag − random -0.007 [-0.019, +0.005]
- @1.0B centralized: seq − random -0.010 [-0.022, +0.002]
- @1.0B centralized: oracle − random -0.055 [-0.089, -0.024]
- @1.0B centralized: oracle_ever − random -0.003 [-0.012, +0.005]
- @1.0B centralized − independent (random) +0.002 [-0.012, +0.015]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) -0.003 [-0.009, +0.000]
- @1.0B centralized − independent (seq) -0.005 [-0.012, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.002 [-0.003, +0.009]
- @1.0B independent: seq − bag -0.002 [-0.007, +0.003]
- @B independent random (no information) − best_fixed +0.260 [+0.215, +0.306]

## release  ({"beta":0.2,"harden_minutes":30.0,"k":1,"pool_cost":0.5,"redirects":true,"release_on_harden":true})

best_fixed: P1 0.012, E1 17.86, depth 7.13, cost/bundle 40.3 (= B), cost/engaged 0.751; null: P1 0.002, E1 1.69

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.254 | 0.379 | 0.390 | 1.00x thr 0.3 | 18.25 | 7.33 | 0.581 | 0.62 | 0.390 (31.8) |
| independent | tactic | 0.265 | 0.306 | 0.306 | 1.00x thr 0.5 | 19.05 | 7.52 | 0.407 | 0.31 | 0.306 (23.2) |
| independent | bag | 0.252 | 0.371 | 0.385 | 1.00x thr 0.05 | 18.33 | 7.36 | 0.572 | 0.62 | 0.385 (31.5) |
| independent | seq | 0.255 | 0.378 | 0.381 | 1.00x thr 0.02 | 18.42 | 7.37 | 0.580 | 0.60 | 0.381 (32.1) |
| independent | oracle | 0.275 | 0.318 | 0.318 | 1.00x thr 0.5 | 19.27 | 7.67 | 0.403 | 0.37 | 0.318 (23.3) |
| independent | oracle_ever | 0.257 | 0.385 | 0.388 | 1.00x thr 0.5 | 18.40 | 7.36 | 0.551 | 0.57 | 0.388 (30.4) |
| centralized | random | 0.254 | 0.380 | 0.390 | 1.00x thr 0.3 | 18.28 | 7.35 | 0.578 | 0.58 | 0.390 (31.7) |
| centralized | tactic | 0.266 | 0.306 | 0.306 | 1.00x thr 0.5 | 19.01 | 7.51 | 0.406 | 0.30 | 0.306 (23.1) |
| centralized | bag | 0.252 | 0.367 | 0.379 | 1.00x thr 0.02 | 18.31 | 7.37 | 0.577 | 0.60 | 0.379 (31.7) |
| centralized | seq | 0.255 | 0.376 | 0.381 | 1.00x thr 0.02 | 18.40 | 7.36 | 0.577 | 0.59 | 0.381 (31.8) |
| centralized | oracle | 0.275 | 0.318 | 0.318 | 1.00x thr 0.5 | 19.27 | 7.67 | 0.403 | 0.37 | 0.318 (23.3) |
| centralized | oracle_ever | 0.260 | 0.389 | 0.391 | 1.00x thr 0.5 | 18.41 | 7.34 | 0.550 | 0.55 | 0.391 (30.4) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.395 at cost 67.0, independent seq 0.386 at cost 67.4, centralized random 0.393 at cost 66.8, centralized seq 0.385 at cost 67.1

Differences (95% interval):

- @0.75B independent: tactic − random -0.073 [-0.124, -0.026]
- @0.75B independent: bag − random -0.008 [-0.029, +0.013]
- @0.75B independent: seq − random -0.001 [-0.031, +0.029]
- @0.75B independent: oracle − random -0.061 [-0.103, -0.020]
- @0.75B independent: oracle_ever − random +0.006 [-0.014, +0.025]
- @0.75B centralized: tactic − random -0.074 [-0.127, -0.022]
- @0.75B centralized: bag − random -0.012 [-0.037, +0.011]
- @0.75B centralized: seq − random -0.003 [-0.036, +0.029]
- @0.75B centralized: oracle − random -0.062 [-0.102, -0.022]
- @0.75B centralized: oracle_ever − random +0.009 [-0.014, +0.034]
- @0.75B centralized − independent (random) +0.000 [-0.017, +0.018]
- @0.75B centralized − independent (tactic) +0.000 [-0.005, +0.005]
- @0.75B centralized − independent (bag) -0.004 [-0.009, -0.000]
- @0.75B centralized − independent (seq) -0.002 [-0.009, +0.003]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.004 [-0.004, +0.014]
- @0.75B independent: seq − bag +0.007 [-0.020, +0.035]
- @1.0B independent: tactic − random -0.084 [-0.138, -0.032]
- @1.0B independent: bag − random -0.005 [-0.019, +0.009]
- @1.0B independent: seq − random -0.009 [-0.021, +0.005]
- @1.0B independent: oracle − random -0.072 [-0.118, -0.029]
- @1.0B independent: oracle_ever − random -0.002 [-0.017, +0.014]
- @1.0B centralized: tactic − random -0.084 [-0.138, -0.032]
- @1.0B centralized: bag − random -0.010 [-0.026, +0.003]
- @1.0B centralized: seq − random -0.009 [-0.026, +0.009]
- @1.0B centralized: oracle − random -0.072 [-0.116, -0.029]
- @1.0B centralized: oracle_ever − random +0.002 [-0.012, +0.015]
- @1.0B centralized − independent (random) +0.000 [-0.009, +0.009]
- @1.0B centralized − independent (tactic) +0.000 [-0.005, +0.005]
- @1.0B centralized − independent (bag) -0.005 [-0.014, +0.003]
- @1.0B centralized − independent (seq) +0.000 [-0.009, +0.009]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.003 [-0.005, +0.014]
- @1.0B independent: seq − bag -0.003 [-0.010, +0.003]
- @B independent random (no information) − best_fixed +0.378 [+0.323, +0.431]

## K3_release  ({"beta":0.2,"harden_minutes":30.0,"k":3,"pool_cost":0.5,"redirects":true,"release_on_harden":true})

best_fixed: P1 0.012, E1 17.86, depth 7.13, cost/bundle 40.3 (= B), cost/engaged 0.751; null: P1 0.002, E1 1.69

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.269 | 0.403 | 0.535 | 0.42x thr 0.9 + 0.58x thr 0.3 | 20.83 | 8.01 | 0.644 | 0.00 | 0.612 (46.1) |
| independent | tactic | 0.287 | 0.390 | 0.390 | 1.00x thr 0.5 | 20.56 | 7.92 | 0.444 | 0.00 | 0.390 (27.4) |
| independent | bag | 0.285 | 0.423 | 0.551 | 0.13x thr 0.15 + 0.87x thr 0.1 | 21.88 | 8.15 | 0.613 | 0.00 | 0.610 (46.5) |
| independent | seq | 0.276 | 0.413 | 0.544 | 0.10x thr 0.1 + 0.90x thr 0.07 | 21.72 | 8.20 | 0.618 | 0.00 | 0.600 (46.0) |
| independent | oracle | 0.329 | 0.492 | 0.497 | 1.00x thr 0.5 | 22.49 | 8.38 | 0.452 | 0.00 | 0.497 (30.5) |
| independent | oracle_ever | 0.292 | 0.437 | 0.582 | 0.04x thr null + 0.96x thr 0.5 | 20.58 | 7.84 | 0.652 | 0.00 | 0.605 (41.9) |
| centralized | random | 0.269 | 0.403 | 0.535 | 0.42x thr 0.9 + 0.58x thr 0.3 | 20.83 | 8.01 | 0.644 | 0.00 | 0.612 (46.1) |
| centralized | tactic | 0.287 | 0.390 | 0.390 | 1.00x thr 0.5 | 20.56 | 7.92 | 0.444 | 0.00 | 0.390 (27.4) |
| centralized | bag | 0.285 | 0.423 | 0.551 | 0.13x thr 0.15 + 0.87x thr 0.1 | 21.88 | 8.15 | 0.613 | 0.00 | 0.610 (46.5) |
| centralized | seq | 0.276 | 0.413 | 0.544 | 0.10x thr 0.1 + 0.90x thr 0.07 | 21.72 | 8.20 | 0.618 | 0.00 | 0.600 (46.0) |
| centralized | oracle | 0.329 | 0.492 | 0.497 | 1.00x thr 0.5 | 22.49 | 8.38 | 0.452 | 0.00 | 0.497 (30.5) |
| centralized | oracle_ever | 0.292 | 0.437 | 0.582 | 0.04x thr null + 0.96x thr 0.5 | 20.58 | 7.84 | 0.652 | 0.00 | 0.605 (41.9) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.600 at cost 86.7, independent seq 0.586 at cost 86.3, centralized random 0.600 at cost 86.7, centralized seq 0.586 at cost 86.3

Differences (95% interval):

- @0.75B independent: tactic − random -0.013 [-0.072, +0.041]
- @0.75B independent: bag − random +0.020 [-0.044, +0.080]
- @0.75B independent: seq − random +0.011 [-0.040, +0.066]
- @0.75B independent: oracle − random +0.089 [+0.029, +0.150]
- @0.75B independent: oracle_ever − random +0.034 [-0.011, +0.086]
- @0.75B centralized: tactic − random -0.013 [-0.072, +0.041]
- @0.75B centralized: bag − random +0.020 [-0.044, +0.080]
- @0.75B centralized: seq − random +0.011 [-0.040, +0.066]
- @0.75B centralized: oracle − random +0.089 [+0.029, +0.150]
- @0.75B centralized: oracle_ever − random +0.034 [-0.011, +0.086]
- @0.75B centralized − independent (random) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @0.75B independent: seq − bag -0.009 [-0.056, +0.042]
- @1.0B independent: tactic − random -0.145 [-0.200, -0.094]
- @1.0B independent: bag − random +0.016 [-0.012, +0.043]
- @1.0B independent: seq − random +0.009 [-0.026, +0.044]
- @1.0B independent: oracle − random -0.038 [-0.089, +0.011]
- @1.0B independent: oracle_ever − random +0.047 [+0.024, +0.072]
- @1.0B centralized: tactic − random -0.145 [-0.200, -0.094]
- @1.0B centralized: bag − random +0.016 [-0.012, +0.043]
- @1.0B centralized: seq − random +0.009 [-0.026, +0.044]
- @1.0B centralized: oracle − random -0.038 [-0.089, +0.011]
- @1.0B centralized: oracle_ever − random +0.047 [+0.024, +0.072]
- @1.0B centralized − independent (random) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @1.0B independent: seq − bag -0.007 [-0.034, +0.020]
- @B independent random (no information) − best_fixed +0.523 [+0.469, +0.577]

## Anticipation predictors (validation attackers; label = a machine the session has not used appears within its next 5 commands)

| model | fold | AUC | AP | base rate | BCE | epochs |
|---|---|---|---|---|---|---|
| bag | CL1 | 0.802 | 0.341 | 0.061 | 0.189 | 29 |
| bag | CL2 | 0.745 | 0.237 | 0.049 | 0.174 | 60 |
| bag | CL3 | 0.771 | 0.274 | 0.066 | 0.209 | 60 |
| bag | CL4 | 0.761 | 0.227 | 0.060 | 0.199 | 60 |
| bag | CL5 | 0.739 | 0.281 | 0.064 | 0.211 | 19 |
| seq | CL1 | 0.800 | 0.261 | 0.061 | 0.194 | 13 |
| seq | CL2 | 0.753 | 0.245 | 0.049 | 0.176 | 14 |
| seq | CL3 | 0.769 | 0.249 | 0.066 | 0.215 | 12 |
| seq | CL4 | 0.749 | 0.185 | 0.060 | 0.206 | 10 |
| seq | CL5 | 0.820 | 0.373 | 0.064 | 0.197 | 12 |
