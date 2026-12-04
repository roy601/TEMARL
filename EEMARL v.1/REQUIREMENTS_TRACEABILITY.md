# Requirements traceability (correction prompt -> code -> test -> artefact)

IDs: R0 = audit rule, R1-R14 = prompt sections. Status: **done** (with its evidence), **pending** (blocker ID in
BLOCKERS.md). "Smoke" = `results/SMOKE_REPORT.json` (validation data, tiny budgets). Paths are under `EEMARL v.1/`.

## R0. Audit before reconstruction

| ID | Requirement | Implementation | Test / evidence | Status |
|---|---|---|---|---|
| R0.1 | inspect repository and history; find last working implementations | PRE_IMPLEMENTATION_AUDIT.md Sections 1-4 | commit 3620cf3e (before any code) | done |
| R0.2 | confirm executed code via imports and call sites | PRE_IMPLEMENTATION_AUDIT.md Section 1 | same | done |
| R0.3 | SOURCE_MANIFEST.json with path, commit, SHA-256, retained behaviour | `checks/build_manifest.py` (41 sources, including every file the test suite imports or opens, found by tracing; `--check` compares by path) | `audit` stage: manifest check PASS; a clean checkout with only the README folders runs | done |
| R0.4 | this traceability file | this file | - | done |
| R0.5 | audit document (existed, broken, lost, authoritative, assumptions) | PRE_IMPLEMENTATION_AUDIT.md | - | done |

## R1. Arms

| ID | Requirement | Implementation | Test / evidence | Status |
|---|---|---|---|---|
| R1.1 | 8 arms, no aliases | `eemarl/arms.py` (MAIN) | `tests/test_arms.py::test_eight_requested_arms_no_aliases`, `test_architecture_records_differ_between_arms`; smoke runtime-identity check | done |
| R1.2 | runtime architecture manifest (encoder class and modules, learner, parameters, checkpoint hash, fusion, seed, fold, budget) | `cells.architecture` -> `architecture.json` | `test_encoder_runtime_identity` (Transformer layers vs `ForgetGateLSTMCell` vs `ChoGRUCell`), `test_leakage::test_information_and_parameter_counts_reported` | done |
| R1.3 | seeds 0-9 for encoders and RL | `run_eemarl.py --seeds` default 0-9 | PROTOCOL.md Section 7 | done (code); runs pending (B2, B3) |
| R1.4 | same encoder checkpoint for MAPPO and IPPO per (fold, arch, seed) | `registry.record_path` keyed by (arch, fold, seed), not learner | `test_arms::test_mappo_and_ippo_share_the_encoder_checkpoint_and_differ_in_critic` | done |

## R2. Gated fusion

| ID | Requirement | Implementation | Test / evidence | Status |
|---|---|---|---|---|
| R2.1 | genuine trainable GMU from the last verified implementation; formula documented | `eemarl/fusion/gmu.py` (unchanged `GatedFusionTrunk`, class hash pinned) | `test_fusion::test_formula_matches_documentation`; PROTOCOL.md Section 4 | done |
| R2.2 | actor consumes z in every history arm | `GatedActor.forward` | `test_fusion::test_6_runtime_actor_path_invokes_fusion` | done |
| R2.3 | MAPPO critic gets global state; actor local only | `mappo_cmd.critic_input` (unchanged) | `test_marl::test_actor_reads_local_observation_only`, `test_centralised_critic_gets_global_state` | done |
| R2.4 | IPPO actor/critic independence as declared | same | `test_marl::test_ippo_critic_has_no_centralised_input` | done |
| R2.5 | NoHistory: same state branch, history disabled | `GatedActor(use_history=False)`, h = 0 | `test_fusion::test_4_nohistory_invariant_to_h`, `test_arms::test_nohistory_receives_zero_history` | done |
| R2.6 | gate reads no future or hidden state | gate inputs [a, b, 0.5, sighted] | `test_fusion::test_gate_reads_no_future_or_hidden_state` | done |
| R2.7 | gate mean, std, quantiles, per-zone, saturation | `compute.gate_summary`, trace gate fields | `test_metrics::test_gate_summary`; Table 7 | done (code); values pending (B3) |
| R2.8 | history vs state reliance, known vs unseen | `report.build_results` gate known/unseen | Table 7 | done (code); values pending (B3) |
| R2.T1-T7 | the 7 mandatory fusion tests | - | `test_fusion::test_1` ... `test_7` | done (all pass) |

