# EEMARL v2 pilot (exploratory, 2026-12-17/18)

This folder records the exploratory checks run after the EEMARL v.1 test was opened on 2026-12-17. It is not part of v.1. Nothing in `EEMARL v.1/` or `EEMARL Comparison/` was changed. No encoder or actor `.pt` files are stored here.

The README was corrected on 2026-12-18 after an external review. Section 2 says which data each script used. Section 4 explains what the planner numbers mean.

## 1. Main finding

On the six validation folds tested, training went better with a curriculum. Early in training, response costs and the exposure risk of a lure without a partner were lowered. They then rose slowly to their full values. With this change, E1 and P1 both improved. This shows that the training method matters. The role of the reward has not been tested separately.

Details:

- **Same folds, seed 0, same budget (1,024,000 steps).** E1 went from 6.60 to 14.33 and P1 from 0.134 to 0.487. The return under the original reward, which already subtracts response cost, went from 4.93 to 9.98. So the base training stopped at a worse policy for the same objective.
- **Response cost about three times higher.** Cost per episode went from 3.38 to 10.56. Any reported gain must state this cost.
- **Not yet known:** whether the reward itself also holds P1 back. Section 4 gives a planner that knows the whole attack sequence in advance and reaches P1 0.5225 under the current reward. This number held in three sensitivity settings. The best result possible under the simulator's exact reward rule was not computed.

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
  - `conc.py` has two faults. The first run of a group always starts first. Its "K=2 exceeded = 0% with two attacks" is true by construction, because two streams cannot ask for more than 2 slots in a tick under the per-tick rule.
  - Section 8 replaces that part.

## 7. Known issues and next steps

Known issues in this archive:

- **Paths.** The scripts were run from a temporary folder.
  - `lab/lab.py`, `lab/show.py` and `lab/paired.py` hard-code this PC's path to `EEMARL v.1`.
  - `lab/weight.py` looks for `refs.json` one level above `lab/`, but the file is in `checks/`.
  - Scripts in `checks/` must be run from the `EEMARL v.1` folder.
- **Repeat IDs.** `lab/lab.py` writes `repeat = 0` for every evaluation episode (line 148). Only means are saved, so the means are unaffected, but the results cannot be audited repeat by repeat.
- **Experiment identity.** The result JSONs have no code, data or encoder hash. `lab/lab.py` skips a cell when a file with the same name exists (line 171) and does not check the settings.
- **Missing records.** No checkpoints and no per-episode rows are kept here.

Next steps:

1. **Done (2026-12-18).** `pilot5/` is the 5-seed pilot code. It fixes paths, experiment identity (settings and hashes, checked before reuse) and repeat IDs. The `lab/` archive above stays as it was run.
2. Run `pilot5/` on PC 1, on validation only. It trains Transformer+MAPPO under four curriculum conditions (neither, cost only, exposure only, both) and five more arms under `both`, with the same folds, seeds, budget and evaluation draws. It also runs the partner interventions on executed actions: normal, partner removed, a zone-stratified rate-matched intervention (primary) and an episode-wide one (descriptive). These are not pure timing tests; a gap is attributed to decoupling only where the realised usage matches within the locked tolerances. The decision rules in `pilot5/CRITERIA.json` (version 0.3) are a draft. The user confirms them before the run, and the first run locks them.
3. Decide on a full v.2 run only after that pilot. The user freezes the protocol before any full run.

## 8. Coordination audit (added 2026-12-18)

`checks/coordination_audit.py` (version 3, 2026-12-18) replaces the workload part of `conc.py`. It uses no training and no learned policy. It applies a fixed reference rule that knows each stream's current command and gives high priority. It is a workload check, not a policy and not a simulator result.

How it works:

