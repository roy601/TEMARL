# Targeted role-network replay

Validation-only, retrospectively selected cases. No training or deployable policy claim.
Each row averages paired full-episode outcomes over its targeted cases, not independent attacks.
Responses are separate interventions; no hindsight best-response aggregate. Cost is actual total cost per bundle.

| Fold | Intervention | Cases | Normal E1 | Changed E1 | Normal P1 | Changed P1 | Normal depth | Changed depth | Normal cost | Changed cost |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| S2 | collector -> response 0 | 301 | 5.0465 | 4.8837 | 0.1528 | 0.1130 | 4.7542 | 4.9618 | 17.4110 | 16.7086 |
| S2 | collector -> response 1 | 301 | 5.0465 | 4.9651 | 0.1528 | 0.1213 | 4.7542 | 5.0930 | 17.4110 | 16.8997 |
| S2 | collector -> response 2 | 301 | 5.0465 | 4.9651 | 0.1528 | 0.1213 | 4.7542 | 5.0930 | 17.4110 | 17.2007 |
| S2 | collector -> response 3 | 301 | 5.0465 | 4.8904 | 0.1528 | 0.1146 | 4.7542 | 5.0482 | 17.4110 | 16.7917 |
| S2 | collector -> response 4 | 301 | 5.0465 | 4.9203 | 0.1528 | 0.1146 | 4.7542 | 5.0781 | 17.4110 | 16.7917 |
| S2 | handoff -> response 1 | 17 | 4.7059 | 4.6471 | 0.1176 | 0.1176 | 6.0000 | 6.1471 | 15.3353 | 15.0882 |
| S2 | handoff -> response 2 | 14 | 5.6071 | 5.5714 | 0.1429 | 0.1786 | 7.3571 | 6.7857 | 15.0857 | 15.5786 |
| S3 | collector -> response 0 | 152 | 4.5428 | 3.7730 | 0.3355 | 0.2434 | 4.3158 | 4.1414 | 14.8026 | 13.3803 |
| S3 | collector -> response 1 | 152 | 4.5428 | 3.9836 | 0.3355 | 0.2664 | 4.3158 | 4.4803 | 14.8026 | 13.8401 |
| S3 | collector -> response 2 | 152 | 4.5428 | 3.9836 | 0.3355 | 0.2664 | 4.3158 | 4.4803 | 14.8026 | 14.0612 |
| S3 | collector -> response 3 | 152 | 4.5428 | 3.7928 | 0.3355 | 0.2467 | 4.3158 | 4.3980 | 14.8026 | 13.4586 |
| S3 | collector -> response 4 | 152 | 4.5428 | 3.8224 | 0.3355 | 0.2467 | 4.3158 | 4.4276 | 14.8026 | 13.4586 |
| S3 | handoff -> response 1 | 75 | 2.8333 | 2.6867 | 0.2400 | 0.2267 | 3.1600 | 3.3400 | 9.7520 | 9.8587 |
| S3 | handoff -> response 2 | 6 | 2.9167 | 2.9167 | 0.2500 | 0.3333 | 6.5833 | 5.6667 | 13.6500 | 13.8667 |
| S6 | collector -> response 0 | 280 | 4.4179 | 4.6286 | 0.1839 | 0.1679 | 4.7179 | 5.2089 | 14.6821 | 14.1346 |
| S6 | collector -> response 1 | 280 | 4.4179 | 4.7214 | 0.1839 | 0.1786 | 4.7179 | 5.3500 | 14.6821 | 14.3539 |
| S6 | collector -> response 2 | 280 | 4.4179 | 4.7304 | 0.1839 | 0.1786 | 4.7179 | 5.3589 | 14.6821 | 14.6864 |
| S6 | collector -> response 3 | 280 | 4.4179 | 4.6411 | 0.1839 | 0.1714 | 4.7179 | 5.3036 | 14.6821 | 14.2343 |
| S6 | collector -> response 4 | 280 | 4.4179 | 4.6554 | 0.1839 | 0.1714 | 4.7179 | 5.3214 | 14.6821 | 14.2343 |
| S6 | handoff -> response 1 | 161 | 3.7050 | 3.6553 | 0.1646 | 0.1615 | 3.9689 | 4.1304 | 12.4565 | 12.4472 |
| S6 | handoff -> response 2 | 12 | 6.4167 | 6.4583 | 0.2083 | 0.2917 | 7.6250 | 6.5000 | 15.2917 | 16.1250 |

First failed handoff per stream: {"receiver_already_occupied": 24, "receiver_budget_denied": 6, "receiver_not_prepared": 20, "receiver_wrong_service": 235}

Failure causes are mutually exclusive in priority order: disconnected, queue expiry, budget denial, wrong service, unprepared receiver, existing occupant, competing arrival.
Targeting uses baseline failure information. This is a conditional diagnostic, not an autonomous decision rule.
One action is changed for the whole agent/zone, so other streams there may also be affected.
Full P1/E1/depth/cost come from the completed trajectory; later states may differ after intervention.
No significance, automatic PASS or MAPPO/IPPO superiority claim. These are the saved protocol audit episodes, not trained actors.
