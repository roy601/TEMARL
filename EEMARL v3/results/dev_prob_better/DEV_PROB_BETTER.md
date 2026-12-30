# P(better than comparator (a)) on development data (CRITERIA_v3 section 7)

Development data only (folds MF1 and MF4, seeds 10-14, select runs): not a result of the confirmation. Computed with `v3_confirm.prob_better`, the confirmation's own function (ties 1/2; 2000 stratified percentile-bootstrap resamples). Meaningful in the confirmation: P(better) >= 0.75 on 30 paired runs.

## Stage 4 0.3 (PC 2): EEMARL v3 (mappo_cf) − (a)

| Endpoint | mean gain (better sign) | P(better) [95% CI] | wins/pairs |
|---|---|---|---|
| E1 | +0.253 | 0.95 [0.85, 1.00] | 9/10 |
| P1 | +0.069 | 0.95 [0.85, 1.00] | 9/10 |
| depth | +0.544 | 0.95 [0.85, 1.00] | 9/10 |
| cost_per_engaged | +0.115 | 0.95 [0.85, 1.00] | 9/10 |

## Stage 4 0.3 (PC 2): strict IPPO (ippo) − (a)

| Endpoint | mean gain (better sign) | P(better) [95% CI] | wins/pairs |
|---|---|---|---|
| E1 | -0.060 | 0.20 [0.00, 0.40] | 1/10 |
| P1 | -0.001 | 0.40 [0.25, 0.55] | 1/10 |
| depth | +0.007 | 0.50 [0.30, 0.70] | 3/10 |
| cost_per_engaged | +0.025 | 0.70 [0.55, 0.85] | 6/10 |

## Stage 4 0.4, budget x3 (PC 2): EEMARL v3 (mappo_cf) − (a)

| Endpoint | mean gain (better sign) | P(better) [95% CI] | wins/pairs |
|---|---|---|---|
| E1 | +0.330 | 0.90 [0.70, 1.00] | 9/10 |
| P1 | +0.079 | 1.00 [1.00, 1.00] | 10/10 |
| depth | +0.628 | 1.00 [1.00, 1.00] | 10/10 |
| cost_per_engaged | +0.119 | 1.00 [1.00, 1.00] | 10/10 |

## Stage 4 0.4, budget x3 (PC 2): strict IPPO (ippo) − (a)

| Endpoint | mean gain (better sign) | P(better) [95% CI] | wins/pairs |
|---|---|---|---|
| E1 | -0.036 | 0.45 [0.20, 0.70] | 4/10 |
| P1 | +0.015 | 0.80 [0.60, 0.95] | 7/10 |
| depth | +0.151 | 0.80 [0.60, 0.95] | 7/10 |
| cost_per_engaged | +0.058 | 0.85 [0.65, 1.00] | 8/10 |

## Stage 4 0.5 (PC 1): EEMARL v3 (mappo_cf) − (a)

| Endpoint | mean gain (better sign) | P(better) [95% CI] | wins/pairs |
|---|---|---|---|
| E1 | +0.255 | 1.00 [1.00, 1.00] | 10/10 |
| P1 | +0.072 | 1.00 [1.00, 1.00] | 10/10 |
| depth | +0.629 | 1.00 [1.00, 1.00] | 10/10 |
| cost_per_engaged | +0.122 | 1.00 [1.00, 1.00] | 10/10 |

