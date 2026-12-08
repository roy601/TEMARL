# Adaptation register: adapted Lin et al. 2026 (version 2.0, EEMARL 2.0-response)

**Paper:** Y.-D. Lin et al., "Reinforcement Learning-Driven Honeypots: Tactic-Based Defense for Industrial Control
Systems", IEEE Transactions on Machine Learning in Communications and Networking, vol. 4, 2026,
DOI 10.1109/TMLCN.2026.3684465.

**Status:** an **adapted baseline**, not a reproduction of the paper's numbers (ADDENDUM_1.1_COMPARATORS.md).
Why first: Lin's honeypot is fixed and adapts its *response* to each attacker command, which is EEMARL's task.
Code: `adapted_lin/lin.py`. The D1.0 placement versions (1.0, 1.1, `deception_comparison/adapted/lin2026/`) are the
code's starting point only; their results are not reused.

| Component | Kept from the paper | Borrowed from EEMARL | Changed / assumed (why) |
|---|---|---|---|
| Learner | Tabular Q-learning, Q = 0 at start, y = r + γ·max Q[t′] with no bootstrap at a terminal state (Alg. 1 l. 26-27) | | |
| Exploration | ε-greedy; ε reset to ε0 each episode; ε ← max(ε·ρ, ε_min) after every step (l. 3, 8-9, 28) | | |
| Settings | α 1e-4, γ 0.90, ε0 0.8, ε_min 0.01, ρ 0.95 (Sec. VI defaults) | | Not tuned |
| State | The attacker's current tactic from a mapper (l. 6); the small-state setting | The command's ATT&CK technique labels (CAM-LDS vocabulary, one tactic per technique) | Enterprise ATT&CK, 14 tactics in kill-chain order, instead of ATT&CK for ICS (our data are enterprise). The big-state setting needs ICS protocol and function codes, which CAM-LDS lacks: not used. A command with several tactics takes its deepest. A START state for the decision before command 0, when nothing has been observed (user decision 2026-12-06: first response before command 0, no forced no-op) |
| Actions | One adaptive response per step from one honeypot | EEMARL's six abstract response classes; hard K = 2 and EEMARL's arbitration (never binding here: Lin requests at most one high response) | Lin's concrete moves (delay, modify, block) have no simulated counterpart; the six classes stand in for them. Lin's single honeypot = the permanent honeypot of the zone where the attacker was last seen; every other zone plays `ordinary`. Before command 0 that zone is the declared entry zone (reset metadata); on CAM-LDS it has no honeypot, so the first response cannot act, but the decision is still taken and learned from |
| Reward | −5 at disconnection; \|T\|+1 at the final tactic; index(t′)+1 for a deeper tactic; 1 to sustain (l. 13, 18-24); tactics numbered from 1 | | Disconnection = the deception is exposed (EEMARL's exposure, including dead-end lure exposure). A command no response engaged earns 0 (it never reached the honeypot). \|T\| = 14, final tactic = impact. Response costs are not in Lin's reward (paper kept intact); they still count in EEMARL's outcome measures |
| Episode end | At disconnection (l. 14); no bootstrap at the final tactic | End of the recorded run or the attacker's objective | Reaching impact does not end training: the recorded attacker continues, and Lin must act in every state it meets at test time |
| Information | | Exactly what EEMARL actors can see: last observed command and zone. `future_sealed = True` in training and evaluation | |
| Data, folds, seeds | | CAM-LDS, 32 frozen folds, seeds 0-9; training runs sampled by EEMARL's replay pool (seed 900,000 + s) | |
| Budget | | 1,998,848 environment steps (EEMARL's achieved budget) | A disconnected session ends early (paper), so Lin sees more, shorter episodes than EEMARL in the same step budget |
| Selection | | EEMARL's rule at EEMARL's ten check points: highest validation E1, then P1, then earliest | The paper has no selection rule |
| Deployment | Greedy action (ε = 0) | | Ties go to the first action (`ordinary`) |
| Evaluation | | EEMARL's validation/test episodes (seeds 100,000 + s / 200,000 + s), 20 repeats, EEMARL's trace format; test sealed | |

**Timing (development PC, CPU):** about 54 s per full-budget cell; 320 cells.
