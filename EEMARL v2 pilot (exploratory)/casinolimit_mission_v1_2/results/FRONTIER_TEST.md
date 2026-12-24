# Mission v1.2 rule frontier (TEST attackers)

B = best_fixed cost per bundle in the same setting. P1 at a budget = upper concave hull of (cost per bundle, P1) over the family's thresholds plus the null policy (mixing thresholds across bundles is a policy; budget met in expectation). Thresholds and budgets read on these same attackers: optimistic. oracle / oracle_ever = REFERENCES (use the future). random = control signal. Main table: idle response 0 (a zone with no observed session answers null). Intervals: paired bootstrap over the 60 (fold, bundle) units with the mixture weights fixed (threshold-selection noise not included).


## Summary (independent structure; P1 from the hull)

| setting | B | best_fixed P1 | random @B | seq @B | bag @B | oracle @B | oracle_ever @B | random @0.75B | seq @0.75B | bag @0.75B | oracle @0.75B | max abs(centralized − independent) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| primary | 39.8 | 0.011 | 0.397 | 0.383 | 0.383 | 0.336 | 0.391 | 0.345 | 0.334 | 0.331 | 0.336 | 0.003 |
| K2 | 39.8 | 0.011 | 0.485 | 0.475 | 0.479 | 0.463 | 0.502 | 0.364 | 0.356 | 0.359 | 0.388 | 0.000 |
| K3 | 39.8 | 0.011 | 0.496 | 0.486 | 0.491 | 0.507 | 0.520 | 0.372 | 0.365 | 0.369 | 0.403 | 0.000 |
| harden10 | 39.8 | 0.011 | 0.449 | 0.433 | 0.433 | 0.402 | 0.438 | 0.383 | 0.370 | 0.367 | 0.402 | 0.006 |
| harden60 | 39.8 | 0.011 | 0.306 | 0.292 | 0.298 | 0.262 | 0.303 | 0.275 | 0.263 | 0.265 | 0.262 | 0.003 |
| beta0.4 | 39.7 | 0.006 | 0.289 | 0.287 | 0.289 | 0.242 | 0.289 | 0.289 | 0.287 | 0.289 | 0.242 | 0.003 |
| release | 39.8 | 0.011 | 0.433 | 0.433 | 0.430 | 0.353 | 0.444 | 0.390 | 0.392 | 0.395 | 0.353 | 0.006 |
| K3_release | 39.8 | 0.011 | 0.543 | 0.531 | 0.554 | 0.507 | 0.564 | 0.408 | 0.411 | 0.429 | 0.493 | 0.000 |


## primary  ({"beta":0.2,"harden_minutes":30.0,"k":1,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.011, E1 18.26, depth 7.36, cost/bundle 39.8 (= B), cost/engaged 0.726; null: P1 0.000, E1 1.55

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.230 | 0.345 | 0.397 | 1.00x thr 0.5 | 19.62 | 7.97 | 0.583 | 0.55 | 0.397 (34.3) |
| independent | tactic | 0.215 | 0.287 | 0.287 | 1.00x thr 0.5 | 19.21 | 7.81 | 0.459 | 0.26 | 0.287 (26.5) |
| independent | bag | 0.221 | 0.331 | 0.383 | 1.00x thr 0.02 | 19.39 | 7.85 | 0.593 | 0.53 | 0.383 (34.5) |
| independent | seq | 0.223 | 0.334 | 0.383 | 1.00x thr 0.02 | 19.33 | 7.83 | 0.590 | 0.51 | 0.383 (34.2) |
| independent | oracle | 0.239 | 0.336 | 0.336 | 1.00x thr 0.5 | 20.30 | 8.01 | 0.459 | 0.29 | 0.336 (28.0) |
| independent | oracle_ever | 0.233 | 0.349 | 0.391 | 1.00x thr 0.5 | 19.35 | 7.80 | 0.576 | 0.48 | 0.391 (33.4) |
| centralized | random | 0.229 | 0.343 | 0.394 | 1.00x thr 0.5 | 19.63 | 7.97 | 0.582 | 0.53 | 0.394 (34.3) |
| centralized | tactic | 0.215 | 0.287 | 0.287 | 1.00x thr 0.5 | 19.21 | 7.81 | 0.459 | 0.26 | 0.287 (26.5) |
| centralized | bag | 0.222 | 0.333 | 0.386 | 1.00x thr 0.02 | 19.40 | 7.85 | 0.593 | 0.51 | 0.386 (34.5) |
| centralized | seq | 0.222 | 0.332 | 0.380 | 1.00x thr 0.02 | 19.30 | 7.83 | 0.590 | 0.51 | 0.380 (34.1) |
| centralized | oracle | 0.238 | 0.336 | 0.336 | 1.00x thr 0.5 | 20.36 | 8.02 | 0.460 | 0.29 | 0.336 (28.1) |
| centralized | oracle_ever | 0.233 | 0.349 | 0.394 | 1.00x thr 0.5 | 19.54 | 7.85 | 0.574 | 0.48 | 0.394 (33.7) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.397 at cost 72.3, independent seq 0.386 at cost 71.7, centralized random 0.397 at cost 72.1, centralized seq 0.383 at cost 71.7

Differences (95% interval):

