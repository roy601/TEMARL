# S6 paired checkpoint-selection pilot

Exploratory validation. Ten training trajectories, two selected policies per trajectory. Penalty 5 and training settings unchanged. Selection E1 floor does not guarantee final E1.

| Learner | Selection | E1 | P1 | Depth | Exposure | Cost/bundle | Joint protection |
|---|---|---|---|---|---|---|---|
| allpos_MAPPO | e1_first | 10.6914 | 0.4553 | 11.4545 | 0.3316 | 7.3368 | 0.1729 |
| allpos_MAPPO | p1_floor | 10.4916 | 0.4480 | 11.3514 | 0.3408 | 7.2706 | 0.1690 |

## P1-floor minus E1-first: allpos_MAPPO

| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |
|---|---|---|
| E1 | -0.1998 | +0.0000 / +0.0000 / -0.7333 / +0.0000 / -0.2657 |
| P1 | -0.0073 | +0.0000 / +0.0000 / -0.0471 / +0.0000 / +0.0108 |
| depth | -0.1031 | +0.0000 / +0.0000 / -0.4127 / +0.0000 / -0.1029 |
| exposed | +0.0092 | +0.0000 / +0.0000 / +0.0461 / +0.0000 / +0.0000 |
| cost_per_bundle | -0.0662 | +0.0000 / +0.0000 / -0.5029 / +0.0000 / +0.1722 |
| joint_protection | -0.0039 | +0.0000 / +0.0000 / -0.0235 / +0.0000 / +0.0039 |
| allpos_IPPO | e1_first | 11.0329 | 0.4635 | 11.5188 | 0.3155 | 8.1087 | 0.1745 |
| allpos_IPPO | p1_floor | 10.7161 | 0.4447 | 11.3037 | 0.3308 | 7.9736 | 0.1537 |

## P1-floor minus E1-first: allpos_IPPO

| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |
|---|---|---|
| E1 | -0.3169 | +0.0000 / -0.4824 / -1.1020 / +0.0000 / +0.0000 |
| P1 | -0.0188 | +0.0000 / -0.0510 / -0.0431 / +0.0000 / +0.0000 |
| depth | -0.2151 | +0.0000 / -0.1324 / -0.9431 / +0.0000 / +0.0000 |
| exposed | +0.0153 | +0.0000 / +0.0343 / +0.0422 / +0.0000 / +0.0000 |
| cost_per_bundle | -0.1352 | +0.0000 / -0.6833 / +0.0075 / +0.0000 / +0.0000 |
| joint_protection | -0.0208 | +0.0000 / -0.0569 / -0.0471 / +0.0000 / +0.0000 |

## Selection and final E1 floor audit

| Learner | Seed | E1-first update | P1-floor update | Final E1 >= 95% of E1-first |
|---|---|---|---|---|
| allpos_MAPPO | 0 | 100 | 100 | True |
| allpos_MAPPO | 1 | 167 | 167 | True |
| allpos_MAPPO | 2 | 167 | 150 | False |
| allpos_MAPPO | 3 | 133 | 133 | True |
| allpos_MAPPO | 4 | 150 | 167 | True |
| allpos_IPPO | 0 | 100 | 100 | True |
| allpos_IPPO | 1 | 166 | 133 | True |
| allpos_IPPO | 2 | 167 | 134 | False |
| allpos_IPPO | 3 | 167 | 167 | True |
| allpos_IPPO | 4 | 150 | 150 | True |

No significance, automatic PASS or superiority claim. Same validation attacks select/report; repeats are not independent attacks. No new communication or reward tested. All candidate weights retained.
