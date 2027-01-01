# Stage 1: independent reward ledger

Episodes reconciled tick by tick: 17748 (saved rule audit rows + initial/final/selected learner rows).
Every tick: recomputed cost, team reward, engagement, engaged exposure, failed-decoy exposure, goal loss and
depth agree exactly with the stored trace. Values below: macro mean per bundle over 7 scenarios.

| Population | engaged | new tech | exposures | chain | goal losses | cost | return R(1.0) | R(0.5) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| learned:MAPPO_CF:final | 7.41 | 6.31 | 0.36 | 0.00 | 1.65 | 3.86 | -0.15 | 1.78 |
| learned:MAPPO_CF:initial | 5.20 | 4.65 | 0.39 | 0.00 | 1.74 | 11.09 | -11.86 | -6.32 |
| learned:MAPPO_CF:selected | 7.37 | 6.32 | 0.38 | 0.00 | 1.67 | 5.04 | -1.57 | 0.95 |
| learned:independent_IPPO:final | 6.84 | 5.92 | 0.34 | 0.00 | 1.66 | 2.97 | -0.21 | 1.27 |
| learned:independent_IPPO:initial | 5.20 | 4.65 | 0.39 | 0.00 | 1.74 | 11.09 | -11.86 | -6.32 |
| learned:independent_IPPO:selected | 6.75 | 5.89 | 0.34 | 0.00 | 1.68 | 3.39 | -0.86 | 0.84 |
| rule:fixed_1 | 5.49 | 4.87 | 0.31 | 0.00 | 1.86 | 7.76 | -8.26 | -4.38 |
| rule:fixed_4 | 7.16 | 6.08 | 0.51 | 0.00 | 1.43 | 9.01 | -5.47 | -0.97 |
| rule:local_greedy | 8.19 | 5.32 | 0.76 | 0.00 | 1.81 | 13.85 | -13.22 | -6.30 |
| rule:no_handoffs | 5.04 | 4.12 | 1.12 | 0.00 | 1.74 | 11.20 | -16.35 | -10.75 |
| rule:protocol | 6.83 | 4.00 | 1.23 | 0.24 | 1.72 | 12.83 | -16.50 | -10.09 |

## Earlier scratch half-cost numbers re-derived from this ledger

| Population | earlier R(1.0) | ledger R(1.0) | earlier R(0.5) | ledger R(0.5) | agrees |
|---|---:|---:|---:|---:|---|
| learned:MAPPO_CF:selected | -1.57 | -1.569 | 0.95 | 0.949 | yes |
| learned:independent_IPPO:selected | -0.86 | -0.858 | 0.84 | 0.838 | yes |
| rule:fixed_4 | -5.47 | -5.474 | -0.97 | -0.969 | yes |
| rule:protocol | -16.5 | -16.504 | -10.09 | -10.091 | yes |
