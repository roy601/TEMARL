# Mission v1.2.1 corrected rule frontier (validation attackers)

B = best_fixed cost per bundle in the same setting. P1 at a budget = upper concave hull of (cost per bundle, P1) over the family's thresholds plus the null policy (mixing thresholds across bundles is a policy; budget met in expectation). Thresholds and budgets read on these same attackers: optimistic. oracle / oracle_ever = REFERENCES (use the future). random = control signal. Main table: idle response 0 (a zone with no observed session answers null). Intervals resample eligible recorded attacker clusters with mixture weights fixed. Repeated encounters are grouped within attacker. Peer-interaction dependence and threshold-selection noise are not modelled. Use TEST_FIXED.md for validation-chosen mixtures applied to the previously opened test set.


## Summary (independent structure; P1 from the hull)

| setting | B | best_fixed P1 | random @B | seq @B | bag @B | oracle @B | oracle_ever @B | random @0.75B | seq @0.75B | bag @0.75B | oracle @0.75B | max abs(centralized − independent) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| primary | 41.2 | 0.010 | 0.429 | 0.426 | 0.429 | 0.356 | 0.429 | 0.372 | 0.370 | 0.372 | 0.356 | 0.005 |
| K2 | 41.2 | 0.010 | 0.501 | 0.499 | 0.501 | 0.474 | 0.523 | 0.377 | 0.375 | 0.377 | 0.386 | 0.002 |
| K3 | 41.2 | 0.010 | 0.510 | 0.507 | 0.509 | 0.515 | 0.537 | 0.383 | 0.381 | 0.382 | 0.403 | 0.000 |
| harden10 | 41.2 | 0.010 | 0.479 | 0.475 | 0.477 | 0.402 | 0.477 | 0.407 | 0.407 | 0.407 | 0.402 | 0.003 |
| harden60 | 41.2 | 0.010 | 0.347 | 0.344 | 0.347 | 0.285 | 0.347 | 0.307 | 0.306 | 0.307 | 0.285 | 0.003 |
| beta0.4 | 41.0 | 0.002 | 0.284 | 0.279 | 0.282 | 0.207 | 0.285 | 0.284 | 0.279 | 0.282 | 0.207 | 0.003 |
| release | 41.2 | 0.010 | 0.474 | 0.463 | 0.475 | 0.376 | 0.477 | 0.421 | 0.423 | 0.427 | 0.376 | 0.012 |
| K3_release | 41.2 | 0.010 | 0.561 | 0.566 | 0.574 | 0.513 | 0.593 | 0.435 | 0.448 | 0.452 | 0.507 | 0.000 |


## primary  ({"beta":0.2,"harden_minutes":30.0,"k":1,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.010, E1 18.95, depth 7.39, cost/bundle 41.2 (= B), cost/engaged 0.726; null: P1 0.002, E1 1.70

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.249 | 0.372 | 0.429 | 1.00x thr 0.0 | 20.86 | 8.02 | 0.570 | 0.46 | 0.429 (35.7) |
| independent | tactic | 0.217 | 0.280 | 0.280 | 1.00x thr 0.5 | 20.58 | 7.90 | 0.432 | 0.28 | 0.280 (26.6) |
| independent | bag | 0.249 | 0.372 | 0.429 | 1.00x thr 0.02 | 20.86 | 8.02 | 0.570 | 0.46 | 0.429 (35.7) |
| independent | seq | 0.247 | 0.370 | 0.426 | 1.00x thr 0.02 | 20.85 | 8.02 | 0.569 | 0.47 | 0.426 (35.6) |
| independent | oracle | 0.243 | 0.356 | 0.356 | 1.00x thr 0.5 | 22.14 | 8.15 | 0.456 | 0.32 | 0.356 (30.3) |
| independent | oracle_ever | 0.255 | 0.382 | 0.429 | 1.00x thr 0.5 | 20.82 | 7.98 | 0.557 | 0.44 | 0.429 (34.8) |
| centralized | random | 0.249 | 0.373 | 0.431 | 1.00x thr 0.0 | 20.91 | 8.04 | 0.570 | 0.46 | 0.431 (35.8) |
| centralized | tactic | 0.217 | 0.279 | 0.279 | 1.00x thr 0.5 | 20.54 | 7.89 | 0.430 | 0.27 | 0.279 (26.5) |
| centralized | bag | 0.247 | 0.370 | 0.424 | 1.00x thr 0.02 | 20.81 | 8.00 | 0.568 | 0.45 | 0.424 (35.5) |
| centralized | seq | 0.247 | 0.370 | 0.424 | 1.00x thr 0.02 | 20.82 | 8.01 | 0.568 | 0.46 | 0.424 (35.5) |
| centralized | oracle | 0.243 | 0.356 | 0.356 | 1.00x thr 0.5 | 22.14 | 8.15 | 0.456 | 0.32 | 0.356 (30.3) |
| centralized | oracle_ever | 0.255 | 0.381 | 0.427 | 1.00x thr 0.5 | 20.76 | 7.97 | 0.557 | 0.43 | 0.427 (34.7) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.429 at cost 73.7, independent seq 0.426 at cost 73.5, centralized random 0.431 at cost 74.0, centralized seq 0.424 at cost 73.4

Differences (95% interval):

