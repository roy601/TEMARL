# Implementation status: 2.0-response

Updated 2026-12-06. **Not complete.** The response revision is implemented and tested; the full response gate,
protocol freeze, encoder adoption, full-budget cells and published-baseline ports have not run (BLOCKERS.md). No
result number exists for this revision. The `results/` folder holds the v1 placement study only (DESIGN_DELTA.md).

## Evidence (this PC, 2026-12-06; software recorded in `results_response/SMOKE_REPORT.json`)

| Check | Result | Command |
|---|---|---|
| Unit tests | 89 / 89 pass | `python "EEMARL v.1/scripts/run_eemarl.py" test` |
| Source audit (manifest, frozen D1.0 files, folds) | PASS | `... audit` |
| Smoke run (fold 0, validation only, tiny budgets) | PASS; two runs byte-identical apart from run time | `... smoke` |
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

Open design decisions, to settle **before** the full gate (a change after seeing gate results would be tuning):
1. Response classes still use the five D1.0 decoy payoff columns. The prompt says "do not simply rename the five
   old decoy types"; per-step choice, hard budget, costs and lure handoff are new, the per-command payoff is not.
   Either accept and write the thesis with abstract classes, or design distinct effects now.
2. Published response baselines (DRD-PPO, ASD-TGXAI, Lin 2026, D3O-IIoT) are not ported; they should be specified
   before the freeze.
3. Budget-off and lure-off are evaluation interventions, not retrained arms (BLOCKERS 5); declare this in the
   protocol or add retrained arms.

## Corrections to the reviewer's (Claude's) own 2026-12-06 findings

- Finding 2 overstated the problem: the fixed and random references set all four zones, so lure chains and budget
  denials could occur in the gate. What was broken was the coordination comparison and the denial count.
- Finding 4's cause is not proven: thread count (smoke used every core) or a report made before the final code
  are both possible; the other PC's software was not recorded. The fix removes the first cause and records the
  software from now on.

## Not done (BLOCKERS.md)

Full response gate; protocol freeze (the user's decision); adoption of the 960 encoder checkpoints (PC 2); 2,880
full-budget cells, counterfactuals and references; published response-baseline ports; prediction baselines;
CasinoLimit. No claim of completeness or publishability rests on the smoke run.
