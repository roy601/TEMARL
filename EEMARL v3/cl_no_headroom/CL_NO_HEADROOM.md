# Why EEMARL v3 ties comparator (a) on CasinoLimit

CasinoLimit no-headroom report 0.1 (2027-01-02). Read-only: every number comes from committed results, and nothing is trained or simulated. This explains the opened CasinoLimit result after it was opened: exploratory, not a new test. Sections A-G use development data (select runs); section H reads the evaluation jobs opened on 2026-12-30.

## The answer in one paragraph

On CasinoLimit, no deployable decision rule is better than comparator (a), and the learned policies do not find anything better either. The rules that do beat (a) on all four endpoints know the command each attack is about to run, and a deployed honeypot cannot see that. The encoder closes 17% of that information gap on CasinoLimit against 44% on CAM-LDS. So on CasinoLimit the learner has nothing to learn except how to cut cost; it does cut cost during training, and the selection rule (E1 first) then keeps the start. Hence the tie. On CAM-LDS the same code passes on all four, because there the encoder adds information. This is a measured bound over every rule and checkpoint we have, not a mathematical proof: the set of possible policies is not finite.

![rules](fig_cl_rules.png)

![checkpoints](fig_checkpoints.png)

## A. Deployable rules vs comparator (a) (CasinoLimit, CL1/CL4, seeds 10-19)