- @0.75B independent: tactic − random -0.092 [-0.147, -0.038]
- @0.75B independent: bag − random -0.000 [-0.000, -0.000]
- @0.75B independent: seq − random -0.002 [-0.006, +0.001]
- @0.75B independent: oracle − random -0.016 [-0.053, +0.018]
- @0.75B independent: oracle_ever − random +0.010 [+0.009, +0.011]
- @0.75B centralized: tactic − random -0.094 [-0.149, -0.041]
- @0.75B centralized: bag − random -0.003 [-0.016, +0.009]
- @0.75B centralized: seq − random -0.003 [-0.017, +0.010]
- @0.75B centralized: oracle − random -0.017 [-0.054, +0.017]
- @0.75B centralized: oracle_ever − random +0.009 [-0.004, +0.019]
- @0.75B centralized − independent (random) +0.001 [-0.007, +0.010]
- @0.75B centralized − independent (tactic) -0.002 [-0.005, +0.000]
- @0.75B centralized − independent (bag) -0.002 [-0.009, +0.004]
- @0.75B centralized − independent (seq) -0.000 [-0.008, +0.008]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) -0.000 [-0.004, +0.001]
- @0.75B independent: seq − bag -0.002 [-0.006, +0.001]
- @1.0B independent: tactic − random -0.149 [-0.207, -0.092]
- @1.0B independent: bag − random +0.000 [+0.000, +0.000]
- @1.0B independent: seq − random -0.003 [-0.009, +0.000]
- @1.0B independent: oracle − random -0.074 [-0.113, -0.036]
- @1.0B independent: oracle_ever − random +0.000 [+0.000, +0.000]
- @1.0B centralized: tactic − random -0.152 [-0.210, -0.094]
- @1.0B centralized: bag − random -0.007 [-0.022, +0.007]
- @1.0B centralized: seq − random -0.007 [-0.019, +0.005]
- @1.0B centralized: oracle − random -0.075 [-0.116, -0.038]
- @1.0B centralized: oracle_ever − random -0.003 [-0.017, +0.007]
- @1.0B centralized − independent (random) +0.002 [-0.007, +0.012]
- @1.0B centralized − independent (tactic) -0.002 [-0.005, +0.000]
- @1.0B centralized − independent (bag) -0.005 [-0.014, +0.002]
- @1.0B centralized − independent (seq) -0.002 [-0.009, +0.003]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) -0.002 [-0.005, +0.000]
- @1.0B independent: seq − bag -0.003 [-0.009, +0.000]
- @B independent random (no information) − best_fixed +0.419 [+0.364, +0.475]

## K2  ({"beta":0.2,"harden_minutes":30.0,"k":2,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.010, E1 18.95, depth 7.39, cost/bundle 41.2 (= B), cost/engaged 0.726; null: P1 0.002, E1 1.70

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.252 | 0.377 | 0.501 | 0.14x thr null + 0.86x thr 0.0 | 20.50 | 7.74 | 0.671 | 0.10 | 0.579 (47.7) |
| independent | tactic | 0.244 | 0.365 | 0.381 | 1.00x thr 0.5 | 22.14 | 8.34 | 0.486 | 0.06 | 0.381 (32.3) |
| independent | bag | 0.252 | 0.377 | 0.501 | 0.14x thr null + 0.86x thr 0.02 | 20.50 | 7.74 | 0.671 | 0.10 | 0.579 (47.7) |
| independent | seq | 0.250 | 0.375 | 0.499 | 0.14x thr null + 0.86x thr 0.02 | 20.72 | 7.79 | 0.664 | 0.10 | 0.579 (47.9) |
| independent | oracle | 0.258 | 0.386 | 0.474 | 1.00x thr 0.5 | 24.62 | 8.79 | 0.514 | 0.06 | 0.474 (38.0) |
| independent | oracle_ever | 0.262 | 0.393 | 0.523 | 0.10x thr null + 0.90x thr 0.5 | 21.39 | 7.98 | 0.643 | 0.09 | 0.579 (45.7) |
| centralized | random | 0.251 | 0.376 | 0.501 | 0.13x thr null + 0.87x thr 0.0 | 20.52 | 7.75 | 0.670 | 0.10 | 0.578 (47.6) |
| centralized | tactic | 0.244 | 0.365 | 0.379 | 1.00x thr 0.5 | 22.12 | 8.33 | 0.485 | 0.06 | 0.379 (32.2) |
| centralized | bag | 0.252 | 0.377 | 0.502 | 0.13x thr null + 0.87x thr 0.02 | 20.51 | 7.74 | 0.670 | 0.10 | 0.579 (47.7) |
| centralized | seq | 0.250 | 0.375 | 0.499 | 0.14x thr null + 0.86x thr 0.02 | 20.73 | 7.79 | 0.663 | 0.10 | 0.579 (47.9) |
| centralized | oracle | 0.258 | 0.386 | 0.474 | 1.00x thr 0.5 | 24.62 | 8.79 | 0.514 | 0.06 | 0.474 (38.0) |
| centralized | oracle_ever | 0.262 | 0.393 | 0.523 | 0.10x thr null + 0.90x thr 0.5 | 21.39 | 7.97 | 0.643 | 0.09 | 0.579 (45.7) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.585 at cost 89.3, independent seq 0.585 at cost 89.6, centralized random 0.583 at cost 89.3, centralized seq 0.585 at cost 89.6

Differences (95% interval):

