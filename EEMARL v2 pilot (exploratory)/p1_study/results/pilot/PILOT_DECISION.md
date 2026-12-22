# Step 5 pilot decision (development data: select runs of MF1 and MF4, seeds 100-102)

Base MAPPO_CF: mean P1 0.395, mean E1 11.10 (240 fresh select bundles per cell).
Rule (PROTOCOL step 5, written before the pilot): mean dP1 >= 0.02, mean E1 >= 0.95 x base, dP1 > 0 in >= 4 of 6 pairs; largest mean dP1, ties within 0.005 -> earlier in MAPPO_CF_P, MAPPO_CF_G, MAPPO_CF_L65, MAPPO_CF_L60, MAPPO_CF_L55, MAPPO_CF_GP.

| variant | mean dP1 | pairs dP1 > 0 | mean E1 | E1 ratio | qualifies |
|---|---|---|---|---|---|
| MAPPO_CF_G | -0.009 | 2/6 | 10.99 | 0.991 | no |
| MAPPO_CF_P | +0.007 | 5/6 | 11.07 | 0.998 | no |
| MAPPO_CF_GP | -0.003 | 3/6 | 11.07 | 0.998 | no |
| MAPPO_CF_L65 | -0.008 | 2/6 | 10.87 | 0.980 | no |
| MAPPO_CF_L60 | +0.000 | 3/6 | 10.83 | 0.976 | no |
| MAPPO_CF_L55 | -0.002 | 1/6 | 10.75 | 0.969 | no |

**No variant qualifies: the main run is not recommended.**

Per cell (score bundles; select = the 120 checkpoint bundles):

| cell | P1 | E1 | select P1 | select E1 | best update | final penalty |
|---|---|---|---|---|---|---|
| MAPPO_CF/MF1/s100 | 0.467 | 11.16 | 0.508 | 11.32 | 119 | 5.00 |
| MAPPO_CF/MF1/s101 | 0.417 | 10.71 | 0.461 | 10.95 | 102 | 5.00 |
| MAPPO_CF/MF1/s102 | 0.362 | 10.94 | 0.411 | 10.76 | 153 | 5.00 |
| MAPPO_CF/MF4/s100 | 0.429 | 11.72 | 0.425 | 10.84 | 17 | 5.00 |
| MAPPO_CF/MF4/s101 | 0.372 | 11.27 | 0.408 | 11.72 | 119 | 5.00 |
| MAPPO_CF/MF4/s102 | 0.325 | 10.78 | 0.347 | 11.21 | 34 | 5.00 |
| MAPPO_CF_G/MF1/s100 | 0.478 | 11.15 | 0.506 | 11.32 | 85 | 5.00 |
| MAPPO_CF_G/MF1/s101 | 0.404 | 10.39 | 0.472 | 10.76 | 51 | 5.00 |
| MAPPO_CF_G/MF1/s102 | 0.361 | 11.13 | 0.403 | 10.99 | 119 | 5.00 |
| MAPPO_CF_G/MF4/s100 | 0.388 | 11.76 | 0.403 | 11.14 | 136 | 5.00 |
| MAPPO_CF_G/MF4/s101 | 0.383 | 11.19 | 0.428 | 11.95 | 51 | 5.00 |
| MAPPO_CF_G/MF4/s102 | 0.301 | 10.34 | 0.350 | 10.84 | 17 | 5.00 |
| MAPPO_CF_GP/MF1/s100 | 0.469 | 11.03 | 0.494 | 11.17 | 85 | 5.00 |
| MAPPO_CF_GP/MF1/s101 | 0.400 | 10.32 | 0.478 | 10.66 | 68 | 5.00 |
| MAPPO_CF_GP/MF1/s102 | 0.365 | 11.28 | 0.403 | 11.02 | 153 | 5.00 |
| MAPPO_CF_GP/MF4/s100 | 0.425 | 12.08 | 0.442 | 11.39 | 34 | 5.00 |
| MAPPO_CF_GP/MF4/s101 | 0.379 | 11.26 | 0.403 | 11.68 | 136 | 5.00 |
| MAPPO_CF_GP/MF4/s102 | 0.314 | 10.47 | 0.369 | 11.08 | 17 | 5.00 |
| MAPPO_CF_L55/MF1/s100 | 0.456 | 10.33 | 0.519 | 10.66 | 51 | 29.44 |
| MAPPO_CF_L55/MF1/s101 | 0.411 | 9.97 | 0.469 | 10.39 | 85 | 29.56 |
| MAPPO_CF_L55/MF1/s102 | 0.356 | 10.66 | 0.419 | 10.45 | 136 | 30.21 |
| MAPPO_CF_L55/MF4/s100 | 0.407 | 11.64 | 0.436 | 10.70 | 68 | 36.83 |
| MAPPO_CF_L55/MF4/s101 | 0.411 | 11.11 | 0.450 | 12.02 | 34 | 36.31 |
| MAPPO_CF_L55/MF4/s102 | 0.319 | 10.81 | 0.344 | 11.28 | 34 | 35.68 |
| MAPPO_CF_L60/MF1/s100 | 0.475 | 11.53 | 0.511 | 11.56 | 136 | 13.22 |
| MAPPO_CF_L60/MF1/s101 | 0.401 | 10.26 | 0.467 | 10.57 | 85 | 12.45 |
| MAPPO_CF_L60/MF1/s102 | 0.364 | 10.73 | 0.406 | 10.51 | 102 | 12.37 |
| MAPPO_CF_L60/MF4/s100 | 0.422 | 11.36 | 0.439 | 10.63 | 17 | 19.24 |
| MAPPO_CF_L60/MF4/s101 | 0.400 | 10.95 | 0.442 | 11.97 | 34 | 21.09 |
| MAPPO_CF_L60/MF4/s102 | 0.311 | 10.14 | 0.361 | 10.73 | 17 | 19.26 |
| MAPPO_CF_L65/MF1/s100 | 0.467 | 10.90 | 0.500 | 11.10 | 85 | 0.00 |
| MAPPO_CF_L65/MF1/s101 | 0.411 | 10.44 | 0.478 | 10.82 | 85 | 0.00 |
| MAPPO_CF_L65/MF1/s102 | 0.361 | 11.17 | 0.397 | 11.03 | 153 | 0.00 |
| MAPPO_CF_L65/MF4/s100 | 0.350 | 11.70 | 0.408 | 11.26 | 153 | 3.12 |
| MAPPO_CF_L65/MF4/s101 | 0.411 | 10.71 | 0.431 | 11.53 | 34 | 3.17 |
| MAPPO_CF_L65/MF4/s102 | 0.326 | 10.31 | 0.394 | 11.02 | 17 | 2.87 |
| MAPPO_CF_P/MF1/s100 | 0.479 | 10.97 | 0.506 | 11.18 | 102 | 5.00 |
| MAPPO_CF_P/MF1/s101 | 0.401 | 10.23 | 0.472 | 10.68 | 68 | 5.00 |
| MAPPO_CF_P/MF1/s102 | 0.367 | 11.15 | 0.400 | 10.92 | 153 | 5.00 |
| MAPPO_CF_P/MF4/s100 | 0.432 | 11.68 | 0.422 | 10.84 | 34 | 5.00 |
| MAPPO_CF_P/MF4/s101 | 0.408 | 11.23 | 0.433 | 11.94 | 51 | 5.00 |
| MAPPO_CF_P/MF4/s102 | 0.328 | 11.17 | 0.383 | 11.90 | 34 | 5.00 |
