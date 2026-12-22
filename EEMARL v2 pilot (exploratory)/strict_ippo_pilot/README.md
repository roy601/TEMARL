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

## Goal-loss and depth follow-up

Enable this follow-up with `--reward-pilot` on every stage. Results are written to `reward_results/`. The original 20-cell results are archived with their original implementation at commit `6fe3b0c55`. Use that revision to verify those artifacts.

The follow-up trains 60 fresh cells across S2 and S3, five matched seeds and both learners. The original simulator and reward at evaluation, the frozen encoders, the 1,024,000-step budget, and the E1-first checkpoint rule apply to all three conditions.

| Condition | Extra training penalty per eligible goal loss | Extra training bonus per newly engaged distinct technique |
| --- | ---: | ---: |
| Control | 0 | 0 |
| Goal loss | 5 | 0 |
| Goal loss plus depth | 5 | 0.20 |

The goal penalty applies once when an eligible episode terminates at its objective. The depth bonus counts each technique the first time it is engaged in an episode, including multiple new techniques on a single command. The simulator already has a depth reward for a command with any novel engaged technique. The two paired contrasts estimate the goal penalty effect and the incremental depth bonus effect given the penalty. Inspection includes E1, P1, depth, exposure and cost.

The follow-up builds local observations from an explicit list for both learners. Each agent receives its ID, own sighting and already observed local command tags, own executed response, own engagement feedback and an embedding of its own history. Simulator compromise flags are also removed because they are derived from simulator state. The history encoder consumes dataset tags as a proxy for available local telemetry. Those tags are only provided after the command occurs. Shared reward is used to compute PPO targets and both learners share parameters across agents within a policy. Neither is a peer observation. Strict IPPO has zero-filled global slots. MAPPO's critic can additionally see training-only global state. Each policy is evaluated with identical local input rules.

### S2 diagnosis before training

Greedy CPU replay of the four saved policies matched all 240 stored evaluation rows exactly. The table shows protected episodes for the trace responsible for 21 of the 22 additional failures by MAPPO across S2 seeds 1 and 3. The other difference was one protected `6_macro_binary` episode for IPPO at seed 3.

| Seed | Trace | MAPPO protected | Strict IPPO protected |
| --- | --- | ---: | ---: |
| 1 | `1_autostart_localaccount` | 1/20 | 11/20 |
| 3 | `1_autostart_localaccount` | 2/20 | 13/20 |

None of MAPPO's lost episodes on these seeds ended with its target-zone response denied by the budget. On the trace above, 11 of the 37 MAPPO losses followed earlier exposure. Another 23 ended with an executed environment response while the simulator had yet to mark the honeypot exposed. IPPO's 16 losses on that trace all ended with a persona response, and 10 followed earlier exposure. These are observations from the policies' own trajectories. They do not isolate the causal effect of swapping responses.

## S6 additional-fold comparison

Use `--additional-fold` on each stage of `run_strict.py` to train 10 fresh cells (five paired seeds and two learners). Both learners use the fixed `goal_loss_depth` reward from S2/S3, with a one-time −5 penalty per eligible goal loss and +0.20 per newly engaged distinct technique. The five S6 encoders come from the existing goal-loss transfer artifacts and remain frozen. The simulator, restricted actor observations, budget, original evaluation reward and E1-first selection follow the reward pilot.

Results go to `s6_results/`. The summary reports E1, P1, depth, exposure, cost and five paired MAPPO-minus-IPPO differences. This is a comparison under one fixed reward. The S6 training split differs, but its three validation traces already appear across S2 and S3, so this is not independent validation on unseen attacks. For original S2/S3 reward-pilot verification, use its archived revision `6791d51c2`.

### S6 replay before the reward ablation

Greedy CPU replay of all ten saved combined-reward actors reproduced all 600 archived episode rows exactly. Actors and episode rows matched their recorded file hashes. The table pools five paired seeds and 20 draws per trace.

