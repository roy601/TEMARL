# Role network v0.3: protocol BC then PPO

Exploratory validation only. S2/S3, three seeds; reused attacks, fresh draws. v1 IPPO is PARAMETER-SHARED with a local critic, not four independent networks. Input meanings adapt to this environment. CF adds simulator work. Cost/engaged is the primary efficiency metric; total cost is shown separately.

| Fold | Arm/control | Checkpoint | E1 | P1 | Depth | Actual cost/bundle | Cost/engaged |
|---|---|---|---:|---:|---:|---:|---:|
| S2 | v1_MAPPO | initial | 13.7778 | 0.5648 | 11.5833 | 20.2870 | 0.7373 |
| S2 | v1_MAPPO | final | 13.4120 | 0.5417 | 11.5741 | 18.2065 | 0.6789 |
| S2 | v1_MAPPO | selected | 13.8194 | 0.5648 | 11.6481 | 19.9491 | 0.7221 |
| S2 | v1_MAPPO_CF | initial | 13.7778 | 0.5648 | 11.5833 | 20.2870 | 0.7373 |
| S2 | v1_MAPPO_CF | final | 13.5509 | 0.5278 | 11.3241 | 18.4676 | 0.6842 |
| S2 | v1_MAPPO_CF | selected | 13.8611 | 0.5556 | 11.6250 | 19.4583 | 0.7013 |
| S2 | v1_IPPO | initial | 13.7778 | 0.5648 | 11.5833 | 20.2870 | 0.7373 |
| S2 | v1_IPPO | final | 13.7222 | 0.5509 | 11.4722 | 18.6056 | 0.6779 |
| S2 | v1_IPPO | selected | 14.0093 | 0.5694 | 11.7870 | 19.5806 | 0.6986 |
| S2 | v1_IPPO_CF | initial | 13.7778 | 0.5648 | 11.5833 | 20.2870 | 0.7373 |
| S2 | v1_IPPO_CF | final | 6.2222 | 0.2083 | 6.8426 | 11.3769 | 0.9829 |
| S2 | v1_IPPO_CF | selected | 13.7824 | 0.5648 | 11.5833 | 20.2537 | 0.7358 |
| S2 | fixed_1 | matched rule | 2.1667 | 0.0000 | 4.5000 | 8.9444 | 2.1572 |
| S2 | local_greedy | matched rule | 5.8194 | 0.0648 | 3.7546 | 20.2407 | 1.7600 |
| S2 | protocol | matched rule | 13.7778 | 0.5648 | 11.5833 | 20.2593 | 0.7363 |
| S2 | no_handoffs | matched rule | 4.1065 | 0.0648 | 5.5324 | 16.0620 | 1.9805 |
| S2 | idle_fixed_1 | matched rule | 2.1944 | 0.0000 | 4.7222 | 2.6361 | 0.6198 |
| S2 | idle_local_greedy | matched rule | 6.1157 | 0.0648 | 4.0602 | 13.4472 | 1.1007 |
| S2 | legacy_protocol | matched rule | 7.1389 | 0.2870 | 7.1343 | 21.0352 | 1.4945 |
| S2 | protocol_idle_only | matched rule | 13.7731 | 0.5648 | 11.5787 | 20.2593 | 0.7365 |
| S2 | protocol_legacy_offers | matched rule | 8.6481 | 0.3287 | 8.4491 | 14.4407 | 0.8371 |
| S3 | v1_MAPPO | initial | 10.4398 | 0.5509 | 8.8241 | 16.4639 | 0.7888 |
| S3 | v1_MAPPO | final | 10.5972 | 0.6296 | 9.1852 | 13.7852 | 0.6500 |
| S3 | v1_MAPPO | selected | 10.4120 | 0.6019 | 9.0787 | 14.4074 | 0.6902 |
| S3 | v1_MAPPO_CF | initial | 10.4398 | 0.5509 | 8.8241 | 16.4639 | 0.7888 |
| S3 | v1_MAPPO_CF | final | 11.3148 | 0.6852 | 9.8241 | 15.5889 | 0.6915 |
| S3 | v1_MAPPO_CF | selected | 11.0370 | 0.6806 | 9.6435 | 14.6926 | 0.6666 |
| S3 | v1_IPPO | initial | 10.4398 | 0.5509 | 8.8241 | 16.4639 | 0.7888 |
| S3 | v1_IPPO | final | 11.0370 | 0.6481 | 9.6296 | 14.6935 | 0.6660 |
| S3 | v1_IPPO | selected | 10.7037 | 0.5972 | 9.2963 | 14.4241 | 0.6764 |
| S3 | v1_IPPO_CF | initial | 10.4398 | 0.5509 | 8.8241 | 16.4639 | 0.7888 |
| S3 | v1_IPPO_CF | final | 6.5833 | 0.3472 | 7.2546 | 12.9389 | 0.9684 |
| S3 | v1_IPPO_CF | selected | 10.1991 | 0.5185 | 8.6435 | 15.8954 | 0.7797 |
| S3 | fixed_1 | matched rule | 2.5000 | 0.0000 | 4.8889 | 5.9333 | 1.1929 |
| S3 | local_greedy | matched rule | 5.0926 | 0.0926 | 3.5231 | 15.3741 | 1.5094 |
| S3 | protocol | matched rule | 10.4491 | 0.5509 | 8.8333 | 16.4639 | 0.7882 |
| S3 | no_handoffs | matched rule | 2.3657 | 0.1296 | 3.6852 | 11.5528 | 2.4391 |
| S3 | idle_fixed_1 | matched rule | 2.3889 | 0.0000 | 4.9630 | 1.7944 | 0.3826 |
| S3 | idle_local_greedy | matched rule | 4.9954 | 0.0926 | 3.3750 | 9.5185 | 0.9541 |
| S3 | legacy_protocol | matched rule | 4.4352 | 0.3056 | 5.1204 | 15.8981 | 1.7962 |
| S3 | protocol_idle_only | matched rule | 10.4398 | 0.5509 | 8.8241 | 16.4639 | 0.7888 |
| S3 | protocol_legacy_offers | matched rule | 4.5046 | 0.3102 | 5.3287 | 10.1222 | 1.1257 |
| overall | v1_MAPPO | initial | 12.1088 | 0.5579 | 10.2037 | 18.3755 | 0.7630 |
| overall | v1_MAPPO | final | 12.0046 | 0.5856 | 10.3796 | 15.9958 | 0.6645 |
| overall | v1_MAPPO | selected | 12.1157 | 0.5833 | 10.3634 | 17.1782 | 0.7061 |
| overall | v1_MAPPO_CF | initial | 12.1088 | 0.5579 | 10.2037 | 18.3755 | 0.7630 |
| overall | v1_MAPPO_CF | final | 12.4329 | 0.6065 | 10.5741 | 17.0282 | 0.6879 |
| overall | v1_MAPPO_CF | selected | 12.4491 | 0.6181 | 10.6343 | 17.0755 | 0.6840 |
| overall | v1_IPPO | initial | 12.1088 | 0.5579 | 10.2037 | 18.3755 | 0.7630 |
| overall | v1_IPPO | final | 12.3796 | 0.5995 | 10.5509 | 16.6495 | 0.6719 |
| overall | v1_IPPO | selected | 12.3565 | 0.5833 | 10.5417 | 17.0023 | 0.6875 |
| overall | v1_IPPO_CF | initial | 12.1088 | 0.5579 | 10.2037 | 18.3755 | 0.7630 |
| overall | v1_IPPO_CF | final | 6.4028 | 0.2778 | 7.0486 | 12.1579 | 0.9756 |
| overall | v1_IPPO_CF | selected | 11.9907 | 0.5417 | 10.1134 | 18.0745 | 0.7577 |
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
| v1_MAPPO | S2 | 0 | 0 | 524288 | 820675 | 0 | 421.3 |
| v1_MAPPO_CF | S2 | 0 | 0 | 524288 | 820329 | 2097152 | 1049.9 |
| v1_IPPO | S2 | 0 | 64 | 524288 | 821312 | 0 | 328.6 |
| v1_IPPO_CF | S2 | 0 | 13 | 524288 | 817385 | 2097152 | 711.3 |
| v1_MAPPO | S3 | 0 | 128 | 524288 | 809291 | 0 | 400.3 |
| v1_MAPPO_CF | S3 | 0 | 115 | 524288 | 807534 | 2097152 | 1002.9 |
| v1_IPPO | S3 | 0 | 102 | 524288 | 807784 | 0 | 307.2 |
| v1_IPPO_CF | S3 | 0 | 0 | 524288 | 811400 | 2097152 | 701.9 |
| v1_MAPPO | S2 | 1 | 51 | 524288 | 820987 | 0 | 418.5 |
| v1_MAPPO_CF | S2 | 1 | 128 | 524288 | 820188 | 2097152 | 1040.2 |
| v1_IPPO | S2 | 1 | 128 | 524288 | 823141 | 0 | 328.5 |
| v1_IPPO_CF | S2 | 1 | 13 | 524288 | 822120 | 2097152 | 712.8 |
| v1_MAPPO | S3 | 1 | 51 | 524288 | 809162 | 0 | 402.4 |
| v1_MAPPO_CF | S3 | 1 | 90 | 524288 | 807415 | 2097152 | 998.0 |
| v1_IPPO | S3 | 1 | 90 | 524288 | 810399 | 0 | 308.2 |
| v1_IPPO_CF | S3 | 1 | 0 | 524288 | 808036 | 2097152 | 667.1 |
| v1_MAPPO | S2 | 2 | 0 | 524288 | 819587 | 0 | 414.7 |
| v1_MAPPO_CF | S2 | 2 | 0 | 524288 | 821971 | 2097152 | 1039.2 |
| v1_IPPO | S2 | 2 | 0 | 524288 | 819374 | 0 | 325.0 |
| v1_IPPO_CF | S2 | 2 | 0 | 524288 | 819291 | 2097152 | 706.0 |
| v1_MAPPO | S3 | 2 | 128 | 524288 | 806840 | 0 | 402.2 |
| v1_MAPPO_CF | S3 | 2 | 115 | 524288 | 808730 | 2097152 | 1006.2 |
| v1_IPPO | S3 | 2 | 64 | 524288 | 805636 | 0 | 314.0 |
| v1_IPPO_CF | S3 | 2 | 26 | 524288 | 804688 | 2097152 | 674.8 |

