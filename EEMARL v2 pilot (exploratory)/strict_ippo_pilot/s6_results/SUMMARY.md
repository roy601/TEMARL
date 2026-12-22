# MAPPO vs strict IPPO on the original single-attack simulator

S6 validation. Five paired seeds with a -5 goal-loss penalty and +0.20 per new engaged technique during training. Evaluation uses the original reward.
Within a fold both learners use the same local actors, encoder, reward, budget and evaluation draws.
Only the critic's access to global state differs. P1 and exposure are percentages.

| Fold | Learner | E1 | P1 | Depth | Exposure | Cost |
|---|---|---:|---:|---:|---:|---:|
| S6 | MAPPO | 7.257 | 9.67% | 7.733 | 29.33% | 3.872 |
| S6 | IPPO | 8.270 | 15.67% | 8.297 | 33.67% | 4.492 |

## Paired differences (MAPPO minus IPPO)

| Fold | Seed | E1 | P1 (pp) | Depth | Exposure (pp) | Cost |
|---|---:|---:|---:|---:|---:|---:|
| S6 | 0 | -2.200 | -16.67 | -1.150 | -6.67 | -0.977 |
| S6 | 1 | +2.283 | +18.33 | +1.567 | -6.67 | +0.235 |
| S6 | 2 | -2.550 | -13.33 | -1.667 | -10.00 | -1.502 |
| S6 | 3 | -2.617 | -18.33 | -1.850 | +3.33 | -0.922 |
| S6 | 4 | +0.017 | +0.00 | +0.283 | -1.67 | +0.068 |

Selection and reporting use different random draws of the same validation traces. The folds and repeats are not independent attack samples.

S6 uses a different training split. All its validation traces also occur in S2 or S3.
This fixed-reward comparison does not estimate the depth bonus effect on S6.