## R3. Encoders

| ID | Requirement | Implementation | Test / evidence | Status |
|---|---|---|---|---|
| R3.1 | train on the fold's training data only | `variants.train_variant` via `registry.adopt` | `test_leakage::test_encoder_validation_never_reads_test_windows` | done |
| R3.2-3.4 | validation loss every 64 updates; keep lowest; patience 16 | protocol 1.2 rule (`registry`) | encoder records (`curve`, `best_update`, `stopping_reason`) | done (code); records pending (B2) |
| R3.5 | freeze before RL | `registry.load` (SHA-256 check, `requires_grad = False`) | `cells.run_cell` loads only through it | done |
| R3.6 | never test loss for selection | no test access in `registry` | same leakage test | done |
| R3.7 | budget in updates; epochs derived | caps 9,152 / 18,304 updates; `best_epoch` derived | PROTOCOL.md Section 6 | done |
| R3.8 | authoritative patience rule recovered | `budget.json` (16 of {16, 32, 64}, validation pilots) | PRE_IMPLEMENTATION_AUDIT.md 5.4 | done |
| R3.9 | per-cell record fields (losses, val F1s, best update and epoch, stop update and reason, patience, interval, batch, windows, hash) | `registry.adopt` record | smoke encoder records | done |
| R3.10 | comparable update opportunity; imbalance declared | caps differ; no protocol 1.2 encoder reached a cap (max 8,576) | PRE_IMPLEMENTATION_AUDIT.md 5.4 | done |

## R4. RL

| ID | Requirement | Implementation | Test / evidence | Status |
|---|---|---|---|---|
| R4.1 | 2,000,000 steps (achieved count documented), seeds 0-9, 20 repeats | `trainer.budget` -> 488 updates = 1,998,848 | `test_marl::test_d1_budget_convention`; `cells.cell_complete` checks it | done (code); runs pending (B3) |
| R4.2 | same folds, env, episodes, K = 2, actions, information | `cells.config`, `cells.eval_specs` (no arm argument) | `test_leakage::TestFairness` | done |
| R4.3 | common evaluation seeds and random numbers | pre-drawn uniforms; val 100000 + seed, test 200000 + seed | `test_leakage::test_same_episodes_for_every_arm` | done |
| R4.4 | frozen validation-only checkpoint rule (E1, then P1, then earliest) | `trainer._key`, strict `>` | `test_marl::test_checkpoint_rule_e1_then_p1_then_earliest`; `test_leakage::test_training_and_checkpoint_selection_never_touch_test_runs` | done |
| R4.5 | curves, entropy, value and policy loss, explained variance, gradient norms, action distributions | `trainer` diagnostics per update -> `diagnostics.json.gz` | `test_marl::test_diagnostics_logged_every_update` | done |
| R4.6 | parameters change from initialisation | `parameter_change` in result.json | `test_marl::test_actor_and_critic_update`, `test_ippo_learns_parameters` | done |
| R4.7 | actions not constant unless supported | `validation_actions` (distinct joint actions, constant flag) | Table 8 | done (code); values pending (B3) |
| R4.8 | resumable state incl. optimiser, RNG, progress | `trainer` resume pickle at each validation point | `test_marl::test_interrupt_and_resume_is_bit_identical`; smoke resume check through `cells.run_cell` | done |
| R4.M1-M6 | MAPPO tests | - | `test_marl` (local actor, global critic, team reward and masks, both update, removing other agents changes the critic); capacity handling identical across arms: `test_leakage::test_same_capacity_rules_and_actions_for_every_arm` | done |
| R4.I1-I4 | IPPO tests | - | `test_marl` (critic input, no central leak, same actor boundary, parameters update) | done |
| R4.9 | learning evidence vs random and static on validation; non-degenerate actions; oracle gap | gate (references), Table 8, F6 | gate: random E1 1.90, best fixed 7.44, clairvoyant 17.84 (validation) | done (gate); learned-arm evidence pending (B3) |

