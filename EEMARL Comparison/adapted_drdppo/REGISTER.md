# Adaptation register: adapted DRD-PPO (version 2.1, EEMARL 2.0-response)

**Paper:** C. Li, N. Zhao and H. Wu (2025), "Multiple deception resources deployment strategy based on
reinforcement learning for network threat mitigation" (method: DRD-PPO), Scientific Reports 15:16830,
DOI 10.1038/s41598-025-00348-0. Checked on
2026-12-09 against Eqs. 3-21 (pp. 6-8), Algorithm 1 (p. 8), the setup text and Table 2 (p. 10).

**Status:** an **adapted baseline**, not a reproduction of the paper's numbers (ADDENDUM_1.1_COMPARATORS.md).
Spec: `EEMARL v.1/COMPARATORS.md`, section 1 (written 2026-12-06, before any 2.0-response result). Code:
`adapted_drdppo/drdppo.py`. The D1.0 placement version 1.0 (`deception_comparison/adapted/drd_ppo/`) is the
code's starting point only; its results are not reused. Our earlier replication of the paper
(`reproductions/li2025_drdppo`) found it not reproducible; only its recovered R1 = 1 is used here.

## Components

| Component | Kept from the paper | Borrowed from EEMARL | Changed / assumed (why) |
|---|---|---|---|
| Learner | One centralised PPO agent that chooses the whole deception configuration each step (Alg. 1; Eqs. 4, 7); actor-critic, Adam for both (p. 8) | | |
| Actor | One hidden layer of 32 units, softmax output over the discrete actions (p. 10) | ReLU; orthogonal init (gain √2 hidden, 0.01 output), as EEMARL's actor | The paper does not name the activation or the initialisation |
| Critic | Its loss: squared error between the GAE target V̂ = Â + V and V (Eq. 21) | The network: EEMARL's `Critic` (LayerNorm, 2 × 128 ReLU, orthogonal init) on the same state | The paper does not describe its critic. Eq. 21 as printed has no square; the square is restored (standard PPO). No value normalisation or value clipping (not in the paper; returns are bounded by γ = 0.9) |
| Actor loss | Clipped surrogate (Eq. 17) with the probability ratio of Eq. 18; no entropy term (Eq. 17 has none) | EEMARL's `clipped_policy_loss` with entropy coefficient 0 | Eq. 17 as printed puts Â outside the min (Â·min(r, clip(r))); PPO's form min(r·Â, clip(r)·Â) is used, as in the paper's PPO reference |
| Advantages | GAE (Eqs. 19-20) | λ = 0.95 and EEMARL's `compute_gae` (no bootstrap at an episode end; bootstrap at a rollout cut); advantage normalisation | The paper gives no λ |
| Settings | Learning rate 0.005 (Table 2), discount 0.9 (Table 2), clip 0.2 (text p. 10) | 10 epochs of one minibatch, 64 episodes × 64 steps per update, gradient clipping 10, Adam ε 1e-5 | Table 2 prints clip factor 0.9 and the text says 0.2: 0.2 is used (as in D1.0 v1.0). Not tuned |
| Actions | Choosing the number and type of H- and F-honeypots (Eq. 4); at most α = 2 H-honeypots (Eq. 10, Table 2); F-honeypots only when an H-honeypot exists (Eq. 12); infeasible actions removed from the action space (p. 7) | EEMARL's six response classes per defended zone; hard K = 2 and EEMARL's arbitration | **Mapping by cost and role:** H-honeypot (high interaction, 0.5) = `high_environment`, `high_persona` (EEMARL cost 0.5); F-honeypot (low interaction, 0.1) = `low_network`, `lure_credential`, `lure_file` (EEMARL cost 0.1); `ordinary` = no deception resource. **One softmax over the 897 feasible joint response vectors**: at most two high classes (Eq. 10) and no low class unless some zone plays a high class (Eq. 12): 1 with no high class (all `ordinary`), 512 with one, 384 with two, so EEMARL's arbitration never denies a request (tested; the denied count is recorded per cell). The paper's β = 10 F-honeypots is never binding (four zones). The paper's protection targets (m1) and F-to-H links (m2) are not chosen: EEMARL has no target choice, and a lure's handoff partner is drawn by the environment among the zones playing a high class |
| Eq. 12 (F only when an H exists) | **Applied** (user decision 2026-12-09, before any DRD-PPO result; version 2.1). The spec in `EEMARL v.1/COMPARATORS.md` listed only the high limit (1,152 actions); Eq. 12 is part of the paper's constraint set, so it is kept | | Consequence: DRD-PPO cannot play a low class in any zone unless it also plays a high class somewhere. Version 2.0 (without Eq. 12) was never frozen or run; its pilot below is kept as development evidence |
| State | Eq. 3's content, as far as it exists here: the numbers of H- and F-honeypots, and each node's security state | The union of EEMARL's four local observations (each zone's current response and engagement, where the last command was seen and its techniques, pending lure, compromise, load, time) | The paper's host/server topology matrices and H-honeypot targets do not exist. The counts are those of the **executed** configuration in place, divided by K. No history embedding, global state, exposure flag, goal progress or future command. The union of local observations gives this centralised method more than any single EEMARL actor sees (declared in the spec, as in D1.0) |
| Reward | Eq. 5: R_t − (n_d·c_d + n_v·c_v) with c_d = 0.5, c_v = 0.1; Eq. 6: +R1 at defence success, −R1 at defence failure | | **Every attacker command is one attack:** +1 if a response engaged it (the attack hit a deception resource), otherwise −1 (it hit a real asset, including commands in the undefended zone 0 and every command after exposure). R1 = 1 and the cost timing (the configuration in place at the attack, n^(t+1) in Eq. 5) were recovered from the paper's Figs. 5-6 in our replication. The paper's R2 ("otherwise") never occurs because every command is resolved |
| First decision | | | The first configuration is chosen before command 0 (user decision 2026-12-06), from the reset state (entry-zone sighting absent, counts 0); the transition is learned from like any other |
| Information | | Exactly what EEMARL's actors can see; `future_sealed = True` in training and evaluation (a peek raises) | |
| Data, folds, seeds | | CAM-LDS, 32 frozen folds, seeds 0-9; training runs from EEMARL's replay pool (seed 900,000 + s), taken in EEMARL's order (64 parallel episodes, refilled in index order) | |
| Budget | | 1,998,848 environment steps = 488 updates of 4,096 | The paper trained 500 episodes of 30 steps (15,000 steps) |
| Selection | | EEMARL's rule at EEMARL's ten check points: highest validation E1, then P1, then earliest | The paper has no selection rule |
| Deployment | | Greedy (the most probable joint vector), as EEMARL's MAPPO is evaluated | |
| Evaluation | | EEMARL's validation/test episodes (seeds 100,000 + s / 200,000 + s), 20 repeats, EEMARL's trace format and replay check, episode fingerprints in result.json; test sealed | |
| Determinism | | `eemarl.device.configure("cpu", 1)`, every RNG seeded from the cell seed | |

