# Four-zone CasinoLimit synthetic mission environment

This is a development environment and rule audit. It introduces an artificial protected Admin asset and executes decoy handoffs inside the simulator. It supplies a testing ground for later MAPPO and fully independent IPPO experiments. There is no neural training, model checkpoint, or MAPPO/IPPO result in this folder.

## Data and topology

- Source is `casinolimit_real/out/steps.jsonl`, with the existing deterministic `casinolimit_encoder/cl_split.py` split. Both files are read only. The manifest hashes both files and the numerical audit code.
- Three distinct recorded attackers start simultaneously at tick zero. Every live stream consumes exactly one recorded command per tick. Command technique sets retain their original order. Techniques contribute to depth after engagement.
- Four fixed honeypots belong to DMZ, LAN, User, and Admin. Each agent controls exactly one response at each tick.
- CasinoLimit machines are start, bastion, meet, and intranet. Their corresponding zone vocabulary is DMZ, LAN, User, and Admin. The new synthetic mission reroutes command processing according to mission state. It does **not** reproduce recorded machine movements. The loader preserves recorded-machine metadata and rejects unknown machines.
- Production progression is DMZ -> LAN -> User -> Admin. Decoy handoff links form the directed ring DMZ -> LAN -> User -> Admin -> DMZ. These links and roles are design assumptions.
- Admin contains the protected production asset. Its decoy honeypot is a separate logical endpoint. Processing an attack inside the Admin decoy never counts as compromising the production target.

## Mission definition

CasinoLimit has no recorded attacker-goal labels. Target progression, advance opportunities, and containment here are synthetic.

For a stream with L commands, stage j permits an advance attempt at command indices at least floor(L*(j+1)/5). An unengaged command after that threshold advances one production stage. Failing an engagement in Admin at stage 3 compromises the protected target and ends that stream. Each stream starts at production stage 0 in DMZ. At least eight commands are required. No record is split between attack runs.

An agent's local sensor reports that a currently present session is making a synthetic mission attempt. This is an intentionally supplied mission sensor available equally to the rules. It is **not** an encoder prediction or an authentic CasinoLimit goal label. Future command labels, other zones' history, hidden exposure, and random draws are absent from observations. This sensor and the command-budget progression are assumptions requiring later realism validation. Do not claim that this audit demonstrates history-based threat anticipation.

The rule audit uses each legacy fold's validation attackers only. Every fold has a different validation group. These are development data. Their legacy roles overlap other experiments and their outcomes were previously analysed. This audit supplies no fresh held-out evidence or generalization claim.

## Responses, handoffs, and containment

Responses are ordinary, low_network, high_environment, lure_credential, lure_file, and high_persona. The synthetic engagement probabilities are 0.05, 0.30, 0.75, 0.60, 0.60, and 0.75. They are illustrative model assumptions. They were not fitted to CasinoLimit outcomes and are not inherited empirical measurements.

Primary K=1 limits executed high responses. Oversubscribed high requests fall back to ordinary according to rotating zone priority. One zone executes one response per tick even if multiple streams are there. High response costs 0.5, low/lure 0.1, ordinary 0, and each delivered request 0.01.

A successful unexposed lure with another recorded command remaining redirects the next command into the ring successor's decoy only if that receiver's high response was actually granted. Each receiver accepts at most one new handoff per tick. Stable run-ID order rotated by tick resolves stream contention. Failed handoffs and K denials are counted separately. A successful handoff changes stream location, subsequent local observations, executed response, and target progression.

A decoy session remains for three recorded commands. Two engagements during that visit establish synthetic containment, ending the attack before it compromises the asset. A failed containment visit returns to the stream's prior production stage after the decoy horizon. The original command index keeps advancing; no new commands are invented or repeated. This return is a simulated session escape/resumption rule.

Every engagement has 0.02 probability of exposing the deception. A stream that has exposed it cannot be engaged again and continues its attack progression. Exposure alone is never scored as protection. These probabilities and containment thresholds are configurable assumptions.

Synthetic protection is the fraction of *all* eligible streams explicitly contained. A trace that runs out without containment or compromise is **unresolved**, and contributes zero to the protection numerator. Always report containment, compromise, and unresolved together. They sum to one. This conservative outcome is not interchangeable with CAM-LDS's original P1.

## Local observations and messaging

