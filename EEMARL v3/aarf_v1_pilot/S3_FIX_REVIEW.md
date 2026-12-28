# S3 trace diagnosis and version 0.2 changes

## Evidence actually inspected

Pulled `d3069c17f`, the completed **v0.1** feasibility audit. Offline accounting
read all 60 saved compressed files / 1,080 episodes, checked their saved hashes,
tick trace digests, command/engagement counts and response-cost ledgers. The original
PC2 full replay proof was present and passed. This is saved-data analysis, **not a
new local simulator run**. See `analysis_v0_2/TRACE_ACCOUNTING.md` and its JSON for
per-seed counts, exact example locations and source hashes.

The original S3 gate correctly failed. Against local greedy, E1 gain was only
0.4907, below 0.5; cost/engaged improved only about 0.45%, below 5%. Against fixed
low, depth gain was 0.3333, below 0.5. Cost/engaged also lost to several fixed
rules. Being close on E1 does not excuse the other failures.

## Findings and actual fixes

| Finding | Original S3 trace evidence | Version 0.2 change |
|---|---|---|
| Paid response with no local demand | 290.2 / 899.7 total cost (32.3%) was incurred when a zone had no preceding-tick sighting, own live trap/collection or incoming request | Protocol uses ordinary/off (0) when locally idle. Executed response 0 still has its original weaker efficacy, not a free high service |
| Trapped sessions did not advertise a receiver | 281 / 380 live-trap ticks (73.9%) had no collection offer; including the expiry interval, 301 / 416 trap-state ticks lacked an offer | Confirmed trap establishment or accepted trap handoff posts an offer for the next decision. A lure attempt from an existing trap can refresh it without requiring another payload engagement |
| Stale offers consumed capacity | S3 seed 1, episode 8, runs `1_autostart_localaccount` / `6_macro_binary`: tick 12 already has an expired User trap; tick 14 proposes `[1,5,2,5]`, executes `[1,0,2,5]`. The old Admin request competed with the live LAN collector, which lost its slot and then protection | Withdraw expired/closed virtual-session offers before the next actor observation. Do not raise K or favor a learner in arbitration |
| Trap controller always chose credential lure | 270 / 332 non-transfer trap lure commands did not engage. These failures include compatibility and random effects, so counts alone do not prove another lure succeeds | Choose between equally priced credential/file lure using only the **previous local labels**, never the current unseen command. Verify effect through a separate controller ablation |

First missing-offer case: `results/audit_rows/S3/s0/protocol.json.gz`, episode 0,
tick 6. The DMZ trap is established, but no collection request exists. Subsequent
failed lure payloads suppress the old control-plane notification. A captured
session is already known locally; preparing a receiver should not require a
second successful payload.

There were 289 cold high deployments, costing 144.5 (16.1% of total S3 cost).
This is a descriptive category, not 144.5 of guaranteed removable waste. Some
preparation is necessary, and categories overlap. **Preparation duration and
full cold-service cost are retained.** Quicker valid offers and stale-offer cleanup
are intended to reduce late or useless preparation, not make service instantaneous.

Another limitation remains: 180 commands occurred after exposure, and 66.5 of
service cost was incurred in ticks where all commands at a served zone belonged
to already exposed sessions. Exposure is hidden from actors. We do **not** turn
services off using that privileged flag. Partial observability, future movement,
early exposure and ordinary capacity competition can still limit performance.

These engineering findings do not establish new performance numbers. Actual
E1/P1/depth/efficiency changes must be measured by PC2 ablations and replay.

## Fairness and scope

- K remains 2; rotating arbitration, role graph, preparation time, six-command
  trap duration, request TTL, full-image collection assumption, payoffs, exposure,
  response prices, reward and training budget are unchanged.
- All four learners use the same corrected environment. Only the intended
  MAPPO/global-critic vs IPPO/local-critic and CF/non-CF differences remain.
- No actor receives future commands/zones, target flags, hidden exposure or peer
  private logs. Request timing changes are explicit past-event notifications.
  Receiver readiness and source lure are still required for actual handoff.
- The protocol and both matched no-handoff/no-request interventions receive the
  same sleeping and lure-choice changes. Baseline prices are not changed.
- The **eight original gate references and four numeric margins are unchanged**.
  Regression tests pin both. Added idle controls and legacy/controller ablations
  are diagnostics, not replacements for any gate control.
- Existing v1 actor/critic/PPO classes, shared parameters and trained encoders
  remain in use. No new encoder training, warm-start or reward tuning is added.

## Critical checks included in the PC2 pipeline

1. Read-only original trace integrity/accounting; frozen evidence identity is pinned
   using canonical JSON digests so Windows line endings do not create false errors.
2. Updated selftests: immediate observed-capture offer, failed-payload refresh,
   delayed receiver readiness, received-trap notification, expiry/closure cancellation,
   preservation of a live collector under K=2, local-only lure choice, sleeping,
   future-zone isolation, and unchanged gate boundaries. Original tests remain.
3. Four-arm device smoke and exact interrupted/resumed tensor, curve and replay checks.
4. **Exact original 1,080-episode replay**, using explicit legacy controller/offer
   behavior and original encoder hashes. Any mismatch stops the run before the new
   audit. Original results are never replaced with corrected-world numbers.
5. New audit: 15 rules x two folds x three seeds x 18 bundles = **1,620 episodes**;
   then exact full replay. Fresh reporting draws remain separate from selection.
6. The original gate. Failure stops full training and preserves/pushes the verified
   negative audit; success unlocks the same 24-cell plan.
7. If trained, full cell replay, original/selected/final policy comparisons and
   weights/hashes are verified before publishing.

Additional rule meanings:

| Diagnostic | Controller | Offer semantics |
|---|---|---|
| legacy_protocol | Original always-paid fallback, fixed credential lure | Original payload-gated offers |
| protocol_legacy_offers | New sleeping + past-label lure selection | Original payload-gated offers |
| protocol_idle_only | Sleeping + fixed credential lure | Corrected offers |
| protocol | Sleeping + past-label lure selection | Corrected offers |
| idle_fixed_1 / idle_local_greedy | Baseline responds only after local sighting | Corrected offers |

Compare these as matched whole-episode interventions, not summed tick-level P1
effects. Independent improvements can interact; none is claimed additive.

## Preservation and execution status

Original `results/` files stay unchanged. New runtime output is in
`results_v0_2/`; the manifest rejects incompatible cells/resumes. Selected,
initial and final policy weights are Git-included there; large optimizer resume
snapshots stay local. Errors are saved as `LAST_ERROR.txt`; selftest output as
`SELFTEST_OUTPUT.txt`. Existing experiments and backups are not moved or deleted.

Only saved-data accounting and static syntax/source review were run on the
development PC. **New selftests, legacy replay, audit and training await PC2.**
No claim is made that the new gate already passes or that MAPPO wins.
