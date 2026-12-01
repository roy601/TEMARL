# Kuwano compared with the final prediction encoders

## What was compared

The neural encoders are the already opened final runs; they were not retrained. Kuwano-ATT&CK uses the paper's ATT&CK group database. Kuwano-Dataset uses only each fold's training attacks as its reference profiles. Both select their threshold on validation.

## CAM-LDS — primary 29 known-campaign variant folds

| Model | Fold-mean micro-F1 | Fold-mean macro-F1 | Fold-mean exact set |
|---|---:|---:|---:|
| Transformer | 0.861 | 0.839 | 0.832 |
| GRU | 0.866 | 0.839 | 0.834 |
| LSTM | 0.863 | 0.839 | 0.833 |
| Kuwano-ATT&CK (validation threshold) | 0.196 | 0.033 | 0.170 |
| Kuwano-ATT&CK (published 0.17) | 0.057 | 0.096 | 0.000 |
| Kuwano-Dataset (validation threshold) | 0.108 | 0.109 | 0.000 |

Scores are means over the same 29 variant-held-out folds. These folds test new variants of known campaigns; they do not establish unseen-campaign generalisation.

### CAM-LDS pre-declared contrasts

| Comparison | Difference [95% CI] | Holm p | Units | Verdict |
|---|---:|---:|---:|---|
| Transformer − Kuwano-ATT&CK (validation threshold) | +0.665 [+0.600, +0.718] | <0.0001 | 29 | Transformer higher |
| Transformer − Kuwano-ATT&CK (published 0.17) | +0.804 [+0.727, +0.860] | <0.0001 | 29 | Transformer higher |
| Transformer − Kuwano-Dataset (validation threshold) | +0.753 [+0.684, +0.809] | <0.0001 | 29 | Transformer higher |
| GRU − Kuwano-ATT&CK (validation threshold) | +0.669 [+0.603, +0.725] | <0.0001 | 29 | GRU higher |
| LSTM − Kuwano-ATT&CK (validation threshold) | +0.667 [+0.598, +0.725] | <0.0001 | 29 | LSTM higher |

### CAM-LDS unseen campaigns — descriptive only

| Model | S2 | S3 | S6 |
|---|---:|---:|---:|
| Transformer | 0.000 | 0.135 | 0.209 |
| GRU | 0.002 | 0.139 | 0.180 |
| LSTM | 0.005 | 0.164 | 0.181 |
| Kuwano-ATT&CK (validation threshold) | 0.014 | 0.226 | 0.202 |
| Kuwano-ATT&CK (published 0.17) | 0.053 | 0.038 | 0.082 |
| Kuwano-Dataset (validation threshold) | 0.050 | 0.010 | 0.000 |

The unseen-scenario table has only three folds and is descriptive. A zero or low score can also reflect labels absent from that fold's training/reference data.

## CasinoLimit — held-out human attackers

| Model | Micro-F1 | Per-attacker mean micro-F1 | Macro-F1 | Exact set |
|---|---:|---:|---:|---:|
| Transformer | 0.328 | 0.287 | 0.059 | 0.188 |
| GRU | 0.337 | 0.287 | 0.053 | 0.202 |
| LSTM | 0.333 | 0.285 | 0.053 | 0.200 |
| Kuwano-ATT&CK (validation threshold) | 0.082 | 0.080 | 0.023 | 0.000 |
| Kuwano-ATT&CK (published 0.17) | 0.054 | 0.054 | 0.038 | 0.000 |
| Kuwano-Dataset (validation threshold) | 0.146 | 0.132 | 0.026 | 0.019 |

CasinoLimit contains 114 attackers; 113 have at least one next-command prediction point and therefore enter the per-attacker metric.

### CasinoLimit validation-selected thresholds

| Kuwano condition | F1 | F2 | F3 | F4 | F5 |
|---|---:|---:|---:|---:|---:|
| Kuwano-ATT&CK | 1/2 | 1/2 | 1/2 | 1/2 | 1/2 |
| Kuwano-Dataset | 3/2 | 3/2 | 3/2 | 3/2 | 1 |

Kuwano-Dataset selected the inherited grid's upper edge (1.50) in four folds. The grid was not extended after observing this result. This is a limitation: its best validation threshold may be higher than the tested range.

### CasinoLimit exploratory contrasts

| Comparison | Difference [95% CI] | Holm p | Units | Verdict |
|---|---:|---:|---:|---|
| Transformer − Kuwano-ATT&CK (validation threshold) | +0.207 [+0.177, +0.236] | <0.0001 | 113 | Transformer higher |
| Transformer − Kuwano-Dataset (validation threshold) | +0.155 [+0.127, +0.183] | <0.0001 | 113 | Transformer higher |
| GRU − Kuwano-ATT&CK (validation threshold) | +0.208 [+0.177, +0.238] | <0.0001 | 113 | GRU higher |
| GRU − Kuwano-Dataset (validation threshold) | +0.156 [+0.126, +0.185] | <0.0001 | 113 | GRU higher |
| LSTM − Kuwano-ATT&CK (validation threshold) | +0.205 [+0.174, +0.236] | <0.0001 | 113 | LSTM higher |
| LSTM − Kuwano-Dataset (validation threshold) | +0.153 [+0.124, +0.183] | <0.0001 | 113 | LSTM higher |

These CasinoLimit contrasts are post-hoc: Kuwano was added after the CasinoLimit test had already been opened. They are useful external-baseline evidence, but not a pre-registered confirmatory claim.

ATT&CK v11 does not contain T1649, T1654 (66 command-label instances); therefore Kuwano-ATT&CK cannot predict those CasinoLimit labels. Kuwano-Dataset does not have this version mismatch when the labels occur in training.

## Direct verdict

Kuwano is a prediction baseline only. It is compared with Transformer, GRU and LSTM on identical data splits and metrics. It does not evaluate MAPPO/IPPO, placement, engagement or protection.
