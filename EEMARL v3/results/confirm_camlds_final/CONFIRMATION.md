# EEMARL v3 confirmation: camlds

EEMARL v3 confirmation 0.2 (2026-12-30); written 2026-12-30T14:48:17. Comparator (a) `joint:predicted_burn+low[DMZ,LAN,User]`; arms `mappo_cf`, `ippo`; seeds 20-29; decisive folds MF1, MF3, MF4; reported folds MF2, MF5. Split: eval. CRITERIA_v3.md sha256 a81fe7ce43d5 (frozen a81fe7ce43d5).

Every CAM-LDS and CasinoLimit attack was analysed in earlier studies: this is a re-confirmation on new draws (new seeds and bundles), not an independent test on new attacks.

## Levels (mean of the decisive fold means)

| Arm | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| a | 9.954 | 0.251 | 8.215 | 0.732 |
| start | 9.952 | 0.250 | 8.214 | 0.732 |
| mappo_cf | 10.321 | 0.326 | 8.908 | 0.565 |
| ippo | 9.890 | 0.257 | 8.210 | 0.688 |

## EEMARL v3 against comparator (a): the decision (4 tests, Holm)

Meaningful: P(better than (a)) over the paired runs of the decisive folds is at least 0.75 (ties count 1/2; 95% percentile-bootstrap interval, seeds resampled within each fold).

| Endpoint | difference [95% CI] | P(better) [95% CI] (wins/pairs) | Holm p | folds better | guard | passed |
|---|---|---|---|---|---|---|
| E1 | +0.367 [+0.302, +0.431] | 0.90 [0.80, 1.00] (27/30) | 0.0000 | 3/3 | yes | **PASS** |
| P1 | +0.075 [+0.069, +0.081] | 1.00 [1.00, 1.00] (30/30) | 0.0000 | 3/3 | yes | **PASS** |
| depth | +0.693 [+0.627, +0.758] | 1.00 [1.00, 1.00] (30/30) | 0.0000 | 3/3 | yes | **PASS** |
| cost_per_engaged | -0.167 [-0.173, -0.162] | 1.00 [1.00, 1.00] (30/30) | 0.0000 | 3/3 | yes | **PASS** |

## strict IPPO against comparator (a): reported ablation, not decisive

Meaningful: P(better than (a)) over the paired runs of the decisive folds is at least 0.75 (ties count 1/2; 95% percentile-bootstrap interval, seeds resampled within each fold).

| Endpoint | difference [95% CI] | P(better) [95% CI] (wins/pairs) | Holm p | folds better | guard | passed |
|---|---|---|---|---|---|---|
| E1 | -0.064 [-0.102, -0.026] | 0.18 [0.08, 0.30] (3/30) (no) | 0.0076 (no) | 0/3 (no) | yes | **FAIL** |
| P1 | +0.007 [+0.002, +0.012] | 0.62 [0.47, 0.77] (15/30) (no) | 0.0186 | 3/3 | yes | **FAIL** |
| depth | -0.005 [-0.034, +0.024] | 0.37 [0.22, 0.52] (8/30) (no) | 0.7357 (no) | 1/3 (no) | yes | **FAIL** |
| cost_per_engaged | -0.045 [-0.063, -0.026] | 0.78 [0.65, 0.90] (22/30) | 0.0002 | 3/3 | yes | **PASS** |

## EEMARL v3 against comparator (a) at the first freeze's minima (reported only; they decide nothing)

The first freeze (2026-12-30) required a minimum mean difference instead of P(better). Revision 1 replaced it before any confirmation training (CRITERIA_v3 section 10). 'Would have passed' uses that minimum with the same Holm, fold and guard conditions.

| Endpoint | first freeze's minimum | difference | reached | would have passed |
|---|---|---|---|---|
| E1 | +0.500 | +0.367 [+0.302, +0.431] | no | no |
| P1 | +0.030 | +0.075 [+0.069, +0.081] | yes | yes |
| depth | +0.500 | +0.693 [+0.627, +0.758] | yes | yes |
| cost_per_engaged | -0.037 | -0.167 [-0.173, -0.162] | yes | yes |

## EEMARL v3 − strict IPPO (decisive folds; descriptive)

| E1 | P1 | depth | cost per engaged |
|---|---|---|---|
| +0.430 [+0.371, +0.490] | +0.068 [+0.062, +0.075] | +0.698 [+0.632, +0.763] | -0.123 [-0.143, -0.103] |

## Reported folds (MF2, MF5; not decisive: their evaluation runs are the development select runs)

| E1 | P1 | depth | cost per engaged |
|---|---|---|---|
| +0.517 [+0.264, +0.770] | +0.074 [+0.043, +0.105] | +0.642 [+0.404, +0.879] | -0.101 [-0.135, -0.068] |

Wording (CRITERIA_v3): the method is MAPPO with counterfactual credit, never plain MAPPO. A pass that comes from the credit rule is a result about the credit rule, not about MAPPO over IPPO. No claim of generalisation to unseen attack families.

Problems: none
