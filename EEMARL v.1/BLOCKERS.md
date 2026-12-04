# EEMARL v.1 blockers: what remains, exactly

Status on 2026-12-05. Everything below is **not done**. Nothing here was replaced by a mock, stub or synthetic
result.

| ID | What is missing | Why it is blocked | What unblocks it | Command |
|---|---|---|---|---|
| B1 | **Freeze** (FREEZE.json) | Freezing commits the protocol; it records an approval date and must be the user's decision. After it, any code change needs EEMARL v.1.1 (so B4 should be decided first if the ports are to share this version) | The user approves PROTOCOL.md, METRIC_SPEC.md, ENVIRONMENT_SPEC.md | `python "EEMARL v.1/scripts/run_eemarl.py" freeze --approved-on YYYY-MM-DD` |
| B2 | **Encoder records** for 3 encoders x 32 folds x 10 seeds (960) | The 960 protocol 1.2 `encoder.pt` checkpoints are on the GPU PC (PC 2); 0 are on this PC (gitignored) | Run the encoder stage on PC 2 (adopts each checkpoint after its validation-BCE reproduction check). Training them here with `--train-missing` would give new checkpoints that Table 1's Stage 1 test numbers do not describe, so it is not recommended | `... encoders --workers 8` (PC 2) |
| B3 | **Full-budget RL cells**: 9 arms x 32 folds x 10 seeds = 2,880 (2,560 main), then counterfactuals and references | Needs B1 and B2. Measured cost on this PC: 1.2-1.5 s per PPO update on one core, so about 12 min per cell, about 580 CPU-hours in total (about 2.5 days with 10 workers), plus counterfactual and reference evaluations | Run on PC 2 after B1, B2 | `... rl --workers N`, then `counterfactual`, `references`, `report` |
| B4 | **Adapted paper baselines in the EEMARL environment** (Hawkeyes, DRD-PPO, ASD-TGXAI, Lin 2026, D3O-IIoT; Wang 2020 has no adapter) | Their adapters target the D1.0 world; the EEMARL rules (typed lures, dead-end exposure, chain bonus, costs) change the environment, so D1.0 numbers cannot be reused. Porting is code work plus 2,000,000-step runs per cell | Port each adapter as described in ADAPTATION_REGISTERS/README.md, under a frozen addendum, before the test is opened | not written |
| B5 | **Prediction comparisons on the CAM-LDS folds** (Kuwano, DeepOP 2025, Yu et al. 2022) | DeepOP and Yu reproductions are "blocked, not reproducible as published"; Kuwano has no code yet. Rerunning them on CAM-LDS needs a target/output adaptation for each | Implement each model on the protocol 1.2 windows (same folds, seeds 0-9, threshold rule), validation-only selection | not written |
| B6 | **CasinoLimit (Table 3)** | EEMARL v.1 is CAM-LDS only (the user asked for CAM-LDS). CasinoLimit needs its own environment module, encoders and folds, has no P1, and its CL-D1.0 test is sealed until the CL addendum and D1.2 are frozen | A CasinoLimit EEMARL version after those freezes | not written |
| B7 | **Test opening** | Needs every expected cell, counterfactual and reference evaluation (B3); `open-test` refuses otherwise | B3 complete | `... open-test` (once) |

Not a blocker, recorded for completeness: the D1.0-world Hawkeyes run (pending on PC 2) belongs to the D1.0
comparison, not to EEMARL.
