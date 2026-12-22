# S6 checkpoint selection with a cost cap and engagement floors

Selection cap 3.90, E1 minimum 6.0, depth minimum 7.0. Reporting uses 60 fresh draws per trace on the same validation traces.

Summary means use the same 1/5 seeds across learners and rules. Infeasible cells are shown in the per-seed table.

| Rule | Learner | Feasible | E1 | P1 | Depth | Actual cost |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| cost_only | MAPPO | 5/5 | 6.661 | 2.22% | 7.183 | 3.508 |
| cost_only | Independent IPPO | 5/5 | 7.200 | 18.89% | 8.511 | 3.945 |
| cost_and_floors | MAPPO | 4/5 | 6.661 | 2.22% | 7.183 | 3.508 |
| cost_and_floors | Independent IPPO | 2/5 | 7.200 | 18.89% | 8.511 | 3.945 |

| Seed | Learner | Rule | Update | E1 | P1 | Depth | Actual cost | Reporting constraints breached |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 0 | MAPPO | cost_only | 100 | 6.628 | 0.00% | 7.806 | 3.294 | None |
| 0 | MAPPO | cost_and_floors | 100 | 6.628 | 0.00% | 7.806 | 3.294 | None |
| 0 | Independent IPPO | cost_only | 250 | 6.278 | 1.67% | 7.544 | 3.135 | None |
| 0 | Independent IPPO | cost_and_floors | Infeasible | — | — | — | — | — |
| 1 | MAPPO | cost_only | 125 | 6.472 | 16.11% | 8.017 | 3.372 | None |
| 1 | MAPPO | cost_and_floors | 125 | 6.472 | 16.11% | 8.017 | 3.372 | None |
| 1 | Independent IPPO | cost_only | 25 | 5.017 | 0.56% | 7.339 | 2.681 | None |
| 1 | Independent IPPO | cost_and_floors | Infeasible | — | — | — | — | — |
| 2 | MAPPO | cost_only | 175 | 5.789 | 2.78% | 6.683 | 3.323 | None |
| 2 | MAPPO | cost_and_floors | Infeasible | — | — | — | — | — |
| 2 | Independent IPPO | cost_only | 225 | 8.333 | 21.11% | 8.550 | 3.835 | None |
| 2 | Independent IPPO | cost_and_floors | 225 | 8.333 | 21.11% | 8.550 | 3.835 | None |
| 3 | MAPPO | cost_only | 175 | 6.661 | 2.22% | 7.183 | 3.508 | None |
| 3 | MAPPO | cost_and_floors | 175 | 6.661 | 2.22% | 7.183 | 3.508 | None |
| 3 | Independent IPPO | cost_only | 75 | 7.200 | 18.89% | 8.511 | 3.945 | cost |
| 3 | Independent IPPO | cost_and_floors | 75 | 7.200 | 18.89% | 8.511 | 3.945 | cost |
| 4 | MAPPO | cost_only | 75 | 6.233 | 21.11% | 7.656 | 2.943 | None |
| 4 | MAPPO | cost_and_floors | 75 | 6.233 | 21.11% | 7.656 | 2.943 | None |
| 4 | Independent IPPO | cost_only | 25 | 4.461 | 0.00% | 6.350 | 2.251 | None |
| 4 | Independent IPPO | cost_and_floors | Infeasible | — | — | — | — | — |

MAPPO uses the archived parameter-shared actors and centralized critic at training time. IPPO trains four independent local policies and critics from scratch with four separate actor optimizers, critic optimizers, and normalization states. Both use the same frozen encoder and team reward. Both checkpoint pools were rescored on this machine on identical selection draws before evaluation. This comparison changes parameter sharing as well as critic inputs. S6 uses one fold and reused validation traces.
