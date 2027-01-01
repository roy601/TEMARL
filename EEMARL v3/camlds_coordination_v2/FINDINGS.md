# camlds_coordination_v2: findings, corrections and the Stage 3 decision

**Status (2027-01-01): STOPPED at the Stage 3 gate.** No deployable coordinated rule is useful against the strongest
local controls under the declared objective ([results/stage3/STOP.json](results/stage3/STOP.json)). Stage 4 (learning
pilot) and Stage 5 (12-combination run) were therefore not built or launched. [MANIFEST_12.json](MANIFEST_12.json) is
the design of that run, marked blocked.

**Evidence level.** Everything here is *development evidence* on the diagnostic report bundles of `7de818e22`. The
same bundles informed the environment design, and the gate was written after exploratory probes on them. No held-out
attack data were used. All runs in this folder were rules-only or read-only and ran on the development PC (CPU).
Nothing here is a PC 1 or CUDA result. The PC 1 replay of this audit is *ready for validation* ([Run-PC1.ps1](Run-PC1.ps1)).

## Stage 1: verified baseline

**Identity.** The parent is study `camlds_diagnostic`, results commit `7de818e22` (code `ef24d6f62` plus the two
verification commits `c8f537f4a`, `de82650b2` and the acceleration commit `ea6b76dc5`). Study identity is
`c6612e65…7dc4f`. The saved proof reports 168 cells, full replay PASS, 22 selftests and 4 smoke tests, all on CUDA
on an RTX 4080 SUPER. Historical files were not edited. This folder is a new version with its own config and outputs.

- **Claim check:** [verify_baseline.py](verify_baseline.py) → [VERIFY_CLAIMS.md](results/stage1/VERIFY_CLAIMS.md).
  - **89 of 89** numeric claims of the two review documents agree with the saved artifacts.
  - All 2,570 proof-listed files were re-hashed: 555,522,677 bytes, 0 mismatches.
  - All 14,688 initial/final/selected report episodes were recomputed. Both the focal and the all-stream summaries match with a maximum difference of 0.
  - The 96 numbers in Appendix A, the overall rule rows, the Appendix E counts, the first/last-8-update learning shares and rewards, the Appendix F spending split and the F1 values all match.
- **Reward ledger:** [ledger.py](ledger.py) → [LEDGER.md](results/stage1/LEDGER.md). 17,748 episodes (all learner rows plus all saved rule rows) were reconciled tick by tick. The recomputed values agree exactly with the stored trace:
  - cost, including the hosting floor;
  - team reward;
  - engagement against the stored draws;
  - engaged exposure;
  - failed-decoy exposure;
  - goal loss (production only);
  - depth.

  The new-technique bonus is recomputed from the replay labels, not taken as a remainder. This validates the earlier scratch cost-reweighting numbers before citing them:

  | Population | R(1.0) | R(0.5) |
  |---|---:|---:|
  | MAPPO+CF selected | −1.569 | +0.949 |
  | IPPO selected | −0.858 | +0.838 |
  | fixed lure_file | −5.474 | −0.969 |
  | parent protocol | −16.504 | −10.091 |

- **Nuances the documents should state.**
  1. "Selection E1 rises to 5.099 / 4.814" is the value at the *final* update. At the *selected* update it is 5.514 / 5.080. Those updates were chosen on the same six bundles, so those values are optimistic by construction. The IPPO value is 4.8135, printed as 4.814.
  2. The saved cell summaries hold two scopes: `focal` (what the tables report) and `bundle` (both streams).
  3. The parent rule set omitted fixed **lure_credential**. It has the best P1 of every deployable policy tested (0.289) and the lowest cost per engaged command (1.345). The strongest local control is therefore stronger than the documents state.

### Findings table

Categories: **Confirmed bug**, **Model choice** (a declared assumption; keep it or change it explicitly), **Measured
constraint** and **Hypothesis → tested**. W0…W3, U*, S* are the audit worlds in [config.json](config.json).