## All paired selected-policy differences

| Fold | Contrast | E1: seeds 0/1/2 | P1: seeds 0/1/2 | Depth: seeds 0/1/2 | Actual cost: seeds 0/1/2 |
|---|---|---|---|---|---|
| S2 | v1_MAPPO minus v1_IPPO | -0.0972 / -0.4722 / +0.0000 | -0.0139 / +0.0000 / +0.0000 | -0.0833 / -0.3333 / +0.0000 | +0.8194 / +0.2861 / +0.0000 |
| S2 | v1_MAPPO_CF minus v1_IPPO_CF | +0.0000 / +0.2361 / +0.0000 | +0.0000 / -0.0278 / +0.0000 | +0.0000 / +0.1250 / +0.0000 | +0.0000 / -2.3861 / +0.0000 |
| S2 | v1_MAPPO_CF minus v1_MAPPO | +0.0000 / +0.1250 / +0.0000 | +0.0000 / -0.0278 / +0.0000 | +0.0000 / -0.0694 / +0.0000 | +0.0000 / -1.4722 / +0.0000 |
| S2 | v1_IPPO_CF minus v1_IPPO | -0.0972 / -0.5833 / +0.0000 | -0.0139 / +0.0000 / +0.0000 | -0.0833 / -0.5278 / +0.0000 | +0.8194 / +1.2000 / +0.0000 |
| S3 | v1_MAPPO minus v1_IPPO | -0.0833 / -1.1667 / +0.3750 | +0.0000 / -0.1250 / +0.1389 | -0.0556 / -0.9167 / +0.3194 | -0.8250 / +1.6861 / -0.9111 |
| S3 | v1_MAPPO_CF minus v1_IPPO_CF | +0.3056 / +1.5278 / +0.6806 | +0.0972 / +0.2361 / +0.1528 | +0.5278 / +1.5139 / +0.9583 | -1.8528 / -1.8389 / +0.0833 |
| S3 | v1_MAPPO_CF minus v1_MAPPO | +0.4583 / +0.8333 / +0.5833 | +0.0833 / +0.0833 / +0.0694 | +0.3194 / +0.3750 / +1.0000 | +1.6083 / -2.4944 / +1.7417 |
| S3 | v1_IPPO_CF minus v1_IPPO | +0.0694 / -1.8611 / +0.2778 | -0.0139 / -0.2778 / +0.0556 | -0.2639 / -2.0556 / +0.3611 | +2.6361 / +1.0306 / +0.7472 |

