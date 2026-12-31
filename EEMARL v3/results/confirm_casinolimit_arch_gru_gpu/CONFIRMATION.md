# EEMARL v3 encoder study (gru, GPU update): casinolimit

**EXPLORATORY, after the opening: encoder = gru (the confirmation's own GRU), Stage 4's PPO update on the GPU (v3_gpu.py; each cell's DEVICE.json). Decides nothing; the confirmation's verdict is the GRU's (results/confirm_<dataset>_final). The tables use the confirmation's rule only as a common yardstick.** EEMARL v3 encoder study 0.2 (2026-12-30).

EEMARL v3 confirmation 0.2 (2026-12-30); written 2026-12-31T14:45:47. Comparator (a) `joint:predicted_sum+low[start,bastion,meet]`; arms `mappo_cf`, `ippo`; seeds 20-29; decisive folds CL1, CL3, CL4; reported folds CL2, CL5. Split: eval. CRITERIA_v3.md sha256 a81fe7ce43d5 (frozen a81fe7ce43d5).

Every CAM-LDS and CasinoLimit attack was analysed in earlier studies: this is a re-confirmation on new draws (new seeds and bundles), not an independent test on new attacks.

## Levels (mean of the decisive fold means)

| Arm | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| a | 19.477 | 0.013 | 7.200 | 0.700 |
| start | 19.477 | 0.013 | 7.200 | 0.700 |
| mappo_cf | 19.488 | 0.013 | 7.201 | 0.699 |
| ippo | 19.477 | 0.013 | 7.200 | 0.700 |

## EEMARL v3 against comparator (a): the decision (4 tests, Holm)

Meaningful: P(better than (a)) over the paired runs of the decisive folds is at least 0.75 (ties count 1/2; 95% percentile-bootstrap interval, seeds resampled within each fold).

| Endpoint | difference [95% CI] | P(better) [95% CI] (wins/pairs) | Holm p | folds better | guard | passed |
|---|---|---|---|---|---|---|
| E1 | +0.011 [+0.001, +0.022] | 0.58 [0.53, 0.63] (5/30) (no) | 0.1012 (no) | 1/3 (no) | yes | **FAIL** |
| P1 | +0.000 | 0.50 [0.50, 0.50] (0/30) (no) | – (no) | 0/3 (no) | yes | **FAIL** |
| depth | +0.002 [+0.000, +0.003] | 0.58 [0.53, 0.63] (5/30) (no) | 0.1012 (no) | 1/3 (no) | yes | **FAIL** |
| cost_per_engaged | -0.001 [-0.002, -0.000] | 0.60 [0.55, 0.65] (6/30) (no) | 0.1012 (no) | 1/3 (no) | yes | **FAIL** |

## strict IPPO against comparator (a): reported ablation, not decisive

Meaningful: P(better than (a)) over the paired runs of the decisive folds is at least 0.75 (ties count 1/2; 95% percentile-bootstrap interval, seeds resampled within each fold).

| Endpoint | difference [95% CI] | P(better) [95% CI] (wins/pairs) | Holm p | folds better | guard | passed |
|---|---|---|---|---|---|---|
| E1 | +0.000 | 0.50 [0.50, 0.50] (0/30) (no) | – (no) | 0/3 (no) | yes | **FAIL** |
| P1 | +0.000 | 0.50 [0.50, 0.50] (0/30) (no) | – (no) | 0/3 (no) | yes | **FAIL** |
| depth | +0.000 | 0.50 [0.50, 0.50] (0/30) (no) | – (no) | 0/3 (no) | yes | **FAIL** |
| cost_per_engaged | -0.000 [-0.000, +0.000] | 0.55 [0.50, 0.60] (3/30) (no) | 0.3081 (no) | 2/3 (no) | yes | **FAIL** |

## EEMARL v3 against comparator (a) at the first freeze's minima (reported only; they decide nothing)

The first freeze (2026-12-30) required a minimum mean difference instead of P(better). Revision 1 replaced it before any confirmation training (CRITERIA_v3 section 10). 'Would have passed' uses that minimum with the same Holm, fold and guard conditions.

| Endpoint | first freeze's minimum | difference | reached | would have passed |
|---|---|---|---|---|
| E1 | +0.500 | +0.011 [+0.001, +0.022] | no | no |
| P1 | +0.030 | +0.000 | no | no |
| depth | +0.450 | +0.002 [+0.000, +0.003] | no | no |
| cost_per_engaged | -0.035 | -0.001 [-0.002, -0.000] | no | no |

## EEMARL v3 − strict IPPO (decisive folds; descriptive)

| E1 | P1 | depth | cost per engaged |
|---|---|---|---|
| +0.011 [+0.001, +0.022] | +0.000 | +0.002 [+0.000, +0.003] | -0.001 [-0.002, -0.000] |

## Reported folds (CL2, CL5; not decisive: their evaluation runs are the development select runs)

| E1 | P1 | depth | cost per engaged |
|---|---|---|---|
| -0.124 [-0.222, -0.025] | -0.001 [-0.001, +0.000] | -0.029 [-0.046, -0.011] | -0.137 [-0.231, -0.043] |

Wording (CRITERIA_v3): the method is MAPPO with counterfactual credit, never plain MAPPO. A pass that comes from the credit rule is a result about the credit rule, not about MAPPO over IPPO. No claim of generalisation to unseen attack families.

Problems: none
