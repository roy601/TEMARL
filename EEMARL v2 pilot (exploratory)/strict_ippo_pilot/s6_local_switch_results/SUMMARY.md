# S6 local-history high_persona switching

The rule switches a proposed high_environment to high_persona only when the same agent sighted activity in the preceding tick, executed high_environment, and did not engage it. Both arms use the same frozen policy, episode draws, and simulator arbitration.

The 3.90 cap is a gate on measured mean episode cost. All runs are shown, including over-cap results. The simulator keeps its original per-tick high-response budget.

| Seed | Policy | E1 | P1 | Depth | Actual cost | Within cap |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 0 | original | 6.520 | 0.83% | 7.533 | 3.322 | yes |
| 0 | switched | 6.392 | 0.83% | 7.392 | 3.307 | yes |
| 1 | original | 6.792 | 19.00% | 8.253 | 3.503 | yes |
| 1 | switched | 6.897 | 19.17% | 8.317 | 3.532 | yes |
| 2 | original | 5.843 | 1.83% | 6.953 | 3.337 | yes |
| 2 | switched | 5.793 | 1.83% | 6.883 | 3.275 | yes |
| 3 | original | 6.992 | 3.00% | 7.225 | 3.627 | yes |
| 3 | switched | 6.933 | 3.00% | 7.202 | 3.667 | yes |
| 4 | original | 5.893 | 18.67% | 7.603 | 2.876 | yes |
| 4 | switched | 5.860 | 18.67% | 7.603 | 2.876 | yes |
| Mean | original | 6.408 | 8.67% | 7.514 | 3.333 | yes |
| Mean | switched | 6.375 | 8.70% | 7.479 | 3.331 | yes |

| Seed | Switched episodes | Total switches | Protection gained | Protection lost | ΔP1 (pp) | ΔCost |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 163 | 177 | 0 | 0 | +0.00 | -0.015 |
| 1 | 234 | 301 | 1 | 0 | +0.17 | +0.029 |
| 2 | 242 | 283 | 0 | 0 | +0.00 | -0.062 |
| 3 | 124 | 138 | 0 | 0 | +0.00 | +0.039 |
| 4 | 94 | 96 | 0 | 0 | +0.00 | +0.000 |

The fixed rule is exploratory. Draws match the earlier S6 replay and reuse its validation traces.
