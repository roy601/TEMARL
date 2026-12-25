# How to reproduce the thesis numbers

Two levels:
- **A. Check** that the committed results are complete and the tables match them. Fast; several steps run on any computer.
- **B. Re-run** a study from scratch. Needs a CUDA GPU and takes hours to days.

All commands run from the repository root unless a `cd` is shown. Python 3.12, `pip install -r "EEMARL v.1/requirements.txt"`, and a CUDA PyTorch build for training (tested: torch 2.4.1+cu124 on an RTX 4080 SUPER, Windows 11). The frozen studies (v1, the adapted baselines, multifront, the tuning study, CasinoLimit transfer) refuse to run if their frozen files differ from the recorded hashes.

**Artifacts not in Git:** encoder and actor checkpoints (`.pt`), v1 evaluation traces (`.npz`) and sealed encoder logits (`.npy`). They are large and gitignored. Their SHA-256 hashes are recorded in each `result.json` and `encoder_record.json`.

They are kept only on the lab PC (PC 1, host DESKTOP-GPO5752). The main folders are:
- `EEMARL v.1/results_standalone/`: v1 encoders and actors, traces, sealed logits, multifront encoders;
- the `results/` folders of `multifront`, `tuning_study`, `casinolimit_transfer` and `casinolimit_costweight`, where each `actor.pt` sits beside its `result.json`.

Commands marked **[PC 1]** need them. To list them all with their total size before a backup, on PC 1:

```powershell
Get-ChildItem -Recurse -File -Include *.pt,*.npz,*.npy | Where-Object { $_.FullName -notmatch '\\thesis_env\\|\\\.venv' } | Measure-Object Length -Sum | ForEach-Object { "{0} files, {1:N1} GB" -f $_.Count, ($_.Sum / 1GB) }
```

## A. Check the committed results

| What | Command | Expected output (checked 2026-12-25) |
|---|---|---|
| Dataset, folds, leakage, learning curves, compute | `python THESIS_EVIDENCE/build_evidence.py` | `... leakage PASS`; out/DATASET.md shows 34 runs, 7 scenarios, 904 commands, 81 techniques, 33/34 P1-eligible; FOLD_MANIFEST.md: never a test run S4, S5, S7 |
| Train/test window overlap, count-based lookup baseline | `python THESIS_EVIDENCE/overlap.py` | out/WINDOW_OVERLAP.md: variant folds context seen 0.547, lookup micro-F1 0.823; scenario folds lookup 0.226 |
| Gate and cost figures | `python THESIS_EVIDENCE/figures.py` | `wrote gate_by_zone.png, perf_vs_cost.png, FIGURES.md` |
| Adapted baselines complete | `cd "EEMARL Comparison"` then `python run_comparison.py status --method lin` (also `drdppo`, `d3o21`, `asd`) | `320/320 complete` for each of the four |
| Adapted baseline file hashes | `python run_comparison.py verify --method d3o21` (any method) | `VERIFY PASS: adapted d3o_iiot_v2_1: 320/320 cells intact; 5120 files hashed` |
| Tuning-study confirmation complete | `cd "EEMARL v2 pilot (exploratory)/tuning_study/confirmation"` then `python confirm.py verify --results-only` | `training cells: 250 complete of 250`, `held-out evaluations: 250 of 250; references: 50 of 50`, `VERIFY PASS` |
| Multifront cells valid **[PC 1]** | `cd "EEMARL v2 pilot (exploratory)/multifront"` then `python multifront.py verify` | Needs the encoder checkpoints; without them every cell reports `encoder not on this computer` |
| Encoder extra metrics **[PC 1]** | `.\thesis_env\Scripts\python.exe THESIS_EVIDENCE\pc1_encoder_metrics.py` | `micro-F1 equals Table 1T for every encoder and family: PASS`; ENCODER_EXTRA.md includes the seen / unseen-context split |
| CasinoLimit mission v1.2.1 report | `cd "EEMARL v2 pilot (exploratory)/casinolimit_mission_v1_2_corrected"` then `python fixed_test.py --verify` | `FIXED REPORT VERIFY PASS: fold-local selection and regenerated table match` |

## B. Re-run a study

The opened-test commands are listed for completeness. **Each test set was opened once; running an opening again does not produce new held-out evidence.**

### EEMARL v1 (main 8-arm study, encoder Table 1T)

```
cd "EEMARL v.1"
python scripts/run_eemarl.py audit
python scripts/run_eemarl.py test
python scripts/run_eemarl.py repeat-check --device cuda
python scripts/run_eemarl.py gate --workers 20
python scripts/run_eemarl.py encoders --device cuda --workers 1     # 960 encoder trainings (3 encoders x 32 folds x 10 seeds)
python scripts/run_eemarl.py rl --device cuda --workers 1           # 9 arms x 32 folds x 10 seeds = 2,880 cells
# 2,880 cells sum to about 237 h of cell time; the original run used several concurrent workers (count not recorded)
python scripts/run_eemarl.py counterfactual
python scripts/run_eemarl.py references
python scripts/run_eemarl.py open-test                              # already done once (2026-12-17, a840bee5f)
```
Output: `results_standalone/OPENED/TEST_REPORT.md`, `RESULTS.json`. Compute: summed cell time about 17–30 h per arm. This is not GPU occupancy, because cells ran concurrently (THESIS_EVIDENCE/out/COMPUTE.md).

### Adapted baselines and Family 7, Kuwano / Yu

```
cd "EEMARL Comparison"
python run_comparison.py run --method lin --workers 16      # repeat for drdppo, d3o21, asd; 320 cells each
python run_comparison.py verify --method lin
python run_comparison.py family7-dry-run                    # validation traces only [PC 1]
python run_comparison.py open-test                          # already done once (f88ead4b3)
python run_comparison.py kuwano-open-test                   # already done once (a840bee5f)
```

### Multifront (three simultaneous attacks)

```
powershell -ExecutionPolicy Bypass -File ".\EEMARL v2 pilot (exploratory)\multifront\Run-PC1.ps1" -Stage small
powershell -ExecutionPolicy Bypass -File ".\EEMARL v2 pilot (exploratory)\multifront\Run-PC1.ps1" -Stage main
# -Stage open: already done once (00164984a)
```

### Tuning study (equal-budget HPO, then confirmation)

```
& ".\EEMARL v2 pilot (exploratory)\tuning_study\Run-Tuning.ps1"                 # stages A and B, development data only (ran on PC 1; TUNING_HOST.json)
cd "EEMARL v2 pilot (exploratory)\tuning_study\confirmation"
.\Run-Confirm.ps1                                                                # training + verify, no held-out run
# .\Run-Confirm.ps1 -Open : already done once (cab062f67)
```

### CasinoLimit

```
cd "EEMARL v2 pilot (exploratory)\casinolimit_transfer"
.\Run-CL.ps1 -Workers 12                     # -Open already done once
cd ..\..                                     # back to the repository root
& ".\EEMARL v2 pilot (exploratory)\casinolimit_mission_v1_2_corrected\Run-PC1.ps1" -Workers 4   # rule audit, both splits, full replay verify
```

## Where each thesis table comes from

See [SOURCE_MAP.md](SOURCE_MAP.md): every table and figure is mapped to its file, commit and evidence type.
