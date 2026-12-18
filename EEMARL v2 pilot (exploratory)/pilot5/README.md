# Pilot 5: curriculum parts, arms and partner timing (exploratory, validation only)

Status (2026-12-18): code and tests are ready, and the pilot has not been run. The decision rules below are a **draft**. The user confirms or changes them before the run, and they are not changed after results are seen.

## What it answers

1. **Which part of the curriculum helps?** Transformer+MAPPO is trained under four conditions:
   - `neither` (v.1 training);
   - `cost` (only response costs ramp up);
   - `exposure` (only the dead-end exposure risk ramps up);
   - `both`.
2. **Do the other arms gain too, and is MAPPO different from IPPO?** Five arms are trained under `both`: Transformer+IPPO, GRU+MAPPO, LSTM+MAPPO, NoHistory+MAPPO and NoHistory+IPPO.
3. **Does the partner's timing matter?** Each trained policy is evaluated three ways, on the same draws:
   - normal;
   - partner removed: every high response of a non-zone agent becomes ordinary;
   - random timing: the same number of partner-high ticks per episode, placed at random ticks.

   If normal is clearly above random timing, the agents learned *when* to support a lure, not only to keep a partner on. Only S3 attacks use two zones, so this test is read on the S3 folds. The recorder also reports P(partner high | lure) and P(partner high | no lure).

## Design

- **Folds:** 3_ssh_apt, 3_vnc_puppet, 1_cron_pam, 1_autostart_localaccount, 6_macro_binary and 6_plugin, the same six as the first pilot.
- **Seeds:** 0 to 4.
- **Budget:** 1,024,000 steps (250 PPO updates).
- **Size:** Block A has 4 conditions × 6 folds × 5 seeds = 120 cells. Block B has 5 arms × 30 = 150 cells. Total: 270 cells.
- **Unchanged from v.1:** the trainer, evaluation, environment, rules, data, hyperparameters and encoders (the adopted v.1 encoders, hash-checked).
- **Curriculum:** installed for one cell by pointing `trainer.VecEnv` at `curriculum.factory`, and always restored afterwards. No v.1 file is edited. The factor goes from 0 to 1 over the first half of the updates. Evaluation always uses the original rules.
- **Checkpoint:** v.1's rule (official 20 validation repeats, E1 then P1), the same for every condition and arm.
- **Reported numbers:** 200 fresh validation draws per cell, not the draws used to pick the checkpoint. Every episode row is saved with its real repeat ID (0 to 199).
- **Identity:** each cell's identity combines:
  - the v.1 run identity (arm, seed, budget, hp, environment, rules, data, validation draws, encoder hash, v.1 code);
  - the condition and the pilot code hash;
  - the final-evaluation design.

  `complete()` recomputes the identity and checks every row file hash before a cell is counted, so a stale or edited cell is rerun, not reused.

## Tests

`python test_pilot.py` (about 5 seconds) checks:

- the curriculum schedule and each condition's parts;
- that `neither` gives exactly the v.1 training;
- that `both` changes training and the trainer is restored afterwards;
- that a run interrupted and resumed with the curriculum equals an uninterrupted run;
- the partner interventions;
- that repeat IDs are unique;
- that identity and completion reject another condition, another design, and a tampered row file.

`python pilot.py smoke` runs a 2-update cell end to end.

## Decision rules (DRAFT: the user confirms before the run)

All comparisons pair cells with the same fold and seed (30 pairs per contrast). This pilot is exploratory: 6 attacks only, and the v.1 test has already been seen.

1. **Curriculum (`both` vs `neither`, Transformer+MAPPO).** It passes if all of these hold:
   - P1 is at least +0.10 higher;
   - E1 is not lower;
   - P1 is higher in at least 4 of 6 folds;
   - mean P1 on the S3 folds is above 0 under `both`.

   Only if it passes is a full v.2 run proposed.
2. **Parts (`cost` and `exposure` vs `neither`).** Descriptive only: which part carries the gain, and its response cost.
3. **MAPPO vs IPPO (`both`).** Descriptive only. A difference is called consistent only if the same sign appears in at least 5 of 6 folds. It is never called proven from this pilot.
4. **Partner timing (S3 folds, 10 cells per arm).** "Timing matters" if normal is higher than random timing by at least 0.05 in P1, or 1.0 in E1, in at least 7 of 10 cells, with more lure chains.

## How to run (PC 1)

```
cd C:\Users\user5\TEMARL
git pull --no-rebase --no-edit
cd "EEMARL v2 pilot (exploratory)\pilot5"
python test_pilot.py
python pilot.py smoke --device cuda
python pilot.py plan
python pilot.py run --workers 12 --device cuda
python pilot.py verify
python pilot.py summary
```

`plan` must report "0 without an adopted encoder"; if it does not, the v.1 encoders are missing on that PC. `run` can be stopped and started again: complete cells are skipped, and an unfinished cell resumes from its last validation check. Expected time is about 1 to 2 hours with 12 workers; a v.1 2M-step cell took about 5 minutes on PC 1.

Commit `results/` afterwards. The `actor.pt` files and resume states are not committed (`.gitignore`).