- @0.75B independent: tactic − random -0.011 [-0.065, +0.043]
- @0.75B independent: bag − random -0.000 [-0.000, -0.000]
- @0.75B independent: seq − random -0.002 [-0.009, +0.004]
- @0.75B independent: oracle − random +0.010 [-0.027, +0.044]
- @0.75B independent: oracle_ever − random +0.016 [+0.014, +0.018]
- @0.75B centralized: tactic − random -0.011 [-0.065, +0.043]
- @0.75B centralized: bag − random +0.001 [-0.000, +0.003]
- @0.75B centralized: seq − random -0.001 [-0.008, +0.005]
- @0.75B centralized: oracle − random +0.010 [-0.027, +0.044]
- @0.75B centralized: oracle_ever − random +0.017 [+0.014, +0.020]
- @0.75B centralized − independent (random) -0.001 [-0.003, +0.001]
- @0.75B centralized − independent (tactic) -0.001 [-0.004, +0.001]
- @0.75B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @0.75B independent: seq − bag -0.002 [-0.009, +0.004]
- @1.0B independent: tactic − random -0.120 [-0.180, -0.062]
- @1.0B independent: bag − random -0.000 [-0.000, -0.000]
- @1.0B independent: seq − random -0.002 [-0.011, +0.005]
- @1.0B independent: oracle − random -0.028 [-0.075, +0.014]
- @1.0B independent: oracle_ever − random +0.021 [+0.019, +0.023]
- @1.0B centralized: tactic − random -0.121 [-0.182, -0.064]
- @1.0B centralized: bag − random +0.001 [-0.001, +0.004]
- @1.0B centralized: seq − random -0.002 [-0.010, +0.007]
- @1.0B centralized: oracle − random -0.027 [-0.075, +0.015]
- @1.0B centralized: oracle_ever − random +0.022 [+0.019, +0.027]
- @1.0B centralized − independent (random) -0.001 [-0.004, +0.001]
- @1.0B centralized − independent (tactic) -0.002 [-0.005, +0.000]
- @1.0B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @1.0B independent: seq − bag -0.002 [-0.011, +0.005]
- @B independent random (no information) − best_fixed +0.491 [+0.438, +0.542]

## K3  ({"beta":0.2,"harden_minutes":30.0,"k":3,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.010, E1 18.95, depth 7.39, cost/bundle 41.2 (= B), cost/engaged 0.726; null: P1 0.002, E1 1.70

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.256 | 0.383 | 0.510 | 0.19x thr null + 0.81x thr 0.3 | 19.95 | 7.55 | 0.689 | 0.00 | 0.636 (51.5) |
| independent | tactic | 0.249 | 0.373 | 0.403 | 1.00x thr 0.5 | 22.66 | 8.46 | 0.493 | 0.00 | 0.403 (33.5) |
| independent | bag | 0.255 | 0.382 | 0.509 | 0.20x thr null + 0.80x thr 0.03 | 19.89 | 7.50 | 0.691 | 0.00 | 0.636 (51.5) |
| independent | seq | 0.254 | 0.381 | 0.507 | 0.20x thr null + 0.80x thr 0.02 | 20.11 | 7.55 | 0.684 | 0.00 | 0.636 (51.7) |
| independent | oracle | 0.269 | 0.403 | 0.515 | 1.00x thr 0.5 | 25.24 | 8.97 | 0.523 | 0.00 | 0.515 (39.6) |
| independent | oracle_ever | 0.269 | 0.403 | 0.537 | 0.16x thr null + 0.84x thr 0.5 | 20.97 | 7.80 | 0.655 | 0.00 | 0.636 (48.9) |
| centralized | random | 0.256 | 0.383 | 0.510 | 0.19x thr null + 0.81x thr 0.3 | 19.95 | 7.55 | 0.689 | 0.00 | 0.636 (51.5) |
| centralized | tactic | 0.249 | 0.373 | 0.403 | 1.00x thr 0.5 | 22.66 | 8.46 | 0.493 | 0.00 | 0.403 (33.5) |
| centralized | bag | 0.255 | 0.382 | 0.509 | 0.20x thr null + 0.80x thr 0.03 | 19.89 | 7.50 | 0.691 | 0.00 | 0.636 (51.5) |
| centralized | seq | 0.254 | 0.381 | 0.507 | 0.20x thr null + 0.80x thr 0.02 | 20.11 | 7.55 | 0.684 | 0.00 | 0.636 (51.7) |
| centralized | oracle | 0.269 | 0.403 | 0.515 | 1.00x thr 0.5 | 25.24 | 8.97 | 0.523 | 0.00 | 0.515 (39.6) |
| centralized | oracle_ever | 0.269 | 0.403 | 0.537 | 0.16x thr null + 0.84x thr 0.5 | 20.97 | 7.80 | 0.655 | 0.00 | 0.636 (48.9) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.643 at cost 94.3, independent seq 0.636 at cost 94.3, centralized random 0.643 at cost 94.3, centralized seq 0.636 at cost 94.3

Differences (95% interval):

