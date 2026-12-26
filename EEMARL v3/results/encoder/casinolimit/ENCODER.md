# EEMARL v3 Stage 2: encoder v3 on casinolimit (goal privesc)

**Development data only.** Each fold's encoder is trained on that fold's training runs and predicts every next command of the fold's SELECT runs (the runs that Stage 1 scores). No evaluation run was read. The count lookups are fitted on the same training runs; repeat_previous predicts that the next command repeats the last.

Score columns: squared error of the six predicted response scores; best-response accuracy (the response with the highest predicted score is a best response for the actual next command) and its regret; rule-choice accuracy and regret (the response the frozen local want takes under the prediction scores as well as under the truth).

| Fold | Predictor | n | score MSE | best-response acc. | regret | rule-choice acc. | rule-choice regret | technique micro-F1 at 0.3 | ECE on candidates |
|---|---|---|---|---|---|---|---|---|---|
| CL1 | encoder v3 | 1672 | 0.0555 | 0.649 | 0.2396 | 0.649 | 0.2396 | 0.273 | 0.026 |
| CL1 | repeat_previous | 1672 | 0.0840 | 0.604 | 0.2696 | 0.602 | 0.2682 | 0.288 | 0.712 |
| CL1 | lookup | 1672 | 0.0568 | 0.617 | 0.2546 | 0.617 | 0.2546 | 0.284 | 0.028 |
| CL1 | lookup2 | 1672 | 0.0585 | 0.621 | 0.2556 | 0.621 | 0.2556 | 0.295 | 0.060 |
| CL4 | encoder v3 | 1497 | 0.0461 | 0.678 | 0.2209 | 0.678 | 0.2209 | 0.285 | 0.020 |
| CL4 | repeat_previous | 1497 | 0.0765 | 0.621 | 0.2544 | 0.619 | 0.2534 | 0.285 | 0.716 |
| CL4 | lookup | 1497 | 0.0476 | 0.675 | 0.2225 | 0.675 | 0.2225 | 0.290 | 0.023 |
| CL4 | lookup2 | 1497 | 0.0503 | 0.655 | 0.2313 | 0.655 | 0.2313 | 0.303 | 0.066 |

| Fold | zone-change AUC | goal AUC (positives) | mean copy gate | novel contexts (fallback) | best epochs (seeds) | weights | seconds |
|---|---|---|---|---|---|---|---|
| CL1 | 0.864 | 0.782 (34) | 0.311 | 0.045 | 514, 658, 507 | `a8af1e3711b3` | 549 |
| CL4 | 0.841 | 0.836 (36) | 0.209 | 0.001 | 507, 353, 387 | `238a2952bd35` | 575 |

Best-response accuracy by context (familiar: the last command's technique set occurs in the training runs; novel: it does not, and the encoder answers repeat_previous):

| Fold | Context | n | encoder v3 | repeat_previous | lookup | lookup2 |
|---|---|---|---|---|---|---|
| CL1 | familiar | 1597 | 0.639 | 0.592 | 0.612 | 0.617 |
| CL1 | novel | 75 | 0.853 | 0.853 | 0.720 | 0.720 |
| CL4 | familiar | 1496 | 0.678 | 0.620 | 0.675 | 0.655 |
| CL4 | novel | 1 | 1.000 | 1.000 | 1.000 | 1.000 |

Held-out scenarios: not applicable. CasinoLimit is one CTF (one scenario); its runs are players, and the select runs are new players.

- version: EEMARL v3 encoder 0.2 (2026-12-26); code identity `9796bf9671d7217c`; written 2026-12-26T13:24:08
