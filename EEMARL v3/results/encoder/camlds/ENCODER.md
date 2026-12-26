# EEMARL v3 Stage 2: encoder v3 on camlds

**Development data only.** Each fold's encoder is trained on that fold's training runs and predicts every next command of the fold's SELECT runs (the runs that Stage 1 scores). No evaluation run was read. The count lookups are fitted on the same training runs; repeat_previous predicts that the next command repeats the last.

Score columns: squared error of the six predicted response scores; best-response accuracy (the response with the highest predicted score is a best response for the actual next command) and its regret; rule-choice accuracy and regret (the response the frozen local want takes under the prediction scores as well as under the truth).

| Fold | Predictor | n | score MSE | best-response acc. | regret | rule-choice acc. | rule-choice regret | technique micro-F1 at 0.3 | ECE on candidates |
|---|---|---|---|---|---|---|---|---|---|
| MF1 | encoder v3 | 158 | 0.0191 | 0.905 | 0.0604 | 0.905 | 0.0604 | 0.749 | 0.093 |
| MF1 | repeat_previous | 158 | 0.0877 | 0.582 | 0.2899 | 0.576 | 0.2927 | 0.328 | 0.677 |
| MF1 | lookup | 158 | 0.0376 | 0.753 | 0.1775 | 0.753 | 0.1775 | 0.617 | 0.013 |
| MF1 | lookup2 | 158 | 0.0268 | 0.854 | 0.1098 | 0.854 | 0.1098 | 0.703 | 0.014 |
| MF4 | encoder v3 | 172 | 0.0271 | 0.860 | 0.0994 | 0.866 | 0.0948 | 0.714 | 0.104 |
| MF4 | repeat_previous | 172 | 0.0834 | 0.622 | 0.2637 | 0.628 | 0.2590 | 0.378 | 0.626 |
| MF4 | lookup | 172 | 0.0494 | 0.651 | 0.2465 | 0.651 | 0.2465 | 0.498 | 0.035 |
| MF4 | lookup2 | 172 | 0.0420 | 0.703 | 0.2128 | 0.703 | 0.2128 | 0.556 | 0.041 |

| Fold | zone-change AUC | goal AUC (positives) | mean copy gate | novel contexts (fallback) | best epochs (seeds) | weights | seconds |
|---|---|---|---|---|---|---|---|
| MF1 | 0.923 | 0.996 (26) | 0.479 | 0.032 | 351, 1011, 481 | `31ac1685245b` | 60 |
| MF4 | 0.792 | 0.988 (24) | 0.572 | 0.169 | 819, 754, 1035 | `f14eaa356523` | 72 |

Best-response accuracy by context (familiar: the last command's technique set occurs in the training runs; novel: it does not, and the encoder answers repeat_previous):

| Fold | Context | n | encoder v3 | repeat_previous | lookup | lookup2 |
|---|---|---|---|---|---|---|
| MF1 | familiar | 153 | 0.915 | 0.582 | 0.771 | 0.876 |
| MF1 | novel | 5 | 0.600 | 0.600 | 0.200 | 0.200 |
| MF4 | familiar | 143 | 0.881 | 0.594 | 0.720 | 0.783 |
| MF4 | novel | 29 | 0.759 | 0.759 | 0.310 | 0.310 |

## Held-out scenarios (inside the development runs)

For each scenario of the fold's training runs, an encoder trained on the other training runs predicts the training and select runs of that scenario. The count lookups are refitted without the scenario.

| Fold | Held-out scenario | n | novel contexts | encoder best-response acc. | repeat_previous | lookup | lookup2 | encoder regret | repeat_previous regret | lookup regret |
|---|---|---|---|---|---|---|---|---|---|---|
| MF1 | S1 | 389 | 0.43 | 0.612 | 0.563 | 0.401 | 0.401 | 0.2584 | 0.3028 | 0.4117 |
| MF1 | S2 | 45 | 0.62 | 0.511 | 0.511 | 0.333 | 0.333 | 0.3600 | 0.3444 | 0.5256 |
| MF1 | S3 | 101 | 0.53 | 0.416 | 0.644 | 0.287 | 0.287 | 0.4292 | 0.2436 | 0.4837 |
| MF1 | S4 | 21 | 0.33 | 0.619 | 0.857 | 0.571 | 0.571 | 0.2548 | 0.0976 | 0.2429 |
| MF1 | S5 | 2 | 1.00 | 1.000 | 1.000 | 0.000 | 0.000 | 0.0000 | 0.0000 | 0.8000 |
| MF1 | S6 | 110 | 0.65 | 0.727 | 0.764 | 0.364 | 0.364 | 0.1959 | 0.1795 | 0.3882 |
| MF1 | **pooled** | 668 | - | **0.596** | 0.615 | 0.377 | 0.377 | 0.2799 | 0.2690 | 0.4222 |
| MF4 | S1 | 422 | 0.40 | 0.571 | 0.571 | 0.396 | 0.396 | 0.2942 | 0.2942 | 0.4088 |
| MF4 | S3 | 126 | 0.56 | 0.540 | 0.635 | 0.341 | 0.341 | 0.3127 | 0.2504 | 0.5020 |
| MF4 | S4 | 21 | 0.57 | 0.524 | 0.857 | 0.238 | 0.238 | 0.2643 | 0.0976 | 0.3762 |
| MF4 | S5 | 2 | 1.00 | 1.000 | 1.000 | 0.000 | 0.000 | 0.0000 | 0.0000 | 0.8000 |
| MF4 | S6 | 91 | 0.57 | 0.692 | 0.725 | 0.352 | 0.352 | 0.2462 | 0.2082 | 0.3956 |
| MF4 | S7 | 12 | 0.67 | 0.333 | 0.417 | 0.333 | 0.333 | 0.4750 | 0.4083 | 0.5333 |
| MF4 | **pooled** | 674 | - | **0.577** | 0.611 | 0.372 | 0.372 | 0.2926 | 0.2694 | 0.4268 |

- version: EEMARL v3 encoder 0.2 (2026-12-26); code identity `e61db581c163206e`; written 2026-12-26T13:18:02
