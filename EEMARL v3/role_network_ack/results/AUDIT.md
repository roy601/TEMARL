# Readiness acknowledgement and service reservation audit

Validation-only, no training. Same draws, K, costs, exposure and route model as v1.1.
ACKs are based on completed receiver actions; reserved services consume K and the unchanged per-tick service costs.

| Fold | Rule | E1 | P1 | Depth | Cost | Cost/engaged | Handoffs | Exposure | Dead ends | ACKs |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S2 | protocol | 4.9389 | 0.1278 | 4.3528 | 17.3133 | 1.7839 | 0.6111 | 0.7958 | 0.0000 | 1.1194 |
| S2 | protocol_no_ack | 3.7597 | 0.0917 | 3.6403 | 15.8108 | 2.1980 | 0.8417 | 0.8653 | 0.1056 | 0.0000 |
| S2 | protocol_ack_only | 4.9389 | 0.1153 | 4.3083 | 16.9594 | 1.7477 | 0.5778 | 0.8028 | 0.0167 | 1.1639 |
| S2 | protocol_muted | 2.4125 | 0.0306 | 2.8472 | 10.4031 | 2.2490 | 0.0000 | 0.8458 | 1.4417 | 0.0000 |
| S2 | no_handoffs | 3.2028 | 0.0431 | 3.7333 | 15.0028 | 2.4623 | 0.0000 | 0.7694 | 0.0000 | 0.0000 |
| S2 | fixed_1 | 2.6917 | 0.0000 | 5.2250 | 9.0067 | 1.7166 | 0.0000 | 0.2750 | 0.0000 | 0.0000 |
| S2 | fixed_2 | 1.9167 | 0.0319 | 1.8361 | 23.3528 | 6.1779 | 0.0000 | 0.7861 | 0.0000 | 0.0000 |
| S2 | fixed_3 | 2.7833 | 0.0000 | 3.6250 | 9.0067 | 1.6584 | 0.0000 | 0.2750 | 0.0000 | 0.0000 |
| S2 | fixed_4 | 4.1333 | 0.0917 | 5.5083 | 10.1111 | 1.2567 | 0.0000 | 0.4167 | 0.0000 | 0.0000 |
| S2 | fixed_5 | 2.1556 | 0.0000 | 2.5361 | 22.6194 | 5.3209 | 0.0000 | 0.2222 | 0.0000 | 0.0000 |
| S2 | local_greedy | 5.4792 | 0.0556 | 4.0458 | 19.5578 | 1.8243 | 0.0000 | 0.6125 | 0.0000 | 0.0167 |
| S2 | no_requests | 2.4125 | 0.0306 | 2.8472 | 10.4031 | 2.2490 | 0.0000 | 0.8458 | 1.4417 | 0.0000 |

**S2 feasibility gate: FAIL** (failed: fixed_1:depth, fixed_1:cost_per_engaged, fixed_3:cost_per_engaged, fixed_4:depth, fixed_4:cost_per_engaged, local_greedy:E1, local_greedy:depth, local_greedy:cost_per_engaged)

| S3 | protocol | 3.2528 | 0.1278 | 2.6056 | 12.5467 | 1.9740 | 0.2417 | 0.5889 | 0.0000 | 0.9528 |
| S3 | protocol_no_ack | 2.5597 | 0.1472 | 2.5750 | 11.6608 | 2.4757 | 0.4639 | 0.7083 | 0.2889 | 0.0000 |
| S3 | protocol_ack_only | 3.2847 | 0.1236 | 2.6194 | 12.0767 | 1.8776 | 0.2250 | 0.5931 | 0.0139 | 1.0167 |
| S3 | protocol_muted | 1.8486 | 0.0653 | 2.2083 | 7.4350 | 2.0778 | 0.0000 | 0.7111 | 0.8750 | 0.0000 |
| S3 | no_handoffs | 2.0681 | 0.1014 | 2.4792 | 10.7983 | 2.6694 | 0.0000 | 0.5972 | 0.0000 | 0.0000 |
| S3 | fixed_1 | 2.6250 | 0.0083 | 5.3250 | 6.1489 | 1.2067 | 0.0000 | 0.2417 | 0.0000 | 0.0000 |
| S3 | fixed_2 | 1.6014 | 0.0472 | 1.5097 | 16.7944 | 5.2991 | 0.0000 | 0.6056 | 0.0000 | 0.0000 |
| S3 | fixed_3 | 2.4583 | 0.0167 | 3.6333 | 6.2611 | 1.2992 | 0.0000 | 0.2500 | 0.0000 | 0.0000 |
| S3 | fixed_4 | 3.6250 | 0.2333 | 5.2750 | 7.8333 | 1.1226 | 0.0000 | 0.4000 | 0.0000 | 0.0000 |
| S3 | fixed_5 | 1.7250 | 0.0056 | 1.8833 | 15.3917 | 4.5329 | 0.0000 | 0.2167 | 0.0000 | 0.0000 |
| S3 | local_greedy | 4.4403 | 0.0944 | 3.4278 | 14.3933 | 1.6480 | 0.0000 | 0.5028 | 0.0000 | 0.0000 |
| S3 | no_requests | 1.8486 | 0.0653 | 2.2083 | 7.4350 | 2.0778 | 0.0000 | 0.7111 | 0.8750 | 0.0000 |

