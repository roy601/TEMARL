# Environment assumptions: what is recorded and what is simulated

The simulator replays recorded CAM-LDS attacks. A decision affects only the simulated defender side, and the attacker never reacts to it. The table separates what comes from the data from what is a declared assumption.

Sources:
- `EEMARL v.1/ENVIRONMENT_SPEC.md` and `eemarl/envs/env.py`: single-attack world, v1 test, adapted baselines, Family 7.
- `EEMARL v2 pilot (exploratory)/multifront/PROTOCOL.json`, `concurrent/sim.py` and `tuning_study/PROTOCOL.md` §3: three-attack world, multifront and the tuning-study confirmation.

**Source** column:
- **R** = recorded in CAM-LDS;
- **D** = derived from the recordings by a fixed rule;
- **S** = simulated or declared assumption, not measured on a deployed honeypot.

## Shared by both worlds

| Element | Value / rule | Source | Note |
|---|---|---|---|
| Attack commands and their order | 34 recorded runs, 904 commands, frozen order | R | Replayed unchanged. The attacker does not adapt to any response |
| ATT&CK technique labels | 81 parent techniques, multi-label per command | R (labelled dataset) | |
| Scenario, variant, recorded zone of each command | as recorded | R | |
| **History input to the encoder and actor** | the recorded technique sets of the previous ≤ 16 commands | S | Assumes a **perfect command → technique labeller**. A deployment would have to infer these labels from raw commands, with errors |
| Goal and P1 | The goal is reached when **one** goal command executes *unengaged* in the scenario's target zone (goal_steps = 1). The check uses the zone where the command actually executes after any lure redirect, so a goal command redirected out of the target zone does not count. P1 = the eligible episode never reaches its goal | D (D1.0 rule) + S | 33 of 34 runs are eligible. Run "4" (S4) is excluded because its goal is on the undefended firewall |
| Honeypots | four fixed interfaces: DMZ, LAN, User, Admin; Internet and firewall undefended | S | Never moved or created; only the response changes |
| Response classes | ordinary, low_network, high_environment, lure_credential, lure_file, high_persona | S | Abstract classes. No banner, filesystem, pacing or data leak is simulated |
| Engagement probability | ρ = efficacy (1.0) × the highest D1.0 payoff of the response over the command's techniques. Each special response scores 0.90, 0.45 or 0.10 per technique; ordinary scores 0.05 | S | Pre-drawn uniforms are shared across arms (paired comparisons) |
| Exposure | An engaged command exposes the deception with probability 0.2 × (1 − ρ). After exposure that attack is never engaged again | S | Better-matched responses are exposed less often. Ordinary responses can also be exposed |
| Response cost per step | ordinary 0, low and lure 0.1, high 0.5 | S | Abstract defence-resource score, not money and not compute |
| High-interaction budget | K = 2 high responses (classes 2 and 5) at once; low responses unlimited | S | v1 arbitration starts at agent t mod 4. Extra high requests execute as ordinary |
| Lure handoff | A successful lure may redirect the next recorded command to a partner honeypot that runs a high response | S | The redirected command is replayed unchanged, which is a compatibility assumption |
| Failed partner lookup (dead end) | A lure engages but no other honeypot runs a high response at that step: exposure with probability 0.4 | S | |
| Decision timing | A decision uses only commands that have already executed. The first decision comes before command 0, with an empty history | S (protocol) | v1: ENVIRONMENT_SPEC. Three-attack world: "past only … no current or future command" (`concurrent/sim.py`) |

## Single-attack world (v1 test, adapted baselines, Family 7)

| Element | Value | Source | Note |
|---|---|---|---|
| Attacks at once | 1 | S | The learned policies never exceed K: `denied_request_share` = 0.000 for all eight arms (v1 TEST Table 5; concat 0.0001, random 0.031). Turning the budget off changes nothing (Table 6b) |
| Training reward | +1 per engaged command, +1 if it adds a new technique, −5 on exposure, +1 per completed lure chain, minus response costs | S | **No direct P1 reward** |
| Training budget | 1,998,848 environment steps (488 PPO updates) per cell | S (protocol) | Hyperparameters are the D1.0 values (`eemarl/marl/trainer.py`), not tuned in this study |
| Evaluation | greedy (argmax) actions; 20 repeats per run per seed; 10 seeds | S (protocol) | Repeats are averaged per attack run |

## Three-attack world (multifront, tuning-study confirmation)

| Element | Value | Source | Note |
|---|---|---|---|
| Attacks at once | 3, one native target zone each (DMZ, LAN, User) | S | Admin is a supporter, never a native target. The overlap of the three recordings is synthetic |
| Start times | Start offsets of 0 to 20 ticks. A start triple is kept only if it reaches at least 90% of the best possible number of ticks with three (and two) different zones active. Only recorded zone visits are used to choose | S | Staggered random starts are a sensitivity setting only |
| K, dead-end exposure, partner capacity | 2, 0.4, 1 | S | K and the dead-end risk are v1's own values, chosen before the pilot |
| Training reward | v1's terms, plus **−5 for each eligible attack that reaches its goal**. The cost factor rises from 0 to 1 over the first half of training. Costs are charged once per tick | S | **This world rewards P1 directly in training**; evaluation never uses the penalty. The P1 results of the two worlds come from different reward designs |
| Folds | 5 (MF1–MF5). Inside each target zone, run i (sorted by name) is in part i mod 5; fold k evaluates part k, selects on part k+1, trains on the other three | D (fixed rule) | The tuning-study confirmation decides on MF1, MF3, MF4 (MF2 and MF5 were scored during tuning). Runs "4" and "5" train only the encoder; a descriptive unseen check (57752dd13) later inserts them as attacks the policy never saw |
| Training budget | 696,320 joint ticks (170 PPO updates × 64 bundles × 64 ticks) | S (protocol) | Counterfactual arms replay 1.5–1.7 extra simulator ticks per real tick |
| Sensitivity settings | one_high_slot, no_dead_end_risk, staggered_starts | S | Descriptive only; frozen before running |

## What this means for the claims

- Engagement, exposure and cost are model outputs, not attacker behaviour observed against a deployed honeypot. The results show how the policies behave under these declared rules.
- The attacker is replayed, not adaptive. Any real attacker reaction to a response, such as leaving or probing the decoy, is outside the model.
- History comes from recorded technique labels. All prediction and RL results are a conditional evaluation that assumes perfect technique annotation. They are not a proven upper bound for every real system, and a deployment with an imperfect labeller may do worse.
- The two worlds differ in concurrency, start alignment and reward, including the direct goal-loss penalty. Do not compare their numbers as a controlled experiment.
- The CasinoLimit mission environment adds further synthetic elements: target, full emulation, hardening time and pool service (see its README). Keep it in its own section as an exploratory extension.
