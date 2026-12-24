# CasinoLimit cost-weight variant (EXPLORATORY)

Built 2026-12-24, **after** the CasinoLimit transfer test was opened. Every number from here is a second look at the
same held-out runs: exploratory, not a confirmation.

**Why.** `../casinolimit_headroom/` (select runs only) showed that adaptive responses have room on CasinoLimit
(hindsight E1 +2.6 to +4.4 over the best fixed response in every fold), but the training reward points away from E1:
the reward-best policies match the best fixed response's E1 at low cost, and that is what the learners learned.

**The one change.** Training costs × W, i.e. the frozen cost factor c (0 → 1 over the first half of the budget)
becomes W·c. Evaluation, checkpoint checks and references use the real costs. Arms, CAM-LDS-tuned configurations,
encoders, folds, seeds, budget, selection, held-out bundles, metrics and the decision rule (`CRITERIA_CL.json`) are
the transfer run's, imported and not copied.

**W = 0.1**, chosen by `../casinolimit_headroom/choose_weight.py` on select runs, by a rule written before it ran:
the largest W in {1, 0.75, 0.5, 0.25, 0.1, 0} for which the per-bundle reward-best policy's E1 is within 0.5 of the
per-bundle E1-best policy's E1 (mean of five folds). Pinned in `CHOSEN_WEIGHT.json`.

| W | E1 of the reward-best policy | depth | cost per engaged |
|---|---|---|---|
| 1 (transfer run) | 23.13 | 8.20 | 0.380 |
| 0.5 | 24.21 | 8.34 | 0.424 |
| 0.25 | 25.15 | 8.50 | 0.545 |
| **0.1** | **25.59** | 8.60 | 0.678 |
| 0 | 25.65 | 8.69 | 1.040 |
| E1-best | 25.65 | | |

**Commands (PC 1, which holds the transfer encoders):**
`.\Run-CW.ps1 -Workers 12` trains 150 cells (training and select runs only). `.\Run-CW.ps1 -Workers 12 -Open`
evaluates on the held-out runs, and only on the study owner's word.
`python clweight.py check` runs the local check: the cost factor is exactly W × frozen, checks are unchanged, and a
transfer-weight cell is refused.

**Claims allowed.** "Exploratory, with the training cost weight chosen after the CasinoLimit test was opened." The
claims stay about counterfactual credit and are not MAPPO over IPPO. No generalisation claim.