- @0.75B independent: tactic − random -0.010 [-0.066, +0.042]
- @0.75B independent: bag − random -0.001 [-0.007, +0.007]
- @0.75B independent: seq − random -0.002 [-0.011, +0.007]
- @0.75B independent: oracle − random +0.019 [-0.015, +0.052]
- @0.75B independent: oracle_ever − random +0.020 [+0.013, +0.028]
- @0.75B centralized: tactic − random -0.010 [-0.066, +0.042]
- @0.75B centralized: bag − random -0.001 [-0.007, +0.007]
- @0.75B centralized: seq − random -0.002 [-0.011, +0.007]
- @0.75B centralized: oracle − random +0.019 [-0.015, +0.052]
- @0.75B centralized: oracle_ever − random +0.020 [+0.013, +0.028]
- @0.75B centralized − independent (random) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @0.75B independent: seq − bag -0.001 [-0.007, +0.003]
- @1.0B independent: tactic − random -0.107 [-0.168, -0.048]
- @1.0B independent: bag − random -0.001 [-0.010, +0.009]
- @1.0B independent: seq − random -0.003 [-0.014, +0.009]
- @1.0B independent: oracle − random +0.004 [-0.040, +0.046]
- @1.0B independent: oracle_ever − random +0.026 [+0.018, +0.037]
- @1.0B centralized: tactic − random -0.107 [-0.168, -0.048]
- @1.0B centralized: bag − random -0.001 [-0.010, +0.009]
- @1.0B centralized: seq − random -0.003 [-0.014, +0.009]
- @1.0B centralized: oracle − random +0.004 [-0.040, +0.046]
- @1.0B centralized: oracle_ever − random +0.026 [+0.018, +0.037]
- @1.0B centralized − independent (random) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @1.0B independent: seq − bag -0.002 [-0.009, +0.004]
- @B independent random (no information) − best_fixed +0.500 [+0.449, +0.552]

## harden10  ({"beta":0.2,"harden_minutes":10.0,"k":1,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.010, E1 18.95, depth 7.39, cost/bundle 41.2 (= B), cost/engaged 0.726; null: P1 0.002, E1 1.70

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.272 | 0.407 | 0.479 | 1.00x thr 0.3 | 20.97 | 8.05 | 0.582 | 0.43 | 0.479 (36.6) |
| independent | tactic | 0.260 | 0.347 | 0.347 | 1.00x thr 0.5 | 20.59 | 7.90 | 0.446 | 0.28 | 0.347 (27.6) |
| independent | bag | 0.272 | 0.407 | 0.477 | 1.00x thr 0.02 | 20.86 | 8.02 | 0.580 | 0.46 | 0.477 (36.3) |
| independent | seq | 0.272 | 0.407 | 0.475 | 1.00x thr 0.02 | 20.85 | 8.02 | 0.579 | 0.47 | 0.475 (36.2) |
| independent | oracle | 0.270 | 0.402 | 0.402 | 1.00x thr 0.5 | 22.14 | 8.15 | 0.463 | 0.32 | 0.402 (30.7) |
| independent | oracle_ever | 0.279 | 0.417 | 0.477 | 1.00x thr 0.5 | 20.82 | 7.98 | 0.567 | 0.44 | 0.477 (35.4) |
| centralized | random | 0.272 | 0.407 | 0.480 | 1.00x thr 0.3 | 21.04 | 8.07 | 0.581 | 0.43 | 0.480 (36.7) |
| centralized | tactic | 0.259 | 0.344 | 0.344 | 1.00x thr 0.5 | 20.55 | 7.89 | 0.444 | 0.27 | 0.344 (27.4) |
| centralized | bag | 0.271 | 0.406 | 0.474 | 1.00x thr 0.02 | 20.81 | 8.00 | 0.578 | 0.45 | 0.474 (36.1) |
| centralized | seq | 0.273 | 0.408 | 0.474 | 1.00x thr 0.02 | 20.82 | 8.01 | 0.578 | 0.46 | 0.474 (36.1) |
| centralized | oracle | 0.270 | 0.402 | 0.402 | 1.00x thr 0.5 | 22.14 | 8.15 | 0.463 | 0.32 | 0.402 (30.7) |
| centralized | oracle_ever | 0.279 | 0.418 | 0.477 | 1.00x thr 0.5 | 20.76 | 7.97 | 0.567 | 0.43 | 0.477 (35.3) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.480 at cost 76.6, independent seq 0.475 at cost 75.5, centralized random 0.480 at cost 76.0, centralized seq 0.474 at cost 75.4

Differences (95% interval):

- @0.75B independent: tactic − random -0.060 [-0.114, -0.006]
- @0.75B independent: bag − random +0.000 [+0.000, +0.000]
- @0.75B independent: seq − random +0.001 [-0.006, +0.007]
- @0.75B independent: oracle − random -0.005 [-0.043, +0.031]
- @0.75B independent: oracle_ever − random +0.011 [+0.009, +0.012]
- @0.75B centralized: tactic − random -0.064 [-0.117, -0.010]
- @0.75B centralized: bag − random -0.001 [-0.012, +0.009]
- @0.75B centralized: seq − random +0.001 [-0.011, +0.012]
- @0.75B centralized: oracle − random -0.005 [-0.043, +0.032]
- @0.75B centralized: oracle_ever − random +0.011 [+0.001, +0.019]
- @0.75B centralized − independent (random) +0.001 [-0.007, +0.009]
- @0.75B centralized − independent (tactic) -0.003 [-0.009, +0.000]
- @0.75B centralized − independent (bag) -0.001 [-0.007, +0.005]
- @0.75B centralized − independent (seq) +0.001 [-0.004, +0.005]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.001 [+0.001, +0.001]
- @0.75B independent: seq − bag +0.000 [-0.006, +0.007]
- @1.0B independent: tactic − random -0.132 [-0.191, -0.072]
- @1.0B independent: bag − random -0.002 [-0.021, +0.017]
- @1.0B independent: seq − random -0.003 [-0.022, +0.015]
- @1.0B independent: oracle − random -0.077 [-0.120, -0.034]
- @1.0B independent: oracle_ever − random -0.002 [-0.021, +0.017]
- @1.0B centralized: tactic − random -0.137 [-0.197, -0.079]
- @1.0B centralized: bag − random -0.007 [-0.027, +0.012]
- @1.0B centralized: seq − random -0.007 [-0.026, +0.012]
- @1.0B centralized: oracle − random -0.079 [-0.121, -0.036]
- @1.0B centralized: oracle_ever − random -0.003 [-0.021, +0.014]
- @1.0B centralized − independent (random) +0.002 [-0.007, +0.012]
- @1.0B centralized − independent (tactic) -0.003 [-0.009, +0.000]
- @1.0B centralized − independent (bag) -0.003 [-0.010, +0.003]
- @1.0B centralized − independent (seq) -0.002 [-0.009, +0.003]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @1.0B independent: seq − bag -0.002 [-0.005, +0.000]
- @B independent random (no information) − best_fixed +0.468 [+0.405, +0.532]

