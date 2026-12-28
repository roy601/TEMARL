# Role-separated CAM-LDS: original v1 network/PPO components

Exploratory validation only. S2/S3, three seeds; reused attacks, fresh draws. v1 IPPO is PARAMETER-SHARED with a local critic, not four independent networks. Input meanings adapt to this environment. CF adds simulator work. Cost/engaged is the primary efficiency metric; total cost is shown separately.

| Fold | Arm/control | Checkpoint | E1 | P1 | Depth | Actual cost/bundle | Cost/engaged |
|---|---|---|---:|---:|---:|---:|---:|
| S2 | v1_MAPPO | initial | 3.1944 | 0.1019 | 4.4352 | 15.6463 | 2.4239 |
| S2 | v1_MAPPO | final | 3.8056 | 0.0000 | 6.4028 | 2.6907 | 0.3551 |
| S2 | v1_MAPPO | selected | 3.8472 | 0.0000 | 6.1528 | 2.9444 | 0.3826 |
| S2 | v1_MAPPO_CF | initial | 3.1944 | 0.1019 | 4.4352 | 15.6463 | 2.4239 |
| S2 | v1_MAPPO_CF | final | 4.2870 | 0.0324 | 6.2500 | 2.5046 | 0.2908 |
| S2 | v1_MAPPO_CF | selected | 4.3148 | 0.0324 | 5.9491 | 3.7630 | 0.4290 |
| S2 | v1_IPPO | initial | 3.1944 | 0.1019 | 4.4352 | 15.6463 | 2.4239 |
| S2 | v1_IPPO | final | 4.0370 | 0.0046 | 6.4583 | 2.6602 | 0.3311 |
| S2 | v1_IPPO | selected | 4.0370 | 0.0046 | 6.4583 | 2.7824 | 0.3447 |
| S2 | v1_IPPO_CF | initial | 3.1944 | 0.1019 | 4.4352 | 15.6463 | 2.4239 |
| S2 | v1_IPPO_CF | final | 3.3519 | 0.0000 | 5.4352 | 6.9222 | 1.2064 |
| S2 | v1_IPPO_CF | selected | 3.2870 | 0.0000 | 5.4537 | 6.9000 | 1.2685 |
| S2 | fixed_1 | matched rule | 2.1667 | 0.0000 | 4.5000 | 8.9444 | 2.1572 |
| S2 | local_greedy | matched rule | 5.8194 | 0.0648 | 3.7546 | 20.2407 | 1.7600 |
| S2 | protocol | matched rule | 13.7778 | 0.5648 | 11.5833 | 20.2593 | 0.7363 |
| S2 | no_handoffs | matched rule | 4.1065 | 0.0648 | 5.5324 | 16.0620 | 1.9805 |
| S2 | idle_fixed_1 | matched rule | 2.1944 | 0.0000 | 4.7222 | 2.6361 | 0.6198 |
| S2 | idle_local_greedy | matched rule | 6.1157 | 0.0648 | 4.0602 | 13.4472 | 1.1007 |
| S2 | legacy_protocol | matched rule | 7.1389 | 0.2870 | 7.1343 | 21.0352 | 1.4945 |
| S2 | protocol_idle_only | matched rule | 13.7731 | 0.5648 | 11.5787 | 20.2593 | 0.7365 |
| S2 | protocol_legacy_offers | matched rule | 8.6481 | 0.3287 | 8.4491 | 14.4407 | 0.8371 |
| S3 | v1_MAPPO | initial | 2.8519 | 0.0741 | 4.7870 | 10.7139 | 2.0426 |
| S3 | v1_MAPPO | final | 4.2454 | 0.2222 | 6.6296 | 1.5833 | 0.1893 |
| S3 | v1_MAPPO | selected | 3.8241 | 0.1806 | 6.3102 | 1.5880 | 0.2077 |
| S3 | v1_MAPPO_CF | initial | 2.8519 | 0.0741 | 4.7870 | 10.7139 | 2.0426 |
| S3 | v1_MAPPO_CF | final | 4.1852 | 0.1806 | 6.4167 | 1.7306 | 0.2214 |
| S3 | v1_MAPPO_CF | selected | 3.6944 | 0.1667 | 6.0324 | 1.6241 | 0.2389 |
| S3 | v1_IPPO | initial | 2.8519 | 0.0741 | 4.7870 | 10.7139 | 2.0426 |
| S3 | v1_IPPO | final | 3.6019 | 0.1667 | 6.0000 | 1.6231 | 0.2253 |
| S3 | v1_IPPO | selected | 3.3796 | 0.1389 | 5.8102 | 1.7222 | 0.2581 |
| S3 | v1_IPPO_CF | initial | 2.8519 | 0.0741 | 4.7870 | 10.7139 | 2.0426 |
| S3 | v1_IPPO_CF | final | 2.9907 | 0.0556 | 5.3380 | 6.3741 | 1.0937 |
| S3 | v1_IPPO_CF | selected | 3.1620 | 0.0602 | 5.4537 | 6.3889 | 1.0345 |
| S3 | fixed_1 | matched rule | 2.5000 | 0.0000 | 4.8889 | 5.9333 | 1.1929 |
| S3 | local_greedy | matched rule | 5.0926 | 0.0926 | 3.5231 | 15.3741 | 1.5094 |
| S3 | protocol | matched rule | 10.4491 | 0.5509 | 8.8333 | 16.4639 | 0.7882 |
| S3 | no_handoffs | matched rule | 2.3657 | 0.1296 | 3.6852 | 11.5528 | 2.4391 |
| S3 | idle_fixed_1 | matched rule | 2.3889 | 0.0000 | 4.9630 | 1.7944 | 0.3826 |
| S3 | idle_local_greedy | matched rule | 4.9954 | 0.0926 | 3.3750 | 9.5185 | 0.9541 |
| S3 | legacy_protocol | matched rule | 4.4352 | 0.3056 | 5.1204 | 15.8981 | 1.7962 |
| S3 | protocol_idle_only | matched rule | 10.4398 | 0.5509 | 8.8241 | 16.4639 | 0.7888 |
| S3 | protocol_legacy_offers | matched rule | 4.5046 | 0.3102 | 5.3287 | 10.1222 | 1.1257 |
| overall | v1_MAPPO | initial | 3.0231 | 0.0880 | 4.6111 | 13.1801 | 2.2333 |
| overall | v1_MAPPO | final | 4.0255 | 0.1111 | 6.5162 | 2.1370 | 0.2722 |
| overall | v1_MAPPO | selected | 3.8356 | 0.0903 | 6.2315 | 2.2662 | 0.2951 |
| overall | v1_MAPPO_CF | initial | 3.0231 | 0.0880 | 4.6111 | 13.1801 | 2.2333 |
| overall | v1_MAPPO_CF | final | 4.2361 | 0.1065 | 6.3333 | 2.1176 | 0.2561 |
| overall | v1_MAPPO_CF | selected | 4.0046 | 0.0995 | 5.9907 | 2.6935 | 0.3340 |
| overall | v1_IPPO | initial | 3.0231 | 0.0880 | 4.6111 | 13.1801 | 2.2333 |
| overall | v1_IPPO | final | 3.8194 | 0.0856 | 6.2292 | 2.1417 | 0.2782 |
| overall | v1_IPPO | selected | 3.7083 | 0.0718 | 6.1343 | 2.2523 | 0.3014 |
| overall | v1_IPPO_CF | initial | 3.0231 | 0.0880 | 4.6111 | 13.1801 | 2.2333 |
| overall | v1_IPPO_CF | final | 3.1713 | 0.0278 | 5.3866 | 6.6481 | 1.1500 |
| overall | v1_IPPO_CF | selected | 3.2245 | 0.0301 | 5.4537 | 6.6444 | 1.1515 |
| overall | fixed_1 | matched rule | 2.3333 | 0.0000 | 4.6944 | 7.4389 | 1.6750 |
| overall | local_greedy | matched rule | 5.4560 | 0.0787 | 3.6389 | 17.8074 | 1.6347 |
| overall | protocol | matched rule | 12.1134 | 0.5579 | 10.2083 | 18.3616 | 0.7622 |
| overall | no_handoffs | matched rule | 3.2361 | 0.0972 | 4.6088 | 13.8074 | 2.2098 |
| overall | idle_fixed_1 | matched rule | 2.2917 | 0.0000 | 4.8426 | 2.2153 | 0.5012 |
| overall | idle_local_greedy | matched rule | 5.5556 | 0.0787 | 3.7176 | 11.4829 | 1.0274 |
| overall | legacy_protocol | matched rule | 5.7870 | 0.2963 | 6.1273 | 18.4667 | 1.6454 |
| overall | protocol_idle_only | matched rule | 12.1065 | 0.5579 | 10.2014 | 18.3616 | 0.7627 |
| overall | protocol_legacy_offers | matched rule | 6.5764 | 0.3194 | 6.8889 | 12.2815 | 0.9814 |

