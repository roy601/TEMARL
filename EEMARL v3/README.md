# EEMARL v3

The plan to make EEMARL win on E1, P1, depth and cost per engaged command on both CAM-LDS and CasinoLimit is in
`PLAN.md`. This folder is new. **No file outside it is edited**: the frozen code of EEMARL v.1, the v2 pilot
(concurrent simulator, multifront, tuning study, CasinoLimit transfer and mission) and CL-D1.0 is imported read-only,
and its own byte identity is part of every v3 code identity.

Status (2026-12-29): **Stage 0 done**, **Stage 1 done on development data** (headroom: GO on all four endpoints on
both datasets with privileged information; PLAN.md section 5.1), **Stage 2 first pass done** (encoder v3 0.2 judged as a decision rule; gate in PLAN.md section 5.2: G1 passes on CAM-LDS (+1.65 E1 over the lookup) and fails on CasinoLimit (+0.56); G2 and G4 pass; G3 fails (no predictor beats repeat_previous on unseen attack families); reports in `results/stage2/`). **Audit code done** (the reviewer's five missing checks: coordination factorial, matched spending and Pareto frontier, own vs shared burn log, stronger leakage tests, result verifier; PLAN.md section 5.3); 62 checks pass; audit run on PC 1: every saved result replays identically on both PCs; joint coordination is mostly partner provision, not only more spending; no deployable rule dominates a frozen learner; the burn posterior needs a shared decoy log. **Stage 3 (CAM-LDS only, 2026-12-27)**: behaviour cloning of `joint:predicted` from decision features and deception memory. 0.2 full run on PC 1: gate FAIL on P1 (−3.7%, almost all MF4; archived in `results/stage3_iterations/v0.2/`). 0.3: the BC actor reads only the rule's own inputs (a rule branch; the extra branch starts at zero for Stage 4) plus each zone's place in the slot order; 10 checks pass; full run on PC 1: **gate PASS** (every endpoint within 0.14% of the teacher); a local actor imitating the joint rule gives exactly the independent rule in all 20 cells (PLAN.md section 5.4). **Stage 4 pilot (2026-12-27, team inputs, the study owner's decision)**: 11 checks pass, smoke passes; PC 1 ran 20 of the 60 cells (`mappo_cf` only) and then became unavailable; all 60 cells ran on PC 2 from Stage 3 starts rebuilt there (`Run-Stage4-Rebuild.ps1`). Result (development data): the counterfactual credit rule improves the start on all four endpoints (`ippo_cf` − `ippo` at w0.125: E1 +0.34, P1 +0.040, depth +0.35, cost −0.040); the central critic adds nothing on top of it; E1 stays below comparator (a) (best −0.13), with P1 and cost better (PLAN.md section 5.5). **Stage 4 0.2 pilot done on PC 2** (one change: the KL anchor is released at a quarter of the budget instead of half; scale 0.125 only; 30 cells from 0.1's starts; 12 checks pass): small gains over 0.1, none significant (credit arms +0.08 E1); `ippo_cf` ties comparator (a) on E1 (−0.04 [−0.23, +0.14]) with P1 +0.046 and cost −0.235; the central critic still adds nothing (PLAN.md section 5.6). **Stage 4 0.3 (2026-12-28)**: comparator (a) = `joint:predicted_burn+low[DMZ,LAN,User]` (Stage 1 zone-standing addendum: a standing decoy in Admin adds nothing and costs +0.09 per engaged command); warm start = Stage 3b's BC clone of (a); C10 for the credit arms and C00 for strict IPPO (the frozen tuning study's choices); c* = the start's cost; budget x2 (PLAN.md section 5.7). **0.3 done on PC 2** (30 cells, development data): `mappo_cf` is above comparators (a) and (b) on all four endpoints in both folds, and reaches the provisional minimum on P1 (+0.069), depth (+0.54) and cost (−16% against (a)), but not on E1 (+0.25 against (a), +0.31 against (b)); `mappo_cf` = `ippo_cf`, so the gain is the credit rule's (PLAN.md section 5.8). **Stage 4 0.4 done on PC 2** (0.3 with the budget x3, 1020 updates; same starts, development data): `mappo_cf` − (a) E1 +0.33 (minimum +0.5 not reached), P1 +0.079, depth +0.63, cost −17%; +0.08 E1 over 0.3, not significant, so the budget lever is used up; the central critic still adds nothing over the credit rule (PLAN.md section 5.9). **Decisions of 2026-12-29** (PLAN.md section 5.9): one last lever with a stop rule; only comparator (a) decides (strict IPPO is a reported ablation); the method is EEMARL v3; `ippo_cf` is not run in the confirmation; CasinoLimit stays in it. **Stage 4 0.5 (2026-12-29, built, not yet run)**: one new arm, `mappo_cf_priv` = `mappo_cf` whose central critic also reads a privileged block (the attacks' next command and zone, the target, the commands left; training only), at 0.3's settings, 10 cells, plus 2 reproduction cells of `mappo_cf` that must equal 0.3's; stop rule: E1 +0.5 against (a). CasinoLimit goal rule: `privesc` (the study
owner's decision). Nothing is frozen and no evaluation run has been read.

## Files

| File | Role |
|---|---|
| `PLAN.md` | Diagnosis, fixed world rules, data rule, stages with gates, components, decision rule, risks |
| `v3_setup.py` | Import first. `load("camlds")` or `load("casinolimit", goal)`: one world per process, frozen code read-only |
| `v3_goal.py` | CasinoLimit's trace-grounded goal (target = Tushit Roy's rule; goal commands: privesc, arrival, all, none) |
| `v3_knowledge.py` | Deployable burn posterior from decoy logs (Bayes rule on the declared world model) and a calibration helper |
| `v3_rules.py` | Rules by information level on top of the frozen `concurrent/heuristics.py`: deployable (`allowed` = answer the last command; `lookup` and `lookup2` = expected scores of the next command under first- and second-order count models fitted on the fold's training runs; `predicted` = encoder v3's predicted scores, run live on the logged commands; `_burn`, `_sum` and `+low` variants) and privileged (`zone`, `tech`, `current`, `current_goal`, `_burn` variants). `STAGE1_RULES` and `STAGE2_RULES` are the rule lists of the two stages. Audit names: any of the 8 combinations `<slot>.<denied>.<partner>` of the coordination parts, a price `@p` (scores minus p × cost; p < 0 is a subsidy: spending curves), own-decoy-log burn levels `*_burn_own`; `audit_rules()` |
| `v3_encoder.py` | Stage 2: encoder v3 (GRU with copy gates; heads: next response scores, techniques, zone change, goal hazard; novelty fallback), trained per development fold on its training runs only; numpy predictor used by the rules; select-run metrics against repeat_previous and the count lookups; held-out-scenario check (CAM-LDS) |
| `v3_headroom.py` | Stage 1 (`--stage 1`, default), Stage 2 (`--stage 2`) and the audit (`--stage audit`, also records the own-log burn calibration and both logs' calibration on the decision-relevant (honeypot, attack-in-view) pairs): rules on the learners' own development score bundles, paired by seed; gates against best_fixed, the best deployable rule and the frozen learners. A missing frozen learner file now stops the analysis |
| `v3_stage2.py` | Stage 2 gate G1–G4 from the encoder and decision-rule files, plus a regression check against Stage 1 (no simulation) |
| `v3_audit.py` | Audit analysis (no simulation): coordination factorial, matched-spending comparison and Pareto frontier of the same rule's four outcomes, own vs shared burn log; regression against Stage 2 |
| `v3_stage3.py` | Stage 3 (CAM-LDS): decision features (own zone block, the four zone blocks with each zone's want, up to three attack slots with encoder v3's predictions, burn posterior, goal hazard), deception memory, team / local information scope, two hand decoders (sufficiency: from all features and from the rule inputs alone), the BC actor (0.3: rule branch on the rule's inputs + extra branch on every input, zero at the start; DeepSets over attack slots), DAgger behaviour cloning on training bundles, greedy scoring with the teacher on the learners' development score bundles, gate report |
| `test_stage3.py` | Stage 3 checks (10: sufficiency, teacher, leakage: score-only proxy, future perturbation, local scope; memory; scoring path; the BC actor reads only the rule inputs; slot-order invariance; determinism); writes `results/SELFTEST_STAGE3.json` |
| `Run-Stage3.ps1` | Stage 3 on PC 1: selftest, smoke, 60 cells, gate report (keeps the computer awake; the `actor.pt` files stay there for Stage 4) |
| `v3_stage3b.py` | Stage 3b: BC clone of comparator (a) (`joint:predicted_burn` + standing decoys in DMZ, LAN, User; Stage 3's features on the base rule's wants, rule branch + own zone), Stage 3's gate; also the Stage 1 zone-standing addendum (`--addendum`, every zone subset, seeds 10-19) |
| `test_stage3b.py` | Stage 3b checks (5: zone standing = '+low' / base, labels = teacher and the 60 rule inputs suffice, decoder through play, actor reads only its rule inputs under BC, determinism); writes `results/SELFTEST_STAGE3B.json` |
| `Run-Stage4-v05.ps1` | Stage 4 0.5 on PC 2: selftests (3, 3b, 4), both smokes, Stage 3b (reused if there; stops if its gate fails), 10 `mappo_cf_priv` cells + 2 reproduction cells, report (with the stop-rule line) and `EXTRA.md` (0.5 − 0.3 and the reproduction check against `results/stage4_v03_<tag>`) in `results/stage4_v05_<tag>` |
| `Run-Stage4-v04.ps1` | HISTORY: Stage 4 0.4 on PC 2 (`results/stage4_v04_pc2`); stops unless `v3_stage4.py` is 0.4 |
| `Run-Stage4-v03.ps1` | HISTORY: Stage 4 0.3 on PC 2 (`results/stage4_v03_pc2`); stops unless `v3_stage4.py` is 0.3 |
| `v3_stage4.py` | Stage 4 development pilot (CAM-LDS, team inputs; 0.5: the arm `mappo_cf_priv`, a privileged central critic, at 0.3's settings, `--repro` for the reproduction cells; 0.4: 0.3 with the budget x3, 1020 updates; 0.3: from Stage 3b's clone of comparator (a), each arm's tuned configuration, c* = the start's cost, budget x2); before 0.3: PPO from Stage 3's BC actors; arms `mappo_cf` (central critic + counterfactual credit for the team terms + own cost as a local term), `ippo` (strict IPPO: local critic, GAE) and `ippo_cf` (attribution: local critic + the same credit); cost Lagrangian, warm start (BC logits x 0.25 or 0.125, exact), KL anchor, critic warm-up, guarded checkpoint selection with the start as a candidate; compaction of the shared encoder state tree for parallel bundles; report with contrasts, the frozen learners and PLAN 8.2's draft comparator (a) |
| `test_stage4.py` | Stage 4 checks (15: fork, shadow step, compaction, Lagrangian, counterfactual credit against an independent replay, critic inputs, the privileged block against the simulator's next step, the privileged arm changes only the critic, warm-start exactness, critic warm-up, KL anchor schedule with the budget and checkpoint spacing, tuned configurations, selection rule, determinism and development runs only); writes `results/SELFTEST_STAGE4.json` |
| `Run-Stage4.ps1` | HISTORY: Stage 4 pilot on PC 1: checks the 20 Stage 3 actors, selftest, smoke, the pilot's cells (0.2: 30; 0.1 ran 60), report in `results/stage4_v02` (keeps the computer awake); stops unless `v3_stage4.py` is 0.1 or 0.2 |
| `v3_stage4_rebuild.py` | Stage 4 on a computer without PC 1's Stage 3 actors: retrains the `bc_team_joint` starts of seeds 10-14 with the unchanged Stage 3 code into `results/stage3_<tag>/`, compares them with the committed Stage 3 cells (`START_CHECK.json`), runs every Stage 4 arm from them with the unchanged Stage 4 code into `results/stage4_<tag>/` (jobs seed first), report there |
| `v3_stage4_extra.py` | Stage 4 pilot numbers the report does not hold (ippo_cf − comparator (a), PC 2 vs PC 1 `mappo_cf`, this version − the previous one per arm with a same-start check (0.2 − 0.1, 0.4 − 0.3), selection curves, since its 0.3 the critic's explained variance, and since its 0.4 `--pair NEW=OLD` (0.5 − 0.3) and the reproduction check); reads saved cells; writes `EXTRA.md`, `EXTRA.json` in the pilot's folder |
| `v3_stage4c.py` | Stage 4C (2026-12-29, the study owner's option C): the central critic with own-zone actors. Every actor and the local critic read `v3_stage3.Features(scope="local")` (own zone, own decoy log, own memory); four arms `mappo`, `ippo`, `mappo_cf`, `ippo_cf` (GAE arms C00, counterfactual arms C10) from the same BC start (Stage 3's `bc_local_independent`, trained again with Stage 3's `run_cell` into `results/stage3_local_<tag>/`, gate: Stage 3's 2% + the rule's score = PC 1's); Stage 4 0.3's values through v3_stage4's own functions; report `STAGE4C.md` (central-critic and credit contrasts, diagnostics, references) |
| `test_stage4c.py` | Stage 4C checks (7: own-zone features hide every other zone, fork + shadow = real step, arms/configurations/critic widths, the critic does not change the rollout, counterfactual credit = independent replay, start loader and gate, deterministic smoke cell of every arm); writes `results/SELFTEST_STAGE4C.json` |
| `Run-Stage4C.ps1` | Stage 4C on PC 2 (after the 0.5 run): selftests (3, 4, 4C), Stage 3 and 4C smokes, the 10 own-zone starts (stops if their gate fails), 40 cells, report in `results/stage4c_<tag>` |
| `v3_replay_check.py` | Replay check of the counterfactual credit's value part (PLAN.md 5.10; not a study arm): trains `mappo_cf` and `ippo_cf` as 0.3 cells (MF1, MF4, seed 10) and at updates 44, 170, 340 replays every non-ordinary decision with both branches' critic inputs, plus a Monte Carlo play of both branches to the end on a sample; `--selftest` (the play never changes the rollout; deterministic); report `results/replay_check_<tag>/REPLAY_CHECK.md` |
| `Run-ReplayCheck.ps1` | The replay check on PC 2 (needs the 0.3 run's Stage 3b actors there; 4 cores, ~1.5-2 h) |
| `Run-Stage4-Rebuild.ps1` | The same on PC 2: environment check, Stage 3 and Stage 4 selftests (records kept in `results/stage4_<tag>/selftest/`, the committed ones put back), both smokes, the run (keeps the computer awake) |
| `v3_verify.py` | Result verifier: completeness of every run folder, bundle fingerprints, learner files, the analysis recomputed from the jobs, encoder weights, and a full replay of every job (no tolerance) |
| `test_v3.py` | Checks in three groups (regression, leakage, goal, Stage 2 encoder and history levels, audit 4: future commands/zones/draws, independent = own proposals + the simulator's budget, own-log posterior); the rule checks use random stub weights; writes `results/SELFTEST.json` |
| `Run-Headroom.ps1` | The same as below on any computer (PC 1 optional: no GPU, no encoder) |
| `Run-Audit.ps1` | Selftest, the three audit runs, the full verification and the audit report, on any computer (CPU, ~3–3.5 h with 6 workers; keeps the computer awake) |
| `results/headroom/<dataset>_<goal>/` | `HEADROOM.md`, `HEADROOM.json`, one JSON per (fold, seed) job |
| `results/encoder/<dataset>/` | `ENCODER.md`, `ENCODER.json`; `<fold>/weights.npz` (the ensemble and the training runs' technique sets) |
| `results/stage2/` | `<dataset>_<goal>/` as in Stage 1, and `STAGE2.md`, `STAGE2.json` (the gate) |
| `results/audit/` | `<dataset>_<goal>/` as in Stage 1 (146 audit rules), and `AUDIT.md`, `AUDIT.json` |
| `results/stage3/` | `STAGE3.md`, `STAGE3.json` (the gate) and `cells/<arm>/<fold>/s<seed>/result.json` (+ `actor.pt`, not committed) |
| `results/stage3_iterations/v0.2/` | Stage 3 0.2 full run (PC 1; gate FAIL on P1), superseded by 0.3 |
| `results/stage4/` | `STAGE4.md`, `STAGE4.json` and `cells/<arm>/w<scale>/<fold>/s<seed>/result.json` (+ `actor.pt`, not committed); PC 1's partial run: 20 `mappo_cf` cells, no report |
| `results/stage3_pc2/`, `results/stage4_pc2/` | PC 2: the rebuilt Stage 3 starts (`cells/bc_team_joint/...`) and the full Stage 4 0.1 pilot from them (`START_CHECK.json`, `STAGE4.md`, `STAGE4.json`, `EXTRA.md`, `EXTRA.json`, `cells/...`, `selftest/`) |
| `results/stage4_pc2_repeat/` | PC 2: the 0.1 pilot run a second time with the same code (by mistake, as `stage4_v02_pc2`; renamed): every start and cell bit-identical to `results/stage4_pc2` |
| `results/standing_zones/` | Stage 1 addendum: every zone subset of standing decoys over `joint:predicted` and `joint:predicted_burn` (`STANDING_ZONES.md`, `.json`, `jobs/`) |
| `results/stage3b_<tag>/`, `results/stage4_v03_<tag>/` | Stage 3b starts (gate `STAGE3B.md`) and the Stage 4 0.3 pilot from them (written by `Run-Stage4-v03.ps1`; PC 2: `stage3b_pc2`, `stage4_v03_pc2` with `EXTRA.md`) |
| `results/stage4_v04_<tag>/` | The Stage 4 0.4 pilot from the same Stage 3b starts (written by `Run-Stage4-v04.ps1`; `STAGE4.md`, `EXTRA.md`, `cells/...`, `selftest/`) |
| `results/stage4_v05_<tag>/` | The Stage 4 0.5 pilot from the same Stage 3b starts (written by `Run-Stage4-v05.ps1`; `cells/mappo_cf_priv/...`, the reproduction cells `cells/mappo_cf/w0.125/MF1/s10`, `MF4/s10`, `STAGE4.md`, `EXTRA.md`, `selftest/`) |
| `results/stage3_local_<tag>/`, `results/stage4c_<tag>/` | Stage 4C: the own-zone BC starts (`cells/bc_local_independent/...`, `START_GATE.json`) and the 40 cells (`cells/<arm>/<fold>/s<seed>/`, `STAGE4C.md`, `STAGE4C.json`, `selftest/`), written by `Run-Stage4C.ps1` |
| `results/stage4_pc2_v02/` | PC 2: the Stage 4 0.2 pilot from the same starts (same layout, with `EXTRA.md` incl. 0.2 − 0.1). `results/stage4_v02/` is `v3_stage4.py`'s own folder (a computer with PC 1's Stage 3 actors) |
| `results/VERIFY.md`, `VERIFY.json`, `SELFTEST.json` | Result verification and selftest records |
| `results/stage2_iterations/v0.1/` | Reports of encoder 0.1 (superseded by 0.2: longer training, novelty fallback) |

## Commands

```
python test_v3.py                                              # all checks (three processes)
python v3_headroom.py --dataset camlds --workers 6
python v3_headroom.py --dataset casinolimit --goal privesc --workers 6     # also: arrival, all, none
python v3_headroom.py --dataset camlds --smoke                  # tiny run into results/headroom_smoke/
python v3_encoder.py --dataset camlds --loso                   # Stage 2 encoder (CPU, minutes)
python v3_encoder.py --dataset casinolimit
python v3_headroom.py --dataset camlds --stage 2 --workers 6
python v3_headroom.py --dataset casinolimit --goal privesc --stage 2 --workers 6
python v3_headroom.py --dataset casinolimit --goal none --stage 2 --workers 6
python v3_stage2.py                                            # gate report
python v3_headroom.py --dataset camlds --stage audit --workers 6        # audit (also casinolimit privesc, none)
python v3_audit.py                                             # audit report
python v3_verify.py --workers 6                                # verify and replay every saved run
python test_stage3.py                                          # Stage 3 checks
python v3_stage3.py --smoke                                     # Stage 3 smoke (temporary folder)
python v3_stage3.py --workers 6                                 # Stage 3: 3 arms x MF1, MF4 x seeds 10-19, then the report
python v3_stage3.py --report                                    # Stage 3 gate report only
python test_stage4.py                                          # Stage 4 checks
python v3_stage4.py --smoke --arms mappo_cf mappo_cf_priv       # Stage 4 smoke (own tiny BC start, temporary folder)
python v3_stage4.py --workers 12 --repro                        # Stage 4 0.5 pilot: mappo_cf_priv x MF1, MF4 x seeds 10-14 + 2 reproduction cells (needs Stage 3b actors in results/stage3b; results/stage4_v05)
python v3_stage4.py --report                                    # Stage 4 report only
python v3_stage4_rebuild.py --smoke                             # rebuild route with tiny cells (temporary folder)
python v3_stage4_rebuild.py --workers 20                        # PC 2: rebuild the starts, 60 cells, report in results/stage4_pc2
python v3_stage4_extra.py                                       # extra 0.1 pilot numbers (results/stage4_pc2/EXTRA.md)
python v3_stage4_rebuild.py --workers 20 --tag pc2_v02 --start-tag pc2   # PC 2: Stage 4 0.2 from 0.1's starts
python v3_stage4_extra.py --root stage4_pc2_v02 --previous stage4_pc2     # 0.2 extra numbers incl. 0.2 - 0.1
python test_stage3b.py                                         # Stage 3b checks
python v3_stage3b.py --addendum --workers 3                    # Stage 1 zone-standing addendum (results/standing_zones)
.\Run-Stage4-v03.ps1 -Workers 15                               # HISTORY: PC 2, Stage 3b + Stage 4 0.3 (results/stage3b_pc2, results/stage4_v03_pc2)
python v3_stage4_extra.py --root stage4_v03_pc2                # 0.3 extra numbers (curves, critic explained variance)
.\Run-Stage4-v04.ps1 -Workers 15                               # HISTORY: PC 2, Stage 4 0.4 from the same starts (results/stage4_v04_pc2, EXTRA with 0.4 - 0.3)
.\Run-Stage4-v05.ps1 -Workers 12                               # PC 2: Stage 4 0.5 (results/stage4_v05_pc2, EXTRA with 0.5 - 0.3 and the reproduction check)
python test_stage4c.py                                         # Stage 4C checks
python v3_stage4c.py --smoke                                   # Stage 4C smoke (tiny own-zone start + a tiny cell of every arm)
python v3_stage4c.py --starts --workers 10 --tag pc2           # Stage 4C: the 10 own-zone BC starts (results/stage3_local_pc2) and their gate
python v3_stage4c.py --workers 16 --tag pc2                    # Stage 4C: 40 cells (results/stage4c_pc2)
.\Run-Stage4C.ps1 -Workers 16                                  # PC 2: everything of Stage 4C, after the 0.5 run
.\Run-ReplayCheck.ps1                                           # PC 2: replay check of the value part (results/replay_check_pc2)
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
