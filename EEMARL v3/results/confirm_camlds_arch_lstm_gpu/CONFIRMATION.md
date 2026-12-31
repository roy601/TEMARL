# EEMARL v3 encoder study (lstm, GPU update): camlds

**EXPLORATORY, after the opening: encoder = lstm instead of the GRU, Stage 4's PPO update on the GPU (v3_gpu.py; each cell's DEVICE.json). Decides nothing; the confirmation's verdict is the GRU's (results/confirm_<dataset>_final). The tables use the confirmation's rule only as a common yardstick.** EEMARL v3 encoder study 0.2 (2026-12-30).

EEMARL v3 confirmation 0.2 (2026-12-30); written 2026-12-31T02:12:46. Comparator (a) `joint:predicted_burn+low[DMZ,LAN,User]`; arms `mappo_cf`, `ippo`; seeds 20-29; decisive folds MF1, MF3, MF4; reported folds MF2, MF5. Split: eval. CRITERIA_v3.md sha256 a81fe7ce43d5 (frozen a81fe7ce43d5).

Every CAM-LDS and CasinoLimit attack was analysed in earlier studies: this is a re-confirmation on new draws (new seeds and bundles), not an independent test on new attacks.

## Levels (mean of the decisive fold means)

| Arm | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| a | 10.006 | 0.268 | 8.216 | 0.753 |
| start | 10.005 | 0.268 | 8.216 | 0.753 |
| mappo_cf | 10.186 | 0.332 | 8.812 | 0.587 |
| ippo | 9.993 | 0.280 | 8.234 | 0.710 |

## EEMARL v3 against comparator (a): the decision (4 tests, Holm)

Meaningful: P(better than (a)) over the paired runs of the decisive folds is at least 0.75 (ties count 1/2; 95% percentile-bootstrap interval, seeds resampled within each fold).

| Endpoint | difference [95% CI] | P(better) [95% CI] (wins/pairs) | Holm p | folds better | guard | passed |
|---|---|---|---|---|---|---|
| E1 | +0.180 [+0.049, +0.312] | 0.63 [0.50, 0.77] (19/30) (no) | 0.0093 | 2/3 (no) | yes | **FAIL** |
| P1 | +0.064 [+0.057, +0.072] | 0.97 [0.90, 1.00] (29/30) | 0.0000 | 3/3 | yes | **PASS** |
| depth | +0.595 [+0.514, +0.676] | 0.90 [0.80, 1.00] (27/30) | 0.0000 | 3/3 | yes | **PASS** |
| cost_per_engaged | -0.166 [-0.171, -0.162] | 1.00 [1.00, 1.00] (30/30) | 0.0000 | 3/3 | yes | **PASS** |

## strict IPPO against comparator (a): reported ablation, not decisive

Meaningful: P(better than (a)) over the paired runs of the decisive folds is at least 0.75 (ties count 1/2; 95% percentile-bootstrap interval, seeds resampled within each fold).

| Endpoint | difference [95% CI] | P(better) [95% CI] (wins/pairs) | Holm p | folds better | guard | passed |
|---|---|---|---|---|---|---|
| E1 | -0.013 [-0.076, +0.050] | 0.45 [0.32, 0.58] (9/30) (no) | 0.8467 (no) | 1/3 (no) | yes | **FAIL** |
| P1 | +0.012 [+0.005, +0.020] | 0.67 [0.57, 0.77] (12/30) (no) | 0.0087 | 3/3 | yes | **FAIL** |
| depth | +0.018 [-0.028, +0.063] | 0.52 [0.38, 0.65] (9/30) (no) | 0.8467 (no) | 2/3 (no) | yes | **FAIL** |
| cost_per_engaged | -0.043 [-0.064, -0.022] | 0.73 [0.60, 0.87] (18/30) (no) | 0.0014 | 3/3 | yes | **FAIL** |

## EEMARL v3 against comparator (a) at the first freeze's minima (reported only; they decide nothing)

The first freeze (2026-12-30) required a minimum mean difference instead of P(better). Revision 1 replaced it before any confirmation training (CRITERIA_v3 section 10). 'Would have passed' uses that minimum with the same Holm, fold and guard conditions.

| Endpoint | first freeze's minimum | difference | reached | would have passed |
|---|---|---|---|---|
| E1 | +0.500 | +0.180 [+0.049, +0.312] | no | no |
| P1 | +0.030 | +0.064 [+0.057, +0.072] | yes | yes |
| depth | +0.500 | +0.595 [+0.514, +0.676] | yes | yes |
| cost_per_engaged | -0.038 | -0.166 [-0.171, -0.162] | yes | yes |

## EEMARL v3 − strict IPPO (decisive folds; descriptive)

| E1 | P1 | depth | cost per engaged |
|---|---|---|---|
| +0.193 [+0.066, +0.320] | +0.052 [+0.042, +0.062] | +0.578 [+0.496, +0.659] | -0.123 [-0.144, -0.102] |

## Reported folds (MF2, MF5; not decisive: their evaluation runs are the development select runs)

| E1 | P1 | depth | cost per engaged |
|---|---|---|---|
| +0.535 [+0.384, +0.686] | +0.056 [+0.039, +0.073] | +0.553 [+0.425, +0.680] | -0.125 [-0.155, -0.095] |

Wording (CRITERIA_v3): the method is MAPPO with counterfactual credit, never plain MAPPO. A pass that comes from the credit rule is a result about the credit rule, not about MAPPO over IPPO. No claim of generalisation to unseen attack families.

Problems: none
