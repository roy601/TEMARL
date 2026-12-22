# EEMARL v2: P1 study (exploratory, 2026-12-22)

**Question.** In the three-attack world of the multi-front pilot, can protection (P1: share of attacks whose
goal is never reached) be raised above MAPPO_CF without losing more than 5% of its engagement (E1)?

**Starting point** (multi-front held-out results, opened 2026-12-22, final, never rerun or changed here):
MAPPO_CF E1 10.954 / P1 0.369; IPPO E1 9.819 / P1 0.347. The counterfactual credit raised E1; P1 was not shown.

Rules: [PROTOCOL.json](PROTOCOL.json) (DRAFT) and, for the main run only, [CRITERIA.json](CRITERIA.json) (DRAFT).
The study owner freezes both before step 6. No file of `multifront/`, `concurrent/`, `concurrent_training/` or
EEMARL v.1 is edited; their bytes are part of every cell identity.

## What each step does

| step | what | data | decides |
|---|---|---|---|
| 1 diagnosis | why attacks reach their goal, for all 400 multi-front actors and the privileged rule | select runs, 120 fresh bundles per (fold, seed) | nothing automatically |
| 2 goal probe | logistic probe on the frozen history row h: "is the next command a goal command?" + gate | probe fitted on training runs, gate on select runs | keeps or drops the G variants |
| 3 stage-aware critic | the critic also sees, per attack, "the next command is a goal command that counts" (training only) | - | - |
| 4 Lagrangian | goal-loss penalty L adapted after every update towards a goal-rate target (0.65 / 0.60 / 0.55) | - | - |
| 5 pilot | MAPPO_CF and its variants G, P, GP, L65, L60, L55 on MF1, MF4 x seeds 100-102 | train + select runs; score on 240 fresh select bundles | the variant X for step 6, by the pre-written rule |
| 6 main | MAPPO_CF, MAPPO_CF+X, IPPO_CF+X, IPPO x 5 folds x seeds 10-19 | held-out (second look) | **designed only; needs the freeze and a separate instruction** |

Variant names: `_G` goal probe term in the actor (step 2), `_P` privileged critic (step 3), `_GP` both,
`_L65/_L60/_L55` Lagrangian penalty with that goal-rate target (step 4). The same options exist for IPPO_CF.

**No step here reads a fold's evaluation (held-out) runs.** `test_nothing_reads_held_out_runs` locks them and
runs training, scoring and the diagnosis; it also checks that no file of this folder names the evaluation split.

## Pre-written rules (fixed before any probe or pilot result)

- **Gate (step 2)**, per (fold, encoder seed), on the select runs: G1 pooled AUC of the probe at least 0.05 above
  a time-only logistic; G2 first-goal AUC >= 0.70 (each run's first goal command against every non-goal command
  within 2 command indices of it). Step 2 is kept if at least 4 of the 6 pilot encoders pass.
- **Checkpoint rule (every arm of this study, MAPPO_CF included):** of the 10 checks on the select bundles, keep
  those with E1 >= 95% of the cell's best; choose the highest P1; earliest wins ties. (Multi-front chose E1 first.)
- **Pilot decision (step 5):** a variant qualifies if mean dP1 vs MAPPO_CF >= +0.02, mean E1 >= 0.95 x MAPPO_CF's,
  and dP1 > 0 in at least 4 of the 6 (fold, seed) pairs. The qualifying variant with the largest mean dP1 is chosen;
  within 0.005 of it, the earlier in P, G, L65, L60, L55, GP. None qualifies: the main run is not recommended.

## Run (two independent parts; paste again after any stop, finished work is kept)

The parts share no file and can run at the same time on different computers.

**Pilot, steps 2 and 5** ([Run-Pilot.ps1](Run-Pilot.ps1)). It needs a CUDA GPU and nothing from the multi-front
run: it trains its own pilot encoders. All of it runs on ONE computer; `results/pilot/PILOT_HOST.json` refuses a
second one, and `RUN_STACK.json` refuses another software stack. On PC 2 (4 workers, because more CUDA
processes can hit its Windows memory commit limit; about 1 hour):

```powershell
cd C:\Users\CMR\TEMARL; git pull --no-rebase --no-edit; if ($LASTEXITCODE -eq 0) { powershell -NoProfile -ExecutionPolicy Bypass -File ".\EEMARL v2 pilot (exploratory)\p1_study\Run-Pilot.ps1" }
```

