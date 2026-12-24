# Safe decoy collection after containment

This development extension keeps a contained attacker isolated while processing the remaining recorded CasinoLimit commands inside its decoy. It audits coordinated and independent rules. MAPPO/IPPO training has not been implemented or evaluated here.

The original `../casinolimit_mission/` code and results remain available. This folder has its own code, manifests, results, and tests.

## State transitions

Production mission stages, artificial Admin target, four fixed honeypots, K=1, engagement/exposure assumptions, delayed messages, response costs, and three simultaneous streams follow the original synthetic mission specification.

When a decoy visit obtains its second engagement, the stream enters a permanent isolation condition. With safe collection enabled its interaction status becomes `collecting`. Its location remains the same decoy. Its production stage cannot advance and no action can hand it back to production or to a second decoy. Its pending decoy timeout no longer releases it.

Only the remaining recorded commands can be processed. Commands retain their technique order and index. There are no generated commands, replays of already consumed commands, or extra depth bonuses. Each recorded command is still evaluated for engagement using its paired draw and the response actually executed after K arbitration.

A contained session completes collection at trace exhaustion. If it detects deception, collection stops and its protection outcome remains contained. The same exposure rule applies before containment. Exposure before isolation still allows production attack progression and does not count as protection.

`safe_collection=False` selects the previous behavior, ending the stream immediately on containment. Both configurations are evaluated on the same bundles and draws. A regression test compares the terminate variant against the original implementation across CasinoLimit validation bundles and all three rule modes.

This is simulated network isolation. There is no live honeynet, real session transport, verified firewall rule, or evidence that a human attacker would continue executing its original command sequence after redirection. Perfect isolation and replay continuation are explicit model assumptions.

## Rules and resources

All rules receive the same local isolation indicator. They use low_network for ordinary collection-only sessions. Uncontained decoy visits still request high response. The coordinated rule can also prepare a receiver in response to a delayed peer request. Independent local and patrol rules retain their original decision logic for uncontained sessions.

Collection consumes the same executed response costs and high-response slots as every other session. Sharing a zone with an active decoy visit or receiver preparation can cause the collection stream to use that zone's high response. There is no free high response or additional K budget. Protection of an already isolated stream is permanent, while other concurrent streams can still be compromised or affected by shared resource use.

Conditions are primary safe collection, no messages, no handoffs, K=4, and terminate-on-containment. The first four use safe collection. The last is the matched historical termination control. The environment probabilities and target definition have not been adjusted using the new audit outcomes.

## Metrics

- E1 counts only engaged recorded commands per stream.
- `pre_E1` includes engagements through the command that establishes containment.
- `post_E1` counts engagements of later commands in an isolated decoy. E1 equals pre_E1 plus post_E1.
- Depth is the union of engaged technique labels across the whole stream. A repeated technique is counted once. Pre/post technique counts must not be added to form depth.
- `post_commands` counts all commands processed after isolation, including unsuccessful engagements.
- Synthetic P1 counts explicit containment. Compromise and unresolved rates are reported beside it. Exhausting a trace without isolation remains unresolved.
- Actual cost includes all collection responses and message costs. Report additional E1/depth together with its cost and any change in protection of concurrent streams.

The old and new E1 values differ partly because safe collection observes more commands after successful containment. This is an intentional change in episode behavior, not evidence of a better trained response policy. Use within-version comparisons when making algorithm claims.

## Audit and verification

The default audit uses five legacy validation groups, 12 matched bundles per group, three draw seeds, three rules and five conditions. That gives 2,700 evaluations. Each bundle has three distinct recorded attackers starting simultaneously. These are development data and repeated draws of previously analysed attacks.

Draws are keyed by draw seed, recorded run ID, recorded command index and event channel. Identical command/draw pairs stay aligned between conditions after their trajectories diverge. Individual states can differ as a consequence of prior interactions.

Tests cover permanent isolation under every response class, target-stage invariants, real command redirection, command uniqueness and order, duplicate-depth prevention, exposure handling, last-command containment, hard K, actual cost, local observations, input-order invariance, baseline reproduction and artifact corruption. The full verifier replays all episodes, checks event digests, code/data/config identity and coverage, and rebuilds the report. Code/data text hashes and summary comparison tolerate LF/CRLF differences in Windows checkouts.

CPU Python 3.10+ and the standard library suffice. Run from the repository root.

```powershell
& '.\EEMARL v2 pilot (exploratory)\casinolimit_safe_collection\Run-PC2.ps1'
```

Outputs are `results/MANIFEST.json`, `results/rows.json.gz`, and `results/SUMMARY.md`. Existing files with a different code/data/config identity are rejected. Choose a fresh directory with `--output` for further experiments. No prior study output is overwritten.
