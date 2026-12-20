# S2/S6 goal-loss transfer pilot

Exploratory validation; two synthetic concurrent streams, penalty 0/5, five seeds per fold. Evaluation uses original reward. MAPPO local/global critic; IPPO local critic. Same E1-first selection, entropy/cost schedule and processed-command budget as S3. No significance or automatic PASS claim.

| Fold | Condition | Learner | E1 | P1 | Depth | Exposure | Cost/bundle | Joint protection |
|---|---|---|---|---|---|---|---|---|
| S2 | control | allpos_MAPPO | 10.5625 | 0.2592 | 10.2175 | 0.3108 | 10.7091 | 0.0306 |
| S2 | control | allpos_IPPO | 10.9033 | 0.2616 | 10.2594 | 0.3157 | 10.6804 | 0.0255 |
| S2 | goal_loss | allpos_MAPPO | 10.6829 | 0.2716 | 10.2086 | 0.3318 | 10.5624 | 0.0365 |
| S2 | goal_loss | allpos_IPPO | 10.7006 | 0.2704 | 9.7939 | 0.3120 | 11.0304 | 0.0400 |

## S2: penalty 5 minus 0, allpos_MAPPO

| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |
|---|---|---|
| E1 | +0.1204 | +1.0431 / +0.1853 / +0.4833 / -0.8657 / -0.2441 |
| P1 | +0.0124 | +0.0510 / +0.0176 / +0.0049 / -0.0108 / -0.0010 |
| depth | -0.0088 | +0.4392 / +0.5716 / +0.0284 / -0.4245 / -0.6588 |
| exposed | +0.0210 | +0.0324 / -0.0186 / +0.0333 / +0.0490 / +0.0088 |
| cost_per_bundle | -0.1468 | +0.3686 / -0.1512 / -2.1420 / +0.5451 / +0.6455 |
| joint_protection | +0.0059 | +0.0235 / +0.0020 / +0.0059 / +0.0020 / -0.0039 |

## S2: penalty 5 minus 0, allpos_IPPO

| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |
|---|---|---|
| E1 | -0.2027 | -0.7725 / -0.1716 / +0.4529 / -0.9304 / +0.4078 |
| P1 | +0.0088 | -0.0784 / -0.0059 / +0.0676 / +0.0157 / +0.0451 |
| depth | -0.4655 | -2.1657 / -0.7098 / +0.6294 / -0.5324 / +0.4510 |
| exposed | -0.0037 | +0.0059 / -0.0216 / -0.0480 / +0.0216 / +0.0235 |
| cost_per_bundle | +0.3501 | +3.0486 / -0.5959 / -1.3331 / +0.4292 / +0.2016 |
| joint_protection | +0.0145 | -0.0176 / +0.0000 / +0.0431 / +0.0196 / +0.0275 |
| S6 | control | allpos_MAPPO | 10.7951 | 0.4059 | 11.5808 | 0.3241 | 8.3503 | 0.1235 |
| S6 | control | allpos_IPPO | 10.6716 | 0.3804 | 11.4251 | 0.2961 | 8.7241 | 0.1102 |
| S6 | goal_loss | allpos_MAPPO | 10.6914 | 0.4553 | 11.4545 | 0.3316 | 7.3368 | 0.1729 |
| S6 | goal_loss | allpos_IPPO | 11.0329 | 0.4635 | 11.5188 | 0.3155 | 8.1087 | 0.1745 |

## S6: penalty 5 minus 0, allpos_MAPPO

| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |
|---|---|---|
| E1 | -0.1037 | +0.1235 / -0.3863 / +0.1833 / -0.3755 / -0.0637 |
| P1 | +0.0494 | +0.1098 / +0.0235 / +0.0431 / +0.0059 / +0.0647 |
| depth | -0.1263 | -0.1137 / -0.6569 / +0.3088 / -0.1559 / -0.0137 |
| exposed | +0.0075 | +0.0794 / +0.0235 / -0.0206 / -0.0127 / -0.0324 |
| cost_per_bundle | -1.0135 | -3.5886 / -0.7782 / -0.2622 / +0.1971 / -0.6355 |
| joint_protection | +0.0494 | +0.1039 / +0.0098 / +0.0373 / +0.0020 / +0.0941 |

## S6: penalty 5 minus 0, allpos_IPPO

| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |
|---|---|---|
| E1 | +0.3614 | +1.4127 / +0.0020 / +0.0500 / +0.5000 / -0.1578 |
| P1 | +0.0831 | +0.2304 / +0.0363 / +0.0382 / +0.0422 / +0.0686 |
| depth | +0.0937 | +0.7775 / -0.0510 / +0.0500 / +0.4333 / -0.7412 |
| exposed | +0.0194 | +0.0892 / -0.0441 / -0.0059 / +0.0108 / +0.0471 |
| cost_per_bundle | -0.6153 | -5.1333 / +1.9263 / -0.5194 / -0.0014 / +0.6512 |
| joint_protection | +0.0643 | +0.1275 / +0.0314 / +0.0373 / +0.0353 / +0.0902 |

## Training reward ledger

