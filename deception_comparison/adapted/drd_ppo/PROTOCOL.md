# Protocol: DRD-PPO adapted to TEMARL's environment (v1.0)

Status: v1.0, written before any cell is run. A validation-only development pilot (README "Development
note") set the unpublished PPO details to TEMARL's values, as the adapted-baseline rule requires.

## Question

Under the same replay simulation (CAM-LDS D1.0 and CasinoLimit CL-D1.0), data splits, observable past
information, legal decoy actions, training effort and evaluation episodes, how does the adapted DRD-PPO
decision method (one centralised PPO agent, no history encoder) compare with TEMARL on **E1 engaged
commands** and, on CAM-LDS, **P1 defence success**?

## Fixed method

- One PPO agent; actor one hidden layer of 32 with a softmax over the 171 legal joint deployments (K = 2).
- Paper values: lr 0.005, gamma 0.9, clip 0.2, no entropy term (Eq. 17); reward per command +1 engaged / -1 not engaged, minus
  deployment cost (0.5 high-interaction, 0.1 low-interaction decoy); R1 = 1 from the paper's figures.
- TEMARL values for everything unpublished: GAE 0.95, 10 epochs, one minibatch, 64 x 64 rollout, gradient
  clip 10, Adam eps 1e-5, ReLU, TEMARL's critic.
- Training: 1,998,848 environment steps (TEMARL's count); greedy validation E1 at ten evenly spaced
  updates; first maximum wins.

## Fixed experimental design

- Frozen D1.0 / CL-D1.0 environment; CAM-LDS 32 folds, CasinoLimit 5 folds.
- Seeds 0-9; 20 evaluation repeats per run; validation seed `100000 + seed`; test seed `200000 + seed`.
- Primary units: CAM-LDS the 29 variant-held-out test runs (unseen-scenario folds descriptive);
  CasinoLimit all 114 test runs.
- Comparators: existing `allpos + MAPPO` (TEMARL) and `NoHistory + MAPPO` cells, not retrained.
- Statistical unit: attack run, after averaging repeats and training seeds.
- Statistics: paired bootstrap 95% CI, paired Wilcoxon, Holm across the world's outcomes.
- The test output is sealed and SHA-256 hashed before summary generation; `compare` checks every test
  episode is TEMARL's (run, scenario, horizon, P1 flag, same order) and every cell is a full-budget v1.0 cell.

## Leakage and information controls

- The state is TEMARL's local observations (past only) plus the agent's own decoy counts. The method never
  reads the payoff table, the exposure flag, goal progress, the global state or the history window, and never
  calls `peek_next_command()` or `peek_next_zone()` (tests check this).
- Training uses the fold's training runs; the checkpoint uses its validation runs; test data never select
  anything.

## Interpretation boundary

The result applies only to **DRD-PPO adapted to the shared TEMARL simulation**. It does not reproduce the
paper's Table 3 or 4. Because this baseline was added after TEMARL test results existed, it is explicitly
post-hoc.
