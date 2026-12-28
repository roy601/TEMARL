# Review record before PC2 execution

## Version 0.2 follow-up

Original v0.1 PC2 results were pulled at `d3069c17f`. Saved-data accounting
verified all 60 compressed artifacts / 1,080 episode trace hashes and tick ledgers.
New source/JSON/PowerShell syntax and possible-undefined-name checks were performed
without executing project tests or the simulator. Configuration comparison against
that commit confirmed the original gates, references, budgets, K and draw settings.
There are now **34 defined PC2 test cases**, plus exact legacy replay and four-arm
device smoke/resume checks. These new runtime checks have **not** run locally.
See `S3_FIX_REVIEW.md` for concrete failures, scoped fixes, ablations and limits.
The corrected protocol is a rule-audit baseline; learned actors are **not** forced
to follow it and receive no new supervised warm-start.

Original review follows (24 acceptance tests referred to the initial v0.1 version).

Only source/JSON parsing, PowerShell parsing, source inspection and Git scope/
ignore checks have been performed on the development PC. No project import,
selftest, rule audit, smoke run or training has been executed there. The 24
defined acceptance tests and device resume/replay smoke run are PC2 work.

| Risk found during review | Implementation/control |
|---|---|
| Calling a synthetic topology a real CAM-LDS network | Explicit synthetic hosts/links and deterministic placement; original zones retained |
| Decorative handoffs that do not change target execution | Actual stream owner, execution node and subsequent command processing change |
| Declaring necessity merely because messages exist | Physical cross-agent collection prerequisite plus a required metric gate against eight controls |
| A high service being ready instantly | One-tick preparation, including its full cost |
| Unlimited local trap capacity when two streams share a zone | One active trap per zone; handoff receivers must be free |
| IPPO accidentally using central inputs | Separate critic input builders, hidden-state/future/other-zone isolation tests |
| Describing v1 shared networks as fully independent IPPO | One shared network pair, shared normalization and endpoint requests explicitly documented |
| Reusing an MF encoder absent on PC2 | S2/S3 original records searched; hash, identity and BCE checks; no retraining fallback |
| Passing future or another zone's sequence into the encoder | Per-stream, per-zone observed-prefix logs only |
| Hiding a failed replay behind floating-point tolerance | Exact comparison naming the first different field; full tick traces include idle ticks |
| CF modifying the actual environment | Isolated live-state clone with immutable specifications; branch/parent isolation tests |
| CF repeatedly copying every old trace | Copy live state; shallow-copy immutable past records, preserving branch isolation |
| Misreporting equal compute | Equal on-policy ticks; all four CF branch steps counted separately |
| An untrained initialization winning selection | Separate initial row/weights; trained-only E1-first selection and final-policy rows |
| Unknown recorded position -1 indexing Admin | Unknown maps to uncontrolled gateway; no negative-index global one-hot |
| Silent budget bypass by invalid/fractional action IDs | Original integer action validator before arbitration |
| Stale results/resumes accepted after changes | Source/data/config/encoder/stack identity plus artifact hashes |
| Losing policy weights to the repository ignore rule | Explicit exceptions for selected, initial and final model files |
| Spending on training without demonstrated coordination benefit | Gate failure skips full training and preserves/publishes the negative audit |

Remaining empirical uncertainties: whether the protocol passes the metric gate;
whether v1 PPO learns it from scratch; whether the full-image decoy and six-command
trap assumptions drive results; frozen encoder behavior on fragmented histories;
and any MAPPO/IPPO difference. These must not be labeled solved before PC2 results.
The synthetic graph is not a packet-level simulator and the playbooks are not
adaptive attackers. Full model sensitivity and genuinely fresh attack validation
remain outside this small development pilot.
