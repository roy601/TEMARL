# Role network v1.1: audit before training

This revision addresses service persistence, quality-dependent detection and physical handoff transport.
The original three-fold audit margins and K=2 remain unchanged. It does not promise a coordination advantage.
Old results/ and results_preview/ are preserved. New output is results_v11/ (preview: results_preview_v11/).
The numbers in REVIEW.md describe v1.0 development, not this revision.

## PC1: audit only

```powershell
powershell -ExecutionPolicy Bypass -File ".\EEMARL v3\role_network_full\Run-PC1.ps1" -Device cpu -AuditOnly -PushResults
```

The wrapper runs all selftests, then all rule evaluations on S2/S3/S6 seeds 10-19, then exact full replay.
Exit 3 from the audit means the scientific gate failed, not a program error. It publishes the verified audit
with -PushResults and stops. -AuditOnly also stops after a passing gate. No encoders or PPO are trained.
Rules use no history embedding: RuleBank supplies zeros, and a regression test perturbs the whole history /
reliability block for every rule to confirm unchanged actions. No dummy embedding is used for learned training.

## Changes

1. Collection admission still needs an engaged lure, a ready receiver and physical transport. After admission,
   the session remains assigned to that receiver until the trace ends or exposure occurs. Its six-way response
   is selected before seeing the next command, charged including the hosting floor below, and scored as executed. Switching to ordinary
   does not teleport the attacker to production: it yields zero engagement and detection risk. An unprepared
   high service uses the existing low-service fallback. An admitted collector reserves one K slot even while serving a low response; hosting costs at least
   the high_persona price per tick (max of hosting and chosen-service price, not their sum). An occupied
   collector cannot admit another session. There is no free best-response capability.
2. For an engaged command, detection remains beta*(1-rho). For a failed command inside a decoy it is now
   beta*failed_scale*(1-rho), clipped at one; rho is the selected response's engagement probability.
   A high-quality stochastic miss is therefore safer than an incompatible service. This is a declared synthetic
   model, not an empirically calibrated failure rate or an exact reproduction of AARF Equation 5.
3. A taken lure creates a transfer along a directed physical route from the current host/decoy to the receiver.
   Each tick it advances at most two edges; each directed edge permits one transfer hop per tick. Opposite
   directions have independent capacity. Contenders are served in rotating stream order. A queue with no progress
   for three ticks fails; a disconnected route fails immediately. A ready, unoccupied receiver is required at arrival.
   Until arrival the attacker continues its recorded commands at the source, retaining all engagement, goal,
   cost and detection risks. Transit never skips commands or creates protection/engagement points. Routing state
   is private simulator / central-critic state; both actors retain identical local inputs. Shadow copies preserve
   parent state and draws. Link capacity describes transfer signalling, not packet-level production traffic.

Production traces retain their recorded zone schedule. Synthetic host placement determines the physical source;
production commands are not blocked or slowed by this graph. Thus topology now causally affects handoffs,
not a full enterprise-network traffic simulator. Delay is in command ticks; it is not a measured wall-clock latency.

## Audit and sensitivity

The focal protocol, eight gate references and margins are unchanged: E1 +0.5, P1 +0.03, depth +0.5,
5% lower cost/engaged, all comparisons in every fold, plus active collection via handoffs.
The gate still tests this protocol, not every possible coordinated policy.
Adaptive collection and its no-handoff counterpart are additional diagnostic rules: they choose a service
from last locally observed labels rather than always high_persona after admission. They do not replace the
focal protocol or lower its gate. protocol@prior_v10 isolates the previous corrected-world assumptions.
The legacy v0.2 mode remains step-for-step equivalent to the original pilot.

Evaluation-only stress worlds include slower transport, cut collection links, the former worst-case failure risk,
service/persistence coupling, stealth, higher beta, slower deployment and full-image collection. No claim that
these parameter values are realistic is made. The rule audit is validation-only; no test attackers are opened.

## Later learned comparison

Without -AuditOnly the wrapper audits first. Only after a passing gate (or explicit -IgnoreGate) does it train
30 encoders, check the device, clone, and run 120 cells. Arms are v1_MAPPO, v1_IPPO, and both with CF.
v1_IPPO has shared parameters and endpoint request messages with a local critic; it is not fully independent
no-communication IPPO. Identical local actor inputs, team reward, K and main-rollout training budgets are used.
CF's extra simulator work is separately counted. Models remain local unless separately archived; automatic
publication includes audit/results text and rows but excludes .pt files. Test access remains closed.

The audit command below uses CPU so missing CUDA cannot block this encoder-free rule audit. Learned CUDA
training and replay must still be verified on PC1 before accepting learned results.
