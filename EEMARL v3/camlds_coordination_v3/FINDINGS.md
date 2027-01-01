# camlds_coordination_v3: findings (development PC, 2027-01-02)

**Scope.** Exploratory development on the diagnostic report bundles (7 scenarios, seeds 10–12), which were already
used in v2 and earlier design. This is not a held-out test and not a thesis confirmation. All numbers below come from
the development PC (CPU): [results/dev/REPORT.md](results/dev/REPORT.md) and `results/dev/audit/`. The PC 1
replication has not been run yet (Run-PC1.ps1); until it is, every result here is "ready for validation".

Unless stated otherwise, values are the macro mean over the 7 scenarios of the focal (held-out-scenario) stream.
Funnel counts are pooled over the 612 report bundles.

## The four verdicts (kept separate)

| # | Question | Answer (development PC) |
|---|---|---|
| 1 | Is the implementation correct? | **Consistent and reproducible on this PC.** 32 tests pass. The full audit replay (296,820 episodes) reproduces every trace hash, table, funnel and the gate. The reward ledger reconciles in every episode. PC 1 replication pending. |
| 2 | Does bounded collection create useful coordination under matched resources? | **No rule passed the frozen gate.** No hand-written coordinated rule passes the gate against local rules that have the same bounded collector. One non-gating trade-off point exists (F4). This is a statement about the tested rules only. |
| 3 | Do learners acquire it? | **Not tested.** The gate failed, so training is blocked by design. The three learners are implemented and tested (smoke runs only). |
| 4 | What does counterfactual credit add over plain MAPPO? | **Not tested** (no pilot). Plain MAPPO now exists as a separate arm with zero CF branches (tested). |

## F1. The stale-at-birth ACK is corrected (implementation)

- **Finding.** In v2, a request could be acknowledged after its attacker had already moved away, or after the session
  had burned. The v2 lease cleanup released such a lease one tick later.
