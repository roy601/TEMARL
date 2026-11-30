# Adapted Hawkeyes in TEMARL's environment (draft for protocol D1.2)

**Status: DRAFT, 2026-11-29. Not frozen. No test set built or scored.**

Source method: Do Hoang et al., "Hawkeyes", Computer Networks 276 (2026) 111982, as rebuilt in
`reproductions/hawkeyes2025/` (partially replicated: Table 3 HiC MATCH, the other five NO MATCH).
The adapter reuses that rebuild's network class (`ActorCritic`) and learning constants unchanged.

## What is kept from the paper

- **D = 2 honeypot agents**, one A2C actor-critic each, shared reward (Hawkeyes decision 14).
- **The high-level gate** (Eq. 5, decision 12): with no alert, only the groups holding entry points
  are allowed; when an alerted location can reach the critical asset, only the critical groups are
  allowed; otherwise every group.
- **Learning** (Table 1, decision 15): Adam, learning rate 1e-3, discount 0.99, value-loss weight
  0.5, no entropy term, no gradient clipping, an update at the end of every episode with
  Monte-Carlo returns. Network 2048-1024-512-64 with ReLU, softmax actor, linear critic.
- **Greedy evaluation**: each agent takes its most probable allowed action (decision 16).
- **State without decoy positions** (Eq. 6 has none).

## Decisions (recommended choice; each needs the user's approval before the freeze)

| # | Gap | Recommended choice | Why |
|---|---|---|---|
| HA1 | Honeypots vs our decoys | The 2 honeypot agents are our capacity K = 2. Each agent chooses a **zone** (DMZ, LAN, User, Admin = Hawkeyes' groups) **and one of our 5 decoy types**: 20 actions. If both choose the same zone, the first agent's decoy is placed and the second has no effect. | Hawkeyes places one kind of honeypot; our environment requires a decoy type. Letting the agent learn the type keeps the method learning-based instead of adding a hand rule. Hawkeyes allows both honeypots in one group (decision 6); our zone holds one decoy |
| HA2 | State (Eq. 6) | The compromise alerts over the 6 positions (`env.compromised`). Nothing else. | Eq. 6 = alerts + connectivity + vulnerability. Our network is fixed within a dataset, so the static parts are constant and add nothing. Our environment has no alert noise (FNR = FPR = 0). The command content is NOT given: Hawkeyes' NMS reports compromise, not commands |
| HA3 | Groups holding entry points ("init") | The defended zones in which the attacker's first defended command ran, in the fold's **training runs** | The CAM-LDS release stores no network map. Training runs only, so nothing about validation or test runs is used |
| HA4 | Reachability of the critical asset ("crit") | Critical asset = the scenario's target zone (Hawkeyes' defender knows its critical server). Zone links = consecutive zones in the fold's training runs. "Reachable" = an alerted position is the target or linked to it. Crit groups = the target zone and the zones linked to it | Same data-only rule as HA3. **Declared asymmetry:** Hawkeyes is told the target zone; TEMARL is not |
| HA5 | No target (CasinoLimit; CAM-LDS S4, whose target is the undefended Firewall) | The gate has no "crit" state: init with no alert, otherwise every zone | Nothing to protect, as in Hawkeyes' no-gate variant (decision 19) |
| HA6 | Reward | Our environment's reward (D1.0 primary, "proposal"), per step; returns G_t = r_t + 0.99 G_{t+1} | D1.0 decision D7: their algorithm and hyperparameters, our state, actions and reward. Hawkeyes' own reward is terminal only (+1 trap, -1 loss); a per-step reward is its direct generalisation |
| HA7 | Training budget | The same as TEMARL's cells: 2,000,000 environment steps, the same replay pool seed rule (900000 + seed), checkpoint chosen on validation E1 at 10 evenly spaced points | Equal opportunity. Hawkeyes' 30,000 attacker steps are for its own network; reported as a sensitivity if the user wants |
| HA8 | Outcomes | CAM-LDS: **P1 is the main comparison**, E1 descriptive. CasinoLimit: E1 only (no P1 exists) | Hawkeyes targets protection, not engagement |
| HA9 | Folds, seeds, repeats | As D1.0 and CL-D1.0: same folds, seeds 0-9, 20 evaluation repeats, validation seed 100000 + seed, test seed 200000 + seed | Same units and the same random draws as TEMARL's cells |

## Known limits (stated in any write-up)

- Hawkeyes' replication matched only HiC (1 of 6), so this arm is "adapted Hawkeyes", never "Hawkeyes".
- HA1 changes the action space (zone x type instead of zone). HA2 drops Eq. 6's static parts.
- HA4 gives Hawkeyes knowledge TEMARL does not have (the target zone).
