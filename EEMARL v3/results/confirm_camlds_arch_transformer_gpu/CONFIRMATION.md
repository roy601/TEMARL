# EEMARL v3 encoder study (transformer, GPU update): camlds

**EXPLORATORY, after the opening: encoder = transformer instead of the GRU, Stage 4's PPO update on the GPU (v3_gpu.py; each cell's DEVICE.json). Decides nothing; the confirmation's verdict is the GRU's (results/confirm_<dataset>_final). The tables use the confirmation's rule only as a common yardstick.** EEMARL v3 encoder study 0.2 (2026-12-30).

EEMARL v3 confirmation 0.2 (2026-12-30); written 2026-12-31T04:32:50. Comparator (a) `joint:predicted_burn+low[DMZ,LAN,User]`; arms `mappo_cf`, `ippo`; seeds 20-29; decisive folds MF1, MF3, MF4; reported folds MF2, MF5. Split: eval. CRITERIA_v3.md sha256 a81fe7ce43d5 (frozen a81fe7ce43d5).

Every CAM-LDS and CasinoLimit attack was analysed in earlier studies: this is a re-confirmation on new draws (new seeds and bundles), not an independent test on new attacks.

## Levels (mean of the decisive fold means)

| Arm | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| a | 9.844 | 0.245 | 7.383 | 0.758 |
| start | 9.838 | 0.245 | 7.384 | 0.758 |
| mappo_cf | 9.996 | 0.304 | 8.669 | 0.618 |
| ippo | 9.810 | 0.249 | 7.430 | 0.737 |

## EEMARL v3 against comparator (a): the decision (4 tests, Holm)

Meaningful: P(better than (a)) over the paired runs of the decisive folds is at least 0.75 (ties count 1/2; 95% percentile-bootstrap interval, seeds resampled within each fold).

| Endpoint | difference [95% CI] | P(better) [95% CI] (wins/pairs) | Holm p | folds better | guard | passed |
|---|---|---|---|---|---|---|
| E1 | +0.153 [+0.068, +0.237] | 0.60 [0.50, 0.70] (18/30) (no) | 0.0014 | 2/3 (no) | yes | **FAIL** |
| P1 | +0.059 [+0.049, +0.068] | 0.95 [0.87, 1.00] (28/30) | 0.0000 | 3/3 | yes | **PASS** |
| depth | +1.286 [+1.185, +1.387] | 0.97 [0.90, 1.00] (29/30) | 0.0000 | 3/3 | yes | **PASS** |
| cost_per_engaged | -0.140 [-0.161, -0.120] | 0.93 [0.83, 1.00] (28/30) | 0.0000 | 3/3 | yes | **PASS** |

## strict IPPO against comparator (a): reported ablation, not decisive

Meaningful: P(better than (a)) over the paired runs of the decisive folds is at least 0.75 (ties count 1/2; 95% percentile-bootstrap interval, seeds resampled within each fold).

| Endpoint | difference [95% CI] | P(better) [95% CI] (wins/pairs) | Holm p | folds better | guard | passed |
|---|---|---|---|---|---|---|
| E1 | -0.033 [-0.059, -0.007] | 0.28 [0.17, 0.42] (5/30) (no) | 0.0490 (no) | 1/3 (no) | yes | **FAIL** |
| P1 | +0.004 [-0.000, +0.008] | 0.62 [0.48, 0.75] (13/30) (no) | 0.1094 (no) | 3/3 | yes | **FAIL** |
| depth | +0.046 [-0.027, +0.120] | 0.55 [0.40, 0.68] (11/30) (no) | 0.1897 (no) | 2/3 (no) | yes | **FAIL** |
| cost_per_engaged | -0.021 [-0.036, -0.006] | 0.63 [0.48, 0.78] (17/30) (no) | 0.0394 | 3/3 | yes | **FAIL** |

## EEMARL v3 against comparator (a) at the first freeze's minima (reported only; they decide nothing)

The first freeze (2026-12-30) required a minimum mean difference instead of P(better). Revision 1 replaced it before any confirmation training (CRITERIA_v3 section 10). 'Would have passed' uses that minimum with the same Holm, fold and guard conditions.

| Endpoint | first freeze's minimum | difference | reached | would have passed |
|---|---|---|---|---|
| E1 | +0.500 | +0.153 [+0.068, +0.237] | no | no |
| P1 | +0.030 | +0.059 [+0.049, +0.068] | yes | yes |
| depth | +0.500 | +1.286 [+1.185, +1.387] | yes | yes |
| cost_per_engaged | -0.038 | -0.140 [-0.161, -0.120] | yes | yes |

## EEMARL v3 − strict IPPO (decisive folds; descriptive)

| E1 | P1 | depth | cost per engaged |
|---|---|---|---|
| +0.186 [+0.094, +0.278] | +0.055 [+0.045, +0.064] | +1.239 [+1.102, +1.377] | -0.119 [-0.146, -0.092] |

## Reported folds (MF2, MF5; not decisive: their evaluation runs are the development select runs)

| E1 | P1 | depth | cost per engaged |
|---|---|---|---|
| +0.347 [+0.217, +0.478] | +0.100 [+0.080, +0.120] | +0.574 [+0.462, +0.686] | -0.114 [-0.134, -0.094] |

Wording (CRITERIA_v3): the method is MAPPO with counterfactual credit, never plain MAPPO. A pass that comes from the credit rule is a result about the credit rule, not about MAPPO over IPPO. No claim of generalisation to unseen attack families.

Problems: none
