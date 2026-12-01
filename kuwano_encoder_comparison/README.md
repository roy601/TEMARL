# Kuwano versus the final TEMARL encoders

This folder compares Kuwano et al.'s deterministic collaborative-filtering predictor with the
already completed Transformer, GRU and LSTM prediction runs on **CAM-LDS** and **CasinoLimit**.

It does **not** retrain the neural encoders and it does not create new data or new splits. It reads
the exact test results already committed by the two encoder studies:

| dataset | frozen encoder result | commit |
|---|---|---|
| CAM-LDS | `camlds_encoder/out_test/STAGE1_RESULTS.json` | `1457dd59` |
| CasinoLimit | `casinolimit_encoder/out_test/CL_RESULTS.json` | `ccbbe406` |

## What “training Kuwano” means

Kuwano is not a neural network and has no epochs, optimiser or random seeds. Two forms are shown:

1. **Kuwano-ATT&CK** (`K-A-val`): the published method's ATT&CK v11 group-by-technique matrix is
   the reference database. Only its decision threshold is selected on each fold's validation set.
2. **Kuwano-Dataset** (`K-B-val`): each training attack/run is treated as a reference “attacker
   group”; its complete technique set becomes one row of the collaborative-filtering matrix. The
   threshold is selected on validation. This is the dataset-fitted adaptation requested here.

`K-A-pub` (the published 0.17 threshold) is retained as a sensitivity row.

All three use `k=60`, Sørensen-Dice similarity, distance-weighted voting, the existing declared
similarity-one limit rule, a 16-command history, and the original validation/test splits.

## Run

```powershell
python -m unittest discover -s kuwano_encoder_comparison/tests
python kuwano_encoder_comparison/compare.py
```

Outputs are written to:

- `results/RESULTS.md` — presentation-ready tables and interpretation;
- `results/results.json` — complete machine-readable results;
- `results/MANIFEST.json` — input fingerprints and run environment.

The CAM-LDS Kuwano predictions are **not recomputed**: the script opens the predictions sealed
under the earlier Idea-01 protocol. CasinoLimit had no pre-registered Kuwano arm, so its Kuwano
comparison is explicitly retrospective/exploratory.

