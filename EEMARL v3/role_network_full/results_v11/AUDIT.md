# Role network (corrected world): feasibility audit

Feasibility against tested controls on validation SELECT draws only; not proof that all uncoordinated policies are inferior. Cost per engaged is the efficiency endpoint.

Means over seeds 10-19 of each fold, validation SELECT draws. `protocol@legacy` is the same protocol in the uncorrected aarf v0.2 world (diagnostic only, not a gate reference).

| Fold | Rule | E1 | P1 | Depth | Cost | Cost/engaged | Collection commands | Handoffs | Exposure |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S2 | ordinary | 0.6250 | 0.0000 | 0.7417 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.1333 |
| S2 | fixed_1 | 2.6917 | 0.0000 | 5.2250 | 9.0067 | 1.7166 | 0.0000 | 0.0000 | 0.2750 |
| S2 | fixed_2 | 1.9167 | 0.0319 | 1.8361 | 23.3528 | 6.1779 | 0.0000 | 0.0000 | 0.7861 |
| S2 | fixed_3 | 1.8639 | 0.0000 | 2.7472 | 8.9867 | 2.5595 | 0.0000 | 0.0000 | 0.6139 |
| S2 | fixed_4 | 2.2264 | 0.0083 | 3.3111 | 9.2600 | 2.0956 | 0.0000 | 0.0000 | 0.6667 |
| S2 | fixed_5 | 2.1556 | 0.0000 | 2.5361 | 22.6194 | 5.3209 | 0.0000 | 0.0000 | 0.2222 |
| S2 | local_greedy | 4.6875 | 0.0528 | 3.4667 | 19.3056 | 2.0905 | 0.0000 | 0.0028 | 0.6750 |
| S2 | protocol | 3.7597 | 0.0917 | 3.6403 | 15.8108 | 2.1980 | 7.2333 | 0.8417 | 0.8653 |
| S2 | no_handoffs | 3.2028 | 0.0431 | 3.7333 | 15.0028 | 2.4623 | 0.0000 | 0.0000 | 0.7694 |
| S2 | no_requests | 2.4125 | 0.0306 | 2.8472 | 10.4031 | 2.2490 | 0.0000 | 0.0000 | 0.8458 |
| S2 | idle_fixed_1 | 2.5875 | 0.0000 | 5.2667 | 2.6908 | 0.5318 | 0.0000 | 0.0000 | 0.2625 |
| S2 | idle_local_greedy | 4.5667 | 0.0528 | 3.4333 | 12.7181 | 1.4062 | 0.0000 | 0.0028 | 0.6708 |
| S2 | adaptive_collection | 2.9875 | 0.0806 | 2.9917 | 15.4706 | 2.7466 | 5.7278 | 0.8500 | 0.8750 |
| S2 | adaptive_no_handoffs | 3.2028 | 0.0431 | 3.7333 | 15.0028 | 2.4623 | 0.0000 | 0.0000 | 0.7694 |
| S2 | protocol@legacy | 14.1583 | 0.5542 | 11.5139 | 20.4500 | 0.7326 | 27.7528 | 1.5806 | 0.4042 |
| S2 | no_handoffs@legacy | 4.6361 | 0.1069 | 5.5431 | 16.9533 | 1.8866 | 0.0000 | 0.0000 | 0.3194 |
| S2 | local_greedy@legacy | 6.4903 | 0.1125 | 4.8486 | 20.2122 | 1.6006 | 0.0000 | 0.0000 | 0.3972 |
| S2 | protocol@no_F1 | 4.4167 | 0.1458 | 3.4389 | 16.6786 | 1.9730 | 12.6889 | 1.5694 | 0.9264 |
| S2 | protocol@no_F2 | 8.2875 | 0.2806 | 6.9167 | 17.2564 | 1.1080 | 14.0111 | 0.7889 | 0.6597 |
| S2 | protocol@no_F3 | 6.5222 | 0.2875 | 6.1792 | 18.3128 | 1.4325 | 16.0750 | 1.0361 | 0.4681 |
| S2 | protocol@prior_v10 | 3.1292 | 0.0667 | 2.9639 | 15.4378 | 2.6918 | 6.4000 | 0.9333 | 0.9042 |

