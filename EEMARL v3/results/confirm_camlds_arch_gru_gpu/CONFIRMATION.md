# EEMARL v3 encoder study (gru, GPU update): camlds

**EXPLORATORY, after the opening: encoder = gru (the confirmation's own GRU), Stage 4's PPO update on the GPU (v3_gpu.py; each cell's DEVICE.json). Decides nothing; the confirmation's verdict is the GRU's (results/confirm_<dataset>_final). The tables use the confirmation's rule only as a common yardstick.** EEMARL v3 encoder study 0.2 (2026-12-30).

EEMARL v3 confirmation 0.2 (2026-12-30); written 2026-12-31T12:55:35. Comparator (a) `joint:predicted_burn+low[DMZ,LAN,User]`; arms `mappo_cf`, `ippo`; seeds 20-29; decisive folds MF1, MF3, MF4; reported folds MF2, MF5. Split: eval. CRITERIA_v3.md sha256 a81fe7ce43d5 (frozen a81fe7ce43d5).

Every CAM-LDS and CasinoLimit attack was analysed in earlier studies: this is a re-confirmation on new draws (new seeds and bundles), not an independent test on new attacks.

## Levels (mean of the decisive fold means)

| Arm | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| a | 9.954 | 0.251 | 8.215 | 0.732 |
| start | 9.952 | 0.250 | 8.214 | 0.732 |
| mappo_cf | 10.331 | 0.327 | 8.915 | 0.563 |
| ippo | 9.861 | 0.257 | 8.200 | 0.676 |

## EEMARL v3 against comparator (a): the decision (4 tests, Holm)

Meaningful: P(better than (a)) over the paired runs of the decisive folds is at least 0.75 (ties count 1/2; 95% percentile-bootstrap interval, seeds resampled within each fold).

| Endpoint | difference [95% CI] | P(better) [95% CI] (wins/pairs) | Holm p | folds better | guard | passed |
|---|---|---|---|---|---|---|
| E1 | +0.377 [+0.301, +0.452] | 0.90 [0.80, 1.00] (27/30) | 0.0000 | 3/3 | yes | **PASS** |
| P1 | +0.077 [+0.071, +0.083] | 1.00 [1.00, 1.00] (30/30) | 0.0000 | 3/3 | yes | **PASS** |
| depth | +0.700 [+0.626, +0.775] | 1.00 [1.00, 1.00] (30/30) | 0.0000 | 3/3 | yes | **PASS** |
| cost_per_engaged | -0.169 [-0.175, -0.163] | 1.00 [1.00, 1.00] (30/30) | 0.0000 | 3/3 | yes | **PASS** |

## strict IPPO against comparator (a): reported ablation, not decisive

Meaningful: P(better than (a)) over the paired runs of the decisive folds is at least 0.75 (ties count 1/2; 95% percentile-bootstrap interval, seeds resampled within each fold).

| Endpoint | difference [95% CI] | P(better) [95% CI] (wins/pairs) | Holm p | folds better | guard | passed |
|---|---|---|---|---|---|---|
| E1 | -0.093 [-0.144, -0.041] | 0.27 [0.13, 0.40] (6/30) (no) | 0.0044 (no) | 0/3 (no) | yes | **FAIL** |
| P1 | +0.006 [+0.001, +0.011] | 0.67 [0.53, 0.80] (16/30) (no) | 0.0292 | 3/3 | yes | **FAIL** |
| depth | -0.015 [-0.041, +0.011] | 0.37 [0.23, 0.50] (8/30) (no) | 0.2522 (no) | 1/3 (no) | yes | **FAIL** |
| cost_per_engaged | -0.056 [-0.076, -0.036] | 0.87 [0.75, 0.97] (25/30) | 0.0000 | 3/3 | yes | **PASS** |

## EEMARL v3 against comparator (a) at the first freeze's minima (reported only; they decide nothing)

The first freeze (2026-12-30) required a minimum mean difference instead of P(better). Revision 1 replaced it before any confirmation training (CRITERIA_v3 section 10). 'Would have passed' uses that minimum with the same Holm, fold and guard conditions.

| Endpoint | first freeze's minimum | difference | reached | would have passed |
|---|---|---|---|---|
| E1 | +0.500 | +0.377 [+0.301, +0.452] | no | no |
| P1 | +0.030 | +0.077 [+0.071, +0.083] | yes | yes |
| depth | +0.500 | +0.700 [+0.626, +0.775] | yes | yes |
| cost_per_engaged | -0.037 | -0.169 [-0.175, -0.163] | yes | yes |

## EEMARL v3 − strict IPPO (decisive folds; descriptive)

| E1 | P1 | depth | cost per engaged |
|---|---|---|---|
| +0.470 [+0.382, +0.557] | +0.071 [+0.063, +0.078] | +0.715 [+0.642, +0.788] | -0.113 [-0.135, -0.091] |

## Reported folds (MF2, MF5; not decisive: their evaluation runs are the development select runs)

| E1 | P1 | depth | cost per engaged |
|---|---|---|---|
| +0.581 [+0.360, +0.803] | +0.087 [+0.059, +0.115] | +0.756 [+0.542, +0.971] | -0.119 [-0.150, -0.088] |

Wording (CRITERIA_v3): the method is MAPPO with counterfactual credit, never plain MAPPO. A pass that comes from the credit rule is a result about the credit rule, not about MAPPO over IPPO. No claim of generalisation to unseen attack families.

Problems: none
