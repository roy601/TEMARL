# EEMARL v3 encoder study (transformer, GPU update): casinolimit

**EXPLORATORY, after the opening: encoder = transformer instead of the GRU, Stage 4's PPO update on the GPU (v3_gpu.py; each cell's DEVICE.json). Decides nothing; the confirmation's verdict is the GRU's (results/confirm_<dataset>_final). The tables use the confirmation's rule only as a common yardstick.** EEMARL v3 encoder study 0.2 (2026-12-30).

EEMARL v3 confirmation 0.2 (2026-12-30); written 2026-12-31T11:02:55. Comparator (a) `joint:predicted_sum+low[start,bastion,meet]`; arms `mappo_cf`, `ippo`; seeds 20-29; decisive folds CL1, CL3, CL4; reported folds CL2, CL5. Split: eval. CRITERIA_v3.md sha256 a81fe7ce43d5 (frozen a81fe7ce43d5).

Every CAM-LDS and CasinoLimit attack was analysed in earlier studies: this is a re-confirmation on new draws (new seeds and bundles), not an independent test on new attacks.

## Levels (mean of the decisive fold means)

| Arm | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| a | 19.546 | 0.016 | 7.247 | 0.711 |
| start | 19.545 | 0.016 | 7.247 | 0.711 |
| mappo_cf | 19.497 | 0.016 | 7.240 | 0.647 |
| ippo | 19.527 | 0.016 | 7.243 | 0.676 |

## EEMARL v3 against comparator (a): the decision (4 tests, Holm)

Meaningful: P(better than (a)) over the paired runs of the decisive folds is at least 0.75 (ties count 1/2; 95% percentile-bootstrap interval, seeds resampled within each fold).

| Endpoint | difference [95% CI] | P(better) [95% CI] (wins/pairs) | Holm p | folds better | guard | passed |
|---|---|---|---|---|---|---|
| E1 | -0.049 [-0.110, +0.013] | 0.45 [0.38, 0.52] (1/30) (no) | 0.3643 (no) | 0/3 (no) | yes | **FAIL** |
| P1 | +0.000 [-0.002, +0.002] | 0.50 [0.45, 0.55] (2/30) (no) | 0.9165 (no) | 1/3 (no) | yes | **FAIL** |
| depth | -0.007 [-0.016, +0.002] | 0.45 [0.38, 0.52] (1/30) (no) | 0.3643 (no) | 0/3 (no) | yes | **FAIL** |
| cost_per_engaged | -0.064 [-0.139, +0.011] | 0.43 [0.30, 0.55] (7/30) (no) | 0.3643 (no) | 2/3 (no) | yes | **FAIL** |

## strict IPPO against comparator (a): reported ablation, not decisive

Meaningful: P(better than (a)) over the paired runs of the decisive folds is at least 0.75 (ties count 1/2; 95% percentile-bootstrap interval, seeds resampled within each fold).

| Endpoint | difference [95% CI] | P(better) [95% CI] (wins/pairs) | Holm p | folds better | guard | passed |
|---|---|---|---|---|---|---|
| E1 | -0.018 [-0.046, +0.010] | 0.43 [0.37, 0.48] (0/30) (no) | 0.4368 (no) | 0/3 (no) | yes | **FAIL** |
| P1 | +0.000 [-0.001, +0.001] | 0.50 [0.45, 0.55] (1/30) (no) | 0.7951 (no) | 1/3 (no) | yes | **FAIL** |
| depth | -0.004 [-0.009, +0.001] | 0.43 [0.37, 0.48] (0/30) (no) | 0.4368 (no) | 0/3 (no) | yes | **FAIL** |
| cost_per_engaged | -0.034 [-0.077, +0.009] | 0.42 [0.30, 0.53] (6/30) (no) | 0.4368 (no) | 2/3 (no) | yes | **FAIL** |

## EEMARL v3 against comparator (a) at the first freeze's minima (reported only; they decide nothing)

The first freeze (2026-12-30) required a minimum mean difference instead of P(better). Revision 1 replaced it before any confirmation training (CRITERIA_v3 section 10). 'Would have passed' uses that minimum with the same Holm, fold and guard conditions.

| Endpoint | first freeze's minimum | difference | reached | would have passed |
|---|---|---|---|---|
| E1 | +0.500 | -0.049 [-0.110, +0.013] | no | no |
| P1 | +0.030 | +0.000 [-0.002, +0.002] | no | no |
| depth | +0.450 | -0.007 [-0.016, +0.002] | no | no |
| cost_per_engaged | -0.036 | -0.064 [-0.139, +0.011] | yes | no |

## EEMARL v3 − strict IPPO (decisive folds; descriptive)

| E1 | P1 | depth | cost per engaged |
|---|---|---|---|
| -0.030 [-0.084, +0.023] | -0.000 [-0.002, +0.002] | -0.003 [-0.013, +0.007] | -0.030 [-0.104, +0.045] |

## Reported folds (CL2, CL5; not decisive: their evaluation runs are the development select runs)

| E1 | P1 | depth | cost per engaged |
|---|---|---|---|
| -0.185 [-0.310, -0.059] | -0.001 [-0.002, -0.000] | -0.034 [-0.056, -0.013] | -0.199 [-0.316, -0.082] |

Wording (CRITERIA_v3): the method is MAPPO with counterfactual credit, never plain MAPPO. A pass that comes from the credit rule is a result about the credit rule, not about MAPPO over IPPO. No claim of generalisation to unseen attack families.

Problems: none
