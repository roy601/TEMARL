# Current CAM-LDS environment design and its relationship to AARF and CAGE 4

## 1. Exactly which environment this describes

Snapshot **`7de818e22`**, `camlds_diagnostic`: the seven-scenario, 63-encoder, 168-cell diagnostic using the ACK/reservation version of our synthetic 29-node role network. It is not the original single-attack world, the Multifront confirmation, the CasinoLimit mission, or a direct run of the CAGE simulator.

Execution chain:

```text
camlds_diagnostic/config.json + common.py
  → camlds_diagnostic/world.py
  → role_network_ack/ack_world.py
  → role_network_full/config.json + rn_topology.py + topology.json
  → EEMARL v.1 scorer, CAM-LDS replay specifications, actor trunk and PPO components
```

`camlds_diagnostic_fast` changes caching and worker setup, not the declared task or scientific training budget. The parent manifest contains settings for older studies too: parent folds, BC settings and 524,288-tick budget are not the active diagnostic training plan.

The current implementation has role-dependent collaboration opportunities. It has **not established that coordination is necessary for high E1, P1 and depth**, and it does not guarantee MAPPO will outperform independent IPPO.

## 2. What the two papers support—and what we introduced

### AARF

**Wang et al., “AARF: Autonomous Attack Response Framework for Honeypots to Enhance Interaction Based on Multi-Agent Dynamic Game,” Mathematics 12(10), 1508, 2024.** [Article](https://www.mdpi.com/2227-7390/12/10/1508) · [Free PDF](https://www.mdpi.com/2227-7390/12/10/1508/pdf).

AARF §3.2 and §4.1 motivate redirection into a honeynet, warning/trapping/countering roles and defensive functions conditioned on successful responses. Its §4.3 motivates response-quality-dependent identification risk. We adapt the role idea to warning, temporary trap and defensive collection. We do not reproduce its attacker generation, learning algorithm or exact risk equation.

### CAGE Challenge 4

**Kiely et al., “Exploring the Efficacy of Multi-Agent Reinforcement Learning for Autonomous Cyber Defence: A CAGE Challenge 4 Perspective,” AAAI 2025.** [Free paper](https://isaiahjking.com/papers/cage4.pdf) · [Environment repository](https://github.com/cage-challenge/cage-challenge-4).

CAGE 4 pp. 3–4 motivates distributed subnet defenders, partial observations, actions with duration, explicit messages and mission/network effects; pp. 5–6 motivates stress evaluation. Its actual environment has eight subnets, different actions and reactive attacker behavior. Our four-zone recorded-trace environment does not reproduce that simulator, its mission rewards or its communication protocol.

### Provenance table

| Current decision | Provenance | Status |
|---|---|---|
| Complementary warning/trap/collection roles | AARF-inspired; collection is our defensive adaptation of the third role | Conceptual adaptation |
| Successful engagement required before following a lure | AARF response-success principle plus our stochastic implementation | Exact transition is ours |
| Quality-related exposure probability | AARF-inspired concept, inherited EEMARL scoring | Constants/formula are not empirically validated by citing the paper |
| Local zone defenders, preparation delay, topology and stress tests | CAGE-inspired concepts | Not a CAGE replication |
| CAM-LDS zones, recorded technique sequences and scenario goals | Dataset/project replay specification | Inherited data/model assumptions |
| 29 nodes, host hashes, role routes, K=2, ACK/lease timers, prices | Our synthetic design | Needs deployment justification/sensitivity |
| One response per zone per tick, preparation tied to response 2/5 | Our modeling choice | Important service limitation |
| MAPPO+one-step CF versus four independent IPPO agents | Our training comparison | Neither paper proves this combination is optimal |

Neither paper establishes that our exact configuration requires coordination for every metric. Its usefulness must be measured against strong local controls under the same capabilities and cost.

## 3. Dataset, agents and physical network

Four agents control **DMZ, LAN, User and Admin**. Internet and Firewall are additional graph zones, not learning agents.

| Component | Current representation |
|---|---|
| Gateways | Six: Internet, Firewall, DMZ, LAN, User, Admin |
| Production hosts | Four synthetic hosts in each controlled zone: sixteen total |
| Role nodes | DMZ warning/trap, LAN trap/collection, User warning/trap, Admin collection: seven total |
| Total | 29 nodes |
| Native host assignment | Deterministic hash of run ID and zone; CAM-LDS host identity is not recovered |
| Gateway connectivity | Internet–Firewall–DMZ; DMZ–LAN/User; User–LAN/Admin; LAN–Admin, with directed links in both directions |
| Physical handoff | Directed route, two edges/tick, one transfer per directed edge/tick |
| Native production movement | Recorded positions are replayed; graph route annotations do not constrain those transitions |

There is a second, more restrictive **role graph**. Trap destinations are allowed for DMZ→LAN, User→LAN, LAN→User and Admin→LAN. Collector destinations are DMZ→LAN, LAN→Admin and User→LAN/Admin. A hash selects among candidates. This is a synthetic routing policy, not learned routing or measured CAM-LDS infrastructure.

Both attack streams start at tick zero and execute at most one recorded command each per tick. Once a stream ends, it no longer acts. Commands, native positions and goal flags are fixed by the replay; actions change engagement, exposure, diversion and termination, not the attacker's future command choice. “Simultaneous” therefore means overlapping simulator streams, not independently timed packet traffic or adaptive adversaries.

## 4. Responses, service roles, prices and K

| ID | Response | Price/agent-tick | Special role |
|---:|---|---:|---|
| 0 | ordinary | 0.0 | Default alternative; engagement efficacy 0.05 |
| 1 | low_network | 0.1 | Low-cost response; can trigger a receiver request after engagement |
| 2 | high_environment | 0.5 | Requires preparation; enables temporary trap service |
| 3 | lure_credential | 0.1 | Successful lure may initiate a transfer with a valid lease |
| 4 | lure_file | 0.1 | Same transfer opportunity, different inherited response compatibility |
| 5 | high_persona | 0.5 | Requires preparation; required collector admission service |

Prices are abstract simulator units, not money or measured CPU utilization. Compatibility uses the inherited tactic/technique payoff mapping, not observed real service success rates. One executed response serves all commands assigned to that zone in the tick.

**K=2** limits simultaneously requested high-service/hosting capacity. Resident collectors and reservations take priority; remaining high requests use a rotating order. Denied high requests become ordinary. All agents pay their executed response price, even if no attacker benefits. An unready high response still costs 0.5 but is scored as low_network. It must have run during at least one previous tick before becoming ready.

Once a collector hosts a session, later response changes do not automatically eject it. The host continues reserving K and pays at least 0.5/tick, even if it selects a nominally cheaper response. Current reservations can overwrite a sampled proposal. PPO records the sampled proposal, while the world implements the reservation rule and reports the executed response separately.

## 5. Request, ACK, lure and collection lifecycle

```mermaid
flowchart TD
  A[Production response and past local observations] --> B[Request receiver service]
  B --> C[Receiver executes required high service]
  C --> D[Preparation completes; capacity and occupancy checked]
  D --> E[Endpoint ACK and bounded service reservation]
  E --> F[Sender lure succeeds without exposure]
  F --> G[Physical route progresses with capacity and delay]
  G --> H[Matching ready receiver admits session]
  H --> I[Temporary trap]
  I --> J[Request and prepare collector]
  J --> K[Second successful lure and transfer]
  K --> L[Collection with selected responses and exposure risk]
```

A ready local high_environment response can also create a trap directly after engagement, without a first inter-zone transfer. Thus not every trapping event proves inter-agent coordination.

- Request lifetime: 3 ticks; default ACK lease: 6 ticks; trap lifetime: 6 ticks.
- ACKs are generated from completed receiver actions and actual readiness. They are not predictions of future readiness.
- The endpoint packet contains operational request/lease information; it does not contain future command labels or random outcomes.
- Handoff requires the lure to engage, a valid lease, route completion, matching service and a free receiver.
- Failed delivery can trigger dead-end exposure with probability 0.4.
- Transfer progress and command replay happen in the same global ticks. A pending route does not automatically freeze the attack's command stream; this is a critical timing assumption requiring separate validation.
- Current collector admission requires high_persona. After admission its service can change, but the hand-written protocol usually keeps high_persona. There is no best-current-command response oracle in the primary world.

Messages are generated by environment events; the learner has no separate free-form or binary “send message” action. It controls responses that may trigger requests and readiness. Do not describe this as learned message encoding.

## 6. Engagement, exposure and protection

For command labels L and response a, let `rho = efficacy × response_score(L, a)`; efficacy is 1.0. Engagement occurs if an agent is responsible, the session is not already exposed, and the command-indexed engagement draw is below rho.

Primary exposure rules:

- On an engaged command, exposure occurs when its exposure draw is below `0.2 × (1 − rho)`.
- On an unsuccessful response inside a virtual trap/collector, the primary failed-response exposure threshold is also `0.2 × (1 − rho)`.
- A non-engaged production command has no equivalent failed-response exposure term.
- A failed handoff has a separate dead-end threshold of 0.4.
- Exposure marks the session burned, exits the virtual stage and prevents further engagement. Replay continues until its goal or horizon termination.

These are synthetic probabilities. Retaining nonzero exposure and response-specific behavior removes free perfect collection; it does not establish that this particular asymmetry or rate is realistic.

A goal is lost when a qualifying command at the replay target is not engaged **in production**, with `goal_steps=1`. A virtual-stage command does not count as a production-target loss. Once lost, the stream terminates. A surviving eligible stream counts as protected when its finite trace ends. Consequently, “protected” here means no simulated objective loss during the replay, not demonstrated long-term containment.

Default monitoring observes all locally processed production commands (`detect=1`) and virtual commands; observed ATT&CK labels are perfect. Observation is updated after acting. The actor never receives the current command's ground truth before selecting its response.

## 7. Reward actually used in this run

For each joint tick:

```text
team reward = − total executed service/hosting cost
              + sum over active streams of:
                  1 × engaged command
                + 1 × engaged command containing any new technique
                − 5 × exposure event
                + 1 × engaged command on a completed transfer
                − 5 × newly lost eligible goal
```

The new-technique bonus is binary per engaged command, while reported depth counts all distinct labels accumulated. Both learners receive the same team reward. They do not use different protection penalties. This is not the prior goal-loss-plus-0.20-depth pilot.

The equation explains why price and preparation timing matter, but does not itself prove the reward causes the observed learning failure. A full counterfactual reward ledger is needed to establish that.

## 8. Information and learner design

| Information/resource | MAPPO+CF actor | MAPPO critic | Independent IPPO actor/critic |
|---|---|---|---|
| Own zone ID, past labels, last executed response and engagement | Yes | Yes | Yes |
| Own trap/collector occupancy, clock, request and endpoint ACK feedback | Yes | Yes | Yes |
| Own frozen history embedding/reliability, except NoHistory | Yes | Yes | Yes |
| Other agents' local histories/state | No | Yes | No direct input |
| Current hidden target, exposure, progress and transfer state | No | Yes | No direct input |
| Future command or future random draw as features | No | No | No |
| Team reward for learning | Yes | Yes | Yes |
| CF simulator alternatives | Used to compute training credit | Values used in credit | No |

Each local observation aggregates labels and averages frozen per-session history embeddings within a zone. The extra endpoint head adds seven fields: outgoing role flags, incoming role flags, outgoing/incoming lease time and own service-run duration. Aggregation can hide which local session or request requires which response; that is an observability question, not evidence of IPPO receiving global state.

MAPPO+CF shares one actor and one centralized critic among four agents. IPPO has four actors, four local critics, four actor/critic optimizer pairs, four value normalizers and separate minibatch shuffles. Only each agent's samples update its IPPO networks. Initial actors have matched values but separate storage. Frozen encoder weights are reused; no policy gradient updates them.

The actor uses the v1 gated-fusion trunk plus an identical initially-zero endpoint head. This is an adapted v1 actor, not byte-for-byte the original complete system. NoHistory removes the sequence embedding but retains last observed labels and operational feedback.

For MAPPO+CF, one ordinary-action alternative is simulated per agent per tick from the same state and draws. Actor credit is:

```text
actual reward − alternative reward
+ gamma × [(1 − actual_done) × actual next value
           − (1 − alternative_done) × alternative next value]
```

It replaces the actor's ordinary GAE advantage. Team GAE returns still train the critic. A next-state value can represent delayed benefit, but only if learned accurately. Reservations can make the alternative ordinary proposal execute the same service, so not every branch is an effective action intervention.

The comparison is **MAPPO+CF with parameter sharing versus fully independent IPPO with endpoint communication**. It changes three things at once: critic information, sharing and credit assignment. It is valid as a complete-system comparison, not a central-critic-only ablation. CF is not exclusive to MAPPO; an IPPO+CF variant would be an explicitly augmented method.

## 9. Data split, training and evaluation design

| Scenario | Recorded focal runs |
|---|---:|
| S1 | 18 |
| S2 | 2 |
| S3 | 6 |
| S4 | 1 |
| S5 | 1 |
| S6 | 5 |
| S7 | 1 |

For each focal scenario, all its runs are excluded from training. Three other-scenario runs are reserved for encoder validation and checkpoint selection; remaining runs train. There are 63 matching encoders: seven splits × three architectures × three seeds. NoHistory fits no encoder.

This design deliberately combines an environment-learning problem with a scenario-transfer problem. Low focal scores do not by themselves identify broken environment physics. A separate training-like evaluation is needed to distinguish learning failure from generalization failure.

Eight combinations—Transformer/GRU/LSTM/NoHistory × two learners—with seeds 10, 11, 12 give 168 cells. Each cell starts randomly and trains for 128 updates ×16 environments ×64 ticks =131,072 on-policy ticks. MAPPO additionally uses 524,288 one-tick CF branches. Equal primary ticks are not equal total simulator compute or equal learned parameter count. No BC initialization is used.

Core PPO settings: learning rate 0.0005, ten epochs, gamma 0.99, GAE lambda 0.95, clip 0.2, entropy coefficient 0.01. Policy evaluation is greedy. Every 16 updates, six validation bundles are evaluated; the best trained validation E1 is selected, then P1 and earliest-update tie breaks. Update zero remains a separate control.

Reporting pairs each focal run with each validation companion and two command-indexed draws. Both streams start together. Focal E1/P1/depth/exposure exclude the companion; cost and joint protection include both. Overall means weight scenarios/seeds equally and omit undefined P1 values. Repeated draws reuse the same attack; they do not create independent attack samples.

Four evaluation interventions reuse selected weights: no handoffs, no endpoint packets, half failed-response exposure and one edge/tick transport. They are sensitivities, not independently trained ablation arms. `no_packets` removes operational ACK/request visibility and prevents ACK creation, so it is not a pure random-message-content intervention.

## 10. Current evidence and unresolved choices

The saved proof reports full replay PASS for 168 cells. However, selected policies execute neither high response, so the ACK/trap/collection chain is unused. Disabling handoffs, slowing routes or halving failed virtual-response exposure changes none of their outcomes. This says nothing about those mechanisms under active collection.

The documentation audit independently checked all 2,570 proof-listed file hashes and recomputed primary metrics from 14,688 stored initial/final/selected episodes. It did not rerun CUDA training or the GPU replay verifier. Detailed tables and the check scope are in the companion checklist.

Overall fixed lure_file achieves E1 2.805, P1 27.25%, technique depth 3.722 and cost/bundle 9.008. The coordinated protocol achieves 2.828, 12.29%, 2.376 and 12.826 respectively. It does not dominate that simple response rule. Learner cost is lower, so usefulness must be judged with an explicit trade-off rather than an unqualified ranking.

Unresolved choices requiring evidence are: the response-to-role coupling; graph timing while commands continue; session/request aggregation; synthetic prices and exposure asymmetry; fixed trace termination as protection; sparse scenario coverage; and whether the one-step CF/bootstrap learns preparation value. See the [correction checklist](ENV_CORRECTION_CHECKLIST.md) for ordered checks and acceptance evidence.

Do not repair these by letting a collector read the unseen current command, ignoring failed lures, giving free riskless holding, or secretly weakening the independent baseline. Make any capability or task change explicit, available to both methods and evaluated in a new version.

## 11. Source map

| Topic | Implementation/evidence |
|---|---|
| Active study plan | [config.json](../config.json), [common.py](../common.py) |
| Actor/critic observation extension | [world.py](../world.py) |
| State transitions, ACK, service, reward and exposure | [ack_world.py](../../role_network_ack/ack_world.py) |
| Physical graph and routing | [topology.json](../../role_network_full/topology.json), [rn_topology.py](../../role_network_full/rn_topology.py) |
| Parent world settings; distinguish from active training settings | [parent config](../../role_network_full/config.json) |
| Original scoring/prices | [env.py](../../../EEMARL%20v.1/eemarl/envs/env.py), [rules.py](../../../EEMARL%20v.1/eemarl/envs/rules.py) |
| Independent learners and CF calculation | [learning.py](../learning.py) |
| Training, checkpoint selection and verification | [train.py](../train.py) |
| Metric and retrospective accounting | [evaluation.py](../evaluation.py), [report generator](../run_diagnostic.py) |
| Information/isolation and integration tests | [test_diagnostic.py](../test_diagnostic.py), [test_smoke.py](../test_smoke.py) |
| Saved run settings and replay proof | [MANIFEST](../results/MANIFEST.json), [VERIFY](../results/VERIFY.json) |
| Full outcomes | [SUMMARY](../results/SUMMARY.md), [DIAGNOSIS](../results/DIAGNOSIS.md) |

This document distinguishes paper inspiration, implemented assumptions and measured evidence. It is a description of the current simulator, not a claim that its synthetic physics have been validated on a live enterprise network.
