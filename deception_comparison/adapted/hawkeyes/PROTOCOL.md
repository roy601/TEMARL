# Protocol: Hawkeyes adapted to TEMARL's environment (v1.0)

Status: v1.0, written before any cell is run. A validation-only pilot (README "Development note") measured
speed and checked that both arms learn; no setting was changed after it.

## Question

Under the same replay simulation (CAM-LDS D1.0 and CasinoLimit CL-D1.0), data splits, observable information,
capacity, training effort and evaluation episodes, how does adapted Hawkeyes (two A2C honeypot agents, no
history encoder) compare with TEMARL on **P1 defence success** and **E1 engaged commands** (CAM-LDS) and on
E1 (CasinoLimit)?

## Arms

- **Ungated (primary):** Hawkeyes' MARL variant without the gate (the paper's Scenario 2). Same information as
  TEMARL's agents. Tested on both worlds.
- **Gated (side):** Hawkeyes' HMARL with the gate of Eq. 5. Told the scenario's target zone, which TEMARL is
  not told. CAM-LDS only. **Descriptive only; never reported as the main result.**

## Fixed method

- Paper values: two A2C agents, trunk 2048-1024-512-64, Adam 1e-3, gamma 0.99, value weight 0.5, no entropy
  term, no gradient clipping, update after every episode with Monte-Carlo returns, greedy evaluation.
- Reward per command: +1 trapped (engaged), -1 when the attacker reaches its objective.
- State: compromise flags of the four defended zones. Action: zone x decoy type (20); the two honeypots use
  different zones.
- Training: 2,000,000 environment steps, replay pool seed 900000 + seed; ten evenly spaced validation checks;
  checkpoint by validation P1 then E1 (CAM-LDS) or E1 (CasinoLimit); first maximum wins.

## Fixed experimental design

- Frozen D1.0 / CL-D1.0 environment; CAM-LDS 32 folds, CasinoLimit 5 folds; seeds 0-9; 20 evaluation repeats;
  validation seed 100000 + seed; test seed 200000 + seed.
- Primary units: CAM-LDS the 29 variant-held-out test runs (unseen-scenario folds descriptive); CasinoLimit all
  114 test runs.
- Comparators: TEMARL (allpos + MAPPO) and NoHistory + MAPPO cells, not retrained.
- Statistical unit: attack run, after averaging repeats and seeds. Paired bootstrap 95% CI, paired Wilcoxon,
  Holm across the world's outcomes (ungated arm only).
- Test output sealed and SHA-256 hashed; `compare` checks every test episode is TEMARL's and every cell is a
  full-budget v1.0 cell of the right arm.

## Leakage and information controls

- The policy reads only the defended zones' compromise flags (plus, in the gated arm, the target zone and the
  training runs' zone links). Never the payoff table, exposure flag, goal progress, global state, history
  window, the episode spec, or `peek_next_*` (tests check this; a test also checks the ungated arm never reads
  the target).
- The reward uses the environment's engagement and objective events, as every method's reward does.
- Training uses the fold's training runs; checkpoints use its validation runs; test data select nothing.

## Interpretation boundary

The result applies only to **Hawkeyes adapted to the shared TEMARL simulation**. Our replication of the paper
matched 1 of 6 Table 3 targets, so this is "adapted Hawkeyes", never "Hawkeyes". The baseline was added after
TEMARL's test results existed, so the comparison is post-hoc.
