# Table 9. Original-paper numbers (separate table, never ranked against EEMARL)

These numbers come from each paper's **own environment, data and metric**. None of them is comparable with an
EEMARL number (different attackers, environments, metrics and units), so **no row may be placed in, ranked
against or subtracted from an EEMARL table.** Values are copied from the repository's reproduction targets
(`reproductions/<paper>/TARGETS.csv`, extracted from the papers before any reproduction run); the status column is
the reproduction verdict recorded in that folder.

## Prediction papers

| Paper | Original data and task | Metric (paper) | Reported value | Reproduction status (repo) |
|---|---|---|---|---|
| DeepOP 2025 | MITRE ATT&CK sequences, next-step prediction (paper's own data) | F1, Table 3: DeepOP 0.894; Transformer 0.861; LSTM 0.865; GRU 0.835 | as left | blocked, not reproducible as published (`reproductions/deepop2025/`) |
| Yu et al. 2022 | attack-step sequences, seq2seq (paper's own data) | validation accuracy, Table 4: LSTM-seq2seq (input 5, output 1, 64 units) 0.89; Table 5: RNN-seq2seq 0.83 | as left | blocked, not reproducible as published (`reproductions/yu2022_seq2seq/`) |
| Kuwano | (paper's own data) | not extracted in the repository | n/a | chosen for reproduction 2026-11-02; code exists (`idea01_kuwano/run_kuwano.py`, sealed predictions), Stage 2 not opened, not integrated in EEMARL (BLOCKERS.md item 4) |

## Placement and deception papers

| Paper | Original environment | Metric (paper) | Reported value | Reproduction status (repo) |
|---|---|---|---|---|
| Hawkeyes (Do Hoang et al.) | simulated network, scripted attack policies, alarms with FNR 0.05 / FPR 0.02 | DSP %, Table 3: HiE 48.43, HiC 100, Ran 85.28, RanE 80.18, RanC 85.96, Mix 79.23 | as left | partially replicated (HiC only) (`reproductions/hawkeyes2025/REPORT.md`) |
| DRD-PPO (Li et al. 2025) | simulated honeynet, 500 / 1,500 attack-defence confrontations | DSP %, Table 3: DRD-PPO 97.09, Alg1 random 28.43, Alg2 intelligent full 98.31, Alg3 random full 55.19; Table 4 (1,500): DRD-PPO 98.61 | as left | not reproducible from the published text (`reproductions/li2025_drdppo/REPORT.md`) |
| Wang et al. 2020 | simulated network, alarms (4 FNR/FPR settings) | dsp %, Fig. 13: Q-learning after 30,000 steps 80.36 (mean of 4 settings) | as left | not calibrated-replicated (`reproductions/wang2020/REPORT.md`) |
| Lin et al. 2026 (TMLCN) | Conpot ICS honeypot, live sessions | tactic depth: RL reaches tactic 10-11 within 700 episodes; session duration > 70 s at the end of training (Static1 about 40 s) | as left | not reproducible as published (`reproductions/lin2026_tmlcn/`) |
| ASD-TGXAI (Alshehri 2026) | paper's own setting | not extracted in the repository | n/a | adapted only (`deception_comparison/adapted/asd_tgxai/`) |
| D3O-IIoT | IIoT testbed | AMR / DSR / FAR (paper) | not extracted in the repository | adapted only; zone choice fixed by the shared interface (partly placement-relevant) |

Citation or context only (not compared): CADO, Co-ADAM, HoneyGPT, HoneyFactory, Q-Cowrie, QRASSH, Anwar and
Kamhoua 2022, Wan et al. 2023, Huang and Zhu 2019, Ferguson-Walter 2021, Tularosa 2019, CAGE 4, RoFormer, TFT.
He et al. 2024 is not a primary adapted comparison (it assumes a learning attacker).
