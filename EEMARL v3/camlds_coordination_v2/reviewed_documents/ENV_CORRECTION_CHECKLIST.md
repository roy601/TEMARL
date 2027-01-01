# CAM-LDS 29-node environment: critical review and correction checklist

## Scope and verdict

Reviewed snapshot: **`7de818e22`**, the all-scenario diagnostic, not the earlier Multifront confirmation or CasinoLimit experiments. This document reviews the environment, all 168 cells, the five rule controls, initial/final/selected outcomes, learning curves and evaluation sensitivities. It does not change the simulator or rerun training.

**Verdict: the saved experiment is reproducible, but it has not demonstrated successful learned coordination.** The selected policies never execute high_environment or high_persona, obtain no ACKs and complete no handoffs. MAPPO+CF usually beats independent IPPO in E1, but both miss the intended role-network mechanism. A simpler fixed lure_file rule also has substantially higher overall P1 and depth. The next step is a targeted feasibility/learning audit, not another full encoder sweep.

“Correct” has three separate requirements:

1. **Implementation correctness:** state transitions, information boundaries, metrics and saved results obey the declared specification.
2. **Model validity:** the specification represents a defensible deployment problem; its timing, prices, response capabilities and attacker behavior have justified assumptions.
3. **Learning validity:** the intended mechanism is reachable, observable, useful and learnable under the chosen reward and budget.

A replay PASS addresses the first requirement. It does not establish the other two. An environment may legitimately require collaboration for some tasks without guaranteeing that MAPPO beats IPPO, or that every metric improves simultaneously. Independent learners can also learn coordinated behavior through environmental feedback.

Companion: [Current design and paper mapping](CURRENT_ENV_DESIGN_AND_PAPER_MAPPING.md).

## Evidence and status rules

- `[x]` means demonstrated by inspected source/saved evidence, with its stated scope. It does not mean real-world validation.
- `[ ]` means a required next check or proposed experiment, not completed work.
- **Confirmed** means directly observed in code or records. **Hypothesis** means a causal explanation still requiring an intervention. **Model choice** means a declared assumption whose appropriateness must be tested.
- Original evidence: [MANIFEST](../results/MANIFEST.json), [VERIFY](../results/VERIFY.json), [summary data](../results/summary.json), [all result rows](../results/SUMMARY.md), [per-cell diagnosis](../results/DIAGNOSIS.md).
- PC1 records report 22 selftests, four smoke tests, 168 verified cells and full replay. Full replay reproduces saved evaluation trajectories and initial/final/selected validation scores; it is not an independent retraining of all optimizer updates.

## 1. What this run actually establishes

| Finding | Evidence | Consequence |
|---|---|---|
| Seven scenarios and all 34 recorded runs are focal evaluation attacks | Manifest and explicit focal-pair construction | Coverage achieved; coverage does not make reused data a fresh confirmatory test |
| S4 has no eligible protection target under the inherited mapping | P1 is NA in results | Overall P1 covers six scenarios; do not report seven-scenario protection coverage |
| Selected policies have no high responses, ACKs, handoffs or collector operation | Selected report traces and mechanism counters | The reported learner comparison measures production-response policies, not a learned handoff chain |
| All selected requests remain unacknowledged | MAPPO+CF: 31,989 request-ticks; IPPO: 29,607 | These are repeated request-ticks, not unique failed sessions |
| No-handoffs, slower-network and reduced failed-decoy exposure sensitivities are exactly zero for selected policies | Saved paired deltas | Those mechanisms were inactive; this is not evidence they are harmless when used |
| MAPPO+CF spends more than IPPO in three input variants | Overall cost/bundle | Higher E1 alone is not matched-cost superiority |
| Fixed lure_file outperforms all eight selected learner aggregates in P1 and depth | Same-report rule results | The learner-versus-rule gap is more urgent than the learner-versus-learner gap |
| Selected overall P1 is lower than its corresponding random initialization for all eight arms | Initial/selected report rows | A relative win over IPPO does not establish improvement over the starting policy |
| Selection E1 improves during training, while focal-scenario performance often does not | Curves versus report rows | Distinguish learning on other scenarios from transfer to the focal scenario |

These are descriptive results. No confidence interval or significance claim is added here.

### Learning behavior that needs explanation

Pooling executed actions over the first eight and last eight updates of all 84 cells per learner:

| Learner | High-response share, first 8 | High-response share, last 8 | Mean team reward/tick, first 8 → last 8 |
|---|---:|---:|---:|
| MAPPO+CF | about 14.0% | below 0.02% | −0.695 → −0.003 |
| Independent IPPO | about 21.4% | about 0.32% | −0.807 → −0.027 |

High responses were available and sampled during stochastic training. Their absence in greedy selected evaluation is therefore not evidence of an action being deleted from the action space. Immediate price, preparation delay, rare joint success, service mismatch, state aliasing, exploration and CF bootstrapping are candidate explanations; this run does not isolate them.

