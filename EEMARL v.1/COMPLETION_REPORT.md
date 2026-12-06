# Implementation status: 2.0-response

Updated 2026-12-06. **Not complete.** The full response gate passed on commit 6e9eb6309; the first-command timing revision below changes executable hashes, so the gate must be rerun on final code before freeze. Protocol freeze, production encoder adoption, full-budget cells and full comparator ports remain pending. The `results/` folder holds the v1 placement study only (DESIGN_DELTA.md).

User-approved first-command timing: every learned arm chooses a response BEFORE command 0, with reset observations and empty history. Training and evaluation enforce h=0 at t=0, including borrowed-history evaluation. The response applies to command 0; no automatic ordinary-only warm-up is inserted. Baseline specification now requires the same timing and normal first-transition learning. Full baseline ports are still absent, so this is not a claim that all baseline implementations are ready. The old D3O-inspired learning core remains removed. Privileged references are the only declared future-information exception. Tests cover initial future perturbation, empty training/evaluation history and a nonprivileged policy's pre-command action.


## Core correctness fixes (2026-12-06, local verification only)

Scope requested by user: main EEMARL architecture correctness only; no new comparator port, protocol freeze, full gate, production-device check or full training in this work.

| Verified defect | Fix | Regression evidence |
|---|---|---|
| Float/string/bool response proposals could be silently cast into integer actions | Validate the four integer response IDs before environment/arbitration/evaluation casts; reject invalid actions before state mutation | Invalid-action/state-preservation tests and evaluator rejection |
| PPO floor-sized minibatch slices discarded the remainder when sample count was not divisible | Split the complete shuffled index vector into nonempty batches; reject impossible minibatch/epoch/budget settings | Non-divisible, divisible and singleton batches cover every index once |
| Old checkpoints/results could be accepted after executable code changed with the same settings | Include actual local and borrowed source hashes in run/reference identity; resume format 4 refuses earlier states | Changed-source fingerprint and stale-resume rejection tests |
| A short or non-finite history table could be silently zeroed or reach the actor | Validate noninitial history width, finiteness and index coverage; no silent fallback for missing rows | Invalid-history tests; initial h=0 convention retained |
| Replay validation could accept a trace missing an entire episode | Require every expected episode exactly once, consistent step/episode shapes and valid label offsets | Deleted-episode and truncated-field tests |

Verification after these fixes: **111/111 unit/integration tests PASS; manifest and pinned-source audit PASS; 32 fold memberships remain disjoint within each fold.** Local tests use small temporary cells, including checkpoint regression tests; these are not a PC 2 production-device check. No new model-performance result is claimed. Default divisible PPO minibatches, action semantics, reward, capacity and the MAPPO/IPPO information boundary are unchanged. Previously saved artifacts with old code identity are intentionally not reusable as current results.

## Evidence (this PC, 2026-12-06; software recorded in `results_response/SMOKE_REPORT.json`)

| Check | Result | Command |
|---|---|---|
| Unit tests | 98 / 98 pass | `python "EEMARL v.1/scripts/run_eemarl.py" test` |
| Source audit (manifest, frozen D1.0 files, folds) | PASS | `... audit` |
| Smoke run (fold 0, validation only, tiny budgets) | PASS | `... smoke` |
| Repeatability on this PC | PASS: two smoke runs identical apart from run time (`REPEATABILITY.json`); a same-machine claim only | `... repeat-check` |
| Smoke software | Python 3.12.4, NumPy 2.3.2, PyTorch 2.4.1+cpu, Windows 11, 1 torch thread | recorded in the report |

## Review of the 2026-12-05 response commit: six fixes made on 2026-12-06