**Saved per cell:** the selected actor's tensors (`actor_selected__*.npy`), the final actor (flat), and a
per-update log (policy entropy, approximate KL, clip fraction, mean training reward) in result.json.

**Pilot of version 2.0 (without Eq. 12) before freeze (development PC; fold 1_autostart_localaccount, seeds 0-1; full budget; validation only,
test episodes not run; output discarded):** the policy learned and did not collapse. Policy entropy fell from 7.03
(uniform over 1,152 is 7.05) to 0.31 and 0.06 by the end. Mean training reward per command rose from −1.45 to
−0.42 and −0.39. Validation E1 rose across the checks (selected at 999,424 and 598,016 steps). There were 4
distinct joint vectors in the validation traces, and no request was denied. This used the paper's settings
(entropy 0); nothing was tuned.

**Timing (development PC, CPU, one core per cell):** about 10 min per full-budget cell; 320 cells.

**Pilot of version 2.1 (with Eq. 12; same fold, seed 0, full budget, validation only, test not run, output
discarded):** the policy learned and did not collapse. Entropy fell from 6.78 (uniform over 897 is 6.80) to 0.02.
Mean training reward per command rose from −1.54 to −0.43. Validation E1 went from 6.00 at the first check to its
best at 999,424 steps (selected). There were 5 distinct joint vectors in the validation traces, and no request
was denied. About 7 min for the cell alone on the development PC.
