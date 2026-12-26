# CAGE-inspired CAM-LDS exploratory pilot

Two development folds, three seeds per arm. Select attacks reused with fresh draws. No held-out attack-family or superiority claim. Cost includes executed responses, preparation and messages. All four actors are separate in every arm. Only central critics receive global physical state. CF arms use extra simulator branches, counted separately.

| Fold | Arm | E1 | P1 | Depth | Joint protection | Cost/bundle | Service availability |
|---|---|---:|---:|---:|---:|---:|---:|
| MF1 | MAPPO | 2.4926 | 0.0046 | 4.3764 | 0.0000 | 6.7062 | 0.7968 |
| MF1 | MAPPO_CF | 2.1731 | 0.0046 | 4.3620 | 0.0000 | 5.7503 | 0.7968 |
| MF1 | independent_IPPO | 2.5273 | 0.0046 | 4.4051 | 0.0000 | 6.9209 | 0.7968 |
| MF1 | independent_IPPO_CF | 2.7394 | 0.0069 | 5.3741 | 0.0000 | 6.0119 | 0.9813 |
| MF4 | MAPPO | 1.7551 | 0.0037 | 3.1713 | 0.0000 | 9.8022 | 0.7993 |
| MF4 | MAPPO_CF | 1.7551 | 0.0037 | 3.1713 | 0.0000 | 9.8022 | 0.7993 |
| MF4 | independent_IPPO | 1.7551 | 0.0037 | 3.1713 | 0.0000 | 9.8022 | 0.7993 |
| MF4 | independent_IPPO_CF | 1.7551 | 0.0037 | 3.1713 | 0.0000 | 9.8022 | 0.7993 |
| overall | MAPPO | 2.1238 | 0.0042 | 3.7738 | 0.0000 | 8.2542 | 0.7980 |
| overall | MAPPO_CF | 1.9641 | 0.0042 | 3.7667 | 0.0000 | 7.7763 | 0.7980 |
| overall | independent_IPPO | 2.1412 | 0.0042 | 3.7882 | 0.0000 | 8.3616 | 0.7980 |
| overall | independent_IPPO_CF | 2.2472 | 0.0053 | 4.2727 | 0.0000 | 7.9071 | 0.8903 |

## All paired seed differences

| Fold | Contrast | Seeds | E1 differences | P1 differences | Depth differences | Cost differences |
|---|---|---|---|---|---|---|
| MF1 | MAPPO minus independent_IPPO | [10, 11, 12] | -0.1042 / +0.0000 / +0.0000 | +0.0000 / +0.0000 / +0.0000 | -0.0861 / +0.0000 / +0.0000 | -0.6442 / +0.0000 / +0.0000 |
| MF1 | MAPPO_CF minus independent_IPPO_CF | [10, 11, 12] | -0.5875 / -1.1111 / +0.0000 | -0.0042 / -0.0028 / +0.0000 | -0.3486 / -2.6875 / +0.0000 | -2.8132 / +2.0282 / +0.0000 |
| MF1 | MAPPO_CF minus MAPPO | [10, 11, 12] | -0.9583 / +0.0000 / +0.0000 | +0.0000 / +0.0000 / +0.0000 | -0.0431 / +0.0000 / +0.0000 | -2.8676 / +0.0000 / +0.0000 |
| MF1 | independent_IPPO_CF minus independent_IPPO | [10, 11, 12] | -0.4750 / +1.1111 / +0.0000 | +0.0042 / +0.0028 / +0.0000 | +0.2194 / +2.6875 / +0.0000 | -0.6987 / -2.0282 / +0.0000 |
| MF4 | MAPPO minus independent_IPPO | [10, 11, 12] | +0.0000 / +0.0000 / +0.0000 | +0.0000 / +0.0000 / +0.0000 | +0.0000 / +0.0000 / +0.0000 | +0.0000 / +0.0000 / +0.0000 |
| MF4 | MAPPO_CF minus independent_IPPO_CF | [10, 11, 12] | +0.0000 / +0.0000 / +0.0000 | +0.0000 / +0.0000 / +0.0000 | +0.0000 / +0.0000 / +0.0000 | +0.0000 / +0.0000 / +0.0000 |
| MF4 | MAPPO_CF minus MAPPO | [10, 11, 12] | +0.0000 / +0.0000 / +0.0000 | +0.0000 / +0.0000 / +0.0000 | +0.0000 / +0.0000 / +0.0000 | +0.0000 / +0.0000 / +0.0000 |
| MF4 | independent_IPPO_CF minus independent_IPPO | [10, 11, 12] | +0.0000 / +0.0000 / +0.0000 | +0.0000 / +0.0000 / +0.0000 | +0.0000 / +0.0000 / +0.0000 | +0.0000 / +0.0000 / +0.0000 |

## Message-removal stress test

| Arm | Mean normal-minus-muted E1 | Mean normal-minus-muted P1 |
|---|---:|---:|
| MAPPO | -0.0394 | +0.0030 |
| MAPPO_CF | -0.0384 | +0.0030 |
| independent_IPPO | -0.0449 | +0.0030 |
| independent_IPPO_CF | -0.0384 | +0.0030 |

Muting changes policy inputs and removes message costs. This stress test alone does not establish causal communication benefit or central-critic superiority. See RULE_AUDIT.json for untrained controls.

## Training/compute accounting

| Arm | On-policy joint ticks/cell | Mean commands/cell | Mean CF steps/cell | Mean seconds/cell |
|---|---:|---:|---:|---:|
| MAPPO | 131072 | 266960 | 0 | 400.8 |
| MAPPO_CF | 131072 | 266809 | 524288 | 707.6 |
| independent_IPPO | 131072 | 267185 | 0 | 376.0 |
| independent_IPPO_CF | 131072 | 267598 | 524288 | 644.6 |
