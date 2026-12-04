# EEMARL v.1 completion report

Date: 2026-12-05. **EEMARL v.1 is not complete.** The code, tests, smoke run and validation gate are finished and
verified; the full-budget experiment has not started (BLOCKERS.md B1-B7). No result number exists yet, and none is
claimed. Every "met" below links to its evidence.

## 1. The 12 completion gates (correction prompt Section 12)

| # | Gate | Status | Evidence |
|---|---|---|---|
| 1 | Eight arms exist and pass runtime identity tests | **met** | `tests/test_arms.py` (6 tests: no aliases, Transformer layers vs `ForgetGateLSTMCell` vs `ChoGRUCell` vs none, 9 distinct runtime identities); smoke identity check in `results/SMOKE_REPORT.json` |
| 2 | Gated fusion in the executed actor path; all fusion tests pass | **met** | `tests/test_fusion.py` (the 7 mandatory tests + formula, concat shapes, no future input) |
| 3 | MAPPO and IPPO pass their algorithm tests | **met** | `tests/test_marl.py` (12 tests); `tests/test_leakage.py::TestFairness` |
| 4 | Encoder checkpointing uses training/validation only and records validation-best loss | **met for the code; records pending** | rule: `eemarl/encoders/registry.py`; `test_leakage::test_encoder_validation_never_reads_test_windows`; smoke encoder records. The 960 records need PC 2 (B2) |
| 5 | RL uses the full matched environment-step budget, not epochs | **met for the code; runs pending** | `trainer.budget` (488 updates = 1,998,848 steps), `test_marl::test_d1_budget_convention`, `cells.cell_complete` refuses any other budget |
| 6 | Seeds 0-9 and 20 repeats present | **not met: explicitly incomplete** | 0 of 2,880 full-budget cells exist (B3) |
| 7 | Every metric can be recomputed from saved traces | **met** | `tests/test_metrics.py` (18 tests: hand-computed trace, recomputation, replay, tamper detection); smoke recomputes E1 from every trace and replays every step |
| 8 | Dynamic-placement causal controls implemented | **met for the code; values pending** | `eemarl/counterfactuals/interventions.py`, `cells.run_counterfactuals` (byte-identical reproduction of the cell's trace required); `tests/test_counterfactuals.py` (12 tests); smoke runs every condition on validation |
| 9 | Environment validity gate passes, or the run stops with a failure report | **met (PASS)** | `results/gate/GATE.json`: EG1-EG4 pass on all 32 folds, validation runs only |
| 10 | Full-budget cell counts, hashes and manifests match expectations | **not met: no full cells** | counting and hash checks exist and are tested (`cells.cell_complete`, `analysis.completion_counts`, `test_leakage::test_incomplete_or_smoke_cell_is_never_counted`); `results/COMPLETION.json` shows 0 / 320 per arm |
| 11 | Resume tested by interrupting and continuing a smoke run | **met** | `test_marl::test_interrupt_and_resume_is_bit_identical`; smoke: a cell interrupted after update 2 and resumed through `cells.run_cell` gives the same actor weights (SHA-256), validation-E1 curve and validation trace (SHA-256) as the uninterrupted cell (`resume_check` in `results/SMOKE_REPORT.json`) |
| 12 | A clean checkout runs the tests and a smoke run with the documented command | **met** | fresh clones of commits bef5fad9 and eb023d9f (sparse: the folders listed in README.md; `core.longpaths` on Windows): `audit` PASS, `test` 81 / 81, `smoke` PASS, and its smoke report is identical to the working copy's (except run time) |

## 2. Gate result (validation only; 32 folds; per-fold differences, bootstrap 95% CI)

| Criterion | Value | Pass |
|---|---|---|
| EG1 protection measurable | objective reached without decoys in 100% of P1-eligible validation episodes | yes |
| EG2 actions change outcomes | best fixed - none, E1 +7.44 [6.98, 7.97]; clairvoyant - none, P1 +0.59 [0.56, 0.62] | yes |
| EG3 headroom | clairvoyant - max(fixed, greedy): E1 +10.37 [9.48, 11.30]; P1 +0.14 [0.11, 0.18] | yes |
| EG4 room above random | clairvoyant - random, E1 +15.94 [15.33, 16.63] | yes |
| reported: history value | planner - greedy: E1 +2.41 [1.41, 3.32]; P1 +0.25 [0.20, 0.30] | (not pass/fail) |
| reported: coordination value | clairvoyant - clairvoyant-local: E1 +4.29 [2.36, 6.54]; P1 +0.16 [0.09, 0.23] | (not pass/fail) |
| reported: attacker movement | 1.21 defended zones visited per run; zone change rate 0.04 | weak (LIMITATIONS 2) |
| reported: scenario units | S1 21, S3 8, S6 7, S2 2 (validation) | imbalanced (LIMITATIONS 3) |

## 3. Hostile self-review (correction prompt, final instruction)

| Attack | Finding | Action |
|---|---|---|
| Gated fusion is cosmetic or bypassed | Not shown: changing h or s changes the output, zeroing h changes a trained arm, the runtime path calls the trunk, the gate trains and reloads exactly | none needed; gate statistics will show how much h is used (Table 7) |
| MAPPO behaves like IPPO | Not shown: critic inputs differ (global state vs local), removing other agents' information changes MAPPO's critic | none needed |
| The encoder saw test information | Not shown: guarded runs prove encoder validation, RL training and checkpoint selection never request a test run or test window | none needed |
| A metric uses the wrong denominator | **Defect found.** Decoy hit rate was command-level (the user defined it per attack); coverage and normalised cost did not use the correction prompt's denominators after an intermediate change | fixed: decoy hit rate is episode-level (command-level kept separately, never mixed); coverage = covered / eligible; normalised cost under K = 2; variants kept as named supporting metrics; hand-computed tests |
| Placement success is only correlation | Correct for behaviour metrics | causal claims only from F4 and F5 (counterfactuals on the same episodes); LIMITATIONS 6 |
| Dynamic placement is not better than fixed | Unknown until the run | F4 is preregistered; F6 tests every arm against random and best fixed |
| The result comes from one scenario or seed | Scenarios are imbalanced (S1) | **added**: scenario-balanced levels and contrasts, per-seed and per-scenario breakdowns |
| A requested arm silently reused another | **Defect found.** LSTM and GRU both report the class `RecurrentPredictor`, so the identity check relied on the checkpoint hash | fixed: the architecture manifest records the sequence modules actually inside each encoder (protocol 1.2's own cells); tested |
| An incomplete cell was counted as complete | Not shown: `cell_complete` requires the full budget, 20 repeats, version and a matching sealed SHA-256; tested on a real tiny cell | none needed |
| An original-paper number was compared across environments | Not shown | Table 9 is a separate, non-ranked file; D1.0-world baseline numbers are kept out of EEMARL tables |

Other defects found and fixed in this round (tests or the clean checkout exposed them):

1. Metrics failed on in-memory traces (the header was JSON text until saved): fixed, tested.
2. The counterfactual stage checked only E1/P1 and overwrote the cell's own trace: it now requires a byte-identical
   trace and never overwrites; tested, including a tampered hash.
3. No reference policies on the test episodes, so "beats random / fixed" could not be reported: reference stage
   added (`cells.run_references`, `references` command).
4. Missing analyses: Delta E1(k) / Delta P1(k) with Holm across kinds (F5), arms vs references (F6), result-table
   rendering (exercised on validation traces in every smoke run).
5. `contrast` crashed on an empty set (no P1-eligible runs): returns n = 0.
6. Encoder adoption compared validation micro-F1 at 1e-9, which could fail across devices: 1e-3, both values
   recorded (acceptance stays the 1e-4 BCE reproduction).
7. Sealed test files would have been committed to git: now gitignored (SHA-256 in result.json).
8. **SOURCE_MANIFEST missed 18 dependencies**, including the CAM-LDS corpus files themselves
   (`camlds_real/out/steps.jsonl`, `vocab.json`, the AttackMate records) and `idea01_kuwano/spec.py`; found when
   the clean checkout failed, then by tracing every file opened or imported by the test suite. All are pinned now
   (41 sources), and `--check` compares by path (it compared by position before, which would miss a new source).
9. The history criterion of the gate was moved from hard to reported **before** any criterion was computed
   (PROTOCOL.md Section 5).

## 4. What is needed to finish (in order)

1. The user approves the protocol and runs `freeze` (B1). Decide first whether the baseline ports (B4) should be
   part of v1 (after the freeze, any code change needs v1.1).
2. On PC 2: `encoders` (B2), then `rl`, `counterfactual`, `references` (B3; about 580 CPU-hours for the RL cells
   at the measured 1.2-1.5 s per update), then `report`.
3. `open-test` once (B7). Tables 2-8 are then written to `results/OPENED/TEST_REPORT.md`.
4. Separately: B4 (adapted baselines), B5 (prediction baselines), B6 (CasinoLimit).
