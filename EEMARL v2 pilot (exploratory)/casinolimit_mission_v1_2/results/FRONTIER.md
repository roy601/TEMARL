# Mission v1.2 rule frontier (DEVELOPMENT — validation attackers)

B = best_fixed cost per bundle in the same setting. P1 at a budget = upper concave hull of (cost per bundle, P1) over the family's thresholds plus the null policy (mixing thresholds across bundles is a policy; budget met in expectation). Thresholds and budgets read on these same attackers: optimistic. oracle / oracle_ever = REFERENCES (use the future). random = control signal. Main table: idle response 0 (a zone with no observed session answers null). Intervals: paired bootstrap over the 60 (fold, bundle) units with the mixture weights fixed (threshold-selection noise not included).


## Summary (independent structure; P1 from the hull)

| setting | B | best_fixed P1 | random @B | seq @B | bag @B | oracle @B | oracle_ever @B | random @0.75B | seq @0.75B | bag @0.75B | oracle @0.75B | max abs(centralized − independent) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| primary | 40.3 | 0.009 | 0.380 | 0.377 | 0.380 | 0.324 | 0.383 | 0.339 | 0.337 | 0.345 | 0.324 | 0.003 |
| K2 | 40.3 | 0.009 | 0.509 | 0.506 | 0.509 | 0.495 | 0.530 | 0.382 | 0.379 | 0.382 | 0.434 | 0.003 |
| K3 | 40.3 | 0.009 | 0.528 | 0.524 | 0.522 | 0.539 | 0.546 | 0.396 | 0.393 | 0.392 | 0.448 | 0.000 |
| harden10 | 40.3 | 0.009 | 0.442 | 0.439 | 0.442 | 0.380 | 0.445 | 0.391 | 0.395 | 0.400 | 0.380 | 0.001 |
| harden60 | 40.3 | 0.009 | 0.305 | 0.299 | 0.305 | 0.255 | 0.308 | 0.279 | 0.273 | 0.277 | 0.255 | 0.003 |
| beta0.4 | 40.1 | 0.003 | 0.274 | 0.262 | 0.274 | 0.171 | 0.274 | 0.274 | 0.262 | 0.274 | 0.171 | 0.006 |
| release | 40.3 | 0.009 | 0.402 | 0.396 | 0.402 | 0.336 | 0.411 | 0.381 | 0.377 | 0.398 | 0.336 | 0.005 |
| K3_release | 40.3 | 0.009 | 0.552 | 0.563 | 0.568 | 0.539 | 0.590 | 0.414 | 0.426 | 0.430 | 0.539 | 0.000 |


## primary  ({"beta":0.2,"harden_minutes":30.0,"k":1,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.009, E1 18.53, depth 7.06, cost/bundle 40.3 (= B), cost/engaged 0.726; null: P1 0.000, E1 1.56

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.226 | 0.339 | 0.380 | 1.00x thr 0.0 | 19.99 | 7.38 | 0.568 | 0.58 | 0.380 (34.1) |
| independent | tactic | 0.215 | 0.280 | 0.280 | 1.00x thr 0.5 | 19.87 | 7.45 | 0.441 | 0.26 | 0.280 (26.3) |
| independent | bag | 0.230 | 0.345 | 0.380 | 1.00x thr 0.02 | 19.99 | 7.38 | 0.568 | 0.58 | 0.380 (34.1) |
| independent | seq | 0.225 | 0.337 | 0.377 | 1.00x thr 0.02 | 19.82 | 7.38 | 0.571 | 0.57 | 0.377 (33.9) |
| independent | oracle | 0.245 | 0.324 | 0.324 | 1.00x thr 0.5 | 20.13 | 7.54 | 0.442 | 0.36 | 0.324 (26.7) |
| independent | oracle_ever | 0.231 | 0.346 | 0.383 | 1.00x thr 0.5 | 20.04 | 7.39 | 0.557 | 0.57 | 0.383 (33.5) |
| centralized | random | 0.227 | 0.340 | 0.380 | 1.00x thr 0.0 | 19.96 | 7.38 | 0.566 | 0.57 | 0.380 (33.9) |
| centralized | tactic | 0.215 | 0.280 | 0.280 | 1.00x thr 0.5 | 19.87 | 7.45 | 0.441 | 0.26 | 0.280 (26.3) |
| centralized | bag | 0.231 | 0.346 | 0.377 | 1.00x thr 0.02 | 20.02 | 7.39 | 0.569 | 0.58 | 0.377 (34.1) |
| centralized | seq | 0.225 | 0.337 | 0.377 | 1.00x thr 0.02 | 19.83 | 7.38 | 0.570 | 0.57 | 0.377 (33.9) |
| centralized | oracle | 0.244 | 0.324 | 0.324 | 1.00x thr 0.5 | 20.16 | 7.55 | 0.442 | 0.36 | 0.324 (26.8) |
| centralized | oracle_ever | 0.231 | 0.346 | 0.383 | 1.00x thr 0.5 | 20.04 | 7.39 | 0.557 | 0.57 | 0.383 (33.5) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.399 at cost 73.1, independent seq 0.393 at cost 72.9, centralized random 0.402 at cost 73.1, centralized seq 0.396 at cost 73.1