## harden60  ({"beta":0.2,"harden_minutes":60.0,"k":1,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.010, E1 18.95, depth 7.39, cost/bundle 41.2 (= B), cost/engaged 0.726; null: P1 0.002, E1 1.70

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.205 | 0.307 | 0.347 | 1.00x thr 0.0 | 20.86 | 8.02 | 0.559 | 0.46 | 0.347 (35.0) |
| independent | tactic | 0.175 | 0.221 | 0.221 | 1.00x thr 0.5 | 20.58 | 7.90 | 0.423 | 0.28 | 0.221 (26.1) |
| independent | bag | 0.205 | 0.307 | 0.347 | 1.00x thr 0.02 | 20.86 | 8.02 | 0.559 | 0.46 | 0.347 (35.0) |
| independent | seq | 0.205 | 0.306 | 0.344 | 1.00x thr 0.02 | 20.85 | 8.02 | 0.558 | 0.47 | 0.344 (34.9) |
| independent | oracle | 0.200 | 0.285 | 0.285 | 1.00x thr 0.5 | 22.14 | 8.15 | 0.445 | 0.32 | 0.285 (29.6) |
| independent | oracle_ever | 0.211 | 0.315 | 0.347 | 1.00x thr 0.5 | 20.82 | 7.98 | 0.546 | 0.44 | 0.347 (34.1) |
| centralized | random | 0.206 | 0.308 | 0.349 | 1.00x thr 0.0 | 20.90 | 8.04 | 0.559 | 0.46 | 0.349 (35.1) |
| centralized | tactic | 0.174 | 0.219 | 0.219 | 1.00x thr 0.5 | 20.54 | 7.89 | 0.421 | 0.27 | 0.219 (25.9) |
| centralized | bag | 0.207 | 0.310 | 0.349 | 1.00x thr 0.02 | 20.81 | 8.00 | 0.558 | 0.45 | 0.349 (34.9) |
| centralized | seq | 0.205 | 0.307 | 0.344 | 1.00x thr 0.02 | 20.82 | 8.01 | 0.558 | 0.46 | 0.344 (34.8) |
| centralized | oracle | 0.200 | 0.285 | 0.285 | 1.00x thr 0.5 | 22.13 | 8.15 | 0.445 | 0.32 | 0.285 (29.6) |
| centralized | oracle_ever | 0.211 | 0.316 | 0.347 | 1.00x thr 0.5 | 20.76 | 7.97 | 0.546 | 0.43 | 0.347 (34.0) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.349 at cost 71.8, independent seq 0.345 at cost 71.6, centralized random 0.350 at cost 72.1, centralized seq 0.345 at cost 71.6

Differences (95% interval):

- @0.75B independent: tactic − random -0.086 [-0.131, -0.043]
- @0.75B independent: bag − random +0.000 [+0.000, +0.000]
- @0.75B independent: seq − random -0.001 [-0.008, +0.005]
- @0.75B independent: oracle − random -0.021 [-0.056, +0.011]
- @0.75B independent: oracle_ever − random +0.008 [+0.004, +0.013]
- @0.75B centralized: tactic − random -0.089 [-0.134, -0.045]
- @0.75B centralized: bag − random +0.002 [-0.006, +0.010]
- @0.75B centralized: seq − random -0.001 [-0.012, +0.008]
- @0.75B centralized: oracle − random -0.022 [-0.055, +0.010]
- @0.75B centralized: oracle_ever − random +0.008 [+0.000, +0.016]
- @0.75B centralized − independent (random) +0.001 [-0.007, +0.008]
- @0.75B centralized − independent (tactic) -0.002 [-0.005, +0.000]
- @0.75B centralized − independent (bag) +0.003 [-0.002, +0.008]
- @0.75B centralized − independent (seq) +0.000 [-0.004, +0.005]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.001 [+0.001, +0.001]
- @0.75B independent: seq − bag -0.001 [-0.008, +0.005]
- @1.0B independent: tactic − random -0.126 [-0.174, -0.082]
- @1.0B independent: bag − random +0.000 [+0.000, +0.000]
- @1.0B independent: seq − random -0.003 [-0.009, +0.000]
- @1.0B independent: oracle − random -0.062 [-0.097, -0.027]
- @1.0B independent: oracle_ever − random +0.000 [-0.005, +0.005]
- @1.0B centralized: tactic − random -0.130 [-0.178, -0.084]
- @1.0B centralized: bag − random +0.000 [-0.009, +0.009]
- @1.0B centralized: seq − random -0.005 [-0.015, +0.005]
- @1.0B centralized: oracle − random -0.063 [-0.099, -0.029]
- @1.0B centralized: oracle_ever − random -0.002 [-0.010, +0.007]
- @1.0B centralized − independent (random) +0.002 [-0.007, +0.010]
- @1.0B centralized − independent (tactic) -0.002 [-0.005, +0.000]
- @1.0B centralized − independent (bag) +0.002 [-0.003, +0.009]
- @1.0B centralized − independent (seq) +0.000 [-0.007, +0.007]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @1.0B independent: seq − bag -0.003 [-0.009, +0.000]
- @B independent random (no information) − best_fixed +0.337 [+0.287, +0.388]