| Validation trace | MAPPO protected | Strict IPPO protected |
| --- | ---: | ---: |
| `1_autostart_localaccount` | 28/100 | 46/100 |
| `2_cron` | 1/100 | 1/100 |
| `3_ssh_apt` | 0/100 | 0/100 |

On the first trace, the protection gaps for MAPPO minus IPPO were −10, +11, −8, −11 and 0 episodes by seed. The higher-protection learner in each of the four differing seeds executed a persona response at the terminal target decision in its lost episodes on that trace. In seed 4 both learners used that response there and protected 13 episodes each. Across all three traces, none of the 524 terminal goal losses had a denied response for the target agent on that final tick. This describes responses reached under each learned policy. It does not identify the effect of replacing a response or rule out an earlier budget constraint.

### S6 goal-loss-only pilot

Run `run_s6_goal_loss.py` on PC2 with the stages `selftest`, `preflight`, `smoke`, then `run`. Pass `--device cuda` to each stage and `--workers 4` to `run`. Ten fresh cells use the −5 eligible goal-loss penalty without the incremental +0.20 depth bonus. The original simulator reward, including its existing novelty component, remains the base reward. Fixed encoders, local information, centralized critic inputs, training budget, seeds, validation draws and E1-first checkpoint selection match the archived combined condition.

The driver checks the ten archived combined-reward cells, their weights and the original PC2 stack before starting. It stores the ten new cells and a paired reward-effect report under `s6_goal_loss_results/`. The combined cells remain under `s6_results/`. Re-run on the same stack to resume incomplete cells or check the finished pilot with `verify --device cuda`.

### S6 matched-cost checkpoint pilot

Run `run_s6_cost.py` through `selftest`, `preflight`, `smoke`, then `run`, with `--device cuda` and `--workers 4` on the training stage. Results go to `s6_cost_results/`. The ten S6 cells use the existing five paired seeds and frozen encoders. They train with the combined reward (−5 for an eligible goal loss and +0.20 per newly engaged distinct technique) and save all ten scheduled validation checkpoints per cell. The archived runs only have the previously selected actor's weights. Each cell trains once for both caps and the original E1-first selection.

The same mean cost caps, **3.90** and **4.30** per episode, apply to both learners on selection draws. The limits were chosen using the prior S6 results to place the lower limit near the previous MAPPO mean and provide a modest increase of 0.40. Among feasible candidates, selection maximizes P1, then E1, then depth, then picks the earlier checkpoint. A seed without a feasible candidate is marked infeasible. Reporting means use the same seeds with feasible selections for both learners under both limits. Per-seed rows retain every selection, including infeasible cases, and the summary counts reporting-time cap overruns. Reporting uses different draws of the same S6 traces. The cap restricts checkpoint selection and permits the reporting mean cost to differ.

The verifier checks checkpoint coverage, weights, selection decisions, episode row identity and recomputed final metrics. Re-run with the same stack to resume. The capture option changes the source fingerprint. Verify the archived fixed-reward S6 run at revision `173388fbf` and the archived S6 goal-loss-only run at revision `ed064e76f`.

### S6 checkpoint selection with engagement floors

Run `run_s6_checkpoint.py selftest` then `run_s6_checkpoint.py run --device cuda` on the original PC2 stack. The driver verifies and reuses the ten matched-cost cells and their saved checkpoint weights. It compares the original cost-only selection with a second rule requiring selection mean cost at most 3.90, E1 at least 6.0, and depth at least 7.0. Among eligible checkpoints it maximizes P1, with E1, depth and earliest update as tie-breaks.

The floors are fixed exploratory thresholds informed by the earlier S6 results. Saved selection curves imply feasible checkpoints for four MAPPO seeds and three strict IPPO seeds, with two seeds in common. Means use this common cohort across both rules and learners. All five seeds are shown separately. The evaluation uses another 60 draws per validation trace and seed. The underlying traces are reused, and reporting checks whether cost or engagement constraints still hold. Outputs are written to `s6_checkpoint_results/`.
# S6 MAPPO versus independent IPPO