| Fold | Condition | Learner | Seed | Losses | Penalty | Base reward | Shaped reward |
|---|---|---|---|---|---|---|---|
| S2 | control | allpos_MAPPO | 0 | 41031 | 0.0 | 315403.683 | 315403.683 |
| S2 | control | allpos_MAPPO | 1 | 41743 | 0.0 | 325888.400 | 325888.400 |
| S2 | control | allpos_MAPPO | 2 | 41352 | 0.0 | 295390.492 | 295390.492 |
| S2 | control | allpos_MAPPO | 3 | 41595 | 0.0 | 303959.159 | 303959.159 |
| S2 | control | allpos_MAPPO | 4 | 39994 | 0.0 | 331387.772 | 331387.772 |
| S2 | control | allpos_IPPO | 0 | 40660 | 0.0 | 318854.134 | 318854.134 |
| S2 | control | allpos_IPPO | 1 | 41260 | 0.0 | 317953.483 | 317953.483 |
| S2 | control | allpos_IPPO | 2 | 40215 | 0.0 | 301577.960 | 301577.960 |
| S2 | control | allpos_IPPO | 3 | 40822 | 0.0 | 313494.351 | 313494.351 |
| S2 | control | allpos_IPPO | 4 | 41289 | 0.0 | 316977.504 | 316977.504 |
| S2 | goal_loss | allpos_MAPPO | 0 | 39069 | 195345.0 | 304237.744 | 108892.744 |
| S2 | goal_loss | allpos_MAPPO | 1 | 39769 | 198845.0 | 287362.677 | 88517.677 |
| S2 | goal_loss | allpos_MAPPO | 2 | 40498 | 202490.0 | 280534.522 | 78044.522 |
| S2 | goal_loss | allpos_MAPPO | 3 | 40036 | 200180.0 | 282545.975 | 82365.975 |
| S2 | goal_loss | allpos_MAPPO | 4 | 40142 | 200710.0 | 294307.889 | 93597.889 |
| S2 | goal_loss | allpos_IPPO | 0 | 38546 | 192730.0 | 316611.562 | 123881.562 |
| S2 | goal_loss | allpos_IPPO | 1 | 38858 | 194290.0 | 315982.400 | 121692.400 |
| S2 | goal_loss | allpos_IPPO | 2 | 39838 | 199190.0 | 302144.954 | 102954.954 |
| S2 | goal_loss | allpos_IPPO | 3 | 39634 | 198170.0 | 313100.657 | 114930.657 |
| S2 | goal_loss | allpos_IPPO | 4 | 40159 | 200795.0 | 284242.523 | 83447.523 |
| S6 | control | allpos_MAPPO | 0 | 41306 | 0.0 | 364942.611 | 364942.611 |
| S6 | control | allpos_MAPPO | 1 | 42748 | 0.0 | 356962.354 | 356962.354 |
| S6 | control | allpos_MAPPO | 2 | 42388 | 0.0 | 365009.981 | 365009.981 |
| S6 | control | allpos_MAPPO | 3 | 43055 | 0.0 | 359104.574 | 359104.574 |
| S6 | control | allpos_MAPPO | 4 | 43079 | 0.0 | 354278.717 | 354278.717 |
| S6 | control | allpos_IPPO | 0 | 41603 | 0.0 | 365498.137 | 365498.137 |
| S6 | control | allpos_IPPO | 1 | 40763 | 0.0 | 371566.108 | 371566.108 |
| S6 | control | allpos_IPPO | 2 | 42866 | 0.0 | 353473.607 | 353473.607 |
| S6 | control | allpos_IPPO | 3 | 43127 | 0.0 | 356346.320 | 356346.320 |
| S6 | control | allpos_IPPO | 4 | 42967 | 0.0 | 360640.370 | 360640.370 |
| S6 | goal_loss | allpos_MAPPO | 0 | 40016 | 200080.0 | 328057.279 | 127977.279 |
| S6 | goal_loss | allpos_MAPPO | 1 | 39043 | 195215.0 | 346421.865 | 151206.865 |
| S6 | goal_loss | allpos_MAPPO | 2 | 42757 | 213785.0 | 326362.412 | 112577.412 |
| S6 | goal_loss | allpos_MAPPO | 3 | 42617 | 213085.0 | 339335.837 | 126250.837 |
| S6 | goal_loss | allpos_MAPPO | 4 | 40854 | 204270.0 | 318150.716 | 113880.716 |
| S6 | goal_loss | allpos_IPPO | 0 | 39564 | 197820.0 | 339408.930 | 141588.930 |
| S6 | goal_loss | allpos_IPPO | 1 | 41194 | 205970.0 | 319600.766 | 113630.766 |
| S6 | goal_loss | allpos_IPPO | 2 | 39367 | 196835.0 | 332964.654 | 136129.654 |
| S6 | goal_loss | allpos_IPPO | 3 | 39753 | 198765.0 | 353208.856 | 154443.856 |
| S6 | goal_loss | allpos_IPPO | 4 | 39568 | 197840.0 | 337686.941 | 139846.941 |

P1/exposure/joint are fractions; E1/depth per stream, cost per bundle. All seeds and both folds are reported separately. Repeated draws and shared attack pairs are not independent attacks. Validation is reused for checkpoint selection and reporting; this is not an untouched final test. Training reward totals across penalty conditions are not performance comparisons. Communication is not tested.
