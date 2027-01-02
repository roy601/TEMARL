# KYPO deployable-headroom gate (frozen CL-D1.0 single-attack world)

kt_headroom 1.0 (2027-01-02). World: frozen CL-D1.0 single-attack (no goal, no P1). Folds: K1, K2, K3, K4, K5; 265 pooled test episodes (each run tested once).

The ladder and the policies are the frozen CL-D1.0 ones (baselines_cmd), run unchanged on the KYPO runs. No training. The world has no attacker goal, so there is no P1 here (a separate trace-grounded goal step).

## Headroom (pooled test split)

| metric | floor (best_fixed, deployable) | ceiling (clairvoyant_coord, privileged) | headroom | coordination value | verdict |
|---|---|---|---|---|---|
| dwell | 16.657 | 26.762 | 10.106 | 12.675 | HEADROOM |
| depth | 4.675 | 6.170 | 1.494 | 1.426 | HEADROOM |

**Gate: HEADROOM exists on dwell, depth** (dwell = engaged commands per attack).

## All policies (pooled test split)

| policy | dwell | depth | exposed | lure_chains | dead_ends | decoys_deployed |
|---|---|---|---|---|---|---|
| null | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.0 |
| static_best | 6.589 | 3.404 | 0.687 | 0.219 | 0.000 | 318.5 |
| random | 4.845 | 3.325 | 0.525 | 0.245 | 0.008 | 265.4 |
| best_fixed | 16.657 | 4.675 | 0.608 | 0.000 | 0.000 | 159.2 |
| reactive | 10.917 | 4.264 | 0.751 | 0.000 | 2.294 | 48.0 |
| clairvoyant_local | 14.087 | 4.743 | 0.909 | 0.000 | 2.766 | 48.8 |
| clairvoyant_coord | 26.762 | 6.170 | 0.555 | 4.887 | 0.000 | 39.6 |

## Per fold (headroom on dwell)

| fold | val runs | test runs | best_fixed joint | floor | ceiling | headroom |
|---|---|---|---|---|---|---|
| K1 | 54 | 54 | [1, 1, 0, 0] | 18.519 | 28.481 | 9.963 |
| K2 | 53 | 54 | [1, 1, 0, 0] | 15.222 | 21.111 | 5.889 |
| K3 | 52 | 53 | [1, 1, 0, 0] | 17.981 | 28.528 | 10.547 |
| K4 | 52 | 52 | [1, 1, 0, 0] | 14.288 | 26.096 | 11.808 |
| K5 | 54 | 52 | [1, 1, 0, 0] | 17.231 | 29.712 | 12.481 |