- @0.75B independent: tactic − random -0.058 [-0.100, -0.012]
- @0.75B independent: bag − random -0.013 [-0.030, +0.003]
- @0.75B independent: seq − random -0.011 [-0.027, +0.006]
- @0.75B independent: oracle − random -0.008 [-0.047, +0.029]
- @0.75B independent: oracle_ever − random +0.005 [-0.014, +0.024]
- @0.75B centralized: tactic − random -0.056 [-0.099, -0.011]
- @0.75B centralized: bag − random -0.010 [-0.026, +0.007]
- @0.75B centralized: seq − random -0.011 [-0.029, +0.006]
- @0.75B centralized: oracle − random -0.007 [-0.045, +0.031]
- @0.75B centralized: oracle_ever − random +0.006 [-0.014, +0.026]
- @0.75B centralized − independent (random) -0.002 [-0.007, +0.001]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) +0.002 [-0.000, +0.008]
- @0.75B centralized − independent (seq) -0.002 [-0.007, +0.001]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.000 [-0.003, +0.005]
- @0.75B independent: seq − bag +0.003 [-0.006, +0.012]
- @1.0B independent: tactic − random -0.110 [-0.155, -0.061]
- @1.0B independent: bag − random -0.014 [-0.033, +0.006]
- @1.0B independent: seq − random -0.014 [-0.033, +0.005]
- @1.0B independent: oracle − random -0.061 [-0.102, -0.020]
- @1.0B independent: oracle_ever − random -0.006 [-0.027, +0.016]
- @1.0B centralized: tactic − random -0.107 [-0.153, -0.058]
- @1.0B centralized: bag − random -0.008 [-0.028, +0.011]
- @1.0B centralized: seq − random -0.014 [-0.034, +0.006]
- @1.0B centralized: oracle − random -0.058 [-0.098, -0.017]
- @1.0B centralized: oracle_ever − random +0.000 [-0.023, +0.023]
- @1.0B centralized − independent (random) -0.003 [-0.009, +0.000]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) +0.003 [+0.000, +0.009]
- @1.0B centralized − independent (seq) -0.003 [-0.009, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.003 [+0.000, +0.009]
- @1.0B independent: seq − bag +0.000 [-0.010, +0.011]
- @B independent random (no information) − best_fixed +0.386 [+0.342, +0.428]

## K2  ({"beta":0.2,"harden_minutes":30.0,"k":2,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.011, E1 18.26, depth 7.36, cost/bundle 39.8 (= B), cost/engaged 0.726; null: P1 0.000, E1 1.55

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.242 | 0.364 | 0.485 | 0.11x thr null + 0.89x thr 0.5 | 19.91 | 7.91 | 0.666 | 0.10 | 0.554 (46.1) |
| independent | tactic | 0.239 | 0.359 | 0.386 | 1.00x thr 0.5 | 21.20 | 8.29 | 0.504 | 0.02 | 0.386 (32.1) |
| independent | bag | 0.239 | 0.359 | 0.479 | 0.14x thr null + 0.86x thr 0.05 | 19.61 | 7.70 | 0.676 | 0.09 | 0.554 (46.0) |
| independent | seq | 0.237 | 0.356 | 0.475 | 0.14x thr null + 0.86x thr 0.02 | 19.58 | 7.69 | 0.677 | 0.08 | 0.551 (46.1) |
| independent | oracle | 0.259 | 0.388 | 0.463 | 1.00x thr 0.5 | 22.85 | 8.71 | 0.519 | 0.05 | 0.463 (35.6) |
| independent | oracle_ever | 0.251 | 0.376 | 0.502 | 0.09x thr null + 0.91x thr 0.5 | 20.57 | 7.97 | 0.645 | 0.06 | 0.554 (43.9) |
| centralized | random | 0.242 | 0.364 | 0.485 | 0.11x thr null + 0.89x thr 0.5 | 19.91 | 7.91 | 0.666 | 0.10 | 0.559 (46.1) |
| centralized | tactic | 0.239 | 0.359 | 0.386 | 1.00x thr 0.5 | 21.20 | 8.29 | 0.504 | 0.02 | 0.386 (32.1) |
| centralized | bag | 0.239 | 0.359 | 0.479 | 0.14x thr null + 0.86x thr 0.05 | 19.62 | 7.70 | 0.676 | 0.08 | 0.554 (46.1) |
| centralized | seq | 0.237 | 0.356 | 0.475 | 0.14x thr null + 0.86x thr 0.02 | 19.58 | 7.69 | 0.677 | 0.08 | 0.551 (46.1) |
| centralized | oracle | 0.259 | 0.388 | 0.463 | 1.00x thr 0.5 | 22.85 | 8.71 | 0.519 | 0.05 | 0.463 (35.6) |
| centralized | oracle_ever | 0.251 | 0.376 | 0.502 | 0.09x thr null + 0.91x thr 0.5 | 20.57 | 7.97 | 0.645 | 0.06 | 0.554 (43.9) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.554 at cost 87.1, independent seq 0.548 at cost 87.6, centralized random 0.556 at cost 87.0, centralized seq 0.548 at cost 87.6

Differences (95% interval):

- @0.75B independent: tactic − random -0.005 [-0.053, +0.042]
- @0.75B independent: bag − random -0.005 [-0.015, +0.008]
- @0.75B independent: seq − random -0.007 [-0.018, +0.005]
- @0.75B independent: oracle − random +0.024 [-0.012, +0.058]
- @0.75B independent: oracle_ever − random +0.013 [+0.001, +0.025]
- @0.75B centralized: tactic − random -0.005 [-0.053, +0.042]
- @0.75B centralized: bag − random -0.005 [-0.016, +0.007]
- @0.75B centralized: seq − random -0.007 [-0.018, +0.005]
- @0.75B centralized: oracle − random +0.024 [-0.012, +0.058]
- @0.75B centralized: oracle_ever − random +0.013 [+0.001, +0.025]
- @0.75B centralized − independent (random) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) -0.000 [-0.000, -0.000]
- @0.75B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @0.75B independent: seq − bag -0.003 [-0.011, +0.004]
- @1.0B independent: tactic − random -0.099 [-0.153, -0.046]
- @1.0B independent: bag − random -0.006 [-0.021, +0.010]
- @1.0B independent: seq − random -0.010 [-0.024, +0.007]
- @1.0B independent: oracle − random -0.022 [-0.065, +0.019]
- @1.0B independent: oracle_ever − random +0.017 [+0.002, +0.034]
- @1.0B centralized: tactic − random -0.099 [-0.154, -0.047]
- @1.0B centralized: bag − random -0.006 [-0.021, +0.010]
- @1.0B centralized: seq − random -0.010 [-0.025, +0.007]
- @1.0B centralized: oracle − random -0.022 [-0.065, +0.019]
- @1.0B centralized: oracle_ever − random +0.017 [+0.002, +0.034]
- @1.0B centralized − independent (random) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) -0.000 [-0.000, -0.000]
- @1.0B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @1.0B independent: seq − bag -0.004 [-0.015, +0.006]
- @B independent random (no information) − best_fixed +0.474 [+0.430, +0.517]

