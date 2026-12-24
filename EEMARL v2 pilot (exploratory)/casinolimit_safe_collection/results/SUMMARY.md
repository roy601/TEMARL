# CasinoLimit safe collection after containment: rule audit

Development rule evaluation only. Four fixed honeypots, K=1 primary, three simultaneous recorded command streams. Mission movement and objectives are synthetic. Isolated sessions can process remaining recorded commands in the decoy until trace exhaustion or deception exposure. No MAPPO/IPPO training is reported.

Every legacy fold contributes validation attackers. These sets overlap with other folds' training/test roles; folds and stochastic repeats are not independent new attacks. No significance or automatic PASS claim.

| Setting | Rule | E1/stream | Synthetic P1 | Depth/stream | Cost/bundle | Cost/engaged | Compromised | Unresolved | Handoffs/bundle |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| primary | independent_local | 16.6278 | 0.0000 | 8.2426 | 16.5472 | 0.3317 | 0.8796 | 0.1204 | 0.0000 |
| primary | independent_patrol | 17.5389 | 0.0389 | 8.4722 | 73.6861 | 1.4004 | 0.7074 | 0.2537 | 4.9500 |
| primary | coordinated_messages | 17.9278 | 0.6130 | 8.5759 | 21.0157 | 0.3907 | 0.3130 | 0.0741 | 2.4611 |
| no_messages | independent_local | 16.6278 | 0.0000 | 8.2426 | 16.5472 | 0.3317 | 0.8796 | 0.1204 | 0.0000 |
| no_messages | independent_patrol | 17.5389 | 0.0389 | 8.4722 | 73.6861 | 1.4004 | 0.7074 | 0.2537 | 4.9500 |
| no_messages | coordinated_messages | 16.6278 | 0.0000 | 8.2426 | 16.5472 | 0.3317 | 0.8796 | 0.1204 | 0.0000 |
| no_handoffs | independent_local | 16.6278 | 0.0000 | 8.2426 | 16.5472 | 0.3317 | 0.8796 | 0.1204 | 0.0000 |
| no_handoffs | independent_patrol | 18.8463 | 0.0000 | 8.8241 | 73.1644 | 1.2941 | 0.8815 | 0.1185 | 0.0000 |
| no_handoffs | coordinated_messages | 17.4167 | 0.0000 | 8.5333 | 25.7709 | 0.4932 | 0.8778 | 0.1222 | 0.0000 |
| K4 | independent_local | 16.6278 | 0.0000 | 8.2426 | 16.5472 | 0.3317 | 0.8796 | 0.1204 | 0.0000 |
| K4 | independent_patrol | 20.7778 | 0.5907 | 9.1444 | 75.6567 | 1.2137 | 0.3722 | 0.0370 | 2.1556 |
| K4 | coordinated_messages | 17.9907 | 0.6463 | 8.6037 | 21.1813 | 0.3924 | 0.3019 | 0.0519 | 2.4389 |
| terminate_on_containment | independent_local | 16.6278 | 0.0000 | 8.2426 | 16.5472 | 0.3317 | 0.8796 | 0.1204 | 0.0000 |
| terminate_on_containment | independent_patrol | 17.0037 | 0.0389 | 8.3407 | 72.5394 | 1.4220 | 0.7074 | 0.2537 | 4.9500 |
| terminate_on_containment | coordinated_messages | 10.5167 | 0.6130 | 6.3259 | 15.0538 | 0.4771 | 0.3130 | 0.0741 | 2.4611 |

## Primary paired differences, coordinated minus independent local

| Fold | E1 | Synthetic P1 | Depth | Cost/bundle |
|---|---:|---:|---:|---:|
| CL1 | +1.0463 | +0.5741 | +0.1481 | +5.6142 |
| CL2 | +1.0648 | +0.6111 | +0.4074 | +4.6561 |
| CL3 | +1.7685 | +0.6852 | +0.3519 | +3.5517 |
| CL4 | +1.3981 | +0.6296 | +0.4259 | +4.7514 |
| CL5 | +1.2222 | +0.5648 | +0.3333 | +3.7692 |

## Safe collection minus terminate on containment, paired bundles

| Rule | E1 delta | Depth delta | Synthetic P1 delta | Cost/bundle delta | Pre-containment E1 | Post-containment E1 | Post-containment commands/stream |
|---|---:|---:|---:|---:|---:|---:|---:|
| independent_local | +0.0000 | +0.0000 | +0.0000 | +0.0000 | 16.6278 | 0.0000 | 0.0000 |
| independent_patrol | +0.5352 | +0.1315 | +0.0000 | +1.1467 | 17.0037 | 0.5352 | 1.2111 |
| coordinated_messages | +7.4111 | +2.2500 | +0.0000 | +5.9619 | 10.5741 | 7.3537 | 23.5667 |

Synthetic P1 counts explicit decoy containment only. Compromise, containment, and unresolved sum to one. Trace exhaustion or exposure alone never counts as containment. Costs include message overhead.

Containment is an absorbing production-isolation condition. Collection can stop on exposure while protection remains. Collection consumes the same shared response slots as other sessions, so it can change other streams' outcomes. E1 equals pre-containment plus post-containment engagements. Depth is a union over the whole stream, so overlapping techniques are never added twice.

Coordinated and independent rules have the same local sensors and response classes. The coordinated rule additionally uses permitted delayed messages; independent rules use local information only. This measures the rule/message mechanism and does not establish MAPPO superiority.

A message-disable result retains communication-aware rule priorities. It is an intervention, not a retuned replacement policy. Independent patrol is an additional local baseline.
