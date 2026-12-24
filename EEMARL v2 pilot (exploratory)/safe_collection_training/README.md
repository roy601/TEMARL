# Safe collection mission training pilot

This pilot trains MAPPO and fully independent IPPO on the synthetic four-zone CasinoLimit safe collection environment. There are three concurrent recorded attacker streams, one fixed honeypot per zone, a synthetic protected Admin asset, K=1, real simulated decoy transitions and permanent production isolation after containment.

## Experimental choices

There are 50 fresh training cells, comprising five legacy attacker folds, five seeds (0 through 4) and two learners. Each fold trains on three groups of recorded attackers, selects a checkpoint on its validation group and evaluates on its test group. These attackers have been analysed in previous studies. Results are exploratory. The synthetic mission does not supply new ground-truth CasinoLimit attacker goals.

Equal training budget means exactly **131,072 joint decision steps** per cell. Each joint step supplies one transition to each of the four agents. There are eight parallel environments. A joint tick can process one to three recorded commands, depending on prior outcomes. Processed-command counts are recorded and may differ between policies. This pilot does not claim equal command counts or equal wall-clock computation. Evaluation schedules and their keyed draws are paired across learners and all training seeds in each fold.

Both methods use four separate actors, four separate critics and eight separate Adam optimizers. There is no parameter sharing between zones. Every actor has a 32-unit GRU over the last 16 local technique sets, followed by an MLP with two 128-unit tanh layers. These local history encoders are learned from scratch through PPO. This is a new matched pilot architecture, not reuse of the earlier frozen Transformer encoders or MAPPO_CF weights. No external encoder checkpoints are required.

Every actor receives exactly the same type and width of local input in both learners. Inputs include its zone ID, its own last executed response, counts of its current local sessions, local mission-attempt alerts, local decoy/isolation flags, and its own zone history. A fixed normalization by the public maximum of three streams is used. Two unused scalar entries stay zero. No other zone history, clock, incoming message, global high-response load, hidden exposure, future command or target progression is supplied to actors. The synthetic mission-attempt alert is an existing environment sensor, not a learned prediction, and should be described as an assumption in the paper.

Independent IPPO critics receive exactly that agent's local input. MAPPO critics additionally receive 24 current simulator-state features, eight per stream, covering progress, location, exposure, isolation, decoy timer/hits and live status. No future command labels or pre-drawn random numbers are provided to critics. The extra critic input increases MAPPO critic parameter count. Counts are saved per cell. Actor architecture, initialization, reward, hyperparameters, transition budget and evaluation schedule otherwise match.

Recorded technique labels are assumed available from local honeypot observations even when engagement fails, following the mission environment. No raw-command technique detector is trained or validated in this pilot.

This primary comparison has no CF credit and no peer communication. `messages=False` is used for both learners. Actions select one of the six response classes. Cooperation can still arise from learned complementary responses, the common team reward and shared K=1 resource. The coordinated-message rule audit established a communication-enabled mechanism. Its numbers are context and do not predict this silent training comparison. Communication-enabled training should be a separately declared follow-up with the same communication opportunity for both learners.

## PPO and selection

Team reward is the environment's unmodified engaged-command reward minus actual response cost and a penalty of five for each newly compromised synthetic target. No new collection bonus, depth bonus, containment bonus, cost curriculum, privileged teacher or warm-start is added.

Settings are learning rate 0.0003, gamma 0.99, GAE lambda 0.95, PPO clip 0.2, entropy coefficient 0.02, four PPO epochs, four minibatches and gradient norm cap 0.5. Rollouts have up to 64 ticks in eight environments. Four validation checkpoints are scored on the same 24 validation bundles. Selection is lexicographic synthetic P1, then E1, then depth, then lower total cost. Final evaluation has 48 bundles per cell, on the fold's separate evaluation attackers. The rule was chosen before any full-size pilot result exists.

PPO uses the sampled/proposed response and its rollout log probability. Executed responses can differ after K arbitration. GAE uses terminal flags to prevent value bootstrap into a reset episode. Each agent normalizes its own advantage samples. Critics have no shared value-normalization statistics. The central critics may see current global state only during training. No actor/critic encoder is shared.

## Metrics and outputs

Report E1 and depth per stream, explicit synthetic protection, compromise, unresolved, exposure, handoffs, pre/post-containment E1, total actual cost per bundle, cost per engagement and unshaped episodic return. Final results include each seed/fold pair and overall averages. Repeated draws are not independent attack examples. There is no automatic significance or superiority label.

Each cell stores `actor.pt`, a selected-policy snapshot, `resume.pt`, a full training state saved at every PPO update, `progress.json`, and `result.json`. The result includes validation curves, full evaluation episode summaries, draw schedules, parameter counts, training decision and command counts and the actor SHA-256. Checkpoints remain on the training PC and are ignored by Git by default. All code, configs, corpus/split hashes and numerical settings are pinned in `results/LOCK.json` and each cell identity.

Resume restores environment states, random generators, optimizer states, best policy and curves at the previous completed update. The cell's device, Torch/CUDA/cuDNN/NumPy/Python and hardware stack must match its lock. Identical code/data files checked out with LF or CRLF give the same identity. A corrupted or incompatible completed cell fails verification and is retained for investigation.

`verify --rerun` checks every planned cell and regenerates its evaluation rows using the saved actor, same stack and draw schedules. It then writes `SUMMARY.md`. Missing or invalid cells cause failure. Only the full 50-cell design produces the main report.

## PC1

Use `Run-PC1.ps1 -Workers 8` from this folder. It runs environment tests, training tests, CUDA preflight, deterministic CUDA smoke/resume, the full pilot and all saved-policy replays. Worker processes persist and are spawned without automatic worker recycling. Progress appears at least every 30 seconds in the parent and after validation checkpoints in each worker. Every completed update also refreshes its progress file. Repeating the same command retains completed cells and resumes partial cells. CUDA is checked on PC1 because development tests here use CPU.

The script selects `thesis_env/Scripts/python.exe` in the repository. Torch and NumPy are required. No dependency installation or encoder training occurs automatically. Eight workers is the initial GPU concurrency choice. GPU throughput has not been measured here.

## Verification coverage and limitations

Tests check identical initial actor tensors and actor inputs, local critic isolation, hidden/future/peer information isolation, disjoint parameters/optimizers, per-agent updates, manual GAE values, budget rejection, proposed-action semantics, split disjointness, saved-policy replay, weight corruption and exact interrupted/uninterrupted training equivalence. Smoke also exercises two actual spawned worker jobs. The environment's separate safety suite is run before training on PC1.

The target, mission alerts, response probabilities and perfect decoy isolation remain simulator assumptions. Continuing recorded commands after isolation does not establish how a real attacker would behave. A central critic may or may not improve protection or engagement in this task. Fifty full cells have not been run on this development computer.