## K3  ({"beta":0.2,"harden_minutes":30.0,"k":3,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.011, E1 18.26, depth 7.36, cost/bundle 39.8 (= B), cost/engaged 0.726; null: P1 0.000, E1 1.55

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.248 | 0.372 | 0.496 | 0.17x thr null + 0.83x thr 0.5 | 19.18 | 7.62 | 0.691 | 0.00 | 0.612 (49.5) |
| independent | tactic | 0.244 | 0.366 | 0.402 | 1.00x thr 0.5 | 21.53 | 8.36 | 0.508 | 0.00 | 0.402 (32.8) |
| independent | bag | 0.246 | 0.369 | 0.491 | 0.20x thr null + 0.80x thr 0.05 | 18.81 | 7.43 | 0.705 | 0.00 | 0.612 (49.5) |
| independent | seq | 0.243 | 0.365 | 0.486 | 0.19x thr null + 0.81x thr 0.02 | 18.93 | 7.48 | 0.700 | 0.00 | 0.601 (49.1) |
| independent | oracle | 0.269 | 0.403 | 0.507 | 1.00x thr 0.5 | 23.52 | 8.85 | 0.531 | 0.00 | 0.507 (37.5) |
| independent | oracle_ever | 0.260 | 0.390 | 0.520 | 0.15x thr null + 0.85x thr 0.5 | 19.94 | 7.74 | 0.665 | 0.00 | 0.612 (46.8) |
| centralized | random | 0.248 | 0.372 | 0.496 | 0.17x thr null + 0.83x thr 0.5 | 19.18 | 7.62 | 0.691 | 0.00 | 0.612 (49.5) |
| centralized | tactic | 0.244 | 0.366 | 0.402 | 1.00x thr 0.5 | 21.53 | 8.36 | 0.508 | 0.00 | 0.402 (32.8) |
| centralized | bag | 0.246 | 0.369 | 0.491 | 0.20x thr null + 0.80x thr 0.05 | 18.81 | 7.43 | 0.705 | 0.00 | 0.612 (49.5) |
| centralized | seq | 0.243 | 0.365 | 0.486 | 0.19x thr null + 0.81x thr 0.02 | 18.93 | 7.48 | 0.700 | 0.00 | 0.601 (49.1) |
| centralized | oracle | 0.269 | 0.403 | 0.507 | 1.00x thr 0.5 | 23.52 | 8.85 | 0.531 | 0.00 | 0.507 (37.5) |
| centralized | oracle_ever | 0.260 | 0.390 | 0.520 | 0.15x thr null + 0.85x thr 0.5 | 19.94 | 7.74 | 0.665 | 0.00 | 0.612 (46.8) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.612 at cost 91.7, independent seq 0.598 at cost 91.2, centralized random 0.612 at cost 91.7, centralized seq 0.598 at cost 91.2

Differences (95% interval):