Average selection-set E1 rises from 3.594 to 5.099 for MAPPO+CF and to 4.814 for IPPO. These are validation bundles, not the focal scenario results. Do not combine the two populations into a single “training improved/worsened” claim.

## 2. Preserve the experiment before changing it — P0

- [x] Identify the exact result/source commit and study identity; preserve initial, final and selected policy weights and frozen encoders.
- [x] Keep this run labelled **exploratory scenario-holdout diagnosis**.
- [ ] Create a new version/output directory for any change to physics, observations, reward, training or selection. Record parent hashes and a machine-readable change log.
- [ ] Keep report-generation changes separate from scientific changes. Never rewrite historical summaries as if a new model generated them.
- [ ] Back up PC1 artifacts independently of Git; verify that weights are actually retrievable from a clean checkout.
- [ ] Make checkpoint writes recoverable as a unit: immutable versioned payload plus verified manifest/pointer, retaining the previous valid generation. Test interruption between every write/rename. Current resume payload and hash-sidecar writes are separate operations.
- [ ] Preserve rejection of incompatible stacks and corrupted checkpoints. Do not “fix” them by recalculating a hash or disabling identity checks.

**Exit evidence:** a new version manifest, recoverable backup and crash-recovery test report; historical results remain unchanged.

## 3. Define the scientific task and each metric — P0

- [x] Document E1 as engaged commands per focal stream.
- [x] Document depth as **the number of distinct technique labels engaged per stream**, not network hops, duration or commands. One command may add several labels.
- [x] Document P1 as the fraction of eligible streams that never reached the defined goal before replay termination.
- [x] Keep cost/bundle and joint protection distinct from focal-stream outcomes. The companion consumes resources and affects the shared bill.
- [ ] Report eligible counts, unique runs and number of draws next to every scenario's P1.
- [ ] Choose explicitly between technique breadth and actual network penetration/decoy depth. If both matter, retain the old metric and add a separately named path/service metric; do not relabel old depth.
- [ ] Resolve S4 goal eligibility with dataset evidence. If unavailable, retain NA. An invented target must be a separate synthetic-mission experiment.
- [ ] Test “protected” semantics for trace exhaustion, exposure, early goal termination, failed delivery and commands consumed during transport. Finishing a recorded trace is not necessarily real containment.
- [ ] Measure protected interaction time or productive decoy dwell separately if that is the intended deployment benefit.
- [ ] Write the operational objective before the next comparison: for example protection under a price/resource limit with engagement and technique-breadth floors. Fix units and acceptable trade-offs using development data.
- [ ] Do not require more collection or more handoffs merely to inflate a metric. They are mechanisms, not automatically beneficial outcomes.

**Exit evidence:** metric specification with hand-calculated tiny episodes and eligibility/termination truth tables.

## 4. Validate the workload and split — P0

- [x] Train/validation/focal runs are disjoint within each split; focal scenarios are excluded from encoder and policy fitting.
- [x] Both replay streams start at tick zero; every focal run is paired with all three validation companions and two draws per seed.
- [ ] Report actual overlap duration, same-zone overlap, goal-command overlap, concurrent service demand and K-denials. “Two starts at zero” is insufficient evidence of difficult coordination.
- [ ] Report training-run frequencies and scenario balance. Current sampling is uniform over runs; S1 has 18 runs, while S4/S5/S7 have one each. Overall reporting instead gives each scenario equal weight.
- [ ] Audit validation selection: three other-scenario runs are chosen deterministically, not stratified over all training scenarios. Measure sensitivity to companion/validation composition on development data.
- [ ] Add an explicitly labelled in-distribution diagnostic alongside scenario-holdout evaluation. Compare mechanism use on training-like and held-out attacks without mixing their scores; this separates inability to learn the chain from inability to transfer it.
- [ ] Keep singleton-scenario conclusions separate. Three seeds do not turn one attack into three independent attacks.
- [ ] Quantify historical overlap across experiments and declare which data have already informed environment design.
- [ ] If a future final claim needs new-attack generalization, freeze the design and use genuinely untouched attack data or a prospective collection. New random draws alone do not provide this.

**Exit evidence:** workload coverage/concurrency table and a split diagram with run IDs, not just scenario names.

## 5. Make topology physically meaningful — P0

