# Role-separated CAM-LDS pilot using the original v1 learning components

**Current version: 0.2.** Original version 0.1 audit artifacts stay unchanged in
`results/` (commit `d3069c17f`). New output is isolated in `results_v0_2/`.
The original audit failed S3; no original full training was performed.
Read [S3_FIX_REVIEW.md](S3_FIX_REVIEW.md) and
[saved trace accounting](analysis_v0_2/TRACE_ACCOUNTING.md) for the measured failure
and changes. The original gate thresholds and eight references are unchanged.

Status: implementation and static review only on the development PC. **All selftests,
numerical smoke tests, rule evaluations, training and replay verification run on PC2.**
There is no local runtime PASS or measured runtime claim.

## What coordination means here

This is a custom defensive honeynet simulation. A source honeypot can create a
temporary trap. To reach a maintained collection server, a **different zone's agent**
must prepare the receiving service while the source supplies a lure. A delayed,
endpoint-local request identifies the required receiving role. Successful handoff
changes the actual execution location of the next recorded command. A route drawn
on a graph alone does not count as handoff.

Collection cannot be entered by one agent acting alone, a warning alone, a
receiver alone, or a disabled handoff. Production engagement is still possible
without collection. Thus the dependency is structural for collection, while its
importance for E1, P1, depth and efficiency is an **empirical acceptance gate**.
The rule audit must establish that benefit before any full training starts.
Independent learners can also learn coordinated behavior; the dependency does
not guarantee a centralized critic wins.

## Paper provenance and adaptation boundaries