- @0.75B independent: tactic − random -0.006 [-0.052, +0.038]
- @0.75B independent: bag − random -0.003 [-0.015, +0.011]
- @0.75B independent: seq − random -0.007 [-0.019, +0.006]
- @0.75B independent: oracle − random +0.031 [-0.006, +0.064]
- @0.75B independent: oracle_ever − random +0.018 [+0.005, +0.033]
- @0.75B centralized: tactic − random -0.006 [-0.052, +0.038]
- @0.75B centralized: bag − random -0.003 [-0.015, +0.011]
- @0.75B centralized: seq − random -0.007 [-0.019, +0.006]
- @0.75B centralized: oracle − random +0.031 [-0.006, +0.064]
- @0.75B centralized: oracle_ever − random +0.018 [+0.005, +0.033]
- @0.75B centralized − independent (random) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @0.75B independent: seq − bag -0.004 [-0.014, +0.005]
- @1.0B independent: tactic − random -0.094 [-0.146, -0.044]
- @1.0B independent: bag − random -0.005 [-0.021, +0.014]
- @1.0B independent: seq − random -0.010 [-0.026, +0.008]
- @1.0B independent: oracle − random +0.011 [-0.036, +0.052]
- @1.0B independent: oracle_ever − random +0.024 [+0.007, +0.044]
- @1.0B centralized: tactic − random -0.094 [-0.146, -0.044]
- @1.0B centralized: bag − random -0.005 [-0.021, +0.014]
- @1.0B centralized: seq − random -0.010 [-0.026, +0.008]
- @1.0B centralized: oracle − random +0.011 [-0.036, +0.052]
- @1.0B centralized: oracle_ever − random +0.024 [+0.007, +0.044]
- @1.0B centralized − independent (random) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @1.0B independent: seq − bag -0.005 [-0.018, +0.006]
- @B independent random (no information) − best_fixed +0.485 [+0.440, +0.531]

## harden10  ({"beta":0.2,"harden_minutes":10.0,"k":1,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.011, E1 18.26, depth 7.36, cost/bundle 39.8 (= B), cost/engaged 0.726; null: P1 0.000, E1 1.55

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.255 | 0.383 | 0.449 | 1.00x thr 0.5 | 19.62 | 7.97 | 0.595 | 0.55 | 0.449 (35.0) |
| independent | tactic | 0.249 | 0.342 | 0.342 | 1.00x thr 0.5 | 19.21 | 7.81 | 0.473 | 0.26 | 0.342 (27.3) |
| independent | bag | 0.244 | 0.367 | 0.433 | 1.00x thr 0.02 | 19.39 | 7.85 | 0.605 | 0.53 | 0.433 (35.2) |
| independent | seq | 0.247 | 0.370 | 0.433 | 1.00x thr 0.02 | 19.33 | 7.83 | 0.602 | 0.51 | 0.433 (34.9) |
| independent | oracle | 0.277 | 0.402 | 0.402 | 1.00x thr 0.5 | 20.30 | 8.01 | 0.475 | 0.29 | 0.402 (28.9) |
| independent | oracle_ever | 0.256 | 0.383 | 0.438 | 1.00x thr 0.5 | 19.35 | 7.80 | 0.587 | 0.48 | 0.438 (34.1) |
| centralized | random | 0.254 | 0.381 | 0.446 | 1.00x thr 0.5 | 19.63 | 7.97 | 0.594 | 0.53 | 0.446 (35.0) |
| centralized | tactic | 0.249 | 0.342 | 0.342 | 1.00x thr 0.5 | 19.21 | 7.81 | 0.473 | 0.26 | 0.342 (27.3) |
| centralized | bag | 0.246 | 0.369 | 0.433 | 1.00x thr 0.02 | 19.40 | 7.85 | 0.604 | 0.51 | 0.433 (35.2) |
| centralized | seq | 0.245 | 0.368 | 0.430 | 1.00x thr 0.02 | 19.30 | 7.83 | 0.601 | 0.51 | 0.430 (34.8) |
| centralized | oracle | 0.276 | 0.402 | 0.402 | 1.00x thr 0.5 | 20.36 | 8.02 | 0.475 | 0.29 | 0.402 (29.0) |
| centralized | oracle_ever | 0.257 | 0.385 | 0.444 | 1.00x thr 0.5 | 19.54 | 7.85 | 0.586 | 0.48 | 0.444 (34.3) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.449 at cost 74.2, independent seq 0.435 at cost 73.8, centralized random 0.449 at cost 74.2, centralized seq 0.433 at cost 73.9

Differences (95% interval):

- @0.75B independent: tactic − random -0.041 [-0.083, +0.006]
- @0.75B independent: bag − random -0.016 [-0.035, +0.003]
- @0.75B independent: seq − random -0.013 [-0.032, +0.006]
- @0.75B independent: oracle − random +0.020 [-0.023, +0.059]
- @0.75B independent: oracle_ever − random +0.001 [-0.019, +0.021]
- @0.75B centralized: tactic − random -0.039 [-0.080, +0.008]
- @0.75B centralized: bag − random -0.012 [-0.031, +0.005]
- @0.75B centralized: seq − random -0.013 [-0.031, +0.006]
- @0.75B centralized: oracle − random +0.021 [-0.021, +0.060]
- @0.75B centralized: oracle_ever − random +0.005 [-0.017, +0.025]
- @0.75B centralized − independent (random) -0.002 [-0.007, +0.001]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) +0.002 [-0.009, +0.013]
- @0.75B centralized − independent (seq) -0.002 [-0.010, +0.006]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.002 [-0.003, +0.009]
- @0.75B independent: seq − bag +0.003 [-0.006, +0.013]
- @1.0B independent: tactic − random -0.107 [-0.154, -0.058]
- @1.0B independent: bag − random -0.017 [-0.039, +0.006]
- @1.0B independent: seq − random -0.017 [-0.039, +0.006]
- @1.0B independent: oracle − random -0.047 [-0.093, -0.005]
- @1.0B independent: oracle_ever − random -0.011 [-0.034, +0.013]
- @1.0B centralized: tactic − random -0.105 [-0.150, -0.056]
- @1.0B centralized: bag − random -0.014 [-0.036, +0.006]
- @1.0B centralized: seq − random -0.017 [-0.038, +0.005]
- @1.0B centralized: oracle − random -0.044 [-0.090, -0.003]
- @1.0B centralized: oracle_ever − random -0.003 [-0.028, +0.021]
- @1.0B centralized − independent (random) -0.003 [-0.009, +0.000]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) +0.000 [-0.008, +0.008]
- @1.0B centralized − independent (seq) -0.003 [-0.012, +0.006]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.006 [+0.000, +0.014]
- @1.0B independent: seq − bag +0.000 [-0.010, +0.011]
- @B independent random (no information) − best_fixed +0.438 [+0.395, +0.479]

