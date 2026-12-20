# S3 goal-loss penalty pilot

Exploratory validation only. Twenty fresh cells: penalty 0/5 x MAPPO/IPPO x five seeds. MAPPO uses the completed local+global critic; IPPO uses its original local critic. Actor, world, entropy/cost schedule, budget, E1-first selection and evaluation draws are unchanged. Evaluation always uses the ORIGINAL reward with no goal-loss penalty. No automatic PASS or significance claim.

| Condition | Learner | E1 | P1 | Depth | Exposure | Cost/bundle | Joint protection |
|---|---|---|---|---|---|---|---|
| control | allpos_MAPPO | 8.8825 | 0.2682 | 9.0724 | 0.2094 | 7.9718 | 0.0137 |
| control | allpos_IPPO | 8.8584 | 0.2722 | 9.0355 | 0.1998 | 9.4521 | 0.0129 |
| goal_loss | allpos_MAPPO | 9.0320 | 0.3522 | 9.3702 | 0.2145 | 8.7027 | 0.0635 |
| goal_loss | allpos_IPPO | 8.8608 | 0.3447 | 9.0245 | 0.2292 | 10.0560 | 0.0671 |

## Penalty 5 minus 0: allpos_MAPPO

| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |
|---|---|---|
| E1 | +0.1494 | -0.1912 / -0.1539 / +0.1147 / +0.0745 / +0.9029 |
| P1 | +0.0839 | +0.0529 / +0.0294 / +0.0608 / +0.1059 / +0.1706 |
| depth | +0.2978 | -0.2510 / +0.3186 / +0.2490 / +0.3382 / +0.8343 |
| exposed | +0.0051 | -0.0461 / -0.0127 / +0.0402 / +0.0088 / +0.0353 |
| cost_per_bundle | +0.7309 | +3.0339 / -1.1398 / -0.1406 / +0.7304 / +1.1706 |
| joint_protection | +0.0498 | +0.0000 / +0.0176 / +0.0569 / +0.0451 / +0.1294 |

## Penalty 5 minus 0: allpos_IPPO

| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |
|---|---|---|
| E1 | +0.0024 | -0.0784 / -0.7863 / -0.2196 / +0.8735 / +0.2225 |
| P1 | +0.0725 | +0.0088 / -0.0833 / +0.1392 / +0.1255 / +0.1725 |
| depth | -0.0110 | -1.0108 / -1.0853 / +0.1529 / +0.8814 / +1.0069 |
| exposed | +0.0294 | +0.0353 / +0.0147 / +0.0294 / +0.0392 / +0.0284 |
| cost_per_bundle | +0.6039 | +4.9820 / +1.3222 / -0.8994 / -2.8200 / +0.4347 |
| joint_protection | +0.0541 | +0.0039 / -0.0353 / +0.0824 / +0.0902 / +0.1294 |

## Difference in penalty effects: MAPPO minus IPPO

| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |
|---|---|---|
| E1 | +0.1471 | -0.1127 / +0.6324 / +0.3343 / -0.7990 / +0.6804 |
| P1 | +0.0114 | +0.0441 / +0.1127 / -0.0784 / -0.0196 / -0.0020 |
| depth | +0.3088 | +0.7598 / +1.4039 / +0.0961 / -0.5431 / -0.1725 |
| exposed | -0.0243 | -0.0814 / -0.0275 / +0.0108 / -0.0304 / +0.0069 |
| cost_per_bundle | +0.1270 | -1.9480 / -2.4620 / +0.7588 / +3.5504 / +0.7359 |
| joint_protection | -0.0043 | -0.0039 / +0.0529 / -0.0255 / -0.0451 / -0.0000 |

## Training reward accounting

| Condition | Learner | Seed | Goal losses | Penalty total | Base reward | Shaped reward |
|---|---|---|---|---|---|---|
| control | allpos_MAPPO | 0 | 40079 | 0.0 | 319926.260 | 319926.260 |
| control | allpos_MAPPO | 1 | 39645 | 0.0 | 327406.476 | 327406.476 |
| control | allpos_MAPPO | 2 | 40334 | 0.0 | 319646.308 | 319646.308 |
| control | allpos_MAPPO | 3 | 40418 | 0.0 | 317878.529 | 317878.529 |
| control | allpos_MAPPO | 4 | 39907 | 0.0 | 309250.751 | 309250.751 |
| control | allpos_IPPO | 0 | 39766 | 0.0 | 326799.343 | 326799.343 |
| control | allpos_IPPO | 1 | 40655 | 0.0 | 317101.681 | 317101.681 |
| control | allpos_IPPO | 2 | 41375 | 0.0 | 306364.651 | 306364.651 |
| control | allpos_IPPO | 3 | 40271 | 0.0 | 313980.147 | 313980.147 |
| control | allpos_IPPO | 4 | 40939 | 0.0 | 314755.367 | 314755.367 |
| goal_loss | allpos_MAPPO | 0 | 37359 | 186795.0 | 300559.863 | 113764.863 |
| goal_loss | allpos_MAPPO | 1 | 37707 | 188535.0 | 298001.887 | 109466.887 |
| goal_loss | allpos_MAPPO | 2 | 39351 | 196755.0 | 293588.625 | 96833.625 |
| goal_loss | allpos_MAPPO | 3 | 38358 | 191790.0 | 282888.167 | 91098.167 |
| goal_loss | allpos_MAPPO | 4 | 37911 | 189555.0 | 290797.464 | 101242.464 |
| goal_loss | allpos_IPPO | 0 | 37160 | 185800.0 | 302593.171 | 116793.171 |
| goal_loss | allpos_IPPO | 1 | 37856 | 189280.0 | 305875.630 | 116595.630 |
| goal_loss | allpos_IPPO | 2 | 39473 | 197365.0 | 299740.700 | 102375.700 |
| goal_loss | allpos_IPPO | 3 | 37878 | 189390.0 | 290364.674 | 100974.674 |
| goal_loss | allpos_IPPO | 4 | 38135 | 190675.0 | 302232.634 | 111557.634 |

P1/exposure/joint protection are fractions; E1/depth are per stream and cost per bundle. Training reward totals include the cost curriculum; shaped returns across different penalties are not performance comparisons. Only eligible streams newly reaching their objective receive a training penalty, once each. This is one predeclared penalty magnitude, not a dose search. Selection and reporting reuse S3 validation attacks; repeated draws are not independent attacks. Training may change E1, exposure, cost and protection together. Communication is not tested.
