# ASD-TGXAI adaptation register

This register separates the paper, TEMARL and new assumptions. Nothing here is an exact reconstruction of
the authors' unreleased implementation.

| Component | Source | Fixed implementation in this folder | Reason |
|---|---|---|---|
| Overall flow | ASD-TGXAI Algorithm 1/2 | TGXAI prediction feeds ASREF action selection | Central contribution of the paper |
| Temporal model | Paper | Causal Transformer | Prevents future leakage in a sequential decision task |
| Transformer dimensions | TEMARL | Width 64, 2 layers, 4 heads, window 16 | Paper does not report dimensions |
| Structural model | Paper | Two graph-convolution layers | Paper specifies GNN aggregation but no depth |
| Graph nodes | TEMARL | Four defended zones | Shared action/environment unit |
| Graph edges | Adaptation | Observed consecutive defended-zone transitions in fold training data only | Avoids inventing a network graph or reading test movement |
| TGXAI target | Adaptation | Next command's 81-label ATT&CK set | Closest available CAM-LDS threat-progression target |
| Predictor optimizer | TEMARL | Adam, learning rate 5e-4, batch 64 | Missing in paper |
| Predictor budget | TEMARL protocol 1.2 | 9,152 update cap, validation patience 16 | Matched declared encoder methodology |
| Explainability | Paper + adaptation | Post-hoc gradient-times-input map | Paper names SHAP/LRP but gives no operational setup; explanation does not control actions |
| RL algorithm | Paper Table 10 | Tabular Q-learning | Table explicitly calls it Q-learning |
| RL parameters | Paper Table 10 | alpha 0.30, gamma 0.92, epsilon decay 0.97 | Published final values |
| Minimum epsilon | Adaptation | 0.05 | Missing in paper |
| PSO | Paper Table 10 | population 50, w 0.72, c1 1.4, c2 1.7 | Published final values |
| DE | Paper Table 10 | F 0.60, CR 0.75 | Published final values |
| Optimizer iterations | Adaptation | One PSO+DE generation per command | Paper omits T; bounded real-time choice fixed before results |
| Configuration vector | TEMARL | One decoy-type value for each of four zones | Converts paper's generic honeypot configuration to shared actions |
| Legal actions | TEMARL | 171 joint actions obeying K=2 | Same zone/type interface and capacity rule |
| RL state | Adaptation | Predicted phase/risk + collective current local signals | Paper says current configuration + attacker profile but gives no encoding |
| Reward | Paper + TEMARL | Frozen proposal reward minus 0.01 × capacity use | Preserves deception gain/risk/cost form; paper omits weights |
| Attacker response | TEMARL | Frozen recorded-command replay and payoff mechanics | Same environment is required for comparison |
| Environment-step budget | TEMARL | 2,000,000 | Paper gives no comparable budget |
| Splits/seeds/repeats | TEMARL | 32 folds, seeds 0-9, 20 repeats | Matched comparison |
| Metrics | TEMARL | E1 and P1 | Matched outcome definitions |

## Information boundary

At each decision the adapted method receives the same *collective* past evidence available to the TEMARL
team: past command labels, current locally sighted defended zone, deployed decoys, capacity load, local
compromise signals and normalized time. It receives no next command, next zone, test target, objective status or
future random number. Centralizing these collective observations follows ASD-TGXAI's centralized controller;
it is not presented as decentralized execution.

