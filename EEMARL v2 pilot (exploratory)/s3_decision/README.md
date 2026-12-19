# S3 decision diagnosis

Post-hoc analysis of the completed concurrent pilot. No training or policy changes.
The ten original Transformer actors (MAPPO/IPPO, S3, seeds 0–4) and their encoders
must be present on PC 1, alongside the completed Stage 0 records.

## What runs

1. Validate the original controls, Stage 0 results, criteria and software/device stack.
2. Repeat each actor's complete normal evaluation in the original 128-bundle batches.
   Normal rows and traces, including pre-action fingerprints, must reproduce exactly.
3. Record every eligible goal-threatening decision. This includes successes and high
   requests, so matching the two learners does not discard decisions where only one failed.
4. Store six response probabilities, the response selected, exposure/progress, prediction
   set F1 and predicted/actual technique IDs. The encoder predicts technique labels,
   not the target zone or goal risk. Command zero has no prediction history.
5. At the same decision, zero only the focal stream's history, then both histories.
   Keep all state, other inputs, recent factors and weights fixed. This is an input
   intervention on a trained actor, not a separately trained NoHistory model.
6. For EVERY N_fail (no high request and unengaged goal-threatening command), including
   exposed streams, make six independent pre-action copies. Change only the defending
   agent's proposed response, keeping the other proposals fixed for that tick. Preserve
   ordinary budget arbitration and simulator uniforms. All agents follow the original
   greedy policy on the resulting observations afterwards.
7. Verify that the no-change response reproduces the entire normal bundle outcome.
   A discrepancy, including batch-dependent actions, stops publication for that cell.
8. Report per seed and learner. Exposed and unexposed decisions are separate. Main
   response comparison tables use unexposed N_fail decisions. Raw files retain everything.

Response tables show actual grant/denial, immediate engagement probability under the
simulator, immediate team reward change, eventual target engagement/protection, bundle
engagement, cost and full-episode undiscounted simulator return. The common prefix
cancels in differences. This return is not the discounted PPO advantage. Future
responses can change after the initial intervention, so return differences do not
isolate the reward specification. A reward-objective claim needs matched retraining.

Counterfactual improvements use hindsight. Do not select a response from them and
report its result as a deployable policy. Never sum multiple interventions from one
bundle into an episode benefit. A high response is not presumed optimal.

Paired comparisons use matching bundle key, stream slot and recorded command index,
with normal-trajectory coverage shown. The actors may have different exposure, redirects
and progress at that point. Matching commands does not imply identical policy states.

## Commands

Use the original PC 1 environment, CUDA stack and one CPU thread per worker.

```powershell
python test_decision_diagnosis.py
python decision_diagnosis.py preflight --device cuda
python decision_diagnosis.py run --device cuda --workers 4
python decision_diagnosis.py verify
```

`run` writes progress while examining decisions and skips completed compatible cells.
A stopped cell restarts from its beginning. Original training and Stage 0 files are
read-only inputs. Outputs are under `s3_decision/results/`.

`report` and `verify` work after results are copied to another PC with the original
metadata and Stage 0 files; original actor weights are required only to run diagnosis.
Verification checks sources, hashes, event selection, normal outcomes, probabilities,
response coverage and deterministic report regeneration. It does not independently
regenerate every counterfactual without actors.

The locked Stage 0 screening criteria remain unchanged. This is a later diagnostic,
with no continuation gate or new superiority claim. Four distinct validation attacks
underlie the original pilot, with synthetic concurrency and dependent simulation repeats.

## Local verification

Six CPU regression tests use a small SMOKE encoder and frozen actors. They exercise
normal replay, six alternatives, no-change equality, history interventions, snapshot
isolation, K=1 denials, stale reference/selection rejection, source-change rejection,
and report generation plus CLI verification and report-tampering refusal.
Production CUDA actors and the full ten-cell diagnostic must still run on PC 1.