- **Correction (`ack_fresh`).** At the end of every tick, before any acknowledgement, a request is cancelled when its
  session can no longer use it. Each cancellation is logged with its reason:
  - `session_done` or `session_burned`;
  - `left_production` (the session is no longer in production);
  - `moved_away` (this tick's command was handled by an agent other than the source);
  - `left_trap` (the session no longer sits in the source's live trap).

  A session that is following a bait keeps its request. Only this tick's handling and the current flags are read.
- **Tests.**
  - A planted moved-away request is acknowledged without the fix and cancelled with it.
  - Perturbing future positions and commands changes nothing.
  - On real episodes of every coordinated rule, no ACK is stale at birth. The same episodes without the fix do contain
    stale-at-birth ACKs.
- **Effect, isolated.** `coord:lure_file+persona_collector` never uses a profile, so v2 W3 and v3 `C2_direct` differ
  only by `ack_fresh` for this rule.

  | | v2 W3 | v3 C2_direct |
  |---|---|---|
  | ACKs (612 bundles) | 994 | 890 |
  | stale leases released later | 187 | 116 |
  | handoffs per bundle | 0.758 | 0.617 |
  | E1 | 2.656 | 2.748 |
  | P1 | 0.245 | 0.254 |
  | team return | −13.70 | −12.62 |

  241 requests were cancelled: 227 moved away and 14 burned. The remaining 116 releases are leases that were valid at
  birth, where the attacker moved later. The v2 cleanup handles those.
- The correction removes about 0.14 handoffs per bundle that were not useful, and the rule gains about 1.1 return. It
  does not change the gate result.

## F2. The bounded collector helps local engagement, not collection after a handoff

**Local rules with the same collector and no handoff:**

| Rule | E1 | P1 | depth | cost/bundle | return |
|---|---|---|---|---|---|
| `local_profile:server` | **3.974** | 0.265 | 2.939 | 17.81 | −11.20 |
| `local_profile:user` | 3.591 | **0.290** | 3.111 | 19.58 | −13.14 |
| `local_greedy` (v2 strongest E1) | 3.581 | 0.033 | 2.674 | 12.86 | −10.87 |
| `fixed_4` (lure_file) | 2.805 | 0.273 | **3.722** | 9.01 | **−5.47** |

- `local_profile:server` gives the highest E1 of all rules in the audit.
- `local_profile:user` gives the highest local P1 (fixed lure_credential: 0.289).
- Both cost about twice as much as fixed lure_file, and lure_file keeps the best return and depth.

**Inside a coordinated rule (C2_direct, pooled over 612 bundles), the profile collector does worse than the parent's
high_persona collector:**

| Collector | engaged collection commands/bundle | admitted streams that survive |
|---|---|---|
| high_persona (parent) | 2.86 | 106 / 450 |
| profile user | 2.55 | 66 / 452 |
| profile server | 2.06 | 42 / 454 |
| profile admin | 1.97 | 46 / 454 |
| profile adaptive | 1.64 | 36 / 451 |

- Most admitted attackers are burned inside the collector: 344–415 of about 450.
- The burns are mainly failed-decoy exposures (0.35–0.55 per bundle, against 0.13–0.23 exposures on engaged commands).
- The adaptive collector loses extra commands to preparation after a switch (619 unready profile commands).

## F3. The frozen gate fails in both primary worlds

Blocker: the best value of each endpoint, local controls against coordinated rules in the same world.

| World | Endpoint | Best local | Best coordinated |
|---|---|---|---|
| C1_chain | E1 | 3.974 (`local_profile:server`) | 3.246 (`protocol`, 0 handoffs) |
| C1_chain | P1 | 0.290 (`local_profile:user`) | 0.235 (`coord:lure_file+profile:adaptive+always_ready`) |
| C1_chain | depth | 3.722 (`fixed_4`) | 3.155 (`coord:lure_file`) |
| C1_chain | return | −5.47 (`fixed_4`) | −9.37 (`protocol`) |
| C2_direct | E1 | 3.974 (`local_profile:server`) | 3.340 (`coord:greedy+profile:adaptive`) |
| C2_direct | P1 | 0.290 (`local_profile:user`) | **0.296** (`coord:lure_file+profile:adaptive+always_ready`) |
| C2_direct | depth | 3.722 (`fixed_4`) | 3.265 (`coord:lure_file`) |
| C2_direct | return | −5.47 (`fixed_4`) | −12.62 (`coord:lure_file+persona_collector`) |

- **G1** (mechanism used, at least 0.25 handoffs per bundle) passes for every coordinated rule, 0.44–0.91 handoffs per
  bundle. The exception is the parent `protocol` in C1: without auto-trap it never hands off.
- **G4** (team return above every local control) fails for all 19 rules:
  - by 3.9 for the parent `protocol`, which never hands off in C1;
  - by at least 7.0 for every rule that hands off.
- **G2/G3** (revision-1 forms): 18 of 19 rules are dominated by a mixture of local controls at lower cost, mostly
  `fixed_0`/`fixed_3` or `fixed_1`/`local_profile:*`.
- **Messages off** removes warnings, packets and the ACK handshake. The `coord:lure_file` family then plays exactly
  `fixed_4` (return −5.47). It is a handshake control, not an information test.

## F4. One non-dominated trade-off, far below the return bar

`C2_direct coord:lure_file+profile:adaptive+always_ready` is the only rule that passes G1, G2 and G3 (the
`useful_tradeoff` flag, non-gating):

- P1 0.296 against 0.290 for the best local rule (+0.006), with 0.90 handoffs per bundle.
- E1 2.654 and depth 3.101, both below the best local rules.
- Cost 26.46 per bundle, against 19.58 for `local_profile:user`.
- Team return −27.30, against −5.47 (G4 fails).

This rule keeps both receivers ready all the time, so it is mostly a timing control. It does not read warnings.

## F5. Sensitivities and the bound

- **Sensitivities** (coverage narrow/wide, preparation 2 ticks, one edge per tick, failed-decoy scale 0.5 and 1.5):
  - no rule passes G1–G4 in any sensitivity world;
  - the best coordinated return is −10.96 (C2, failed-decoy scale 0.5), against −5.47;
  - non-gating trade-off points appear only with wide coverage (1 rule) and with failed-decoy scale 0.5 (3 rules).
- **Bound (non-deployable).** An oracle collector answers the command it is about to see with its best response. With
  it, 6 rules pass all four gate parts:
  - best `coord:lure_file+profile:adaptive`: return −5.06 against −5.47;
  - E1 4.535, P1 0.369, depth 4.455.

  So a coordination value exists in this world only when the collector's answer matches the arriving command much
  better than any bounded catalogue here does.
- **Per scenario.** The best coordinated rule of C2 raises focal P1 above fixed lure_file in S1 (0.145 against 0.074)
  and S6 (0.222 against 0.033). It has a lower return in every scenario.

## What these results do and do not show

- **They show:** under the declared reward, prices, K and exposure model, none of the tested hand-written
  coordinated rules beats local rules with the same capability, and the bounded collector does not close the gap.
- **They do not show:**
  - **That no learned policy can coordinate.** No learner was trained in v3.
  - **That v2's stated causes explain the absence of learned handoffs.**
    - v2's "this is not an exploration failure" is **not proven**, because learned exploration was not tested.
    - v2's "coordination gives no benefit" is **too strong**. The supported statement is narrower: no tested
      hand-written coordination passes the gate, one P1 trade-off point exists at a much higher cost, and an oracle
      collector shows that value would exist with a better collector answer.
  - **Anything from v2's seven PASS checks beyond replication.** They replicate the saved baseline, and the old gate
    FAIL concerned a collector without bounded multi-service capability.
- **Uncertain:**
  - the request taxonomy and the module→response mapping are hand-written, not calibrated;
  - the prices and exposure probabilities are synthetic;
  - there are only three profiles;
  - the evidence is development-bundle evidence from one PC.

## Next step (owner decision; nothing was started)

- The pipeline stopped at the gate, as frozen, and no training was started. The 12-combination experiment was not
  launched.
- The PC 1 command replays everything and pushes the verified negative result.
- Any change to the collector or the handler after these outcomes is a new version with a new frozen specification.
  It must not be an amendment of this audit.
