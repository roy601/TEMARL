# EEMARL v2 pilot (exploratory, 2026-12-17/18)

This folder is a record of the exploratory checks that were run after the EEMARL v.1 test was opened. It is not part of v.1. Nothing in `EEMARL v.1/` or `EEMARL Comparison/` was changed.

- The pilot used validation and training data only. No test run was used.
- The pilot is exploratory: the v.1 test had already been seen.
- No encoder or actor `.pt` files are stored here.
- These scripts were written in a temporary folder and run from there. Their paths may need fixing before they run again.

## Question

Why is P1 low for Transformer + MAPPO, and what would raise it?

## Main finding

Low P1 comes from how the model learns, not from the reward.

- The exact planner (`checks/dp.py`) finds the best response for each attack under the current reward. On the 29 known-variant runs this gives E1 16.12 and P1 0.522.
- The finished v.1 policies do not reach that level even on their own training attacks.
- Early in training the cost and dead-end penalties push the policy away from lures and high responses, and it does not recover.

## Pilot

The pilot used 6 folds: 3_ssh_apt, 3_vnc_puppet, 1_cron_pam, 1_autostart_localaccount, 6_macro_binary and 6_plugin. Each cell was trained for 1M steps and evaluated on 200 fresh validation draws.

| Training | E1 | P1 |
|---|---|---|
| base (v.1 settings) | 6.60 | 0.134 |
| goal penalty 10 | 7.12 | 0.224 |
| entropy 0.05 -> 0.005 (3 folds) | 10.03 | 0.277 |
| **curriculum, T+MAPPO, 2-seed mean** | **14.07** | **0.465** |
| curriculum, T+IPPO, seed 0 | 13.28 | 0.428 |
| curriculum, NoHistory+MAPPO, seed 0 | 11.15 | 0.341 |
| fixed response chosen for P1 (same draws) | 6.88 | 0.430 |

How the curriculum works:

- Response costs and the dead-end exposure are multiplied by a factor that rises from 0 to 1 over the first half of training.
- The factor applies to the training environments only.
- Evaluation always uses the full original rules.
- The code is in `lab/lab.py` (variant `curr`).

## What the pilot does not show

- That MAPPO beats IPPO. The evidence is one seed: MAPPO was ahead in 4 of 6 folds on E1 and 3 of 6 on P1.
- That P1 beats the fixed response. MAPPO was higher in 9 of the 12 cells, but the mean gap is small.

Proposed next step: build v.2 in a new folder. The only change from v.1 is the curriculum, applied the same way in every arm. Then run a 5-seed pilot, the user freezes the protocol, and the full run follows. v.2 has not been built yet.

## Files

- `checks/`: exact planner (`dp.py`), deployable planner (`qmdp.py`), reference policies (`refs*.py/json`), concurrency checks (`conc*.py`), zone check (`zones.py`), learning curves (`curve.py`) and noise and power checks (`noise.py`).
- `lab/lab.py`: copy of the trainer loop with switches for the variants.
- `lab/out/*.json`: result of every pilot cell.
- `lab/{show,paired,diff,weight}.py`: scripts that summarise the cells.
