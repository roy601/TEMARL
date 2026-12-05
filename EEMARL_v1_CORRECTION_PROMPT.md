# EEMARL v.2 — correction prompt for adaptive honeypot responses

Use this with the original EEMARL request. Where they conflict, this prompt controls. The study now asks whether command history helps multiple agents choose **how fixed honeypots respond**, not where honeypots are placed. Do not retain placement requirements merely because they appeared in the older prompt.

## Scope and provenance

Update the existing `EEMARL v.1` folder in place (user override); use a new internal response version and separate results namespace. Treat historical v.1 outputs, the verified CAM-LDS data and folds, earlier encoder checkpoints, D1 results, and other study folders as read-only sources. Do not overwrite or relabel v.1 results. The primary study is **CAM-LDS only**. CasinoLimit requires a separate environment and protocol; do not silently imply v.2 covers it.

Before implementation, inspect the actual executed imports and call sites. Record each borrowed component's source path, Git commit, SHA-256, purpose, and modifications in `SOURCE_MANIFEST.json`. Create `REQUIREMENTS_TRACEABILITY.md` mapping each requirement to code, test, and output. Create `DESIGN_DELTA.md` stating which v.1 components are retained, replaced, or invalidated. Record that the response-focused change follows the proposal and predates **v.2** results; do not claim it predates already viewed D1 or v.1 evidence.

## 1. Fixed honeypots and action semantics

One honeypot interface is permanently available in each of the four defended zones. Agents choose a **deception response for their own zone at each step**. They cannot deploy, remove, relocate, or switch the location of a honeypot. An action `none` means “no special response now”; it does not remove a honeypot.

Write an action table before coding. For each response state its visible effect, eligible command/contact, duration, resource cost, engagement rule, exposure rule, and lure interaction. If claiming banner changes, filesystem changes, delayed responses, or fake data leaks, implement distinct simulated effects for them. Do not simply rename the five old decoy types. State whether a response lasts one step or persists until replaced. Ensure the actual executed code follows that rule.

Replace the old decoy on/off array, active-decoy count, placement payoff, and partner-availability assumptions. Keep the recorded command and its recorded zone separate from any simulated lure-redirection zone. The data do not contain attacker reactions to changed responses; engagement, exposure, redirection, and protection are simulator outcomes.

If retaining `K = 2`, redefine it as **at most two simultaneous high-interaction responses**, not two deployed honeypots. Declare and implement a deterministic/fair arbitration rule for more than two requests. Apply it to all arms and baselines in training and evaluation. Alternatively remove K with an explicit reason. Never call a soft efficacy penalty a hard limit. Report proposed actions, executed actions, budget use, and violations.

Specify which response initiates a lure, which partner response can receive it, what the receiving agent can change, when the chain ends, and what an unanswered lure does. Separate ordinary engagement, completed chains, dead ends, exposure, and response costs in traces and rewards.

## 2. Environment validity and limits

In `ENVIRONMENT_SPEC.md`, separate: (a) recorded commands, labels, order, and zones; (b) deterministic mappings; (c) assumed payoff, exposure, lure, budget, objective, and termination rules. Do not invent attacks or present simulated responses as observed attacker behaviour. Describe E1 and P1 as **simulation results**.

Before RL training, run a validation-only gate with: no special response; random legal responses; training-fitted fixed responses; a reactive rule; a history-aware rule; and a nondeployable future-informed reference. Do not call the last one an optimal upper bound unless proved. Check that responses affect E1/P1, that P1 has eligible runs, that useful headroom exists, and that budget/lure coordination events actually occur. Report zone movement and scenario imbalance. Do not tune the environment until TEMARL wins.

Gate validation slots repeat attack runs across folds. Record unique run IDs and per-scenario counts. Use run-clustered uncertainty if defensible; otherwise label the intervals descriptive. Do not treat 32 folds as 32 independent validation attacks. If the gate fails, report it rather than inspecting test data and retuning.

## 3. Eight arms and information parity

