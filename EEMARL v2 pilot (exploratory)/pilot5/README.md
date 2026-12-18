# Pilot 5: curriculum parts, arms and partner interventions (exploratory, validation only)

Status (2026-12-18, version 4): code and tests are ready. The pilot has not been run.

**Nature.** This is exploratory work, started after the final v.1 test was opened and seen. Its rules are practical continuation rules, not statistical tests. Folds and seeds are not independent attacks.

The decision rules are in `CRITERIA.json`, version `0.3-draft`.
- The user confirms them (sets `"status"` to start with `CONFIRMED`) or changes them before the 270-cell run. They are not confirmed yet.
- `pilot.py run` refuses a draft.
- At the first production run, the criteria are copied into `results/CRITERIA_LOCK.json` with their SHA-256. Later runs refuse a changed file, and `summary` decides with the locked copy.

## What it answers

1. **Which part of the curriculum helps?**
   - Transformer+MAPPO is trained under four conditions: `neither` (v.1 training), `cost` (only response costs ramp up), `exposure` (only the dead-end exposure risk ramps up) and `both`.
   - Paired by fold and seed, this gives 30 pairs per contrast. E1, P1 and cost are reported side by side.
   - The continuation rule (draft): `both − neither` P1 at least +0.10 (10 percentage points), E1 not lower, P1 better in at least 4 of 6 folds.
2. **How do the arms compare under the same curriculum?**
   - Five arms are trained under `both`: Transformer+IPPO, GRU+MAPPO, LSTM+MAPPO, NoHistory+MAPPO and NoHistory+IPPO.
   - These arms have no `neither` cells. So this pilot **cannot** say the curriculum improved them. It only compares them under the same curriculum.
   - MAPPO vs IPPO is descriptive only.
3. **Does a partner intervention lower E1 and P1?** Each trained policy is evaluated four ways on the same 200 draws. Usage is counted on **executed** actions, after the K budget.
   - **normal.**
   - **partner removed:** every high response of a non-zone agent becomes ordinary.
   - **zone-stratified intervention (primary):** for each zone context (where the attacker is), the partner is high at random ticks with the normal run's rate, copying one recorded partner set. Only the coupling to the zone agent's own actions is meant to be broken.
   - **episode-wide intervention (descriptive):** the same with one rate and one set list for the whole episode. It also moves *where* the partner acts, and replaces partners that are the zone agent of the chosen tick.

   **These are not pure timing tests.** Every intervention also changes the trajectory that follows (the attack moves differently, episodes get shorter or longer), and the random draws only match usage in expectation. So a gap is read as "this partner intervention lowered E1/P1", and it is attributed to decoupling only when the realised usage matches.

   **The usage check is fixed in advance** (`CRITERIA.json`, all two-sided, surplus and shortfall). A control cell counts as matched only if all of these hold against the normal run:
   - partner-high rate within 0.02, and achieved rate within 0.02 of its expected rate;
   - partner agent-ticks per step and partner cost per step within 10%;
   - agent mix and class mix within total variation 0.10, joint partner sets within 0.15;
   - per-zone-context partner rates within 0.03;
   - fallback or replacement ticks at most 5% of decision steps.

   A check that cannot be computed counts as not matched. A cell whose normal run has no partner tick is "not applicable". Episode lengths and per-episode totals are reported, not matched (they are outcomes).

   Only S3 attacks use two zones, so this test is read on the S3 folds: 10 cells (2 folds × 5 seeds) per arm. That is an exploratory signal, not 10 independent attacks.

**First check of the interventions** (one cell: NoHistory+MAPPO, `both`, 3_ssh_apt, seed 0, CPU, 200 draws). It is one cell only, not evidence. The usage tolerances above were written before production and were not tuned to this cell; it fails them.

| Evaluation | E1 | Lure chains | Partner-high rate | Steps per episode | Usage check |
|---|---|---|---|---|---|
| normal | 10.77 | 1.02 | 0.221 | 20.9 | – |
| zone-stratified | 8.08 | 0.73 | 0.254 | 20.4 | **not matched**: rate +0.033, agent-ticks and cost per step +14.8% |
| episode-wide | 4.14 | 0.21 | 0.223 | – | **not matched**: agent mix and set mix TV 0.50, context rates 0.33, replacement or fallback 11% |
| partner removed | 3.02 | 0.00 | 0 | 19.2 | – |

- P1 was 0 in all four.
- **Withdrawn claim.** Version 3 of this README read the 2.7 E1 gap (normal − zone-stratified) as a timing effect. It is not: the control's usage does not match, and the intervention also changes the trajectory. The gap is a partner-intervention result of one cell, nothing more.
- Version 2's 6.7 E1 gap (episode-wide) mixed the zone context and a changed agent mix as well.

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
- **Files per cell (9):** five episode-row files (four partner evaluations and a greedy check on the training attacks) and four partner-usage files (one record per episode).
  - They are written with a fixed gzip header, so the same rows give the same bytes.
  - Their SHA-256 values are in `result.json`.
- **Identity:** each cell's identity combines:
  - the v.1 run identity (arm, seed, budget, hp, environment, rules, data, validation draws, encoder hash, v.1 code and the borrowed D1.0 sources);
  - the curriculum condition, the pilot code and the final-evaluation design.
