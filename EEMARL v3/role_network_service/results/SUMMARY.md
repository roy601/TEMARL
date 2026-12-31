# Service-aware collector admission and exposure sensitivity

No training. Same K, price table, hosting floor, preparation duration, route limits and matched draws.
Primary beta=0.2, failed_scale=1.0. Other settings are sensitivities, not a search for a winning model.

| Fold | Setting | Method | E1 | P1 | Depth | Cost/bundle | Cost/engaged | Exposure | Handoffs |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| S2 | beta0.1_failed0.5 | current | 7.2611 | 0.3597 | 6.0819 | 20.0142 | 1.4083 | 0.4292 | 0.7972 |
| S2 | beta0.1_failed0.5 | service_aware | 5.6611 | 0.3292 | 4.6889 | 19.6558 | 1.7771 | 0.4500 | 0.8139 |
| S2 | beta0.1_failed0.5 | service_aware_own | 7.2611 | 0.3597 | 6.0778 | 20.0186 | 1.4087 | 0.4292 | 0.7944 |
| S2 | beta0.1_failed0.5 | fixed_4 | 4.8417 | 0.1583 | 6.4500 | 10.4611 | 1.1085 | 0.2250 | 0.0000 |
| S2 | beta0.1_failed1.0 | current | 6.6972 | 0.3000 | 5.7028 | 19.2978 | 1.4727 | 0.5708 | 0.7611 |
| S2 | beta0.1_failed1.0 | service_aware | 4.9958 | 0.2264 | 4.1625 | 18.4056 | 1.8823 | 0.6292 | 0.8028 |
| S2 | beta0.1_failed1.0 | service_aware_own | 6.6958 | 0.3000 | 5.7000 | 19.3028 | 1.4738 | 0.5708 | 0.7583 |
| S2 | beta0.1_failed1.0 | fixed_4 | 4.8417 | 0.1583 | 6.4500 | 10.4611 | 1.1085 | 0.2250 | 0.0000 |
| S2 | beta0.2_failed0.5 | current | 6.0722 | 0.2139 | 5.2083 | 18.3947 | 1.5501 | 0.6667 | 0.7139 |
| S2 | beta0.2_failed0.5 | service_aware | 4.5347 | 0.1736 | 3.8653 | 17.7931 | 2.0181 | 0.6972 | 0.7444 |
| S2 | beta0.2_failed0.5 | service_aware_own | 6.0736 | 0.2139 | 5.2083 | 18.4008 | 1.5503 | 0.6667 | 0.7111 |
| S2 | beta0.2_failed0.5 | fixed_4 | 4.1333 | 0.0917 | 5.5083 | 10.1111 | 1.2567 | 0.4167 | 0.0000 |
| S2 | beta0.2_failed1.0 | current | 4.9389 | 0.1278 | 4.3528 | 17.3133 | 1.7839 | 0.7958 | 0.6111 |
| S2 | beta0.2_failed1.0 | service_aware | 3.8681 | 0.1167 | 3.3611 | 16.8814 | 2.2276 | 0.8083 | 0.6361 |
| S2 | beta0.2_failed1.0 | service_aware_own | 4.9403 | 0.1278 | 4.3708 | 17.3144 | 1.7839 | 0.7958 | 0.6111 |
| S2 | beta0.2_failed1.0 | fixed_4 | 4.1333 | 0.0917 | 5.5083 | 10.1111 | 1.2567 | 0.4167 | 0.0000 |
| S2 | beta0.4_failed0.5 | current | 4.0542 | 0.0667 | 3.5528 | 16.3783 | 2.0544 | 0.8569 | 0.4861 |
| S2 | beta0.4_failed0.5 | service_aware | 3.4167 | 0.0778 | 2.9569 | 16.2656 | 2.4324 | 0.8583 | 0.4861 |
| S2 | beta0.4_failed0.5 | service_aware_own | 4.0569 | 0.0667 | 3.5708 | 16.3803 | 2.0540 | 0.8569 | 0.4861 |
| S2 | beta0.4_failed0.5 | fixed_4 | 3.2917 | 0.0583 | 4.7167 | 9.6978 | 1.5414 | 0.5667 | 0.0000 |
| S2 | beta0.4_failed1.0 | current | 2.9556 | 0.0111 | 2.3319 | 15.4472 | 2.6973 | 0.9389 | 0.2417 |
| S2 | beta0.4_failed1.0 | service_aware | 2.7319 | 0.0222 | 2.0889 | 15.4622 | 2.8670 | 0.9389 | 0.2417 |
| S2 | beta0.4_failed1.0 | service_aware_own | 2.9583 | 0.0111 | 2.3500 | 15.4392 | 2.6950 | 0.9389 | 0.2417 |
| S2 | beta0.4_failed1.0 | fixed_4 | 3.2917 | 0.0583 | 4.7167 | 9.6978 | 1.5414 | 0.5667 | 0.0000 |
| S3 | beta0.1_failed0.5 | current | 4.3681 | 0.2833 | 3.6389 | 14.3014 | 1.6797 | 0.2597 | 0.4222 |
| S3 | beta0.1_failed0.5 | service_aware | 4.4417 | 0.2847 | 3.6028 | 14.3567 | 1.6584 | 0.2500 | 0.4139 |
| S3 | beta0.1_failed0.5 | service_aware_own | 4.3681 | 0.2833 | 3.6403 | 14.3153 | 1.6813 | 0.2597 | 0.4194 |
| S3 | beta0.1_failed0.5 | fixed_4 | 4.0250 | 0.2583 | 5.8917 | 7.9778 | 1.0181 | 0.2167 | 0.0000 |
| S3 | beta0.1_failed1.0 | current | 4.0583 | 0.2597 | 3.4222 | 13.8894 | 1.7655 | 0.3806 | 0.3806 |
| S3 | beta0.1_failed1.0 | service_aware | 4.1431 | 0.2625 | 3.4139 | 13.9489 | 1.7366 | 0.3681 | 0.3778 |
| S3 | beta0.1_failed1.0 | service_aware_own | 4.0597 | 0.2597 | 3.4250 | 13.9044 | 1.7666 | 0.3806 | 0.3778 |
| S3 | beta0.1_failed1.0 | fixed_4 | 4.0250 | 0.2583 | 5.8917 | 7.9778 | 1.0181 | 0.2167 | 0.0000 |
| S3 | beta0.2_failed0.5 | current | 3.7472 | 0.2042 | 3.1333 | 13.3131 | 1.8260 | 0.4569 | 0.3222 |
| S3 | beta0.2_failed0.5 | service_aware | 3.8292 | 0.2083 | 3.1319 | 13.3622 | 1.7956 | 0.4361 | 0.3222 |
| S3 | beta0.2_failed0.5 | service_aware_own | 3.7514 | 0.2042 | 3.1403 | 13.3217 | 1.8250 | 0.4556 | 0.3222 |
| S3 | beta0.2_failed0.5 | fixed_4 | 3.6250 | 0.2333 | 5.2750 | 7.8333 | 1.1226 | 0.4000 | 0.0000 |
| S3 | beta0.2_failed1.0 | current | 3.2528 | 0.1278 | 2.6056 | 12.5467 | 1.9740 | 0.5889 | 0.2417 |
| S3 | beta0.2_failed1.0 | service_aware | 3.2792 | 0.1278 | 2.5972 | 12.5569 | 1.9654 | 0.5806 | 0.2417 |
| S3 | beta0.2_failed1.0 | service_aware_own | 3.2569 | 0.1278 | 2.6111 | 12.5475 | 1.9712 | 0.5875 | 0.2444 |
| S3 | beta0.2_failed1.0 | fixed_4 | 3.6250 | 0.2333 | 5.2750 | 7.8333 | 1.1226 | 0.4000 | 0.0000 |
| S3 | beta0.4_failed0.5 | current | 2.9069 | 0.0875 | 2.2792 | 11.9131 | 2.0908 | 0.6333 | 0.1806 |
| S3 | beta0.4_failed0.5 | service_aware | 2.9431 | 0.1000 | 2.2986 | 12.0117 | 2.0896 | 0.6278 | 0.1806 |
| S3 | beta0.4_failed0.5 | service_aware_own | 2.9069 | 0.0875 | 2.2792 | 11.9131 | 2.0908 | 0.6333 | 0.1806 |
| S3 | beta0.4_failed0.5 | fixed_4 | 2.9250 | 0.1750 | 4.5083 | 7.4133 | 1.3558 | 0.5500 | 0.0000 |
| S3 | beta0.4_failed1.0 | current | 2.5319 | 0.0417 | 1.7986 | 11.3272 | 2.2611 | 0.7083 | 0.1028 |
| S3 | beta0.4_failed1.0 | service_aware | 2.5569 | 0.0542 | 1.8250 | 11.4122 | 2.2571 | 0.7083 | 0.1028 |
| S3 | beta0.4_failed1.0 | service_aware_own | 2.5319 | 0.0417 | 1.7986 | 11.3272 | 2.2611 | 0.7083 | 0.1028 |
| S3 | beta0.4_failed1.0 | fixed_4 | 2.9250 | 0.1750 | 4.5083 | 7.4133 | 1.3558 | 0.5500 | 0.0000 |
| S6 | beta0.1_failed0.5 | current | 6.9653 | 0.3847 | 6.6639 | 17.2539 | 1.2547 | 0.4250 | 0.8667 |
| S6 | beta0.1_failed0.5 | service_aware | 5.5583 | 0.3542 | 5.3861 | 16.9094 | 1.5345 | 0.4333 | 0.8778 |
| S6 | beta0.1_failed0.5 | service_aware_own | 6.9639 | 0.3847 | 6.6625 | 17.2733 | 1.2565 | 0.4250 | 0.8639 |
| S6 | beta0.1_failed0.5 | fixed_4 | 6.2250 | 0.4000 | 8.2333 | 10.6644 | 0.8657 | 0.2083 | 0.0000 |
| S6 | beta0.1_failed1.0 | current | 6.5222 | 0.3444 | 6.3528 | 16.7542 | 1.3065 | 0.4931 | 0.8333 |
| S6 | beta0.1_failed1.0 | service_aware | 4.9819 | 0.2708 | 4.9222 | 15.9147 | 1.6089 | 0.5403 | 0.8750 |
| S6 | beta0.1_failed1.0 | service_aware_own | 6.5236 | 0.3444 | 6.3514 | 16.7853 | 1.3087 | 0.4931 | 0.8306 |
| S6 | beta0.1_failed1.0 | fixed_4 | 6.2250 | 0.4000 | 8.2333 | 10.6644 | 0.8657 | 0.2083 | 0.0000 |
| S6 | beta0.2_failed0.5 | current | 5.8931 | 0.2625 | 5.7972 | 15.9775 | 1.3963 | 0.5944 | 0.7556 |
| S6 | beta0.2_failed0.5 | service_aware | 4.4931 | 0.2222 | 4.5500 | 15.3619 | 1.7366 | 0.6056 | 0.7917 |
| S6 | beta0.2_failed0.5 | service_aware_own | 5.9014 | 0.2625 | 5.8028 | 16.0044 | 1.3967 | 0.5931 | 0.7556 |
| S6 | beta0.2_failed0.5 | fixed_4 | 5.3417 | 0.3083 | 7.1083 | 10.3078 | 0.9790 | 0.3917 | 0.0000 |
| S6 | beta0.2_failed1.0 | current | 4.7542 | 0.1639 | 4.7778 | 14.8847 | 1.5983 | 0.7097 | 0.6111 |
| S6 | beta0.2_failed1.0 | service_aware | 3.7319 | 0.1431 | 3.8472 | 14.3714 | 1.9438 | 0.7139 | 0.6389 |
| S6 | beta0.2_failed1.0 | service_aware_own | 4.7597 | 0.1639 | 4.8028 | 14.8822 | 1.5967 | 0.7083 | 0.6139 |
| S6 | beta0.2_failed1.0 | fixed_4 | 5.3417 | 0.3083 | 7.1083 | 10.3078 | 0.9790 | 0.3917 | 0.0000 |
| S6 | beta0.4_failed0.5 | current | 3.9542 | 0.1042 | 3.9458 | 14.0894 | 1.8125 | 0.7556 | 0.5056 |
| S6 | beta0.4_failed0.5 | service_aware | 3.3111 | 0.1083 | 3.3708 | 13.9369 | 2.1506 | 0.7542 | 0.5028 |
| S6 | beta0.4_failed0.5 | service_aware_own | 3.9569 | 0.1042 | 3.9639 | 14.0914 | 1.8121 | 0.7556 | 0.5056 |
| S6 | beta0.4_failed0.5 | fixed_4 | 4.1417 | 0.2167 | 5.8750 | 9.8344 | 1.2427 | 0.5667 | 0.0000 |
| S6 | beta0.4_failed1.0 | current | 2.9542 | 0.0431 | 2.7042 | 13.2644 | 2.3329 | 0.8097 | 0.2583 |
| S6 | beta0.4_failed1.0 | service_aware | 2.7069 | 0.0472 | 2.4708 | 13.2081 | 2.4843 | 0.8083 | 0.2583 |
| S6 | beta0.4_failed1.0 | service_aware_own | 2.9569 | 0.0431 | 2.7222 | 13.2564 | 2.3306 | 0.8097 | 0.2583 |
| S6 | beta0.4_failed1.0 | fixed_4 | 4.1417 | 0.2167 | 5.8750 | 9.8344 | 1.2427 | 0.5667 | 0.0000 |

Profiles are selected from previously observed labels before admission; no current command, goal, target or random draw enters the policy.
service_aware uses the sender past-context packet; service_aware_own uses receiver history only. Both can use all supported collector profiles.
The primary current and fixed_4 trajectories must match the saved ACK audit exactly.
Admission service stays fixed through reservation and collection. Low-price profiles still reserve K and pay the original high-host price while preparing, reserved and hosted.
This adds a declared configurable-service hosting capability; it is not a claim about a better MARL algorithm.
Fold values average seed-level paired outcomes on reused validation attacks. No automatic PASS, significance, best-setting selection or unseen-attack claim.