## Selected updates and compute

| Arm | Fold | Seed | Selected update | On-policy ticks | Commands | CF steps | Seconds |
|---|---|---:|---:|---:|---:|---:|---:|
| v1_MAPPO | S2 | 0 | 115 | 524288 | 838181 | 0 | 389.3 |
| v1_MAPPO_CF | S2 | 0 | 77 | 524288 | 836203 | 2097152 | 1015.0 |
| v1_IPPO | S2 | 0 | 128 | 524288 | 839409 | 0 | 289.8 |
| v1_IPPO_CF | S2 | 0 | 115 | 524288 | 840761 | 2097152 | 724.5 |
| v1_MAPPO | S3 | 0 | 115 | 524288 | 831152 | 0 | 357.7 |
| v1_MAPPO_CF | S3 | 0 | 38 | 524288 | 825470 | 2097152 | 940.7 |
| v1_IPPO | S3 | 0 | 102 | 524288 | 831760 | 0 | 260.6 |
| v1_IPPO_CF | S3 | 0 | 51 | 524288 | 831091 | 2097152 | 673.8 |
| v1_MAPPO | S2 | 1 | 64 | 524288 | 838418 | 0 | 394.9 |
| v1_MAPPO_CF | S2 | 1 | 77 | 524288 | 842013 | 2097152 | 994.3 |
| v1_IPPO | S2 | 1 | 102 | 524288 | 840157 | 0 | 290.8 |
| v1_IPPO_CF | S2 | 1 | 38 | 524288 | 842958 | 2097152 | 747.6 |
| v1_MAPPO | S3 | 1 | 77 | 524288 | 834549 | 0 | 356.7 |
| v1_MAPPO_CF | S3 | 1 | 64 | 524288 | 832541 | 2097152 | 929.9 |
| v1_IPPO | S3 | 1 | 102 | 524288 | 831903 | 0 | 260.9 |
| v1_IPPO_CF | S3 | 1 | 77 | 524288 | 834758 | 2097152 | 667.0 |
| v1_MAPPO | S2 | 2 | 128 | 524288 | 842225 | 0 | 385.3 |
| v1_MAPPO_CF | S2 | 2 | 38 | 524288 | 844375 | 2097152 | 1023.5 |
| v1_IPPO | S2 | 2 | 90 | 524288 | 841646 | 0 | 291.7 |
| v1_IPPO_CF | S2 | 2 | 64 | 524288 | 848466 | 2097152 | 714.0 |
| v1_MAPPO | S3 | 2 | 128 | 524288 | 832732 | 0 | 353.5 |
| v1_MAPPO_CF | S3 | 2 | 26 | 524288 | 835319 | 2097152 | 938.8 |
| v1_IPPO | S3 | 2 | 115 | 524288 | 833423 | 0 | 257.5 |
| v1_IPPO_CF | S3 | 2 | 128 | 524288 | 838654 | 2097152 | 638.8 |

