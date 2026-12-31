# Stage 3b: behaviour cloning of comparator (a) (development data)

EEMARL v3 stage 3b 0.1 (2026-12-28); written 2026-12-31T11:04:33. Teacher `joint:predicted_burn+low[DMZ,LAN,User]`, team scope, folds MF1, MF2, MF3, MF4, MF5, seeds 20-29, the learners' own score bundles. Development data.

**Gate**: within 2% of the teacher on every endpoint: **PASS**. Agreement 0.9998, joint 0.9991.

| Endpoint | BC policy | Teacher | Relative (+ = better) | Within 2% |
|---|---|---|---|---|
| E1 | 10.416 | 10.418 | -0.01% | yes |
| P1 | 0.258 | 0.258 | -0.06% | yes |
| depth | 8.325 | 8.325 | -0.01% | yes |
| cost_per_engaged | 0.726 | 0.726 | +0.00% | yes |

Problems: none
