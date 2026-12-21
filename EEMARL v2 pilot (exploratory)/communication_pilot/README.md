# S2/S3 delayed communication versus self-information control

40 fresh training cells = two folds x MAPPO/IPPO x self/peer x five seeds. Existing natural concurrent workloads are retained, not the geometry-selected stress subset. This is exploratory validation, not a new final-test study.

## Exact channel

At decision T each actor receives its permitted current local state and the same shared history/occupancy as before, plus a payload from decision T-1. Every zone broadcasts its raw 106-float permitted local observation once; the receiver uses four fixed zone-indexed slots, with its own slot zero. Peer mode fills the three other slots with those senders' previous observations; self mode fills the same three slots with its own previous observation. At reset all slots are zero. If the simulator skips idle ticks, stale messages are cleared rather than presented as one-tick fresh. There is no recursive rebroadcast of already received messages.

This is a FIXED raw-observation broadcast with a LEARNED RECEIVER. The sender protocol/encoding itself is not learned. Hidden exposure, goal/progress flags and actual current/future commands are absent from the payload; a locally observed compromised status and previously seen techniques are permitted. The previous local vectors, including message input, are stored in PPO's rollout buffer and reused unchanged across PPO epochs. There is no fresh peer inference during PPO updates.

## Controlled architecture and training

The original actor is built first. A 424 -> 32 -> 6 tanh receiver branch adds residual logits. The final projection starts at zero, so initial logits equal the original actor. Both conditions have the same network size, initialization and RNG consumption; this is not an unmodified-old-network comparison. The receiver hidden layer has zero gradient on the FIRST update when its output weights are zero, and can learn after the output weights update; tests explicitly cover two steps.

Critics EXCLUDE the appended message in BOTH conditions: completed 468-input local/global MAPPO critic or original 238-input IPPO critic. Thus the controlled information change is at the actor, not a simultaneous critic-input expansion. The actors still already share stream histories/public occupancy, so the experiment measures the incremental value of peer local feedback/history only.

Training retains goal-loss penalty 5, cost curriculum, entropy .05 -> .01 schedule, original K=1/dead-end=0/one-tick-slot rules, E1-first checkpoint selection, 1,024,000 processed-command minimum budget (actual rollout overshoot recorded) and existing primary/three sensitivity evaluation draws. Evaluation reward and environment are unchanged. Both learners receive the same communication option. No environment rule is changed to favor MAPPO.

Five S2 encoders come from results_standalone/goal_loss_transfer; five S3 encoders from results_standalone/exploration_pilot. Full protocol, matching fold/seed/training identity, model/training-result hashes and software/device stack are checked. Missing production weights stop the run; smoke fixtures cannot be used by production preflight. No encoder retraining is performed.

## Results and integrity

Each cell saves actor.pt, full curve and training diagnostics, goal-loss ledger, primary and sensitivity episode rows plus command traces, and a primary zero-message intervention. Report every within-fold peer-minus-self seed difference for E1/P1, depth, cost, exposure and joint protection. Actor parameter counts and zero-message-minus-normal differences are in summary.json. The intervention shows dependence on the channel; it does not prove timing-specific cooperation. Zeroing removes payload values but keeps the learned branch/bias, appropriately isolating the input.

The source/protocol/encoder/stack lock prevents mixing cells. Resume restores cached messages and validates the mode. Persistent spawned workers avoid recycling; logs and 30-second heartbeats expose progress. Missing/corrupt actors, changed rows/traces/ledgers, incorrect architecture/source and stale summaries are rejected. Verify needs all 40 cells; rerun the same command to resume incomplete work and skip complete valid cells. No old study files or results are edited.

The launcher runs CPU fixture selftests, production CUDA/encoder preflight, CUDA smoke/resume, four-worker training and full verify. CPU development smoke covers both folds, both modes and both learners. CUDA must be checked on PC2. Communication bandwidth and transmission cost/dropout are not simulated; latency is exactly one simulator tick, with stale messages cleared across skipped idle time. Fixed slots assume stable agent identities. Mean improvements or message dependence alone do not prove coordination or MAPPO superiority; validation data and draw repeats are dependent.

Use Run-PC2.ps1 from the updated repository. Results go to this folder's results/SUMMARY.md and summary.json. Actor weights/resume files are retained locally and ignored by default; explicitly publish selected weights when pushing completed results. No sealed tests are opened.
