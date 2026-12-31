# Fixed lure_file vs ACK/reservation chain

Same saved validation episodes and command-indexed draws; both full normal traces replay exactly.
All outcomes are full trajectories. This is a policy comparison plus descriptive mechanism accounting, not causal attribution of the total gap.

| Fold | Method | E1 | P1 | Depth | Cost/bundle | Cost/engaged | Exposure |
|---|---|---:|---:|---:|---:|---:|---:|
| S2 | fixed_4 | 4.1333 | 0.0917 | 5.5083 | 10.1111 | 1.2567 | 0.4167 |
| S2 | protocol | 4.9389 | 0.1278 | 4.3528 | 17.3133 | 1.7839 | 0.7958 |
| S3 | fixed_4 | 3.6250 | 0.2333 | 5.2750 | 7.8333 | 1.1226 | 0.4000 |
| S3 | protocol | 3.2528 | 0.1278 | 2.6056 | 12.5467 | 1.9740 | 0.5889 |
| S6 | fixed_4 | 5.3417 | 0.3083 | 7.1083 | 10.3078 | 0.9790 | 0.3917 |
| S6 | protocol | 4.7542 | 0.1639 | 4.7778 | 14.8847 | 1.5983 | 0.7097 |

## Exact cost partition (mean per bundle)

| Fold | Method | Collection hosting | Reservation | Trap serving | Production response | Standby | Preparation overlap* |
|---|---|---:|---:|---:|---:|---:|---:|
| S2 | fixed_4 | 0.0000 | 0.0000 | 0.0000 | 3.2233 | 6.8878 | 0.0000 |
| S2 | protocol | 2.6125 | 2.5944 | 2.7731 | 7.1931 | 2.1403 | 3.1792 |
| S3 | fixed_4 | 0.0000 | 0.0000 | 0.0000 | 2.5372 | 5.2961 | 0.0000 |
| S3 | protocol | 0.7444 | 2.4125 | 1.9869 | 5.2597 | 2.1431 | 2.9681 |
| S6 | fixed_4 | 0.0000 | 0.0000 | 0.0000 | 2.5239 | 7.7839 | 0.0000 |
| S6 | protocol | 2.5347 | 2.7250 | 2.0250 | 5.6931 | 1.9069 | 2.3694 |

*Preparation overlaps the five disjoint cost groups; do not add it to the total. Category priority: established collection host, reservation, trap, current production response, standby.

## Mechanism counts (reused streams; descriptive)
- S2 fixed_4: {"exposure_engaged": 300, "exposure_production": 300, "loss_after_exposure": 288, "loss_before_trap": 366}
- S2 protocol: {"collector_commands": 2101, "collector_engaged": 1181, "collector_miss_even_best_score": 223, "collector_miss_response_limited": 697, "collector_misses": 920, "exposure_collection": 187, "exposure_engaged": 201, "exposure_failed_response": 372, "exposure_production": 71, "exposure_trap": 315, "loss_after_exposure": 531, "loss_after_trap_before_collection": 86, "loss_before_trap": 11, "preparation_agent_ticks": 2289}
- S3 fixed_4: {"exposure_engaged": 288, "exposure_production": 288, "loss_after_exposure": 240, "loss_before_trap": 312}
- S3 protocol: {"collector_commands": 623, "collector_engaged": 347, "collector_miss_even_best_score": 55, "collector_miss_response_limited": 221, "collector_misses": 276, "exposure_collection": 68, "exposure_engaged": 151, "exposure_failed_response": 273, "exposure_production": 94, "exposure_trap": 262, "loss_after_exposure": 371, "loss_after_trap_before_collection": 100, "loss_before_trap": 157, "preparation_agent_ticks": 2137}
- S6 fixed_4: {"exposure_engaged": 282, "exposure_production": 282, "loss_after_exposure": 228, "loss_before_trap": 270}
- S6 protocol: {"collector_commands": 2045, "collector_engaged": 1091, "collector_miss_even_best_score": 209, "collector_miss_response_limited": 745, "collector_misses": 954, "exposure_collection": 193, "exposure_engaged": 201, "exposure_failed_response": 310, "exposure_production": 85, "exposure_trap": 233, "loss_after_exposure": 444, "loss_after_trap_before_collection": 31, "loss_before_trap": 127, "preparation_agent_ticks": 1706}

Collector miss categories exclude already exposed sessions: response-limited means an all-ready alternative score could engage on this same draw; even-best-score miss means that draw exceeds every response score.
The all-ready reference ignores alternative preparation and later exposure, so it is not an executable intervention or a P1 upper bound. No policy receives current command labels or draws.
Loss counts classify the first objective loss of each eligible stream, prioritising prior/same-tick exposure, then collection history, trap history, and pre-trap loss.
No significance, MAPPO/IPPO or unseen-attack claim. Repeated seeds/draws reuse the same validation attackers. No training or changed world/reward.
