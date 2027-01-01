# CAM-LDS role-network environment: design, paper mapping and verification status (v3)

This updates [the v2 mapping](../camlds_coordination_v2/DESIGN_AND_PAPER_MAPPING.md), which is unchanged.
Sections not listed here are unchanged from v2:

- the AARF and CAGE Challenge 4 provenance and its limits;
- agents, topology and native movement;
- prices;
- engagement and exposure equations;
- reward constants;
- split and population.

**Evidence labels:**

| Label | Meaning |
|---|---|
| **verified-code** | read in the source |
| **fixture** | a deterministic test in [test_v3.py](test_v3.py) |
| **measured** | from the development-PC audit (`results/dev`) |

## 1. Which environment

```text
AUDIT_SPEC.json (+ lock) + audit_v3.py + rules_v3.py + instrument.py
  → world_v3.Network(V3Rules)   ack_fresh | profiles | profile_prep       (new)
  → world_v2.Network(V2Rules)   lease_cleanup | auto_trap | direct_redirect (v2, read-only)
  → camlds_diagnostic/world.py  → role_network_ack/ack_world.py           (parents, read-only)
```

| World | Flags | Role |
|---|---|---|
| C1_chain | lease cleanup, ack_fresh, no auto-trap, profiles | primary (production → trap → collector) |
| C2_direct | + direct redirect | primary (production → collector) |
| C1_* / C2_* | coverage narrow/wide, prep 2, 1 edge per tick, failed-decoy scale 0.5/1.5 | predeclared sensitivities |
| B2_oracle_collector | C2 + the collector answers the current command with its best response | non-deployable bound |

- With all v3 flags off, the world is bit-identical to the parent (**fixture**: 105 saved trace lists).
- With the v2 flags, it is bit-identical to v2 (**fixture**: v2 audit digests).

## 2. What is new and why

| Decision | Provenance | Status |
|---|---|---|
| Cancel requests the session can no longer use, before ACK | correction of a v2 finding (stale-at-birth ACK) | **fixture**, **measured** (FINDINGS F1) |
| Bounded multi-service collector: 3 profiles of existing single-service modules | new declared capability. Real honeypot services answer the request they receive, within what they emulate | [SERVICE_PROFILES.md](SERVICE_PROFILES.md), **fixture** |
| Profiles priced and arbitrated as high responses (K=2, 0.5 per tick, prep 1) | the same resource model as high_persona, so the capability cannot evade K or cost | **fixture** (K, price, switching, hosting floor) |
| Local controls receive the same profiles | matched capability (checklist 6.x) | audit frontier |
| Plain MAPPO beside MAPPO_CF and IPPO | separates the effect of the central critic from that of CF credit | **fixture** (zero CF branches, identical initial weights) |

## 3. Request handling (new)

- **Deployment** is chosen by the policy before the next command.
- **Handling** is done by the world when the command arrives. It reads only the recorded raw command text and answers
  with the supported module, or with the primary module when the request is unsupported.
- The technique labels are used only by the unchanged payoff table (**verified-code**; **fixture**: changing labels
  does not change the routed module, changing the request class does, and the answer is never the best response when
  that is unsupported).
- An unready profile answers as low_network (the parent rule). Switching restarts preparation (**fixture**).
- A reservation keeps the acknowledged profile (**fixture**). An admitted session persists across collector switches
  (**fixture**).

## 4. Request, ACK, lure, collection lifecycle (changes)

- Cancellation reasons: session done, session burned, left production, moved away, left trap.
- A following session keeps its request. No future position or command is read (**fixture**, including a
  future-perturbation test).
- No ACK is stale at birth in any coordinated-rule episode of the primary worlds (**fixture** on real episodes). The
  same episodes without the fix contain such ACKs.
- **Measured (C2_direct, `coord:lure_file+persona_collector`, same actions as v2):**
  - ACKs 994 → 890;
  - later stale-lease releases 187 → 116;
  - handoffs 0.758 → 0.617 per bundle;
  - return −13.70 → −12.62.

## 5. Learners (new arms; not trained scientifically)

| Arm | Actors | Critic | Actor advantage | CF branches |
|---|---|---|---|---|
| MAPPO | 1 shared | central (global state) | team GAE | 0 |
| MAPPO_CF | 1 shared | central, identical to MAPPO | counterfactual, one ordinary branch per agent per tick | 4 per tick |
| IPPO | 4 separate | 4 local | per-agent GAE | 0 |

- All actors read the same local row, which includes the profile extension (**fixture**: IPPO actions and values
  ignore the other rows).
- Initial actor weights are identical across the three arms for a seed (**fixture**).
- Shared settings:
  - PPO settings of the parent (learning rate 0.0005, 10 epochs, γ 0.99, λ 0.95, clip 0.2, entropy 0.01);
  - budget: 128 updates × 16 environments × 64 ticks;
  - validation-only selection.
- CF overwritten alternatives are counted. An identical executed branch gives exactly zero credit and is flagged
  (**fixture**).
- The pilot would use the verified `gru_allpos` diagnostic encoders (split and provenance checked) for S1, S3 and S6,
  seeds 10–12. It did not run, because the gate failed.

## 6. Evidence and unresolved choices (after v3)

- **Corrected:** the stale-at-birth ACK.
- **Measured:**
  - No deployable coordinated rule passes the frozen gate against local rules with the same collector.
  - The bounded collector raises local E1 (3.97 for `local_profile:server`) but not the value of collection after a
    handoff.
  - Only the non-deployable oracle collector makes coordination reward-best (−5.06 against −5.47).
- **Still open (owner choices):**
  - the request taxonomy and the module→response mapping (hand-written);
  - price and exposure calibration;
  - the in-flight semantics;
  - sparse scenario coverage;
  - whether a learned policy finds coordination that the hand-written rules miss. This is untested, because training
    was gated.
- **Do not** read the unseen command in the collector's policy, take a max over responses, give the capability only to
  coordinated rules, or tune the catalogue on these outcomes and call it the same audit.