Differences (95% interval):

- @0.75B independent: tactic − random -0.059 [-0.109, -0.008]
- @0.75B independent: bag − random +0.006 [-0.029, +0.043]
- @0.75B independent: seq − random -0.002 [-0.032, +0.032]
- @0.75B independent: oracle − random -0.015 [-0.063, +0.032]
- @0.75B independent: oracle_ever − random +0.007 [-0.019, +0.036]
- @0.75B centralized: tactic − random -0.060 [-0.110, -0.008]
- @0.75B centralized: bag − random +0.006 [-0.028, +0.041]
- @0.75B centralized: seq − random -0.003 [-0.033, +0.032]
- @0.75B centralized: oracle − random -0.016 [-0.064, +0.032]
- @0.75B centralized: oracle_ever − random +0.006 [-0.019, +0.035]
- @0.75B centralized − independent (random) +0.001 [+0.001, +0.001]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) +0.001 [-0.002, +0.008]
- @0.75B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @0.75B independent: seq − bag -0.008 [-0.032, +0.018]
- @1.0B independent: tactic − random -0.100 [-0.156, -0.047]
- @1.0B independent: bag − random +0.000 [+0.000, +0.000]
- @1.0B independent: seq − random -0.003 [-0.010, +0.000]
- @1.0B independent: oracle − random -0.056 [-0.108, -0.011]
- @1.0B independent: oracle_ever − random +0.003 [+0.000, +0.010]
- @1.0B centralized: tactic − random -0.100 [-0.157, -0.046]
- @1.0B centralized: bag − random -0.003 [-0.015, +0.007]
- @1.0B centralized: seq − random -0.003 [-0.010, +0.000]
- @1.0B centralized: oracle − random -0.056 [-0.110, -0.012]
- @1.0B centralized: oracle_ever − random +0.003 [+0.000, +0.010]
- @1.0B centralized − independent (random) +0.000 [-0.009, +0.009]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) -0.003 [-0.014, +0.006]
- @1.0B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @1.0B independent: seq − bag -0.003 [-0.010, +0.000]
- @B independent random (no information) − best_fixed +0.371 [+0.318, +0.422]

## K2  ({"beta":0.2,"harden_minutes":30.0,"k":2,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.009, E1 18.53, depth 7.06, cost/bundle 40.3 (= B), cost/engaged 0.726; null: P1 0.000, E1 1.56

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.255 | 0.382 | 0.509 | 0.07x thr null + 0.93x thr 0.0 | 19.95 | 7.47 | 0.674 | 0.16 | 0.548 (43.4) |
| independent | tactic | 0.237 | 0.355 | 0.368 | 1.00x thr 0.5 | 21.59 | 7.91 | 0.484 | 0.02 | 0.368 (31.3) |
| independent | bag | 0.255 | 0.382 | 0.509 | 0.07x thr null + 0.93x thr 0.02 | 19.95 | 7.47 | 0.674 | 0.16 | 0.548 (43.4) |
| independent | seq | 0.253 | 0.379 | 0.506 | 0.07x thr null + 0.93x thr 0.03 | 20.09 | 7.50 | 0.669 | 0.16 | 0.542 (43.2) |
| independent | oracle | 0.289 | 0.434 | 0.495 | 1.00x thr 0.5 | 23.11 | 8.24 | 0.498 | 0.08 | 0.495 (34.5) |
| independent | oracle_ever | 0.265 | 0.398 | 0.530 | 0.04x thr null + 0.96x thr 0.5 | 20.63 | 7.68 | 0.652 | 0.14 | 0.551 (42.0) |
| centralized | random | 0.254 | 0.381 | 0.508 | 0.06x thr null + 0.94x thr 0.3 | 19.99 | 7.49 | 0.673 | 0.14 | 0.542 (43.1) |
| centralized | tactic | 0.237 | 0.355 | 0.368 | 1.00x thr 0.5 | 21.59 | 7.91 | 0.484 | 0.02 | 0.368 (31.3) |
| centralized | bag | 0.253 | 0.380 | 0.507 | 0.07x thr null + 0.93x thr 0.02 | 19.95 | 7.46 | 0.674 | 0.15 | 0.545 (43.4) |
| centralized | seq | 0.253 | 0.379 | 0.506 | 0.07x thr null + 0.93x thr 0.03 | 20.09 | 7.50 | 0.669 | 0.16 | 0.542 (43.2) |
| centralized | oracle | 0.289 | 0.434 | 0.495 | 1.00x thr 0.5 | 23.11 | 8.24 | 0.498 | 0.08 | 0.495 (34.5) |
| centralized | oracle_ever | 0.265 | 0.398 | 0.530 | 0.04x thr null + 0.96x thr 0.5 | 20.63 | 7.68 | 0.652 | 0.14 | 0.551 (42.0) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.564 at cost 84.8, independent seq 0.558 at cost 84.6, centralized random 0.564 at cost 84.6, centralized seq 0.561 at cost 84.7

Differences (95% interval):

