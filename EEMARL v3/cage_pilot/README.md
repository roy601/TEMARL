# CAGE-inspired CAM-LDS development pilot (24 cells)

Implementation only: no tests, smoke, preflight, audit or training have been run on the development PC, per the user's instruction. PC1 is the first execution and acceptance gate. Do not describe this implementation as tested until its PC1 script passes.

## Scope and hypotheses

This is a small synthetic network-defence study inspired by CAGE Challenge 4's segmented defenders, partial observations, delayed communication, action duration and changing mission priorities. It is **not CybORG**, an implementation of the CC4 benchmark, a new real dataset, or a demonstration that MAPPO must win. Coordination may improve some outcomes and worsen spending or service availability. The experiment measures that trade-off.

Reference: https://cage-challenge.github.io/cage-challenge-4/pages/

CAM-LDS's four fixed defender zones (DMZ, LAN, User, Admin), original recorded technique sequences, native zone paths, targets, efficacy, exposure and goal progression are retained. Zone mappings themselves are inherited dataset/model assumptions. Three distinct recorded attacks run concurrently, starting at random offsets 0–4 in training. Evaluation uses the same fixed staggered bundles for every arm, not outcome-selected or future-zone-aligned starts. The recordings were collected separately. Attacker reactions and outcome probabilities are simulated.

Only MF1 and MF4 development folds and seeds 10, 11, 12 are used. Each arm has six cells, 24 total. Training reads each fold's training runs. Checkpoint selection and reporting use the same select attackers but different fixed draws. No eval split is opened. These attackers have already been analysed in earlier studies. This is exploratory, not an independent confirmatory test or unseen-scenario benchmark. MF3 and complete dataset coverage are not claimed.

## New network mechanisms

- Shared **K=1** high-response capacity for every arm, partner capacity one and dead-end exposure 0.4.
- Decoy handoffs follow a fixed bidirectional graph between zone-agent indices: 0–1, 1–2, 1–3, 2–3. Indices follow the upstream `AGENT_ZONE` order. Native recorded movement is preserved as abstract multi-hop routing. This graph limits **decoy handoffs**, not the original attack recordings.
- A high-interaction decoy must first be prepared. Preparation takes one decision tick, costs 0.1 and becomes available at the next decision for four ticks. Attempting high before readiness executes ordinary. This is separately counted from budget denial.
- Each action selects one of six original responses or preparation, plus one of four message symbols. Symbols have no oracle semantics: policies learn when/what to send. Nonzero symbols cost 0.01. A neighbour receives a symbol in the **next observation**, never during the same joint decision. There is no sequential current-action announcement advantage.
- Mission phase changes every 16 ticks. Critical service chains are zone-index pairs (0,1), (1,2), (1,3). Preparing a zone leaves 50% capacity for that tick; executing high leaves 75%. Service-chain availability is the product of node availability, with reward penalty 0.2 times outage. These are explicit synthetic resource-contention assumptions, not measured production effects. Costs and disruption are separately reported.
- No hardening timer, post-containment collection, pooled mission-v1.2 dynamics, new target rewriting, privileged sensor, forced cooperation handshake or observation of the next real command is added.

The handoff simulator is copied from `concurrent/sim.py` engineering version 0.2. Its only scientific edit is graph filtering of eligible lure partners, plus a version label. Preparation, messages and service effects are in `environment.py`. Original files are untouched.

## Information and learning fairness

| Arm | Actors | Critics | Advantage |
|---|---|---|---|
| MAPPO | four separate local actors | four separate central critics | team-reward GAE |
| MAPPO_CF | same | same | counterfactual one-step TD difference |
| independent_IPPO | four separate local actors | four separate local critics | team-reward GAE |
| independent_IPPO_CF | same | same | counterfactual one-step TD difference |

Neither actors nor optimizers are shared between agents in any arm. Actors have the same architecture and identical initial actor tensors across arms within each seed. Actor parameters, action spaces, messages, frozen encoders, rewards, environment transitions, seeds, schedules and on-policy tick budgets are matched. There is no MAPPO-only actor input. Critic hidden widths match; central input layers necessarily have more parameters, and counts are reported. There is no hidden HPO or per-arm tuning.

Every actor sees its own ID, preparation timer, previous chosen operation/message, local engagement/count/denial feedback, public mission phase, previous own-zone technique labels, frozen-encoder representation of own histories and one-tick-delayed neighbour messages. Histories are separate by agent and stream before being averaged locally. No other zone's log enters a local encoder. Shared deterministic encoder weights/cache are frozen and carry no other-agent training gradients or hidden recurrent state. Clean recorded technique labels are assumed available after command execution; a real noisy labeller is not evaluated.

Local critics receive exactly that actor observation. Central critics additionally receive all local observations and current physical stream state (progress, exposure, zone, redirect, visited technique set, past labels and scenario target metadata). They do not receive future commands/positions, unexecuted goal flags, random draws or future events. In this valid non-parameter-shared MAPPO variant, actors stay separate and only the critics' information scope changes. MAPPO here is a new pilot architecture, not a reuse of old trained MAPPO weights.

