# CAM-LDS role-network environment: design, paper mapping and verification status (v2)

Updated from the reviewed mapping ([original](reviewed_documents/CURRENT_ENV_DESIGN_AND_PAPER_MAPPING.md)).

**Evidence labels used below:**

| Label | Meaning |
|---|---|
| **verified-code** | read in the source |
| **verified-data** | recomputed from saved artifacts or the replay |
| **fixture** | a deterministic test in [test_world_v2.py](test_world_v2.py) |
| **measured** | from the Stage 3 audit |

All work is on the development PC (CPU). Nothing below is a new PC 1 or CUDA result.

## 1. Which environment

- The parent snapshot is `7de818e22`, `camlds_diagnostic`: 7 scenarios, 63 encoders, 168 cells, the ACK/reservation role world.
- This version adds [world_v2.py](world_v2.py), a subclass of the diagnostic world. Its `step()` is generated from the parent with five marked `[v2]` edits and three flags.
- With the default flags the traces are bit-identical to the parent (**fixture**: 105 saved trace lists, 7 scenarios × 3 seeds × 5 rules).

```text
camlds_coordination_v2/config.json (worlds, gate) + audit_v2.py + rules_v2.py
  → world_v2.Network(V2Rules)            lease_cleanup | auto_trap | direct_redirect
  → camlds_diagnostic/world.py           7 endpoint fields for both actors (unchanged)
  → role_network_ack/ack_world.py        physics, ACK, reward (unchanged; step() re-generated with flags)
  → role_network_full rn_topology/config; EEMARL v.1 scorer; CAM-LDS replay specifications
```

| World | Flags | Status |
|---|---|---|
| W0 | parent | — |
| W1 | + lease cleanup | correction |
| W2 | + no auto-trap | declared choice |
| W3 | + direct redirect, single hop | declared alternative |
| U0 / U3 | oracle collector | non-deployable bounds |
| S* | failed-decoy scale 0.5 / 0, four edges per tick | assumption sensitivities |

## 2. Papers and provenance (unchanged; support limited as stated)

- **AARF** (Wang et al., *Mathematics* 12(10):1508, 2024). It motivates:
  - redirection into a honeynet;
  - warning, trapping and countering roles;
  - response-success-dependent defence;
  - quality-related identification risk.

  We adapt the role idea. Its attacker generation, learning algorithm and exact risk equation are not reproduced.
- **CAGE Challenge 4** (Kiely et al., AAAI 2025). It motivates:
  - distributed subnet defenders;
  - partial observation;
  - action durations;
  - messages;
  - stress evaluation.

  Our four-zone replay world is not a CAGE replication.

| Decision | Provenance | Status after v2 |
|---|---|---|
| Warning / trap / collection roles | AARF-inspired adaptation | Unchanged. The audit shows the collection role mostly burns diverted attackers in this workload. |
| Lure follow needs a successful engagement | AARF response-success idea; our transition | **verified-code**, **verified-data** |
| Quality-related exposure 0.2·(1−ρ), also for failed decoy responses | AARF-inspired; inherited constants | **verified-data** on 17,748 episodes. The scale is swept 1.0 / 0.5 / 0 (S*). |
| Local defenders, preparation delay, stress tests | CAGE-inspired | Unchanged. The preparation delay is checked by fixture. |
| 29 nodes, hash routing, K=2, TTLs, prices | Our synthetic design | Unchanged. The lease lifecycle is corrected (W1). |
| One response per zone per tick; trap needs 2, collection needs 5 | Our modelling choice | Unchanged. It is the main service limitation (FINDINGS F5, F8). |
| Auto-trap from local high_environment | Our modelling choice | Declared switch (W2/W3) |
| Direct single-hop redirect | New declared alternative (checklist 6.9) | W3 |

## 3. Dataset, agents, network

- Agents are DMZ, LAN, User and Admin. Internet and Firewall are not agents (**verified-code**).
- There are 6 gateways, 16 synthetic production hosts and 7 role nodes.
- Trap edges are DMZ→LAN, User→LAN, LAN→User and Admin→LAN. Collector edges are DMZ→LAN, LAN→Admin and User→LAN/Admin (**verified-code**).
- Transfers move two edges per tick, with one transfer per directed edge per tick. Native movement is replayed and not routed (**verified-code**).
- Both streams start at tick 0 and run one command per tick each (**verified-code**).
- **Workload (measured):**
  - Most runs stay in one zone, and Admin is never visited.
  - Only S3 crosses zones before its target, and S4 has no eligible target.
  - Per scenario, a deployable coordinated rule raises P1 clearly above the best local control only in S6, at 1.55× the cost (FINDINGS F9).

## 4. Responses, prices, K (verified)

- The prices are 0 / 0.1 / 0.5 / 0.1 / 0.1 / 0.5.
- K=2, with a rotating order. Residents and reservations come first. A denied high request becomes ordinary (**fixture**: `test_K_conflict_and_unready_high_response`).
- An unready high response costs 0.5 and is scored as low_network. It becomes ready after one previous consecutive tick (**fixture** and the ledger physics check).
- A hosting collector keeps its K slot and pays at least 0.5 per tick (**verified-data**: ledger cost check including the floor).
- A reservation can overwrite a proposal. The trace keeps both the proposed and the executed response (**verified-code**).