- @0.75B independent: tactic − random -0.027 [-0.084, +0.028]
- @0.75B independent: bag − random +0.000 [+0.000, +0.000]
- @0.75B independent: seq − random -0.002 [-0.017, +0.012]
- @0.75B independent: oracle − random +0.052 [+0.010, +0.089]
- @0.75B independent: oracle_ever − random +0.016 [+0.012, +0.021]
- @0.75B centralized: tactic − random -0.026 [-0.083, +0.028]
- @0.75B centralized: bag − random -0.001 [-0.011, +0.012]
- @0.75B centralized: seq − random -0.001 [-0.018, +0.015]
- @0.75B centralized: oracle − random +0.053 [+0.008, +0.093]
- @0.75B centralized: oracle_ever − random +0.017 [+0.004, +0.031]
- @0.75B centralized − independent (random) -0.001 [-0.014, +0.010]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) -0.002 [-0.007, +0.000]
- @0.75B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @0.75B independent: seq − bag -0.002 [-0.017, +0.012]
- @1.0B independent: tactic − random -0.142 [-0.204, -0.080]
- @1.0B independent: bag − random +0.000 [+0.000, +0.000]
- @1.0B independent: seq − random -0.003 [-0.022, +0.016]
- @1.0B independent: oracle − random -0.014 [-0.067, +0.031]
- @1.0B independent: oracle_ever − random +0.021 [+0.016, +0.028]
- @1.0B centralized: tactic − random -0.140 [-0.203, -0.078]
- @1.0B centralized: bag − random -0.001 [-0.015, +0.016]
- @1.0B centralized: seq − random -0.002 [-0.023, +0.020]
- @1.0B centralized: oracle − random -0.012 [-0.068, +0.035]
- @1.0B centralized: oracle_ever − random +0.022 [+0.006, +0.041]
- @1.0B centralized − independent (random) -0.002 [-0.019, +0.013]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) -0.003 [-0.009, +0.000]
- @1.0B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @1.0B independent: seq − bag -0.003 [-0.022, +0.016]
- @B independent random (no information) − best_fixed +0.500 [+0.437, +0.559]

## K3  ({"beta":0.2,"harden_minutes":30.0,"k":3,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.009, E1 18.53, depth 7.06, cost/bundle 40.3 (= B), cost/engaged 0.726; null: P1 0.000, E1 1.56

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.264 | 0.396 | 0.528 | 0.14x thr null + 0.86x thr 0.3 | 19.23 | 7.18 | 0.699 | 0.00 | 0.614 (46.9) |
| independent | tactic | 0.245 | 0.368 | 0.389 | 1.00x thr 0.5 | 21.88 | 7.98 | 0.488 | 0.00 | 0.389 (32.0) |
| independent | bag | 0.261 | 0.392 | 0.522 | 0.14x thr null + 0.86x thr 0.07 | 19.14 | 7.18 | 0.702 | 0.00 | 0.607 (47.3) |
| independent | seq | 0.262 | 0.393 | 0.524 | 0.15x thr null + 0.85x thr 0.02 | 19.31 | 7.20 | 0.696 | 0.00 | 0.614 (47.2) |
| independent | oracle | 0.299 | 0.448 | 0.539 | 1.00x thr 0.5 | 23.74 | 8.41 | 0.511 | 0.00 | 0.539 (36.4) |
| independent | oracle_ever | 0.273 | 0.410 | 0.546 | 0.11x thr null + 0.89x thr 0.5 | 19.91 | 7.43 | 0.675 | 0.00 | 0.611 (45.1) |
| centralized | random | 0.264 | 0.396 | 0.528 | 0.14x thr null + 0.86x thr 0.3 | 19.23 | 7.18 | 0.699 | 0.00 | 0.614 (46.9) |
| centralized | tactic | 0.245 | 0.368 | 0.389 | 1.00x thr 0.5 | 21.88 | 7.98 | 0.488 | 0.00 | 0.389 (32.0) |
| centralized | bag | 0.261 | 0.392 | 0.522 | 0.14x thr null + 0.86x thr 0.07 | 19.14 | 7.18 | 0.702 | 0.00 | 0.607 (47.3) |
| centralized | seq | 0.262 | 0.393 | 0.524 | 0.15x thr null + 0.85x thr 0.02 | 19.31 | 7.20 | 0.696 | 0.00 | 0.614 (47.2) |
| centralized | oracle | 0.299 | 0.448 | 0.539 | 1.00x thr 0.5 | 23.74 | 8.41 | 0.511 | 0.00 | 0.539 (36.4) |
| centralized | oracle_ever | 0.273 | 0.410 | 0.546 | 0.11x thr null + 0.89x thr 0.5 | 19.91 | 7.43 | 0.675 | 0.00 | 0.611 (45.1) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.620 at cost 88.9, independent seq 0.620 at cost 89.2, centralized random 0.620 at cost 88.9, centralized seq 0.620 at cost 89.2

Differences (95% interval):

