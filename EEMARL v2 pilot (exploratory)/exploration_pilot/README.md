# S3 exploration pilot

Twenty fresh RL training cells, exploratory validation only.

| Dimension | Setting |
|---|---|
| Fold | S3 |
| Learners | Transformer allpos + MAPPO; Transformer allpos + parameter-sharing IPPO |
| Seeds | 0, 1, 2, 3, 4 |
| Conditions | baseline; schedule |
| Per-cell budget | 1,024,000 processed commands, stopping at the first completed rollout crossing the budget |
| Baseline entropy coefficient | 0.01 throughout |
| Schedule | 0.05 initially, linear decay to 0.01 at half the processed-command budget, then 0.01 |
| World | Concurrent sim 0.2, two streams, K=1, one-tick high hold, extra partnerless exposure 0 |
| Curriculum | Existing cost ramp |
| Selection | Existing E1-first, then P1, earliest checkpoint on ties |
| Final evaluation | Existing 510 validation bundles in each of four settings |

The schedule is a declared implementation choice, fixed before any production exploration result.
PROTOCOL.json records it. No tuning grid, response warm-start or protection-reward change is included.
Schedule and baseline use the same seed-specific bundle generator, encoders and validation draws.
Policies can end bundles at different times and therefore consume different prefixes of the common
training-bundle sequence. Fresh baselines run on PC 2 alongside schedule cells; old PC 1 results are not
substituted for them.

## Dependencies on PC 2

This folder reuses the existing concurrent trainer cell lifecycle, encoder registry, simulator and PPO
parts. It needs the repository and the five original allpos S3 encoder artifacts. Copy these directories
from PC 1 to the SAME repository-relative locations on PC 2 if they are missing:

- `EEMARL v.1/results_standalone/encoders/allpos/S3/`
- `EEMARL v.1/results_standalone/encoders_trained/variants/allpos/S3/`

Include every seed folder s0 through s4, encoder_record.json, encoder.pt and train_result.json.
These weights are not obtained by git pull. Preflight loads every encoder and checks its hash,
training identity and validation BCE. It stops if one is missing or incompatible. It does not train
replacement production encoders. Old RL actors and Stage 0 result files are not required.
PC 2 can use its own CUDA/software stack, locked at the first new training run.

## Implementation

`exploration_train.py` is a numerical copy of concurrent_training/train.py. It adds the entropy
coefficient schedule and update diagnostics. The baseline matches original training in a tiny numerical
test, including actor and critic weights and sampled action frequencies. `run_exploration.py` binds this
trainer to the existing cell lifecycle in one sequential worker at a time. Source files of the previous
studies are not edited. Each cell identity includes the exploration code, condition, protocol and all
existing data/model dependencies. Cross-condition resume is rejected or restarted by the cell lifecycle.

Diagnostics include every update's entropy/coefficient, losses, gradient norms, critic explained
variance, sampled/executed response counts, mean response probabilities, observed-zone response usage,
and team reward conditional on a proposal. This last quantity is an association with a joint action,
not credit for one agent's response. Final primary evaluation is replayed to save goal-response events;
its rows must exactly match the final policy evaluation.

## Commands

Run from this directory in the repository's Python environment:

```powershell
python run_exploration.py selftest
python run_exploration.py preflight --device cuda
python run_exploration.py smoke --device cuda
python run_exploration.py run --device cuda --workers 4
python run_exploration.py verify --require-actor
```

Smoke uses tiny temporary cells of all four condition/learner combinations, plus interruption/resume
checks on baseline MAPPO and schedule IPPO. It uses a real production encoder. Selftests use a separate
small SMOKE encoder for CPU regression testing; these are never used by production cells.

Run logs persist in results/run.log. Each process writes a per-cell heartbeat. The persistent spawned
pool prints status every 60 seconds and detects failed workers. Completed compatible cells are skipped.
An interrupted cell resumes at its last validation checkpoint. Run the identical command again after a
failure. Keep one device/software stack and protocol in the same results folder.

## Outputs and interpretation

`results/SUMMARY.md` shows E1, P1, depth, exposure, cost, five schedule-minus-baseline seed differences,
goal-response counts and early/late training entropy and response-use summaries. JSON and gzip artifacts
retain every update and evaluation outcome. `verify` requires all 20 valid cells, checks the protocol,
stack, hashes, schedule, evaluation rows, goal traces and deterministic report regeneration. Actor files
are required by --require-actor and remain local. Report verification does not retrain policies.

The source S3 validation attacks and scheduling repeats are reused. This is post-hoc exploratory work.
There is no statistical superiority or automatic continuation verdict. An entropy increase need not
improve E1/P1. Report cost and exposure even if protection improves.

## CPU checks

Tests cover baseline numerical parity, schedule values and identity, all four tiny training cells,
exact resume, different-condition resume refusal, saved diagnostics and actor integrity, report
regeneration/tampering, stack/protocol locks and running-source changes. CUDA and the full-size 20 cells
must still be checked on the target machine.