- [x] The graph contains 29 declared synthetic nodes, including six gateways, sixteen production hosts and seven deception-role nodes.
- [x] Handoff routes use directed physical edges, capacity and latency; disconnected handoffs can fail.
- [ ] State prominently that native CAM-LDS production movement is replayed, not constrained by this graph. Physical-route annotation is not a packet/network simulation.
- [ ] Validate why each role edge exists. The role graph restricts candidate receivers separately from the physical graph.
- [ ] Replace or justify hash-based receiver/host assignment. Test whether changing only an opaque run ID changes routing and outcomes while labels and zones remain identical.
- [ ] Define the semantics of an in-flight attacker. Currently commands continue while transport progresses. Specify whether it should wait, continue at the source, or execute elsewhere; test goal loss and source-exposure cancellation during flight.
- [ ] Test link capacity, opposite directions, competing transfers, queue starvation, disconnection, route completion and ACK expiry independently of PPO.
- [ ] Test topology effects with a policy that actually attempts transfers. Zero effect under a no-handoff learner cannot validate this subsystem.
- [ ] Verify that the attacker does not keep an invalid pending transfer after a source-stage change, trap expiry or exposure; document the intended fallback and the next command's execution location.
- [ ] Add realistic heterogeneous deadlines/resource demands only when justified by a deployment case; record their synthetic status and sweep them separately.

**Exit evidence:** deterministic route/timing fixtures and same-draw interventions showing which outcomes a specific link or delay changes.

## 6. Separate service capability from the coordination handshake — P0

- [x] Lure success requires engagement; a lure proposal alone does not teleport an attacker.
- [x] Admission requires a ready receiver, matching service, valid ACK and available capacity.
- [x] Established collection persists across later response changes; hosting retains a high-slot reservation and price floor.
- [ ] Explain why trap admission requires action 2 and collector admission action 5. A functional role and an emulated response class are different concepts; coupling them may exclude otherwise valid services.
- [ ] Measure the complete funnel: request → preparation → ACK → successful lure → route → admission → useful collection → goal protection. Record denominators and first failure, not just totals.
- [ ] Decompose failures by wrong service, not ready, expired lease, K denial, busy receiver, route delay, source exposure and horizon exhaustion.
- [ ] Audit lease cancellation after source exposure/termination, receiver occupancy changes and failed transfers. Check for unused reservations still consuming cost or blocking other work.
- [ ] Verify multi-tick service locks consume K once per host and cannot overbook a receiver or reserve incompatible roles.
- [ ] Compare current admission with a declared configurable-service alternative at the **same hosting cost and K**, using past information. Do not restore a best-response-per-current-command oracle.
- [ ] Compare fixed collector response, receiver-history response and sender-past-context response with identical capability. Separate information value from extra service capability.
- [ ] Separate message information from protocol permission: a mute condition that prevents ACK generation changes the available handshake, not just the information used by an otherwise identical policy. Add valid matched message-content or timing interventions when measuring information value.
- [ ] If a multi-role chain remains useful, show why a simpler direct redirect or single-zone trap cannot deliver the same operational outcome at equal cost.

**Exit evidence:** controlled service/admission audit with completed-trajectory outcomes and cost reconciliation.

## 7. Audit cost, exposure and reward together — P0

- [x] Response prices are ordinary 0; low_network/lure_credential/lure_file 0.1; high_environment/high_persona 0.5 per agent-tick.
- [x] K=2 and price are different constraints; K limits high hosts, while all executed responses contribute to cost.
- [x] Goal loss already receives −5. This run did not omit a protection penalty.
- [x] Current depth reward is +1 for an engaged command introducing any new technique, **not the earlier +0.20 study setting**.
- [ ] Produce a full reward ledger: engagement, new-technique bonus, exposure penalty, handoff bonus, goal-loss penalty and price, separated by role and stage.
- [ ] Measure whether idle-zone service cost dominates the return and how long useful preparation must be funded before any benefit.
- [ ] Compare two trajectories differing in a justified service decision, holding states/draws initially fixed and rolling out the entire continuation. Report return and E1/P1/depth/cost together.
- [ ] Reconcile exposure accounting on dead ends, successful responses and failed decoy responses; ensure one event is not charged twice unintentionally.
- [ ] Audit the production-versus-decoy asymmetry: failed virtual responses can expose the defender; failed production responses do not. Test whether this makes diversion harmful under plausible rates.
- [ ] Sweep beta, failed-response scale, preparation time, trap lifetime and route delay independently, including interaction settings. Do not use a zero-effect inactive-path replay as the whole sensitivity study.
- [ ] Calibrate prices and exposure from external evidence if available; otherwise report plausible ranges and sensitivity, not real-world monetary/risk estimates.
- [ ] If a budgeted objective is used, specify total cost versus cost/engaged, evaluation horizon and breach-related early stopping. Lower spending can mean an early failure, not efficiency.
- [ ] Keep evaluation prices fixed if testing a lower training cost coefficient; apply the same objective change to both learners.

**Exit evidence:** reconciled reward/cost ledgers and a development trade-off curve. A higher training reward alone is not success.

## 8. Check observability and prediction — P0/P1