| # | Category | Issue | Evidence | Consequence | Correction | Test | Acceptance / status |
|---|---|---|---|---|---|---|---|
| F1 | Confirmed bug | ACK leases are released only on TTL, transfer, dead end or `done`. They are not released when the source session is burned, changes stage, or is handled by another agent. | Code: `ack_world.step` / `_clean_leases`. Measured stale lease-ticks per bundle: 2.00 (protocol, W0), 1.77 (coord:lure_file, W0). | The receiver is forced to a 0.5-price service and holds a K slot for a session that cannot arrive. Small outcome effect: protocol return −16.50 → −16.12, cost 12.83 → 12.60. | `lease_cleanup` in [world_v2.py](world_v2.py). It uses only this tick's handler, the stage and the burned/done flags, never the next recorded position. | `LeaseLifecycle` (4 fixtures, including a future-position/command perturbation that must not change the released set) | Stale lease-ticks 2.00 → 0.07 (protocol) and 1.77 → 0.30 (coord:lure_file). Default flags stay bit-identical to the parent. **Fixed in W1–W3.** |
| F2 | Confirmed, minor | An ACK can accept an old request whose attacker has already moved. The new lease is stale at birth. | Remaining stale lease-ticks in W1 (0.07–0.30/bundle) | One tick of forced receiver service | None. Changing `_acknowledge` would change the handshake rule itself. The fix releases such a lease one tick later. | Same fixtures | Documented, not changed |
| F3 | Model choice | A ready local high_environment engagement silently starts a temporary trap and requests a collector, with no handoff. | Code. local_greedy trap-stage exposures 0.36/bundle in W0, 0 in W2. The parent protocol makes 0.00 handoffs once auto-traps are off (W2): its chain starts from auto-traps. | Local controls are charged for a virtual stage they never chose. "Trapping" events do not prove coordination. | `auto_trap=False` declared in W2/W3. Not a bug fix. | `ModelChoices.test_auto_trap_flag` | Reported both ways. local_greedy return −13.22 (W0) → −10.90 (W2). |
| F4 | Model choice | A single-hop alternative exists: a production lure goes straight to a collector. | Checklist 6.9 asks for it | Needed to show whether the 2-role chain is necessary | `direct_redirect` (W3) | `test_direct_redirect_*` (role-2 request on COLLECT_EDGES; no trap stage) | W3 is the best deployable coordinated world, and it still fails (below) |
| F5 | **Measured constraint (the blocker)** | A receiving decoy must choose its response before it sees the diverted attacker's command. Deployable choices (fixed high_persona, last-label greedy, training-run bigram) miss often, and each miss risks failed-decoy exposure 0.2·(1−ρ). | W3 coord:lure_file, per bundle: 5.78 decoy commands, 2.71 engaged (47%), 0.46 failed-response exposures. **74% of admitted attackers are exposed in the collector** (0.62 of 0.84). With the non-deployable oracle collector (best response to the current command): 88% engaged, 0 failed exposures, 31% exposed, return −3.64. | Diversion mostly burns the attacker, costs −5 each, and returns it to production | None allowed. An oracle would restore the best-response-per-current-command collector that the review forbids. | U0/U3 bounds; `S3_failed_zero` | Reported as the blocker |
| F6 | Measured constraint | Price of the chain: preparation, hosting and reservations | Coordinated rules cost 13.5–18.0 per bundle, against 7.86 (fixed lure_credential) and 9.01 (fixed lure_file). Even with riskless decoys (`S3_failed_zero`) the best return is −9.00 against −5.47. | Reward disfavours coordination even after F5 is removed | None. The earlier test showed that halving the cost does not make the chain profitable, and the review forbids halving it automatically. | Ledger plus sensitivity rows | Reported |
| F7 | Model choice, measured | In-flight semantics: commands keep executing at the source while a transfer is in transit | W3 coord:lure_file: 1.02 follows/bundle; 0.16 goal losses and 0.02 exposures in flight. Four edges per tick: E1 2.79 → 2.89, P1 0.254 → 0.257. | 16% of follows lose the goal before arrival. Not the main blocker. | Kept as declared (continue at source) | `S3_fast_network` | Reported |
| F8 | Model choice, measured | Response–role coupling: trap admission needs 2 and collection needs 5. Requests follow every engaged 1/3/4 production command. | W3 coord:lure_file request-ticks 9.52/bundle: 4.88 with a lease; receiver not preparing 1.67; preparing but not ready 1.65; reserved 0.82; busy 0.49. The always-prepared timing control reaches P1 0.270, but at cost 26.08. | Many lure chances have no lease (3.88 of 4.90 lure-engaged production commands) | Kept. The timing control shows that preparing earlier does not rescue the outcome. | `coord:lure_file+always_ready` | Reported |
| F9 | Measured | Workload: most runs stay in one zone and Admin is never visited. Only S3 crosses zones before its target. | Per scenario, best local vs best deployable coordinated P1: S1 0.173 vs 0.179; S2 0.500 vs 0.472; S3 0.194 vs 0.157; S5 0.833 vs 0.167; S6 0.133 vs 0.233; S7 0.833 vs 0.833; S4 NA. The S6 rule (always-prepared receivers) costs 32.8 per bundle against 21.2 and returns −30.8 against −13.9. | Coordination is rarely needed in these recorded attacks. S6 is the only clear P1 gain, at 1.55× the cost. | None (data property) | Per-scenario tables in AUDIT.md | Reported; singleton scenarios stay separate |
| F10 | Confirmed (learning side) | CF branches that set a reserved receiver's proposal to ordinary are overwritten by the reservation, so the branch is a zero-effect intervention | Code: `learning.py` (`alt[i] = 0`) plus the reservation overwrite in `step` | Irrelevant for the 0-handoff policies of `7de818e22`. It matters in any pilot that reaches reservations. | To do only if a pilot ever runs: log overwritten branches, or branch on the executed action | — | Open (blocked) |
| F11 | Hypothesis → tested | "Halving the cost would make coordination learnable" | Earlier test, validated here by the ledger: preparation without a transfer is never profitable; the whole chain stays negative (−3.58 → −1.05 per use); the protocol's non-cost part is 7.2 below fixed lure_file | No | — | LEDGER.md | Rejected |
| F12 | Hypothesis → tested | "Learners never hand off because of exploration failure" | In 7de818e22 the learned selected (local) policies return −1.57 (MAPPO+CF) and −0.86 (IPPO) per bundle, mostly by spending less. That is above every rule here, above every deployable coordinated rule (−13.4 or less), and even above the non-deployable oracle bound (−3.64). | 0 handoffs is the reward optimum among the tested strategies, not an exploration failure | — | LEDGER.md, AUDIT.md §2–3 | Rejected (for this reward) |

