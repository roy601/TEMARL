# Original v0.1 saved trace accounting

Counters describe original trajectories. They do not establish counterfactual performance gains; new rules/environment need fresh PC2 audit and exact replay. Repeats reuse attacks.

Original saved artifact integrity: 60 files, 1080 episodes; all hashes/tick ledgers checked. Original PC2 full replay proof was present; this analysis does not rerun the simulator.

| Fold | Protocol episodes | Actual cost | Locally idle cost | Cold high deployments | Cold high cost | Trap-state ticks without offer / all | Live trap ticks without offer / all |
|---|---:|---:|---:|---:|---:|---|---|
| S2 | 54 | 1312.5 | 379.2 | 285 | 142.5 | 414 / 602 | 362 / 531 |
| S3 | 54 | 899.7 | 290.2 | 289 | 144.5 | 301 / 416 | 281 / 380 |

Locally idle means no sighting in the preceding tick, no own live trap/collection and no unexpired incoming request. It uses past endpoint-visible information, not the next command. Cold preparation is not necessarily useless: some preparation is required for a later handoff. Cost categories can overlap and must not be added.

## First missing-offer examples

- S2: `{"episode": 0, "key": "S2/s0/protocol", "runs": ["1_autostart_localaccount", "3_ssh_apt"], "tick": 3}`
- S3: `{"episode": 0, "key": "S3/s0/protocol", "runs": ["1_autostart_localaccount", "2_cron"], "tick": 6}`

Implementation findings and versioned changes are described in S3_FIX_REVIEW.md. Gate thresholds, payoffs, cost schedule, K, trap duration and evaluation draws are not relaxed.