- 91 deployable rules (the zone-standing addendum's ranking; (a) is rank 1).
- Better than (a) on E1: **0** of 90. Better on all four: **0**. Cheaper than (a): 51 (all of them engage less).
- (a): E1 18.820, P1 0.012, depth 7.546, cost 0.662.

## B. Rules that know the current command (not deployable) vs (a)

| dataset | rule | E1 | P1 | depth | cost | better than (a) on all four |
|---|---|---|---|---|---|---|
| CAM-LDS | comparator (a) | 11.105 | 0.255 | 8.511 | 0.699 | - |
| CAM-LDS | joint:current_goal_burn | 15.080 | 0.445 | 11.424 | 0.440 | yes |
| CAM-LDS | joint:current_goal | 14.780 | 0.445 | 11.372 | 0.497 | yes |
| CAM-LDS | joint:current_burn | 14.920 | 0.429 | 10.897 | 0.450 | yes |
| CAM-LDS | joint:current | 14.490 | 0.414 | 10.748 | 0.508 | yes |
| CAM-LDS | joint:tech | 12.764 | 0.316 | 9.852 | 0.552 | yes |
| CAM-LDS | joint:zone | 7.846 | 0.025 | 4.751 | 0.820 | no |
| CasinoLimit | comparator (a) | 18.820 | 0.012 | 7.546 | 0.662 | - |
| CasinoLimit | joint:current_goal_burn | 25.021 | 0.215 | 9.376 | 0.219 | yes |
| CasinoLimit | joint:current_goal | 24.220 | 0.211 | 9.218 | 0.460 | yes |
| CasinoLimit | joint:current_burn | 23.378 | 0.205 | 9.095 | 0.246 | yes |
| CasinoLimit | joint:current | 22.278 | 0.200 | 8.920 | 0.558 | yes |
| CasinoLimit | joint:tech | 19.970 | 0.139 | 8.455 | 0.608 | yes |
| CasinoLimit | joint:zone | 15.271 | 0.039 | 7.085 | 0.739 | no |

The gain over (a) exists on CasinoLimit, but only for a rule that sees the command before it runs.

## C. How much of the information gap the encoder closes

| dataset | perfect technique - count lookup (E1) | encoder prediction - count lookup (E1, Stage 2 G1) | share | G1 (>= +1) |
|---|---|---|---|---|
| CAM-LDS | 3.75 | 1.65 | 44% | pass |
| CasinoLimit | 3.25 | 0.56 | 17% | fail |

## D. What (a)'s standing decoys buy and cost (vs the same rule without them)

| dataset | extra engaged commands per attack | extra cost per attack | cost per extra engaged command |
|---|---|---|---|
| CAM-LDS | 0.72 | 1.73 | 2.39 |
| CasinoLimit | 0.99 | 5.82 | 5.85 |

The training reward pays at most +3 per engaged command (+1 engaged, +1 new technique, +1 chain). On CasinoLimit each extra engaged command that (a)'s standing decoys buy costs 5.85, more than the most it can earn, so the decoys always lose reward. A learner that can gain nothing else drops them, and that is what happens (section G). On CAM-LDS the price is 2.39, below the +3 ceiling.

## E. Every learned checkpoint against its own start (selection runs)

| dataset | run / learner | checkpoints | better on all four | better E1 | better depth | cheaper | P1 not lower |
|---|---|---|---|---|---|---|---|
| CAM-LDS | GRU (CPU, the confirmation) / mappo_cf | 500 | 341 (68.2%) | 353 (70.6%) | 439 (87.8%) | 467 (93.4%) | 474 (94.8%) |
| CAM-LDS | GRU (CPU, the confirmation) / ippo | 500 | 71 (14.2%) | 102 (20.4%) | 177 (35.4%) | 452 (90.4%) | 384 (76.8%) |
| CAM-LDS | GRU (GPU) / mappo_cf | 500 | 346 (69.2%) | 362 (72.4%) | 441 (88.2%) | 466 (93.2%) | 474 (94.8%) |
| CAM-LDS | GRU (GPU) / ippo | 500 | 78 (15.6%) | 114 (22.8%) | 179 (35.8%) | 454 (90.8%) | 388 (77.6%) |
| CAM-LDS | LSTM (GPU) / mappo_cf | 500 | 334 (66.8%) | 359 (71.8%) | 439 (87.8%) | 471 (94.2%) | 440 (88.0%) |
| CAM-LDS | LSTM (GPU) / ippo | 500 | 60 (12.0%) | 89 (17.8%) | 148 (29.6%) | 459 (91.8%) | 388 (77.6%) |
| CAM-LDS | Transformer (GPU) / mappo_cf | 500 | 283 (56.6%) | 290 (58.0%) | 451 (90.2%) | 465 (93.0%) | 495 (99.0%) |
| CAM-LDS | Transformer (GPU) / ippo | 500 | 50 (10.0%) | 64 (12.8%) | 223 (44.6%) | 456 (91.2%) | 376 (75.2%) |
| **CAM-LDS** | **all** | **4,000** | **1,563 (39.1%)** | 1,733 (43.3%) | 2,497 (62.4%) | 3,690 (92.2%) | 3,419 (85.5%) |
| CasinoLimit | GRU (CPU, the confirmation) / mappo_cf | 500 | 0 (0.0%) | 41 (8.2%) | 68 (13.6%) | 492 (98.4%) | 290 (58.0%) |
| CasinoLimit | GRU (CPU, the confirmation) / ippo | 500 | 0 (0.0%) | 28 (5.6%) | 33 (6.6%) | 461 (92.2%) | 311 (62.2%) |
| CasinoLimit | GRU (GPU) / mappo_cf | 500 | 0 (0.0%) | 45 (9.0%) | 71 (14.2%) | 494 (98.8%) | 292 (58.4%) |
| CasinoLimit | GRU (GPU) / ippo | 500 | 0 (0.0%) | 26 (5.2%) | 32 (6.4%) | 459 (91.8%) | 316 (63.2%) |
| CasinoLimit | LSTM (GPU) / mappo_cf | 500 | 0 (0.0%) | 37 (7.4%) | 55 (11.0%) | 499 (99.8%) | 333 (66.6%) |
| CasinoLimit | LSTM (GPU) / ippo | 500 | 0 (0.0%) | 34 (6.8%) | 49 (9.8%) | 455 (91.0%) | 350 (70.0%) |
| CasinoLimit | Transformer (GPU) / mappo_cf | 500 | 4 (0.8%) | 64 (12.8%) | 79 (15.8%) | 497 (99.4%) | 300 (60.0%) |
| CasinoLimit | Transformer (GPU) / ippo | 500 | 0 (0.0%) | 51 (10.2%) | 58 (11.6%) | 451 (90.2%) | 317 (63.4%) |
| **CasinoLimit** | **all** | **4,000** | **4 (0.1%)** | 326 (8.2%) | 445 (11.1%) | 3,808 (95.2%) | 2,509 (62.7%) |

"Better" is strict. Strict IPPO learns little on either dataset; the contrast is in EEMARL v3's rows.

## F. Checkpoints chosen over the start: do they hold on fresh bundles? (the confirmation's cells)

| dataset | learner | cells keeping the start | cells moving | E1 gain on selection bundles | on fresh development bundles | fresh gain > 0 |
|---|---|---|---|---|---|---|
| CAM-LDS | mappo_cf | 3 | 47 | 0.630 | 0.470 | 0.94 |
| CAM-LDS | ippo | 26 | 24 | 0.174 | -0.131 | 0.17 |
| CasinoLimit | mappo_cf | 34 | 16 | 0.114 | -0.066 | 0.50 |
| CasinoLimit | ippo | 39 | 11 | 0.175 | -0.030 | 0.45 |

On CasinoLimit the few moves away from the start do not hold on fresh bundles (selection luck); on CAM-LDS they do.

## G. What EEMARL v3 changes once the KL anchor ends (the confirmation's cells)

| dataset | | first 10 updates | last 10 updates |
|---|---|---|---|
| CAM-LDS | proposed ordinary | 0.238 | 0.435 |
| CAM-LDS | proposed low_network | 0.436 | 0.143 |
| CAM-LDS | proposed lure_file | 0.045 | 0.102 |
| CAM-LDS | agreement with (a) (update 0 / 340) | 1.000 | 0.574 |
| CAM-LDS | cost per engaged (update 0 / 340) | 0.724 | 0.550 |
| CAM-LDS | E1 on selection runs (update 0 / 340) | 10.497 | 10.925 |
| CasinoLimit | proposed ordinary | 0.237 | 0.811 |
| CasinoLimit | proposed low_network | 0.703 | 0.176 |
| CasinoLimit | proposed lure_file | 0.020 | 0.006 |
| CasinoLimit | agreement with (a) (update 0 / 340) | 1.000 | 0.402 |
| CasinoLimit | cost per engaged (update 0 / 340) | 0.680 | 0.133 |
| CasinoLimit | E1 on selection runs (update 0 / 340) | 19.239 | 18.832 |

KL anchor at zero from update 44.

## H. Goal commands under (a) in the opened evaluation jobs (why P1 is at the floor)

| dataset | folds | goal commands | engaged | missed after the attack was exposed (share of misses) |
|---|---|---|---|---|
| CAM-LDS | decisive | 92,808 | 49,500 (53.3%) | 39% |
| CAM-LDS | all | 160,776 | 91,303 (56.8%) | 41% |
| CasinoLimit | decisive | 19,826 | 886 (4.5%) | 60% |
| CasinoLimit | all | 33,915 | 1,406 (4.1%) | 62% |

## I. The opened confirmations (recap; decisive folds)

| dataset | endpoint | (a) | EEMARL v3 | gain | P(better) | passed |
|---|---|---|---|---|---|---|
| CAM-LDS | E1 | 9.954 | 10.321 | 0.367 | 0.90 | yes |
| CAM-LDS | P1 | 0.251 | 0.326 | 0.075 | 1.00 | yes |
| CAM-LDS | depth | 8.215 | 8.908 | 0.693 | 1.00 | yes |
| CAM-LDS | cost_per_engaged | 0.732 | 0.565 | 0.167 | 1.00 | yes |
| CasinoLimit | E1 | 19.477 | 19.484 | 0.007 | 0.57 | no |
| CasinoLimit | P1 | 0.013 | 0.013 | 0.000 | 0.50 | no |
| CasinoLimit | depth | 7.200 | 7.201 | 0.001 | 0.57 | no |
| CasinoLimit | cost_per_engaged | 0.700 | 0.699 | 0.001 | 0.58 | no |

## Five CasinoLimit studies, one answer

| date | study | result on CasinoLimit | where |
|---|---|---|---|
| 2026-11-13 | encoder protocol CL 1.0 (opened) | encoders vs best simple baseline: no difference shown | casinolimit_encoder/RESULTS_CL_1.0.md |
| 2026-12-24 | tuning-study transfer (opened) | E1 and depth fail; the best fixed rule beats the learners | EEMARL v2 pilot (exploratory)/casinolimit_transfer/ |
| 2026-12-25 | mission v1.2.1 (opened) | redirect rule lifts P1; encoder and coordination add about 0 | EEMARL v2 pilot (exploratory)/casinolimit_mission_v1_2_corrected/ |
| 2026-12-30 | EEMARL v3 confirmation (opened) | EEMARL v3 = comparator (a) on all four | EEMARL v3/results/confirm_casinolimit_final/ |
| 2026-12-31 | encoder study, GRU/LSTM/Transformer (after the opening) | no difference for any encoder | EEMARL v3/results/encoder_arch/COMPARE_casinolimit.md |

## Inputs

- `results/headroom/camlds_camlds/HEADROOM.json` sha256 92e65b754ab2
- `results/headroom/casinolimit_privesc/HEADROOM.json` sha256 a9d4f6f6cc1d
- `results/standing_zones/STANDING_ZONES.json` sha256 e0af2c7a5771
- `results/standing_zones_cl/STANDING_ZONES_CL.json` sha256 b0d7f4b982e8

Checks: all passed
