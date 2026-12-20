# S6 paired checkpoint-selection pilot

Ten fresh training cells = Transformer MAPPO/IPPO x five seeds. Penalty 5, S6 encoders, actor inputs, concurrent world, cost/entropy schedule, PPO hyperparameters, budget (1,024,000 processed commands, rollout overshoot recorded), selection draws and four final evaluation settings remain unchanged.

## Two policies from each training trajectory

1. E1-first: original maximum selection E1, then P1; earliest checkpoint wins ties.
2. P1-floor: maximum selection P1 among checkpoints whose selection E1 is at least 95% of that same run's maximum selection E1. Ties: higher E1, then earliest update.

Update 0 is never selectable. The 95% threshold is fixed before this pilot, an exploratory trade-off chosen after prior S6 results. It is not claimed optimal. The floor applies to selection-set scores: final evaluation can lose more than 5% E1, which is explicitly reported per seed without filtering failures.

One PPO run per cell supplies both choices, so this is ten trainings and twenty selected policy evaluations, not twenty independent trainings. Every selectable checkpoint is saved under `checkpoints/u<update>.pt`; the original actor.pt is E1-first and p1_actor.pt is P1-floor. Selection candidate scores, chosen updates, hashes, and both policies' primary/sensitivity episode rows are retained. The entire candidate bank is in resume state.

## Prior curve diagnosis

Run `python analyze_s6.py` to regenerate `analysis/S6_CURVES.md` and JSON from the completed S6 goal-loss results. Those are retrospective selection curves, not alternate final results (weights for those past checkpoints were not retained).

The proposed rule changes checkpoints in only 2/5 seeds for each learner. Mean selection P1 gains are 0.882 percentage points for MAPPO and 0.784 for IPPO. Both learners have zero selection P1 throughout seed 0 despite nonzero final P1. Thus selection has limited/noisy evidence and is not established as the main MAPPO bottleneck. Critic explained variance improves for MAPPO but does not establish better response choices. All seeds remain in the report.

## Implementation and verification

`selection_train.py` is a pinned copy of exploration_train.py. Changes are limited to resume version, candidate-bank initialization/append/return and source-file identity. PPO, RNG calls, base selection and evaluation scheduling are unchanged. Tests compare actor/critic tensors, diagnostics, chosen update and complete RNG states with the original trainer under the same goal-loss adapter.

The runner reuses the tested S6 goal-loss cell/reward/ledger lifecycle in a new results root. It reuses the five original goal_loss_transfer S6 encoders and checks full protocol, fold/seed training identity, training result, checkpoint hash, original software/device stack, source and protocol locks. No old files are edited. Production requires matching encoder artifacts; the fixture encoder switch is restricted to smoke.

The verifier requires all ten complete cells, every candidate weight, both selected policies, goal ledgers, curve/selection consistency, row hashes, exact declared bundle keys and valid simulator accounting for all four settings, recomputed summaries and unmodified final report. It fails on empty, incomplete, stale or corrupt outputs. Failed jobs cause a nonzero run exit. The spawned persistent pool prints progress/heartbeats every 30 seconds and writes results/run.log. Repeat the same command to resume incomplete work and skip complete valid cells.

Early implementation checks caught and fixed a mutable trainer-binding recursion and a mistaken assumption about episode-key storage; the final tests exercise the real entry point with two spawned workers. Candidate and selected weight removal/corruption, stale summaries, encoder/stack changes and deterministic interrupt/resume are tested.

## PC2

From the repository root, use `Run-PC2.ps1`: CUDA check -> CPU selftests using explicitly marked development fixtures -> production encoder preflight -> CUDA smoke with real encoders -> four-worker training -> full verifier -> summary. No new encoders should need training. Old S6 goal-loss-transfer weights must be available; they were already committed with the completed forty-cell experiment. Missing/mismatched production artifacts stop the command.

```
python "EEMARL v2 pilot (exploratory)/checkpoint_selection/run_selection.py" selftest
python "EEMARL v2 pilot (exploratory)/checkpoint_selection/run_selection.py" smoke --device cpu --smoke-encoder
```

Only CPU execution is validated on the development PC; PC2 checks CUDA before production. The script does not open sealed tests. This remains exploratory validation: checkpoint selection and reporting reuse attacks, repeats are not independent attacks, no significance or MAPPO-superiority claim is made. No new communication or protection reward is introduced. Weights are locally retained and ignored by default; explicitly publish them with the results after completion.