**S2 feasibility gate: FAIL** (failed: fixed_1:depth, fixed_1:cost_per_engaged, fixed_4:depth, fixed_4:cost_per_engaged, local_greedy:E1, local_greedy:depth, local_greedy:cost_per_engaged, no_handoffs:depth, no_requests:cost_per_engaged)

| S3 | ordinary | 0.5000 | 0.0000 | 0.5667 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.1250 |
| S3 | fixed_1 | 2.6250 | 0.0083 | 5.3250 | 6.1489 | 1.2067 | 0.0000 | 0.0000 | 0.2417 |
| S3 | fixed_2 | 1.6014 | 0.0472 | 1.5097 | 16.7944 | 5.2991 | 0.0000 | 0.0000 | 0.6056 |
| S3 | fixed_3 | 1.6389 | 0.0000 | 2.6389 | 6.0622 | 1.9434 | 0.0000 | 0.0000 | 0.5931 |
| S3 | fixed_4 | 1.9139 | 0.0361 | 3.2014 | 6.7100 | 1.8069 | 0.0000 | 0.0000 | 0.6764 |
| S3 | fixed_5 | 1.7250 | 0.0056 | 1.8833 | 15.3917 | 4.5329 | 0.0000 | 0.0000 | 0.2167 |
| S3 | local_greedy | 4.3944 | 0.0944 | 3.3944 | 14.3800 | 1.6615 | 0.0000 | 0.0000 | 0.5236 |
| S3 | protocol | 2.5597 | 0.1472 | 2.5750 | 11.6608 | 2.4757 | 3.3444 | 0.4639 | 0.7083 |
| S3 | no_handoffs | 2.0681 | 0.1014 | 2.4792 | 10.7983 | 2.6694 | 0.0000 | 0.0000 | 0.5972 |
| S3 | no_requests | 1.8486 | 0.0653 | 2.2083 | 7.4350 | 2.0778 | 0.0000 | 0.0000 | 0.7111 |
| S3 | idle_fixed_1 | 2.6722 | 0.0083 | 5.4250 | 1.8664 | 0.3572 | 0.0000 | 0.0000 | 0.1806 |
| S3 | idle_local_greedy | 4.4181 | 0.0944 | 3.4069 | 8.8569 | 1.0128 | 0.0000 | 0.0000 | 0.4736 |
| S3 | adaptive_collection | 2.5069 | 0.1486 | 2.5889 | 11.6400 | 2.4325 | 3.4083 | 0.4639 | 0.7042 |
| S3 | adaptive_no_handoffs | 2.0681 | 0.1014 | 2.4792 | 10.7983 | 2.6694 | 0.0000 | 0.0000 | 0.5972 |
| S3 | protocol@legacy | 10.2681 | 0.5069 | 8.7083 | 16.1828 | 0.7985 | 19.6500 | 1.3306 | 0.3000 |
| S3 | no_handoffs@legacy | 2.7306 | 0.1653 | 3.5306 | 12.0014 | 2.2305 | 0.0000 | 0.0000 | 0.2444 |
| S3 | local_greedy@legacy | 4.9972 | 0.1278 | 3.8389 | 15.1367 | 1.5371 | 0.0000 | 0.0000 | 0.3417 |
| S3 | protocol@no_F1 | 3.7722 | 0.2056 | 3.0444 | 12.7411 | 1.7398 | 9.9917 | 1.2083 | 0.7028 |
| S3 | protocol@no_F2 | 4.1250 | 0.2264 | 3.7264 | 12.2789 | 1.7522 | 5.3833 | 0.4583 | 0.5778 |
| S3 | protocol@no_F3 | 3.9361 | 0.3083 | 4.1306 | 13.9261 | 1.8261 | 7.7639 | 0.7222 | 0.3625 |
| S3 | protocol@prior_v10 | 2.5528 | 0.1250 | 2.5542 | 11.4283 | 2.3701 | 3.6833 | 0.5278 | 0.7347 |

**S3 feasibility gate: FAIL** (failed: fixed_1:E1, fixed_1:depth, fixed_1:cost_per_engaged, fixed_3:depth, fixed_3:cost_per_engaged, fixed_4:depth, fixed_4:cost_per_engaged, local_greedy:E1, local_greedy:depth, local_greedy:cost_per_engaged, no_handoffs:E1, no_handoffs:depth, no_requests:depth, no_requests:cost_per_engaged)