- [x] Both actors receive the same local information structure; only MAPPO's critic receives privileged global state.
- [x] IPPO uses four separate actors, critics, optimizers, normalization states and minibatch RNGs; no CF or centralized value input.
- [x] Endpoint requests/ACKs are shared-environment observations available to both methods. This is not a no-communication IPPO baseline.
- [ ] Produce a field-level observation provenance table for actor, critic, reward-only and retrospective-only fields.
- [ ] Test leakage by perturbing hidden targets, other-zone history, current/future labels and draws while fixing legitimate local observations.
- [ ] Measure state aliasing: distinct sessions, services, source identities, request ages and queues may collapse to the same aggregated local vector. Add only locally observable information, equally to both actors, if necessary.
- [ ] Check frozen-reliability inputs and NoHistory equivalence separately from encoder capacity. NoHistory changes the representation path, not simply the number of useful labels available.
- [ ] Test separate arrival/preparation/reservation flags and service timers; make sure the actor can identify when maintaining a service is useful.
- [ ] Evaluate encoders on a fixed common set of past-only histories, not only policy-dependent visited trajectories. Report per-scenario precision/recall/F1, unseen labels and empty histories.
- [ ] Inspect gate/reliability weights and frozen-encoder activation magnitudes on each held-out scenario; weak history use may be legitimate uncertainty fallback or a representation problem.
- [ ] Compare history versus NoHistory on matched states; NoHistory still has last observed technique labels and operational feedback.
- [ ] Test noisy/missing/delayed technique labels. Default monitoring gives perfectly labelled observed commands, including failed engagements.

**Exit evidence:** information-boundary tests plus common-history prediction/calibration tables and targeted aliasing cases.

## 9. Diagnose credit assignment and learning — P1, after P0 feasibility

- [x] Training receives stochastic exploration; final/selected evaluation is greedy.
- [x] MAPPO's CF actor advantage replaces GAE with a one-step reward-plus-bootstrap difference; its critic still learns team-return targets.
- [ ] Log CF components by response and role: actual reward, alternative reward, actual next value, alternative next value and resulting credit.
- [ ] Check whether preparations that benefit a partner several ticks later receive misleading immediate negative CF. The value term can represent delayed benefit; one-step branching does not prove it cannot.
- [ ] Audit “ordinary” counterfactuals when a service reservation overwrites the proposal. A changed proposal may produce the same executed action, giving zero intervention effect.
- [ ] Measure bootstrap error on rare preparation/ACK/collection states, not only average explained variance.
- [ ] Compare sampled-policy and greedy-policy mechanism use on matched evaluation bundles. Persistently rare stochastic success may disappear under argmax execution.
- [ ] Test a small successful-protocol BC initialization only after the protocol passes a useful trade-off check. Record clone agreement and pre-PPO metrics, then measure whether PPO preserves or destroys them.
- [ ] Compare from-scratch and warm-start settings with matched demonstrations and training budgets for both learners. Do not give only MAPPO a useful teacher.
- [ ] Consider curriculum or multi-step credit only as separate, named experiments. Record additional simulator work and never alter old-run provenance.
- [ ] Add plain MAPPO or a sharing-controlled ablation if making a claim about the central critic. IPPO+CF is optional for a complete-system comparison but necessary for some CF-versus-critic attribution questions; call it an augmented baseline.
- [ ] Increase training duration only after trajectories show the useful mechanism is reachable and reward-aligned; this run does not establish an adequate or inadequate convergence budget.

**Exit evidence:** a small matched pilot that improves useful mechanism completion and outcome trade-offs, rather than only entropy, reward or messages.

## 10. Make selection and reporting reflect the goal — P1

- [x] Update zero is a separate control; selected checkpoints are trained checkpoints chosen on validation E1, with P1/earliest-update tie breaks.
- [x] Initial/final/selected metrics and weights are retained.
- [ ] Evaluate stability of selection with more development validation episodes/run diversity. There are only six two-stream selection bundles per cell.
- [ ] Specify a future cost/protection/engagement selection objective before rerunning. Do not retroactively replace this study's selected rows with report-set winners.
- [ ] Preserve unfavorable comparisons with initialization, fixed rules and NoHistory. A system can beat IPPO while failing the operational task.
- [ ] Report individual scenarios and seeds; aggregate only with explicit weighting. S4 must remain excluded from a defined-value P1 mean.
- [ ] Report raw cost and cost/engaged together; the latter is a ratio and its macro-average is not the global ratio of totals.
- [ ] Separate sensitivity replay from retraining ablation and whole-system comparison from causal component attribution.
- [ ] For uncertainty, use the true sampling hierarchy (attacks/scenarios/seeds/draws). Do not count correlated repeated draws as independent attacks.

**Exit evidence:** frozen selection rule, full baseline table and reproducible aggregation script.

## 11. Minimal ordered next experiment

