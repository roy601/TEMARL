# Pilot 5: curriculum parts, arms and partner timing (exploratory, validation only)

Status (2026-12-18, version 2): code and tests are ready, and the pilot has not been run.

The decision rules are in `CRITERIA.json`, version `0.1-draft`. The user confirms or changes them before the 270-cell run, and they are not changed after results are seen. `summary` prints the criteria version and their SHA-256.

## What it answers

1. **Which part of the curriculum helps?**
   - Transformer+MAPPO is trained under four conditions: `neither` (v.1 training), `cost` (only response costs ramp up), `exposure` (only the dead-end exposure risk ramps up) and `both`.
   - Paired by fold and seed, this gives 30 pairs per contrast.
2. **How do the arms compare under the same curriculum?**
   - Five arms are trained under `both`: Transformer+IPPO, GRU+MAPPO, LSTM+MAPPO, NoHistory+MAPPO and NoHistory+IPPO.
   - These arms have no `neither` cells. So this pilot **cannot** say the curriculum improved them. It only compares them under the same curriculum.
   - MAPPO vs IPPO is descriptive only.
3. **Does the partner's timing matter?** Each trained policy is evaluated three ways on the same 200 draws. Usage is counted on **executed** actions, after the K budget.
   - **normal.**
   - **partner removed:** every high response of a non-zone agent becomes ordinary.
   - **rate-matched timing:**
     - The partner is high at random ticks, independent of the zone agent's action.
     - Its per-tick rate equals the executed partner-high rate of the normal run in that episode.
     - It uses the same agent and the same high class as the normal run.
     - The achieved rate and cost of both conditions are reported, so any remaining mismatch is visible.

   Only S3 attacks use two zones, so this test is read on the S3 folds, which give 10 cells per arm. The summary also reports P(partner high | lure) and P(partner high | no lure).

**First check of this test** (one cell: NoHistory+MAPPO, `both`, 3_ssh_apt, seed 0, CPU). It is one cell only, not evidence.

| Evaluation | E1 | Lure chains | Executed partner-high rate |
|---|---|---|---|
| normal | 10.77 | 1.02 | 0.221 |
| rate-matched timing | 4.08 | 0.24 | 0.219 |
| partner removed | 3.02 | 0.00 | 0 |

At the same partner usage, breaking the timing cost 6.7 E1. P(partner high | lure) was 0.86, against 0.08 otherwise. P1 was 0 in all three.

## Design

- **Folds:** 3_ssh_apt, 3_vnc_puppet, 1_cron_pam, 1_autostart_localaccount, 6_macro_binary and 6_plugin.
- **Seeds:** 0 to 4.
- **Budget:** 1,024,000 steps (250 PPO updates).
- **Size:** Block A has 120 cells and Block B has 150, so 270 in total.
- **Unchanged from v.1:**
  - the trainer, evaluation, environment, rules, data and hyperparameters;
  - the encoders: the adopted v.1 encoders, loaded and hash-checked by `registry.load`;
  - the deterministic numerics (`eemarl.device.configure` in every process).
- **Curriculum:** installed for one cell by pointing `trainer.VecEnv` at `curriculum.factory`, and always restored afterwards. No v.1 file is edited. The factor goes from 0 to 1 over the first half of the updates. Evaluation always uses the original rules.
- **Checkpoint:** v.1's rule (official 20 validation repeats, E1 then P1), the same in every condition and arm.
- **Reported numbers:** 200 fresh validation draws per cell, with every episode row saved under its real repeat ID (0 to 199).
- **Identity:** each cell's identity combines:
  - the v.1 run identity (arm, seed, budget, hp, environment, rules, data, validation draws, encoder hash, v.1 code);
  - the curriculum condition, the pilot code and the final-evaluation design.

  A cell counts only if its saved identity equals the one recomputed now and every row file matches its hash.
- **One device and software stack:**
  - The first production run writes `results/RUN_STACK.json`, and a later run on another stack is refused.
  - `verify` fails if complete cells come from more than one stack.
  - The device is not part of the identity, so a stack mix is caught here instead.

## Commands and their checks

| Command | What it checks | Exit code 1 when |
|---|---|---|
| `preflight --device cuda` | CUDA forward and backward; loads every encoder the plan needs (90) and checks its hashes | any encoder is missing or changed |
| `smoke --device cuda` | Transformer+MAPPO, 4 updates. It runs once straight through, and once interrupted after update 2 and resumed. Both must give identical rows and actor. | resume is not identical, or the cell is not complete |
| `plan` / `verify` | planned / complete / missing / invalid cells, with the reason for each invalid one | `verify`: not every planned cell is complete, or the stacks are mixed |
| `run --workers 12 --device cuda` | runs the missing cells; complete cells are skipped, and an unfinished cell resumes | any cell failed |
| `summary` | `results/SUMMARY.md` and `summary.json` | – |

`summary` reports:
- the condition and arm means (E1, P1, cost);
- every paired contrast with pairs (out of 30), mean difference, pairs better, folds better, and the per-fold differences;
- the S3 partner tests with usage, cost and the number of cells passing the timing threshold;
- the decisions under the criteria, labelled with the criteria version.

A decision is printed only when all matched cells it needs are complete; otherwise it reads "not decided".

`python test_pilot.py` runs 10 tests in about 20 seconds on CPU:
- the curriculum schedule and each condition's parts;
- that `neither` gives exactly the v.1 training;
- that `both` changes training and the trainer is restored afterwards;
- that a resumed run equals an uninterrupted one;
- that the partner meter counts executed actions;
- that rate-matched timing keeps the rate, agent and class;
- that `verify` fails on missing cells;
- the stack lock;
- that repeat IDs are unique;
- that identity and completion reject another condition, another design, and a tampered row file.

On this PC (no encoder checkpoints, CPU only), `preflight` correctly reports 90 of 90 encoders failing, and `smoke --arm NoHistory_MAPPO` passes with an identical resume. The Transformer smoke and the CUDA checks must run on PC 1.

## How to run (PC 1)

```
cd C:\Users\user5\TEMARL
git pull --no-rebase --no-edit
cd "EEMARL v2 pilot (exploratory)\pilot5"
python test_pilot.py
python pilot.py preflight --device cuda
python pilot.py smoke --device cuda
python pilot.py plan
python pilot.py run --workers 12 --device cuda --only-block A
python pilot.py run --workers 12 --device cuda --only-block B
python pilot.py verify
python pilot.py summary
```

- Stop if `preflight` or `smoke` exits with an error.
- The smoke prints its run time. Use the time of the first few real cells to check the estimate: about 1 to 2 hours for 270 cells with 12 workers, since a v.1 2M-step cell took about 5 minutes on PC 1.
- Commit `results/` afterwards. The `actor.pt` files and resume states are not committed (`.gitignore`).