- @0.75B independent: tactic − random -0.028 [-0.084, +0.027]
- @0.75B independent: bag − random -0.004 [-0.013, +0.005]
- @0.75B independent: seq − random -0.003 [-0.012, +0.007]
- @0.75B independent: oracle − random +0.052 [+0.003, +0.098]
- @0.75B independent: oracle_ever − random +0.014 [+0.005, +0.022]
- @0.75B centralized: tactic − random -0.028 [-0.084, +0.027]
- @0.75B centralized: bag − random -0.004 [-0.013, +0.005]
- @0.75B centralized: seq − random -0.003 [-0.012, +0.007]
- @0.75B centralized: oracle − random +0.052 [+0.003, +0.098]
- @0.75B centralized: oracle_ever − random +0.014 [+0.005, +0.022]
- @0.75B centralized − independent (random) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @0.75B independent: seq − bag +0.001 [-0.003, +0.008]
- @1.0B independent: tactic − random -0.138 [-0.202, -0.074]
- @1.0B independent: bag − random -0.005 [-0.018, +0.007]
- @1.0B independent: seq − random -0.003 [-0.017, +0.010]
- @1.0B independent: oracle − random +0.011 [-0.048, +0.066]
- @1.0B independent: oracle_ever − random +0.018 [+0.006, +0.030]
- @1.0B centralized: tactic − random -0.138 [-0.202, -0.074]
- @1.0B centralized: bag − random -0.005 [-0.018, +0.007]
- @1.0B centralized: seq − random -0.003 [-0.017, +0.010]
- @1.0B centralized: oracle − random +0.011 [-0.048, +0.066]
- @1.0B centralized: oracle_ever − random +0.018 [+0.006, +0.030]
- @1.0B centralized − independent (random) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @1.0B independent: seq − bag +0.002 [-0.004, +0.011]
- @B independent random (no information) − best_fixed +0.518 [+0.454, +0.578]

## harden10  ({"beta":0.2,"harden_minutes":10.0,"k":1,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.009, E1 18.53, depth 7.06, cost/bundle 40.3 (= B), cost/engaged 0.726; null: P1 0.000, E1 1.56

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.261 | 0.391 | 0.442 | 1.00x thr 0.0 | 19.99 | 7.38 | 0.577 | 0.58 | 0.442 (34.6) |
| independent | tactic | 0.264 | 0.352 | 0.352 | 1.00x thr 0.5 | 19.87 | 7.45 | 0.452 | 0.26 | 0.352 (26.9) |
| independent | bag | 0.266 | 0.400 | 0.442 | 1.00x thr 0.02 | 19.99 | 7.38 | 0.577 | 0.58 | 0.442 (34.6) |
| independent | seq | 0.263 | 0.395 | 0.439 | 1.00x thr 0.02 | 19.82 | 7.38 | 0.580 | 0.57 | 0.439 (34.5) |
| independent | oracle | 0.282 | 0.380 | 0.380 | 1.00x thr 0.5 | 20.13 | 7.54 | 0.450 | 0.36 | 0.380 (27.1) |
| independent | oracle_ever | 0.264 | 0.396 | 0.445 | 1.00x thr 0.5 | 20.04 | 7.39 | 0.566 | 0.57 | 0.445 (34.0) |
| centralized | random | 0.261 | 0.392 | 0.442 | 1.00x thr 0.0 | 19.96 | 7.38 | 0.575 | 0.57 | 0.442 (34.5) |
| centralized | tactic | 0.264 | 0.352 | 0.352 | 1.00x thr 0.5 | 19.87 | 7.45 | 0.452 | 0.26 | 0.352 (26.9) |
| centralized | bag | 0.267 | 0.401 | 0.442 | 1.00x thr 0.02 | 20.02 | 7.39 | 0.578 | 0.58 | 0.442 (34.7) |
| centralized | seq | 0.263 | 0.395 | 0.439 | 1.00x thr 0.02 | 19.83 | 7.38 | 0.580 | 0.57 | 0.439 (34.5) |
| centralized | oracle | 0.282 | 0.380 | 0.380 | 1.00x thr 0.5 | 20.16 | 7.55 | 0.450 | 0.36 | 0.380 (27.2) |
| centralized | oracle_ever | 0.264 | 0.396 | 0.445 | 1.00x thr 0.5 | 20.04 | 7.39 | 0.566 | 0.57 | 0.445 (34.0) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.464 at cost 74.7, independent seq 0.458 at cost 74.5, centralized random 0.467 at cost 74.7, centralized seq 0.461 at cost 74.7

Differences (95% interval):

