# Stage 3: behaviour cloning of the decision rule (development data)

EEMARL v3 stage 3 0.2 (2026-12-27); written 2026-12-27T01:02:15. CAM-LDS, folds MF1, MF4, seeds 10-19, the learners' own score bundles (select runs, 240 per seed). Development data, not an independent evaluation.

**Gate** (PLAN.md Stage 3): `bc_team_joint` within 2% of its rule on every endpoint: **FAIL**.

| Arm | Scope | Teacher | Cells | Agreement (honeypot-ticks) | Joint action agreement | Training accuracy |
|---|---|---|---|---|---|---|
| bc_team_joint | team | joint:predicted | 20 | 0.9903 | 0.9674 | 0.9994 |
| bc_local_joint | local | joint:predicted | 20 | 0.9410 | 0.7833 | 0.9644 |
| bc_local_independent | local | independent:predicted | 20 | 0.9965 | 0.9865 | 1.0000 |

| Arm | Endpoint | BC policy | Teacher | BC − teacher [95% interval] | Relative (+ = better) | Within 2% |
|---|---|---|---|---|---|---|
| bc_team_joint | E1 | 10.518 | 10.666 | -0.148 [-0.175, -0.121] | -1.39% | yes |
| bc_team_joint | P1 | 0.248 | 0.257 | -0.009 [-0.013, -0.006] | -3.67% | **no** |
| bc_team_joint | depth | 8.117 | 8.205 | -0.088 [-0.114, -0.063] | -1.07% | yes |
| bc_team_joint | cost_per_engaged | 0.637 | 0.636 | 0.001 [-0.001, 0.004] | -0.22% | yes |
| bc_local_joint | E1 | 9.699 | 10.666 | -0.967 [-1.127, -0.807] | -9.07% | **no** |
| bc_local_joint | P1 | 0.219 | 0.257 | -0.038 [-0.044, -0.032] | -14.72% | **no** |
| bc_local_joint | depth | 7.682 | 8.205 | -0.523 [-0.586, -0.460] | -6.37% | **no** |
| bc_local_joint | cost_per_engaged | 0.641 | 0.636 | 0.005 [-0.001, 0.011] | -0.78% | yes |
| bc_local_independent | E1 | 9.840 | 9.763 | 0.077 [0.050, 0.104] | +0.79% | yes |
| bc_local_independent | P1 | 0.217 | 0.209 | 0.008 [0.004, 0.012] | +4.03% | yes |
| bc_local_independent | depth | 7.675 | 7.690 | -0.015 [-0.030, 0.001] | -0.19% | yes |
| bc_local_independent | cost_per_engaged | 0.634 | 0.631 | 0.004 [0.002, 0.006] | -0.59% | yes |

Frozen learners on the same bundles (reference, not part of the gate):

| Learner | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| strict_IPPO C00 | 10.541 | 0.313 | 6.949 | 0.713 |
| MAPPO_CF_silent C10 | 11.051 | 0.376 | 8.840 | 0.714 |
| IPPO_CF_strict C10 | 10.715 | 0.345 | 8.076 | 0.810 |

Problems: none
