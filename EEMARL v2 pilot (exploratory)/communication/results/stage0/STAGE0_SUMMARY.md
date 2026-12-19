# Stage 0: arbitration diagnosis (EEMARL v2 communication plan, exploratory)

Validation data only. Pilot 0.1 policies are re-evaluated (no training) on their own final bundles, primary setting (K=1, 1-tick hold, dead-end 0). Part 1 counts are **associations**; Part 2 rule changes are **interventions on these policies** and say nothing about what a communicating policy could learn. No confirmatory claim.

Criteria: locked copy sha256 `bd5d94337b84` (CONFIRMED by the study owner on 2026-12-19 (the proposed def...).

Stack: cuda NVIDIA GeForce RTX 4080 SUPER torch 2.4.1+cu124 CUDA 12.4, 1 thread(s) per worker.

## Replay check

30 of 30 cells reproduce their saved pilot 0.1 primary rows exactly under the normal rule.

## Decision (gate arm allpos_MAPPO; other learners reported alongside, not used)

| | allpos_MAPPO | allpos_IPPO |
|---|---|---|
| criterion 1: goal_priority − normal P1, mean of fold means | +0.018 | +0.020 |
| fold means S2 / S3 / S6 | +0.028 / +0.026 / +0.000 | +0.031 / +0.024 / +0.004 |
| criterion 1 met (≥ +0.03 and every fold mean > 0) | no | no |
| criterion 2: slot denial-associated loss share, mean of fold means | 0.084 | 0.095 |
| fold means S2 / S3 / S6 | 0.099 / 0.144 / 0.008 | 0.126 / 0.140 / 0.018 |
| reported only: the share counting only denials on unexposed streams | 0.071 | 0.082 |
| criterion 2 met (≥ 0.20) | no | no |

**Decision: STOP the communication training line for this project (screening rule).**

Criterion 2 counts a denied high request at an unengaged goal-threatening command also when the stream was already exposed (the declared definition); no response could engage such a command, so the share counting only unexposed denials is shown beside it.

The gate is a time-saving screening rule. A STOP is not evidence against communication: Stage 0 only reassigns the slot among the current policy's own requests. The share is an association: a denied high response is not known to have engaged the command.

## Part 2: interventions (rule − normal, mean of fold means; positive / negative pairs; label descriptive)

### allpos_MAPPO

| rule | metric | mean | S2 | S3 | S6 | +/− of pairs | label |
|---|---|---|---|---|---|---|---|
| goal_priority | E1 | +0.150 | +0.194 | +0.257 | -0.000 | 12/2 of 15 | MIXED |
| goal_priority | P1 | +0.018 | +0.028 | +0.026 | +0.000 | 11/0 of 15 | CONSISTENT + |
| goal_priority | joint_protection | +0.005 | +0.008 | +0.007 | +0.000 | 8/0 of 15 | MIXED |
| goal_priority | exposed | +0.002 | +0.000 | +0.005 | +0.000 | 7/4 of 15 | MIXED |
| goal_priority | cost_per_bundle | +0.094 | +0.121 | +0.160 | +0.002 | 13/0 of 15 | CONSISTENT + |
| goal_priority | denial_rate | +0.006 | +0.005 | +0.012 | +0.000 | 11/1 of 15 | CONSISTENT + |
| random | E1 | +0.028 | -0.002 | +0.098 | -0.012 | 10/4 of 15 | MIXED |
| random | P1 | +0.004 | +0.006 | +0.008 | -0.001 | 8/2 of 15 | MIXED |
| random | joint_protection | +0.001 | +0.000 | +0.001 | +0.001 | 5/1 of 15 | MIXED |
| random | exposed | -0.001 | +0.002 | -0.003 | -0.003 | 6/7 of 15 | MIXED |
| random | cost_per_bundle | +0.012 | +0.009 | +0.040 | -0.015 | 9/6 of 15 | MIXED |
| random | denial_rate | +0.001 | -0.001 | +0.003 | +0.000 | 6/8 of 15 | MIXED |

Normal-rule levels (fold means): E1 10.174 / 8.305 / 10.150; P1 0.207 / 0.221 / 0.349; joint_protection 0.026 / 0.002 / 0.089

Paired streams (sum over seeds): goal_priority S2: lost→protected 157, protected→lost 16, changed decisions 565; goal_priority S3: lost→protected 168, protected→lost 36, changed decisions 958; goal_priority S6: lost→protected 1, protected→lost 0, changed decisions 40; random S2: lost→protected 101, protected→lost 69, changed decisions 2748; random S3: lost→protected 101, protected→lost 62, changed decisions 2736; random S6: lost→protected 8, protected→lost 14, changed decisions 183

### allpos_IPPO

| rule | metric | mean | S2 | S3 | S6 | +/− of pairs | label |
|---|---|---|---|---|---|---|---|
| goal_priority | E1 | +0.180 | +0.253 | +0.240 | +0.049 | 13/2 of 15 | CONSISTENT + |
| goal_priority | P1 | +0.020 | +0.031 | +0.024 | +0.004 | 12/0 of 15 | CONSISTENT + |
| goal_priority | joint_protection | +0.009 | +0.016 | +0.011 | +0.000 | 8/0 of 15 | MIXED |
| goal_priority | exposed | +0.004 | +0.005 | +0.005 | +0.001 | 9/2 of 15 | MIXED |
| goal_priority | cost_per_bundle | +0.102 | +0.154 | +0.135 | +0.016 | 15/0 of 15 | CONSISTENT + |
| goal_priority | denial_rate | +0.007 | +0.008 | +0.012 | -0.000 | 14/1 of 15 | MIXED |
| random | E1 | +0.005 | -0.041 | +0.079 | -0.023 | 8/7 of 15 | MIXED |
| random | P1 | +0.002 | +0.002 | +0.007 | -0.003 | 8/6 of 15 | MIXED |
| random | joint_protection | +0.001 | +0.000 | +0.001 | +0.000 | 5/2 of 15 | MIXED |
| random | exposed | +0.003 | +0.008 | +0.002 | -0.002 | 6/6 of 15 | MIXED |
| random | cost_per_bundle | +0.012 | +0.006 | +0.036 | -0.007 | 9/6 of 15 | MIXED |
| random | denial_rate | +0.002 | +0.002 | +0.006 | -0.003 | 9/6 of 15 | MIXED |

Normal-rule levels (fold means): E1 10.135 / 8.851 / 10.119; P1 0.214 / 0.270 / 0.326; joint_protection 0.026 / 0.007 / 0.082

Paired streams (sum over seeds): goal_priority S2: lost→protected 181, protected→lost 21, changed decisions 826; goal_priority S3: lost→protected 170, protected→lost 48, changed decisions 774; goal_priority S6: lost→protected 19, protected→lost 0, changed decisions 143; random S2: lost→protected 101, protected→lost 91, changed decisions 3418; random S3: lost→protected 113, protected→lost 76, changed decisions 2320; random S6: lost→protected 6, protected→lost 23, changed decisions 408

## Part 1: how protection was lost under the normal rule (sums over seeds; association only)

### allpos_MAPPO

| | S2 | S3 | S6 |
|---|---|---|---|
| eligible streams | 5100 | 5100 | 5100 |
| lost eligible streams | 4045 | 3973 | 3318 |
| D_fail: requested high, denied, not engaged | 395 | 572 | 28 |
| D_fail on an already exposed stream | 46 | 97 | 2 |
| D_success: requested high, denied, engaged | 16 | 29 | 2 |
| N_fail: no high request, not engaged | 2871 | 2060 | 2595 |
| N_fail on an already exposed stream | 1194 | 397 | 1188 |
| N_success: no high request, engaged | 4446 | 409 | 5959 |
| G_fail: high granted, not engaged | 779 | 1341 | 695 |
| G_fail on an already exposed stream | 287 | 456 | 183 |
| G_success: high granted, engaged | 2705 | 4253 | 1670 |
| exposed before the command (any outcome) | 1527 | 950 | 1373 |
| U: undefended zone | 0 | 0 | 0 |
| lost via D_fail | 349 | 475 | 26 |
| lost via N_fail | 1677 | 1663 | 1407 |
| lost via G_fail | 492 | 885 | 512 |
| lost via X (already exposed) | 1527 | 950 | 1373 |
| lost via U | 0 | 0 | 0 |
| lost via multiple pathways | 0 | 0 | 0 |
| lost with >= 1 D_fail command (share numerator) | 395 | 572 | 28 |
| lost with >= 1 D_fail command on an unexposed stream | 349 | 475 | 26 |
| handoffs reserved | 1351 | 84 | 115 |
| redirected commands | 1351 | 84 | 115 |
| redirected commands engaged | 619 | 24 | 53 |
| redirected commands not engaged (partner failure) | 732 | 60 | 62 |
| lure chains | 362 | 20 | 14 |
| capacity blocks (partner failure) | 1 | 1 | 0 |
| nonterminal lure without any partner (partner failure) | 10615 | 841 | 18266 |
| dead end that needed no handoff (terminal or exposed lure; not a failure) | 841 | 16 | 1269 |
| dead-end exposures | 0 | 0 | 0 |
| eligible streams with a partner event | 1002 | 80 | 104 |
| eligible streams with a partner failure | 2702 | 753 | 3836 |
| lost streams with a partner failure | 1749 | 421 | 2117 |
| high requests | 45621 | 44426 | 25768 |
| denials | 5560 | 5327 | 356 |
| executed high responses | 40061 | 39099 | 25412 |
| executed high at a goal-threatening command | 3484 | 5503 | 2349 |
| executed high at another command (unexposed stream) | 31120 | 29375 | 20223 |
| executed high only at exposed streams | 5256 | 1984 | 2815 |
| executed high, partner-only (no command, took a handoff) | 9 | 9 | 0 |
| executed high, no command and no handoff | 192 | 2228 | 25 |
| slot denial-associated loss share (mean of cells) | 0.099 | 0.144 | 0.008 |

### allpos_IPPO

| | S2 | S3 | S6 |
|---|---|---|---|
| eligible streams | 5100 | 5100 | 5100 |
| lost eligible streams | 4011 | 3721 | 3435 |
| D_fail: requested high, denied, not engaged | 491 | 527 | 62 |
| D_fail on an already exposed stream | 48 | 87 | 4 |
| D_success: requested high, denied, engaged | 25 | 16 | 7 |
| N_fail: no high request, not engaged | 2695 | 1669 | 2597 |
| N_fail on an already exposed stream | 1265 | 419 | 1226 |
| N_success: no high request, engaged | 3713 | 643 | 5779 |
| G_fail: high granted, not engaged | 825 | 1525 | 776 |
| G_fail on an already exposed stream | 262 | 573 | 166 |
| G_success: high granted, engaged | 2883 | 4752 | 1803 |
| exposed before the command (any outcome) | 1575 | 1079 | 1396 |
| U: undefended zone | 0 | 0 | 0 |
| lost via D_fail | 443 | 440 | 58 |
| lost via N_fail | 1430 | 1250 | 1371 |
| lost via G_fail | 563 | 952 | 610 |
| lost via X (already exposed) | 1575 | 1079 | 1396 |
| lost via U | 0 | 0 | 0 |
| lost via multiple pathways | 0 | 0 | 0 |
| lost with >= 1 D_fail command (share numerator) | 491 | 527 | 62 |
| lost with >= 1 D_fail command on an unexposed stream | 443 | 440 | 58 |
| handoffs reserved | 1442 | 351 | 163 |
| redirected commands | 1442 | 351 | 163 |
| redirected commands engaged | 622 | 105 | 73 |
| redirected commands not engaged (partner failure) | 820 | 246 | 90 |
| lure chains | 338 | 91 | 16 |
| capacity blocks (partner failure) | 0 | 0 | 0 |
| nonterminal lure without any partner (partner failure) | 7982 | 1302 | 17941 |
| dead end that needed no handoff (terminal or exposed lure; not a failure) | 764 | 43 | 1211 |
| dead-end exposures | 0 | 0 | 0 |
| eligible streams with a partner event | 1025 | 310 | 134 |
| eligible streams with a partner failure | 2486 | 1123 | 3789 |
| lost streams with a partner failure | 1771 | 545 | 2192 |
| high requests | 50202 | 44481 | 27113 |
| denials | 6760 | 4339 | 884 |
| executed high responses | 43442 | 40142 | 26229 |
| executed high at a goal-threatening command | 3708 | 6183 | 2562 |
| executed high at another command (unexposed stream) | 33826 | 30390 | 20464 |
| executed high only at exposed streams | 5522 | 2304 | 2984 |
| executed high, partner-only (no command, took a handoff) | 21 | 3 | 3 |
| executed high, no command and no handoff | 365 | 1262 | 216 |
| slot denial-associated loss share (mean of cells) | 0.126 | 0.140 | 0.018 |

## S3 case study

| | allpos_MAPPO | allpos_IPPO |
|---|---|---|
| eligible streams | 5100 | 5100 |
| lost eligible streams | 3973 | 3721 |
| D_fail: requested high, denied, not engaged | 572 | 527 |
| D_fail on an already exposed stream | 97 | 87 |
| D_success: requested high, denied, engaged | 29 | 16 |
| N_fail: no high request, not engaged | 2060 | 1669 |
| N_fail on an already exposed stream | 397 | 419 |
| N_success: no high request, engaged | 409 | 643 |
| G_fail: high granted, not engaged | 1341 | 1525 |
| G_fail on an already exposed stream | 456 | 573 |
| G_success: high granted, engaged | 4253 | 4752 |
| exposed before the command (any outcome) | 950 | 1079 |
| U: undefended zone | 0 | 0 |
| lost via D_fail | 475 | 440 |
| lost via N_fail | 1663 | 1250 |
| lost via G_fail | 885 | 952 |
| lost via X (already exposed) | 950 | 1079 |
| lost via U | 0 | 0 |
| lost via multiple pathways | 0 | 0 |
| lost with >= 1 D_fail command (share numerator) | 572 | 527 |
| lost with >= 1 D_fail command on an unexposed stream | 475 | 440 |
| handoffs reserved | 84 | 351 |
| redirected commands | 84 | 351 |
| redirected commands engaged | 24 | 105 |
| redirected commands not engaged (partner failure) | 60 | 246 |
| lure chains | 20 | 91 |
| capacity blocks (partner failure) | 1 | 0 |
| nonterminal lure without any partner (partner failure) | 841 | 1302 |
| dead end that needed no handoff (terminal or exposed lure; not a failure) | 16 | 43 |
| dead-end exposures | 0 | 0 |
| eligible streams with a partner event | 80 | 310 |
| eligible streams with a partner failure | 753 | 1123 |
| lost streams with a partner failure | 421 | 545 |
| high requests | 44426 | 44481 |
| denials | 5327 | 4339 |
| executed high responses | 39099 | 40142 |
| executed high at a goal-threatening command | 5503 | 6183 |
| executed high at another command (unexposed stream) | 29375 | 30390 |
| executed high only at exposed streams | 1984 | 2304 |
| executed high, partner-only (no command, took a handoff) | 9 | 3 |
| executed high, no command and no handoff | 2228 | 1262 |

Seed-wise MAPPO − IPPO (normal rule):

| seed | P1 | lost | D_fail | N_fail | G_fail | exposed | denials | share |
|---|---|---|---|---|---|---|---|---|
| 0 | +0.028 | -29 | +37 | -43 | -23 | -22 | +621 | +0.056 |
| 1 | -0.101 | +103 | +3 | +97 | +3 | +33 | +286 | -0.007 |
| 2 | +0.023 | -23 | -81 | +147 | -89 | -73 | -258 | -0.101 |
| 3 | -0.108 | +110 | +99 | +17 | -6 | -10 | +357 | +0.113 |
| 4 | -0.089 | +91 | -13 | +173 | -69 | -57 | -18 | -0.040 |

Representative traces (normal trace of seed 0; per pathway the first lost eligible stream in bundle order, then slot order; last 12 commands). Columns: T tick, t command, zone, agent, threat, req, granted, prop(osed), d (executed), engaged, burned_before, progress before→after.

**allpos_MAPPO, lost via D_fail**: bundle 170 (1_autostart_localaccount + 6_macro_binary, offsets 0/0, repeat 0), stream 6_macro_binary, last 12 of 12 commands

| T | t | zone | agent | threat | req | granted | prop | d | engaged | burned | progress |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 3 | 2 | 0 | 1 | 1 | 5 | 5 | 1 | 0 | 0→0 |
| 1 | 1 | 3 | 2 | 0 | 1 | 1 | 2 | 2 | 0 | 0 | 0→0 |
| 2 | 2 | 3 | 2 | 0 | 0 | 0 | 1 | 1 | 1 | 0 | 0→0 |
| 3 | 3 | 3 | 2 | 0 | 1 | 1 | 5 | 5 | 1 | 0 | 0→0 |
| 4 | 4 | 3 | 2 | 0 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 5 | 5 | 3 | 2 | 0 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 6 | 6 | 3 | 2 | 0 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 7 | 7 | 3 | 2 | 0 | 1 | 0 | 2 | 0 | 0 | 0 | 0→0 |
| 8 | 8 | 3 | 2 | 0 | 1 | 0 | 2 | 0 | 0 | 0 | 0→0 |
| 9 | 9 | 3 | 2 | 0 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 10 | 10 | 3 | 2 | 0 | 1 | 1 | 2 | 2 | 0 | 0 | 0→0 |
| 11 | 11 | 3 | 2 | 1 | 1 | 0 | 2 | 0 | 0 | 0 | 0→1 |

**allpos_MAPPO, lost via N_fail**: bundle 2 (1_autostart_localaccount + 2_cron, offsets 0/0, repeat 2), stream 2_cron, last 12 of 13 commands

| T | t | zone | agent | threat | req | granted | prop | d | engaged | burned | progress |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 0 | -1 | 0 | 0 | 0 | -1 | 0 | 0 | 0 | 0→0 |
| 2 | 2 | 1 | 0 | 0 | 1 | 1 | 5 | 5 | 1 | 0 | 0→0 |
| 3 | 3 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 4 | 4 | 1 | 0 | 0 | 1 | 1 | 5 | 5 | 0 | 0 | 0→0 |
| 5 | 5 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0 | 0→0 |
| 6 | 6 | 0 | -1 | 0 | 0 | 0 | -1 | 0 | 0 | 0 | 0→0 |
| 7 | 7 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 0 | 0 | 0→0 |
| 8 | 8 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0 | 0→0 |
| 9 | 9 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 0 | 0 | 0→0 |
| 10 | 10 | 1 | 0 | 1 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 11 | 11 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 12 | 12 | 1 | 0 | 1 | 0 | 0 | 1 | 1 | 0 | 0 | 0→1 |

**allpos_MAPPO, lost via G_fail**: bundle 0 (1_autostart_localaccount + 2_cron, offsets 0/0, repeat 0), stream 2_cron, last 11 of 11 commands

| T | t | zone | agent | threat | req | granted | prop | d | engaged | burned | progress |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 0 | 0 | 0→0 |
| 1 | 1 | 0 | -1 | 0 | 0 | 0 | -1 | 0 | 0 | 0 | 0→0 |
| 2 | 2 | 1 | 0 | 0 | 1 | 1 | 5 | 5 | 1 | 0 | 0→0 |
| 3 | 3 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 4 | 4 | 1 | 0 | 0 | 1 | 1 | 5 | 5 | 0 | 0 | 0→0 |
| 5 | 5 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0 | 0→0 |
| 6 | 6 | 0 | -1 | 0 | 0 | 0 | -1 | 0 | 0 | 0 | 0→0 |
| 7 | 7 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 0 | 0 | 0→0 |
| 8 | 8 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 0 | 0 | 0→0 |
| 9 | 9 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 0 | 0 | 0→0 |
| 10 | 10 | 1 | 0 | 1 | 1 | 1 | 2 | 2 | 0 | 0 | 0→1 |

**allpos_MAPPO, lost via X**: bundle 1 (1_autostart_localaccount + 2_cron, offsets 0/0, repeat 1), stream 1_autostart_localaccount, last 12 of 21 commands

| T | t | zone | agent | threat | req | granted | prop | d | engaged | burned | progress |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 9 | 9 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 10 | 10 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 11 | 11 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 12 | 12 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0 | 0→0 |
| 13 | 13 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0 | 0→0 |
| 14 | 14 | 1 | 0 | 1 | 1 | 1 | 5 | 5 | 1 | 0 | 0→0 |
| 15 | 15 | 1 | 0 | 1 | 1 | 1 | 5 | 5 | 1 | 0 | 0→0 |
| 16 | 16 | 1 | 0 | 0 | 1 | 1 | 5 | 5 | 1 | 0 | 0→0 |
| 17 | 17 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 18 | 18 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 0 | 1 | 0→0 |
| 19 | 19 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 1 | 0→0 |
| 20 | 20 | 1 | 0 | 1 | 1 | 1 | 5 | 5 | 0 | 1 | 0→1 |

**allpos_IPPO, lost via D_fail**: bundle 170 (1_autostart_localaccount + 6_macro_binary, offsets 0/0, repeat 0), stream 6_macro_binary, last 12 of 12 commands

| T | t | zone | agent | threat | req | granted | prop | d | engaged | burned | progress |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 3 | 2 | 0 | 1 | 1 | 5 | 5 | 1 | 0 | 0→0 |
| 1 | 1 | 3 | 2 | 0 | 1 | 1 | 2 | 2 | 0 | 0 | 0→0 |
| 2 | 2 | 3 | 2 | 0 | 0 | 0 | 1 | 1 | 1 | 0 | 0→0 |
| 3 | 3 | 3 | 2 | 0 | 1 | 1 | 5 | 5 | 1 | 0 | 0→0 |
| 4 | 4 | 3 | 2 | 0 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 5 | 5 | 3 | 2 | 0 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 6 | 6 | 3 | 2 | 0 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 7 | 7 | 3 | 2 | 0 | 1 | 0 | 2 | 0 | 0 | 0 | 0→0 |
| 8 | 8 | 3 | 2 | 0 | 1 | 0 | 2 | 0 | 0 | 0 | 0→0 |
| 9 | 9 | 3 | 2 | 0 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 10 | 10 | 3 | 2 | 0 | 1 | 1 | 2 | 2 | 0 | 0 | 0→0 |
| 11 | 11 | 3 | 2 | 1 | 1 | 0 | 2 | 0 | 0 | 0 | 0→1 |

**allpos_IPPO, lost via N_fail**: bundle 2 (1_autostart_localaccount + 2_cron, offsets 0/0, repeat 2), stream 2_cron, last 12 of 13 commands

| T | t | zone | agent | threat | req | granted | prop | d | engaged | burned | progress |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 0 | -1 | 0 | 0 | 0 | -1 | 0 | 0 | 0 | 0→0 |
| 2 | 2 | 1 | 0 | 0 | 1 | 1 | 5 | 5 | 1 | 0 | 0→0 |
| 3 | 3 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 4 | 4 | 1 | 0 | 0 | 1 | 1 | 5 | 5 | 0 | 0 | 0→0 |
| 5 | 5 | 1 | 0 | 0 | 1 | 1 | 5 | 5 | 0 | 0 | 0→0 |
| 6 | 6 | 0 | -1 | 0 | 0 | 0 | -1 | 0 | 0 | 0 | 0→0 |
| 7 | 7 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 0 | 0 | 0→0 |
| 8 | 8 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0 | 0→0 |
| 9 | 9 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 0 | 0 | 0→0 |
| 10 | 10 | 1 | 0 | 1 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 11 | 11 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0 | 0→0 |
| 12 | 12 | 1 | 0 | 1 | 0 | 0 | 1 | 1 | 0 | 0 | 0→1 |

**allpos_IPPO, lost via G_fail**: bundle 0 (1_autostart_localaccount + 2_cron, offsets 0/0, repeat 0), stream 2_cron, last 11 of 11 commands

| T | t | zone | agent | threat | req | granted | prop | d | engaged | burned | progress |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 1 | 0 | 0 | 1 | 1 | 5 | 5 | 0 | 0 | 0→0 |
| 1 | 1 | 0 | -1 | 0 | 0 | 0 | -1 | 0 | 0 | 0 | 0→0 |
| 2 | 2 | 1 | 0 | 0 | 1 | 1 | 5 | 5 | 1 | 0 | 0→0 |
| 3 | 3 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 4 | 4 | 1 | 0 | 0 | 1 | 1 | 5 | 5 | 0 | 0 | 0→0 |
| 5 | 5 | 1 | 0 | 0 | 1 | 1 | 5 | 5 | 0 | 0 | 0→0 |
| 6 | 6 | 0 | -1 | 0 | 0 | 0 | -1 | 0 | 0 | 0 | 0→0 |
| 7 | 7 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 0 | 0 | 0→0 |
| 8 | 8 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0 | 0→0 |
| 9 | 9 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 0 | 0 | 0→0 |
| 10 | 10 | 1 | 0 | 1 | 1 | 1 | 2 | 2 | 0 | 0 | 0→1 |

**allpos_IPPO, lost via X**: bundle 1 (1_autostart_localaccount + 2_cron, offsets 0/0, repeat 1), stream 1_autostart_localaccount, last 12 of 21 commands

| T | t | zone | agent | threat | req | granted | prop | d | engaged | burned | progress |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 9 | 9 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 10 | 10 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 11 | 11 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 12 | 12 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0 | 0→0 |
| 13 | 13 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 1 | 0 | 0→0 |
| 14 | 14 | 1 | 0 | 1 | 1 | 1 | 5 | 5 | 1 | 0 | 0→0 |
| 15 | 15 | 1 | 0 | 1 | 1 | 1 | 5 | 5 | 1 | 0 | 0→0 |
| 16 | 16 | 1 | 0 | 0 | 1 | 1 | 5 | 5 | 1 | 0 | 0→0 |
| 17 | 17 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 1 | 0 | 0→0 |
| 18 | 18 | 1 | 0 | 0 | 1 | 1 | 2 | 2 | 0 | 1 | 0→0 |
| 19 | 19 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 1 | 0→0 |
| 20 | 20 | 1 | 0 | 1 | 1 | 1 | 5 | 5 | 0 | 1 | 0→1 |

