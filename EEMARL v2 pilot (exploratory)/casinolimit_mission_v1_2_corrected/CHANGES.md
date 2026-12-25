# Corrections against original v1.2

| Area | Original behavior | Corrected behavior |
|---|---|---|
| Pool time | Credited the gap after the current command, before processing its exposure | Credits the elapsed gap before the current command while the stream remained pooled |
| Missing or final timestamp interval | Used a median gap, including after the final command | Missing intervals get zero credit, and no future interval after the trace is invented |
| Elastic release | Could serve one additional pooled command before releasing a newly hardened target | Hardening and release precede the current command and its pool-slot cost |
| Attacker coverage | Sampled triples omitted 10 of 96 usable test attackers | Balanced circular triples cover all 96, with nine appearances per attacker |
| Workload size | 180 episodes per configuration | 288 episodes per configuration |
| Verification | Replayed 40 sampled configurations | Replays every one of 1,040 configurations on each split, including all 299,520 episodes |
| Integrity | Mainly checked manifests and episode-summary digest | Also checks every config key, missing/duplicate records, aggregate/fold/bundle/attacker counters and row-file identity |
| Threshold selection | Global validation union could include the same attackers appearing in another fold's test group | Each fold selects exclusively on its own validation group and evaluates on its own disjoint test group |
| Uncertainty | Resampled bundles that share attackers | Groups repeats within eligible recorded attacker clusters, with interaction and selection limitations disclosed |
| Runtime | Recomputed identical keyed draws and payoff lookups | Caches deterministic values; regression tests require exact equality to the original direct formulas |

Original v1.2 files and results remain intact. This is a revised follow-up on previously opened validation and test data. Both timing and cohort construction change, so numerical differences cannot be attributed to timing alone.

The pool, synthetic target, full-emulation, hardening and exposure assumptions remain. There is no new learned policy or MAPPO/IPPO comparison in this correction.