## 5. Request, ACK, lure, collection lifecycle

- Request TTL is 3, ACK lease 6 and trap lifetime 6. ACKs accept the receiver's already executed, ready action (**verified-code**).
- Endpoint packets carry only lease source, destination, role and TTL (**verified-code**). The rules' independence from hidden and future state is checked by perturbation (**fixture**).
- **Corrected:** leases are now released when their session is burned or done, changes stage, or is handled by another agent. Only past information is used (**fixture**, including a future-perturbation test).
  - Stale lease-ticks per bundle: 2.00 → 0.07 for the protocol and 1.77 → 0.30 for coord:lure_file (**measured**).
- A lease granted to a request whose attacker has already moved is released one tick later. The ACK rule itself was not changed (FINDINGS F2).
- **In flight:** commands keep executing at the source. In W3 this causes 0.16 goal losses per bundle before arrival, 16% of follows (**measured**). Four edges per tick changes little.
- **Funnel (W3 coord:lure_file, per bundle, measured):**
  - 4.90 lure-engaged production commands, of which 1.02 start a follow (the others have no lease).
  - 0.84 admitted. Of those, 0.62 are exposed in the collector and 0.22 survive.
- The requests are environment events, and no learned message channel exists (**verified-code**).

## 6. Engagement, exposure, protection (verified on 17,748 episodes)

- **Engagement:** engaged iff `u_engage < ρ` and the stream is not burned, where ρ = efficacy × score(labels, executed response).
- **Exposure on an engaged command:** iff `u_burn < 0.2(1−ρ)`.
- **Failed-decoy exposure:** iff the command is virtual, not engaged, not burned, and `u_burn < 0.2 × scale × (1−ρ)`.
- **Production:** a non-engaged production command has no failed-response exposure.
- **Dead end:** exposure 0.4 on a failed delivery.
- **Goal loss:** only in production, with `goal_steps = 1`. After it, the stream ends.
- **Burn:** a burned session leaves the virtual stage and never engages again.
- These are synthetic probabilities. The asymmetry between decoy and production is the main reason diversion is harmful here: 74% of admitted attackers are exposed in W3, against 31% with the oracle collector.

## 7. Reward (verified)

```text
team reward = − executed cost (with hosting floor)
              + Σ streams [ engaged + 1·new technique − 5·exposure + 1·(engaged ∧ transferred) − 5·goal loss ]
```

- The constants were read from the live configs: `proposal`, depth bonus 1, exposure 5, chain 1, goal loss 5.
- The ledger reconciles every tick of every saved episode.
- The learners' selected local policies return −1.57 / −0.86 per bundle, fixed lure_file −5.47, and the best deployable coordinated rule −13.40.

## 8. Information and learners (verified from code and records; unchanged)

- The actor information is the same for both learners. The MAPPO critic adds privileged global state. The IPPO critic is local only (**verified-code**).
- Record check (**verified-data**): MAPPO+CF learning records hold one shared agent entry, and IPPO records hold four.
- CF actor credit: `r − r_alt + γ[(1−d)V(s') − (1−d_alt)V(s'_alt)]`, with one ordinary branch per agent per tick (**verified-code**, `learning.py` around lines 100–119).
- A reservation can overwrite the ordinary branch, which makes it a zero-effect intervention (FINDINGS F10; this matters only once reservations occur).
- PPO settings (**verified-code**):
  - learning rate 0.0005, 10 epochs;
  - γ 0.99, GAE λ 0.95, clip 0.2, entropy 0.01.
- Selection is the best trained validation E1, then P1, then the earliest update (**verified-code**, `train.select`).

## 9. Split and evaluation (verified)

- **Focal runs:** S1 18, S2 2, S3 6, S4 1, S5 1, S6 5, S7 1.
- **Validation:** three runs from other scenarios.
- **Report population:** 204 bundles per seed per cell (focal × 3 companions × 2 draws).
- **Training budget:** 131,072 on-policy ticks per cell. MAPPO+CF adds 524,288 CF branches per cell, IPPO none.
- **Rules for the audit:** the same bundles as the report. The training-run bigram uses training runs only.

## 10. Evidence and unresolved choices (after v2)

- **Fixed:** the lease lifecycle.
- **Measured:**
  - no deployable coordinated rule beats the best local control on any endpoint;
  - every rule that hands off has at least 7.9 less team return than fixed lure_file;
  - only the non-deployable oracle collector makes coordination reward-best.
- **Still open (owner choices, not fixes):**
  - the response–role coupling;
  - per-command adaptive collectors, a new capability that would need justification and availability to both learners;
  - in-flight semantics;
  - price and exposure calibration;
  - beta, preparation and K sweeps;
  - sparse scenario coverage;
  - CF overwrite handling.
- **Do not:** let a collector read the unseen command, make decoys riskless, halve the cost, disable local responses, weaken IPPO or add privileged actor inputs, unless it is declared as a new task and evaluated as such.