No significance or guaranteed superiority claim. Stage-2 collection requires actions from distinct agents, but independent learners can still discover coordinated policies. A feasibility gate against tested rules is not a mathematical lower bound on every noncommunicating policy.

## PPO contribution on matched report draws
All four margins required separately on each fold mean. Update zero means the BC clone was retained. Lower cost/engaged is better. This is exploratory, with a synthetic 29-node graph and full-image decoy assumption. IPPO_CF is diagnostic only. The protocol sacrifices efficiency relative to idle_fixed_1.

| Fold | Arm | BC retained | Handoffs | Collection commands | E1 gain vs rule | P1 gain | Depth gain | Cost/engaged change | All margins |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| S2 | v1_MAPPO | 2/3 | 1.722 | 27.037 | +0.042 | +0.0000 | +0.065 | -1.93% | False |
| S3 | v1_MAPPO | 0/3 | 1.324 | 19.009 | -0.037 | +0.0509 | +0.245 | -12.43% | False |
| S2 | v1_MAPPO_CF | 2/3 | 1.639 | 26.509 | +0.083 | -0.0093 | +0.042 | -4.75% | False |
| S3 | v1_MAPPO_CF | 0/3 | 1.361 | 18.759 | +0.588 | +0.1296 | +0.810 | -15.42% | True |
| S2 | v1_IPPO | 1/3 | 1.657 | 26.750 | +0.231 | +0.0046 | +0.204 | -5.12% | False |
| S3 | v1_IPPO | 0/3 | 1.315 | 18.935 | +0.255 | +0.0463 | +0.463 | -14.18% | False |
| S2 | v1_IPPO_CF | 1/3 | 1.713 | 26.954 | +0.005 | +0.0000 | +0.000 | -0.07% | False |
| S3 | v1_IPPO_CF | 2/3 | 1.370 | 19.722 | -0.250 | -0.0324 | -0.190 | -1.07% | False |