- **Resume:** an interrupted cell resumes only if its saved marker has the same identity and stack; otherwise the resume state is deleted and the cell restarts.
- **When a cell counts as complete:**
  - `result.json` is readable and describes this cell;
  - its saved identity equals the one recomputed now;
  - it lists exactly the 9 expected files, and each one matches its hash;
  - its device and software stack equals the one in `results/RUN_STACK.json`;
  - every file decodes, has one row per episode with the right labels, finite values in range, and every stored summary (E1, P1, cost, partner usage, greedy check) equals the value recomputed from the rows. A changed aggregate alone makes the cell invalid.

  An invalid cell is re-run by `run`.

## Commands and their checks

| Command | What it checks | Exit code 1 when |
|---|---|---|
| `preflight --device cuda` | CUDA forward and backward; loads every encoder the plan needs (90) and checks its hashes | any encoder is missing or changed |
| `smoke --device cuda` | Transformer+MAPPO, 4 updates. It runs once straight through, and once interrupted after update 2 and resumed. Both must give the same decoded rows, usage records and actor tensors. | resume is not identical, or the cell is not complete |
| `plan` / `verify [--require-actor]` | planned / complete / missing / invalid cells, with the reason for each invalid one; `--require-actor` also checks each `actor.pt` hash | `verify`: the stack or criteria lock is missing, or not every planned cell is complete |
| `run --workers 12 --device cuda` | refuses draft or changed criteria and another stack; runs missing or invalid cells; cells with verified data and actor weights are skipped; an unfinished cell resumes; a lost worker counts as a failure | any cell failed |
| `summary` | `results/SUMMARY.md` and `summary.json`, decided with the locked criteria | – |

`summary` reports:
- the condition and arm means (E1, P1, cost);
- every paired contrast with pairs (out of 30), mean difference, pairs better, folds better, and the per-fold differences;
- the S3 partner interventions: E1, P1, cost and lure chains for all four evaluations; usage per evaluation; cells matched, not matched (with reasons) and not applicable; cells passing at matched usage; cells with a gap but unmatched usage;
- the MAPPO vs IPPO line for E1 and P1 (descriptive only: mean, folds higher and lower, and whether at least 5 of 6 folds share a sign);
- the decisions, labelled with the criteria version and whether they are locked. A decision is printed only when all cells it needs are complete; otherwise it reads "not decided".

`python test_pilot.py` runs 17 tests on CPU:
- `summary` with known answers: synthetic results for all 270 cells give the expected curriculum PASS and FAIL, the MAPPO vs IPPO labels, and the three partner-intervention wordings with the right cell counts;
- the curriculum schedule and each condition's parts; `neither` gives exactly the v.1 training; `both` changes training and the trainer is restored;
- a resumed run equals an uninterrupted one; a resume state from another stack is discarded;
- the partner meter on executed actions (one and two partners) and both interventions;
- the usage check rejects 4× support, another agent or class, ±15% shortfall or surplus, other joint sets, fallback or replacement, undefined checks, a context mismatch and a missing tolerance;
- row files are byte-identical when written at different times;
- the criteria lock, `verify` on missing cells, the stack lock, unique repeat IDs;
- identity and completion reject another condition, another design, a tampered file, another stack and a missing file entry;
- tampering: a changed aggregate E1, partner usage or greedy check; changed episode contents; duplicated or missing repeats; another run; non-finite or out-of-range values; a missing field; train rows in a validation file; swapped usage records; a truncated file; another cell's result; an unreadable `result.json`; a missing actor when required.

On this PC (no encoder checkpoints, CPU only):
- `preflight` correctly reports 90 of 90 encoders failing;
- `smoke --arm NoHistory_MAPPO` passes, with identical rows, tensors and file bytes after resume;
- `run` refuses the draft criteria.

The Transformer smoke and the CUDA checks must run on PC 1.

## How to run (PC 1)

```
Set-Location "C:\Users\user5\TEMARL\EEMARL v2 pilot (exploratory)\pilot5"
# Use the lab Python environment that has CUDA-enabled PyTorch.
python test_pilot.py
if ($LASTEXITCODE) { throw "Pilot tests failed" }
python pilot.py preflight --device cuda
if ($LASTEXITCODE) { throw "CUDA or encoder check failed" }
python pilot.py smoke --device cuda
if ($LASTEXITCODE) { throw "Transformer resume check failed" }
python pilot.py plan
```

After these checks pass and the study owner confirms the criteria, run the following stages one at a time. Check each exit code before continuing.

```powershell
python pilot.py run --workers 12 --device cuda --only-block A
python pilot.py run --workers 12 --device cuda --only-block B
python pilot.py verify --require-actor
python pilot.py summary
```

- Stop if `preflight` or `smoke` exits with an error.
- The smoke prints its run time. Check the worker count on the first few real cells before the full block. The estimate of about 1 to 2 hours for 270 cells with 12 workers is not measured yet; a v.1 2M-step cell took about 5 minutes on PC 1.
- Commit `results/` afterwards. The `actor.pt` files and resume states are not committed (`.gitignore`), so run `verify --require-actor` on PC 1 before they are cleaned.
