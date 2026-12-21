# S2/S3 delayed communication pilot

Exploratory validation. Fixed raw broadcast, learned receiver; self-information capacity control. Forty fresh training cells; unchanged natural workload and goal-loss objective. Not a learned sender protocol.

| Fold | Mode | Learner | E1 | P1 | Depth | Exposure | Cost/bundle | Joint protection |
|---|---|---|---|---|---|---|---|---|
| S2 | self | allpos_MAPPO | 10.6361 | 0.2939 | 10.2843 | 0.3445 | 10.3877 | 0.0573 |
| S2 | self | allpos_IPPO | 10.8390 | 0.2863 | 10.1176 | 0.3349 | 10.9971 | 0.0443 |
| S2 | peer | allpos_MAPPO | 10.7231 | 0.3039 | 10.4004 | 0.3284 | 10.6176 | 0.0475 |
| S2 | peer | allpos_IPPO | 10.9425 | 0.2796 | 10.3075 | 0.3171 | 10.2544 | 0.0427 |

## Peer minus self: S2/allpos_MAPPO

| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |
|---|---|---|
| E1 | +0.0871 | -0.3294 / +1.2284 / +0.1990 / -0.3990 / -0.2637 |
| P1 | +0.0100 | +0.0284 / +0.0010 / +0.0598 / -0.0088 / -0.0304 |
| depth | +0.1161 | +0.2882 / +0.4500 / +0.6765 / -0.2657 / -0.5686 |
| exposed | -0.0161 | +0.0049 / -0.0353 / -0.0078 / +0.0118 / -0.0539 |
| cost_per_bundle | +0.2299 | +0.6214 / +2.4794 / -4.3020 / +2.9984 / -0.6478 |
| joint_protection | -0.0098 | -0.0078 / +0.0059 / +0.0078 / -0.0196 / -0.0353 |

## Peer minus self: S2/allpos_IPPO

| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |
|---|---|---|
| E1 | +0.1035 | +0.1824 / +0.2118 / +0.1069 / -0.0020 / +0.0186 |
| P1 | -0.0067 | -0.0176 / -0.0147 / +0.0127 / -0.0098 / -0.0039 |
| depth | +0.1898 | +0.6304 / -0.0863 / +0.0069 / -0.0206 / +0.4186 |
| exposed | -0.0178 | -0.0176 / -0.0529 / -0.0137 / +0.0167 / -0.0216 |
| cost_per_bundle | -0.7427 | -2.2410 / -0.0198 / +0.6437 / -1.5404 / -0.5563 |
| joint_protection | -0.0016 | -0.0039 / -0.0039 / +0.0078 / +0.0078 / -0.0157 |
| S3 | self | allpos_MAPPO | 8.4865 | 0.2727 | 8.4904 | 0.2173 | 12.0795 | 0.0200 |
| S3 | self | allpos_IPPO | 9.1820 | 0.3398 | 9.3980 | 0.2296 | 8.8147 | 0.0596 |
| S3 | peer | allpos_MAPPO | 9.1806 | 0.3790 | 9.2012 | 0.2190 | 9.2881 | 0.0780 |
| S3 | peer | allpos_IPPO | 9.3822 | 0.3863 | 9.4686 | 0.2106 | 8.8724 | 0.0882 |

## Peer minus self: S3/allpos_MAPPO

| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |
|---|---|---|
| E1 | +0.6941 | -0.2853 / +0.0637 / +0.3461 / +1.1441 / +2.2020 |
| P1 | +0.1063 | +0.0000 / -0.0157 / +0.1676 / +0.1520 / +0.2275 |
| depth | +0.7108 | -0.6706 / -0.0706 / +0.9510 / +0.7922 / +2.5520 |
| exposed | +0.0018 | -0.0059 / -0.0373 / +0.0363 / +0.0696 / -0.0539 |
| cost_per_bundle | -2.7915 | -1.6935 / -0.1796 / -5.0271 / +0.2449 / -7.3020 |
| joint_protection | +0.0580 | +0.0000 / -0.0078 / +0.0569 / +0.0765 / +0.1647 |

## Peer minus self: S3/allpos_IPPO

| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |
|---|---|---|
| E1 | +0.2002 | -0.4363 / -0.1029 / +0.7020 / +0.5667 / +0.2716 |
| P1 | +0.0465 | -0.0118 / -0.0108 / +0.1814 / +0.0000 / +0.0735 |
| depth | +0.0706 | -1.0696 / +0.0206 / +0.8049 / +0.1353 / +0.4618 |
| exposed | -0.0190 | -0.0794 / -0.0088 / +0.0049 / +0.0000 / -0.0118 |
| cost_per_bundle | +0.0578 | +1.6188 / -0.4090 / -0.4761 / -0.0437 / -0.4012 |
| joint_protection | +0.0286 | -0.0176 / -0.0137 / +0.0765 / -0.0059 / +0.1039 |

Zero-message minus normal evaluation differences and actor parameter counts are in summary.json. Both modes have identical actor size and critic information. Message interventions establish dependence only, not timing causality. Full per-cell primary/sensitivity and episode data remain in result files. Selection/reporting reuse attacks, draws are dependent; no significance or superiority claim.