## beta0.4  ({"beta":0.4,"harden_minutes":30.0,"k":1,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.002, E1 12.95, depth 6.05, cost/bundle 41.0 (= B), cost/engaged 1.055; null: P1 0.002, E1 1.25

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.225 | 0.284 | 0.284 | 1.00x thr 0.3 | 12.13 | 5.81 | 0.713 | 0.35 | 0.284 (25.9) |
| independent | tactic | 0.159 | 0.159 | 0.159 | 1.00x thr 0.5 | 12.69 | 6.13 | 0.504 | 0.16 | 0.159 (19.2) |
| independent | bag | 0.224 | 0.282 | 0.282 | 1.00x thr 0.02 | 12.11 | 5.81 | 0.714 | 0.38 | 0.282 (25.9) |
| independent | seq | 0.220 | 0.279 | 0.279 | 1.00x thr 0.02 | 12.20 | 5.83 | 0.710 | 0.38 | 0.279 (26.0) |
| independent | oracle | 0.197 | 0.207 | 0.207 | 1.00x thr 0.5 | 13.30 | 6.22 | 0.539 | 0.23 | 0.207 (21.5) |
| independent | oracle_ever | 0.231 | 0.285 | 0.285 | 1.00x thr 0.5 | 12.23 | 5.83 | 0.693 | 0.35 | 0.285 (25.4) |
| centralized | random | 0.225 | 0.287 | 0.287 | 1.00x thr 0.3 | 12.35 | 5.86 | 0.706 | 0.35 | 0.287 (26.2) |
| centralized | tactic | 0.156 | 0.156 | 0.156 | 1.00x thr 0.5 | 12.64 | 6.11 | 0.503 | 0.16 | 0.156 (19.1) |
| centralized | bag | 0.223 | 0.282 | 0.282 | 1.00x thr 0.02 | 12.14 | 5.81 | 0.713 | 0.37 | 0.282 (26.0) |
| centralized | seq | 0.222 | 0.282 | 0.282 | 1.00x thr 0.02 | 12.22 | 5.83 | 0.711 | 0.38 | 0.282 (26.1) |
| centralized | oracle | 0.197 | 0.207 | 0.207 | 1.00x thr 0.5 | 13.30 | 6.22 | 0.539 | 0.23 | 0.207 (21.5) |
| centralized | oracle_ever | 0.229 | 0.282 | 0.282 | 1.00x thr 0.5 | 12.22 | 5.82 | 0.691 | 0.35 | 0.282 (25.3) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.282 at cost 60.9, independent seq 0.277 at cost 60.6, centralized random 0.285 at cost 61.0, centralized seq 0.282 at cost 60.7

Differences (95% interval):

- @0.75B independent: tactic − random -0.125 [-0.171, -0.077]
- @0.75B independent: bag − random -0.002 [-0.014, +0.009]
- @0.75B independent: seq − random -0.005 [-0.017, +0.007]
- @0.75B independent: oracle − random -0.077 [-0.120, -0.038]
- @0.75B independent: oracle_ever − random +0.002 [-0.007, +0.010]
- @0.75B centralized: tactic − random -0.132 [-0.178, -0.085]
- @0.75B centralized: bag − random -0.005 [-0.021, +0.009]
- @0.75B centralized: seq − random -0.005 [-0.019, +0.009]
- @0.75B centralized: oracle − random -0.080 [-0.121, -0.039]
- @0.75B centralized: oracle_ever − random -0.005 [-0.017, +0.007]
- @0.75B centralized − independent (random) +0.003 [-0.005, +0.014]
- @0.75B centralized − independent (tactic) -0.003 [-0.010, +0.000]
- @0.75B centralized − independent (bag) +0.000 [-0.005, +0.005]
- @0.75B centralized − independent (seq) +0.003 [+0.000, +0.010]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) -0.003 [-0.009, +0.000]
- @0.75B independent: seq − bag -0.003 [-0.009, +0.000]
- @1.0B independent: tactic − random -0.125 [-0.171, -0.077]
- @1.0B independent: bag − random -0.002 [-0.014, +0.009]
- @1.0B independent: seq − random -0.005 [-0.017, +0.007]
- @1.0B independent: oracle − random -0.077 [-0.120, -0.038]
- @1.0B independent: oracle_ever − random +0.002 [-0.007, +0.010]
- @1.0B centralized: tactic − random -0.132 [-0.178, -0.085]
- @1.0B centralized: bag − random -0.005 [-0.021, +0.009]
- @1.0B centralized: seq − random -0.005 [-0.019, +0.009]
- @1.0B centralized: oracle − random -0.080 [-0.121, -0.039]
- @1.0B centralized: oracle_ever − random -0.005 [-0.017, +0.007]
- @1.0B centralized − independent (random) +0.003 [-0.005, +0.014]
- @1.0B centralized − independent (tactic) -0.003 [-0.010, +0.000]
- @1.0B centralized − independent (bag) +0.000 [-0.005, +0.005]
- @1.0B centralized − independent (seq) +0.003 [+0.000, +0.010]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) -0.003 [-0.009, +0.000]
- @1.0B independent: seq − bag -0.003 [-0.009, +0.000]
- @B independent random (no information) − best_fixed +0.282 [+0.232, +0.333]

