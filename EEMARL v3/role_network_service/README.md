# Service-aware collector admission and exposure sensitivity (no training)

This is a separate rule audit. Previous environments, audit and diagnosis folders are unchanged.
The configurable-service host is an explicit modeling extension; results cannot be attributed to MARL.

## PC1

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File ".\EEMARL v3\role_network_service\Run-PC1.ps1" -PushResults
```

Tests -> run -> full exact replay -> report -> optional results-only push. CPU only; no encoders/weights.
All S2/S3/S6 validation SELECT episodes, seeds 10-19: 1,080 episode/draw pairs per policy/setting.
Four policies x six exposure settings = 25,920 evaluations, then an equal full verification replay.
Output is this folder's results/SUMMARY.md, summary.json, raw rows, manifest and VERIFY.json.

## Policies and prospective information

- current: the previous ACK/reservation chain, collector admitted and served with high_persona.
- service_aware: choose a collector service from the sender's previous local technique labels.
- service_aware_own: same supported profiles, using only the receiver's previous local labels. This separates
  service flexibility from sender-context information. Context messages exist in both flexible modes but this
  control ignores their labels.
- fixed_4: fixed lure_file reference.

A collection warning carries only the source's last observation from BEFORE the tick that emitted it.
It never reads the current command, goal, hidden target, future event or random draw. Empty history falls
back to high_persona. Score ties prefer high_persona, otherwise the lowest index. The compatibility lookup
scores those old labels; it does not predict the current true label or promise future compatibility.

The receiver nominates a specific visible request before taking its action. A valid nominated request stays
selected during preparation. An ACK cannot be silently attached to a different/newly arrived request after
the command. Competing requests cannot steal another session's service choice. Source packets and service
ACKs are visible only to their endpoints.

All five nonordinary response classes are possible collector profiles. The chosen service must run for the
original preparation duration before ACK; once ACKed it is reserved through arrival and fixed throughout
the collection session. The receiver remembers its own admitted profile. There is no post-command best-of
response selection and no tick-by-tick collector switching. Ordinary cannot admit a collector session.

## Identical resource prices and constraints

K remains 2. Every preparing, reserved and occupied configurable collector consumes a K slot, even if its
service response would ordinarily be a low response. Preparing/reserved collectors pay at least the same
high_persona host price each tick (max of chosen service price and host price, not their sum). Established
hosting keeps the existing cost floor. Budget denial prevents low-profile admission too; it does not grant
free hosting. Changing profiles resets consecutive-service preparation; no setup shortcut is introduced.
Standalone low services retain their old behavior, but collection admission still waits for hosting readiness.
Routes, transport capacity, queue timeout, lease TTL, exposure rules, reward and command-indexed draws stay
unchanged within each exposure setting. ACK and warning packets have no separate monetary fee, as before;
this is a synthetic control-plane model, not measured deployment economics.

The primary current and fixed_4 traces must exactly match their saved ACK-audit parent episodes.
Primary setting: beta 0.2, failed_scale 1.0. All other settings apply equally to all four policies:

- beta = 0.1, 0.2, 0.4;
- failed-response scale = 0.5, 1.0;
- full 3 x 2 factorial, all results reported, no best-setting selection.

Successful-response exposure uses beta*(1-rho); failed-decoy exposure uses beta*failed_scale*(1-rho).
Production misses retain the original no-failed-exposure assumption. Thus the sensitivity does not remove
that structural distinction; it measures robustness to plausible parameter variation within this model.
These are sensitivity parameters, not empirical calibration claims.

## Verification and interpretation

Normal trajectories use the same bundles and draws; profiles legitimately change later states. Each row is
replayed in full and checked exactly, including all trace fields, ACKs, service profiles and metrics. Changed
parent source/rows, result hashes or stack are refused. Completed rows resume; verification never skips a row.
JSON retains seed-level results and collector response usage. Headline fold tables average per-seed outcomes,
matching the previous audits (P1 and cost/engaged are pooled within each seed).

This study is validation-only with reused attackers. No automatic PASS, statistical significance, held-out
attacker, MAPPO/IPPO or guaranteed-benefit claim. It tests whether a prospective service-aware rule helps,
not whether an all-knowing response reference could do better. The runner cannot start training.
A later learned version needs explicit identical endpoint/context/profile inputs for both actors and an
updated central-critic state; do not plug the unmodified old learner into this audit world.