- **Data.** It uses only the splits that have more than one distinct run: the validation splits of folds S2, S3 and S6. Together they hold 4 distinct attacks, which give 6 unique pairs. Every other fold has exactly 1 validation run and 1 test run. This is enough for an engineering check; a research claim needs new run-grouped splits (path C).
- **Start order.** Every start order is enumerated, and each schedule is counted once.
- **One response per zone.** When two streams are in the same zone in the same tick, the zone gives one response. It gives high if any stream there wants high; the lure demand is then logged as suppressed.
- **Holds (T2 decision).** A zone that holds a reservation from an earlier tick executes high for the whole hold. A lure demand there is logged as suppressed.
- **Partners (T1 decision).** A lure needs a partner: a zone that executes high and does not itself give a lure. Each partner takes at most 1 handoff per tick (capacity 1). Without a free partner, the lure asks for a new slot. A second lure that finds every partner full while K is full is logged as "blocked by capacity".
- **Priority (T4).** Priority rotates by zone ID, so the input order of the streams cannot change the result.
- **Tests.** `checks/test_coordination_audit.py` covers T1 to T4 and the K invariant, and all pass. `checks/coordination_audit_output.txt` holds the full output with raw counts.
- **Not measured.** Whether a handoff succeeds needs the simulator.
- **Earlier versions.**
  - Version 1 (commit `5b1639834`) counted pending requests as partners and could count two responses in one zone.
  - Version 2 (commit `ac8ef8019`) still let a luring zone act as a partner, let a zone with a running hold give a lure, and left suppressed lures out of the partner rate.
  - For 2 streams, K=1, h=1 the share of ticks with any denial went 21.6% (v1), 14.8% (v2), 15.0% (v3). In v3, 14.5% are budget denials (K full) and 0.5% are partner capacity blocks.

Results (fold-equal mean: S2, S3 and S6 each weigh 1/3; h = 1 / 2 / 3):

| Streams | K | Ticks with ≥2 zones active | Ticks with ≥2 streams in one zone | Ticks with a budget denial (K full) | Ticks with a partner capacity block | Share of new slot requests denied | Lure demands suppressed | Attempted lures with a partner |
|---|---|---|---|---|---|---|---|---|
| 2 | 2 | 35.0% | 24.9% | 0.0% / 0.0% / 0.1% | 0.0% / 0.0% / 0.0% | 0.0% / 0.0% / 0.4% | 21.1% / 46.3% / 57.1% | 100% |
| 3 | 2 | 57.3% | 47.9% | 1.6% / 2.8% / 3.7% | 0.0% / 0.0% / 0.0% | 1.1% / 7.4% / 15.1% | 37.5% / 59.8% / 67.5% | 100% |
| 2 | 1 | 35.0% | 24.9% | 14.5% / 19.7% / 21.7% | 0.5% / 0.1% / 0.1% | 14.1% / 44.4% / 59.8% | 21.1% / 42.2% / 47.8% | 97.8% / 99.4% / 99.5% |
| 3 | 1 | 57.3% | 47.9% | 31.0% / 39.0% / 41.5% | 0.8% / 0.4% / 0.3% | 25.2% / 62.2% / 76.3% | 37.5% / 55.0% / 56.5% | 97.0% / 98.3% / 98.4% |

- **Suppressed lures.** With 2 streams and h=1, 310 of 1,426 lure demands are suppressed because another stream in the same zone wants high. That is 21.7% pooled over the three folds, or 21.1% as the fold-equal mean shown in the table. The partner rate (97.8%) counts only the remaining, attempted lures. Longer holds suppress more lures, because a holding zone must execute high.
- **Same zone.** With 2 streams, both are in the same zone on 24.9% of active ticks, because S1 runs stay in the DMZ and S3 runs start there. The concurrent simulator must use a stated rule for this case; this audit's rule is one option.
- **Start order.** It changes the numbers only a little. With 2 streams, K=1 and h=1, all orders give 0.350 / 0.150 (ticks with ≥2 zones / ticks with a denial), against 0.372 / 0.154 with the biased grid.
- **What this does not show.** It says nothing about model performance. It shows only that K=1 creates competition for the budget. Whether coordination raises E1 or P1 is the question for the heuristic comparison and the MAPPO vs IPPO pilot.
- **Two streams with K=2.** The shared budget almost never binds, even with 3-tick holds. A budget-based coordination test needs K=1, or 3 streams with holds.
- **Removing the dead-end rule.** The concurrent plan drops the 0.4 dead-end risk. The earlier planner check found that this also removes most of the value of perfect teamwork: E1 +0.2 and P1 +0.02 to +0.03 at K=2.
- **Coordination in today's environment.** After the curriculum, both learners use lures with a partner in S3 folds:
  - lures 7.3 per episode and lure chains about 1.0 per episode;
  - almost no dead ends (MAPPO 0.00, IPPO 0.01);
  - base training used no lures at all.

  S1 and S6 attacks stay in one zone, so lures are not used there. Whether this is real coordination, or only a partner that always holds a high response, must be measured, for example with the partner's response conditioned on a lure.