- AARF, *Mathematics* 12(10), 1508 (2024),
  [paper](https://doi.org/10.3390/math12101508): inspiration for warning/trapping/
  countering roles. This pilot substitutes **safe collection** for countering.
  It contains no counterattack implementation. AARF's HMM chains and DQN/DVLS
  algorithm are not reproduced.
- [CAGE Challenge 4 paper (AAAI 2025)](https://ojs.aaai.org/index.php/AAAI/article/download/35158/37313): inspiration
  for segmented local defenders, mission constraints and action preparation time.
  This is not the CAGE simulator or a reproduction of its results.
- The supplied `camlds_aarf_network_explanation.md` motivates a larger network.
  Our `topology.json` is an explicit **synthetic** 29-node graph: six gateways,
  sixteen production hosts, seven role honeypots and sixty directed physical
  links. Original CAM-LDS machine identities are not available here. Within-zone
  host placement is a deterministic hash, not a recovered deployment topology.

Four controlled zones remain **DMZ, LAN, User and Admin**. Internet and Firewall
are uncontrolled gateways. Handoff authorization is restricted by the separate
role edges in `world.py`; physical reachability alone is insufficient.

## Information and algorithm contract

| Arm | Actor information | Critic information | Actor credit |
|---|---|---|---|
| v1_MAPPO | Own local observations/history | Joint current simulator state + own history + agent ID | Original GAE |
| v1_IPPO | Identical local information | Own local observations/history only | Original GAE |
| v1_MAPPO_CF | Same as MAPPO | Same as MAPPO | Counterfactual difference |
| v1_IPPO_CF | Same as IPPO | Same as IPPO | Counterfactual difference |

**MAPPO does receive privileged global information in its training critic.**
Neither actor receives hidden target, exposure state, goal progress, another
zone's private logs, the upcoming recorded command or random uniforms.
The central critic receives current hidden exposure, goal progress, target and
joint endpoint state. It does not receive future command labels or uniforms.

As requested, all arms reuse `EEMARL v.1/eemarl/fusion/gmu.py`'s `GatedActor`,
`trainer.M.Critic`, `ValueNorm`, `compute_gae`, `clipped_policy_loss`, and
`trainer.update_value_scale`, with original PPO settings. The actor has six
outputs; no new message head is introduced. One actor, critic, optimizer pair
and value normalizer are **shared across the four agents**, as in v1.
Therefore this IPPO is **parameter-shared IPPO with local endpoint observations**,
not the later four-network fully independent IPPO baseline.

This reuses v1 learning components, not the entire old experiment unchanged:

- The environment, role meanings of observation slots, two-stream rollout source,
  training length and MAPPO input width change. Shared team reward is identical
  between learners, with the declared new goal-loss penalty below.
- Each zone's encoder history now contains only commands already observed **at
  that zone**, kept separately for each stream and averaged across its local
  streams. The old shared episode history and 20% borrowed-history augmentation
  are not used. No encoder gradients or hidden states move between zones.
- The original frozen encoder's reliability calibration is retained, but its
  calibration is not presumed valid on these fragmented histories.
- Delayed endpoint request notifications are explicit communication available to
  **both** learners. They carry a role request, not a sender's private history.
  They are generated by the environment after an observed engagement and can
  be disabled for intervention. Communication bandwidth/cost is not modeled.

Local inputs: agent ID; last own sighting, labels, executed response and engagement;
own incoming request type; own trap status and collector occupancy; elapsed tick;
own past-only 64-dimensional encoder embedding and recent prediction quality.
The input tensor shape is unchanged from v1's actor. IPPO advantages/targets use
the local critic, never the central critic. Shared team reward and shared batch
normalization follow v1. CF is an additional training intervention, not an IPPO
or MAPPO definition: **IPPO_CF is not an unaugmented independent-learning claim**.

## Physical and workload rules

1. Two different CAM-LDS training/validation traces advance concurrently. Both
   start at zero or with a two-tick offset in evaluation. At most one recorded
   command per active stream executes per joint tick.
2. **K=2**, inherited from v1, is the common high-service capacity. Two endpoints
   can prepare simultaneously. Capacity is applied before execution using a
   rotating order independent of future goals/commands. All arms share it.
3. High response must remain the same for a full preparation tick before ready.
   A cold high service is charged its high cost but serves the original low
   response on that tick. This makes preparation a real decision.
4. `high_environment` (2), when ready and successful in DMZ/LAN/User, creates a
   six-command temporary trap. A successful low warning or lure can create a
   three-tick receiving request. In version 0.2, a confirmed trap also creates a
   collection offer immediately; an in-trap lure attempt can refresh it even if
   that payload fails to engage. Closed/expired trap offers are withdrawn.
   These control notifications are visible only at the next decision, not earlier.
   Actual handoff additionally requires the source
   to execute `lure_credential`/`lure_file` (3/4) and the authorized receiver to
   be ready. Destinations use a static run-ID routing rule, not future positions.
5. Trap receivers use response 2; collection receivers in LAN/Admin use
   `high_persona` (5). A collection server must keep response 5 ready each tick;
   losing its slot releases the session back to the recorded production path.
6. A collection server is assumed to emulate the best compatible service among
   original responses 1..5. This is an explicit **full-image decoy assumption**,
   not a measured CAM-LDS capability. Exposure, efficacy and base tactic payoffs
   remain the original model. Role/preparation times and this emulation assumption
   require future sensitivity checks before real-world claims.
7. Every executed command is tagged with native and actual execution nodes and
   a physical route. No extra command, technique, engagement or depth is awarded
   for preparation, alerts, routing hops or a handoff itself. Burned sessions
   cannot re-engage. Goal success is evaluated at the real production target;
   a command safely executing in a virtual decoy is not target execution.
8. These are recorded playbook replays, not adaptive adversaries. Attacker labels
   are assumed recoverable from local logs even if engagement fails. Unknown
   recorded zones remain uncontrolled; they are never indexed as Admin.

## Reward, metrics and CF

Team reward per joint tick: original engagement + original configured unique
technique bonus - original exposure penalty - executed response costs + original
chain bonus for an engaged transfer - **5 once per newly lost eligible stream**.
All arms use exactly this reward, world, capacity and on-policy budget. This is
not the original v1 reward verbatim: the goal-loss penalty is added explicitly.

- E1: engaged recorded commands per stream.
- Depth: distinct engaged technique labels per stream, not network hops.
- P1: protected eligible streams / eligible streams after episode completion.
- Joint protection: all eligible streams protected in the bundle; secondary only.
- Actual cost: summed executed-response costs per bundle, including preparation.
- Primary efficiency: aggregate cost / aggregate engaged commands. For the
  all-zero engagement diagnostic only, the denominator is floored at one to avoid
  an undefined display. Acceptance controls must demonstrate positive engagement.

CF clones the same current state and pre-drawn uniforms, replacing one agent's
proposed response with ordinary (0). The actor signal is
`r - r_cf + gamma * ((1-done)*V(next) - (1-done_cf)*V(next_cf))`.
The critic still learns ordinary team-return GAE targets. This is **one-step
bootstrapped CF**, not COMA, a long-horizon counterfactual rollout, or a communication
algorithm. Proposed actions, not capacity-modified executed actions, enter PPO.
Four extra simulator steps per joint tick are counted separately. Equal on-policy
budget does not imply equal simulator compute or wall-clock time.

## Mandatory gate before training

Selftests -> original encoder preflight -> device smoke/resume/full replay ->
exact reproduction of the original 1,080 audit episodes -> matched new rule audit
-> full audit replay -> unchanged coordination gate -> full training.

Before those stages, a standard-library-only accounting script checks the original
60 compressed artifacts against their saved hashes and verifies all tick ledgers.
Legacy replay then numerically verifies them on PC2 using an explicit audit-only
old-offer/controller mode. This never overwrites original results. Training and
all gate controls use the corrected control plane; legacy modes are diagnostics.

On **each fold**, the distributed endpoint protocol must beat **each** of:
every fixed response 1..5, local greedy, the same protocol without physical
handoffs, and the same protocol without endpoint requests. Predeclared margins:
E1 >= +0.5, P1 >= +0.03, depth >= +0.5 and cost/engaged at least 5% lower.
Protocol collection must be positive and disabled-handoff collection zero.
Actual total cost is also reported; the gate does not claim lower absolute cost.
The zero-response rule is reported as a diagnostic but excluded from the
efficiency gate: its response cost is identically zero, so it cannot be beaten
on cost alone while providing an active service.

These are operational feasibility thresholds, not hypothesis tests or proof
against every possible uncoordinated policy. **If any gate fails, training is
skipped, AUDIT.md explains the failure, and the audit can still be auto-pushed.**
Do not relax the gate silently or label the world coordination-dependent for
all metrics when it fails. A redesign can be versioned and audited separately.

The corrected protocol sleeps when it has no local sighting, live service or
incoming request. In a trap, it selects credential/file lure from **previous local
labels only**, using unchanged published-project payoff compatibility and equal
lure costs. No next-label, goal, exposure or global occupancy information is used.
Matched no-handoff/no-request controls get the same controller changes. Additional
idle fixed-low/greedy controls and offer/controller ablations are reported beside
the eight unchanged acceptance references; they do not replace stronger controls.

## Twenty-four cells and saved artifacts

Four arms x S2/S3 x encoder/policy seeds 0,1,2 = **24 cells**. Each gets 524,288
on-policy joint ticks (64 environments x 64 rollout x 128 updates), at most twice
that many executed commands. CF arms additionally get 2,097,152 branch steps.
V1 optimizer/hyperparameters remain unchanged. This is a small exploratory pilot,
not evidence of convergence or statistical superiority.

Original encoders must already exist on PC2. Preflight searches these record roots
under `EEMARL v.1/results_standalone/`:

- `exploration_pilot/encoders/allpos/<S2-or-S3>/s<seed>/`
- `goal_loss_transfer/encoders/allpos/<S2-or-S3>/s<seed>/`
- `encoders/allpos/<S2-or-S3>/s<seed>/`

Records must point to the matching original `encoder.pt` and `train_result.json`.
The original registry checks hashes, execution/training identity and validation
BCE. Missing or mismatched artifacts stop preflight with the searched paths.
No encoder is retrained, silently substituted or downloaded by this pipeline.

Training draws use only the fold's train runs. Selection uses all unordered pairs
of validation runs with three start offsets and two repeats. Report uses four
fresh repeats with separate draw keys. The same draw schedule is paired across
arms. These are reused validation attacks, **not unseen held-out evidence**;
training uses the same source generator/seeds, while actual trajectories and
the number of episode resets can change with learned actions.
repeated draws are not independent attackers. No test run is opened.

Checkpoint selection: highest validation **E1**, then P1, then earliest check.
Update zero is logged but cannot be selected. Initial, final and selected policies
are all saved and reported separately. Thus a shared initialization cannot silently
replace training as happened in the earlier CAGE pilot.

`results_v0_2/` contains audit/verification records, manifest, all curves and PPO/response
diagnostics, per-cell JSON, compressed full tick traces, selected/initial/final
actor+critic weights with ValueNorm, and matched rule comparisons on fresh report
draws. Normal, notifications-off and handoffs-off replay rows are separate.
Full verification recomputes every tick and exact saved row, hashes, summaries,
budgets and encoder identity. The first differing field is named on failure;
there is no tolerance that turns a failed replay into a pass.

Local resumable optimizer/environment/RNG snapshots (`resume.pt`) remain on PC2;
they are excluded from Git. Reported policy weights **are included** in Git by
the local ignore exceptions. Existing encoder weights are referenced by hash,
not duplicated or removed. Nothing deletes old experiments or backups.

## Run on PC2

From the repository root after pulling:

```powershell
& '.\EEMARL v3\aarf_v1_pilot\Run-PC2.ps1' -Workers 4 -Device cuda -PushResults
```

Use `-Python 'C:\path\to\python.exe'` if automatic environment discovery differs.
If interrupted, run the same command: complete cells are validated/skipped and
unfinished cells resume from the last saved eight-update checkpoint. Code,
encoder and execution-stack changes reject old resumes rather than mix results.
Progress prints every 60 seconds. No precise runtime estimate is available yet.
`-PushResults` scopes its commit to this folder, then merges and pushes `main`.
A merge/push failure keeps local results and commits intact.
