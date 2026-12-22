# S2/S3 simultaneous defender comparison

Two streams start at tick 0 and share one high-response slot. Both actors receive only agent-local observations and histories. Results are exploratory validation on reused traces.

| Scope | Learner | E1 | P1 | Depth | Joint protection | Actual cost per bundle | Overlap |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| S2 | MAPPO | 8.897 | 17.33% | 8.307 | 1.33% | 8.068 | 62.80% |
| S2 | Independent IPPO | 10.057 | 30.33% | 9.070 | 6.00% | 9.491 | 63.18% |
| S3 | MAPPO | 8.093 | 26.00% | 8.787 | 0.67% | 7.745 | 56.89% |
| S3 | Independent IPPO | 8.253 | 24.00% | 8.820 | 1.33% | 8.437 | 58.06% |
| Overall | MAPPO | 8.495 | 21.67% | 8.547 | 1.00% | 7.906 | 59.84% |
| Overall | Independent IPPO | 9.155 | 27.17% | 8.945 | 3.67% | 8.964 | 60.62% |

| Fold | Seed | MAPPO − IPPO E1 | MAPPO − IPPO P1 (pp) | MAPPO commands | IPPO commands |
| --- | ---: | ---: | ---: | ---: | ---: |
| S2 | 0 | +0.967 | +3.33 | 1024000 | 1024000 |
| S2 | 1 | -2.617 | -20.00 | 1024000 | 1024000 |
| S2 | 2 | -1.750 | -18.33 | 1024000 | 1024000 |
| S2 | 3 | -1.317 | -18.33 | 1024000 | 1024000 |
| S2 | 4 | -1.083 | -11.67 | 1024000 | 1024000 |
| S3 | 0 | -0.367 | +8.33 | 1024000 | 1024000 |
| S3 | 1 | -0.550 | -1.67 | 1024000 | 1024000 |
| S3 | 2 | -0.017 | +6.67 | 1024000 | 1024000 |
| S3 | 3 | +0.617 | +0.00 | 1024000 | 1024000 |
| S3 | 4 | -0.483 | -3.33 | 1024000 | 1024000 |

An atomic simulator tick may process two commands. Both arms stop within one command of the same ceiling. The comparison varies policy sharing and critic information. Completed cells are reused on rerun. An interrupted cell starts again.
