# CasinoLimit: standing decoys by zone, and comparator (a) (development data)

EEMARL v3 CasinoLimit zone-standing addendum 0.1 (2026-12-30); written 2026-12-30T00:23:45. CasinoLimit, goal `privesc`, folds CL1, CL4, seeds 10-19 (the learners' own development score bundles, the Stage 2 jobs' bundles). Standing low_network decoys only in the listed zones (a zone without a want whose base action is ordinary answers low_network). Empty list = the base rule; all four = the base rule's '+low' (both checked equal to Stage 2 exactly). **Development data, not an independent evaluation.**

## Ranking (every deployable rule of Stage 2 and every zone subset; seeds 10-19)

Order: E1, then P1, then the lowest cost per engaged (v3_headroom's choice of the best deployable rule).

| Rank | Rule | E1 | P1 | depth | cost per engaged | E1, seeds 10-14 | E1, seeds 15-19 |
|---|---|---|---|---|---|---|---|
| 1 | `joint:predicted_sum+low[start,bastion,meet]` | 18.820 | 0.012 | 7.546 | 0.662 | 18.751 | 18.889 |
| 2 | `joint:predicted_sum+low` | 18.820 | 0.012 | 7.546 | 0.833 | 18.751 | 18.889 |
| 3 | `joint:predicted_sum+low[start,bastion,meet,intranet]` | 18.820 | 0.012 | 7.546 | 0.833 | 18.751 | 18.889 |
| 4 | `joint:predicted_sum+low[start,meet,intranet]` | 18.740 | 0.008 | 7.522 | 0.672 | 18.668 | 18.812 |
| 5 | `joint:predicted_sum+low[start,meet]` | 18.740 | 0.008 | 7.522 | 0.501 | 18.668 | 18.812 |
| 6 | `fixed low_network` | 18.683 | 0.011 | 7.438 | 0.734 | 18.601 | 18.765 |
| 7 | `joint:predicted_sum+low[bastion,meet]` | 18.452 | 0.012 | 7.486 | 0.623 | 18.411 | 18.492 |
| 8 | `joint:predicted_sum+low[bastion,meet,intranet]` | 18.452 | 0.012 | 7.486 | 0.797 | 18.411 | 18.492 |
| 9 | `joint:predicted_burn+low[start,bastion,meet]` | 18.424 | 0.013 | 7.496 | 0.603 | 18.337 | 18.512 |
| 10 | `joint:predicted_burn+low` | 18.424 | 0.013 | 7.496 | 0.784 | 18.337 | 18.511 |
| 11 | `joint:predicted_burn+low[start,bastion,meet,intranet]` | 18.424 | 0.013 | 7.496 | 0.784 | 18.337 | 18.511 |
| 12 | `joint:lookup_sum+low` | 18.375 | 0.022 | 7.470 | 0.873 | 18.316 | 18.435 |
| 13 | `joint:predicted_sum+low[meet,intranet]` | 18.367 | 0.008 | 7.462 | 0.633 | 18.324 | 18.410 |
| 14 | `joint:predicted_sum+low[meet]` | 18.367 | 0.008 | 7.462 | 0.459 | 18.325 | 18.410 |
| 15 | `joint:predicted_burn+low[start,meet,intranet]` | 18.323 | 0.008 | 7.460 | 0.611 | 18.229 | 18.418 |

**Choice by the rule above: `joint:predicted_sum+low[start,bastion,meet]`.**

## The choice against the earlier candidates (paired by fold and seed: mean [95% CI] (folds better))

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| `joint:predicted_sum+low[start,bastion,meet]` − `fixed low_network` | +0.137 [+0.078, +0.196] (2/2) | +0.001 [-0.000, +0.002] (2/2) | +0.108 [+0.096, +0.120] (2/2) | -0.072 [-0.074, -0.069] (0/2) |
| `joint:predicted_sum+low[start,bastion,meet]` − `joint:predicted_sum+low` | +0.000 [-0.000, +0.001] (1/2) | +0.000 (0/2) | +0.000 [-0.000, +0.000] (0/2) | -0.170 [-0.172, -0.169] (0/2) |

## Every addendum rule (seeds 10-19)

| Rule | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| `joint:predicted+low[]` | 17.285 | 0.009 | 7.373 | 0.414 |
| `joint:predicted+low[bastion,intranet]` | 17.368 | 0.013 | 7.397 | 0.768 |
| `joint:predicted+low[bastion,meet,intranet]` | 17.884 | 0.013 | 7.417 | 0.844 |
| `joint:predicted+low[bastion,meet]` | 17.885 | 0.013 | 7.417 | 0.667 |
| `joint:predicted+low[bastion]` | 17.368 | 0.013 | 7.397 | 0.585 |
| `joint:predicted+low[intranet]` | 17.286 | 0.009 | 7.373 | 0.597 |
| `joint:predicted+low[meet,intranet]` | 17.804 | 0.008 | 7.393 | 0.678 |
| `joint:predicted+low[meet]` | 17.804 | 0.008 | 7.393 | 0.500 |
| `joint:predicted+low[start,bastion,intranet]` | 17.778 | 0.013 | 7.473 | 0.804 |
| `joint:predicted+low[start,bastion,meet,intranet]` | 18.260 | 0.013 | 7.482 | 0.879 |
| `joint:predicted+low[start,bastion,meet]` | 18.260 | 0.013 | 7.482 | 0.706 |
| `joint:predicted+low[start,bastion]` | 17.778 | 0.013 | 7.473 | 0.626 |
| `joint:predicted+low[start,intranet]` | 17.698 | 0.009 | 7.448 | 0.638 |
| `joint:predicted+low[start,meet,intranet]` | 18.182 | 0.008 | 7.458 | 0.717 |
| `joint:predicted+low[start,meet]` | 18.182 | 0.008 | 7.458 | 0.543 |
| `joint:predicted+low[start]` | 17.698 | 0.009 | 7.448 | 0.459 |
| `joint:predicted_burn+low[]` | 16.636 | 0.009 | 7.231 | 0.183 |
| `joint:predicted_burn+low[bastion,intranet]` | 16.749 | 0.013 | 7.273 | 0.575 |
| `joint:predicted_burn+low[bastion,meet,intranet]` | 17.684 | 0.013 | 7.351 | 0.708 |
| `joint:predicted_burn+low[bastion,meet]` | 17.685 | 0.013 | 7.352 | 0.519 |
| `joint:predicted_burn+low[bastion]` | 16.749 | 0.013 | 7.273 | 0.376 |
| `joint:predicted_burn+low[intranet]` | 16.636 | 0.009 | 7.232 | 0.384 |
| `joint:predicted_burn+low[meet,intranet]` | 17.582 | 0.009 | 7.315 | 0.527 |
| `joint:predicted_burn+low[meet]` | 17.581 | 0.009 | 7.314 | 0.337 |
| `joint:predicted_burn+low[start,bastion,intranet]` | 17.738 | 0.013 | 7.458 | 0.653 |
| `joint:predicted_burn+low[start,bastion,meet,intranet]` | 18.424 | 0.013 | 7.496 | 0.784 |
| `joint:predicted_burn+low[start,bastion,meet]` | 18.424 | 0.013 | 7.496 | 0.603 |
| `joint:predicted_burn+low[start,bastion]` | 17.738 | 0.013 | 7.458 | 0.465 |
| `joint:predicted_burn+low[start,intranet]` | 17.630 | 0.009 | 7.420 | 0.472 |
| `joint:predicted_burn+low[start,meet,intranet]` | 18.323 | 0.008 | 7.460 | 0.611 |
| `joint:predicted_burn+low[start,meet]` | 18.322 | 0.008 | 7.460 | 0.428 |
| `joint:predicted_burn+low[start]` | 17.630 | 0.009 | 7.419 | 0.283 |
| `joint:predicted_sum+low[]` | 17.826 | 0.008 | 7.442 | 0.373 |
| `joint:predicted_sum+low[bastion,intranet]` | 17.913 | 0.013 | 7.466 | 0.722 |
| `joint:predicted_sum+low[bastion,meet,intranet]` | 18.452 | 0.012 | 7.486 | 0.797 |
| `joint:predicted_sum+low[bastion,meet]` | 18.452 | 0.012 | 7.486 | 0.623 |
| `joint:predicted_sum+low[bastion]` | 17.913 | 0.013 | 7.466 | 0.543 |
| `joint:predicted_sum+low[intranet]` | 17.826 | 0.008 | 7.442 | 0.553 |
| `joint:predicted_sum+low[meet,intranet]` | 18.367 | 0.008 | 7.462 | 0.633 |
| `joint:predicted_sum+low[meet]` | 18.367 | 0.008 | 7.462 | 0.459 |
| `joint:predicted_sum+low[start,bastion,intranet]` | 18.314 | 0.013 | 7.536 | 0.759 |
| `joint:predicted_sum+low[start,bastion,meet,intranet]` | 18.820 | 0.012 | 7.546 | 0.833 |
| `joint:predicted_sum+low[start,bastion,meet]` | 18.820 | 0.012 | 7.546 | 0.662 |
| `joint:predicted_sum+low[start,bastion]` | 18.314 | 0.013 | 7.536 | 0.584 |
| `joint:predicted_sum+low[start,intranet]` | 18.232 | 0.008 | 7.513 | 0.594 |
| `joint:predicted_sum+low[start,meet,intranet]` | 18.740 | 0.008 | 7.522 | 0.672 |
| `joint:predicted_sum+low[start,meet]` | 18.740 | 0.008 | 7.522 | 0.501 |
| `joint:predicted_sum+low[start]` | 18.232 | 0.008 | 7.513 | 0.418 |

Problems: none
