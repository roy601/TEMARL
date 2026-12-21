# S6 matched-cost checkpoint pilot

The same training reward and checkpoint candidates are used for both limits. A cap applies to mean cost on selection draws. Reporting draws can exceed it.

Means below use the same 5/5 seeds with feasible selections for both learners at both limits.

| Selection | Learner | Feasible (all seeds) | Reporting cost over cap (all feasible) | E1 | P1 | Depth | Cost |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| e1_first | MAPPO | 5/5 | — | 7.257 | 9.67% | 7.733 | 3.872 |
| e1_first | IPPO | 5/5 | — | 8.270 | 15.67% | 8.297 | 4.492 |
| cost_3_90 | MAPPO | 5/5 | 0/5 | 6.380 | 10.00% | 7.487 | 3.353 |
| cost_3_90 | IPPO | 5/5 | 1/5 | 6.090 | 5.67% | 7.357 | 3.185 |
| cost_4_30 | MAPPO | 5/5 | 0/5 | 6.673 | 10.00% | 7.513 | 3.471 |
| cost_4_30 | IPPO | 5/5 | 1/5 | 7.623 | 13.00% | 7.967 | 4.050 |

## Checkpoint and reporting metrics by seed

| Seed | Learner | Selection | Update | Selection cost | E1 | P1 | Depth | Reporting cost |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | MAPPO | e1_first | 100 | 3.327 | 5.917 | 0.00% | 7.150 | 3.268 |
| 0 | MAPPO | cost_3_90 | 100 | 3.327 | 5.917 | 0.00% | 7.150 | 3.268 |
| 0 | MAPPO | cost_4_30 | 100 | 3.327 | 5.917 | 0.00% | 7.150 | 3.268 |
| 0 | IPPO | e1_first | 250 | 4.170 | 8.117 | 16.67% | 8.300 | 4.245 |
| 0 | IPPO | cost_3_90 | 50 | 2.172 | 4.200 | 0.00% | 6.717 | 2.092 |
| 0 | IPPO | cost_4_30 | 250 | 4.170 | 8.117 | 16.67% | 8.300 | 4.245 |
| 1 | MAPPO | e1_first | 225 | 4.500 | 8.617 | 20.00% | 8.500 | 4.380 |
| 1 | MAPPO | cost_3_90 | 125 | 3.610 | 6.650 | 20.00% | 8.200 | 3.495 |
| 1 | MAPPO | cost_4_30 | 150 | 4.218 | 8.117 | 20.00% | 8.333 | 4.087 |
| 1 | IPPO | e1_first | 225 | 4.138 | 6.333 | 1.67% | 6.933 | 4.145 |
| 1 | IPPO | cost_3_90 | 250 | 3.828 | 6.350 | 1.67% | 6.933 | 3.835 |
| 1 | IPPO | cost_4_30 | 225 | 4.138 | 6.333 | 1.67% | 6.933 | 4.145 |
| 2 | MAPPO | e1_first | 150 | 3.228 | 5.883 | 1.67% | 7.267 | 3.295 |
| 2 | MAPPO | cost_3_90 | 175 | 3.242 | 5.950 | 1.67% | 7.283 | 3.348 |
| 2 | MAPPO | cost_4_30 | 175 | 3.242 | 5.950 | 1.67% | 7.283 | 3.348 |
| 2 | IPPO | e1_first | 150 | 4.887 | 8.433 | 15.00% | 8.933 | 4.797 |
| 2 | IPPO | cost_3_90 | 200 | 3.878 | 8.000 | 15.00% | 8.450 | 3.918 |
| 2 | IPPO | cost_4_30 | 200 | 3.878 | 8.000 | 15.00% | 8.450 | 3.918 |
| 3 | MAPPO | e1_first | 175 | 3.570 | 6.933 | 5.00% | 6.983 | 3.602 |
| 3 | MAPPO | cost_3_90 | 175 | 3.570 | 6.933 | 5.00% | 6.983 | 3.602 |
| 3 | MAPPO | cost_4_30 | 175 | 3.570 | 6.933 | 5.00% | 6.983 | 3.602 |
| 3 | IPPO | e1_first | 200 | 4.310 | 9.550 | 23.33% | 8.833 | 4.523 |
| 3 | IPPO | cost_3_90 | 50 | 2.563 | 5.750 | 3.33% | 7.367 | 2.598 |
| 3 | IPPO | cost_4_30 | 225 | 4.287 | 9.517 | 23.33% | 8.833 | 4.460 |
| 4 | MAPPO | e1_first | 250 | 4.857 | 8.933 | 21.67% | 8.767 | 4.817 |
| 4 | MAPPO | cost_3_90 | 75 | 3.020 | 6.450 | 23.33% | 7.817 | 3.050 |
| 4 | MAPPO | cost_4_30 | 75 | 3.020 | 6.450 | 23.33% | 7.817 | 3.050 |
| 4 | IPPO | e1_first | 150 | 4.687 | 8.917 | 21.67% | 8.483 | 4.748 |
| 4 | IPPO | cost_3_90 | 100 | 3.482 | 6.150 | 8.33% | 7.317 | 3.482 |
| 4 | IPPO | cost_4_30 | 100 | 3.482 | 6.150 | 8.33% | 7.317 | 3.482 |

The paired settings reuse the same validation traces. Reporting draws were never used to choose a checkpoint. A higher cap permits different checkpoints but does not alter training.