1. **No training:** audit all existing protocol/rule traces for the request-to-collection funnel, time, price and goal failure. Separate focal and companion outcomes.
2. **Tiny deterministic fixtures:** demonstrate one successful, one unnecessary and one harmful handoff; demonstrate K conflict, service mismatch and exposure. Show correct rewards and metrics by hand.
3. **Same-draw rule interventions:** service-aware admission, valid receiver readiness and realistic transport semantics, changing one mechanism at a time. Include fixed lure_file, local greedy, no-handoffs and cost-matched controls.
4. **Decision gate:** proceed only if a deployable coordinated policy offers an operationally useful trade-off against the strongest local controls. If not, change the task assumptions with an explicit justification or report that the chain is not useful in this workload. Do not force protocol use by secretly disabling valid local responses.
5. **Small matched learning pilot:** after feasibility, diagnose CF/value/reward and optional BC on a few predeclared development cells. Preserve the independent IPPO baseline and identical actor inputs.
6. **Expand to all eight combinations only after that pilot is informative.** Freeze the revised world, rerun correctness and full replay, then consider a separately designed thesis evaluation.

## 12. Acceptance checklist before the next expensive sweep

- [ ] Topology, service compatibility, target eligibility, timing and exposure have explicit specifications and independent fixtures.
- [ ] At least one useful coordinated behavior is executable from permitted observations and robust to declared sensitivity ranges.
- [ ] Its benefit survives equal cost/capacity comparison with strong local controls; activation alone is insufficient.
- [ ] Reward decomposition explains why a useful preparation/transfer is worth learning.
- [ ] Both learners can observe the local state needed to implement it; no hidden teacher or privileged actor data.
- [ ] CF effects are separated from action overwrites and checked on delayed-benefit states.
- [ ] Prediction quality is measured on common histories; noisy-label limitations are declared.
- [ ] Selection, denominators, weighting and statistical units are frozen.
- [ ] Resume is crash-safe, all artifacts are backed up, and exact verification remains enabled.
- [ ] All remaining assumptions are listed; none is described as established by AARF or CAGE unless the source actually supports it.

**Current decision:** retain this run as an informative negative result for learned coordination and a descriptive MAPPO+CF-versus-independent-IPPO comparison. First fix or justify the workload/service/reward bottlenecks. Do not yet call this a validated coordination benchmark or a final proof of MAPPO superiority.

## Numerical evidence appendix

The following tables are regenerated from the saved `summary.json`. P1 is shown as a percentage; cost is per two-stream bundle unless stated otherwise. All comparisons are descriptive.

### A. Overall initial, final and selected checkpoints

| Input | Learner | Checkpoint | E1 | P1 | Technique depth | Cost/bundle |
|---|---|---|---:|---:|---:|---:|
| Transformer | MAPPO+CF | initial | 2.371 | 14.35% | 3.159 | 11.260 |
| Transformer | MAPPO+CF | final | 2.268 | 7.86% | 2.951 | 4.711 |
| Transformer | MAPPO+CF | selected | 2.388 | 8.43% | 3.018 | 6.028 |
| Transformer | Independent IPPO | initial | 2.371 | 14.35% | 3.159 | 11.260 |
| Transformer | Independent IPPO | final | 1.869 | 4.27% | 2.636 | 2.985 |
| Transformer | Independent IPPO | selected | 2.063 | 7.10% | 3.015 | 3.353 |
| GRU | MAPPO+CF | initial | 2.397 | 13.43% | 3.257 | 11.282 |
| GRU | MAPPO+CF | final | 2.088 | 6.07% | 2.833 | 3.934 |
| GRU | MAPPO+CF | selected | 2.354 | 9.36% | 3.058 | 5.223 |
| GRU | Independent IPPO | initial | 2.397 | 13.43% | 3.257 | 11.282 |
| GRU | Independent IPPO | final | 1.951 | 7.82% | 2.679 | 2.909 |
| GRU | Independent IPPO | selected | 1.983 | 8.28% | 2.661 | 3.528 |
| LSTM | MAPPO+CF | initial | 2.322 | 12.50% | 3.124 | 11.153 |
| LSTM | MAPPO+CF | final | 2.344 | 11.93% | 3.151 | 2.807 |
| LSTM | MAPPO+CF | selected | 2.204 | 10.80% | 3.030 | 3.165 |
| LSTM | Independent IPPO | initial | 2.322 | 12.50% | 3.124 | 11.153 |
| LSTM | Independent IPPO | final | 2.060 | 11.99% | 2.724 | 2.815 |
| LSTM | Independent IPPO | selected | 2.011 | 10.29% | 2.647 | 3.193 |
| NoHistory | MAPPO+CF | initial | 2.332 | 14.35% | 3.134 | 10.657 |
| NoHistory | MAPPO+CF | final | 1.968 | 12.54% | 2.523 | 3.993 |
| NoHistory | MAPPO+CF | selected | 2.335 | 9.41% | 2.908 | 5.727 |
| NoHistory | Independent IPPO | initial | 2.332 | 14.35% | 3.134 | 10.657 |
| NoHistory | Independent IPPO | final | 2.011 | 9.67% | 2.672 | 3.175 |
| NoHistory | Independent IPPO | selected | 2.131 | 9.77% | 2.823 | 3.488 |