## 9. Concurrent simulator, engineering version 0.2 (added 2026-12-18, corrected the same day)

`concurrent/` replays two distinct recorded attacks at once against the four zone agents. It uses K=1, a 1-tick hold, dead-end 0, and partner capacity 1; K=2 and dead-end 0.4 are kept as sensitivities. Details, tests and tables are in `concurrent/README.md`. This is exploratory work after the final v.1 test was seen; response effects and the overlap of attacks are simulated.

- **The rules are tested.** One stream with v.1's values gives exactly the v.1 episode. Version 0.2 stops terminal and exposed lures from reserving partner capacity (0.1 let them; the effect on the numbers was negligible).
- **Data.** Only the 4 validation attacks of S2, S3 and S6. Their 6 pairs share attacks and are not independent; the 20 draws per run repeat the same attacks. It is an engineering check, not evidence.
- **Comparisons now change one part at a time**, with information and local rule fixed (24 rules). Every number is saved per episode and can be recomputed with `python compare.py verify`.
- **These particular allowed rules protect almost nothing** (P1 about 0.03), because they react one command late. That does not show allowed information cannot reach P1. The privileged levels (current command; goal commands) are references, not policies and not bounds.
- **Concurrency costs protection.** With goal information, P1 is 0.550 alone and 0.437 together (independent rule).
- **Primary setting: the gain comes from goal-first slot allocation.** That change alone gives +0.073 P1 (4 of 6 pairs higher, 0 lower) at +0.26 cost. Partner provision adds +0.010 P1 for +3.58 cost. The full joint rule gives +0.067. Margin priority without goal information lowers P1 (−0.026).
- **Dead-end 0.4: partner provision dominates** (+0.25 P1). It also exists for a single stream, so it is mainly the v.1 lure mechanic, not concurrency.
- **Training interface added on 2026-12-19:** see section 10.

## 10. Concurrent training: the coordination pilot (added 2026-12-19, run on PC 1 on 2026-12-19; results in `concurrent_training/results/SUMMARY.md`)

`concurrent_training/` trains the four arms (Transformer or NoHistory × MAPPO or IPPO) on two attacks at once.
Details, commands and table definitions are in `concurrent_training/README.md`; the interface is in
`concurrent_training/INTERFACE.md`.

- **The world is sim 0.2, unchanged.**
- **The same actor information in all four arms:**
  - own local state;
  - the public zone occupancy after the last tick;
  - its own last grant or denial;
  - for history arms only, one past-only history per attack.
- **Two-stream gate:** v.1's gate is applied per attack and averaged over active attacks. With one attack it
  is exactly v.1's formula (tested).
- **Training:** existing reward + cost ramp, 1,024,000 processed commands per cell.
- **Pilot:** S2/S3/S6 × 5 seeds × 4 arms = 60 cells, validation only.
  - Only 4 distinct attacks and 6 distinct pairs: an engineering pilot.
  - The criteria were confirmed by the study owner on 2026-12-19, unchanged from the draft, before any production cell.
- **Tested on CPU here:** 33 hand-made tests (leakage, mixed histories, budget, P1, optimisation, fusion,
  resume, corrupt results, locks, workers), the real `run` entry point, and one full-size cell.
- **CUDA and the real encoders are checked on PC 1:** `preflight` and `smoke`.

## 11. Communication plan, Stage 0 (added 2026-12-19, not yet run)

`COMMUNICATION_MAPPO_PLAN.md` (rev. 3) plans communication for MAPPO in three stages. Only Stage 0 is written, in
`communication/` (details in its README).

- **No training.** The 30 Transformer actors of the coordination pilot are re-evaluated on their own final
  bundles under three slot rules: the simulator's own (must reproduce the saved rows exactly), a privileged
  goal-priority heuristic, and a random control. Only the simulator's `arbitrate` step is overridden.
- **Part 1** counts how eligible streams lost protection (associations); **Part 2** measures the rule changes
  (interventions on these policies).
- **Gate (confirmed 2026-12-19):** Stage A only if, for Transformer MAPPO, goal priority raises P1 by ≥ 0.03 on
  the mean with every fold positive, or ≥ 20% of lost streams had a denied high request at an unengaged
  goal-threatening command.
- **Tested on CPU here:** 16 tests. The run needs PC 1, where the actors are.
