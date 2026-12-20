# S6 goal-loss training-curve diagnosis

Retrospective exploratory analysis of existing validation curves. Alternative weights were not retained, so alternative final-evaluation scores are unknown. The 95% floor is a proposed trade-off, not a guarantee of final engagement.

| Learner | Seed | E1-first update | Selection E1 | Selection P1 | P1-floor update | Selection E1 | Selection P1 | EV first/last 20 updates |
|---|---|---|---|---|---|---|---|---|
| allpos_MAPPO | 0 | 100 | 6.637 | 0.0000 | 100 | 6.637 | 0.0000 | 0.170 / 0.301 |
| allpos_MAPPO | 1 | 167 | 10.515 | 0.4559 | 167 | 10.515 | 0.4559 | 0.181 / 0.301 |
| allpos_MAPPO | 2 | 167 | 10.255 | 0.4853 | 150 | 10.098 | 0.5245 | 0.190 / 0.291 |
| allpos_MAPPO | 3 | 133 | 10.559 | 0.4510 | 133 | 10.559 | 0.4510 | 0.188 / 0.309 |
| allpos_MAPPO | 4 | 150 | 11.544 | 0.6127 | 167 | 11.417 | 0.6176 | 0.212 / 0.291 |
| allpos_IPPO | 0 | 100 | 6.853 | 0.0000 | 100 | 6.853 | 0.0000 | 0.157 / 0.201 |
| allpos_IPPO | 1 | 166 | 10.245 | 0.3775 | 133 | 9.902 | 0.4069 | 0.155 / 0.165 |
| allpos_IPPO | 2 | 167 | 10.917 | 0.5196 | 134 | 10.426 | 0.5294 | 0.178 / 0.175 |
| allpos_IPPO | 3 | 167 | 10.804 | 0.4510 | 167 | 10.804 | 0.4510 | 0.159 / 0.193 |
| allpos_IPPO | 4 | 150 | 11.588 | 0.5784 | 150 | 11.588 | 0.5784 | 0.179 / 0.191 |

allpos_MAPPO: alternative selection changes 2/5 seeds; mean selection P1 difference 0.882 percentage points.

allpos_IPPO: alternative selection changes 2/5 seeds; mean selection P1 difference 0.784 percentage points.

Both learners have selection P1=0 at every recorded checkpoint for seed 0. Their final-evaluation P1 is not zero: selection draws and final draws differ. This flags noisy/limited selection evidence; it does not establish broken learning or a critic cause.
A positive explained variance alone does not establish action quality or explain MAPPO-IPPO differences. This pilot must preserve the draws and reward to isolate selection. A larger selection set would be a separate experiment.