All eight selected arms have lower overall P1 than their initial policy; their cost is also lower. This is a trade-off and transfer/selection warning, not proof of one specific causal failure. LSTM MAPPO+CF final has E1 2.344 and P1 11.93%, above its selected report values 2.204 and 10.80%. The final checkpoint was not selected on report data; do not retrospectively replace the selected result.

### B. Every scenario, selected checkpoints

#### S1

| Input | Learner | E1 | P1 | Technique depth | Cost/bundle |
|---|---|---:|---:|---:|---:|
| Transformer | MAPPO+CF | 2.346 | 5.56% | 5.985 | 5.069 |
| Transformer | Independent IPPO | 2.272 | 3.70% | 7.037 | 4.330 |
| GRU | MAPPO+CF | 2.219 | 4.32% | 5.883 | 5.473 |
| GRU | Independent IPPO | 2.188 | 5.25% | 5.852 | 6.199 |
| LSTM | MAPPO+CF | 2.123 | 3.70% | 5.802 | 4.555 |
| LSTM | Independent IPPO | 2.099 | 3.40% | 5.775 | 3.938 |
| NoHistory | MAPPO+CF | 1.944 | 3.70% | 4.630 | 5.162 |
| NoHistory | Independent IPPO | 2.167 | 3.09% | 5.861 | 3.906 |

#### S2

| Input | Learner | E1 | P1 | Technique depth | Cost/bundle |
|---|---|---:|---:|---:|---:|
| Transformer | MAPPO+CF | 4.639 | 0.00% | 5.167 | 6.806 |
| Transformer | Independent IPPO | 5.306 | 0.00% | 6.194 | 3.864 |
| GRU | MAPPO+CF | 4.889 | 11.11% | 5.528 | 6.844 |
| GRU | Independent IPPO | 4.667 | 0.00% | 5.167 | 3.547 |
| LSTM | MAPPO+CF | 5.833 | 22.22% | 6.917 | 5.758 |
| LSTM | Independent IPPO | 4.750 | 8.33% | 4.944 | 4.125 |
| NoHistory | MAPPO+CF | 5.083 | 27.78% | 5.667 | 7.067 |
| NoHistory | Independent IPPO | 4.389 | 0.00% | 4.750 | 3.958 |

#### S3

| Input | Learner | E1 | P1 | Technique depth | Cost/bundle |
|---|---|---:|---:|---:|---:|
| Transformer | MAPPO+CF | 4.074 | 2.78% | 4.167 | 6.272 |
| Transformer | Independent IPPO | 3.028 | 0.00% | 3.352 | 4.665 |
| GRU | MAPPO+CF | 3.481 | 1.85% | 3.583 | 3.896 |
| GRU | Independent IPPO | 3.083 | 0.00% | 2.917 | 1.975 |
| LSTM | MAPPO+CF | 2.861 | 0.00% | 3.157 | 2.065 |
| LSTM | Independent IPPO | 3.454 | 0.00% | 3.231 | 3.231 |
| NoHistory | MAPPO+CF | 4.639 | 8.33% | 4.852 | 6.281 |
| NoHistory | Independent IPPO | 3.074 | 0.00% | 2.907 | 3.338 |

#### S4

| Input | Learner | E1 | P1 | Technique depth | Cost/bundle |
|---|---|---:|---:|---:|---:|
| Transformer | MAPPO+CF | 0.444 | NA | 0.444 | 5.711 |
| Transformer | Independent IPPO | 0.667 | NA | 0.667 | 2.006 |
| GRU | MAPPO+CF | 0.556 | NA | 0.556 | 4.067 |
| GRU | Independent IPPO | 0.611 | NA | 0.611 | 3.522 |
| LSTM | MAPPO+CF | 0.500 | NA | 0.500 | 2.233 |
| LSTM | Independent IPPO | 0.611 | NA | 0.611 | 2.400 |
| NoHistory | MAPPO+CF | 0.611 | NA | 0.611 | 5.461 |
| NoHistory | Independent IPPO | 0.611 | NA | 0.611 | 2.394 |

#### S5

| Input | Learner | E1 | P1 | Technique depth | Cost/bundle |
|---|---|---:|---:|---:|---:|
| Transformer | MAPPO+CF | 0.167 | 0.00% | 0.333 | 5.150 |
| Transformer | Independent IPPO | 0.167 | 0.00% | 0.333 | 2.117 |
| GRU | MAPPO+CF | 0.500 | 16.67% | 0.667 | 4.278 |
| GRU | Independent IPPO | 0.167 | 0.00% | 0.333 | 2.806 |
| LSTM | MAPPO+CF | 0.167 | 0.00% | 0.333 | 3.172 |
| LSTM | Independent IPPO | 0.167 | 0.00% | 0.333 | 3.139 |
| NoHistory | MAPPO+CF | 0.167 | 0.00% | 0.333 | 4.906 |
| NoHistory | Independent IPPO | 0.167 | 0.00% | 0.333 | 3.406 |

#### S6

