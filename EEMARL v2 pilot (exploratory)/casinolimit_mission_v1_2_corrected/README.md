# CasinoLimit mission v1.2.1 corrected audit

This folder preserves the earlier v1.2 code and outputs in `../casinolimit_mission_v1_2/` and produces a separate corrected follow-up. It contains rule evaluation, not MAPPO/IPPO training. Validation and test attackers were opened previously. These revised results must be described as a follow-up on previously analysed data.

## Timing correction

Recorded timestamps are command event times. A successful lure at command j starts the pool visit at timestamp j. Before command j+1, the session receives elapsed pool time `time[j+1] - time[j]` if it remained pooled through that interval. The current command's exposure is then processed. This replaces the old forward gap, which could credit time after the command that exposed the decoy.

The first command has zero prior elapsed time. Missing intervals get zero time credit. Negative or nonfinite timestamps are rejected. There is no inferred interval after the last recorded command. A large elapsed interval can legitimately harden a target before exposure at the next command, but an interval lying after that exposure cannot contribute.

Release-on-hardening runs before the current command is executed. An expired pool occupant is removed before current-tick slot cost and capacity are computed. That command runs on its recorded production machine with the target already hardened. Decisions still use the last completed tick's observation. This remains a command-interleaved model with per-session recorded elapsed time, rather than a global continuous-time network simulation.

## Complete, balanced workload

There are 114 recorded attackers. The 96 with at least eight commands are eligible for this workload. P1 further requires a trace-derived target. The two eligibility concepts are different.

Each fold shuffles its own attacker IDs with a fixed seed and makes all N circular triples `(i, i+1, i+2)`. Every triple contains three distinct attackers. Every attacker occupies each slot once. Three draw repeats yield nine appearances per attacker. Both validation and test contain 96 unique usable attackers and 288 bundle episodes per configuration, with no omitted attacker. `MANIFEST*.json` and `FULL_VERIFY*.json` list all identities and appearance counts.

This changes both the timing model and the bundle workload. Compare against the original v1.2 only as an explicit before/after development comparison. A separate factorial study would be needed to attribute numerical changes solely to timing or solely to coverage.

## Rules and data

The same 1,040 settings/rule/threshold configurations are evaluated on validation and test. Payoff assumptions, eight sensitivity settings, original thresholds and existing bag/Transformer prediction score tables are retained. Predictors are not retrained, and coverage tests require scores for every usable validation and test attacker. The target, full emulation, hardening, pool service and exposure remain synthetic assumptions.

Independent rules still receive the orchestrator's public free-pool count and clock. Their comparison with centralized rules is not a fully local independent-IPPO experiment. Oracle variants use future information and serve only as references.

## Selection and uncertainty corrections

The original five-fold validation union and test union contain the same attacker population in rotated roles. Pooling their outcomes to select a global threshold can reuse a test attacker's outcomes through another fold. The corrected `fixed_test.py` selects thresholds, mixtures and cost budget separately from each fold's own validation group and applies them to that fold's disjoint test group. Selection is computed before any test rows are read. Choices are saved in `VALIDATION_CHOICES.json` and exactly reconstructed by `fixed_test.py --verify`.

Report intervals resample eligible recorded attacker clusters. Repeated encounters are grouped within attacker. They do not establish independent attack-family generalization, do not account for all interactions among co-occurring attackers, and do not include adaptive threshold-selection uncertainty. No multiplicity-adjusted significance claim is made from the large sensitivity grid.

Budget is a constraint on the validation mean cost achievable by mixing policies across episodes. It is not enforced as a per-episode spending cap. Test cost may exceed the validation-selected budget. `FRONTIER_TEST.md` optimizes thresholds on test and remains diagnostic. Use `TEST_FIXED.md` for the fold-local validation-selected follow-up.

## Full verification

Each split evaluates 1,040 configurations x 288 episodes = 299,520 episodes. Validation plus test total 599,040 episodes. Verification reruns every configuration and episode once more, with the same paired draws. It checks every configuration key, duplicates, missing rows, source/data/score/config identities, full episode digest, aggregate metrics, fold metrics, bundle counts and attacker counts.

`FULL_VERIFY_val.json` and `FULL_VERIFY_test.json` record the exact verified counts, coverage and row-file SHA-256. There is no sampling shortcut. Unit tests additionally corrupt a saved metric while retaining its episode digest and require rejection.

Run states are resumable by completed configuration. Partial rows are retained in ignored `.partial` files. A source or score identity mismatch stops reuse. Old v1.2 artifacts are never overwritten.

The folder's `.gitattributes` preserves exact file bytes across checkouts so Windows newline conversion does not invalidate the recorded source and score hashes.

## Run on PC1

```powershell
& '.\EEMARL v2 pilot (exploratory)\casinolimit_mission_v1_2_corrected\Run-PC1.ps1' -Workers 4
```

The script runs tests, validation audit, full validation replay, test audit, full test replay, diagnostic reports, validation-selected report and report reconstruction verification. PC1 uses `thesis_env/Scripts/python.exe`. Audit workers use the standard library. Unit tests import the existing predictor feature code, requiring the already installed Torch and NumPy. No GPU or encoder weights are needed and no new model training is performed.