Run Transformer `allpos`, LSTM, GRU, and NoHistory, **each with MAPPO and IPPO**. No aliases. Save actual encoder/learner/fusion classes, parameter counts, hashes, fold, seed, data and environment fingerprints, and achieved budget. Within a fold/encoder/seed pair, MAPPO and IPPO must use the same selected encoder checkpoint and identical response interface, actor observation boundary, and evaluation episodes.

If one actor and one local critic are reused across agents, call it **parameter-sharing IPPO**. If one actor and a global-information critic are reused, call it **parameter-sharing MAPPO with a centralised critic**. Both use PPO updates. Claim four independent networks only if four separate actor/critic/optimiser sets exist. Shared parameters, team rewards, and a global critic make coordination possible; their existence alone does not prove coordination was learned.

## 4. Encoder training and checkpoint selection

First locate authoritative protocol 1.2 checkpoints. Verify class, fold, seed, vocabulary, window, preprocessing, hash, and validation-best loss before adopting them. Do not attach old prediction-test scores to newly trained fallback weights.

If retraining is required, use training windows only, predeclared validation intervals, minimum-validation-loss checkpointing, patience-based stopping, and test-free selection. Freeze the selected encoder before RL. Express the training budget in **optimizer updates**, with epochs derived for explanation. Record unique windows, batch size, loss curves, best/stopping update, stopping reason, patience, seed, and checkpoint hash. If patience `{16, 32, 64}` is studied, declare the primary rule before outcomes and keep the others validation-only sensitivity checks.

## 5. Gated fusion

Trace the actual actor forward path. History arms must combine permitted current **local** observation and past-only encoder representation through a trained gate. State the implemented formula and its direction: v.1's `g` weights current state and `1-g` weights history. The MAPPO critic may use global state during training; execution actors may not.

The current `e = 0.5` is constant. Describe the gate as learned weighting, **not as a calibrated detector of reliable history**. A reliability claim requires a genuinely measured signal and validation on corrupted/shifted histories. Compare gating with an ungated/concatenation control of reasonably matched capacity, or report parameter-count confounding.

Test the runtime path, gate gradients and parameter changes, exact checkpoint reload, both input branches, NoHistory invariance to supplied `h`, and absence of future information. Do **not** require every trained history policy to change actions or outperform NoHistory: learning to ignore useless history is possible. Report gate weights and output sensitivity honestly.

## 6. PPO, MAPPO, IPPO, and training budget

Use seeds `0–9`, matched folds, common evaluation random numbers, and 20 evaluation repeats. Target 2,000,000 environment steps per RL cell; report the exact achieved count if rollout batching yields a slightly smaller value. PPO has internal optimisation epochs; report these separately from encoder epochs and environment steps. Select RL checkpoints by one predeclared validation-only rule. Save learning curves, entropy, policy/value loss, explained variance, gradient norms, action distribution, and actor/critic change from initialization. A constant learned policy is a result to inspect, not automatic proof of a bug.

Numerically test PPO log-probability ratios, clipping, advantages, terminal masks, minibatches, shared reward, and value normalisation. Specifically verify that old critic values used for clipping and updated normalised returns use the intended compatible scale. Matching another codebase's pattern is not proof of correctness.

For MAPPO verify global critic inputs during training, local actor inputs at execution, agent ID handling, and the effect of other-agent information on critic outputs. For IPPO verify local critic inputs, no global-state leak, and correct sharing terminology. Test coordination benefit with matched MAPPO/IPPO cells and separate budget-off and lure-chain-off sensitivity settings. If coordination events are rare or results inconclusive, limit the MARL claim.

Resume state must include actor, critic, optimisers, normaliser, RNG, and environment progress. Resume identity must fingerprint arm, fold, seed, data/split, encoder checkpoint, response rules, hyperparameters, and budget. Compare an interrupted/resumed small run with an uninterrupted run. Write artifacts atomically. Verify all required actor, encoder, trace, and sealed-result hashes before counting a cell or building tables.

## 7. Metrics and step traces

Write `METRIC_SPEC.md` before opening v.2 test data. For every metric declare numerator, denominator, eligibility, undefined-value rule, episode aggregation, and seed/repeat aggregation. The final statistical unit is the recorded **attack run**, with scenario-level context; seeds and repeats do not create new attacks.

