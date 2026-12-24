# CasinoLimit synthetic mission: rule audit

Development rule evaluation only. Four fixed honeypots, K=1 primary, three simultaneous recorded command streams. Mission movement and objectives are synthetic. No MAPPO/IPPO training or learned-policy result is reported.

Every legacy fold contributes validation attackers. These sets overlap with other folds' training/test roles; folds and stochastic repeats are not independent new attacks. No significance or automatic PASS claim.

| Setting | Rule | E1/stream | Synthetic P1 | Depth/stream | Cost/bundle | Cost/engaged | Compromised | Unresolved | Handoffs/bundle |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| primary | independent_local | 16.6278 | 0.0000 | 8.2426 | 16.5472 | 0.3317 | 0.8796 | 0.1204 | 0.0000 |
| primary | independent_patrol | 17.0037 | 0.0389 | 8.3407 | 72.5394 | 1.4220 | 0.7074 | 0.2537 | 4.9500 |
| primary | coordinated_messages | 10.5167 | 0.6130 | 6.3259 | 15.0538 | 0.4771 | 0.3130 | 0.0741 | 2.4611 |
| no_messages | independent_local | 16.6278 | 0.0000 | 8.2426 | 16.5472 | 0.3317 | 0.8796 | 0.1204 | 0.0000 |
| no_messages | independent_patrol | 17.0037 | 0.0389 | 8.3407 | 72.5394 | 1.4220 | 0.7074 | 0.2537 | 4.9500 |
| no_messages | coordinated_messages | 16.6278 | 0.0000 | 8.2426 | 16.5472 | 0.3317 | 0.8796 | 0.1204 | 0.0000 |
| no_handoffs | independent_local | 16.6278 | 0.0000 | 8.2426 | 16.5472 | 0.3317 | 0.8796 | 0.1204 | 0.0000 |
| no_handoffs | independent_patrol | 18.8463 | 0.0000 | 8.8241 | 73.1644 | 1.2941 | 0.8815 | 0.1185 | 0.0000 |
| no_handoffs | coordinated_messages | 17.4167 | 0.0000 | 8.5333 | 25.7709 | 0.4932 | 0.8778 | 0.1222 | 0.0000 |
| K4 | independent_local | 16.6278 | 0.0000 | 8.2426 | 16.5472 | 0.3317 | 0.8796 | 0.1204 | 0.0000 |
| K4 | independent_patrol | 13.0278 | 0.5907 | 7.1204 | 57.6889 | 1.4760 | 0.3722 | 0.0370 | 2.1611 |
| K4 | coordinated_messages | 10.4407 | 0.6463 | 6.2796 | 15.1567 | 0.4839 | 0.3019 | 0.0519 | 2.4389 |

## Primary paired differences, coordinated minus independent local

| Fold | E1 | Synthetic P1 | Depth | Cost/bundle |
|---|---:|---:|---:|---:|
| CL1 | -6.8056 | +0.5741 | -2.0000 | -0.7664 |
| CL2 | -6.3426 | +0.6111 | -1.9167 | -0.7411 |
| CL3 | -6.7963 | +0.6759 | -2.4352 | -2.8900 |
| CL4 | -4.4722 | +0.6296 | -1.5185 | -0.0375 |
| CL5 | -6.1389 | +0.5741 | -1.7130 | -3.0319 |

Synthetic P1 counts explicit decoy containment only. Compromise, containment, and unresolved sum to one. Trace exhaustion or exposure alone never counts as containment. Costs include message overhead.

Coordinated and independent rules have the same local sensors and response classes. The coordinated rule additionally uses permitted delayed messages; independent rules use local information only. This measures the rule/message mechanism and does not establish MAPPO superiority.

A message-disable result retains communication-aware rule priorities. It is an intervention, not a retuned replacement policy. Independent patrol is an additional local baseline.
