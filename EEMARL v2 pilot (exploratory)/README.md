# EEMARL v2 pilot (exploratory, 2026-12-17/18)

This folder records the exploratory checks run after the EEMARL v.1 test was opened on 2026-12-17. It is not part of v.1. Nothing in `EEMARL v.1/` or `EEMARL Comparison/` was changed. No encoder or actor `.pt` files are stored here.

The README was corrected on 2026-12-18 after an external review. Section 2 says which data each script used. Section 4 explains what the planner numbers mean.

## 1. Main finding

On the six validation folds tested, training went better with a curriculum. Early in training, response costs and the exposure risk of a lure without a partner were lowered. They then rose slowly to their full values. With this change, E1 and P1 both improved. This shows that the training method matters. The role of the reward has not been tested separately.

Details:

- **Same folds, seed 0, same budget (1,024,000 steps).** E1 went from 6.60 to 14.33 and P1 from 0.134 to 0.487. The return under the original reward, which already subtracts response cost, went from 4.93 to 9.98. So the base training stopped at a worse policy for the same objective.
- **Response cost about three times higher.** Cost per episode went from 3.38 to 10.56. Any reported gain must state this cost.
- **Not yet known:** whether the reward itself also holds P1 back. Section 4 shows that the reward's best policy reaches P1 near 0.52, but only for a planner that knows the whole attack in advance.

## 2. Which data was used

| Part | Data it read | Test runs? |
|---|---|---|
| RL pilot (`lab/lab.py`) | Training runs for training. Validation runs for checkpoint choice and final evaluation. Training runs for the `train_greedy` check. | No. No learned policy was run on a test run. |
| `checks/dp.py` table, `checks/depth_bound.py` | The 29 known-variant runs. Each is the **test run** of its own fold, and training or validation data in other folds. | **Yes** (attack sequences only) |
| `checks/zones.py`, `checks/conc*.py` | Training, validation and test runs of every fold. | **Yes** (attack sequences only) |
| `checks/refs*.py`, `checks/qmdp.py` | Validation runs for evaluation. `qmdp.py` plans from training runs. | No |
| `checks/curve.py`, `checks/noise.py` | Saved v.1 validation records in `results_standalone/cells`. `curve.py` also solves the planner on every run but reports training and validation only. | Not reported |

The diagnostics used test attack sequences: commands, zones and labels. They did not use test results. They were run after the v.1 test was opened. So the diagnostics are not test-independent, and everything in this folder, including any v.2, is exploratory.

## 3. What the curriculum changes

The curriculum touches the 64 training environments only. A factor `c` rises from 0 to 1 over the first half of the PPO updates and multiplies two things:

1. **Response costs.** This is a reward term.
2. **The dead-end exposure probability.** This is the extra 0.4 exposure risk of a lure without a partner. It is an environment rule, not a reward, so the curriculum also changes what happens during training.

The second half of training and all evaluation use the original rules. The code is in `lab/lab.py` (variant `curr`). Which of the two parts helps is not known yet; see section 7.

## 4. The planner (`checks/dp.py`)

- The planner knows the **whole recorded attack sequence in advance**: commands and zones, but not the random draws. A deployed defender cannot do this. Its numbers are a privileged reference, not an achievable target.
- `checks/qmdp.py` is the deployable version. It plans from training attacks and past commands only.
- On the 29 known-variant runs, the planner's best policy under the current reward gives **E1 16.12 and P1 0.5225**. This is the meaning of "P1 near 52%".
- **Shortcut.** The planner counts a technique as new at its first *appearance* in the attack (`dp.py` line 21). The environment counts it as new at its first *engagement* (`EEMARL v.1/eemarl/envs/env.py` lines 173 and 178).
  - Example: a technique appears twice, each time with a 50% chance of engagement. The true expected bonus is 0.75; the planner gives 0.5.
- **Sensitivity check** (`checks/depth_bound.py`). The planner was solved three ways:
  - with the shortcut;
  - with no depth bonus at all;
  - with the bonus on every engagement.

  All three give exactly E1 16.12 and P1 0.522. The true rule lies between the two extremes at every step, so the shortcut very likely does not change these numbers. The optimum under the environment's real rule was not computed, so this is not a proof.
- The same shortcut is used by `qmdp.py`, `refs.py` (the "ideal" reference), `curve.py` and the teacher in `lab.py` (variant `warm`). Their E1 and P1 come from simulation in the real environment, so the numbers are correct for those policies. Only the word "optimal" needs this caveat.

## 5. Pilot results

Setup:
- 6 folds: 3_ssh_apt, 3_vnc_puppet, 1_cron_pam, 1_autostart_localaccount, 6_macro_binary and 6_plugin.
- 1,024,000 training steps.
- 200 fresh validation draws under the original rules.
- Return is the mean episode reward under the original reward.

