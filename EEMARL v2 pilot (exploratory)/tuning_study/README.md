# Tuning study: strict IPPO vs MAPPO_CF_silent with equal tuning

The rule is in [PROTOCOL.md](PROTOCOL.md) and [CRITERIA.json](CRITERIA.json) (protocol 1.0, frozen 2026-12-23 in
commit 46ed0611c). The 12 hyperparameter configurations are in [configs.json](configs.json), written by
[make_configs.py](make_configs.py). This folder only adds code. The world, folds, bundles, encoder recipe, actor
network, budget and checkpoint rule are multifront's, imported read-only. No file in `multifront/`, `concurrent/`,
`concurrent_training/`, `p1_study/` or `EEMARL v.1/` is edited.

## What runs here

Stages A and B (PROTOCOL.md section 6) use development data only: the training and select runs of MF1 and MF4.

- **Stage A:** 3 arms × 12 configs × {MF1, MF4} × seeds {300, 301} = 144 cells.
- **Stage B:** per arm, its 3 best configs plus C00 × {MF1, MF4} × seeds {302, 303, 304} = 72 cells.
- **Summary:** the tuned config of each arm, written to `results/tuning/TUNED.json` and `.md`.

The confirmation stage (section 7) reads the held-out runs. It is **not** in this folder yet and needs a separate
instruction.

## Run (PC 2)

```powershell
cd C:\Users\CMR\TEMARL
git pull --no-rebase --no-edit
& ".\EEMARL v2 pilot (exploratory)\tuning_study\Run-Tuning.ps1"
```

The script runs these steps in order: `selftest` (engineering checks 1–9), `smoke` (tiny cells, interrupt/resume,
and check 10: the timing of production-size updates), `encoders`, `stage-a`, `stage-b`, `summary` and `verify`. If
it stops, paste it again; finished encoders and cells are kept.

## Files

| File | Role |
|---|---|
| `ts_common.py` | setup; refuses to run if a frozen file differs from commit 46ed0611c |
| `ts_strict.py` | strict local input, own-window history h(i,k), own recent-error factor, own pooling mask |
| `ts_model.py` | the frozen critic with its hidden width as a parameter |
| `ts_rollout.py`, `ts_evaluate.py`, `ts_train.py` | multifront's rollout, evaluation and trainer with per-honeypot inputs |
| `ts_cell.py` | one cell: train, checkpoint, score on 240 fresh select bundles, self-check |
| `ts_tune.py` | stage plans, ranking rule, stage-B choice, tuned choice |
| `tune.py` | command line (orchestration only) |
| `test_tuning.py` | engineering checks 1–9 and the rules |
| `Run-Tuning.ps1` | the PC 2 run |

Encoders are stored in `EEMARL v.1/results_standalone/tuning_study/`, which git ignores. Cell results are stored
in `results/tuning/cells/<arm>/<config>/<fold>/s<seed>/`. The `actor.pt` files stay on the computer that made them.