## Coordination retention (mean per bundle)

| Arm | Policy | Handoffs | Collection commands | E1 | P1 |
|---|---|---:|---:|---:|---:|
| v1_MAPPO | initial | 1.5602 | 23.7176 | 12.1088 | 0.5579 |
| v1_MAPPO | final | 1.4630 | 21.9352 | 12.0046 | 0.5856 |
| v1_MAPPO | selected | 1.5231 | 23.0231 | 12.1157 | 0.5833 |
| v1_MAPPO | muted | 0.0000 | 0.0000 | 3.5000 | 0.1250 |
| v1_MAPPO | no_handoffs | 0.0000 | 0.0000 | 3.4722 | 0.1227 |
| v1_MAPPO_CF | initial | 1.5602 | 23.7176 | 12.1088 | 0.5579 |
| v1_MAPPO_CF | final | 1.4722 | 21.6481 | 12.4329 | 0.6065 |
| v1_MAPPO_CF | selected | 1.5000 | 22.6343 | 12.4491 | 0.6181 |
| v1_MAPPO_CF | muted | 0.0000 | 0.0000 | 3.8287 | 0.1366 |
| v1_MAPPO_CF | no_handoffs | 0.0000 | 0.0000 | 3.8194 | 0.1366 |
| v1_IPPO | initial | 1.5602 | 23.7176 | 12.1088 | 0.5579 |
| v1_IPPO | final | 1.4954 | 22.5324 | 12.3796 | 0.5995 |
| v1_IPPO | selected | 1.4861 | 22.8426 | 12.3565 | 0.5833 |
| v1_IPPO | muted | 0.0000 | 0.0000 | 3.4560 | 0.0903 |
| v1_IPPO | no_handoffs | 0.0000 | 0.0000 | 3.4583 | 0.0903 |
| v1_IPPO_CF | initial | 1.5602 | 23.7176 | 12.1088 | 0.5579 |
| v1_IPPO_CF | final | 0.5231 | 5.7685 | 6.4028 | 0.2778 |
| v1_IPPO_CF | selected | 1.5417 | 23.3380 | 11.9907 | 0.5417 |
| v1_IPPO_CF | muted | 0.0000 | 0.0000 | 3.2130 | 0.0787 |
| v1_IPPO_CF | no_handoffs | 0.0000 | 0.0000 | 3.2176 | 0.0787 |