**S3 feasibility gate: FAIL** (failed: fixed_1:depth, fixed_1:cost_per_engaged, fixed_3:depth, fixed_3:cost_per_engaged, fixed_4:E1, fixed_4:P1, fixed_4:depth, fixed_4:cost_per_engaged, local_greedy:E1, local_greedy:depth, local_greedy:cost_per_engaged, no_handoffs:P1, no_handoffs:depth, no_requests:depth, no_requests:cost_per_engaged)

| S6 | protocol | 4.7542 | 0.1639 | 4.7778 | 14.8847 | 1.5983 | 0.6111 | 0.7097 | 0.0000 | 1.1250 |
| S6 | protocol_no_ack | 3.6097 | 0.1306 | 3.8097 | 12.9222 | 1.8341 | 0.8417 | 0.8278 | 0.6083 | 0.0000 |
| S6 | protocol_ack_only | 4.7625 | 0.1653 | 4.7514 | 14.4386 | 1.5478 | 0.6083 | 0.7069 | 0.0028 | 1.1444 |
| S6 | protocol_muted | 2.7528 | 0.0708 | 3.3597 | 8.0525 | 1.5011 | 0.0000 | 0.7917 | 1.9750 | 0.0000 |
| S6 | no_handoffs | 3.8153 | 0.1278 | 4.4931 | 12.3956 | 1.6681 | 0.0000 | 0.6403 | 0.0000 | 0.0000 |
| S6 | fixed_1 | 3.2000 | 0.0083 | 5.7750 | 8.9600 | 1.4670 | 0.0000 | 0.2917 | 0.0000 | 0.0000 |
| S6 | fixed_2 | 1.8292 | 0.0472 | 1.8083 | 23.1333 | 6.3798 | 0.0000 | 0.6250 | 0.0000 | 0.0000 |
| S6 | fixed_3 | 3.7167 | 0.0167 | 4.5833 | 8.9800 | 1.2366 | 0.0000 | 0.2667 | 0.0000 | 0.0000 |
| S6 | fixed_4 | 5.3417 | 0.3083 | 7.1083 | 10.3078 | 0.9790 | 0.0000 | 0.3917 | 0.0000 | 0.0000 |
| S6 | fixed_5 | 2.0139 | 0.0056 | 2.4389 | 22.5250 | 5.7734 | 0.0000 | 0.2306 | 0.0000 | 0.0000 |
| S6 | local_greedy | 4.6306 | 0.1000 | 4.6903 | 15.3022 | 1.7209 | 0.0000 | 0.5708 | 0.0000 | 0.0167 |
| S6 | no_requests | 2.7528 | 0.0708 | 3.3597 | 8.0525 | 1.5011 | 0.0000 | 0.7917 | 1.9750 | 0.0000 |

**S6 feasibility gate: FAIL** (failed: fixed_1:depth, fixed_1:cost_per_engaged, fixed_3:depth, fixed_3:cost_per_engaged, fixed_4:E1, fixed_4:P1, fixed_4:depth, fixed_4:cost_per_engaged, local_greedy:E1, local_greedy:depth, no_handoffs:depth, no_handoffs:cost_per_engaged, no_requests:cost_per_engaged)


Gate margins and references are unchanged. protocol_no_ack is verified exactly against the saved v1.1 protocol.
protocol_ack_only isolates acknowledgement without a receiver service lock; protocol adds both.
No MAPPO/IPPO, unseen-attack, significance or guaranteed coordination claim. Training is never started by this runner.
