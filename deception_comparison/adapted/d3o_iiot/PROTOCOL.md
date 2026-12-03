# Protocol: D3O-IIoT adapted to TEMARL's environment (v1.1)

Status: implementation protocol, written before running the full cells. v1.0 (CAM-LDS only, never run) is
superseded by v1.1 (review of 2026-12-03; see README.md "Versions").

## Claim

This study tests whether TEMARL (history encoder + MAPPO) has higher **E1 engaged commands** and, on
CAM-LDS, **P1 defence success** than a published single-agent Dueling-DQN deception method adapted to the
identical simulation. It does **not** reproduce D3O-IIoT's published CIC-IIoT2025 numbers.

## Fixed design

- Environment: CAM-LDS D1.0 and CasinoLimit CL-D1.0, unchanged (one world per process).
- Folds: CAM-LDS 32 folds (the 29 variant-held-out folds are primary; S2/S3/S6 are descriptive);
  CasinoLimit 5 folds, all primary (114 runs).
- Information: D3O's 22 inputs use only what TEMARL's four agents observe together, plus D3O's own TTL
  counters (README.md, "State").
- Training: seeds 0-9, 2,000,000 environment steps per fold and seed.
- Evaluation: the same test split, seed `200000 + seed`, and 20 repeats per test run; `compare` verifies
  every test episode is TEMARL's.
- Model selection: highest validation E1 over ten equally spaced checks; first maximum wins.
- Main comparator: existing `allpos + MAPPO` cells. `NoHistory + MAPPO` is shown as a reference.
- Statistical unit: attack run, after averaging repeats and training seeds.
- Statistics: paired bootstrap 95% CI, paired Wilcoxon, Holm across the world's outcomes (E1, P1 on
  CAM-LDS; E1 on CasinoLimit).
- Full run: 320 CAM-LDS cells + 50 CasinoLimit cells. Runs are resumable.

## Interpretation

The result is valid only for **D3O-IIoT adapted to TEMARL's simulation**. It cannot establish superiority
over D3O-IIoT in its original IIoT traffic environment. The baseline was added after TEMARL's test had
already been opened, so the comparison is post-hoc external-baseline evidence.