## harden60  ({"beta":0.2,"harden_minutes":60.0,"k":1,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.011, E1 18.26, depth 7.36, cost/bundle 39.8 (= B), cost/engaged 0.726; null: P1 0.000, E1 1.55

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.183 | 0.275 | 0.306 | 1.00x thr 0.5 | 19.62 | 7.97 | 0.564 | 0.55 | 0.306 (33.2) |
| independent | tactic | 0.174 | 0.223 | 0.223 | 1.00x thr 0.5 | 19.21 | 7.81 | 0.442 | 0.26 | 0.223 (25.5) |
| independent | bag | 0.177 | 0.265 | 0.298 | 1.00x thr 0.02 | 19.39 | 7.85 | 0.576 | 0.53 | 0.298 (33.5) |
| independent | seq | 0.176 | 0.263 | 0.292 | 1.00x thr 0.02 | 19.33 | 7.83 | 0.572 | 0.51 | 0.292 (33.1) |
| independent | oracle | 0.193 | 0.262 | 0.262 | 1.00x thr 0.5 | 20.30 | 8.01 | 0.444 | 0.29 | 0.262 (27.0) |
| independent | oracle_ever | 0.186 | 0.279 | 0.303 | 1.00x thr 0.5 | 19.35 | 7.80 | 0.558 | 0.48 | 0.303 (32.4) |
| centralized | random | 0.183 | 0.275 | 0.306 | 1.00x thr 0.5 | 19.63 | 7.98 | 0.563 | 0.53 | 0.306 (33.2) |
| centralized | tactic | 0.174 | 0.223 | 0.223 | 1.00x thr 0.5 | 19.21 | 7.81 | 0.442 | 0.26 | 0.223 (25.5) |
| centralized | bag | 0.177 | 0.265 | 0.298 | 1.00x thr 0.02 | 19.40 | 7.85 | 0.575 | 0.51 | 0.298 (33.4) |
| centralized | seq | 0.176 | 0.263 | 0.289 | 1.00x thr 0.02 | 19.30 | 7.83 | 0.571 | 0.51 | 0.289 (33.1) |
| centralized | oracle | 0.192 | 0.262 | 0.262 | 1.00x thr 0.5 | 20.36 | 8.02 | 0.444 | 0.29 | 0.262 (27.1) |
| centralized | oracle_ever | 0.187 | 0.280 | 0.306 | 1.00x thr 0.5 | 19.54 | 7.85 | 0.556 | 0.48 | 0.306 (32.6) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.306 at cost 68.7, independent seq 0.295 at cost 68.4, centralized random 0.306 at cost 68.7, centralized seq 0.292 at cost 68.3

Differences (95% interval):

