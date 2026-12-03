# Protocol: D3O-IIoT adapted to TEMARL CAM-LDS

Status: implementation protocol, written before running the 320 full cells.

## Claim

This study tests whether TEMARL (history encoder + MAPPO) has higher **E1 engaged commands** and **P1
defence success** than a published single-agent Dueling-DQN deception method adapted to the identical
CAM-LDS simulation. It does **not** reproduce D3O-IIoT's published CIC-IIoT2025 numbers.

## Fixed design

- Dataset/environment: CAM-LDS D1.0, unchanged.
- Folds: the same 32 folds; the 29 variant-held-out folds are primary and S2/S3/S6 are descriptive.
- Training: seeds 0-9, 2,000,000 environment interactions per fold and seed.
- Evaluation: the same test split, seed `200000 + seed`, and 20 simulation repeats per test run.
- Model selection: highest validation E1 over ten equally spaced checks; first maximum wins.
- Main comparator: existing frozen `allpos + MAPPO` cells. `NoHistory + MAPPO` is shown as a reference.
- Statistical unit: attack run, after averaging simulation repeats and training seeds.
- Statistics: paired bootstrap 95% CI, paired Wilcoxon and Holm correction across E1/P1.
- Full run: 32 folds x 10 seeds = 320 D3O cells. Runs are resumable.

## Interpretation

The result is valid only for **D3O-IIoT adapted to TEMARL's simulation**. It cannot establish superiority
over D3O-IIoT in its original IIoT traffic environment. The baseline was added after TEMARL's test had
already been opened, so the comparison is post-hoc external-baseline evidence.

