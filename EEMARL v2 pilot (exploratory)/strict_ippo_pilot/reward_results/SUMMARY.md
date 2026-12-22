# Matched single-attack goal-loss and depth pilot

Exploratory validation on S2 and S3, five paired seeds per fold. Evaluation uses the original reward.
All conditions use the same restricted actor inputs and the same E1-first checkpoint selection.

| Fold | Learner | Training reward | E1 | P1 | Depth | Exposure | Cost |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| S2 | MAPPO | control | 7.377 | 1.33% | 6.607 | 30.00% | 4.106 |
| S2 | MAPPO | goal_loss | 7.333 | 1.67% | 6.630 | 29.67% | 4.000 |
| S2 | MAPPO | goal_loss_depth | 10.560 | 22.00% | 9.210 | 35.00% | 5.633 |
| S2 | IPPO | control | 7.417 | 1.67% | 6.707 | 29.00% | 4.067 |
| S2 | IPPO | goal_loss | 9.443 | 15.33% | 8.133 | 34.67% | 5.098 |
| S2 | IPPO | goal_loss_depth | 9.863 | 18.33% | 8.537 | 34.67% | 5.493 |
| S3 | MAPPO | control | 6.413 | 5.33% | 6.747 | 20.33% | 3.078 |
| S3 | MAPPO | goal_loss | 7.237 | 13.67% | 7.010 | 20.33% | 3.434 |
| S3 | MAPPO | goal_loss_depth | 7.840 | 15.67% | 7.683 | 23.33% | 3.945 |
| S3 | IPPO | control | 6.437 | 6.00% | 6.530 | 19.33% | 3.144 |
| S3 | IPPO | goal_loss | 8.923 | 22.67% | 8.107 | 22.67% | 4.456 |
| S3 | IPPO | goal_loss_depth | 7.607 | 15.00% | 7.643 | 26.00% | 3.765 |
| Overall | MAPPO | control | 6.895 | 3.33% | 6.677 | 25.17% | 3.592 |
| Overall | MAPPO | goal_loss | 7.285 | 7.67% | 6.820 | 25.00% | 3.717 |
| Overall | MAPPO | goal_loss_depth | 9.200 | 18.83% | 8.447 | 29.17% | 4.789 |
| Overall | IPPO | control | 6.927 | 3.83% | 6.618 | 24.17% | 3.606 |
| Overall | IPPO | goal_loss | 9.183 | 19.00% | 8.120 | 28.67% | 4.777 |
| Overall | IPPO | goal_loss_depth | 8.735 | 16.67% | 8.090 | 30.33% | 4.629 |

## Paired changes

