# Correction checklist with status (camlds_coordination_v3, 2027-01-02)

This updates [the v2 status](../camlds_coordination_v2/CHECKLIST.md) of the reviewed checklist
([original](../camlds_coordination_v2/reviewed_documents/ENV_CORRECTION_CHECKLIST.md)). The v2 file is unchanged.

| Mark | Meaning |
|---|---|
| `[x]` | Done, with evidence in this folder (development PC, CPU) |
| `[~]` | Partly done |
| `[ ]` | Not done |
| `[gate]` | Implemented and tested, but not run scientifically because the frozen gate failed ([STOP.json](results/dev/audit/STOP.json)) |

"PC 1" marks work that is ready for validation and has not been run there: every audit result below.

## Items that were missing after v2 (the reviewed gaps)

- [x] **Stale-at-birth ACK.** Fixed with explicit cancellation semantics (`ack_fresh`, reasons logged) and tested on
  fixtures, a no-future perturbation and real episodes of every coordinated rule (FINDINGS F1). The v2 lease cleanup is kept.
- [x] **Bounded multi-service collector.** It is implemented with the deployment decision separate from request handling.
  - There is a small catalogue with primary-module fallback.
  - The handler reads only request text: no max, no labels, no targets, no draws.
  - K, price and hosting are the same under every policy.
  - The same capability is available to local and coordinated rules ([SERVICE_PROFILES.md](SERVICE_PROFILES.md)).
- [x] **Plain MAPPO.** It is built as a separate arm with zero CF branches. The `central` and `cf` flags are separated
  ([learners_v3.py](learners_v3.py)).
- [x] **Automatic conditional three-arm pilot.** Runner built: tests → audit → full replay → gate → pilot only on
  PASS → full pilot replay ([run_v3.py](run_v3.py), [Run-PC1.ps1](Run-PC1.ps1)).
  - [gate] It did not start.
- [ ] **PC 1 validation.** Ready: one command; verification-controlled push.
- [x] **Claim wording.** v2's "exploration failure নয়" (not an exploration failure) is marked unproven, and "no
  coordination benefit" is narrowed (FINDINGS, "What these results do and do not show").
- [x] **The seven v2 PASS checks** are described as replication only. The old gate FAIL is not presented as this
  version's result.

## 2. Preserve the experiment

- [x] The baseline is preserved. v2 and all parents are imported read-only and never edited.
- [x] New version folder and outputs: `results/dev`, `results/pc1`.
- [x] Compatibility mode reproduces the saved baseline:
  - all flags off give the 105 saved parent trace lists;
  - the v2 flags reproduce the v2 audit digests;
  - v2 rule names give v2 actions exactly.
- [x] Identity checks: spec lock, services identity, code identity (line-ending independent), cell identity and
  checkpoint integrity.
- [x] **Checkpoints and resume:**
  - integrity-checked resume;
  - an interrupted and resumed cell is bit-identical to an uninterrupted one (test);
  - corrupted checkpoints and artifacts are rejected (test).
- [ ] PC 1 artifact backup outside Git (owner action).

## 3. Task and metrics

- [x] Focal and bundle scopes are both reported:
  - E1, eligible P1, depth and exposure;
  - joint protection;
  - cost per bundle and cost per engaged command;
  - team return, productive collection and dwell.
- [x] The reward components (engaged, new technique, exposure, chain, goal loss, cost) reconcile exactly with the return
  in every episode.
- [x] Eligible denominators are kept. S4 P1 stays NA.
- [ ] Technique breadth against penetration depth; protected dwell objective (owner decision).

## 4–5. Workload, split, topology

- [x] Bigram statistics use training runs only (test).
- [x] Transport is tested:
  - goal commands are lost at the source during transit;
  - admission happens only at the end of an in-flight transfer;
  - competing arrivals get one collector;
  - a slow-network sensitivity (1 edge per tick) is run.
- [ ] Hash-based receiver assignment justification; training-frequency sensitivity.

## 6. Service capability and handshake

- [x] Funnel with denominators: requests → prepared → ACK → lured → admitted → protected.
  - The first failure of every request instance is recorded.
  - No-ACK reasons are recorded per request-tick.
  - Dead-end causes and profile handling (supported / fallback / unready) are counted.
- [x] Configurable-service admission: a profile is admitted as a collector at equal hosting price and K.
- [x] A reservation keeps the acknowledged profile (test).
- [x] Matching no-handoff twins and labelled messages-off (handshake) controls.

## 7. Cost, exposure, reward

- [x] **Cost reconciliation per tick:** executed prices plus the hosting floor of residents (test on real episodes).
- [x] **Exposure accounting:**
  - an exposed lure starts no transfer and releases its lease;
  - a burned session never engages again;
  - failed-decoy exposure inside collectors is reported.
- [x] **Predeclared sensitivities:** failed-decoy scale 0.5 / 1.5, preparation 2 ticks, coverage narrow / wide,
  one edge per tick.
- [ ] External calibration of prices and exposure (none available).

## 8. Observability

- [x] The information boundary is tested by perturbing current and future commands, request classes, labels,
  positions, targets, eligibility and draws. Actor rows and every rule's actions are unchanged.
- [x] IPPO reads no global state (test). Only the MAPPO critics read the declared global state.

## 9. Credit assignment and learning

- [x] Plain MAPPO, MAPPO_CF and IPPO:
  - identical actor architecture and initial weights, and identical MAPPO critics;
  - the same reward, budget, splits, seeds and selection.
- [x] CF accounting:
  - branch count (MAPPO_CF only);
  - reservation-overwritten alternatives flagged, with exactly zero credit for an identical executed action;
  - clone preserves state and draws.
- [x] IPPO update isolation: other agents' weights, optimizers, value norms and RNGs are unchanged (test).
- [gate] Scientific training. The 12-combination experiment was not launched.

## 10. Selection and reporting

- [x] The frozen specification was written before outcomes. The disclosure of earlier smoke runs is inside it.
- [x] The v2 margins are retained. The only change is that the frontier includes the same bounded collector.
- [x] Sensitivities and the bound are reported separately and cannot pass.
- [x] The pilot selection rule is frozen: validation bundles only; E1, then P1, then the earliest update.

## 12. Acceptance before the next expensive sweep

- [ ] **A useful coordinated behaviour executable from permitted observations that passes the frozen gate: NOT MET**
  (FINDINGS F3, F4).
- [x] Both learners observe the same local state; no hidden teacher.
- [x] Crash-safe resume, frozen selection, CF overwrite checks.
