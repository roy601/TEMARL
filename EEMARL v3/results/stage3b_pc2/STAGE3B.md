# Stage 3b: behaviour cloning of comparator (a) (development data)

EEMARL v3 stage 3b 0.1 (2026-12-28); written 2026-12-28T19:31:44. Teacher `joint:predicted_burn+low[DMZ,LAN,User]`, team scope, folds MF1, MF4, seeds 10-14, the learners' own score bundles. Development data.

**Gate**: within 2% of the teacher on every endpoint: **PASS**. Agreement 0.9995, joint 0.9979.

| Endpoint | BC policy | Teacher | Relative (+ = better) | Within 2% |
|---|---|---|---|---|
| E1 | 11.066 | 11.067 | -0.01% | yes |
| P1 | 0.258 | 0.258 | +0.00% | yes |
| depth | 8.504 | 8.504 | +0.00% | yes |
| cost_per_engaged | 0.701 | 0.701 | +0.00% | yes |

Problems: none