## Protocol efficiency and cold-start references

The idle fixed-low rule was cheaper per engagement in the earlier pilot. Cold-start rows below use v0.2 selected checkpoints on the same validation draws. BC demonstration work is additional to the matched PPO budget.

| Arm | Previous E1 | Previous P1 | Previous depth | Previous cost/engaged |
|---|---:|---:|---:|---:|
| v1_MAPPO | 3.8356 | 0.0903 | 6.2315 | 0.2951 |
| v1_MAPPO_CF | 4.0046 | 0.0995 | 5.9907 | 0.3340 |
| v1_IPPO | 3.7083 | 0.0718 | 6.1343 | 0.3014 |
| v1_IPPO_CF | 3.2245 | 0.0301 | 5.4537 | 1.1515 |

## High service usage and training handoffs

| Arm | Fold | Seed | High proposals first 5 | High proposals last 20 | Handoffs in training |
|---|---|---:|---:|---:|---:|
| v1_MAPPO | S2 | 0 | 34.706% | 23.272% | 20212 |
| v1_MAPPO_CF | S2 | 0 | 34.706% | 22.141% | 18466 |
| v1_IPPO | S2 | 0 | 34.706% | 22.149% | 19848 |
| v1_IPPO_CF | S2 | 0 | 34.706% | 11.967% | 12503 |
| v1_MAPPO | S3 | 0 | 34.231% | 23.212% | 19700 |
| v1_MAPPO_CF | S3 | 0 | 34.231% | 22.702% | 18644 |
| v1_IPPO | S3 | 0 | 34.231% | 22.815% | 19520 |
| v1_IPPO_CF | S3 | 0 | 34.231% | 19.308% | 15020 |
| v1_MAPPO | S2 | 1 | 35.238% | 22.234% | 19869 |
| v1_MAPPO_CF | S2 | 1 | 35.238% | 21.530% | 17534 |
| v1_IPPO | S2 | 1 | 35.238% | 22.587% | 19746 |
| v1_IPPO_CF | S2 | 1 | 35.238% | 12.469% | 11732 |
| v1_MAPPO | S3 | 1 | 35.393% | 23.035% | 19579 |
| v1_MAPPO_CF | S3 | 1 | 35.393% | 21.380% | 17750 |
| v1_IPPO | S3 | 1 | 35.393% | 22.450% | 19449 |
| v1_IPPO_CF | S3 | 1 | 35.393% | 10.532% | 12312 |
| v1_MAPPO | S2 | 2 | 33.411% | 22.633% | 19692 |
| v1_MAPPO_CF | S2 | 2 | 33.411% | 21.271% | 17464 |
| v1_IPPO | S2 | 2 | 33.411% | 22.861% | 19573 |
| v1_IPPO_CF | S2 | 2 | 33.411% | 8.325% | 11039 |
| v1_MAPPO | S3 | 2 | 30.171% | 22.204% | 19599 |
| v1_MAPPO_CF | S3 | 2 | 30.171% | 22.812% | 18350 |
| v1_IPPO | S3 | 2 | 30.171% | 22.864% | 19474 |
| v1_IPPO_CF | S3 | 2 | 30.171% | 14.162% | 13232 |

## CF signal by proposed response (last 20 updates)

