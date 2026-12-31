# EEMARL v3 encoder study (lstm, GPU update): casinolimit

**EXPLORATORY, after the opening: encoder = lstm instead of the GRU, Stage 4's PPO update on the GPU (v3_gpu.py; each cell's DEVICE.json). Decides nothing; the confirmation's verdict is the GRU's (results/confirm_<dataset>_final). The tables use the confirmation's rule only as a common yardstick.** EEMARL v3 encoder study 0.2 (2026-12-30).

EEMARL v3 confirmation 0.2 (2026-12-30); written 2026-12-31T07:51:52. Comparator (a) `joint:predicted_sum+low[start,bastion,meet]`; arms `mappo_cf`, `ippo`; seeds 20-29; decisive folds CL1, CL3, CL4; reported folds CL2, CL5. Split: eval. CRITERIA_v3.md sha256 a81fe7ce43d5 (frozen a81fe7ce43d5).

Every CAM-LDS and CasinoLimit attack was analysed in earlier studies: this is a re-confirmation on new draws (new seeds and bundles), not an independent test on new attacks.

## Levels (mean of the decisive fold means)

| Arm | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| a | 19.554 | 0.015 | 7.216 | 0.692 |
| start | 19.554 | 0.015 | 7.216 | 0.692 |
| mappo_cf | 19.525 | 0.014 | 7.209 | 0.649 |
| ippo | 19.536 | 0.015 | 7.214 | 0.684 |

## EEMARL v3 against comparator (a): the decision (4 tests, Holm)

Meaningful: P(better than (a)) over the paired runs of the decisive folds is at least 0.75 (ties count 1/2; 95% percentile-bootstrap interval, seeds resampled within each fold).

| Endpoint | difference [95% CI] | P(better) [95% CI] (wins/pairs) | Holm p | folds better | guard | passed |
|---|---|---|---|---|---|---|
| E1 | -0.029 [-0.074, +0.016] | 0.48 [0.43, 0.53] (1/30) (no) | 0.7112 (no) | 0/3 (no) | yes | **FAIL** |
| P1 | -0.001 [-0.002, +0.000] | 0.47 [0.42, 0.50] (0/30) (no) | 0.7112 (no) | 0/3 (no) | yes | **FAIL** |
| depth | -0.006 [-0.017, +0.005] | 0.48 [0.43, 0.53] (1/30) (no) | 0.7112 (no) | 0/3 (no) | yes | **FAIL** |
| cost_per_engaged | -0.043 [-0.107, +0.021] | 0.53 [0.45, 0.62] (4/30) (no) | 0.7112 (no) | 2/3 (no) | yes | **FAIL** |

## strict IPPO against comparator (a): reported ablation, not decisive

Meaningful: P(better than (a)) over the paired runs of the decisive folds is at least 0.75 (ties count 1/2; 95% percentile-bootstrap interval, seeds resampled within each fold).

| Endpoint | difference [95% CI] | P(better) [95% CI] (wins/pairs) | Holm p | folds better | guard | passed |
|---|---|---|---|---|---|---|
| E1 | -0.018 [-0.059, +0.023] | 0.48 [0.45, 0.50] (0/30) (no) | 1.0000 (no) | 0/3 (no) | yes | **FAIL** |
| P1 | +0.000 | 0.50 [0.50, 0.50] (0/30) (no) | – (no) | 0/3 (no) | yes | **FAIL** |
| depth | -0.001 [-0.004, +0.002] | 0.48 [0.45, 0.50] (0/30) (no) | 1.0000 (no) | 0/3 (no) | yes | **FAIL** |
| cost_per_engaged | -0.008 [-0.025, +0.010] | 0.50 [0.42, 0.58] (3/30) (no) | 1.0000 (no) | 1/3 (no) | yes | **FAIL** |

## EEMARL v3 against comparator (a) at the first freeze's minima (reported only; they decide nothing)

The first freeze (2026-12-30) required a minimum mean difference instead of P(better). Revision 1 replaced it before any confirmation training (CRITERIA_v3 section 10). 'Would have passed' uses that minimum with the same Holm, fold and guard conditions.

| Endpoint | first freeze's minimum | difference | reached | would have passed |
|---|---|---|---|---|
| E1 | +0.500 | -0.029 [-0.074, +0.016] | no | no |
| P1 | +0.030 | -0.001 [-0.002, +0.000] | no | no |
| depth | +0.450 | -0.006 [-0.017, +0.005] | no | no |
| cost_per_engaged | -0.035 | -0.043 [-0.107, +0.021] | yes | no |

## EEMARL v3 − strict IPPO (decisive folds; descriptive)

| E1 | P1 | depth | cost per engaged |
|---|---|---|---|
| -0.011 [-0.072, +0.050] | -0.001 [-0.002, +0.000] | -0.005 [-0.016, +0.007] | -0.035 [-0.102, +0.032] |

## Reported folds (CL2, CL5; not decisive: their evaluation runs are the development select runs)

| E1 | P1 | depth | cost per engaged |
|---|---|---|---|
| -0.071 [-0.155, +0.013] | -0.001 [-0.001, +0.000] | -0.020 [-0.038, -0.001] | -0.095 [-0.186, -0.004] |

Wording (CRITERIA_v3): the method is MAPPO with counterfactual credit, never plain MAPPO. A pass that comes from the credit rule is a result about the credit rule, not about MAPPO over IPPO. No claim of generalisation to unseen attack families.

Problems: none