## release  ({"beta":0.2,"harden_minutes":30.0,"k":1,"pool_cost":0.5,"redirects":true,"release_on_harden":true})

best_fixed: P1 0.010, E1 18.95, depth 7.39, cost/bundle 41.2 (= B), cost/engaged 0.726; null: P1 0.002, E1 1.70

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.281 | 0.421 | 0.474 | 1.00x thr 0.0 | 20.36 | 7.89 | 0.570 | 0.66 | 0.474 (34.8) |
| independent | tactic | 0.252 | 0.289 | 0.289 | 1.00x thr 0.5 | 19.98 | 7.73 | 0.396 | 0.32 | 0.289 (23.7) |
| independent | bag | 0.285 | 0.427 | 0.475 | 1.00x thr 0.02 | 20.50 | 7.91 | 0.569 | 0.65 | 0.475 (35.0) |
| independent | seq | 0.284 | 0.423 | 0.463 | 1.00x thr 0.02 | 20.37 | 7.88 | 0.560 | 0.64 | 0.463 (34.2) |
| independent | oracle | 0.303 | 0.376 | 0.376 | 1.00x thr 0.5 | 21.25 | 7.98 | 0.402 | 0.34 | 0.376 (25.6) |
| independent | oracle_ever | 0.295 | 0.442 | 0.477 | 1.00x thr 0.5 | 20.54 | 7.89 | 0.542 | 0.60 | 0.477 (33.4) |
| centralized | random | 0.277 | 0.415 | 0.467 | 1.00x thr 0.0 | 20.43 | 7.91 | 0.568 | 0.61 | 0.467 (34.8) |
| centralized | tactic | 0.251 | 0.287 | 0.287 | 1.00x thr 0.5 | 19.93 | 7.73 | 0.395 | 0.31 | 0.287 (23.6) |
| centralized | bag | 0.285 | 0.426 | 0.463 | 1.00x thr 0.02 | 20.39 | 7.88 | 0.567 | 0.60 | 0.463 (34.7) |
| centralized | seq | 0.284 | 0.423 | 0.462 | 1.00x thr 0.02 | 20.28 | 7.86 | 0.561 | 0.60 | 0.462 (34.1) |
| centralized | oracle | 0.302 | 0.374 | 0.374 | 1.00x thr 0.5 | 21.22 | 7.98 | 0.402 | 0.34 | 0.374 (25.6) |
| centralized | oracle_ever | 0.293 | 0.439 | 0.472 | 1.00x thr 0.5 | 20.44 | 7.87 | 0.542 | 0.58 | 0.472 (33.2) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.475 at cost 73.4, independent seq 0.463 at cost 72.4, centralized random 0.463 at cost 73.3, centralized seq 0.465 at cost 73.0

Differences (95% interval):

- @0.75B independent: tactic − random -0.132 [-0.184, -0.082]
- @0.75B independent: bag − random +0.006 [-0.011, +0.019]
- @0.75B independent: seq − random +0.002 [-0.026, +0.028]
- @0.75B independent: oracle − random -0.045 [-0.084, -0.008]
- @0.75B independent: oracle_ever − random +0.021 [+0.016, +0.028]
- @0.75B centralized: tactic − random -0.128 [-0.180, -0.078]
- @0.75B centralized: bag − random +0.011 [-0.005, +0.026]
- @0.75B centralized: seq − random +0.008 [-0.015, +0.031]
- @0.75B centralized: oracle − random -0.041 [-0.081, -0.002]
- @0.75B centralized: oracle_ever − random +0.024 [+0.012, +0.038]
- @0.75B centralized − independent (random) -0.006 [-0.016, +0.003]
- @0.75B centralized − independent (tactic) -0.002 [-0.005, +0.000]
- @0.75B centralized − independent (bag) -0.001 [-0.007, +0.004]
- @0.75B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle) -0.002 [-0.005, +0.000]
- @0.75B centralized − independent (oracle_ever) -0.002 [-0.009, +0.004]
- @0.75B independent: seq − bag -0.004 [-0.027, +0.020]
- @1.0B independent: tactic − random -0.185 [-0.239, -0.132]
- @1.0B independent: bag − random +0.002 [+0.000, +0.005]
- @1.0B independent: seq − random -0.010 [-0.029, +0.005]
- @1.0B independent: oracle − random -0.097 [-0.140, -0.058]
- @1.0B independent: oracle_ever − random +0.003 [+0.000, +0.010]
- @1.0B centralized: tactic − random -0.179 [-0.236, -0.126]
- @1.0B centralized: bag − random -0.003 [-0.017, +0.010]
- @1.0B centralized: seq − random -0.005 [-0.019, +0.007]
- @1.0B centralized: oracle − random -0.092 [-0.137, -0.051]
- @1.0B centralized: oracle_ever − random +0.005 [-0.009, +0.019]
- @1.0B centralized − independent (random) -0.007 [-0.019, +0.003]
- @1.0B centralized − independent (tactic) -0.002 [-0.005, +0.000]
- @1.0B centralized − independent (bag) -0.012 [-0.027, -0.000]
- @1.0B centralized − independent (seq) -0.002 [-0.010, +0.007]
- @1.0B centralized − independent (oracle) -0.002 [-0.005, +0.000]
- @1.0B centralized − independent (oracle_ever) -0.005 [-0.012, +0.002]
- @1.0B independent: seq − bag -0.012 [-0.032, +0.003]
- @B independent random (no information) − best_fixed +0.463 [+0.405, +0.521]

