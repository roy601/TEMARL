# Receiver acknowledgement and service reservation: coordination audit

No training. The v1.1 world, raw audits and targeted replay are preserved in their original folders.
This folder forks rn_world.py as ack_world.py; changes are confined to the endpoint handshake and service leases.
All draws, K=2, response prices, exposure parameters, preparation, route delay, capacity and gate margins are unchanged.

## What the full replay found

Commit fbdf8eeed contains 1,080 baseline episodes, 3,950 single-decision branches and full replay verification.
First failed handoffs: wrong receiver service 235, unprepared 20, occupied 24, budget denial 6.
These are descriptive, retrospectively selected cases, not independent attacks.

- S2/S3: every tested collector alternative reduced P1 versus staying with the normal high_persona trajectory.
- S6: low_network increased conditional E1 by 0.3035 and depth by 0.6321, but P1 fell by 0.0053.
- Replacing a failed production lure by low_network did not improve P1 in any fold's selected cases.
- Replacing a failed trap-to-collector lure by high_environment improved conditional P1, but reduced depth
  and increased cost; sample counts were just 14, 6 and 12 for S2, S3 and S6 respectively.

Decision: keep the focal collector response unchanged. Test a prospective readiness/arrival contract rather
than implement a hindsight response chooser or drop every handoff. None of the replay numbers proves this
new contract improves outcomes; the audit below is the test.

## Contract

1. A warning is the existing endpoint request, with run/session key, source, destination and role.
2. At the end of a tick the receiver can ACK only if its actually executed required service is ready and it
   has no occupant. A high response that lost budget arbitration cannot generate an ACK. No current/future
   command, target, goal, exposure draw or future readiness prediction enters the packet.
3. The ACK is visible only to its source and receiver on the next tick. The source protocol waits using
   high_environment in its trap, or low_network otherwise, until an ACK exists. The environment also refuses
   to start a transfer for a session without its valid source/role-specific ACK. A lure without ACK can still
   engage normally; it creates no privileged free transfer. Fixed/local-greedy service rules are not rewritten.
4. With reservation enabled, ACK acceptance locks that receiver's service under a bounded lease. Its prior
   executed service action is the consent to this contract. The lease has six ticks to get a lure accepted;
   it then stays live during committed transport and releases on arrival, route/queue abort or session close.
   A no-progress route still aborts under the unchanged three-tick queue rule. An uncommitted lease expires;
   a new ACK requires the normal ready-service check again.
5. Lease holders keep their K allocation ahead of unreserved requests, together with established collectors.
   Every reserved tick executes and pays for the required high service. There is no extra K slot, free
   preparation, efficacy boost, automatic engagement or reduced detection. Leased services are logged as
   executed actions; trace.proposed retains the policy's original proposal. Existing collection hosting keeps
   the v1.1 high-service cost floor. Occupancy prevents conflicting admissions. Rotating arbitration resolves ties.
6. An ACK proves past readiness, not future path availability. The original physical transport and all source
   command/goal risks remain active until actual arrival. The bounded wait can cost more and can make results worse.

These are synthetic control-plane assumptions. ACK packets use a one-tick control channel without packet loss
or a separate message fee, consistent with the existing warning channel. Service/hosting costs and network
handoff timing are still charged. This is not a simulation of TCP, SDN hardware or wall-clock latency.

## Audit

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File ".\EEMARL v3\role_network_ack\Run-PC1.ps1" -PushResults
```

Runs tests, every rule on S2/S3/S6 seeds 10-19 (same validation SELECT bundles), full replay, then report and
optional result publication. CPU only; no encoder, weights or PPO. New output: role_network_ack/results/.
The audit includes the original eight gate references, plus:
- protocol_no_ack: verified exactly against all saved v1.1 protocol traces;
- protocol_ack_only: readiness messages without the receiver service lock;
- protocol: ACK plus service reservation;
- protocol_muted: no ACK channel.

The no-handoff and no-request controls disable the handshake; no-handoff controls do not spend on leases
that cannot lead to a transfer. The original gate thresholds/references and collection-via-handoff check
are applied to the new focal protocol in every fold. The runner prints PASS/FAIL and always stops after
the audit; it has no training entry point. A failed gate is a completed audit, not a program failure.

Every output cell carries identity, parent-audit and device-stack checks. The verify stage recomputes every
rule episode, including the old baseline, and compares full traces and derived summaries exactly. Reporting
refuses changed row files. Old results are never overwritten. No MAPPO/IPPO or generalisation claim is made.

The ACK information is accessed through endpoint(agent), not global observation. No learner is implemented
here; a later learned comparison must explicitly encode these same local packets for both actors and include
reservation state in its central-critic layout. Do not directly train the unmodified v1.1 learner against this fork.