## Stage 2: what was corrected, what was declared, what was refused

- **Corrected (W1):** the stale-lease lifecycle (F1). Default flags reproduce all 105 saved PC 1 audit trace lists
  bit-identically: 7 scenarios × 3 seeds × 5 rules (`ParentEquivalence`).
- **Declared alternatives:**
  - `auto_trap=False` (W2), so traps start only through a handoff.
  - `direct_redirect` (W3), the single-hop control.
  - Both are reported beside the parent; neither is called a fix.
- **Corrected coordinated rules** ([rules_v2.py](rules_v2.py)). Sources lure only while holding an ACK lease. Receivers prepare on a warning. Trap owners and collectors answer with a predictor's best response. Variants:
  - a fixed high_persona collector;
  - a lure-only trap;
  - always-prepared receivers (the timing control);
  - the same rules with messages off (the communication control; this removes the handshake too).
- **Matched capabilities:** every rule reads only the actor's own local row and endpoint packets.
  `local_bigram` / `coord:bigram` add next-command statistics from the fold's *training* runs only.
  `InformationBoundary` perturbs every session's current/future commands, positions, draws, target and eligibility and
  requires identical actions from all 15 rules.
- **Refused as fixes (per the review):**
  - a collector that reads the unseen command;
  - riskless holding;
  - halving the cost;
  - disabling local responses;
  - weakening IPPO;
  - privileged actor inputs.

  Two of these (the oracle collector and riskless decoys) appear only as labelled bounds.
- **Tests:** [test_world_v2.py](test_world_v2.py), 13 tests, pass on the development PC ([results/tests_dev.txt](results/tests_dev.txt)). They cover:
  - parent equivalence;
  - four lease fixtures;
  - the model-choice flags;
  - the information boundary and the training-only predictor;
  - a hand-calculated episode (price, engagement, new technique, exposure burn, goal rule);
  - the K conflict and unready high response;
  - the gate's dominance logic.

## Stage 3: audit and gate

[audit_v2.py](audit_v2.py) → [AUDIT.md](results/stage3/AUDIT.md). It ran 124,848 episodes: all 7 scenarios, seeds 10–12, the same draws for every policy, and 10 worlds. Outputs:

- endpoints, team return and non-cost return;
- the handoff funnel with denominators and outcomes;
- request-ticks without ACK by blocking reason;
- lease lifecycle;
- bounds and sensitivities;
- per-scenario tables.

**Best value of each endpoint, deployable worlds (identical in W0–W3 unless noted):**

