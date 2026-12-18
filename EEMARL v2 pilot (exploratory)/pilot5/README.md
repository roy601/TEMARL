# Pilot 5: curriculum parts, arms and partner timing (exploratory, validation only)

Status (2026-12-18, version 3): code and tests are ready, and the pilot has not been run.

The decision rules are in `CRITERIA.json`, version `0.2-draft`.
- The user confirms them (sets `"status"` to start with `CONFIRMED`) or changes them before the 270-cell run.
- `pilot.py run` refuses a draft.
- At the first production run, the criteria are copied into `results/CRITERIA_LOCK.json` with their SHA-256. Later runs refuse a changed file, and `summary` decides with the locked copy.

## What it answers

1. **Which part of the curriculum helps?**
   - Transformer+MAPPO is trained under four conditions: `neither` (v.1 training), `cost` (only response costs ramp up), `exposure` (only the dead-end exposure risk ramps up) and `both`.
   - Paired by fold and seed, this gives 30 pairs per contrast.
2. **How do the arms compare under the same curriculum?**
   - Five arms are trained under `both`: Transformer+IPPO, GRU+MAPPO, LSTM+MAPPO, NoHistory+MAPPO and NoHistory+IPPO.
   - These arms have no `neither` cells. So this pilot **cannot** say the curriculum improved them. It only compares them under the same curriculum.
   - MAPPO vs IPPO is descriptive only.
3. **Does the partner's timing matter?** Each trained policy is evaluated four ways on the same 200 draws. Usage is counted on **executed** actions, after the K budget.
   - **normal.**
   - **partner removed:** every high response of a non-zone agent becomes ordinary.
   - **rate-matched in zone context (primary):**
     - For each zone agent (where the attacker is), the normal episode gives the partner's per-tick rate and the partner sets it used: which agents, which high classes, one or two partners.
     - In the control, the partner is high at random ticks with that rate, independent of the zone agent's action. On those ticks it copies one recorded set.
     - So the agent mix, class mix and partner cost match per zone context. Only the coupling to the zone agent's own lure is broken.
   - **rate-matched over the episode (descriptive):**
     - The same, but with one rate and one set list for the whole episode.
     - This also breaks *where* the partner acts.
     - The recorded partner is often the zone agent of the chosen tick and must be replaced, so the agent mix changes. The replacements are counted.

   Only S3 attacks use two zones, so this test is read on the S3 folds, which give 10 cells (2 folds × 5 seeds) per arm. This makes it an exploratory signal, not 10 independent attacks.

   **The usage check is fixed in advance** (`CRITERIA.json`). A gap counts as a timing effect only if both hold:
   - the control's achieved partner rate is within 0.02 of its expected rate;
   - the control does not give more than 10% less partner support (agent-ticks per step) than the normal run.

   Otherwise it is reported as "partner intervention reduced E1/P1", not as timing.

**First check of this test** (one cell: NoHistory+MAPPO, `both`, 3_ssh_apt, seed 0, CPU). It is one cell only, not evidence.

| Evaluation | E1 | Lure chains | Partner-high rate (executed) | Partner agents |
|---|---|---|---|---|
| normal | 10.77 | 1.02 | 0.221 | agent 1 only |
| rate-matched in zone context | 8.08 | 0.73 | 0.254 (expected 0.255) | agent 1 only |
| rate-matched over the episode | 4.14 | 0.21 | 0.223 | agents 0 and 1, half each (434 replacements) |
| partner removed | 3.02 | 0.00 | 0 | – |

- **Version 2** of the control used the episode-wide form (E1 4.08). Its 6.7 E1 gap mixed three things: tick-level timing, the zone context, and a changed agent mix.
- **In zone context**, the gap is 2.7 E1. Here the control gives *more* partner support than the normal run, so less support cannot explain the drop.
- P(partner high | lure) is 0.86 in the normal run, 0.66 in the zone-context control and 0.23 in the episode-wide control.
- P1 was 0 in all four.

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
- **Reported numbers:** 200 fresh validation draws per cell. Every episode row is saved under its real repeat ID (0 to 199).
- **Files per cell:** five episode files (four partner evaluations and a greedy check on the training attacks).
  - They are written with a fixed gzip header, so the same rows give the same bytes.
  - Their SHA-256 values are in `result.json`.
