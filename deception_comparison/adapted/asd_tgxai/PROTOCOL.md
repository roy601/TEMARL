# Protocol: ASD-TGXAI adapted to TEMARL CAM-LDS

Status: implementation protocol written before any full ASD-TGXAI cell is run.

## Question

Under the same CAM-LDS replay simulation, data splits, observable past information, legal decoy actions,
training effort and evaluation episodes, how does the adapted ASD-TGXAI decision method compare with TEMARL
on **E1 engaged commands** and **P1 defence success**?

## Fixed method

- TGXAI-Net: causal Transformer plus GCN, fused to predict the next ATT&CK technique set.
- ASREF: population-50 PSO, tabular Q-learning and Differential Evolution.
- Paper values: PSO `(w,c1,c2)=(0.72,1.4,1.7)`; Q-learning `(alpha,gamma,epsilon decay)=(0.30,0.92,0.97)`;
  DE `(F,CR)=(0.60,0.75)`.
- Action space: every TEMARL four-agent joint action with at most two non-null decoys (171 configurations).
- Predictor training: fold-train data only; validation-BCE selection; 9,152-update cap and validation patience 16.
- Controller training: 2,000,000 environment steps; validation E1 at ten fixed checks; first maximum wins.

## Fixed experimental design

- Frozen CAM-LDS D1.0 environment and its 32 folds.
- Seeds 0-9; 20 evaluation repeats per run; validation seed `100000 + seed`; test seed `200000 + seed`.
- Primary units: the same 29 variant-held-out test runs. S2/S3/S6 unseen-scenario folds are descriptive.
- Comparators: frozen `allpos + MAPPO` (TEMARL) and `NoHistory + MAPPO`.
- Statistical unit: attack run, after averaging repeats and training seeds.
- Statistics: paired bootstrap 95% CI, paired Wilcoxon, and Holm correction across E1/P1.
- The ASD-TGXAI test output is sealed and SHA-256 hashed before summary generation.

## Leakage controls

- TGXAI graph edges are constructed only from the fold's training runs.
- At decision step `t`, TGXAI sees only commands with index `< t`.
- The policy never calls `peek_next_command()` or `peek_next_zone()`.
- Test data never select the predictor checkpoint, Q table, parameters or action mapping.

## Interpretation boundary

The result applies only to **ASD-TGXAI adapted to the shared TEMARL simulation**. It does not reproduce the
paper's Dionaea detection tables and cannot show superiority over the authors' undeclared original implementation.
Because this baseline was added after TEMARL test results existed, it is explicitly post-hoc.

