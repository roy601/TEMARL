# S6 matched goal-loss versus goal-loss plus depth

Five paired seeds. The simulator already rewards engagement and novel techniques. Both conditions use a -5 goal-loss penalty. The combined condition adds +0.20 per newly engaged distinct technique. Evaluation uses the original reward.

| Training condition | Learner | E1 | P1 | Depth | Exposure | Cost |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| goal_loss | MAPPO | 6.767 | 6.00% | 7.453 | 28.00% | 3.645 |
| goal_loss | IPPO | 6.710 | 5.00% | 7.303 | 30.67% | 3.626 |
| goal_loss_depth | MAPPO | 7.257 | 9.67% | 7.733 | 29.33% | 3.872 |
| goal_loss_depth | IPPO | 8.270 | 15.67% | 8.297 | 33.67% | 4.492 |

## Paired depth-bonus effect (combined minus goal loss only)

| Learner | Seed | ΔE1 | ΔP1 (pp) | ΔDepth | ΔExposure (pp) | ΔCost |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| MAPPO | 0 | +0.300 | +0.00 | +0.367 | +0.00 | +0.342 |
| MAPPO | 1 | +2.500 | +18.33 | +1.650 | -3.33 | +0.985 |
| MAPPO | 2 | -0.400 | +0.00 | +0.050 | -1.67 | -0.385 |
| MAPPO | 3 | -2.683 | -20.00 | -2.500 | +6.67 | -1.115 |
| MAPPO | 4 | +2.733 | +20.00 | +1.833 | +5.00 | +1.312 |
| MAPPO | Mean | +0.490 | +3.67 | +0.280 | +1.33 | +0.228 |
| IPPO | 0 | +0.050 | +0.00 | -0.150 | +0.00 | +0.192 |
| IPPO | 1 | +0.150 | +0.00 | +0.133 | -3.33 | +0.263 |
| IPPO | 2 | +2.583 | +13.33 | +2.050 | +8.33 | +1.780 |
| IPPO | 3 | +2.433 | +20.00 | +1.383 | +1.67 | +0.802 |
| IPPO | 4 | +2.583 | +20.00 | +1.550 | +8.33 | +1.292 |
| IPPO | Mean | +1.560 | +10.67 | +0.993 | +3.00 | +0.866 |

The comparison reuses the same validation traces and evaluation draws. Results are descriptive across these seeds and traces.