| Training | Arm | Seed | E1 | P1 | Cost | Return |
|---|---|---|---|---|---|---|
| base (v.1 settings) | Transformer+MAPPO | 0 | 6.60 | 0.134 | 3.38 | 4.93 |
| goal penalty 10 | Transformer+MAPPO | 0 | 7.12 | 0.224 | 3.66 | 5.41 |
| entropy 0.05 → 0.005 (**3 folds only**) | Transformer+MAPPO | 0 | 10.03 | 0.277 | 5.78 | 7.24 |
| **curriculum** | Transformer+MAPPO | 0 | **14.33** | **0.487** | 10.56 | 9.98 |
| curriculum | Transformer+MAPPO | 1 | 13.81 | 0.444 | 11.46 | 8.27 |
| curriculum | Transformer+MAPPO | mean of 0 and 1 | 14.07 | 0.465 | 11.01 | 9.12 |
| curriculum | Transformer+IPPO | 0 | 13.28 | 0.428 | 11.73 | 7.06 |
| curriculum | NoHistory+MAPPO | 0 | 11.15 | 0.341 | 12.03 | 2.85 |
| fixed response chosen for P1 | – | draws of seeds 0 and 1 | 6.88 | 0.430 | – | – |

Teacher start (planner on training attacks, then imitation, then PPO, 512,000 steps): Transformer+MAPPO, 2 seeds, E1 14.39, P1 0.431, cost 8.54 (`lab/out/warm__*`).

**Second comparison, against the finished v.1 runs.**

- Same folds, seeds and official 20 validation draws.
- Both sides use the best validation check during training, so both are optimistic in the same way.
- The budgets differ: 1,024,000 steps for the pilot, 1,998,848 for v.1.

| Arm, seed | Curriculum pilot E1 / P1 | Finished v.1 run E1 / P1 |
|---|---|---|
| Transformer+MAPPO, seed 0 | 13.85 / 0.383 | 7.57 / 0.158 |
| Transformer+MAPPO, seed 1 | 15.64 / 0.483 | 7.74 / 0.142 |
| Transformer+IPPO, seed 0 | 12.76 / 0.333 | 6.76 / 0.117 |
| NoHistory+MAPPO, seed 0 | 10.63 / 0.233 | 5.99 / 0.108 |

Seed 0 is the cleanest comparison, because it is matched on folds, seed and budget. Seed 1 supports it, but it has no matched base pilot, and its comparison is against v.1 with a different budget.

## 6. What the pilot does not show

- **That MAPPO beats IPPO.** There is only one matched seed: MAPPO is higher in 4 of 6 folds on E1 and 3 of 6 on P1.
- **That P1 beats the fixed response.** The gap is 0.465 against 0.430, a small validation gap; MAPPO is higher in 9 of 12 cells.
- **That the effect holds at full scale.** The sample is 6 attacks. The 200 draws repeat the same 6 attacks; they are not 1,200 independent attacks. Base training ran with seed 0 only, and the entropy test used 3 folds only.
- **Anything general about concurrency.** `checks/conc*.py` used a few hand-picked schedules and the planner above. In those tested settings the extra value of perfect teamwork was small, especially without the dead-end rule. This does not show that concurrency cannot help, or that K=1 is required.

## 7. Known issues and next steps

Known issues in this archive:

- **Paths.** The scripts were run from a temporary folder.
  - `lab/lab.py`, `lab/show.py` and `lab/paired.py` hard-code this PC's path to `EEMARL v.1`.
  - `lab/weight.py` looks for `refs.json` one level above `lab/`, but the file is in `checks/`.
  - Scripts in `checks/` must be run from the `EEMARL v.1` folder.
- **Repeat IDs.** `lab/lab.py` writes `repeat = 0` for every evaluation episode (line 148). Only means are saved, so the means are unaffected, but the results cannot be audited repeat by repeat.
- **Experiment identity.** The result JSONs have no code, data or encoder hash. `lab/lab.py` skips a cell when a file with the same name exists (line 171) and does not check the settings.
- **Missing records.** No checkpoints and no per-episode rows are kept here.

Proposed next steps (the user has not approved building v.2 yet):

1. Fix paths, experiment identity (settings and hashes) and repeat IDs before the 5-seed pilot.
2. Run the 5-seed pilot on validation only, with the same folds, seeds, training budget and evaluation draws for every arm. Split the curriculum into four arms: neither, cost only, exposure only, and both. This shows which part raises protection and what extra response cost it brings.
3. Decide on a full v.2 run only after that matched pilot. The user freezes the protocol before any full run.
