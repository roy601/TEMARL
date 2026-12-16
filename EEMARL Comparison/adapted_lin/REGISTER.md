# Adaptation register: adapted Lin et al. 2026 (version 2.0, EEMARL 2.0-response)

**Paper:** Y.-D. Lin et al., "Reinforcement Learning-Driven Honeypots: Tactic-Based Defense for Industrial Control
Systems", IEEE Transactions on Machine Learning in Communications and Networking, vol. 4, 2026,
DOI 10.1109/TMLCN.2026.3684465. Checked line by line against Algorithm 1 (p. 769) and the stated defaults on
2026-12-09.

**Status:** an **adapted baseline**, not a reproduction of the paper's numbers (ADDENDUM_1.1_COMPARATORS.md).
Why first: Lin's honeypot is fixed and adapts its *response* to each attacker interaction, which is EEMARL's task.
Code: `adapted_lin/lin.py`. The D1.0 placement versions (1.0, 1.1, `deception_comparison/adapted/lin2026/`) are the
code's starting point only; their results are not reused.

## Components

| Component | Kept from the paper | Borrowed from EEMARL | Changed / assumed (why) |
|---|---|---|---|
| Learner | Tabular Q-learning, Q = 0 at start (l. 1); y = r + γ·1[t′ ≠ τT]·max Q[t′]; Q ← Q + α(y − Q) (l. 26-27) | | |
| Exploration | ε ← ε0 at each episode (l. 3); ε-greedy (l. 8-9); ε ← max(ε·ρ, ε_min) after every step (l. 28) | | |
| Settings | The paper's "exact defaults": α 1e-4, γ 0.90, ε0 0.8, ε_min 0.01, ρ 0.95 | | Not tuned. The paper's optional TD-error-based learning-rate schedule (hyperparameter study) is not used: the defaults are the paper's stated configuration |
| State | The tactic from a mapper (l. 6); the small-state setting s = t | The command's ATT&CK technique labels (one tactic per technique) | **Timing:** Lin's honeypot maps the packet it has just received and then responds to it. In EEMARL a response must be chosen before the next command arrives (no future information), so the state is the tactic of the **most recently observed** command; the transition (tactic, action, next tactic) keeps the paper's shape. Enterprise ATT&CK, 14 tactics in kill-chain order, instead of the 12 ATT&CK-for-ICS tactics (our data are enterprise). The big-state setting needs ICS protocol and function codes, which CAM-LDS lacks: not used. A command with several tactics takes its deepest. A START state for the decision before command 0 (nothing observed yet; user decision 2026-12-06: first response before command 0, no forced no-op), learned from like any other state; the paper instead starts at τ1 |
| Actions | One adaptive response per interaction from one honeypot | EEMARL's six abstract response classes; hard K = 2 with EEMARL's arbitration (never binding: Lin requests at most one high response) | Lin's MITRE-Engage moves (forged readings, timing jitter, register restore, ...) have no simulated counterpart; the six classes stand in for them. Lin's single honeypot = the permanent honeypot of the zone where the attacker was last seen; every other zone plays `ordinary`. Before command 0 that zone is the declared entry zone (reset metadata): in about 91 % of CAM-LDS run occurrences it is zone 0, which has no honeypot, so the first response cannot act; in the rest (entry in zone 1, 2 or 3) it acts there. Consequence of one responding zone: a successful lure has no other high-response zone to hand off to, so it is always a dead end (EEMARL's dead-end exposure 0.4 applies); Lin may learn to avoid lures |
| Reward | −5 at disconnection (l. 13); \|T\|+1 when the next tactic is the final one (l. 18-19); index(t′)+1 for a deeper tactic (l. 20-21); 1 otherwise (l. 22-23); tactics numbered from 1 | | **Disconnection penalty:** Algorithm 1 as printed sets r = −5 and breaks before the Q-update; the text says "a penalty of −5 is applied". We follow the text: the −5 is learned as a terminal update. Disconnection = the deception is exposed (EEMARL's exposure, including dead-end lure exposure). A command that the response did not engage earns 0 (it never reached the honeypot; the paper has no such case because every packet reaches its honeypot). \|T\| = 14, final tactic = impact. Response costs are not part of Lin's reward (kept intact); they still count in EEMARL's outcome measures |
| Episode end | Disconnection ends the session (l. 12-14); no bootstrap at τT | End of the recorded run, or the attacker's objective | The end of a recorded run or the attacker reaching its objective is not a disconnection (no −5: the run ending is a property of the data, not the honeypot's doing); no bootstrap there. **Reaching τT does not end the episode** (the paper's loop stops at τT): the recorded attacker continues, and Lin must act in every state it meets at test time |
| Information | | Exactly what EEMARL actors can see: the last observed command and zone. `future_sealed = True` in training and evaluation (a peek raises) | |
| Data, folds, seeds | | CAM-LDS, 32 frozen folds, seeds 0-9; training runs sampled by EEMARL's replay pool (seed 900,000 + s) | |
| Budget | | 1,998,848 environment steps (EEMARL's achieved budget) | The paper trains for 1,000 episodes. A disconnected session ends early (paper), so Lin sees more, shorter episodes than EEMARL in the same step budget |
| Selection | | EEMARL's rule at EEMARL's ten check points: highest validation E1, then P1, then earliest | The paper has no selection rule (it trains, then exports the table) |
| Deployment | Greedy action, no Q-updates (Sec. "Training vs. deployment") | | Ties go to the first action (`ordinary`) |
| Evaluation | | EEMARL's validation/test episodes (seeds 100,000 + s / 200,000 + s), 20 repeats, EEMARL's trace format, EEMARL's replay check on the saved validation trace, episode fingerprints in result.json; test sealed | |

**Observed in development cells (fold 1_autostart_localaccount, seeds 0-1; validation only):** the greedy action
in every state was the same at the first check (200,704 steps) and at the end (1,998,848 steps), so later checks
tie and EEMARL's rule keeps the first. With the paper's α = 1e-4, Q = 0 initially and positive rewards, the action
chosen most often accumulates value fastest and stays greedy. This is the paper's method with its own defaults; no
setting is tuned to change it.

**Timing (development PC, CPU):** about 54 s per full-budget cell; 320 cells.

## Why ending training at exposure does not change E1 or P1 (added 2026-12-12, after review; no code change)

Lin's training ends the session at exposure (the paper's disconnection), while EEMARL's evaluation episode runs to
its end. This difference cannot change E1 or P1, for three reasons checked in EEMARL's environment code
(`EEMARL v.1/eemarl/envs/env.py`):

1. **No engagement after exposure.** Exposure sets `burned = True` (l. 169), and a command can be engaged only
   while `not self.burned` (l. 146). So E1 cannot grow after exposure, whatever any defender does.
2. **The attacker's path no longer depends on the defender.** The next zone comes from a pending lure redirect,
   else the recorded run or the environment's own random draw (l. 128-134). A redirect is set only by an engaged
   lure (l. 152-160, 192), and the pending redirect is cleared every step (l. 135). After exposure nothing is
   engaged, so goal progress (l. 186-188) follows the run alone: P1 cannot change either.
3. **Lin's own return is the same.** After exposure every command is unengaged, and Lin's reward for an
   unengaged command is 0 (`lin.py`, `lin_reward`). Stopping at exposure (−5, no bootstrap) or continuing with
   zeros gives the same return. Continuing would in fact hurt the paper's method: Lin's state is the last
   command's tactic only, it cannot see that the session is exposed, so the zeros would be learned into the same
   states it uses before exposure.

**What does differ:** at test time Lin keeps acting after exposure, so its response cost after exposure is
counted in the descriptive cost measures (as for every method). This is reported, not corrected: EEMARL's
evaluation is the same for all methods.

**Claim limit (unchanged):** adapted Lin is a single-honeypot method (the paper's design): one zone responds, so a
successful lure has no partner zone and is always a dead end. Beating it does not by itself show better learning;
it shows the multi-zone system does better than the paper's single-honeypot design in this environment.
