# KYPO deployable-headroom gate (frozen CL-D1.0 single-attack world)

kt_headroom 1.0 (2027-01-02). World: frozen CL-D1.0 single-attack on CASINOLIMIT runs (comparator for KYPO). Folds: F1, F2, F3, F4, F5; 101 pooled test episodes (each run tested once).

The ladder and the policies are the frozen CL-D1.0 ones (baselines_cmd), run unchanged on the KYPO runs. No training. The world has no attacker goal, so there is no P1 here (a separate trace-grounded goal step).

## Headroom (pooled test split)

| metric | floor (best_fixed, deployable) | ceiling (clairvoyant_coord, privileged) | headroom | coordination value | verdict |
|---|---|---|---|---|---|
| dwell | 18.436 | 31.069 | 12.634 | 9.703 | HEADROOM |
| depth | 6.960 | 10.347 | 3.386 | 1.604 | HEADROOM |

**Gate: HEADROOM exists on dwell, depth** (dwell = engaged commands per attack).

## All policies (pooled test split)

| policy | dwell | depth | exposed | lure_chains | dead_ends | decoys_deployed |
|---|---|---|---|---|---|---|
| null | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.0 |
| static_best | 7.168 | 4.673 | 0.752 | 0.000 | 0.000 | 323.3 |
| random | 4.950 | 3.762 | 0.644 | 0.327 | 0.040 | 267.9 |
| best_fixed | 18.436 | 6.960 | 0.535 | 0.000 | 0.000 | 161.6 |
| reactive | 16.980 | 6.970 | 0.703 | 0.000 | 1.149 | 79.8 |
| clairvoyant_local | 21.366 | 8.743 | 0.713 | 0.000 | 1.624 | 80.8 |
| clairvoyant_coord | 31.069 | 10.347 | 0.574 | 3.752 | 0.000 | 39.8 |

## Per fold (headroom on dwell)

| fold | val runs | test runs | best_fixed joint | floor | ceiling | headroom |
|---|---|---|---|---|---|---|
| F1 | 20 | 21 | [1, 0, 1, 0] | 19.429 | 36.333 | 16.905 |
| F2 | 20 | 20 | [1, 0, 1, 0] | 13.800 | 24.900 | 11.100 |
| F3 | 20 | 20 | [1, 1, 0, 0] | 16.150 | 25.150 | 9.000 |
| F4 | 20 | 20 | [1, 0, 1, 0] | 22.200 | 33.600 | 11.400 |
| F5 | 21 | 20 | [1, 0, 1, 0] | 20.550 | 35.100 | 14.550 |