## K3_release  ({"beta":0.2,"harden_minutes":30.0,"k":3,"pool_cost":0.5,"redirects":true,"release_on_harden":true})

best_fixed: P1 0.010, E1 18.95, depth 7.39, cost/bundle 41.2 (= B), cost/engaged 0.726; null: P1 0.002, E1 1.70

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.291 | 0.435 | 0.561 | 0.43x thr 0.9 + 0.57x thr 0.3 | 21.89 | 8.32 | 0.628 | 0.00 | 0.636 (48.6) |
| independent | tactic | 0.286 | 0.402 | 0.402 | 1.00x thr 0.5 | 21.98 | 8.24 | 0.439 | 0.00 | 0.402 (29.0) |
| independent | bag | 0.304 | 0.452 | 0.574 | 0.11x thr 0.15 + 0.89x thr 0.1 | 22.88 | 8.51 | 0.601 | 0.00 | 0.636 (48.2) |
| independent | seq | 0.299 | 0.448 | 0.566 | 0.52x thr 0.1 + 0.48x thr 0.02 | 22.11 | 8.39 | 0.622 | 0.00 | 0.636 (48.3) |
| independent | oracle | 0.338 | 0.507 | 0.513 | 1.00x thr 0.5 | 23.08 | 8.57 | 0.452 | 0.00 | 0.513 (31.3) |
| independent | oracle_ever | 0.297 | 0.445 | 0.593 | 0.07x thr null + 0.93x thr 0.5 | 21.46 | 8.09 | 0.640 | 0.00 | 0.636 (44.3) |
| centralized | random | 0.291 | 0.435 | 0.561 | 0.43x thr 0.9 + 0.57x thr 0.3 | 21.89 | 8.32 | 0.628 | 0.00 | 0.636 (48.6) |
| centralized | tactic | 0.286 | 0.402 | 0.402 | 1.00x thr 0.5 | 21.98 | 8.24 | 0.439 | 0.00 | 0.402 (29.0) |
| centralized | bag | 0.304 | 0.452 | 0.574 | 0.11x thr 0.15 + 0.89x thr 0.1 | 22.88 | 8.51 | 0.601 | 0.00 | 0.636 (48.2) |
| centralized | seq | 0.299 | 0.448 | 0.566 | 0.52x thr 0.1 + 0.48x thr 0.02 | 22.11 | 8.39 | 0.622 | 0.00 | 0.636 (48.3) |
| centralized | oracle | 0.338 | 0.507 | 0.513 | 1.00x thr 0.5 | 23.08 | 8.57 | 0.452 | 0.00 | 0.513 (31.3) |
| centralized | oracle_ever | 0.297 | 0.445 | 0.593 | 0.07x thr null + 0.93x thr 0.5 | 21.46 | 8.09 | 0.640 | 0.00 | 0.636 (44.3) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.643 at cost 90.9, independent seq 0.636 at cost 90.4, centralized random 0.643 at cost 90.9, centralized seq 0.636 at cost 90.4

Differences (95% interval):

- @0.75B independent: tactic − random -0.034 [-0.091, +0.021]
- @0.75B independent: bag − random +0.016 [-0.040, +0.069]
- @0.75B independent: seq − random +0.012 [-0.038, +0.063]
- @0.75B independent: oracle − random +0.071 [+0.010, +0.127]
- @0.75B independent: oracle_ever − random +0.009 [-0.032, +0.054]
- @0.75B centralized: tactic − random -0.034 [-0.091, +0.021]
- @0.75B centralized: bag − random +0.016 [-0.040, +0.069]
- @0.75B centralized: seq − random +0.012 [-0.038, +0.063]
- @0.75B centralized: oracle − random +0.071 [+0.010, +0.127]
- @0.75B centralized: oracle_ever − random +0.009 [-0.032, +0.054]
- @0.75B centralized − independent (random) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @0.75B independent: seq − bag -0.004 [-0.056, +0.050]
- @1.0B independent: tactic − random -0.159 [-0.220, -0.104]
- @1.0B independent: bag − random +0.014 [-0.026, +0.048]
- @1.0B independent: seq − random +0.005 [-0.025, +0.035]
- @1.0B independent: oracle − random -0.048 [-0.098, -0.003]
- @1.0B independent: oracle_ever − random +0.032 [+0.009, +0.055]
- @1.0B centralized: tactic − random -0.159 [-0.220, -0.104]
- @1.0B centralized: bag − random +0.014 [-0.026, +0.048]
- @1.0B centralized: seq − random +0.005 [-0.025, +0.035]
- @1.0B centralized: oracle − random -0.048 [-0.098, -0.003]
- @1.0B centralized: oracle_ever − random +0.032 [+0.009, +0.055]
- @1.0B centralized − independent (random) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @1.0B independent: seq − bag -0.008 [-0.031, +0.015]
- @B independent random (no information) − best_fixed +0.551 [+0.491, +0.611]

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