| Input | Learner | E1 | P1 | Technique depth | Cost/bundle |
|---|---|---:|---:|---:|---:|
| Transformer | MAPPO+CF | 2.600 | 3.33% | 2.200 | 7.581 |
| Transformer | Independent IPPO | 0.833 | 0.00% | 0.967 | 4.320 |
| GRU | MAPPO+CF | 3.000 | 0.00% | 3.133 | 8.096 |
| GRU | Independent IPPO | 0.833 | 0.00% | 0.967 | 4.042 |
| LSTM | MAPPO+CF | 2.167 | 0.00% | 2.333 | 2.216 |
| LSTM | Independent IPPO | 0.833 | 0.00% | 0.967 | 3.119 |
| NoHistory | MAPPO+CF | 2.400 | 0.00% | 2.600 | 6.754 |
| NoHistory | Independent IPPO | 2.400 | 0.00% | 2.633 | 5.078 |

#### S7

| Input | Learner | E1 | P1 | Technique depth | Cost/bundle |
|---|---|---:|---:|---:|---:|
| Transformer | MAPPO+CF | 2.444 | 38.89% | 2.833 | 5.606 |
| Transformer | Independent IPPO | 2.167 | 38.89% | 2.556 | 2.172 |
| GRU | MAPPO+CF | 1.833 | 22.22% | 2.056 | 3.906 |
| GRU | Independent IPPO | 2.333 | 44.44% | 2.778 | 2.606 |
| LSTM | MAPPO+CF | 1.778 | 38.89% | 2.167 | 2.156 |
| LSTM | Independent IPPO | 2.167 | 50.00% | 2.667 | 2.400 |
| NoHistory | MAPPO+CF | 1.500 | 16.67% | 1.667 | 4.456 |
| NoHistory | Independent IPPO | 2.111 | 55.56% | 2.667 | 2.339 |

### C. Rule controls on the same report population

| Scope | Rule | E1 | P1 | Technique depth | Cost/bundle |
|---|---|---:|---:|---:|---:|
| S1 | fixed_1 | 2.815 | 0.00% | 10.917 | 7.914 |
| S1 | fixed_4 | 2.324 | 7.41% | 5.972 | 8.591 |
| S1 | local_greedy | 3.451 | 0.00% | 2.302 | 14.890 |
| S1 | protocol | 4.046 | 14.51% | 3.954 | 14.461 |
| S1 | no_handoffs | 2.481 | 10.49% | 4.210 | 12.064 |
| S2 | fixed_1 | 4.500 | 0.00% | 4.500 | 7.556 |
| S2 | fixed_4 | 5.583 | 50.00% | 6.750 | 9.344 |
| S2 | local_greedy | 4.500 | 0.00% | 4.889 | 13.400 |
| S2 | protocol | 1.889 | 2.78% | 2.167 | 13.461 |
| S2 | no_handoffs | 2.556 | 5.56% | 2.944 | 11.767 |
| S3 | fixed_1 | 3.111 | 0.00% | 2.778 | 7.944 |
| S3 | fixed_4 | 5.861 | 19.44% | 6.833 | 9.393 |
| S3 | local_greedy | 6.731 | 0.00% | 5.083 | 15.444 |
| S3 | protocol | 4.148 | 6.48% | 3.509 | 15.313 |
| S3 | no_handoffs | 4.491 | 0.00% | 4.370 | 13.669 |
| S4 | fixed_1 | 0.667 | NA | 0.667 | 6.844 |
| S4 | fixed_4 | 0.167 | NA | 0.167 | 8.200 |
| S4 | local_greedy | 0.667 | NA | 0.667 | 10.933 |
| S4 | protocol | 2.778 | NA | 1.722 | 10.972 |
| S4 | no_handoffs | 1.111 | NA | 0.944 | 8.350 |
| S5 | fixed_1 | 0.167 | 0.00% | 0.333 | 6.844 |
| S5 | fixed_4 | 0.167 | 0.00% | 0.333 | 8.200 |
| S5 | local_greedy | 0.500 | 16.67% | 0.667 | 10.667 |
| S5 | protocol | 0.167 | 0.00% | 0.333 | 8.944 |
| S5 | no_handoffs | 0.167 | 0.00% | 0.333 | 7.994 |
| S6 | fixed_1 | 3.333 | 0.00% | 3.400 | 10.129 |
| S6 | fixed_4 | 3.367 | 3.33% | 3.000 | 10.996 |
| S6 | local_greedy | 6.733 | 3.33% | 3.167 | 19.951 |
| S6 | protocol | 5.544 | 11.11% | 3.056 | 17.321 |
| S6 | no_handoffs | 2.800 | 6.67% | 2.400 | 16.363 |
| S7 | fixed_1 | 2.667 | 0.00% | 2.667 | 7.111 |
| S7 | fixed_4 | 2.167 | 83.33% | 3.000 | 8.333 |
| S7 | local_greedy | 2.278 | 0.00% | 2.278 | 11.689 |
| S7 | protocol | 1.222 | 38.89% | 1.889 | 9.311 |
| S7 | no_handoffs | 1.500 | 44.44% | 2.056 | 8.211 |
| Overall macro | fixed_1 | 2.466 | 0.00% | 3.609 | 7.763 |
| Overall macro | fixed_4 | 2.805 | 27.25% | 3.722 | 9.008 |
| Overall macro | local_greedy | 3.551 | 3.33% | 2.722 | 13.854 |
| Overall macro | protocol | 2.828 | 12.29% | 2.376 | 12.826 |
| Overall macro | no_handoffs | 2.158 | 11.19% | 2.465 | 11.203 |

