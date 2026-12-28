# Role-network feasibility audit

Feasibility against tested controls only, not proof that all uncoordinated policies are inferior. Primary cost metric is cost per engaged; absolute cost is separately reported.

| Fold | Rule | E1 | P1 | Depth | Actual cost | Cost/engaged | Collection commands |
|---|---|---:|---:|---:|---:|---:|---:|
| S2 | ordinary | 0.7222 | 0.0000 | 1.4444 | 0.0000 | 0.0000 | 0.0000 |
| S2 | fixed_1 | 2.6111 | 0.0000 | 5.7222 | 9.0667 | 1.7617 | 0.0000 |
| S2 | fixed_2 | 2.7407 | 0.0648 | 3.0185 | 26.2222 | 5.0133 | 0.0000 |
| S2 | fixed_3 | 2.5556 | 0.0000 | 3.7222 | 9.0667 | 1.8623 | 0.0000 |
| S2 | fixed_4 | 4.4444 | 0.1667 | 6.2222 | 10.5704 | 1.3140 | 0.0000 |
| S2 | fixed_5 | 2.1852 | 0.0000 | 3.0185 | 22.7037 | 5.4814 | 0.0000 |
| S2 | local_greedy | 6.8333 | 0.1296 | 5.3056 | 20.7185 | 1.5242 | 0.0000 |
| S2 | protocol | 15.7593 | 0.6944 | 12.7685 | 21.1093 | 0.6698 | 30.4630 |
| S2 | no_handoffs | 5.2130 | 0.1852 | 6.5833 | 17.8463 | 1.7239 | 0.0000 |
| S2 | no_requests | 5.1852 | 0.1852 | 6.6111 | 8.8093 | 0.8601 | 0.0000 |
| S2 | idle_fixed_1 | 2.4444 | 0.0000 | 5.6111 | 2.7278 | 0.5667 | 0.0000 |
| S2 | idle_local_greedy | 6.6759 | 0.1296 | 5.2500 | 13.5333 | 1.0209 | 0.0000 |
| S2 | legacy_protocol | 11.5741 | 0.4722 | 10.4352 | 24.3056 | 1.0499 | 19.8519 |
| S2 | protocol_idle_only | 15.7407 | 0.6944 | 12.7593 | 21.1093 | 0.6707 | 30.4630 |
| S2 | protocol_legacy_offers | 11.5556 | 0.4630 | 10.3241 | 16.7130 | 0.7232 | 20.1852 |

**S2 feasibility gate: PASS**

| S3 | ordinary | 0.5556 | 0.0000 | 1.3333 | 0.0000 | 0.0000 | 0.0000 |
| S3 | fixed_1 | 2.7778 | 0.0000 | 6.1667 | 6.2593 | 1.1507 | 0.0000 |
| S3 | fixed_2 | 2.0185 | 0.0741 | 2.4259 | 19.0741 | 5.0484 | 0.0000 |
| S3 | fixed_3 | 2.3889 | 0.0000 | 3.9444 | 6.3037 | 1.3186 | 0.0000 |
| S3 | fixed_4 | 2.8889 | 0.1111 | 4.5000 | 7.7926 | 1.3772 | 0.0000 |
| S3 | fixed_5 | 1.7778 | 0.0000 | 2.5000 | 15.7037 | 4.6488 | 0.0000 |
| S3 | local_greedy | 5.0278 | 0.1296 | 4.3426 | 15.2222 | 1.5604 | 0.0000 |
| S3 | protocol | 10.5370 | 0.5463 | 9.2685 | 16.3796 | 0.7825 | 19.9815 |
| S3 | no_handoffs | 2.8704 | 0.2037 | 3.8611 | 11.9222 | 2.1369 | 0.0000 |
| S3 | no_requests | 2.8704 | 0.2037 | 3.8611 | 7.1815 | 1.2894 | 0.0000 |
| S3 | idle_fixed_1 | 2.8333 | 0.0000 | 6.2222 | 1.9000 | 0.3376 | 0.0000 |
| S3 | idle_local_greedy | 5.0648 | 0.1296 | 4.3796 | 9.4278 | 0.9464 | 0.0000 |
| S3 | legacy_protocol | 5.5185 | 0.2778 | 6.5000 | 16.6611 | 1.5533 | 7.7037 |
| S3 | protocol_idle_only | 10.5185 | 0.5463 | 9.2685 | 16.3796 | 0.7840 | 19.9815 |
| S3 | protocol_legacy_offers | 5.5926 | 0.3148 | 6.5185 | 11.5259 | 1.0494 | 7.8889 |

**S3 feasibility gate: PASS**


If FAIL, this pipeline stops before full training: the required advantage was not demonstrated. Inspect the controls and mechanism rather than silently relaxing criteria or reporting a guaranteed coordination benefit.

Additional diagnostics (not replacements for original gate controls): idle_fixed_1 / idle_local_greedy switch unused services off; legacy_protocol reproduces the original world/controller; protocol_idle_only uses fixed credential lure with new offers and sleeping; protocol_legacy_offers uses the new controller with the old payload-gated offers. Other cases use corrected offers.