Each actor receives its zone ID, currently local session IDs, mission-attempt alerts, local decoy flags, the last 16 locally observed technique sets, its own last executed response, and addressed messages if enabled. Observation exposes no network-wide occupancy or high-load counter.

A request can name only a currently local session. It is delivered to the ring successor one tick later and expires from its inbox after that tick. Policies can use only current/past local observations and received requests. A request alone never creates a handoff. The source must still lure successfully while the receiver executes high. The synthetic rules assume public knowledge of ring links and the shared tick.

## Compared rules and controls

| Rule | Local response logic | Peer information |
|---|---|---|
| independent_local | High for a local decoy, file lure at a mission-attempt alert, low for other local sessions, ordinary elsewhere | None |
| independent_patrol | Same local rule, plus proactive high at an otherwise idle-priority zone selected by tick modulo four | None; shared clock and fixed schedule |
| coordinated_messages | Same local rule, plus high in response to the last tick's addressed request, prioritised before a local lure | One-tick source request |

Coordinated rules send request messages while a local mission attempt is visible. The receiving preparation opportunity occurs on the following tick. Local decoy support has highest priority in all rules. Resource caps and cost definitions match. Actual cost is an outcome and can differ.

Primary is K=1. Controls disable all messages, disable all handoffs, or relax K to four. Both independent rules and the coordinated rule are replayed in every control. A message-disable intervention is applied to the same policy. There is no retuning of the rule under that intervention.

These are three specific hand-coded rules. A better independent rule or a centralized controller could perform better. The task intentionally requires complementary actions for decoy containment, so a communication-rule gain establishes that this configured mechanism can work. It cannot establish that MAPPO, learned communication, or a central critic is necessary.

## Metrics and interpretation

E1 and depth are per stream. Synthetic P1 is explicit containment per eligible stream. Compromise and unresolved are separate outcome rates. Cost is summed over all zones/ticks and messages per bundle. Overall cost/engaged is total cost divided by total engagements, with N/A if none engaged. It is not the mean of episode ratios. This aggregation must be retained when comparing future results.

Containment terminates a stream, potentially reducing raw E1 and depth. Therefore, this task can improve protection while lowering engagement. The audit does not promise simultaneous improvement of all metrics. A later study can report pre-containment engagement, mission success, and resource efficiency together. Extending post-containment collection would require an explicitly defined additional phase before its results are collected.

The reward returned by `Mission.step` is engaged commands minus actual cost minus 5 for each new compromise. The current rule experiment never learns from it. A subsequent training study must define its objective and CF baselines explicitly.

## Run on PC2

Python 3.10+ and the standard library suffice. No CUDA, encoders, or model weights are needed. From the repository root run the script below.

```powershell
& '.\EEMARL v2 pilot (exploratory)\casinolimit_mission\Run-PC2.ps1'
```

Default audit is 5 development folds x 12 bundles x 3 draw seeds x 3 rules x 4 settings = 2,160 evaluations. Samples across rules/settings share bundle IDs, trace order, and random draws keyed by seed, run ID, command index, and draw channel. Equal draws at an identical recorded command remain equal even after trajectories diverge. Observations/states can then differ because interventions affect prior behavior. No inference about significance is made from repeats.

`selftest` validates transitions, target outcomes, delayed messages, local input isolation, capacity, deterministic pairing, artifact corruption detection, and full replay verification. `verify` recomputes every evaluation and its event digest, checks code/data/config identity and job coverage, and regenerates the summary exactly. Existing output with a different identity is rejected. Results can be redirected to a new folder using `--output`.

Artifacts are `results/MANIFEST.json`, `results/rows.json.gz`, and `results/SUMMARY.md`. No raw command text or model weights are added. Rows preserve per-episode metrics and full-event digests. The verifier replays events from the hashed source data. Text-file hashes normalize CRLF to LF for portability to Windows checkouts. `results_initial` is an ignored scratch folder created during local development.

## Next training experiment

Use the same local actor observations, response space, mission dynamics, paired draws, and processed-command budget for MAPPO and fully independent IPPO. Keep actor/critic/optimizers separate for each independent agent. The central critic alone can receive global simulator state. Compare silent and communication-enabled versions explicitly; communication availability and CF are separate factors. Include a centralized rule or PPO controller for context. Split by recorded attacker and use new attack data for independent validation when available. Development iteration remains permitted and should be documented.
