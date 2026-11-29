# QMIX in TEMARL's environment (draft for protocol D1.2)

**Status: DRAFT, 2026-11-29. Not frozen. No test set built or scored.**

Source: Rashid et al., "QMIX: Monotonic Value Function Factorisation for Deep Multi-Agent
Reinforcement Learning", ICML 2018. Settings and modules from the authors' PyMARL repository
(github.com/oxwhirl/pymarl, branch master, read 2026-11-29; the raw files show no commit, so the
commit must be pinned before the freeze): `src/config/default.yaml`, `src/config/algs/qmix.yaml`,
`src/modules/agents/rnn_agent.py`, `src/modules/mixers/qmix.py`.

QMIX is not a deception paper. It is a standard cooperative MARL baseline: it answers "would a
different MARL algorithm, without TEMARL's history encoder, do as well?"

## What is kept (PyMARL, unchanged)

- Agent: shared RNNAgent (Linear -> GRUCell 64 -> Linear), parameter sharing across agents.
- Mixer: QMixer, mixing embed 32, 2 hypernetwork layers of 64, state-dependent V(s).
- Learner: double Q, RMSprop (lr 5e-4, alpha 0.99, eps 1e-5), gradient clip 10, gamma 0.99,
  batch 32 episodes, buffer 5000 episodes, target networks every 200 episodes.
- Exploration: epsilon-greedy, 1.0 to 0.05 over 50,000 steps; greedy evaluation.

## Decisions (recommended choice; each needs the user's approval before the freeze)

| # | Gap | Recommended choice | Why |
|---|---|---|---|
| QA1 | Settings | PyMARL `default.yaml` + `algs/qmix.yaml` as listed above, unchanged | published defaults; nothing tuned |
| QA2 | Agent input | Our agents' local observation (`env.local_obs()`, the same as TEMARL's actors, without h) + last action one-hot + agent id one-hot (PyMARL `obs_last_action`, `obs_agent_id`). Our local observation already has an agent one-hot; PyMARL's is added anyway, as its code does | the same information as TEMARL's actors except the history embedding; QMIX's own GRU is its memory |
| QA3 | Mixer state | `env.global_state()`, the state TEMARL's centralised critic sees | the same centralised information as TEMARL's training |
| QA4 | Reward, budget, selection | Our environment's reward (D1.0 primary); 2,000,000 environment steps; replay pool seed 900000 + seed; checkpoint chosen on validation E1 at 10 evenly spaced points | as TEMARL's cells and adapted Hawkeyes (HA6, HA7) |
| QA5 | Episode end | Every episode end is terminal (the replay ends or the goal is reached; nothing follows) | our environment has no time-limit truncation |
| QA6 | Storage | Episodes stored without padding, as float16 (padding at sampling) | CasinoLimit runs reach 482 steps; 5000 padded episodes would not fit in memory. Values are 0/1 one-hots and small fractions, so float16 changes nothing measurable |
| QA7 | Outcomes, folds, seeds | As adapted Hawkeyes (HA8, HA9): CAM-LDS P1 and E1; CasinoLimit E1 only; same folds, seeds 0-9, 20 repeats, validation seed 100000 + seed | same units and random draws as TEMARL |