- @0.75B independent: tactic − random -0.039 [-0.093, +0.017]
- @0.75B independent: bag − random +0.009 [-0.035, +0.054]
- @0.75B independent: seq − random +0.004 [-0.037, +0.049]
- @0.75B independent: oracle − random -0.011 [-0.061, +0.041]
- @0.75B independent: oracle_ever − random +0.005 [-0.023, +0.039]
- @0.75B centralized: tactic − random -0.040 [-0.094, +0.016]
- @0.75B centralized: bag − random +0.009 [-0.034, +0.054]
- @0.75B centralized: seq − random +0.003 [-0.038, +0.048]
- @0.75B centralized: oracle − random -0.012 [-0.062, +0.040]
- @0.75B centralized: oracle_ever − random +0.004 [-0.025, +0.038]
- @0.75B centralized − independent (random) +0.001 [+0.001, +0.001]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) +0.001 [-0.002, +0.008]
- @0.75B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @0.75B independent: seq − bag -0.005 [-0.038, +0.027]
- @1.0B independent: tactic − random -0.090 [-0.154, -0.030]
- @1.0B independent: bag − random +0.000 [+0.000, +0.000]
- @1.0B independent: seq − random -0.003 [-0.010, +0.000]
- @1.0B independent: oracle − random -0.062 [-0.118, -0.009]
- @1.0B independent: oracle_ever − random +0.003 [+0.000, +0.010]
- @1.0B centralized: tactic − random -0.090 [-0.152, -0.028]
- @1.0B centralized: bag − random +0.000 [-0.009, +0.009]
- @1.0B centralized: seq − random -0.003 [-0.010, +0.000]
- @1.0B centralized: oracle − random -0.062 [-0.118, -0.009]
- @1.0B centralized: oracle_ever − random +0.003 [+0.000, +0.010]
- @1.0B centralized − independent (random) +0.000 [-0.009, +0.009]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) +0.000 [-0.009, +0.009]
- @1.0B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @1.0B independent: seq − bag -0.003 [-0.010, +0.000]
- @B independent random (no information) − best_fixed +0.433 [+0.375, +0.489]

## harden60  ({"beta":0.2,"harden_minutes":60.0,"k":1,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.009, E1 18.53, depth 7.06, cost/bundle 40.3 (= B), cost/engaged 0.726; null: P1 0.000, E1 1.56

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.186 | 0.279 | 0.305 | 1.00x thr 0.0 | 19.99 | 7.38 | 0.555 | 0.58 | 0.305 (33.3) |
| independent | tactic | 0.164 | 0.209 | 0.209 | 1.00x thr 0.5 | 19.87 | 7.45 | 0.431 | 0.26 | 0.209 (25.7) |
| independent | bag | 0.185 | 0.277 | 0.305 | 1.00x thr 0.02 | 19.99 | 7.38 | 0.555 | 0.58 | 0.305 (33.3) |
| independent | seq | 0.182 | 0.273 | 0.299 | 1.00x thr 0.02 | 19.82 | 7.38 | 0.557 | 0.57 | 0.299 (33.1) |
| independent | oracle | 0.199 | 0.255 | 0.255 | 1.00x thr 0.5 | 20.13 | 7.54 | 0.429 | 0.36 | 0.255 (25.9) |
| independent | oracle_ever | 0.190 | 0.285 | 0.308 | 1.00x thr 0.5 | 20.04 | 7.39 | 0.544 | 0.57 | 0.308 (32.7) |
| centralized | random | 0.188 | 0.281 | 0.308 | 1.00x thr 0.0 | 19.99 | 7.39 | 0.553 | 0.57 | 0.308 (33.2) |
| centralized | tactic | 0.164 | 0.209 | 0.209 | 1.00x thr 0.5 | 19.87 | 7.45 | 0.431 | 0.26 | 0.209 (25.7) |
| centralized | bag | 0.185 | 0.277 | 0.305 | 1.00x thr 0.02 | 20.04 | 7.40 | 0.555 | 0.58 | 0.305 (33.4) |
| centralized | seq | 0.182 | 0.273 | 0.299 | 1.00x thr 0.02 | 19.83 | 7.38 | 0.557 | 0.57 | 0.299 (33.1) |
| centralized | oracle | 0.198 | 0.255 | 0.255 | 1.00x thr 0.5 | 20.16 | 7.55 | 0.429 | 0.36 | 0.255 (26.0) |
| centralized | oracle_ever | 0.190 | 0.285 | 0.308 | 1.00x thr 0.5 | 20.04 | 7.39 | 0.544 | 0.57 | 0.308 (32.7) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.321 at cost 70.4, independent seq 0.312 at cost 70.1, centralized random 0.324 at cost 70.4, centralized seq 0.312 at cost 70.2

Differences (95% interval):

- @0.75B independent: tactic − random -0.070 [-0.116, -0.026]
- @0.75B independent: bag − random -0.001 [-0.013, +0.010]
- @0.75B independent: seq − random -0.006 [-0.020, +0.008]
- @0.75B independent: oracle − random -0.023 [-0.069, +0.018]
- @0.75B independent: oracle_ever − random +0.006 [-0.005, +0.019]
- @0.75B centralized: tactic − random -0.073 [-0.120, -0.029]
- @0.75B centralized: bag − random -0.004 [-0.028, +0.020]
- @0.75B centralized: seq − random -0.008 [-0.019, +0.000]
- @0.75B centralized: oracle − random -0.026 [-0.073, +0.015]
- @0.75B centralized: oracle_ever − random +0.004 [+0.003, +0.005]
- @0.75B centralized − independent (random) +0.003 [-0.009, +0.015]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) -0.001 [-0.023, +0.023]
- @0.75B centralized − independent (seq) -0.000 [-0.000, -0.000]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @0.75B independent: seq − bag -0.004 [-0.013, +0.001]
- @1.0B independent: tactic − random -0.097 [-0.145, -0.050]
- @1.0B independent: bag − random +0.000 [+0.000, +0.000]
- @1.0B independent: seq − random -0.006 [-0.016, +0.000]
- @1.0B independent: oracle − random -0.050 [-0.098, -0.008]
- @1.0B independent: oracle_ever − random +0.003 [+0.000, +0.010]
- @1.0B centralized: tactic − random -0.100 [-0.149, -0.053]
- @1.0B centralized: bag − random -0.003 [-0.015, +0.007]
- @1.0B centralized: seq − random -0.009 [-0.021, +0.000]
- @1.0B centralized: oracle − random -0.053 [-0.101, -0.011]
- @1.0B centralized: oracle_ever − random +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (random) +0.003 [+0.000, +0.010]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) +0.000 [-0.009, +0.009]
- @1.0B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @1.0B independent: seq − bag -0.006 [-0.016, +0.000]
- @B independent random (no information) − best_fixed +0.296 [+0.249, +0.344]