| Fold | Seed | Learner | Contrast | ΔE1 | ΔP1 (pp) | ΔDepth | ΔCost |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: |
| S2 | 0 | MAPPO | goal_loss minus control | -0.400 | +0.00 | -0.017 | -0.462 |
| S2 | 0 | MAPPO | goal_loss_depth minus goal_loss | +3.683 | +18.33 | +2.283 | +1.977 |
| S2 | 0 | IPPO | goal_loss minus control | +3.217 | +20.00 | +2.017 | +1.485 |
| S2 | 0 | IPPO | goal_loss_depth minus goal_loss | +0.967 | +0.00 | +0.483 | +1.138 |
| S2 | 1 | MAPPO | goal_loss minus control | +0.317 | +0.00 | +0.350 | +0.193 |
| S2 | 1 | MAPPO | goal_loss_depth minus goal_loss | +2.683 | +18.33 | +2.617 | +0.785 |
| S2 | 1 | IPPO | goal_loss minus control | +0.000 | +0.00 | +0.033 | +0.140 |
| S2 | 1 | IPPO | goal_loss_depth minus goal_loss | -0.900 | +0.00 | -0.083 | -0.593 |
| S2 | 2 | MAPPO | goal_loss minus control | +0.150 | +0.00 | +0.150 | +0.125 |
| S2 | 2 | MAPPO | goal_loss_depth minus goal_loss | +0.067 | +0.00 | +0.000 | +0.230 |
| S2 | 2 | IPPO | goal_loss minus control | +2.517 | +16.67 | +1.433 | +0.987 |
| S2 | 2 | IPPO | goal_loss_depth minus goal_loss | -2.750 | -16.67 | -1.500 | -1.047 |
| S2 | 3 | MAPPO | goal_loss minus control | +0.000 | +0.00 | -0.117 | -0.032 |
| S2 | 3 | MAPPO | goal_loss_depth minus goal_loss | +4.283 | +28.33 | +3.433 | +2.242 |
| S2 | 3 | IPPO | goal_loss minus control | +4.200 | +31.67 | +3.483 | +2.502 |
| S2 | 3 | IPPO | goal_loss_depth minus goal_loss | +0.050 | -3.33 | -0.333 | +0.197 |
| S2 | 4 | MAPPO | goal_loss minus control | -0.283 | +1.67 | -0.250 | -0.355 |
| S2 | 4 | MAPPO | goal_loss_depth minus goal_loss | +5.417 | +36.67 | +4.567 | +2.930 |
| S2 | 4 | IPPO | goal_loss minus control | +0.200 | +0.00 | +0.167 | +0.042 |
| S2 | 4 | IPPO | goal_loss_depth minus goal_loss | +4.733 | +35.00 | +3.450 | +2.277 |
| S3 | 0 | MAPPO | goal_loss minus control | +0.800 | +5.00 | +0.383 | +0.558 |
| S3 | 0 | MAPPO | goal_loss_depth minus goal_loss | -1.350 | -13.33 | -0.400 | -0.433 |
| S3 | 0 | IPPO | goal_loss minus control | +4.650 | +31.67 | +2.650 | +2.445 |
| S3 | 0 | IPPO | goal_loss_depth minus goal_loss | -2.033 | -15.00 | -1.350 | -1.092 |
| S3 | 1 | MAPPO | goal_loss minus control | +2.950 | +30.00 | +1.950 | +1.200 |
| S3 | 1 | MAPPO | goal_loss_depth minus goal_loss | +1.383 | +1.67 | +1.333 | +1.125 |
| S3 | 1 | IPPO | goal_loss minus control | +2.383 | +18.33 | +1.717 | +1.217 |
| S3 | 1 | IPPO | goal_loss_depth minus goal_loss | -2.100 | -16.67 | -0.983 | -1.013 |
| S3 | 2 | MAPPO | goal_loss minus control | -0.033 | +1.67 | +0.083 | -0.047 |
| S3 | 2 | MAPPO | goal_loss_depth minus goal_loss | +2.700 | +18.33 | +1.567 | +1.377 |
| S3 | 2 | IPPO | goal_loss minus control | +2.850 | +15.00 | +1.933 | +1.795 |
| S3 | 2 | IPPO | goal_loss_depth minus goal_loss | -0.467 | +0.00 | +0.000 | -0.310 |
| S3 | 3 | MAPPO | goal_loss minus control | +0.433 | +3.33 | -0.583 | +0.130 |
| S3 | 3 | MAPPO | goal_loss_depth minus goal_loss | -0.383 | -3.33 | +0.667 | -0.170 |
| S3 | 3 | IPPO | goal_loss minus control | +2.767 | +18.33 | +2.067 | +1.147 |
| S3 | 3 | IPPO | goal_loss_depth minus goal_loss | -5.950 | -41.67 | -2.967 | -3.182 |
| S3 | 4 | MAPPO | goal_loss minus control | -0.033 | +1.67 | -0.517 | -0.060 |
| S3 | 4 | MAPPO | goal_loss_depth minus goal_loss | +0.667 | +6.67 | +0.200 | +0.657 |
| S3 | 4 | IPPO | goal_loss minus control | -0.217 | +0.00 | -0.483 | -0.042 |
| S3 | 4 | IPPO | goal_loss_depth minus goal_loss | +3.967 | +35.00 | +2.983 | +2.140 |

The second contrast measures the added depth incentive conditional on goal-loss shaping.
Repeated draws use the same underlying validation traces. These are descriptive results.