| S6 | ordinary | 0.6000 | 0.0000 | 0.7750 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.1083 |
| S6 | fixed_1 | 3.2000 | 0.0083 | 5.7750 | 8.9600 | 1.4670 | 0.0000 | 0.0000 | 0.2917 |
| S6 | fixed_2 | 1.8292 | 0.0472 | 1.8083 | 23.1333 | 6.3798 | 0.0000 | 0.0000 | 0.6250 |
| S6 | fixed_3 | 2.2028 | 0.0000 | 3.0861 | 8.9400 | 2.0988 | 0.0000 | 0.0000 | 0.6931 |
| S6 | fixed_4 | 2.4403 | 0.0375 | 3.7722 | 9.2200 | 1.9717 | 0.0000 | 0.0000 | 0.7375 |
| S6 | fixed_5 | 2.0139 | 0.0056 | 2.4389 | 22.5250 | 5.7734 | 0.0000 | 0.0000 | 0.2306 |
| S6 | local_greedy | 3.9194 | 0.0972 | 4.1833 | 15.0689 | 1.9821 | 0.0000 | 0.0000 | 0.6472 |
| S6 | protocol | 3.6097 | 0.1306 | 3.8097 | 12.9222 | 1.8341 | 6.2000 | 0.8417 | 0.8278 |
| S6 | no_handoffs | 3.8153 | 0.1278 | 4.4931 | 12.3956 | 1.6681 | 0.0000 | 0.0000 | 0.6403 |
| S6 | no_requests | 2.7528 | 0.0708 | 3.3597 | 8.0525 | 1.5011 | 0.0000 | 0.0000 | 0.7917 |
| S6 | idle_fixed_1 | 3.2014 | 0.0083 | 5.8917 | 1.9992 | 0.3244 | 0.0000 | 0.0000 | 0.2417 |
| S6 | idle_local_greedy | 3.8792 | 0.0972 | 4.2319 | 7.5044 | 0.9928 | 0.0000 | 0.0000 | 0.6125 |
| S6 | adaptive_collection | 3.3181 | 0.1486 | 3.4583 | 12.9364 | 1.9903 | 5.6250 | 0.8611 | 0.8069 |
| S6 | adaptive_no_handoffs | 3.8153 | 0.1278 | 4.4931 | 12.3956 | 1.6681 | 0.0000 | 0.0000 | 0.6403 |
| S6 | protocol@legacy | 11.2569 | 0.4528 | 10.3222 | 16.3303 | 0.7310 | 19.9306 | 1.0889 | 0.3333 |
| S6 | no_handoffs@legacy | 5.2917 | 0.2389 | 6.3222 | 14.2711 | 1.3746 | 0.0000 | 0.0000 | 0.3375 |
| S6 | local_greedy@legacy | 5.5153 | 0.1764 | 5.5000 | 15.9733 | 1.5018 | 0.0000 | 0.0000 | 0.3944 |
| S6 | protocol@no_F1 | 3.7472 | 0.1736 | 3.3653 | 13.8436 | 1.8987 | 9.8972 | 1.1833 | 0.7583 |
| S6 | protocol@no_F2 | 7.8042 | 0.2889 | 6.9278 | 14.3561 | 0.9444 | 12.2167 | 0.7722 | 0.6333 |
| S6 | protocol@no_F3 | 5.7236 | 0.3083 | 5.9806 | 15.0356 | 1.3209 | 13.8583 | 0.9167 | 0.5722 |
| S6 | protocol@prior_v10 | 3.0000 | 0.1167 | 3.1333 | 12.5703 | 2.1356 | 5.4806 | 0.8611 | 0.8264 |

**S6 feasibility gate: FAIL** (failed: fixed_1:E1, fixed_1:depth, fixed_1:cost_per_engaged, fixed_4:depth, local_greedy:E1, local_greedy:depth, no_handoffs:E1, no_handoffs:P1, no_handoffs:depth, no_handoffs:cost_per_engaged, no_requests:depth, no_requests:cost_per_engaged)


If FAIL, the pipeline stops before cloning and PPO: the required advantage of coordination was not shown. Inspect the controls rather than relaxing the margins.