The reused encoders were trained on full-stream history windows. An agent's own-zone history can omit commands executed elsewhere, creating an observation-distribution shift. Both methods receive the same fragmented-history treatment. This pilot does not claim that previously reported full-stream prediction F1/calibration transfers to these local windows. IPPO with permitted messages remains independently optimized but is not a silent, no-peer-information baseline.

CF replaces **one agent's entire sampled action** with ordinary/silent/no-prepare while keeping every other action and pre-drawn environmental uniform unchanged. Actor advantage is:

`r_actual - r_baseline + gamma * (live_actual * V(next_actual) - live_baseline * V(next_baseline))`.

Critic targets remain full team-reward GAE returns. Plain arms use GAE for actor advantages too. This CF is a simulator-assisted training extension, **not a defining property of MAPPO or standard IPPO** and not COMA. Even local IPPO_CF gets joint-outcome credit through the training signal, though no global state enters its actor/critic. Report that augmentation explicitly. Message effects may require more than the one-step approximation, so CF can fail.

All agents have their own optimizers and per-agent advantage normalization. There is no cross-agent value normalization. PPO uses the **sampled action**, not the budget-modified execution. Critic values bootstrap across rollout truncation and stop at episode termination. Returns are unnormalized, with clipped squared-error critic loss, gradient clipping and fixed hyperparameters in `config.json`.

## Encoders and budgets

Six original Transformer encoders are required: MF1/MF4 × seeds 10/11/12. The loader searches `EEMARL v.1/results_standalone/tuning_study/` first, then `.../multifront/`. It accepts only the corresponding full-cap adopted record and uses the original registry loader to validate checkpoint bytes, training identity and recorded validation behaviour. No encoder is trained, silently substituted or downloaded. Missing artifacts stop preflight with their fold/seed. Every arm of a pair uses the same verified checkpoint.

Training budget is 131,072 **joint on-policy ticks** per cell (128 updates × 16 environments × 64 ticks). Commands actually processed vary with termination and are reported. CF computes four additional one-step branches per actual joint tick, so total simulator use and wall time are **not equal** to non-CF arms. The factorial critic comparison within each CF condition has equal branching. A compute-matched long-training control would be required to attribute CF gains beyond extra simulator access; it is outside this 24-cell pilot.

Reward is upstream engagement/depth/exposure/chain reward minus full executed-response costs from the start, minus preparation/messages, minus the mission-outage penalty, minus 5 once per newly lost eligible goal. Upstream depth bonus and all other payoff constants remain those of the frozen config and are identical across arms. No cost/entropy ramp or extra depth shaping is introduced. Evaluation metrics are unshaped physical outcomes. Actual cost is spending, not reward penalty.

Checkpoint selection is declared in `config.json`: highest select P1, then E1, then depth, then lower cost. The initial untrained checkpoint is a candidate. Evaluation uses 120 select bundles at each check and 240 fresh-draw select bundles for reporting. This reuses attacks for selection/reporting and does not remove selection bias. No metric superiority, significance or automatic PASS claim is emitted. Report all three paired seed differences per fold, not seed repetitions as independent attacks.

## PC1 pipeline and verification

`Run-PC1.ps1` runs, in order:

1. Hand-built selftests for data splits, dimensions, local/global isolation, future/draw isolation, preparation, graph handoffs, K1, delayed messages, private histories, actor parity, independent learners, GAE, finite updates, CF branches and corrupted checkpoint detection.
2. Preflight of all six real encoders and dimensions, including CUDA availability if requested.
3. Descriptive fixed-low/local/message rule audit on matched bundles. Costs are reported; there is no mandatory positive result or claim of theoretical headroom.
4. Tiny scratch-only runs of all four arms with the real encoder and requested device. Every arm must match uninterrupted vs resumed tensors/curves/results exactly and fully replay its evaluation. Smoke files are discarded, not accepted as pilot cells.
5. The 24-cell run with a permanent spawned-worker pool, 60-second progress, per-update heartbeat and resume every eight updates. Worker death is reported; the same command resumes finished cells/updates. Resume is tied to source, config, encoder and execution-stack identity. Use only one writer.
6. Verification of every selected checkpoint/hash/result and full replay of both normal and muted evaluations: **11,520 bundle episodes** after all 24 cells finish.
7. Summary tables, all paired seed differences and compute/message accounting.

Do not change code/config or CPU/CUDA stack while resuming an existing run. A mismatch stops rather than mixing results. No tests have been run locally on the development PC. If any PC1 gate fails, the script stops before the next stage and retains results. Statistical power is limited with two folds and three seeds.

Selected actor AND critic weights live in `results/cells/<arm>/<fold>/s<seed>/actor.pt`; this filename holds all four actors/critics. A local ignore exception permits committing them with results. Resume optimizer/environment files stay local and ignored. No original encoder weights are duplicated or modified. Back up PC1's original encoders separately.

Final reports: `results/SUMMARY.md`, `summary.json`, `RULE_AUDIT.json`, `PREFLIGHT.json`, `VERIFY.json` and each cell's curve, weights and compressed evaluation rows.