Prediction: Micro-F1 primary, Macro-F1 and exact-set secondary; top-k only as a separately labelled compatible metric. Simulated defender outcomes: E1 engaged commands/episode; P1 defence success on eligible CAM-LDS runs; distinct engaged techniques; response-hit rate with explicit *contact* or *episode* denominator; exposure; completed lure chains; longest uninterrupted engagement; and response resource use/cost. State which are confirmatory and which descriptive.

For time to target, store whether and when the target was observed and why the episode ended. Treat unreached targets as censored under a declared rule. A horizon-capped score can be reported under that name, not as ordinary observed target time. Define response cost relative to the fixed-honeypot budget rather than reusing the old placement-cost denominator.

Each trace must contain dataset/fold/run/seed/repeat, decision-time observations or verifiable hashes, history/checkpoint hashes, proposed/executed response actions, budget arbitration, recorded and simulated zones, engagement, exposure, lure events, reward components, goal event, and termination reason. Every table value must recompute from verified traces.

**Remove placement outcomes:** attacker-zone placement coverage, activation/deactivation, reallocation, placement-change rate, placement response time/precision, anticipatory placement share, and placement contribution. Do not preserve their old calculations under response-oriented names. A response-change measure requires a fresh definition.

## 8. Response controls, comparators, and statistics

Evaluate the same saved policy and episodes with common random draws under declared controls: normal response choice, training-fitted fixed response, random legal response under the same budget, zeroed history, and optional response/lure/budget knockouts. Name exactly what each intervention changes. A closed-loop intervention changes later observations and possibly later decisions; do not claim it holds the factual action timing fixed. Require the factual replay to reproduce sealed E1/P1 before accepting intervention results. Effects are **within the simulator**, not observed real-world causal effects.

Use published methods as headline baselines only when their decision mechanism can meaningfully choose responses under the fixed-honeypot interface. Review DRD-PPO, ASD-TGXAI, Lin 2026, and D3O-IIoT separately. Placement-only Hawkeyes/Wang-style methods are context unless a scientifically defensible response adaptation is specified. Record borrowed, changed, and assumed parts; call every port an **adapted baseline**. Put original-paper numbers in a separate unranked table. Locate existing Kuwano code before claiming it is absent; prediction comparisons belong in a separate matched-target table.

Predeclare a small E1/P1 hypothesis family, paired run-level contrasts, 95% paired intervals, Wilcoxon where appropriate, Holm correction, and positive/negative/tied run counts. Show per-scenario and scenario-balanced descriptive summaries. Overlapping folds and repeated episodes are not independent campaigns. A CI containing zero means inconclusive, not equivalent. Disclose that earlier CAM-LDS results have been viewed; do not market v.2 as a completely fresh blind study.

## 9. Opening test data and completion

Before opening v.2 test reports, verify frozen protocol/code hashes, adopted encoders, full-budget cells, comparators, controls, traces, and artifact hashes. Build and check the report in temporary storage; atomically publish the completed report and `OPENED` marker. Permit crash recovery only from **identical sealed artifacts**, with no new evaluation or model selection.

Deliver `PROTOCOL.md`, `DESIGN_DELTA.md`, `ENVIRONMENT_SPEC.md`, `METRIC_SPEC.md`, `SOURCE_MANIFEST.json`, adaptation registers, requirement traceability, tests, a clean-checkout smoke run, `BLOCKERS.md`, a full-cell manifest, and separate tables for encoder prediction, eight-arm E1/P1/depth/cost, matched response baselines, gate diagnostics, learning diagnostics, response sensitivity, and original-paper context. Every table states folds, seeds, repeats, unit, uncertainty, and preregistered/exploratory/descriptive status.

Before full training, actively test whether: fixed honeypots really stay present; response actions have distinct effects; budget arbitration is enforced; fusion executes and trains; PPO updates both networks correctly; MAPPO/IPPO have the declared critic information; no future/test data leak; repeated runs are not treated as independent; simulated outcomes are not labelled real; and corrupt/incomplete artifacts cannot enter reports. Record failed checks and unresolved limits. Do not call the work complete or publishable on the basis of a smoke run.