## beta0.4  ({"beta":0.4,"harden_minutes":30.0,"k":1,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.003, E1 11.80, depth 5.64, cost/bundle 40.1 (= B), cost/engaged 1.134; null: P1 0.000, E1 1.17

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.230 | 0.274 | 0.274 | 1.00x thr 0.0 | 11.12 | 5.42 | 0.718 | 0.48 | 0.274 (23.9) |
| independent | tactic | 0.150 | 0.150 | 0.150 | 1.00x thr 0.5 | 11.48 | 5.63 | 0.530 | 0.18 | 0.150 (18.2) |
| independent | bag | 0.230 | 0.274 | 0.274 | 1.00x thr 0.02 | 11.12 | 5.42 | 0.718 | 0.48 | 0.274 (23.9) |
| independent | seq | 0.222 | 0.262 | 0.262 | 1.00x thr 0.02 | 10.93 | 5.35 | 0.721 | 0.47 | 0.262 (23.6) |
| independent | oracle | 0.171 | 0.171 | 0.171 | 1.00x thr 0.5 | 11.46 | 5.66 | 0.537 | 0.27 | 0.171 (18.5) |
| independent | oracle_ever | 0.234 | 0.274 | 0.274 | 1.00x thr 0.5 | 11.19 | 5.44 | 0.700 | 0.46 | 0.274 (23.5) |
| centralized | random | 0.225 | 0.268 | 0.268 | 1.00x thr 0.0 | 11.17 | 5.42 | 0.713 | 0.47 | 0.268 (23.9) |
| centralized | tactic | 0.150 | 0.150 | 0.150 | 1.00x thr 0.5 | 11.48 | 5.63 | 0.530 | 0.18 | 0.150 (18.2) |
| centralized | bag | 0.226 | 0.268 | 0.268 | 1.00x thr 0.02 | 11.08 | 5.41 | 0.719 | 0.47 | 0.268 (23.9) |
| centralized | seq | 0.222 | 0.262 | 0.262 | 1.00x thr 0.02 | 10.93 | 5.35 | 0.721 | 0.46 | 0.262 (23.6) |
| centralized | oracle | 0.174 | 0.174 | 0.174 | 1.00x thr 0.5 | 11.52 | 5.67 | 0.537 | 0.27 | 0.174 (18.6) |
| centralized | oracle_ever | 0.234 | 0.274 | 0.274 | 1.00x thr 0.5 | 11.20 | 5.44 | 0.700 | 0.46 | 0.274 (23.5) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.290 at cost 58.0, independent seq 0.271 at cost 57.4, centralized random 0.280 at cost 57.9, centralized seq 0.274 at cost 57.6

Differences (95% interval):

- @0.75B independent: tactic − random -0.125 [-0.171, -0.079]
- @0.75B independent: bag − random +0.000 [+0.000, +0.000]
- @0.75B independent: seq − random -0.012 [-0.026, -0.003]
- @0.75B independent: oracle − random -0.103 [-0.147, -0.063]
- @0.75B independent: oracle_ever − random +0.000 [+0.000, +0.000]
- @0.75B centralized: tactic − random -0.118 [-0.167, -0.074]
- @0.75B centralized: bag − random +0.000 [-0.009, +0.009]
- @0.75B centralized: seq − random -0.006 [-0.019, +0.006]
- @0.75B centralized: oracle − random -0.093 [-0.142, -0.049]
- @0.75B centralized: oracle_ever − random +0.006 [-0.006, +0.019]
- @0.75B centralized − independent (random) -0.006 [-0.019, +0.006]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) -0.006 [-0.016, +0.000]
- @0.75B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle) +0.003 [+0.000, +0.010]
- @0.75B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @0.75B independent: seq − bag -0.012 [-0.026, -0.003]
- @1.0B independent: tactic − random -0.125 [-0.171, -0.079]
- @1.0B independent: bag − random +0.000 [+0.000, +0.000]
- @1.0B independent: seq − random -0.012 [-0.026, -0.003]
- @1.0B independent: oracle − random -0.103 [-0.147, -0.063]
- @1.0B independent: oracle_ever − random +0.000 [+0.000, +0.000]
- @1.0B centralized: tactic − random -0.118 [-0.167, -0.074]
- @1.0B centralized: bag − random +0.000 [-0.009, +0.009]
- @1.0B centralized: seq − random -0.006 [-0.019, +0.006]
- @1.0B centralized: oracle − random -0.093 [-0.142, -0.049]
- @1.0B centralized: oracle_ever − random +0.006 [-0.006, +0.019]
- @1.0B centralized − independent (random) -0.006 [-0.019, +0.006]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) -0.006 [-0.016, +0.000]
- @1.0B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle) +0.003 [+0.000, +0.010]
- @1.0B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @1.0B independent: seq − bag -0.012 [-0.026, -0.003]
- @B independent random (no information) − best_fixed +0.271 [+0.229, +0.315]