On PC 1 instead: `cd C:\Users\user5\TEMARL` and add `-Workers 12` after the script name (about 30 minutes).
It runs `selftest`, `smoke --device cuda`, `pilot-encoders`, `probes --part pilot` (step 2 and its gate), `pilot`
(step 5), `pilot-summary` and `verify`. Multi-front MAPPO_CF cells took a median of 274 s each on PC 1; the pilot
has 42 cells (30 if the gate drops step 2) and 6 encoders of about 30 s.

**Step 1 and the multi-front probes** ([Run-Step1.ps1](Run-Step1.ps1)), **PC 1 only**: it needs the 400
multi-front `actor.pt` files and the 50 multi-front encoders, which are not in git (`diagnose` stops at once
without them). CPU only, about 10 minutes. It decides nothing; the pilot does not use it.

```powershell
cd C:\Users\user5\TEMARL; git pull --no-rebase --no-edit; if ($LASTEXITCODE -eq 0) { powershell -NoProfile -ExecutionPolicy Bypass -File ".\EEMARL v2 pilot (exploratory)\p1_study\Run-Step1.ps1" }
```

Outputs (small JSON, kept in git; `actor.pt`, encoders and resume states stay on the computer that made them):

- pilot computer: `results/probes/` the 6 pilot probes and `GATE.json`; `results/pilot/cells/<arm>/<fold>/s<seed>/`
  result.json, diagnostics, score rows; `PILOT_DECISION.json/.md`, `RUN_STACK.json`, `PILOT_HOST.json`
- PC 1: `results/diagnosis/` one file per (fold, seed), `summary.json`, `SUMMARY.md` (step 1);
  `results/probes_production/` 50 probes and `SUMMARY.json`, information only

Another computer can check the pushed pilot results with `python p1.py verify --results-only`.

## Code

| file | role |
|---|---|
| `p1_common.py` | sys.path, constants, code identity (numerical files of this folder + the multi-front identity) |
| `goal_probe.py` | step 2: probe rows, class-balanced logistic fit, AUCs, gate, stored probes |
| `p1_model.py` | `GoalActor` (step 2), `PrivAdapter` and `goal_next` (step 3), `P1Vec` with a settable penalty (step 4) |
| `p1_train.py` | the multi-front trainer line by line with the three options and this study's checkpoint rule |
| `p1_cell.py` | one pilot cell, its status check, and the step 5 decision rule |
| `p1_diagnose.py` | step 1: loss decomposition per tick |
| `p1.py` | command line (orchestration only) |
| `test_p1.py` | 15 checks; `python p1.py selftest` |

With every option off, `p1_train.train` gives exactly the multi-front training (same rollouts, updates, critic,
curve and diagnostics; checked). An untrained GoalActor is exactly the multi-front actor, and every variant starts
from the same actor, critic and random draws (checked). The step 3 flag equals the simulator's own goal rule on
every command of 40 bundles (checked).

## Development checks on the CPU PC (2026-12-22, select runs only)

- `selftest` 15/15 PASS; `smoke --device cpu` PASS (every pilot variant trains, scores and verifies; interrupted
  cells resume identically).
- `p1_diagnose.py` reproduces the earlier development diagnosis exactly (MF1 and MF4, development seed 100:
  every count of IPPO, MAPPO_CF and the rule).
- Gate on the two development encoders (MF1, MF4 seed 100; not the pilot encoders): probe AUC 0.997 / 0.990
  (time only 0.737 / 0.741), first-goal AUC 0.993 / 0.959 (time only 0.59 / 0.58): both pass clearly. Even the
  barely trained smoke encoders pass (first-goal AUC about 0.8). So the gate mainly guards against a broken probe:
  the history does say "a goal command comes next". Whether the actor can use it is the pilot's question.

## Limits

- Select runs are few (6 per fold) and were already used for checkpoint selection in multi-front; the diagnosis and
  the pilot score use fresh uniforms on them, not new attacks.
- The pilot uses development seeds (100-102) and two folds; it chooses X, it shows nothing about held-out attacks.
- Step 6's held-out runs were already opened by multi-front: new seeds and uniforms, the SAME recorded attacks.
  It is a second look and must be reported as one.