| # | Finding | Verified how | Fix | Evidence |
|---|---|---|---|---|
| 1 | The five "new" responses were the five D1.0 decoy types renamed (banner = network-resource column, sandbox = environment column, ...), with identical payoffs | `env_cmd.ACTIONS` vs `rules.ACTIONS`; `response_score` calls `command_payoff` | neutral class names (`low_network`, `high_environment`, `lure_credential`, `lure_file`, `high_persona`); `rules.INHERITED_COLUMN` checked at import; ENVIRONMENT_SPEC states the classes are abstract and the realisations illustrative | `test_env.ResponseClassesAndCounters` |
| 2 | Gate coordination value was the same policy compared with itself (always 0); budget denials were never counted (`capacity_violations` is measured after arbitration, always 0) | code reading; run | joint vs local privileged references; denials and budget-binding steps counted per episode; coordination events reported per reference | `test_gate.TestReferences`, `test_gate.TestGateAggregation`; smoke fold 0: joint 0.5 chains / 0 dead ends, local 0 chains / 2.0 dead ends |
| 3 | Gate weakened: EG3 (headroom) and EG4 (room above random) were descriptive, although the prompt requires a check "that useful headroom exists" | code reading | EG1-EG4 all required; decision recorded in PROTOCOL.md before any full response-gate criterion was computed | `test_gate.TestHardCriteria` |
| 4 | Smoke results differed between two PCs (e.g. NoHistory_IPPO validation E1 2.5 committed vs 6.0 here); deterministic on this PC; no software recorded | rerun twice here | smoke now runs with one torch thread like every other job; smoke report, result.json and GATE.json record the software; PROTOCOL: one software stack on one machine type for all cells | two identical smoke runs; `software` field |
| 5 | Tests removed: trace tamper detection, trace round trip, counterfactual reproduce-and-never-overwrite, matched random draws, environment determinism | `git diff` of test names | restored, adapted to responses, plus new tests | `test_metrics.TraceIntegrity`, `test_counterfactuals.CounterfactualIntegrity`, `test_env.ResponseClassesAndCounters` |
| 6 | DESIGN_DELTA.md missing; completion report 4 lines without evidence; "Kuwano: no code yet" still in ORIGINAL_PAPER_NUMBERS.md | file check | DESIGN_DELTA.md written; this report; Kuwano line corrected | files |

## Further defects found while fixing (also fixed)

1. **Trace replay accepted tampered fields.** The replay check compared observations, engagement and total reward
   only. Executed actions, denials, chains, objective, lure, dead end, `eligible` and episode-level exposure, all
   read by metrics, could be edited without detection (old check: 8 of 9 tamper types passed; new check: 9 of 9
   detected).
2. **Fixed reference P1 used the wrong joint** in the run-clustered gate (the E1-fitted joint scored P1, which
   inflates P1 headroom). P1 now comes from the P1-fitted joint.
3. **Unique validation runs carried their fold's scenario list** and fold-averaged movement, not their own.
   Each run now carries its own scenario, P1 eligibility and recorded movement.
4. **Test opening wrote results straight into `OPENED/`.** A crash after that left test numbers visible with
   no marker and no record. The report is now built in `OPENED.tmp/`, published in one rename, the marker written
   last, and every attempt logged in `OPENING_ATTEMPTS.jsonl` (`test_metrics.TestOpening`).

## Readiness check against the correction prompt (2026-12-06, second pass)

Every section of `EEMARL_v1_CORRECTION_PROMPT.md` was checked against the code. Present: gated fusion in all six
history arms (`fusion/gmu.py`, NoHistory zeroes h inside the module); the six gate references (none, random,
fixed, reactive, history-aware planner, future-informed); controls (best fixed, random, history zero/shuffled,
lure off, budget off); per-update learning diagnostics; resume test; censoring rule; Holm, Wilcoxon, scenario
summaries. Two gaps were found and fixed: the per-cell data/environment fingerprint was computed for resume but
not saved (`run_identity_sha256` now in result.json), and there was no full-cell manifest (`CELL_MANIFEST.json`).

Open design decisions raised in that pass, and how they were settled (third pass, below): abstract response
classes accepted and recorded; comparators specified; budget-off / lure-off kept as evaluation interventions
(declared in LIMITATIONS.md).

## External review of `ea6b980d8` (2026-12-06, third pass)

The external review found a defect this report's second pass missed, so the second pass's "nothing missing"
reading was too strong. Every point was checked and fixed:

| # | Finding | Verified how | Fix | Evidence |
|---|---|---|---|---|
| 1 | Random reference depended on the evaluation batch size: `begin` ran for every episode of a batch and replaced one shared generator | ran 18 episodes at batch 1 and 128 with the old policy: 316 vs 302 steps, mean E1 3.111 vs 2.556; with the new policy 298 / 298 steps, E1 3.056 / 3.056 | one generator per episode (policy seed + hash of the episode's own random numbers); the gate path (one episode at a time) was not affected, the reference stage was | `test_gate.TestBatchInvariance`: all 7 references and the random-response control, batch 1 / 4 / 128 |
| 2 | Saved fingerprint was never compared with the current configuration | code reading | canonical fingerprint (no pickle); `cell_complete` recomputes the expected identity (declared hp, environment, rules, data, adopted encoder hash); references and counterfactuals bind to the gate's fixed joint and their cell | `test_counterfactuals.IdentityVerification`: a self-consistent cell trained on other data is not counted |
| 3 | Opening retry did not enforce identical sealed inputs | code reading | first attempt writes OPENING_INPUTS.json (never replaced); a retry with different inputs is refused; inputs re-checked before publishing | `test_metrics.TestOpening` (3 tests) |
| 4 | One thread does not make two PCs agree | agreed | `repeat-check` stage; PROTOCOL separates same-machine bitwise repeatability from cross-machine statistical reproducibility | REPEATABILITY.json |
| 5 | Response classes are abstract payoff choices | agreed | decision recorded in PROTOCOL.md (abstract classes, no concrete-behaviour claim, reconciliation with the prompt) | PROTOCOL.md |
| 6 | Published response baselines missing | agreed | COMPARATORS.md: four adapted baselines specified, Hawkeyes / Wang context only; ports not implemented | BLOCKERS.md 1 |

Also clarified, as the review asked: CasinoLimit is outside this study and not a precondition of the freeze;
telling a teammate is collaboration, not a validity gate; budget-off / lure-off answer "what does the trained
policy do when the rule changes", not "what would a policy trained without it learn".

## Full response validation gate (2026-12-06, commit after 07fb31d3b)

`gate --workers 6`, validation data only, 32 folds, 38 validation slots = 7 unique runs (scenarios S1 2, S3 2,
S6 2, S2 1), 20 repeats, about 4 minutes. **PASS** on all four hard criteria. Run twice: criteria and per-fold
results identical. Intervals are descriptive (bootstrap over 7 unique runs).

| Criterion | Value (95% descriptive interval) | Pass |
|---|---|---|
| EG1 protection measurable | goal reached under no response: 1.0 | yes |
| EG2 responses change outcomes | fixed - none E1 +6.61 [4.52, 8.41]; privileged - none P1 +0.543 [0.464, 0.607] | yes |
| EG3 headroom above max(fixed, greedy) | E1 +8.35 [6.89, 9.87]; P1 +0.181 [0.069, 0.331] | yes |
| EG4 room above random | E1 +12.69 [11.13, 14.09] | yes |

Reported, not pass/fail: history value (planner - greedy) E1 +1.65 [0.75, 2.77], P1 +0.098 [0.012, 0.226];
coordination value (joint - local privileged heuristic) E1 +5.31 [2.06, 8.99], P1 +0.279 [0.121, 0.436].
Coordination events per episode: joint 0.94 chains, 0 dead ends; local 0 chains, 1.3 dead ends; random 0.05
chains, 0.30 dead ends, 2.15 budget denials (budget binding on 11.7% of steps); fixed 0.26 chains, 0 denials.

**Reading:** the coordination value comes mostly from avoiding dead ends, not from chain bonuses. Chains give
only about 6% of the joint heuristic's E1. An unanswered lure exposes with probability 0.4, and exposure ends
engagement for the rest of the episode, so the local heuristic loses most of what follows its 1.3 dead ends per
episode. This follows from the declared rules (dead-end exposure 0.4, global exposure); it is reported, not
changed. A MAPPO/IPPO coordination claim should therefore be stated as "learns to avoid unanswered lures", and
only if the learned policies show it.

The first gate run recorded the parent process's torch threads (6; the workers used 1, and the gate computes with
NumPy only). The record was fixed and the gate rerun; it must be rerun once more after the comparator ports are
added, because the freeze checks the gate's code hashes.

## Corrections to the reviewer's (Claude's) own 2026-12-06 findings

- Finding 2 overstated the problem: the fixed and random references set all four zones, so lure chains and budget
  denials could occur in the gate. What was broken was the coordination comparison and the denial count.
- Finding 4's cause is not proven: thread count (smoke used every core) or a report made before the final code
  are both possible; the other PC's software was not recorded. The fix removes the first cause and records the
  software from now on.

## Not done (BLOCKERS.md)

Comparator ports (specified only); full response gate rerun on the final code (passed on the current code); protocol freeze (the user's decision);
`repeat-check` and adoption of the 960 encoder checkpoints on PC 2; 2,880 RL cells, 1,280 adapted-baseline cells,
counterfactuals and references; prediction comparisons. CasinoLimit is a separate study. No claim of completeness or
publishability rests on the smoke run.
