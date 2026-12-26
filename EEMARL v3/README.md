# EEMARL v3

The plan to make EEMARL win on E1, P1, depth and cost per engaged command on both CAM-LDS and CasinoLimit is in
`PLAN.md`. This folder is new. **No file outside it is edited**: the frozen code of EEMARL v.1, the v2 pilot
(concurrent simulator, multifront, tuning study, CasinoLimit transfer and mission) and CL-D1.0 is imported read-only,
and its own byte identity is part of every v3 code identity.

Status (2026-12-26): **Stage 0 done** (world wiring, 30 checks pass) and **Stage 1 done on development data**
(headroom: GO on all four endpoints on both datasets with privileged information; result and its meaning in PLAN.md
section 5.1). Nothing is frozen and no evaluation run has been read.

## Files

| File | Role |
|---|---|
| `PLAN.md` | Diagnosis, fixed world rules, data rule, stages with gates, components, decision rule, risks |
| `v3_setup.py` | Import first. `load("camlds")` or `load("casinolimit", goal)`: one world per process, frozen code read-only |
| `v3_goal.py` | CasinoLimit's trace-grounded goal (target = Tushit Roy's rule; goal commands: privesc, arrival, all, none) |
| `v3_knowledge.py` | Deployable burn posterior from decoy logs (Bayes rule on the declared world model) and a calibration helper |
| `v3_rules.py` | Rules by information level on top of the frozen `concurrent/heuristics.py`: deployable (`allowed` = answer the last command, `lookup` = expected scores of the next command under a count model fitted on the fold's training runs, `_burn` and `_sum` variants) and privileged (`zone`, `tech`, `current`, `current_goal`, `_burn` variants) |
| `v3_headroom.py` | Stage 1: every rule on the learners' own development score bundles, paired by seed; gates against best_fixed, the best deployable rule and the frozen learners |
| `test_v3.py` | Stage 0 checks: 28 checks in three groups (regression, leakage, goal) |
| `Run-Headroom.ps1` | The same as below on any computer (PC 1 optional: no GPU, no encoder) |
| `results/headroom/<dataset>_<goal>/` | `HEADROOM.md`, `HEADROOM.json`, one JSON per (fold, seed) job |

## Commands

```
python test_v3.py                                              # all checks (three processes)
python v3_headroom.py --dataset camlds --workers 6
python v3_headroom.py --dataset casinolimit --goal privesc --workers 6     # also: arrival, all, none
python v3_headroom.py --dataset camlds --smoke                  # tiny run into results/headroom_smoke/
```

## What the checks show

- **Regression.** v3 reproduces exactly the P1 study's committed privileged-rule results (MF1 and MF4, both
  coordinations, through the frozen classes and through v3's names: P1, E1 and exposed share, 8 comparisons). It
  reproduces the frozen best-fixed tables of the confirmation (CAM-LDS) and transfer (CasinoLimit) references to 1e-12
  (six fixed responses × two seeds × two folds per dataset group). It also gives tick by tick the frozen heuristics'
  actions for the three frozen information levels and both coordinations.
- **Leakage.** Deployable rules run with a simulator proxy that answers only response scores, and act identically. Every
  privileged rule is refused by the proxy (positive control). The lookup levels' count model is fitted on exactly the
  fold's encoder training runs, never on a select or evaluation run, and matches a hand computation. The burn posterior
  ignores every field a defender cannot log (exposed, wired, reward, ...).
- **Goal.** CasinoLimit's goal keeps every frozen uniform, agrees with the mission's target rule on all 114 attackers, and
  never enters an actor input before it ends a stream.