| Endpoint | Best local control | Best coordinated rule (handoffs on) |
|---|---|---|
| E1 | local_greedy 3.58 (W2/W3) | coord:greedy 3.42 (W3) |
| P1 | fixed lure_credential 0.289 | coord:lure_file+always_ready 0.270 (cost 26.08) |
| Technique depth | fixed lure_file 3.72 | coord:lure_file 3.23 (W3) |
| Team return | fixed lure_file −5.47 | coord:lure_file −13.40 (W3) |
| Cost per engaged | fixed lure_credential 1.345 | ≥ 1.89 among rules that hand off |

The parent protocol in W2 reaches cost/engaged 1.30 and return −9.37, but it makes no handoffs at all: without auto-traps its chain never starts.

**Gate (declared before the full run; revision 1 recorded in config.json after it): FAIL under both definitions.**

- G1 (handoffs used) passes for every coordinated rule except the W2 protocol: 0.4–1.0 handoffs per bundle.
- Under revision 1, `coord:greedy` also passes G2 (handoffs lift it above the local frontier) and G3 (not dominated by
  any cheaper mixture of local controls) in W0, W1 and W3. It is an intermediate point: E1 3.42 with P1 0.207 in W3.
  No mixture of local rules reaches that point.
- **Every deployable rule fails G4.** Rules that hand off return 7.9 to 21 less than fixed lure_file (the W2
  protocol, which makes no handoffs, returns 3.9 less), so both learners are expected to converge to local play. That
  is exactly what `7de818e22` shows: its learned local policies return even more than fixed lure_file.
- Non-deployable bound: with the oracle collector in the single-hop world, `coord:lure_file` passes all four criteria:

  | Bound world | E1 | P1 | Depth | Return |
  |---|---:|---:|---:|---:|
  | Oracle collector (single-hop) | 4.85 | 0.393 | 4.70 | −3.64 |
  | Riskless decoys (`S3_failed_zero`) | 3.58 | 0.396 | 3.86 | −9.00 |

  With riskless decoys it still fails G4.

### Exact blocker

A diverted attacker must be served by a decoy that chooses its response before it sees the command.

- With every deployable response choice tested, about half of the decoy commands fail.
- 74% of admitted attackers are then exposed in the collector (−5 each, and the session is burned).
- Each diversion also carries the preparation and hosting price.

As a result, no deployable coordinated rule beats the best local control on any endpoint, and all of them lose at least 7.9 team-return points per bundle to fixed lure_file. Removing the exposure risk alone is not enough at the declared prices. Only current-command knowledge at the collector, which is excluded, turns coordination into the reward-best policy.

## What is fixed, what supports coordination, what is uncertain

- **Fixed and tested:**
  - the lease lifecycle (F1);
  - the claim checks and reward ledger;
  - the declared-world switches;
  - an information-boundary test for all audit rules;
  - an audit with the funnel, no-ACK reasons and a cost frontier.
- **Evidence for useful coordination:** none that is deployable and reward-aligned. The only positive signals are:
  - an intermediate E1–P1 point (W3 coord:greedy), which is lower on every single endpoint than the best local control, costs 1.85× fixed lure_file and has far lower return;
  - an S6-only P1 gain (0.233 against 0.133) at 1.55× the cost of the best local P1 and a return of −30.8 against −13.9;
  - the non-deployable oracle bound.
- **Uncertain:**
  1. These rules are not optimal policies. A learner could find a better coordinated strategy. However, the learners of `7de818e22` optimised the same reward and chose none, and the reward gap is large.
  2. Development data only: seeds 10–12, reused draws, and singleton scenarios S4, S5 and S7.
  3. The scoring table, prices and exposure rates are synthetic. Sensitivity covered only the failed-decoy scale and network speed; beta, preparation time, trap lifetime and K were not swept.
  4. The bigram predictor is not the encoders. Encoders were not compared on a common history set.
  5. The PC 1 replication of this audit is pending.

**Is the full experiment ready? No.** The paste's own stop rule applies: useful coordination remains unproven, so the
expensive final pipeline is stopped. A 12-combination run on this world would compare learners on local response
selection, not on coordination.

**Substantive choices for the owner (not made here):**

- (A) Record this as a negative result and keep the thesis claims on the existing confirmed results.
- (B) Declare and justify a new capability available to both learners. One example is a high-interaction collector that answers after receiving each command, at a declared higher hosting price. Then repeat Stage 3. This is a new task, not a correction.
- (C) Run the learner comparison anyway, explicitly as local response selection. This is not recommended under the stop rule.
