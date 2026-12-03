# Adapted Lin et al. 2026 in TEMARL's environment

**Paper:** Y.-D. Lin et al., "Reinforcement Learning-Driven Honeypots: Tactic-Based Defense for Industrial
Control Systems", IEEE Transactions on Machine Learning in Communications and Networking, vol. 4, 2026,
DOI 10.1109/TMLCN.2026.3684465.

**What this is:** an **adapted baseline**, not a reproduction of the paper's numbers (decision of
2026-12-03 in `THESIS_DECISIONS.md`). Lin's decision method (Algorithm 1) is rebuilt and run in TEMARL's
common environment, on the same data, folds, seeds, budget and outcomes as TEMARL. TEMARL is **not
retrained**: its existing main cells (allpos, MAPPO) and their test episodes are reused.

## Components

| Part | Kept from the paper | Borrowed from TEMARL | Assumed / changed (why) |
|---|---|---|---|
| Learner | Tabular Q-learning, Q initialised to 0, Bellman update y = r + γ·max Q[t′] (no bootstrap at a terminal state) (Alg. 1, l. 26–27) | | |
| Exploration | ε-greedy, ε reset to ε0 each episode, ε ← max(ε·ρ, ε_min) after every step (Alg. 1, l. 3, 8–9, 28) | | |
| Settings | α = 1e-4, γ = 0.90, ε0 = 0.8, ε_min = 0.01, ρ = 0.95 (Sec. VI defaults) | | |
| State | The attacker's current tactic, from a mapper (Alg. 1, l. 6); the paper's **small-state** setting (s = tactic) | The command's ATT&CK labels from CAM-LDS / CasinoLimit | The paper's big-state setting adds ICS protocol and function code, which our data do not have, so it is not used. Enterprise ATT&CK tactics in kill-chain order (14) instead of ATT&CK for ICS; a command with several tactics takes its **deepest** one; a START state before the first command |
| Actions | One deception move per step for the single honeypot | TEMARL's 6 actions (none or one of 5 D3FEND decoy types) | Lin's delay / modify / block become decoy types; the decoy is placed in the zone where the attacker was last seen, as D1.0's greedy policy does; no decoy before the first command (the entry zone is not observable) and none if that position has no agent |
| Reward | −5 on disconnection; \|T\|+1 at the final tactic; index(t′)+1 for a deeper tactic; 1 to sustain (Alg. 1, l. 13, 18–24). Tactics numbered from 1 (τ1 … τT, as in the paper), so index(τk) = k and the bonus reaches \|T\|+1 exactly at the final tactic | | "Disconnection" = the deception is exposed; a command no decoy engaged earns 0 (it never reached the honeypot); \|T\| = 14; final tactic = impact. The recorded run ending, or the attacker reaching its goal, is not a disconnection (no −5); protection is not rewarded, as in TEMARL |
| Episode end | At disconnection (Alg. 1, l. 14); no bootstrap at the final tactic (l. 26) | The end of the recorded run, or the attacker reaching its goal | Reaching the final tactic (impact) does **not** end training: in our data the recorded attacker continues after an impact command (6 of 34 CAM-LDS runs), and Lin must act at test time in every state it meets |
| First command | The state is the tactic of the packet just received (Alg. 1, l. 5–6) | | The first command arrives before any decision (nothing seen yet): no decoy and no Q-update, as at test time |
| Environment | | D1.0 / CL-D1.0 environment, unchanged: recorded attacker, capacity K = 2, exposure 0.2, payoff table | |
| Data and folds | | CAM-LDS 32 folds (29 tested + 3 unseen-scenario, described), CasinoLimit 5 folds | |
| Budget | | 2,000,000 environment steps per cell; training runs sampled with replacement (seed 900000 + s) | |
| Selection | | The table with the best validation E1 at 10 evenly spaced checks (TEMARL's rule) | Lin has no selection rule |
| Deployment | Greedy action (ε = 0) | | Ties go to the first action (no decoy) |
| Evaluation | | Seeds 0–9; validation seed 100000+s; test seed 200000+s; 20 repeats per run; E1 and P1; per-run means, bootstrap CI, Wilcoxon, Holm (D1.0's statistics) | |

## Versions

- **v1.1 (current, `results_v1.1/`)**, 2026-12-03, after a line-by-line check against Algorithm 1: (1) the progress
  reward was one point too low (the paper numbers tactics from 1); (2) training stopped at the impact tactic, so Lin
  never learned what to do after it, although the recorded attacker continues; (3) the first command was treated as a
  decision. `compare` now also checks that every Lin test episode is TEMARL's (same run, scenario, horizon and P1
  flag, same order) and that every cell is a full-budget v1.1 cell.
- **v1.0 (`results/`, run on GPU PC 1, 2026-12-03)**: superseded; kept as a record only. Do not cite.

## Run (CPU is enough: tabular, about 0.6 minute per cell)

From the repository root, after `git pull`:

```
python -m unittest discover -s deception_comparison/adapted/lin2026/tests
python deception_comparison/adapted/lin2026/run_lin.py run --world camlds --workers 20
python deception_comparison/adapted/lin2026/run_lin.py run --world casinolimit --workers 20
python deception_comparison/adapted/lin2026/run_lin.py compare --world camlds
python deception_comparison/adapted/lin2026/run_lin.py compare --world casinolimit
```

If Windows reports memory or paging-file errors with 20 workers, rerun with `--workers 10` (finished cells are kept).

Cells: CAM-LDS 32 folds × 10 seeds = 320; CasinoLimit 5 × 10 = 50. Runs are resumable (finished cells
are skipped). `compare` writes `results_v1.1/COMPARISON_<world>.txt`. Push `results_v1.1/` afterwards.

**Disclosure for any write-up:** TEMARL's test results were opened before this baseline was run (CAM-LDS
2026-11-22, CasinoLimit 2026-12-01). Lin's settings come from the paper or TEMARL's defaults and are never
chosen on test data.