## release  ({"beta":0.2,"harden_minutes":30.0,"k":1,"pool_cost":0.5,"redirects":true,"release_on_harden":true})

best_fixed: P1 0.009, E1 18.53, depth 7.06, cost/bundle 40.3 (= B), cost/engaged 0.726; null: P1 0.000, E1 1.56

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.254 | 0.381 | 0.402 | 1.00x thr 0.0 | 18.89 | 7.17 | 0.574 | 0.77 | 0.402 (32.5) |
| independent | tactic | 0.253 | 0.299 | 0.299 | 1.00x thr 0.5 | 19.85 | 7.39 | 0.400 | 0.29 | 0.299 (23.8) |
| independent | bag | 0.272 | 0.398 | 0.402 | 1.00x thr 0.02 | 18.82 | 7.14 | 0.572 | 0.77 | 0.402 (32.3) |
| independent | seq | 0.259 | 0.377 | 0.396 | 1.00x thr 0.03 | 19.05 | 7.18 | 0.565 | 0.73 | 0.396 (32.3) |
| independent | oracle | 0.289 | 0.336 | 0.336 | 1.00x thr 0.5 | 19.88 | 7.48 | 0.393 | 0.38 | 0.336 (23.4) |
| independent | oracle_ever | 0.266 | 0.398 | 0.411 | 1.00x thr 0.5 | 19.35 | 7.24 | 0.538 | 0.74 | 0.411 (31.2) |
| centralized | random | 0.255 | 0.382 | 0.405 | 1.00x thr 0.0 | 19.01 | 7.21 | 0.570 | 0.73 | 0.405 (32.5) |
| centralized | tactic | 0.253 | 0.299 | 0.299 | 1.00x thr 0.5 | 19.85 | 7.39 | 0.400 | 0.29 | 0.299 (23.8) |
| centralized | bag | 0.277 | 0.402 | 0.402 | 1.00x thr 0.02 | 19.04 | 7.19 | 0.568 | 0.76 | 0.402 (32.4) |
| centralized | seq | 0.260 | 0.377 | 0.396 | 1.00x thr 0.03 | 19.06 | 7.18 | 0.564 | 0.73 | 0.396 (32.3) |
| centralized | oracle | 0.289 | 0.336 | 0.336 | 1.00x thr 0.5 | 19.91 | 7.49 | 0.393 | 0.38 | 0.336 (23.5) |
| centralized | oracle_ever | 0.266 | 0.398 | 0.411 | 1.00x thr 0.5 | 19.36 | 7.25 | 0.538 | 0.74 | 0.411 (31.2) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.421 at cost 71.0, independent seq 0.411 at cost 71.6, centralized random 0.427 at cost 71.5, centralized seq 0.414 at cost 71.6

Differences (95% interval):

- @0.75B independent: tactic − random -0.082 [-0.140, -0.026]
- @0.75B independent: bag − random +0.017 [-0.022, +0.057]
- @0.75B independent: seq − random -0.004 [-0.037, +0.031]
- @0.75B independent: oracle − random -0.045 [-0.098, +0.006]
- @0.75B independent: oracle_ever − random +0.017 [-0.016, +0.054]
- @0.75B centralized: tactic − random -0.083 [-0.141, -0.027]
- @0.75B centralized: bag − random +0.020 [-0.023, +0.065]
- @0.75B centralized: seq − random -0.005 [-0.040, +0.031]
- @0.75B centralized: oracle − random -0.045 [-0.098, +0.005]
- @0.75B centralized: oracle_ever − random +0.017 [-0.020, +0.054]
- @0.75B centralized − independent (random) +0.001 [-0.007, +0.008]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) +0.004 [-0.007, +0.016]
- @0.75B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) -0.000 [-0.009, +0.009]
- @0.75B independent: seq − bag -0.021 [-0.042, -0.002]
- @1.0B independent: tactic − random -0.103 [-0.160, -0.050]
- @1.0B independent: bag − random +0.000 [+0.000, +0.000]
- @1.0B independent: seq − random -0.006 [-0.026, +0.012]
- @1.0B independent: oracle − random -0.065 [-0.117, -0.017]
- @1.0B independent: oracle_ever − random +0.009 [+0.000, +0.025]
- @1.0B centralized: tactic − random -0.106 [-0.163, -0.053]
- @1.0B centralized: bag − random -0.003 [-0.010, +0.000]
- @1.0B centralized: seq − random -0.009 [-0.030, +0.010]
- @1.0B centralized: oracle − random -0.069 [-0.120, -0.021]
- @1.0B centralized: oracle_ever − random +0.006 [-0.006, +0.020]
- @1.0B centralized − independent (random) +0.003 [+0.000, +0.010]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.000 [-0.009, +0.009]
- @1.0B independent: seq − bag -0.006 [-0.026, +0.012]
- @B independent random (no information) − best_fixed +0.393 [+0.340, +0.442]

