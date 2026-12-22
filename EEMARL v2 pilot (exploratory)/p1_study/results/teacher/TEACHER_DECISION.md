# Teacher pilot decision (development data: select runs of MF1 and MF4, seeds 100-102)

Rule (TEACHER_PROTOCOL.json, written before the pilot): per learner, mean dP1 >= +0.02, dP1 > 0 in >= 4 of 6 pairs, mean E1 with the teacher >= 0.99 x without. 240 fresh select bundles per cell.

| learner | P1 without | P1 with | mean dP1 | pairs dP1 > 0 | E1 without | E1 with | E1 ratio | helps |
|---|---|---|---|---|---|---|---|---|
| MAPPO_CF (EEMARL) | 0.395 | 0.382 | -0.013 | 1/6 | 11.10 | 10.72 | 0.967 | no |
| IPPO | 0.375 | 0.386 | +0.012 | 4/6 | 10.32 | 9.66 | 0.935 | no |

**The teacher does not help EEMARL (MAPPO_CF) by the rule: no main run is recommended.**

MAPPO_CF - IPPO (information only, development seeds, no claim):

| | mean P1 gap | P1 pairs > 0 | mean E1 gap | E1 pairs > 0 |
|---|---|---|---|---|
| without teacher | +0.021 | 4/6 | +0.77 | 6/6 |
| with teacher | -0.004 | 3/6 | +1.07 | 5/6 |

Goal answers on the score bundles (mean over cells; did the teacher move them?):

| arm | zone | goal ticks | executed = best | score executed | best score | engaged |
|---|---|---|---|---|---|---|
| MAPPO_CF | DMZ | 2944 | 0.810 | 0.816 | 0.900 | 0.803 |
| MAPPO_CF | LAN | 2498 | 1.000 | 0.900 | 0.900 | 0.891 |
| MAPPO_CF | User | 3230 | 1.000 | 0.900 | 0.900 | 0.900 |
| MAPPO_CF_T | DMZ | 2874 | 0.818 | 0.806 | 0.900 | 0.792 |
| MAPPO_CF_T | LAN | 2428 | 1.000 | 0.900 | 0.900 | 0.891 |
| MAPPO_CF_T | User | 3245 | 0.998 | 0.899 | 0.900 | 0.900 |
| IPPO | DMZ | 2993 | 0.790 | 0.795 | 0.900 | 0.782 |
| IPPO | LAN | 2486 | 0.997 | 0.898 | 0.900 | 0.886 |
| IPPO | User | 3291 | 0.995 | 0.896 | 0.900 | 0.901 |
| IPPO_T | DMZ | 2969 | 0.831 | 0.820 | 0.900 | 0.810 |
| IPPO_T | LAN | 2530 | 1.000 | 0.900 | 0.900 | 0.900 |
| IPPO_T | User | 3104 | 1.000 | 0.900 | 0.900 | 0.900 |

Repeat check: 6 of 6 MAPPO_CF cells identical to step 5's (same training).

Per cell (score bundles; select = the 120 checkpoint bundles):

| cell | P1 | E1 | select P1 | select E1 | best update | DMZ executed = best |
|---|---|---|---|---|---|---|
| IPPO/MF1/s100 | 0.478 | 10.59 | 0.519 | 10.66 | 119 | 0.829 |
| IPPO/MF1/s101 | 0.381 | 9.72 | 0.497 | 10.44 | 136 | 0.793 |
| IPPO/MF1/s102 | 0.358 | 10.12 | 0.450 | 10.21 | 153 | 0.826 |
| IPPO/MF4/s100 | 0.392 | 11.10 | 0.394 | 10.27 | 51 | 0.764 |
| IPPO/MF4/s101 | 0.376 | 10.23 | 0.450 | 10.92 | 119 | 0.843 |
| IPPO/MF4/s102 | 0.264 | 10.18 | 0.308 | 10.46 | 170 | 0.683 |
| IPPO_T/MF1/s100 | 0.494 | 10.37 | 0.492 | 9.98 | 170 | 0.805 |
| IPPO_T/MF1/s101 | 0.400 | 9.58 | 0.469 | 9.87 | 119 | 0.829 |
| IPPO_T/MF1/s102 | 0.364 | 9.70 | 0.419 | 9.98 | 170 | 0.846 |
| IPPO_T/MF4/s100 | 0.390 | 8.75 | 0.417 | 8.66 | 136 | 0.829 |
| IPPO_T/MF4/s101 | 0.364 | 10.21 | 0.422 | 11.04 | 102 | 0.852 |
| IPPO_T/MF4/s102 | 0.306 | 9.34 | 0.364 | 10.10 | 17 | 0.827 |
| MAPPO_CF/MF1/s100 | 0.467 | 11.16 | 0.508 | 11.32 | 119 | 0.827 |
| MAPPO_CF/MF1/s101 | 0.417 | 10.71 | 0.461 | 10.95 | 102 | 0.828 |
| MAPPO_CF/MF1/s102 | 0.362 | 10.94 | 0.411 | 10.76 | 153 | 0.830 |
| MAPPO_CF/MF4/s100 | 0.429 | 11.72 | 0.425 | 10.84 | 17 | 0.781 |
| MAPPO_CF/MF4/s101 | 0.372 | 11.27 | 0.408 | 11.72 | 119 | 0.781 |
| MAPPO_CF/MF4/s102 | 0.325 | 10.78 | 0.347 | 11.21 | 34 | 0.814 |
| MAPPO_CF_T/MF1/s100 | 0.460 | 10.18 | 0.456 | 10.10 | 85 | 0.813 |
| MAPPO_CF_T/MF1/s101 | 0.404 | 10.31 | 0.478 | 10.61 | 102 | 0.827 |
| MAPPO_CF_T/MF1/s102 | 0.343 | 10.84 | 0.422 | 11.09 | 153 | 0.816 |
| MAPPO_CF_T/MF4/s100 | 0.399 | 10.81 | 0.450 | 10.66 | 85 | 0.810 |
| MAPPO_CF_T/MF4/s101 | 0.382 | 11.42 | 0.408 | 11.86 | 119 | 0.832 |
| MAPPO_CF_T/MF4/s102 | 0.304 | 10.79 | 0.361 | 11.73 | 51 | 0.807 |