## All paired selected-policy differences

| Fold | Contrast | E1: seeds 0/1/2 | P1: seeds 0/1/2 | Depth: seeds 0/1/2 | Actual cost: seeds 0/1/2 |
|---|---|---|---|---|---|
| S2 | v1_MAPPO minus v1_IPPO | +0.0972 / -0.0694 / -0.5972 | -0.0139 / +0.0000 / +0.0000 | +0.0278 / -0.5000 / -0.4444 | +0.3389 / +0.2750 / -0.1278 |
| S2 | v1_MAPPO_CF minus v1_IPPO_CF | +0.8056 / -0.2500 / +2.5278 | +0.0833 / +0.0000 / +0.0139 | -1.2778 / +0.1389 / +2.6250 | +1.2250 / -7.3778 / -3.2583 |
| S2 | v1_MAPPO_CF minus v1_MAPPO | +1.0833 / -0.1667 / +0.4861 | +0.0833 / +0.0000 / +0.0139 | -1.3472 / +0.2361 / +0.5000 | +0.8000 / -1.0694 / +2.7250 |
| S2 | v1_IPPO_CF minus v1_IPPO | +0.3750 / +0.0139 / -2.6389 | -0.0139 / +0.0000 / +0.0000 | -0.0417 / -0.4028 / -2.5694 | -0.0861 / +6.5833 / +5.8556 |
| S3 | v1_MAPPO minus v1_IPPO | +0.6667 / +0.0694 / +0.5972 | +0.0417 / +0.0000 / +0.0833 | +0.8611 / +0.1389 / +0.5000 | +0.0806 / -0.2694 / -0.2139 |
| S3 | v1_MAPPO_CF minus v1_IPPO_CF | +0.4444 / +0.6667 / +0.4861 | +0.1667 / +0.0694 / +0.0833 | +0.2778 / +0.8333 / +0.6250 | -4.6972 / -5.9500 / -3.6472 |
| S3 | v1_MAPPO_CF minus v1_MAPPO | -0.7778 / +0.8333 / -0.4444 | -0.0417 / +0.0833 / -0.0833 | -1.0833 / +0.5139 / -0.2639 | -0.3806 / -0.3528 / +0.8417 |
| S3 | v1_IPPO_CF minus v1_IPPO | -0.5556 / +0.2361 / -0.3333 | -0.1667 / +0.0139 / -0.0833 | -0.5000 / -0.1806 / -0.3889 | +4.3972 / +5.3278 / +4.2750 |

No significance or guaranteed superiority claim. Stage-2 collection requires actions from distinct agents, but independent learners can still discover coordinated policies. A feasibility gate against tested rules is not a mathematical lower bound on every noncommunicating policy.
