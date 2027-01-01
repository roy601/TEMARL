# Correction checklist with status (camlds_coordination_v2, 2027-01-01)

This is the status of the reviewed checklist ([original](reviewed_documents/ENV_CORRECTION_CHECKLIST.md)) after this
version's work.

| Mark | Meaning |
|---|---|
| `[x]` | Done, with evidence in this folder (development PC, CPU) |
| `[~]` | Partly done |
| `[ ]` | Not done |
| `[blocked]` | Not started because the Stage 3 gate failed ([STOP.json](results/stage3/STOP.json)) |

"PC 1" marks work that is ready for validation and has not been run there.

## 2. Preserve the experiment (P0)

- [x] Exact parent identified: `7de818e22`, study identity `c6612e65…`. Initial, final and selected weights and the 63 encoders are untouched.
- [x] The parent stays labelled exploratory scenario-holdout diagnosis.
- [x] New version and output directory: this folder, with its own [config.json](config.json) and `version`.
  - [~] The parent is recorded in config.json.
  - [ ] The machine-readable change log of parent file hashes is still to add (see README, "Identity").
- [x] Report changes are kept apart from scientific changes. No historical file was edited, and parent tables are regenerated only as checks.
- [ ] PC 1 artifact backup outside Git, and clean-checkout retrieval of weights. Owner action.
- [blocked] Crash-safe checkpoint generations. Needed only for Stage 4/5 training. Design requirements are in [MANIFEST_12.json](MANIFEST_12.json).
- [x] Identity checks were not disabled. `ParentEquivalence` requires bit-identical traces under default flags.

## 3. Task and metrics (P0)