The protocol versus no-handoffs control gains about 0.670 E1 and 1.10 P1 percentage points, but loses 0.090 technique depth and costs 1.624 more per bundle. Protocol versus fixed lure_file gains only 0.023 E1, loses 14.96 P1 percentage points and 1.347 technique depth, and costs 3.818 more. These controls do not demonstrate an all-metric coordination advantage.

### D. Evaluation sensitivities, averaged over all four input variants

Changes below are intervention minus primary, on the same selected weights; P1 changes are percentage points.

| Intervention | Learner | Delta E1 | Delta P1 (pp) | Delta depth | Delta cost/bundle |
|---|---|---:|---:|---:|---:|
| no_handoffs | MAPPO+CF | +0.00000 | +0.000 | +0.00000 | +0.00000 |
| no_handoffs | Independent IPPO | +0.00000 | +0.000 | +0.00000 | +0.00000 |
| no_packets | MAPPO+CF | -0.00496 | -0.077 | -0.00595 | +0.04841 |
| no_packets | Independent IPPO | +0.00000 | +0.000 | +0.00000 | +0.00306 |
| failed_exposure_half | MAPPO+CF | +0.00000 | +0.000 | +0.00000 | +0.00000 |
| failed_exposure_half | Independent IPPO | +0.00000 | +0.000 | +0.00000 | +0.00000 |
| slow_network | MAPPO+CF | +0.00000 | +0.000 | +0.00000 | +0.00000 |
| slow_network | Independent IPPO | +0.00000 | +0.000 | +0.00000 | +0.00000 |

### E. Mechanism counts independently extracted from stored primary traces

Each row pools 84 cells and 2,448 report episodes. Counts reuse attacks and companion streams.

| Checkpoint | Learner | High executed agent-ticks | ACKs | Handoffs | Collector commands | K denials |
|---|---|---:|---:|---:|---:|---:|
| initial | MAPPO+CF | 34939 | 0 | 0 | 0 | 17592 |
| initial | Independent IPPO | 34939 | 0 | 0 | 0 | 17592 |
| final | MAPPO+CF | 0 | 0 | 0 | 0 | 0 |
| final | Independent IPPO | 0 | 0 | 0 | 0 | 0 |
| selected | MAPPO+CF | 0 | 0 | 0 | 0 | 0 |
| selected | Independent IPPO | 0 | 0 | 0 | 0 | 0 |

### F. Selected-policy spending and prediction diagnostics

| Learner | Production cost/bundle | Standby cost/bundle | Trap/reservation/collection cost |
|---|---:|---:|---:|
| MAPPO+CF | 1.996 | 3.040 | 0.000 |
| Independent IPPO | 1.813 | 1.577 | 0.000 |

These are scenario/seed/input macro averages. MAPPO+CF costs more mainly in standby responses in this aggregate, not in a working coordination chain. Standby explains about 1.463 of the 1.645 total extra cost/bundle versus IPPO.

| Encoder | MAPPO+CF visited-history micro-F1 | IPPO visited-history micro-F1 |
|---|---:|---:|
| Transformer | 0.358 | 0.359 |
| GRU | 0.531 | 0.533 |
| LSTM | 0.527 | 0.514 |

These F1 values macro-average cell-level diagnostics at the registry threshold on nonempty visited histories, including companions. They are not fixed-dataset encoder benchmark scores, and different policies visit different histories. They cannot establish that one encoder causes a policy advantage.

### G. Audit performed for these documents

- Local checkout is at `7de818e22`.
- Recomputed SHA-256 for all 2,570 files listed in `VERIFY.json`: zero mismatches (555,522,677 bytes checked).
- Recomputed E1/P1/depth/cost from 14,688 stored initial/final/selected primary episodes: agreement with cell summaries.
- Recomputed all 192 grouped rows from per-cell summaries: agreement within 1e-12 arithmetic tolerance. This is an analysis arithmetic check, not a relaxation of exact replay.
- Inspected all 168 learning curves/update logs and all saved sensitivity delta groups, along with five-rule/seven-scenario tables.
- Read active environment, observation, training, CF, selection, metric and verification code and both source papers.
- PC1 CUDA full replay PASS is the saved verifier evidence. No new CUDA replay or training was launched locally for this documentation task.