- @0.75B independent: tactic − random -0.051 [-0.088, -0.013]
- @0.75B independent: bag − random -0.009 [-0.025, +0.006]
- @0.75B independent: seq − random -0.011 [-0.044, +0.020]
- @0.75B independent: oracle − random -0.013 [-0.052, +0.024]
- @0.75B independent: oracle_ever − random +0.005 [-0.014, +0.023]
- @0.75B centralized: tactic − random -0.052 [-0.088, -0.013]
- @0.75B centralized: bag − random -0.009 [-0.025, +0.006]
- @0.75B centralized: seq − random -0.011 [-0.045, +0.020]
- @0.75B centralized: oracle − random -0.013 [-0.052, +0.023]
- @0.75B centralized: oracle_ever − random +0.005 [-0.014, +0.024]
- @0.75B centralized − independent (random) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.001 [-0.002, +0.006]
- @0.75B independent: seq − bag -0.002 [-0.035, +0.031]
- @1.0B independent: tactic − random -0.083 [-0.122, -0.041]
- @1.0B independent: bag − random -0.008 [-0.026, +0.009]
- @1.0B independent: seq − random -0.014 [-0.033, +0.005]
- @1.0B independent: oracle − random -0.044 [-0.085, -0.005]
- @1.0B independent: oracle_ever − random -0.003 [-0.023, +0.018]
- @1.0B centralized: tactic − random -0.083 [-0.122, -0.041]
- @1.0B centralized: bag − random -0.008 [-0.026, +0.009]
- @1.0B centralized: seq − random -0.017 [-0.035, +0.000]
- @1.0B centralized: oracle − random -0.044 [-0.085, -0.005]
- @1.0B centralized: oracle_ever − random +0.000 [-0.021, +0.021]
- @1.0B centralized − independent (random) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (seq) -0.003 [-0.009, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.003 [+0.000, +0.009]
- @1.0B independent: seq − bag -0.006 [-0.014, +0.000]
- @B independent random (no information) − best_fixed +0.295 [+0.251, +0.339]

## beta0.4  ({"beta":0.4,"harden_minutes":30.0,"k":1,"pool_cost":0.5,"redirects":true,"release_on_harden":false})

best_fixed: P1 0.006, E1 13.30, depth 6.27, cost/bundle 39.7 (= B), cost/engaged 0.995; null: P1 0.000, E1 1.23

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.222 | 0.289 | 0.289 | 1.00x thr 0.0 | 11.79 | 5.88 | 0.737 | 0.37 | 0.289 (26.1) |
| independent | tactic | 0.192 | 0.196 | 0.196 | 1.00x thr 0.5 | 13.38 | 6.40 | 0.504 | 0.18 | 0.196 (20.2) |
| independent | bag | 0.220 | 0.289 | 0.289 | 1.00x thr 0.02 | 11.86 | 5.89 | 0.734 | 0.37 | 0.289 (26.1) |
| independent | seq | 0.220 | 0.287 | 0.287 | 1.00x thr 0.02 | 11.77 | 5.87 | 0.732 | 0.36 | 0.287 (25.8) |
| independent | oracle | 0.224 | 0.242 | 0.242 | 1.00x thr 0.5 | 13.34 | 6.40 | 0.536 | 0.20 | 0.242 (21.4) |
| independent | oracle_ever | 0.226 | 0.289 | 0.289 | 1.00x thr 0.5 | 12.20 | 5.93 | 0.695 | 0.33 | 0.289 (25.5) |
| centralized | random | 0.221 | 0.287 | 0.287 | 1.00x thr 0.0 | 11.83 | 5.89 | 0.729 | 0.34 | 0.287 (25.9) |
| centralized | tactic | 0.192 | 0.196 | 0.196 | 1.00x thr 0.5 | 13.38 | 6.40 | 0.504 | 0.18 | 0.196 (20.2) |
| centralized | bag | 0.220 | 0.289 | 0.289 | 1.00x thr 0.02 | 11.85 | 5.89 | 0.733 | 0.34 | 0.289 (26.1) |
| centralized | seq | 0.220 | 0.284 | 0.284 | 1.00x thr 0.02 | 11.76 | 5.88 | 0.731 | 0.35 | 0.284 (25.8) |
| centralized | oracle | 0.223 | 0.242 | 0.242 | 1.00x thr 0.5 | 13.40 | 6.41 | 0.536 | 0.19 | 0.242 (21.5) |
| centralized | oracle_ever | 0.226 | 0.292 | 0.292 | 1.00x thr 0.5 | 12.32 | 5.97 | 0.693 | 0.33 | 0.292 (25.6) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.275 at cost 59.7, independent seq 0.273 at cost 59.1, centralized random 0.278 at cost 59.2, centralized seq 0.273 at cost 59.0

Differences (95% interval):

- @0.75B independent: tactic − random -0.094 [-0.137, -0.050]
- @0.75B independent: bag − random +0.000 [+0.000, +0.000]
- @0.75B independent: seq − random -0.003 [-0.009, +0.000]
- @0.75B independent: oracle − random -0.047 [-0.087, -0.008]
- @0.75B independent: oracle_ever − random +0.000 [+0.000, +0.000]
- @0.75B centralized: tactic − random -0.091 [-0.135, -0.045]
- @0.75B centralized: bag − random +0.003 [+0.000, +0.009]
- @0.75B centralized: seq − random -0.003 [-0.012, +0.006]
- @0.75B centralized: oracle − random -0.044 [-0.083, -0.008]
- @0.75B centralized: oracle_ever − random +0.006 [+0.000, +0.014]
- @0.75B centralized − independent (random) -0.003 [-0.009, +0.000]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (seq) -0.003 [-0.009, +0.000]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.003 [+0.000, +0.009]
- @0.75B independent: seq − bag -0.003 [-0.009, +0.000]
- @1.0B independent: tactic − random -0.094 [-0.137, -0.050]
- @1.0B independent: bag − random +0.000 [+0.000, +0.000]
- @1.0B independent: seq − random -0.003 [-0.009, +0.000]
- @1.0B independent: oracle − random -0.047 [-0.087, -0.008]
- @1.0B independent: oracle_ever − random +0.000 [+0.000, +0.000]
- @1.0B centralized: tactic − random -0.091 [-0.135, -0.045]
- @1.0B centralized: bag − random +0.003 [+0.000, +0.009]
- @1.0B centralized: seq − random -0.003 [-0.012, +0.006]
- @1.0B centralized: oracle − random -0.044 [-0.083, -0.008]
- @1.0B centralized: oracle_ever − random +0.006 [+0.000, +0.014]
- @1.0B centralized − independent (random) -0.003 [-0.009, +0.000]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (seq) -0.003 [-0.009, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.003 [+0.000, +0.009]
- @1.0B independent: seq − bag -0.003 [-0.009, +0.000]
- @B independent random (no information) − best_fixed +0.284 [+0.248, +0.322]

## release  ({"beta":0.2,"harden_minutes":30.0,"k":1,"pool_cost":0.5,"redirects":true,"release_on_harden":true})

best_fixed: P1 0.011, E1 18.26, depth 7.36, cost/bundle 39.8 (= B), cost/engaged 0.726; null: P1 0.000, E1 1.55

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.260 | 0.390 | 0.433 | 1.00x thr 0.0 | 18.79 | 7.73 | 0.599 | 0.71 | 0.433 (33.7) |
| independent | tactic | 0.253 | 0.309 | 0.309 | 1.00x thr 0.5 | 18.72 | 7.69 | 0.433 | 0.28 | 0.309 (24.3) |
| independent | bag | 0.264 | 0.395 | 0.430 | 1.00x thr 0.02 | 18.70 | 7.71 | 0.597 | 0.71 | 0.430 (33.5) |
| independent | seq | 0.262 | 0.392 | 0.433 | 1.00x thr 0.02 | 18.69 | 7.75 | 0.590 | 0.65 | 0.433 (33.1) |
| independent | oracle | 0.291 | 0.353 | 0.353 | 1.00x thr 0.5 | 19.13 | 7.81 | 0.419 | 0.33 | 0.353 (24.1) |
| independent | oracle_ever | 0.272 | 0.408 | 0.444 | 1.00x thr 0.5 | 18.71 | 7.69 | 0.577 | 0.59 | 0.444 (32.4) |
| centralized | random | 0.260 | 0.390 | 0.433 | 1.00x thr 0.0 | 18.69 | 7.74 | 0.597 | 0.63 | 0.433 (33.5) |
| centralized | tactic | 0.253 | 0.309 | 0.309 | 1.00x thr 0.5 | 18.72 | 7.69 | 0.433 | 0.28 | 0.309 (24.3) |
| centralized | bag | 0.260 | 0.389 | 0.430 | 1.00x thr 0.02 | 18.75 | 7.73 | 0.593 | 0.64 | 0.430 (33.4) |
| centralized | seq | 0.262 | 0.392 | 0.430 | 1.00x thr 0.02 | 18.86 | 7.79 | 0.585 | 0.62 | 0.430 (33.1) |
| centralized | oracle | 0.291 | 0.353 | 0.353 | 1.00x thr 0.5 | 19.13 | 7.81 | 0.419 | 0.33 | 0.353 (24.1) |
| centralized | oracle_ever | 0.271 | 0.407 | 0.441 | 1.00x thr 0.5 | 18.75 | 7.70 | 0.575 | 0.57 | 0.441 (32.3) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.438 at cost 72.0, independent seq 0.430 at cost 70.6, centralized random 0.435 at cost 71.5, centralized seq 0.427 at cost 70.5

Differences (95% interval):

- @0.75B independent: tactic − random -0.081 [-0.124, -0.037]
- @0.75B independent: bag − random +0.006 [-0.016, +0.028]
- @0.75B independent: seq − random +0.003 [-0.027, +0.032]
- @0.75B independent: oracle − random -0.037 [-0.077, +0.004]
- @0.75B independent: oracle_ever − random +0.019 [+0.004, +0.035]
- @0.75B centralized: tactic − random -0.081 [-0.128, -0.035]
- @0.75B centralized: bag − random -0.000 [-0.019, +0.020]
- @0.75B centralized: seq − random +0.003 [-0.027, +0.034]
- @0.75B centralized: oracle − random -0.037 [-0.076, +0.004]
- @0.75B centralized: oracle_ever − random +0.017 [+0.002, +0.036]
- @0.75B centralized − independent (random) +0.000 [-0.011, +0.010]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) -0.006 [-0.018, +0.005]
- @0.75B centralized − independent (seq) -0.000 [-0.001, +0.000]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) -0.002 [-0.011, +0.006]
- @0.75B independent: seq − bag -0.003 [-0.035, +0.028]
- @1.0B independent: tactic − random -0.124 [-0.172, -0.078]
- @1.0B independent: bag − random -0.003 [-0.012, +0.006]
- @1.0B independent: seq − random +0.000 [-0.014, +0.016]
- @1.0B independent: oracle − random -0.080 [-0.121, -0.038]
- @1.0B independent: oracle_ever − random +0.011 [+0.003, +0.022]
- @1.0B centralized: tactic − random -0.124 [-0.176, -0.074]
- @1.0B centralized: bag − random -0.003 [-0.013, +0.006]
- @1.0B centralized: seq − random -0.003 [-0.021, +0.018]
- @1.0B centralized: oracle − random -0.080 [-0.120, -0.038]
- @1.0B centralized: oracle_ever − random +0.008 [-0.003, +0.021]
- @1.0B centralized − independent (random) +0.000 [-0.014, +0.013]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) +0.000 [-0.011, +0.011]
- @1.0B centralized − independent (seq) -0.003 [-0.009, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) -0.003 [-0.013, +0.006]
- @1.0B independent: seq − bag +0.003 [-0.011, +0.018]
- @B independent random (no information) − best_fixed +0.421 [+0.379, +0.466]

