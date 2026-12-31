# Stage 3b: behaviour cloning of comparator (a) (development data)

EEMARL v3 stage 3b 0.1 (2026-12-28); written 2026-12-31T00:16:37. Teacher `joint:predicted_burn+low[DMZ,LAN,User]`, team scope, folds MF1, MF2, MF3, MF4, MF5, seeds 20-29, the learners' own score bundles. Development data.

**Gate**: within 2% of the teacher on every endpoint: **PASS**. Agreement 0.9999, joint 0.9996.

| Endpoint | BC policy | Teacher | Relative (+ = better) | Within 2% |
|---|---|---|---|---|
| E1 | 10.230 | 10.231 | -0.01% | yes |
| P1 | 0.275 | 0.275 | -0.01% | yes |
| depth | 8.328 | 8.330 | -0.02% | yes |
| cost_per_engaged | 0.747 | 0.747 | +0.00% | yes |

Problems: none
