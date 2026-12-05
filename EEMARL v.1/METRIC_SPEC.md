# Response metrics
All values derive from verified step traces. Primary E1 = engaged commands per episode; primary P1 = fraction of eligible episodes with no goal completion under the inherited goal criterion. Average means over repeats/seeds within each recorded test run; paired comparisons use runs. Scenario results and few unseen scenarios are descriptive.

Response hit rate = engaged commands / commands executed in defended zones, pooled within run. Episode hit rate = fraction of episodes with any engagement. Exposure = fraction of exposed episodes. Depth = distinct engaged technique labels/episode. Lure chains = completed receiving interactions/episode. Longest engagement = longest consecutive engaged-command streak.

High response budget use = executed high-response steps/(K * actual episode length); unlimited sensitivity may exceed 1. Denied request share = downgraded requests/(4 * actual length). Response change rate = transitions with any changed executed response/(length-1); no transitions gives missing, not zero. Cost = sum of executed response costs. Normalised response cost denominator = recorded horizon * (K*0.5 + (4-K)*0.1), with K clipped to four; unlimited denominator is horizon*4*0.5. This measures maximum possible response spend, not placement cost.

Horizon-capped target score = first goal completion command/horizon, or 1 if absent. It is not observed mean target time. Traces/counts separately retain event observed, target time if observed, observed end length and termination; no survival claim is made.

No placement coverage, reallocation, anticipatory placement, placement precision, or placement response-time metrics remain. Gate quantiles describe per-agent means over gate units; saturation counts describe individual units. Histories stop before the current command. Internal act is executed response, proposed is policy request, dec_before is a legacy storage name for previous executed response.
