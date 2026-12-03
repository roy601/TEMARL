# Protocol: ASD-TGXAI adapted to TEMARL's environment (v1.2)

Status: v1.2, written before any v1.2 cell is run. v1.0 (never run) was superseded by v1.1; v1.1 was run
(2026-12-03/04) and its test results were seen. v1.2 changes one thing, swarm diversity maintenance, after an
optimiser check on training/validation runs showed v1.1's swarm collapsing (README.md "Versions"). v1.1's
results are kept and reported alongside v1.2.

## Question

Under the same replay simulation (CAM-LDS D1.0 and CasinoLimit CL-D1.0), data splits, observable past
information, legal decoy actions, training effort and evaluation episodes, how does the adapted ASD-TGXAI
decision method compare with TEMARL on **E1 engaged commands** and, on CAM-LDS, **P1 defence success**?

## Fixed method

- TGXAI-Net: causal Transformer plus GCN, fused to predict the next command's ATT&CK technique set.
- ASREF: a population-50 swarm persisting over each episode; at each attacker interaction, particles whose
  personal best duplicates another's are redrawn (v1.2), then one PSO move and one DE refinement; fitness = learned Q-value of the configuration minus resource cost; the global best is
  deployed; tabular Q-learning learns the values.
- Paper values: PSO `(w,c1,c2)=(0.72,1.4,1.7)`; Q-learning `(alpha,gamma,epsilon decay)=(0.30,0.92,0.97)`;
  DE `(F,CR)=(0.60,0.75)`.
- Action space: every TEMARL four-agent joint action with at most two non-null decoys (171 configurations).
- Predictor training: fold-train runs only; validation-BCE selection; 9,152-update cap and validation patience 16.
- Controller training: 2,000,000 environment steps; validation E1 at ten fixed checks; first maximum wins.

## Fixed experimental design

- Frozen D1.0 / CL-D1.0 environment; CAM-LDS 32 folds, CasinoLimit 5 folds.
- Seeds 0-9; 20 evaluation repeats per run; validation seed `100000 + seed`; test seed `200000 + seed`.
- Primary units: CAM-LDS the 29 variant-held-out test runs (S2/S3/S6 unseen-scenario folds descriptive);
  CasinoLimit all 114 test runs.
- Comparators: existing `allpos + MAPPO` (TEMARL) and `NoHistory + MAPPO` cells, not retrained.
- Statistical unit: attack run, after averaging repeats and training seeds.
- Statistics: paired bootstrap 95% CI, paired Wilcoxon, Holm across the world's outcomes.
- The test output is sealed and SHA-256 hashed before summary generation; `compare` checks every test
  episode is TEMARL's (run, scenario, horizon, P1 flag, same order).

## Leakage and information controls

- TGXAI graph edges and predictor training use only the fold's training runs; its checkpoint uses the
  validation runs.
- At decision step `t`, the method sees only commands with index `< t`, the defended zone of the last
  command (Internet/Firewall indistinguishable), load, defended-zone compromise and time.
- The method never reads the environment's payoff table, exposure flag or goal progress, and never calls
  `peek_next_command()` or `peek_next_zone()` (tests check this).
- Test data never select the predictor checkpoint, Q table, parameters or action mapping.

## Interpretation boundary

The result applies only to **ASD-TGXAI adapted to the shared TEMARL simulation**. It does not reproduce the
paper's detection tables and cannot show superiority over the author's unreleased original implementation.
Because this baseline was added after TEMARL test results existed, it is explicitly post-hoc.