## K3_release  ({"beta":0.2,"harden_minutes":30.0,"k":3,"pool_cost":0.5,"redirects":true,"release_on_harden":true})

best_fixed: P1 0.011, E1 18.26, depth 7.36, cost/bundle 39.8 (= B), cost/engaged 0.726; null: P1 0.000, E1 1.55

| structure | signal | P1 @ 0.5B | P1 @ 0.75B | P1 @ B | mixture at B | E1 @ B | depth @ B | cost/eng @ B | dead ends @ B | max P1 (cost) |
|---|---|---|---|---|---|---|---|---|---|---|
| independent | random | 0.272 | 0.408 | 0.543 | 0.25x thr 0.9 + 0.75x thr 0.7 | 20.85 | 8.38 | 0.636 | 0.00 | 0.612 (47.2) |
| independent | tactic | 0.285 | 0.405 | 0.405 | 1.00x thr 0.5 | 19.99 | 8.05 | 0.471 | 0.00 | 0.405 (28.3) |
| independent | bag | 0.293 | 0.429 | 0.554 | 1.00x thr 0.1 + 0.00x thr 0.07 | 20.62 | 8.26 | 0.643 | 0.00 | 0.612 (47.2) |
| independent | seq | 0.274 | 0.411 | 0.531 | 0.54x thr 0.1 + 0.46x thr 0.02 | 20.99 | 8.32 | 0.632 | 0.00 | 0.601 (46.3) |
| independent | oracle | 0.329 | 0.493 | 0.507 | 1.00x thr 0.5 | 21.50 | 8.45 | 0.476 | 0.00 | 0.507 (30.7) |
| independent | oracle_ever | 0.282 | 0.423 | 0.564 | 0.08x thr null + 0.92x thr 0.5 | 20.22 | 7.99 | 0.656 | 0.00 | 0.612 (43.1) |
| centralized | random | 0.272 | 0.408 | 0.543 | 0.25x thr 0.9 + 0.75x thr 0.7 | 20.85 | 8.38 | 0.636 | 0.00 | 0.612 (47.2) |
| centralized | tactic | 0.285 | 0.405 | 0.405 | 1.00x thr 0.5 | 19.99 | 8.05 | 0.471 | 0.00 | 0.405 (28.3) |
| centralized | bag | 0.293 | 0.429 | 0.554 | 1.00x thr 0.1 + 0.00x thr 0.07 | 20.62 | 8.26 | 0.643 | 0.00 | 0.612 (47.2) |
| centralized | seq | 0.274 | 0.411 | 0.531 | 0.54x thr 0.1 + 0.46x thr 0.02 | 20.99 | 8.32 | 0.632 | 0.00 | 0.601 (46.3) |
| centralized | oracle | 0.329 | 0.493 | 0.507 | 1.00x thr 0.5 | 21.50 | 8.45 | 0.476 | 0.00 | 0.507 (30.7) |
| centralized | oracle_ever | 0.282 | 0.423 | 0.564 | 0.08x thr null + 0.92x thr 0.5 | 20.22 | 7.99 | 0.656 | 0.00 | 0.612 (43.1) |