## R5. Environment and validity gate

| ID | Requirement | Implementation | Test / evidence | Status |
|---|---|---|---|---|
| R5.1 | "complex environment" defined; no new attacks or tuning | ENVIRONMENT_SPEC.md; `rules.PRIMARY` | `test_env::test_equivalence_mode_reproduces_d1` (34 runs) | done |
| R5.2 | recorded / derived / simulated / assumed separated | ENVIRONMENT_SPEC.md Section 1 | - | done |
| R5.3 | K = 2 semantics exact; soft vs hard documented | soft primary, hard switch | `test_env::test_primary_keeps_soft_k2`, `test_hard_capacity_switch` | done |
| R5.4 | validation-only gate with the 6 references | `envs/gate.py` | `results/gate/GATE.json`: **PASS** (EG1-EG4) | done |
| R5.5 | gate measures actions change outcomes, protection, headroom, history, coordination, reachability, P1 prevalence, scenario imbalance | `gate.criteria` (hard + reported) | GATE.json | done |
| R5.6 | weak coordination pressure reported | LIMITATIONS.md item 2 | gate: 1.21 defended zones per run | done |

## R6. Step-level logging

| ID | Requirement | Implementation | Test / evidence | Status |
|---|---|---|---|---|
| R6.1 | every evaluation writes a trace with every listed field | `metrics/trace.py` (STEP_SCALARS, STEP_VECTORS, EPISODE_FIELDS, header) | METRIC_SPEC.md Section 1 | done |
| R6.2 | lossless reference to observations | observation hashes + `replay_check` | `test_metrics::test_replay_reproduces_every_step`, tamper tests; smoke replays every validation trace | done |

## R7. Metrics

| ID | Requirement | Implementation | Test / evidence | Status |
|---|---|---|---|---|
| R7.0 | formulas and denominators written before the test; unit = attack run | METRIC_SPEC.md; `compute.run_metrics` | `test_metrics::test_pooled_ratio_over_episodes_of_one_run` | done |
| R7.1 | Micro-F1, Macro-F1, exact-set | Table 1 (Stage 1 file) | `report.encoder_table` | done |
| R7.2 | coverage, normalised cost, change rate, reallocation, type switch, activation/deactivation, capacity, response time (censoring), successful reallocation (H, sensitivity), precision, churn | `compute.METRICS` | `test_metrics::TestHandTrace` (hand-computed values) | done |
| R7.3 | causal: dynamic, best fixed, zone frozen, random matched, knockouts; Delta E1, Delta P1, Delta E1(k), Delta P1(k); dynamic reproduces exactly | `counterfactuals/interventions.py`, `cells.run_counterfactuals` (byte-identical trace check) | `tests/test_counterfactuals.py` | done (code); values pending (B3) |
| R7.4 | E1, hit rate (denominator stated, levels not mixed), exposure, efficiency | `compute.METRICS` | hand-trace tests | done |
| R7.5 | P1 and censoring-aware time to target | `compute.episode_counts` | `test_protection_and_p1_eligibility` | done |
| R7.6 | distinct techniques, lure chains, longest engagement | same | `test_depth` | done |
| R7.7 | anticipatory placement from pre-arrival information only; shares, precision, E1, cost and success | `trace.derive` category; kinds | `test_placement_kinds` | done |

## R8. Statistics

| ID | Requirement | Implementation | Test / evidence | Status |
|---|---|---|---|---|
| R8.1 | paired runs, bootstrap CI, Wilcoxon, Holm per family, effect sizes, win/loss/tie counts | `analysis.contrast`, `family` (frozen D1.0 statistics) | smoke renders the tables | done |
| R8.2 | scenario-balanced summaries | `analysis.scenario_balanced`; Table 2b; family column | smoke | done |
| R8.3 | unseen scenarios descriptive; no equivalence claims | PROTOCOL.md Section 9; unseen table labelled | - | done |

## R9. Paper comparisons

