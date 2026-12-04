# Adapted Hawkeyes in TEMARL's environment (draft for protocol D1.2)

> **Superseded 2026-12-04 by `deception_comparison/adapted/hawkeyes/` (v1.0).** This draft was never run. Do not run or cite it.

**Status: DRAFT, 2026-11-29; revised 2026-11-30 after an independent code review (HA1, HA4, HA5, HA7, HA10). Not frozen. No test set built or scored.**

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
| HA1 | Honeypots vs our decoys | The 2 honeypot agents are our capacity K = 2. Each chooses a **zone** (DMZ, LAN, User, Admin = Hawkeyes' groups) **and one of our 5 decoy types**: 20 actions. **Revised:** the second agent may not choose the first agent's zone (our zone holds one decoy); if the gate leaves no other zone, the second agent is idle that step and is not trained on it | Hawkeyes places one kind of honeypot; our environment requires a type, learned rather than set by a hand rule. Earlier text let both choose one zone and dropped the second decoy, a hidden handicap (code review 2026-11-30) |
| HA2 | State (Eq. 6) | The compromise alerts over the 6 positions (`env.compromised`). Nothing else. | Eq. 6 = alerts + connectivity + vulnerability. Our network is fixed within a dataset, so the static parts are constant and add nothing. Our environment has no alert noise (FNR = FPR = 0). The command content is NOT given: Hawkeyes' NMS reports compromise, not commands |
| HA3 | Groups holding entry points ("init") | The defended zones in which the attacker's first defended command ran, in the fold's **training runs** | The CAM-LDS release stores no network map. Training runs only, so nothing about validation or test runs is used |
| HA4 | Reachability of the critical asset ("crit") | Critical asset = the scenario's target zone (Hawkeyes' defender knows its critical server). **Directed** zone links: a -> b when b follows a in the fold's training runs. "Reachable" = an alerted position has a link into the target, or is the target itself. Crit groups = the target zone and the zones with a link into it | Hawkeyes' Eq. 5 uses directed edges into the critical node (revised from undirected, code review 2026-11-30). "Is the target itself" is our addition: in our environment reaching the target zone does not end the episode, unlike Hawkeyes' database compromise. **Declared asymmetry:** Hawkeyes is told the target zone; TEMARL is not |
| HA5 | No defended target (CasinoLimit; CAM-LDS S4, whose target is the undefended Firewall) | The gate has no "crit" state: init with no alert, otherwise every zone. Decided from the scenario's target zone only, **never** from the run's own future (revised: the earlier code read whether the run would reach its goal) | as Hawkeyes' no-gate variant (decision 19); no future information (code review 2026-11-30) |
| HA6 | Reward | Our environment's reward (D1.0 primary, "proposal"), per step; returns G_t = r_t + 0.99 G_{t+1} | D1.0 decision D7: their algorithm and hyperparameters, our state, actions and reward. Hawkeyes' own reward is terminal only (+1 trap, -1 loss); a per-step reward is its direct generalisation |
| HA7 | Training budget and selection | The same as TEMARL's cells: 2,000,000 environment steps, replay pool seed 900000 + seed. **Revised:** checkpoint chosen at 10 evenly spaced points on validation **P1** (Hawkeyes' own objective) where the fold's validation has protection episodes, ties and other folds by validation E1; on CasinoLimit by E1 | equal opportunity; selecting on Hawkeyes' objective gives it its best checkpoint, conservative for TEMARL's claim |
| HA8 | Outcomes | CAM-LDS: **P1 is the main comparison**, E1 descriptive. CasinoLimit: E1 only (no P1 exists) | Hawkeyes targets protection, not engagement |
| HA9 | Folds, seeds, repeats | As D1.0 and CL-D1.0: same folds, seeds 0-9, 20 evaluation repeats, validation seed 100000 + seed, test seed 200000 + seed | Same units and the same random draws as TEMARL's cells |

| HA10 | The gate in our network | Reported, not hidden: in 23 of the 32 CAM-LDS folds the gate allows only one zone in both its "init" and "crit" states (one entry zone; a target with few incoming links), so the second honeypot is idle there and Hawkeyes works with 1 decoy where TEMARL has 2. The idle share is recorded at every validation check. **Proposed (needs the user's decision): a second arm, Hawkeyes without the gate**, the paper's own MARL variant (its Scenario 2; rebuild decision 19), which can use both decoys | the gate is Hawkeyes' design, not ours; running its no-gate variant too means TEMARL faces Hawkeyes at its best |

## Known limits (stated in any write-up)

- Hawkeyes' replication matched only HiC (1 of 6), so this arm is "adapted Hawkeyes", never "Hawkeyes".
- HA1 changes the action space (zone x type instead of zone). HA2 drops Eq. 6's static parts.
- HA4 gives Hawkeyes knowledge TEMARL does not have (the target zone).
