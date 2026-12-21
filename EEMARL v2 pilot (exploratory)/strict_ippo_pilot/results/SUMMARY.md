# MAPPO vs strict IPPO on the original single-attack simulator

Exploratory validation. Four agents, K=2, two folds, five paired seeds per fold.
Within a fold both learners use the same local actors, encoder, reward, budget and evaluation draws.
Only the critic's access to global state differs. P1 and exposure are percentages.

| Fold | Learner | E1 | P1 | Depth | Exposure | Cost |
|---|---|---:|---:|---:|---:|---:|
| S2 | MAPPO | 7.557 | 1.33% | 6.820 | 28.00% | 4.131 |
| S2 | IPPO | 7.347 | 8.67% | 7.013 | 32.33% | 4.064 |
| S3 | MAPPO | 7.330 | 12.33% | 7.053 | 24.67% | 3.699 |
| S3 | IPPO | 7.187 | 10.33% | 7.080 | 20.67% | 3.490 |
| Overall | MAPPO | 7.443 | 6.83% | 6.937 | 26.33% | 3.915 |
| Overall | IPPO | 7.267 | 9.50% | 7.047 | 26.50% | 3.777 |

## Paired differences (MAPPO minus IPPO)

| Fold | Seed | E1 | P1 (pp) | Depth | Exposure (pp) | Cost |
|---|---:|---:|---:|---:|---:|---:|
| S2 | 0 | +0.083 | +0.00 | +0.400 | +0.00 | -0.150 |
| S2 | 1 | -1.800 | -16.67 | -1.383 | -6.67 | -0.965 |
| S2 | 2 | +0.567 | +0.00 | +0.250 | +1.67 | +0.483 |
| S2 | 3 | -2.700 | -20.00 | -1.700 | -3.33 | -1.525 |
| S2 | 4 | +4.900 | +0.00 | +1.467 | -13.33 | +2.495 |
| S3 | 0 | +2.183 | +16.67 | +1.017 | +3.33 | +1.103 |
| S3 | 1 | -2.550 | -16.67 | -1.883 | +8.33 | -1.118 |
| S3 | 2 | -0.783 | -6.67 | -0.850 | -5.00 | -0.518 |
| S3 | 3 | -0.167 | -3.33 | +0.600 | +1.67 | +0.510 |
| S3 | 4 | +2.033 | +20.00 | +0.983 | +11.67 | +1.067 |

Selection and reporting use different random draws of the same validation traces. The folds and repeats are not independent attack samples.
