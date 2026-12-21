# S3 message-use and response/slot diagnosis

No training. Normal replay matched every parent primary episode. Same-state zero-message comparisons are action/logit diagnostics, not P1 counterfactuals. Parent episode-level zero-message results are reported separately.

| Mode | Learner | E1 | P1 | Goal decision action-change % | Attacked decision action-change % | Parent full-zero P1 change (pp) | Goal-high denied | Unexposed goals with higher cheap score |
|---|---|---|---|---|---|---|---|---|
| self | allpos_MAPPO | 8.486 | 27.27% | 8.963742166517457 | 8.948863636363637 | -1.549 | 510 | 2051 |
| self | allpos_IPPO | 9.182 | 33.98% | 10.020340434642971 | 9.102004741796552 | -1.255 | 337 | 1399 |
| peer | allpos_MAPPO | 9.181 | 37.90% | 2.6797723745473356 | 3.991728973242407 | -0.353 | 304 | 1126 |
| peer | allpos_IPPO | 9.382 | 38.63% | 2.7493205101400795 | 4.142823816777133 | -1.843 | 290 | 1126 |

Per-seed response histograms, exposure/denial/lost-pathway associations, slot uses and partner events are in summary.json and cell results. Each defended goal command, its slot winners and message sensitivity are in goal_decisions.json.gz. Denial and exposure are not mutually exclusive; counts do not prove causal loss attribution. Per-command payoff alternatives ignore future exposure/partner value and do not establish better full-episode P1. All rows/traces are retrospective. No goal labels are fed to the actor, no weights updated, no sealed test opened.
