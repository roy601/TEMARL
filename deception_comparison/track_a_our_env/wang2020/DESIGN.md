# Wang et al. 2020 tabular Q-learning in TEMARL's environment: DESCRIPTIVE ARM (draft for D1.2)

**Status: DRAFT, 2026-11-29. Not frozen. No test set built or scored.**

**Entry condition:** Wang 2020's replication failed (`reproductions/wang2020/`: not
calibrated-replicated, calibration RMSE 13.29 > 5). D1.0's frozen rule D7 says a comparator whose
replication fails is reported as "not compared". This arm runs **only if the user relaxes D7 in
writing for D1.2**, and then only as a **descriptive** arm: reported, never tested, never claimed.

Source: Wang et al., IEEE Access 8:35792 (2020), as rebuilt in `reproductions/wang2020/`. The adapter
reuses the rebuild's `q_update` (Eq. 14 with the Eq. 15 learning rate 1/(1+visits), D20) and
`greedy` (random ties, F5) unchanged.

## Decisions (recommended choice; each needs the user's approval before the freeze)

| # | Gap | Recommended choice | Why |
|---|---|---|---|
| WA1 | State | The compromise alerts over the 6 positions as a bitmask (64 states) | Wang's state is the alarm vector over the 7 locations; our environment has no alarm noise |
| WA2 | Action | Two decoys on an unordered pair of different defended zones (Wang: one-to-one placement), each with a decoy type: 6 x 5 x 5 = 150 actions | Wang places 2 decoys without a type; our environment needs a type. As Hawkeyes HA1, the type is learned, not set by a hand rule |
| WA3 | Learning | Eq. 14 with Eq. 15's rate, gamma 0.9, epsilon 0.1, random ties: the rebuild's settings (Wang D12, D20) | unchanged from the rebuild |
| WA4 | Reward | Our environment's reward (D1.0 primary), per step | D7: their algorithm, our state, actions and reward |
| WA5 | Budget, selection | 2,000,000 environment steps; replay pool seed 900000 + seed; the Q-table with the best validation E1 at 10 evenly spaced points | as the other Track A arms |
| WA6 | Evaluation | Greedy with random ties, the tie stream seeded by the cell seed | Wang's F5 |
| WA7 | Outcomes, folds, seeds | As adapted Hawkeyes (HA8, HA9) | same units and random draws |