## K3_release  ({"beta":0.2,"harden_minutes":30.0,"k":3,"pool_cost":0.5,"redirects":true,"release_on_harden":true})

best_fixed: P1 0.009, E1 18.53, depth 7.06, cost/bundle 40.3 (= B), cost/engaged 0.726; null: P1 0.000, E1 1.56

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.276 | 0.414 | 0.552 | 0.10x thr null + 0.90x thr 0.3 | 19.48 | 7.30 | 0.690 | 0.00 | 0.614 (44.8) |
| independent | tactic | 0.277 | 0.393 | 0.393 | 1.00x thr 0.5 | 21.74 | 7.88 | 0.439 | 0.00 | 0.393 (28.6) |
| independent | bag | 0.287 | 0.430 | 0.568 | 0.02x thr 0.15 + 0.98x thr 0.1 | 21.13 | 7.92 | 0.636 | 0.00 | 0.607 (45.0) |
| independent | seq | 0.284 | 0.426 | 0.563 | 0.37x thr 0.1 + 0.63x thr 0.03 | 21.08 | 7.86 | 0.638 | 0.00 | 0.614 (45.1) |
| independent | oracle | 0.365 | 0.539 | 0.539 | 1.00x thr 0.5 | 22.93 | 8.22 | 0.433 | 0.00 | 0.539 (29.7) |
| independent | oracle_ever | 0.295 | 0.442 | 0.590 | 0.03x thr null + 0.97x thr 0.5 | 20.77 | 7.74 | 0.647 | 0.00 | 0.611 (41.8) |
| centralized | random | 0.276 | 0.414 | 0.552 | 0.10x thr null + 0.90x thr 0.3 | 19.48 | 7.30 | 0.690 | 0.00 | 0.614 (44.8) |
| centralized | tactic | 0.277 | 0.393 | 0.393 | 1.00x thr 0.5 | 21.74 | 7.88 | 0.439 | 0.00 | 0.393 (28.6) |
| centralized | bag | 0.287 | 0.430 | 0.568 | 0.02x thr 0.15 + 0.98x thr 0.1 | 21.13 | 7.92 | 0.636 | 0.00 | 0.607 (45.0) |
| centralized | seq | 0.284 | 0.426 | 0.563 | 0.37x thr 0.1 + 0.63x thr 0.03 | 21.08 | 7.86 | 0.638 | 0.00 | 0.614 (45.1) |
| centralized | oracle | 0.365 | 0.539 | 0.539 | 1.00x thr 0.5 | 22.93 | 8.22 | 0.433 | 0.00 | 0.539 (29.7) |
| centralized | oracle_ever | 0.295 | 0.442 | 0.590 | 0.03x thr null + 0.97x thr 0.5 | 20.77 | 7.74 | 0.647 | 0.00 | 0.611 (41.8) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.620 at cost 86.1, independent seq 0.620 at cost 86.5, centralized random 0.620 at cost 86.1, centralized seq 0.620 at cost 86.5

Differences (95% interval):

- @0.75B independent: tactic − random -0.022 [-0.083, +0.036]
- @0.75B independent: bag − random +0.016 [-0.032, +0.060]
- @0.75B independent: seq − random +0.012 [-0.029, +0.049]
- @0.75B independent: oracle − random +0.125 [+0.067, +0.180]
- @0.75B independent: oracle_ever − random +0.028 [+0.018, +0.037]
- @0.75B centralized: tactic − random -0.022 [-0.083, +0.036]
- @0.75B centralized: bag − random +0.016 [-0.032, +0.060]
- @0.75B centralized: seq − random +0.012 [-0.029, +0.049]
- @0.75B centralized: oracle − random +0.125 [+0.067, +0.180]
- @0.75B centralized: oracle_ever − random +0.028 [+0.018, +0.037]
- @0.75B centralized − independent (random) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @0.75B independent: seq − bag -0.004 [-0.051, +0.043]
- @1.0B independent: tactic − random -0.160 [-0.225, -0.095]
- @1.0B independent: bag − random +0.016 [-0.011, +0.039]
- @1.0B independent: seq − random +0.011 [-0.014, +0.033]
- @1.0B independent: oracle − random -0.013 [-0.073, +0.043]
- @1.0B independent: oracle_ever − random +0.037 [+0.024, +0.050]
- @1.0B centralized: tactic − random -0.160 [-0.225, -0.095]
- @1.0B centralized: bag − random +0.016 [-0.011, +0.039]
- @1.0B centralized: seq − random +0.011 [-0.014, +0.033]
- @1.0B centralized: oracle − random -0.013 [-0.073, +0.043]
- @1.0B centralized: oracle_ever − random +0.037 [+0.024, +0.050]
- @1.0B centralized − independent (random) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @1.0B independent: seq − bag -0.005 [-0.032, +0.024]
- @B independent random (no information) − best_fixed +0.543 [+0.476, +0.605]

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
