# S6 alternative defensive response replay

For each saved MAPPO policy, replace the response at the first eligible goal-zone command where an executed high response failed and the honeypot was still unexposed. Each arm shares the baseline state, draws, and other agents' proposals at that decision. After the single edit, the unchanged policy controls the rest of the episode.

## All replay episodes

| Seed | Response | Target episodes | P1 | ΔP1 (pp) | E1 | ΔE1 | Depth | ΔDepth | Cost | ΔCost |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | baseline | 143 | 1.83% | +0.00 | 5.843 | +0.000 | 6.953 | +0.000 | 3.337 | +0.000 |
| 2 | ordinary | 143 | 1.83% | +0.00 | 5.843 | +0.000 | 6.953 | +0.000 | 3.218 | -0.119 |
| 2 | low_network | 143 | 1.83% | +0.00 | 5.843 | +0.000 | 6.953 | +0.000 | 3.242 | -0.095 |
| 2 | high_environment | 143 | 1.83% | +0.00 | 5.843 | +0.000 | 6.953 | +0.000 | 3.337 | +0.000 |
| 2 | lure_credential | 143 | 1.83% | +0.00 | 5.843 | +0.000 | 6.953 | +0.000 | 3.242 | -0.095 |
| 2 | lure_file | 143 | 1.83% | +0.00 | 5.843 | +0.000 | 6.953 | +0.000 | 3.242 | -0.095 |
| 2 | high_persona | 143 | 7.50% | +5.67 | 6.730 | +0.887 | 7.312 | +0.358 | 3.678 | +0.341 |
| 3 | baseline | 207 | 3.00% | +0.00 | 6.992 | +0.000 | 7.225 | +0.000 | 3.627 | +0.000 |
| 3 | ordinary | 207 | 3.00% | +0.00 | 6.992 | +0.000 | 7.225 | +0.000 | 3.455 | -0.172 |
| 3 | low_network | 207 | 3.00% | +0.00 | 6.992 | +0.000 | 7.225 | +0.000 | 3.489 | -0.138 |
| 3 | high_environment | 207 | 3.00% | +0.00 | 6.992 | +0.000 | 7.225 | +0.000 | 3.627 | +0.000 |
| 3 | lure_credential | 207 | 3.00% | +0.00 | 6.992 | +0.000 | 7.225 | +0.000 | 3.489 | -0.138 |
| 3 | lure_file | 207 | 3.00% | +0.00 | 7.103 | +0.112 | 7.393 | +0.168 | 3.491 | -0.136 |
| 3 | high_persona | 207 | 8.83% | +5.83 | 7.970 | +0.978 | 7.737 | +0.512 | 3.994 | +0.366 |

## Intervention episodes only

| Seed | Response | Changed actions | Engaged at edit | Denied at edit | Protection gained | Protection lost | P1 | E1 | Depth | Cost |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | baseline | — | 0 | 0 | — | — | 0.00% | 7.867 | 13.056 | 3.981 |
| 2 | ordinary | 143 | 0 | 0 | 0 | 0 | 0.00% | 7.867 | 13.056 | 3.481 |
| 2 | low_network | 143 | 0 | 0 | 0 | 0 | 0.00% | 7.867 | 13.056 | 3.581 |
| 2 | high_environment | 0 | 0 | 0 | 0 | 0 | 0.00% | 7.867 | 13.056 | 3.981 |
| 2 | lure_credential | 143 | 0 | 0 | 0 | 0 | 0.00% | 7.867 | 13.056 | 3.581 |
| 2 | lure_file | 143 | 0 | 0 | 0 | 0 | 0.00% | 7.867 | 13.056 | 3.581 |
| 2 | high_persona | 143 | 125 | 0 | 34 | 0 | 23.78% | 11.587 | 14.559 | 5.411 |
| 3 | baseline | — | 0 | 0 | — | — | 0.00% | 9.667 | 11.010 | 5.170 |
| 3 | ordinary | 207 | 0 | 0 | 0 | 0 | 0.00% | 9.667 | 11.010 | 4.670 |
| 3 | low_network | 207 | 0 | 0 | 0 | 0 | 0.00% | 9.667 | 11.010 | 4.770 |
| 3 | high_environment | 0 | 0 | 0 | 0 | 0 | 0.00% | 9.667 | 11.010 | 5.170 |
| 3 | lure_credential | 207 | 0 | 0 | 0 | 0 | 0.00% | 9.667 | 11.010 | 4.770 |
| 3 | lure_file | 207 | 63 | 0 | 0 | 0 | 0.00% | 9.990 | 11.498 | 4.775 |
| 3 | high_persona | 207 | 172 | 0 | 35 | 0 | 16.91% | 12.502 | 12.493 | 6.232 |

This is a retrospective simulator diagnostic conditioned on baseline failures. It does not estimate the performance of a policy that can identify those moments online. Cost is measured after replay and may exceed the earlier checkpoint-selection cap. Draws reuse the S6 validation traces.
