# EEMARL v3 Stage 2: encoder v3 on casinolimit (goal privesc)

**Development data only.** Each fold's encoder is trained on that fold's training runs and predicts every next command of the fold's SELECT runs (the runs that Stage 1 scores). No evaluation run was read. The count lookups are fitted on the same training runs; repeat_previous predicts that the next command repeats the last.

Score columns: squared error of the six predicted response scores; best-response accuracy (the response with the highest predicted score is a best response for the actual next command) and its regret; rule-choice accuracy and regret (the response the frozen local want takes under the prediction scores as well as under the truth).

| Fold | Predictor | n | score MSE | best-response acc. | regret | rule-choice acc. | rule-choice regret | technique micro-F1 at 0.3 | ECE on candidates |
|---|---|---|---|---|---|---|---|---|---|
| CL1 | encoder v3 | 1672 | 0.0561 | 0.636 | 0.2490 | 0.636 | 0.2490 | 0.288 | 0.059 |
| CL1 | repeat_previous | 1672 | 0.0840 | 0.604 | 0.2696 | 0.602 | 0.2682 | 0.288 | 0.712 |
| CL1 | lookup | 1672 | 0.0568 | 0.617 | 0.2546 | 0.617 | 0.2546 | 0.284 | 0.028 |
| CL1 | lookup2 | 1672 | 0.0585 | 0.621 | 0.2556 | 0.621 | 0.2556 | 0.295 | 0.060 |
| CL4 | encoder v3 | 1497 | 0.0460 | 0.679 | 0.2196 | 0.679 | 0.2196 | 0.286 | 0.052 |
| CL4 | repeat_previous | 1497 | 0.0765 | 0.621 | 0.2544 | 0.619 | 0.2534 | 0.285 | 0.716 |
| CL4 | lookup | 1497 | 0.0476 | 0.675 | 0.2225 | 0.675 | 0.2225 | 0.290 | 0.023 |
| CL4 | lookup2 | 1497 | 0.0503 | 0.655 | 0.2313 | 0.655 | 0.2313 | 0.303 | 0.066 |

| Fold | zone-change AUC | goal AUC (positives) | mean copy gate | best epochs (seeds) | weights | seconds |
|---|---|---|---|---|---|---|
| CL1 | 0.863 | 0.742 (34) | 0.238 | 399, 30, 67 | `99a3fe8c5228` | 155 |
| CL4 | 0.837 | 0.820 (36) | 0.215 | 399, 36, 387 | `931e1f985e78` | 336 |

Held-out scenarios: not applicable. CasinoLimit is one CTF (one scenario); its runs are players, and the select runs are new players.

- version: EEMARL v3 encoder 0.1 (2026-12-26); code identity `769cf0e3d646881f`; written 2026-12-26T11:37:44
