# Fixed lure_file versus coordination-chain diagnosis

No training, new policy, world changes, rewards, encoder loading or opened test attackers.
Both methods come from the already verified ACK/reservation audit: fixed_4 (fixed lure_file in every zone)
and protocol (the readiness/lease coordination chain). Original folders and results stay unchanged.

## Run on PC1

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File ".\EEMARL v3\role_network_chain_diagnosis\Run-PC1.ps1" -PushResults
```

Stages: selftest -> run -> full replay verify -> report -> optional results-only commit/push.
CPU only; no model weights or encoders required. Output: this folder's results/SUMMARY.md and summary.json.
All S2/S3/S6 seeds 10-19 and all 1,080 matched baseline episodes are included, both methods (2,160 trajectories).
The parent audit rows, source identity and verification must match. Different data/code/stack stops safely.
Completed cell files resume; verify always recomputes each method's full saved trajectory and diagnosis.

## Matching

Both methods receive exactly the same run pair, offsets and immutable command-indexed draw arrays.
Normal rollouts must match their saved parent trace step for step, including final metrics and hashes.
Each pair stores its draw hash and full-episode paired differences. Later states legitimately diverge between
policies: fixed lure_file is a different policy, not a same-state one-step intervention.
Raw parent traces are retained; diagnosis cells store accounting, stream categories and parent trajectory hashes.

## What is measured

- Full E1, eligible-stream P1, depth, total actual cost/bundle, pooled cost/engaged and exposure.
- Exactly reconciled cost partition per agent/tick: collection hosting (including its cost floor), then
  receiver reservation, live trap, current production response, or standby. This priority is accounting,
  not an assertion about causal necessity. Costs of a session arriving this tick may belong to the prior
  reservation/preparation category. All five disjoint groups sum to the simulator's total cost.
- Preparation costs/ticks are separately flagged as an overlapping slice; they are never added twice.
- Exposure occurrence and origin phase: production, trap or collection, with engaged-response, failed-
  response and dead-end causes. These include protected streams too; exposure is not automatically a breach.
- First actual objective loss of each eligible stream: after prior/same-tick exposure, after collection,
  after trap before collection, or before trap. Categories are mutually exclusive, in that order.
- Collector executed service counts and misses. Already exposed sessions are separated. Response-limited
  miss means an all-ready alternative service score exceeds the actual score and would engage on that draw.
  An even-best-score miss means the draw exceeds all service scores. This reference uses the current command
  retrospectively and ignores alternative preparation/continuation; it is neither a deployable rule nor a
  counterfactual full-episode P1 result. The actual policies remain unchanged and see no command/draw oracle.

Headline fold numbers average the per-seed outcomes, matching the parent audit convention. Within each seed,
P1 pools protected/eligible streams and cost/engaged pools cost/engagement. JSON retains every matched episode
and per-seed result. Raw counts reuse attacks across seeds and are not independent observations. No statistical
significance, unseen-attack, MAPPO/IPPO or causal decomposition of the total performance gap is claimed.

The diagnosis can identify where the chain spends resources and loses sessions. Establishing that changing
one mechanism improves protection requires a separate intervention study, not these descriptive counts alone.