- [x] E1, depth (distinct labels), P1 and cost are re-implemented independently in [verify_baseline.py](verify_baseline.py) and match all saved summaries.
- [x] Eligible counts per scenario are kept (audit `per_scenario`). S4 P1 stays NA in every table.
- [~] Protected semantics for trace end, exposure, goal termination and in-flight commands are measured in the audit funnel (in-flight goal losses and exposures). A formal truth table is still to write.
- [ ] Choose technique breadth versus penetration depth; protected dwell time. Owner decision (not needed for the stop).
- [~] Operational objective. The audit reports each endpoint separately, the team return (the learners' objective) and a cost frontier. No new objective was invented.
- [x] No metric was inflated by forcing handoffs or collection.

## 4. Workload and split (P0)

- [x] Folds are disjoint. The bigram predictor uses training runs only (`test_bigram_fitted_on_training_runs_only`).
- [~] Overlap and concurrency: request-ticks, K denials and per-scenario single-zone evidence are in AUDIT.md and FINDINGS F9. Same-zone overlap durations are not tabulated.
- [ ] Training-run frequency and validation-composition sensitivity.
- [ ] In-distribution diagnostic beside the scenario holdout (learning side; blocked with Stage 4).
- [x] Singleton scenarios (S4, S5, S7) are reported separately per scenario.
- [x] Reuse is declared: all Stage 3 evidence is on development bundles already used for design.

## 5. Topology (P0)

- [x] It is stated that native movement is replayed, not routed by the graph (FINDINGS F7).
- [~] In-flight semantics are measured: commands continue at the source, 16% of follows lose the goal in flight (W3). Faster transport (4 edges/tick) changes little. An alternative "wait" semantics is not implemented.
- [x] Invalid pending transfers and leases after stage change, trap expiry or exposure are covered by the lease fixtures (F1). Transfers themselves already clear on burn, done or dead end in the parent.
- [~] Topology tested with policies that actually transfer: 0.4–1.0 handoffs per bundle. Dead-end causes are counted (route blocked, route wait, lease invalid, receiver not serving, not ready, busy). Link-capacity stress was not swept.
- [ ] Hash-based receiver and host assignment justification; opaque run-ID perturbation test.

## 6. Service capability versus handshake (P0)

- [x] Full funnel with denominators and outcomes (AUDIT §4): lure-engaged production command → follow → admission → trap/collection outcome → goal.
- [x] No-ACK causes (AUDIT §5): not preparing, not ready yet, denied by K, other high service, reserved, busy, K full.
- [x] Lease cancellation audit and fix (F1, F2).
- [x] Fixed-collector, receiver-history and training-bigram collector responses were compared with identical capability. Sender-context responses were not re-tested; the earlier `role_network_service` study found them worse.
- [x] Message-permission control: messages off removes the handshake. It is labelled as such and is not called an information test.
- [x] Direct redirect versus the 2-role chain (W3 versus W1/W2). Both fail the gate.
- [ ] Configurable-service admission at equal hosting cost and K. Partly covered, since collectors may change response after admission. A non-NEED admission service is not implemented.

## 7. Cost, exposure and reward (P0)

- [x] Full reward ledger, reconciled per tick over 17,748 saved episodes ([LEDGER.md](results/stage1/LEDGER.md)).
- [x] No double exposure charge: at most one exposure per command and per stream (ledger physics check).
- [x] Production versus decoy asymmetry tested: failed-decoy scale 1.0 / 0.5 / 0 (S3_*), plus the S2 riskless world.
- [x] The earlier cost-reweighting analysis was validated by the ledger before citing it (FINDINGS F11).
- [~] Sensitivity sweep: failed scale and network speed only. Beta, preparation time, trap lifetime and K are not swept.
- [ ] External calibration of prices and exposure (none available).

## 8. Observability and prediction (P0/P1)

- [x] All audit rules read only actor-available fields. `InformationBoundary` perturbs current and future commands, positions, draws, target and eligibility.
- [ ] Field-level provenance table for actor, critic, reward and retrospective fields (learning side).
- [ ] Encoders on a common history set; noisy-label tests (learning side; blocked with Stage 4).

## 9. Credit assignment and learning (P1)

- [blocked] Every item: CF component logs, overwritten-branch audit (F10 found the mechanism in code), bootstrap error, greedy versus sampled mechanism use, BC initialisation, plain MAPPO ablation.
  - Reason: Stage 3 found no deployable coordinated behaviour that is worth learning under the declared reward.

## 10. Selection and reporting (P1)

- [x] Unfavourable comparisons are preserved. The strongest local control is made stronger by adding fixed lure_credential and local_bigram.
- [x] Raw cost and cost/engaged are reported together. Macro means are declared.
- [x] Sensitivity replays are kept apart from retraining.
- [blocked] A frozen selection rule for a new run (MANIFEST_12.json lists the requirement).

## 11. Minimal ordered next experiment

1. [x] No-training funnel audit on all rule traces.
2. [x] Tiny deterministic fixtures: hand reward, K conflict, unready high response, exposure burn, lease lifecycle. Successful, harmful and unnecessary handoffs appear in the audit funnel rather than as hand-built single cases.
3. [x] Same-draw interventions, one mechanism at a time: W1 lease fix, W2 no auto-trap, W3 direct redirect, collector variants, timing control, messages off, handoffs off.
4. [x] **Decision gate → FAIL; the chain is not useful in this workload** (FINDINGS, "Exact blocker").
5. [blocked] Small matched learning pilot.
6. [blocked] Eight- or twelve-combination run.

## 12. Acceptance before the next expensive sweep

- [~] Explicit specifications and fixtures for topology, service, eligibility, timing and exposure. Partly done; see above.
- [ ] **At least one useful coordinated behaviour executable from permitted observations: NOT MET.**
- [ ] **Benefit survives an equal-cost comparison with strong local controls: NOT MET.** W3 `coord:greedy` is non-dominated but worse on every single endpoint.
- [ ] **Reward decomposition explains why a transfer is worth learning: NOT MET.** The ledger shows the reverse.
- [x] Both learners observe the same local state; no hidden teacher.
- [blocked] CF overwrite and delayed-benefit checks, common-history prediction, frozen selection, crash-safe resume.
- [x] Remaining assumptions are listed in FINDINGS and the design mapping. None is attributed to AARF or CAGE beyond what they support.