| Arm | Action | Decisions | Immediate mean | Immediate absolute mean | Bootstrap mean | Bootstrap absolute mean |
|---|---:|---:|---:|---:|---:|---:|
| v1_MAPPO_CF | 0 | 1251041 | 0.00000 | 0.00000 | 0.00000 | 0.00000 |
| v1_MAPPO_CF | 1 | 960 | -0.00833 | 0.19979 | -0.13304 | 0.24085 |
| v1_MAPPO_CF | 2 | 98513 | 0.37823 | 1.04771 | 0.55839 | 1.05011 |
| v1_MAPPO_CF | 3 | 132086 | 0.33003 | 0.55485 | 0.03645 | 0.43698 |
| v1_MAPPO_CF | 4 | 149990 | 0.18249 | 0.38998 | 0.02113 | 0.23917 |
| v1_MAPPO_CF | 5 | 333490 | 1.22986 | 1.58696 | 3.85225 | 4.00500 |
| v1_IPPO_CF | 0 | 413982 | 0.00000 | 0.00000 | 0.00000 | 0.00000 |
| v1_IPPO_CF | 1 | 171385 | -0.03584 | 0.16857 | 0.45301 | 0.50195 |
| v1_IPPO_CF | 2 | 53515 | 0.88251 | 1.43221 | 1.11814 | 1.22606 |
| v1_IPPO_CF | 3 | 614754 | 0.02460 | 0.23757 | 0.38862 | 0.54390 |
| v1_IPPO_CF | 4 | 514424 | 0.06961 | 0.27378 | 0.52069 | 0.62621 |
| v1_IPPO_CF | 5 | 198020 | 0.97800 | 1.46148 | 2.96584 | 3.09869 |

## PPO versus its own clone on the same report streams

| Arm | Fold | Checkpoint | E1 change | P1 change | Depth change | Cost/engaged change |
|---|---|---|---:|---:|---:|---:|
| v1_MAPPO | S2 | selected | +0.04167 | +0.00000 | +0.06481 | -0.01525 |
| v1_MAPPO | S2 | final | -0.36574 | -0.02315 | -0.00926 | -0.05837 |
| v1_MAPPO | S3 | selected | -0.02778 | +0.05093 | +0.25463 | -0.09860 |
| v1_MAPPO | S3 | final | +0.15741 | +0.07870 | +0.36111 | -0.13881 |
| v1_MAPPO_CF | S2 | selected | +0.08333 | -0.00926 | +0.04167 | -0.03596 |
| v1_MAPPO_CF | S2 | final | -0.22685 | -0.03704 | -0.25926 | -0.05308 |
| v1_MAPPO_CF | S3 | selected | +0.59722 | +0.12963 | +0.81944 | -0.12219 |
| v1_MAPPO_CF | S3 | final | +0.87500 | +0.13426 | +1.00000 | -0.09728 |
| v1_IPPO | S2 | selected | +0.23148 | +0.00463 | +0.20370 | -0.03870 |
| v1_IPPO | S2 | final | -0.05556 | -0.01389 | -0.11111 | -0.05940 |
| v1_IPPO | S3 | selected | +0.26389 | +0.04630 | +0.47222 | -0.11240 |
| v1_IPPO | S3 | final | +0.59722 | +0.09722 | +0.80556 | -0.12280 |
| v1_IPPO_CF | S2 | selected | +0.00463 | +0.00000 | +0.00000 | -0.00155 |
| v1_IPPO_CF | S2 | final | -7.55556 | -0.35648 | -4.74074 | +0.24561 |
| v1_IPPO_CF | S3 | selected | -0.24074 | -0.03241 | -0.18056 | -0.00908 |
| v1_IPPO_CF | S3 | final | -3.85648 | -0.20370 | -1.56944 | +0.17958 |

## Total actor training budget

Six separate training-only BC fits are shared by the arms. Each uses 256 training episodes. Actor and critic LR 0.0005, entropy coefficient 0.01. Selected policies must independently clear the four teacher margins on both folds for an exploratory gain claim. Per-cell absolute cost and cold baselines are included above.