`run_s6_independent.py` compares the five verified S6 MAPPO cells from the
matched-cost pilot with five new IPPO training cells. Each of the four IPPO
agents has its own actor, local-only critic, actor and critic optimizers, random
generator, advantage statistics, and value normalizer. An IPPO critic receives
no global-state input. Each agent trains on its own action, local observation,
and local history. The simulator supplies a common team reward and episode
termination. MAPPO and IPPO both use the same frozen encoder parameters, with
separate per-zone history windows and no encoder updates during PPO.

Both learners use the original single-stream S6 environment, goal-loss penalty
of 5, depth bonus of 0.20, the same five seeds, the same frozen fold, and
1,024,000 environment steps per seed. Reporting always uses matched random
draws on the S6 validation traces. The primary rule picks the highest
selection P1 subject to mean cost ≤ 3.90, E1 ≥ 6.0, and depth ≥ 7.0. A cost-only
rule is reported alongside it. The cap applies to selection scores. Reporting
breaches and seeds without feasible candidates are visible in the summary.

Run `selftest`, `preflight --device cuda`, `smoke --device cuda`, and then
`run --device cuda --workers 3` on PC2. Preflight checks the archived MAPPO
training provenance and loads the five original frozen encoders on the selected
device. Both checkpoint pools are scored again on that device using the same
selection draws. Workspace
outputs go under `s6_independent_results/`. Rerunning continues incomplete
training from a local checkpoint and validates already completed cells.
`verify --device cuda` rechecks all artifacts and regenerates the comparison.
Use only resume files created by your own run.

The comparison varies both parameter sharing and critic information. It
estimates performance of the two implementations on one exploratory fold.
It does not isolate the effect of centralized value input. Reporting draws
reuse validation traces and are not independent attacks.

## Fresh S6 matched replay

`run_s6_matched_replay.py` loads the cost-only checkpoints from the completed
independent IPPO comparison. Run `selftest`, `smoke --device cuda` and
`run --device cuda`. The smoke verifies checkpoint provenance for all five
seeds and checks exact parity against ordinary replay for both learners.
Each seed uses fixed fresh draws shared by both policies without training
or checkpoint reselection. The output contains per-seed performance,
paired outcomes, response and budget diagnostics, and detailed goal
response counts for seeds 0, 2, and 3. Find the report and compressed
episode telemetry under `s6_matched_replay_results/`.

## S6 alternative response replay

`run_s6_alternative_response.py smoke --device cuda` checks both saved MAPPO
seeds. `run_s6_alternative_response.py run --device cuda` compares all six
defensive responses at the first eligible, unexposed goal opportunity where
an executed high response failed in the baseline. Each arm changes one action
proposal in the goal zone and continues with the frozen policy and original
budget arbitration. Replay validates the unchanged decision prefix and runs
an exact original-action control. The report includes all-episode and
intervention-only P1, E1, depth and cost. The comparison is retrospective and
uses the matched replay's S6 validation draws. Outputs are saved in
`s6_alternative_response_results/`.

## S6 local-history switch

Run `run_s6_local_switch.py selftest`, `smoke --device cuda`, then
`run --device cuda` for the five saved cost-only MAPPO checkpoints. The rule
changes a proposed `high_environment` to `high_persona` if the agent sighted
activity in the previous tick, its own executed response was
`high_environment`, and its own engagement flag was false. The trigger sees
only the original agent-local features. No model update or checkpoint
selection occurs. All episodes use the same draws as the S6 matched replay.
The mean actual cost limit of 3.90 is a reporting gate per seed and for the
five-seed mean. The simulator's response budget still applies. Results go to
`s6_local_switch_results/`.