- **Identity:** each cell's identity combines:
  - the v.1 run identity (arm, seed, budget, hp, environment, rules, data, validation draws, encoder hash, v.1 code);
  - the curriculum condition, the pilot code and the final-evaluation design.
- **When a cell counts as complete:**
  - its saved identity equals the one recomputed now;
  - it lists exactly the five expected episode files, and each one matches its hash;
  - its device and software stack equals the one in `results/RUN_STACK.json`.

  A cell from another stack is invalid, and `run` re-runs it.

## Commands and their checks

| Command | What it checks | Exit code 1 when |
|---|---|---|
| `preflight --device cuda` | CUDA forward and backward; loads every encoder the plan needs (90) and checks its hashes | any encoder is missing or changed |
| `smoke --device cuda` | Transformer+MAPPO, 4 updates. It runs once straight through, and once interrupted after update 2 and resumed. Both must give the same decoded episode rows and actor tensors. | resume is not identical, or the cell is not complete |
| `plan` / `verify` | planned / complete / missing / invalid cells, with the reason for each invalid one | `verify`: the stack or criteria lock is missing, or not every planned cell is complete on the locked stack |
| `run --workers 12 --device cuda` | refuses draft or changed criteria and another stack; runs missing or invalid cells; complete cells are skipped; an unfinished cell resumes | any cell failed |
| `summary` | `results/SUMMARY.md` and `summary.json`, decided with the locked criteria | – |

`summary` reports:
- the condition and arm means (E1, P1, cost);
- every paired contrast with pairs (out of 30), mean difference, pairs better, folds better, and the per-fold differences;
- the S3 partner tests: E1, P1, cost and lure chains for all four evaluations; partner rate, agent-ticks and cost per step; P(partner high | lure) and otherwise; cells with matched usage; cells passing; and cells with a gap but unmatched usage;
- the decisions, labelled with the criteria version and whether they are locked.

A decision is printed only when all matched cells it needs are complete; otherwise it reads "not decided".

`python test_pilot.py` runs 13 tests in about 30 seconds on CPU:
- the curriculum schedule and each condition's parts;
- that `neither` gives exactly the v.1 training;
- that `both` changes training and the trainer is restored afterwards;
- that a resumed run equals an uninterrupted one;
- the partner meter on executed actions, with one and two partners;
- that the rate-matched control keeps the rate, agent-ticks, class mix and partner cost;
- the zone-context stratification and the episode-wide fallback with replacements;
- that row files are byte-identical when written at different times;
- the criteria lock (draft refused, a changed file refused);
- that `verify` fails on missing cells;
- the stack lock;
- that repeat IDs are unique;
- that identity and completion reject another condition, another design, a tampered row file, another stack and a missing file entry.

On this PC (no encoder checkpoints, CPU only):
- `preflight` correctly reports 90 of 90 encoders failing;
- `smoke --arm NoHistory_MAPPO` passes, with identical rows, tensors and file bytes after resume;
- `run` refuses the draft criteria.

The Transformer smoke and the CUDA checks must run on PC 1.

## How to run (PC 1)

```
cd C:\Users\user5\TEMARL
git pull --no-rebase --no-edit
cd "EEMARL v2 pilot (exploratory)\pilot5"
python test_pilot.py
python pilot.py preflight --device cuda
python pilot.py smoke --device cuda
python pilot.py plan
REM the user confirms CRITERIA.json ("status": "CONFIRMED ...") before this point
python pilot.py run --workers 12 --device cuda --only-block A
python pilot.py run --workers 12 --device cuda --only-block B
python pilot.py verify
python pilot.py summary
```

- Stop if `preflight` or `smoke` exits with an error.
- The smoke prints its run time. Check the worker count on the first few real cells before the full block. The estimate of about 1 to 2 hours for 270 cells with 12 workers is not measured yet; a v.1 2M-step cell took about 5 minutes on PC 1.
- Commit `results/` afterwards. The `actor.pt` files and resume states are not committed (`.gitignore`).
