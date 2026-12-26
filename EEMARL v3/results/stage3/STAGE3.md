# Stage 3: behaviour cloning of the decision rule (development data)

EEMARL v3 stage 3 0.3 (2026-12-27); written 2026-12-27T01:41:15. CAM-LDS, folds MF1, MF4, seeds 10-19, the learners' own score bundles (select runs, 240 per seed). Development data, not an independent evaluation.

**Gate** (PLAN.md Stage 3): `bc_team_joint` within 2% of its rule on every endpoint: **PASS**.

| Arm | Scope | Teacher | Cells | Agreement (honeypot-ticks) | Joint action agreement | Training accuracy |
|---|---|---|---|---|---|---|
| bc_team_joint | team | joint:predicted | 20 | 0.9994 | 0.9978 | 1.0000 |
| bc_local_joint | local | joint:predicted | 20 | 0.9569 | 0.8295 | 0.9519 |
| bc_local_independent | local | independent:predicted | 20 | 1.0000 | 1.0000 | 1.0000 |

| Arm | Endpoint | BC policy | Teacher | BC − teacher [95% interval] | Relative (+ = better) | Within 2% |
|---|---|---|---|---|---|---|
| bc_team_joint | E1 | 10.665 | 10.666 | -0.001 [-0.003, 0.000] | -0.01% | yes |
| bc_team_joint | P1 | 0.257 | 0.257 | -0.000 [-0.001, 0.000] | -0.14% | yes |
| bc_team_joint | depth | 8.202 | 8.205 | -0.003 [-0.005, 0.000] | -0.03% | yes |
| bc_team_joint | cost_per_engaged | 0.636 | 0.636 | -0.000 [-0.000, -0.000] | +0.01% | yes |
| bc_local_joint | E1 | 9.763 | 10.666 | -0.903 [-0.994, -0.811] | -8.46% | **no** |
| bc_local_joint | P1 | 0.209 | 0.257 | -0.048 [-0.054, -0.043] | -18.82% | **no** |
| bc_local_joint | depth | 7.690 | 8.205 | -0.515 [-0.584, -0.447] | -6.28% | **no** |
| bc_local_joint | cost_per_engaged | 0.631 | 0.636 | -0.005 [-0.011, 0.000] | +0.84% | yes |
| bc_local_independent | E1 | 9.763 | 9.763 | 0.000 [–, –] | +0.00% | yes |
| bc_local_independent | P1 | 0.209 | 0.209 | 0.000 [–, –] | +0.00% | yes |
| bc_local_independent | depth | 7.690 | 7.690 | 0.000 [–, –] | +0.00% | yes |
| bc_local_independent | cost_per_engaged | 0.631 | 0.631 | 0.000 [–, –] | -0.00% | yes |

Frozen learners on the same bundles (reference, not part of the gate):

| Learner | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| strict_IPPO C00 | 10.541 | 0.313 | 6.949 | 0.713 |
| MAPPO_CF_silent C10 | 11.051 | 0.376 | 8.840 | 0.714 |
| IPPO_CF_strict C10 | 10.715 | 0.345 | 8.076 | 0.810 |

Problems: none
