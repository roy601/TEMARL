# Stage 3b: behaviour cloning of comparator (a) (development data)

EEMARL v3 stage 3b 0.1 (2026-12-28); written 2026-12-31T02:25:50. Teacher `joint:predicted_burn+low[DMZ,LAN,User]`, team scope, folds MF1, MF2, MF3, MF4, MF5, seeds 20-29, the learners' own score bundles. Development data.

**Gate**: within 2% of the teacher on every endpoint: **PASS**. Agreement 0.9999, joint 0.9995.

| Endpoint | BC policy | Teacher | Relative (+ = better) | Within 2% |
|---|---|---|---|---|
| E1 | 10.399 | 10.400 | -0.01% | yes |
| P1 | 0.242 | 0.242 | +0.03% | yes |
| depth | 7.981 | 7.981 | -0.00% | yes |
| cost_per_engaged | 0.732 | 0.732 | +0.01% | yes |

Problems: none
