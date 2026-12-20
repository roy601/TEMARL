# S3 goal-loss penalty pilot

This exploratory experiment tests a single training-objective change for Transformer MAPPO and IPPO. It preserves the existing simulator, actor inputs, encoders, entropy/cost curriculum, PPO settings and E1-first checkpoint rule. MAPPO uses the completed 468-input local+global critic from the critic pilot; IPPO retains its original 238-input local critic. No communication is added.

## Design declared before this run

There are **20 fresh cells**: control/goal-loss x MAPPO/IPPO x S3 seeds 0–4. Both zero-penalty and penalty conditions are trained anew so the primary comparisons have matched code and setup.

- `control`: training goal-loss penalty 0.
- `goal_loss`: training goal-loss penalty **5**. This is one predeclared magnitude, equal to the existing exposure-penalty magnitude. It is not a validation-selected optimum or a search over 5/10/20.
- Event: an eligible stream (`spec.p1` true) changes from objective not reached to objective reached. Subtract 5 from that tick's shared training reward, once per eligible stream per bundle.
- Two simultaneous eligible losses subtract 10. A loss of one stream is charged immediately even if its partner continues. An old loss is never charged again.
- No extra penalty for exposure alone, an ineligible stream, or a horizon ending without the objective being reached.

The adapter changes only the reward returned to the training loop. Simulator actions, costs, progress, exposure, handoffs, done flags, observations and counters are unchanged for a fixed action sequence. Goal flags, hidden progress and target labels are not added to actor inputs. The loss outcome is an environment-generated training reward, not a current/future command supplied to the actor.

## Evaluation and checkpoint selection

Selection and final evaluation use the original simulator, original reward and no added goal-loss penalty. The actor architecture is unchanged, so the old evaluation/trace validator runs without a new reward exception. The same E1-first, then P1, earliest-tie checkpoint rule is retained to isolate the training reward change.

Every fresh cell uses the same 1,024,000 processed-command budget, train/validation split, history augmentation, per-seed fresh encoder, training-bundle/draw definition, entropy schedule and cost ramp as the exploration pilot. Final evaluation has 510 bundles per seed in the primary setting and each of the three unchanged sensitivity settings. Different policies can have different trajectories and numbers of updates. No sealed test is opened.

A larger P1 with smaller E1/cost or larger exposure is a trade-off, not an automatic success. Changing checkpoint selection or adding communication would be separate experiments. All current results remain exploratory: S3 has been inspected before, selection and reporting reuse validation attacks, concurrency is synthetic and repeated draws are not independent attacks.

## Accounting and reproducibility

Each training adapter keeps lifetime ticks, eligible loss-event count, actual penalty, and original/shaped reward totals. These counters survive resets and are saved with resumable training state. A per-environment `training_goal_ledger.json.gz` is saved on completion and hashed in `result.json`. Validators check counts, number of training environments, total ticks and:

```
penalty = lambda * eligible_goal_losses
shaped_reward = original_returned_training_reward - penalty
```

Training reward totals include the existing cost curriculum and must not be used to compare policy performance across different reward definitions. Final E1/P1/return are measured under the common original evaluation rules.

The ledger also records the reward after the trainer's float32 conversion. Its sum is independently checked against the original trainer's `team_reward_sum_by_proposal` diagnostics (dividing by four agents). This catches a penalty being recorded without actually reaching the PPO rollout rewards, including after resume.

Every worker uses deterministic settings and the PC 2 exploration software/device/thread stack. Root locks pin protocol, numerical source, encoder/control provenance and stack. Complete cells are validated and skipped; compatible partial checkpoints resume. Another reward condition cannot reuse their state. Persistent spawned workers report progress and per-cell heartbeats every 30 seconds; the run log stays at `results/run.log`.

Old v.1, concurrent, exploration and critic-pilot source/results are not edited. This folder binds a subclass and training identity into the existing trainer inside each sequential worker, restoring bindings after success or failure.

## PC 2 commands

`Run-PC2.ps1` contains the complete block: merge-pull preserving PC 2's local result commits, `.venv` activation, then:

```powershell
python run_goal_loss.py selftest
python run_goal_loss.py preflight --device cuda
python run_goal_loss.py smoke --device cuda
python -u run_goal_loss.py run --device cuda --workers 4
python run_goal_loss.py verify --require-actor
Get-Content results/SUMMARY.md
```

Preflight requires the completed PC 2 exploration artifacts and its five real fresh encoders, validates their hashes and the exact stack, and never retrains missing artifacts. Previous critic-pilot result files are not required: the full local+global MAPPO critic is trained anew in both reward conditions. Smoke trains all four combinations with the real seed-0 encoder and checks uninterrupted versus interrupted/resumed actor weights, episode rows, exploration diagnostics and goal ledgers. Any failure stops before production.

`selftest` uses a small identified SMOKE encoder and temporary CPU outputs. It checks hand-computed loss events, simultaneous losses, continuing partner streams, excluded cases, once-per-stream/reset semantics, unchanged observations/world/evaluation rows, zero-penalty numerical equivalence to the old MAPPO/IPPO trainers, resumable reward accounting, cross-condition refusal, damaged artifacts, stale summaries, stack/source locks and the real persistent worker entry point. SMOKE values are not study results. Full production CUDA checks are performed on PC 2, not claimed from this CPU-only laptop.

## Outputs

Read **this folder's** `results/SUMMARY.md` (title `S3 goal-loss penalty pilot`), not the exploration/critic summaries. It contains four fresh rows: control/penalty MAPPO and IPPO; all five paired penalty-minus-control differences for each learner; their descriptive interaction; and per-cell training penalty accounting. Metrics include E1, P1, depth, exposure, cost/bundle and joint protection. P1/exposure/joint protection are fractions. E1/depth are per stream and cost per bundle. No automatic PASS, significance or superiority claim is produced. Incomplete runs, wrong reward/source/critic metadata, missing actors when required, corrupted diagnostics/ledgers/rows/traces and edited summaries fail verification.
