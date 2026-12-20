# S2/S6 goal-loss transfer pilot

40 fresh cells = S2/S6 x control(0)/goal_loss(5) x Transformer MAPPO/IPPO x seeds 0-4.
This extends the S3 experiment, rather than retuning it. No learned communication.

## Fixed settings

- Frozen concurrent simulator: two recorded streams synthetically scheduled, K=1 and dead-end=0 primary, original three sensitivity settings evaluated too.
- Each fold uses its own train/validation chain split and five newly trained full-protocol Transformer encoders (validation BCE checkpoint selection). Test runs are stripped by `pilot_fold`.
- MAPPO: completed 468-input local/global critic; IPPO: original 238-input critic. Same actor information.
- Training only: subtract 0 or 5 once per eligible stream newly reaching its objective; simultaneous losses subtract 10 in the penalty condition. Existing tested S3 adapter and ledger checks are reused.
- Same cost curriculum, exploration schedule (.05 -> .01 in first half), PPO hyperparameters, E1-first checkpoint rule and 1,024,000 processed-command minimum budget as S3. Vector rollout boundaries can overshoot that minimum; actual counts are recorded.
- Evaluation always uses the original reward. Report E1/P1/depth, exposure, cost and joint protection, all five within-fold paired differences and learner interactions. Bundle counts come from each fold; never assume the S3 count.
- No automatic PASS or significance/superiority claim. The two folds and repeated paired chains are not independent new datasets. Validation selects and reports checkpoints. This is exploratory, not an untouched final test.

## Isolation and error handling

Only this new folder and `EEMARL v.1/results_standalone/goal_loss_transfer/` receive production outputs. Existing S3 results/encoders/code are unchanged.

`encoders` trains missing records only. Existing invalid records or weights stop the command; they are not silently overwritten. Full protocol, fold/seed, training identity, record hash and checkpoint bytes are checked. Stack and source/protocol locks prevent mixed runs. Workers are persistent spawned processes with no recycling. A failed cell makes the command fail; rerun the same command to resume incomplete work and skip complete valid cells.

Verifier requires all 40 cells and actor weights, row/trace/diagnostic hashes, reward ledger accounting against actual PPO rollout rewards, provenance and regenerated report equality. Empty/incomplete/corrupt runs cannot PASS. Verification does not train or open sealed tests.

## Commands (active PC2 .venv, repo root)

```
python "EEMARL v2 pilot (exploratory)/goal_loss_transfer/run_transfer.py" selftest
python "EEMARL v2 pilot (exploratory)/goal_loss_transfer/run_transfer.py" encoders --device cuda
python "EEMARL v2 pilot (exploratory)/goal_loss_transfer/run_transfer.py" preflight --device cuda
python "EEMARL v2 pilot (exploratory)/goal_loss_transfer/run_transfer.py" smoke --device cuda
python "EEMARL v2 pilot (exploratory)/goal_loss_transfer/run_transfer.py" run --device cuda --workers 4
python "EEMARL v2 pilot (exploratory)/goal_loss_transfer/run_transfer.py" verify --require-actor
```

`selftest` uses small explicitly marked development encoders; production preflight rejects them. CPU developers may run `smoke --device cpu --smoke-encoder`; this never launches production training. PC2's smoke uses real new encoders.

Progress prints every 30 seconds; durable run log and final SUMMARY.md/summary.json are in this folder's `results/`. Trained actor.pt files are locally retained and hash-verified (ignored by default for Git); publish weights explicitly with a scoped results command after completion, as for S3. Encoder artifacts are under the separate v.1 `goal_loss_transfer` subtree.

Full CUDA training is performed on PC2. Local CPU checks are implementation evidence, not research results or a promise of CUDA equivalence/speed.

## Local implementation validation

CPU checks: cross-fold real cell lifecycle for both learners/penalties, actor and ledger corruption rejection, two spawned workers plus skip-on-rerun, fold-context restoration, source/stack/encoder locks, report pairing and stale summary rejection. Smoke verifies bit-identical selected actor hashes, episode results, training diagnostics and ledgers after interrupt/resume for all eight fold/condition/learner combinations. PowerShell launcher parses successfully. No 40-cell production training or CUDA check has been run on this development PC.