| ID | Requirement | Implementation | Test / evidence | Status |
|---|---|---|---|---|
| R9.1 | prediction baselines rerun on CAM-LDS folds | - | - | **pending (B5)** |
| R9.2 | adapted placement baselines in the shared environment with registers | ADAPTATION_REGISTERS/README.md (port plan) | - | **pending (B4)** |
| R9.3 | original-paper numbers in a separate, non-ranked table | ADAPTATION_REGISTERS/ORIGINAL_PAPER_NUMBERS.md | - | done |
| R9.4 | citation-only papers not implied as competitors | same file | - | done |

## R10. Leakage and fairness

| ID | Requirement | Implementation | Test / evidence | Status |
|---|---|---|---|---|
| R10.1 | no test run in training, validation, selection | fold disjointness; guarded run | `test_leakage::test_fold_membership_disjoint`, `test_training_and_checkpoint_selection_never_touch_test_runs`, `test_encoder_validation_never_reads_test_windows` | done |
| R10.2 | identical folds and command order for all arms | `cells.folds`, `eval_specs` | `TestFairness` | done |
| R10.3 | past and current information only | local obs and h invariant to future changes | `TestPastOnly` | done |
| R10.4 | next command and zone inaccessible (helpers, cached episodes, metric code) | `LeakageError`, `future_sealed` | `TestDeliberateLeakageFails` (must raise), `test_metric_code_has_no_environment_access` | done |
| R10.5 | identical action masks and K = 2 | `cells.config` | `test_same_capacity_rules_and_actions_for_every_arm` | done |
| R10.6 | matched episodes and random draws | pre-drawn uniforms; CF seeds without arm | `test_random_draws_identical_across_arms` | done |
| R10.7 | parameter counts and information advantages reported | `architecture.json` | `test_information_and_parameter_counts_reported` | done |
| R10.8 | adapted baselines get the same observation set | - | - | pending (B4) |

## R11. Baselines and diagnostics

| ID | Requirement | Implementation | Test / evidence | Status |
|---|---|---|---|---|
| R11.1 | none, random, best fixed, reactive greedy, clairvoyant (non-deployable), NoHistory MAPPO/IPPO, 8 arms | `cells.run_references`, arms | smoke references | done (code); runs pending (B3) |
| R11.2 | report whether each method beats random and fixed | family F6 | Table 6g | done (code); values pending (B3) |
| R11.3 | gated vs concatenation | diagnostic arm `allpos_concat_MAPPO`; supporting contrast | smoke | done (code) |
| R11.4 | history zeroed; shuffled (sensitivity) | conditions `history_zero`, `history_shuffled` | smoke | done (code) |
| R11.5 | dynamic vs fixed | F4 | Table 6a | done (code) |
| R11.6 | encoder frozen vs alternative only if preregistered | not preregistered, not run | PROTOCOL.md | done (declared) |
| R11.7 | MAPPO vs IPPO with identical encoder checkpoints | F2 | Table 6e | done (code) |
| R11.8 | each placement-component knockout | F5 | Table 6b | done (code) |

## R12. Completion gates

See [COMPLETION_REPORT.md](COMPLETION_REPORT.md): gate-by-gate status with evidence.

## R13. Folder structure and commands

| ID | Requirement | Status |
|---|---|---|
| R13.1 | folder layout of Section 13 | done (README.md) |
| R13.2 | one resumable command for the full pipeline and separate commands per stage | done (`scripts/run_eemarl.py`) |
| R13.3 | clean checkout runs the tests and a smoke run with the documented command | done (folders listed in README.md; COMPLETION_REPORT.md gate 12) |

## R14. Reporting

| ID | Requirement | Implementation | Status |
|---|---|---|---|
| R14.1 | Tables 1-9 separately | `report.encoder_table` (1), `render_results` (2, 2b, 4, 5, 5a, 5b, 6a-g, 7), `learning_table` (8), Table 3 -> B6, Table 9 file | done (code); values pending (B3) |
| R14.2 | every table states dataset, folds, seeds, repeats, unit, interval, family, preregistered or descriptive | table headers in `render_results` | done |
| R14.3 | hostile self-review; defects fixed; threats in LIMITATIONS.md | COMPLETION_REPORT.md Section 3 | done |