idle 1 (zones with no observed session answer decoy 1): best P1 independent random 0.612 at cost 89.2, independent seq 0.598 at cost 88.0, centralized random 0.612 at cost 89.2, centralized seq 0.598 at cost 88.0

Differences (95% interval):

- @0.75B independent: tactic − random -0.003 [-0.067, +0.061]
- @0.75B independent: bag − random +0.022 [-0.026, +0.070]
- @0.75B independent: seq − random +0.003 [-0.055, +0.059]
- @0.75B independent: oracle − random +0.085 [+0.023, +0.144]
- @0.75B independent: oracle_ever − random +0.015 [-0.027, +0.059]
- @0.75B centralized: tactic − random -0.003 [-0.067, +0.061]
- @0.75B centralized: bag − random +0.022 [-0.026, +0.070]
- @0.75B centralized: seq − random +0.003 [-0.055, +0.059]
- @0.75B centralized: oracle − random +0.085 [+0.023, +0.144]
- @0.75B centralized: oracle_ever − random +0.015 [-0.027, +0.059]
- @0.75B centralized − independent (random) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @0.75B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @0.75B independent: seq − bag -0.018 [-0.057, +0.022]
- @1.0B independent: tactic − random -0.138 [-0.192, -0.084]
- @1.0B independent: bag − random +0.011 [-0.012, +0.033]
- @1.0B independent: seq − random -0.012 [-0.043, +0.019]
- @1.0B independent: oracle − random -0.036 [-0.088, +0.011]
- @1.0B independent: oracle_ever − random +0.021 [-0.005, +0.049]
- @1.0B centralized: tactic − random -0.138 [-0.192, -0.084]
- @1.0B centralized: bag − random +0.011 [-0.012, +0.033]
- @1.0B centralized: seq − random -0.012 [-0.043, +0.019]
- @1.0B centralized: oracle − random -0.036 [-0.088, +0.011]
- @1.0B centralized: oracle_ever − random +0.021 [-0.005, +0.049]
- @1.0B centralized − independent (random) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (tactic) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (bag) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (seq) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle) +0.000 [+0.000, +0.000]
- @1.0B centralized − independent (oracle_ever) +0.000 [+0.000, +0.000]
- @1.0B independent: seq − bag -0.023 [-0.048, -0.000]
- @B independent random (no information) − best_fixed +0.532 [+0.484, +0.581]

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
