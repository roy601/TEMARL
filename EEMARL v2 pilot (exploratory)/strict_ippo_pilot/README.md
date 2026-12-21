# Matched MAPPO and strict IPPO pilot

This is an exploratory validation comparison in the original EEMARL v.1 one-attack environment. Four zone agents use the original six responses, reward, replay, arbitration, lure and exposure rules with K=2. Both alternatives are trained fresh because the previous actors used shared-stream history.

| Component | MAPPO | Strict IPPO |
| --- | --- | --- |
| Actor policy and parameters | Same gated architecture, shared across four agents within each run | Same |
| Actor inputs during training and evaluation | Agent ID, last local sighting and observed command labels, own executed response and outcomes, and an embedding and reliability computed from its own observation history | Same |
| Critic inputs | Actor's local features plus the simulator's global state | Actor's local features plus zeros |
| Training | Shared team reward, per-agent GAE and PPO updates with the sampled actions, same value and advantage normalisation | Same |

Local inputs omit team load, the simulator clock and partner notification. No future command, future location or objective flag is given to either actor. State at reset hides the scenario entry zone. No other agent's trajectory is given to the actor or IPPO critic. The centralized critic receives training-only simulator state with future trace length and reset entry zone masked. The critic networks and their parameter counts match. Per-agent advantages use each row's value prediction and the shared team reward. Batch normalisation of advantages and value targets is shared across the training batch for both learners.

One frozen Transformer is reused for each matched fold and seed. Its checkpoint and validation calibration come from the original fold's full-stream encoder protocol. At inference it processes one honeypot's past label sequence per input, with no attention across honeypots. The labels are dataset annotations for already seen commands. This pilot assumes those annotations are available locally. It does not establish effectiveness with raw honeypot logs.

## Protocol

- 20 cells across S2 and S3, five seeds per fold, two learners.
- Each cell uses 1,024,000 environment steps and 250 PPO updates. Training hyperparameters follow v.1. No exploration schedule or goal-loss penalty is added.
- All cells use the existing v.1 training and validation partitions. The preflight verifies the ten committed allpos encoder checkpoints and their training identities. No sealed test evaluation is opened.
- The ten checkpoint checks select highest validation E1, then P1, then earliest checkpoint. Reporting uses 20 fresh draws per validation trace and the same draws for both learners within each fold and seed.
- The overall table averages the ten cell means per learner. The report includes each paired seed difference. It is descriptive because selection and reporting reuse validation traces and repeated draws share the same underlying attacks.

## Run and verify

Use PC2's existing CUDA-enabled Python environment. From the repository root run the following stages with that Python and the script `EEMARL v2 pilot (exploratory)/strict_ippo_pilot/run_strict.py`.

1. `selftest` checks observation isolation, critic parity, replay compatibility, local handoff routing, and the saved-cell lifecycle.
2. `preflight --device cuda` checks CUDA and loads all ten encoders.
3. `smoke --device cuda` checks exact interrupted/resumed training for both learners and a production-size PPO update in each of two spawned workers. Smoke artifacts use temporary directories.
4. `run --device cuda --workers 4` trains the 20 cells, validates result rows and actor weights, and writes `results/SUMMARY.md`.

Rerun the same training command to skip verified cells and resume incomplete cells from their last saved checkpoint. Use the same PC and Python/device stack. The verifier is also available separately as `verify --device cuda`. Use `--results <absolute-directory>` for a separate run. The pilot keeps generated artifacts local by default.
