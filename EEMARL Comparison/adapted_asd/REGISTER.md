# Adaptation register: adapted ASD-TGXAI (version 2.0, EEMARL 2.0-response)

**Paper:** M. Alshehri (2026), "Dynamic cyber deception using AI-driven adaptive honeypot networks and
context-aware behavioural analysis for proactive threat neutralization", Ain Shams Engineering Journal 17:104061.
Checked on 2026-12-10 against Algorithm 1 (ASREF, p. 11), Sec. 3.4.2 with Eqs. 13-16 (TGXAI-Net, p. 11),
Algorithm 2 (p. 13), Table 10 (p. 21) and Appendix A1 with Eqs. 13-19 (pp. 27-28).

**Status:** an **adapted baseline**, not a reproduction of the paper's numbers (ADDENDUM_1.1_COMPARATORS.md).
Spec: `EEMARL v.1/COMPARATORS.md`, section 2. Code: `adapted_asd/asd.py`. The D1.0 versions 1.0-1.2
(`deception_comparison/adapted/asd_tgxai/`) are the code's starting point only; their results are not reused.

## Components

| Component | Kept from the paper | Borrowed from EEMARL | Changed / assumed (why) |
|---|---|---|---|
| Overall flow | TGXAI-Net's threat prediction forms the RL state; ASREF (PSO + RL + DE) chooses the configuration (Alg. 1-2) | | |
| Temporal model | Embedded attack sequence + positional encoding into a Transformer encoder with multi-head self-attention (Alg. 2 l. 1.1-1.2, Eqs. 13-14) | EEMARL's Transformer blocks (`encoders_cmd`): set embedding (multi-hot to 64, LayerNorm, dropout 0.1), sinusoidal positional encoding, 2 post-norm layers (d 64, feed-forward 128, 4 heads), final LayerNorm; EEMARL's causal attention mask; window 16, left-padded; the last position is Z_t | Sizes are not reported. Causal per the spec (the window holds past commands only, so no future command can be seen either way). Before command 0 the window is empty; the mask lets a padded position attend to itself, so that decision is defined (EEMARL's own encoder never needs it: its h is 0 at t = 0) |
| Graph model | h_v ← σ(W h_v + Σ_u A_vu h_u) (Eq. 15, Alg. 2 l. 2.2) | | Two layers (spec; depth not reported). σ = ReLU (not reported). The neighbour sum is multiplied by the same W as the node (Eq. 15 writes no weight on it; one is needed for the dimensions). A is unnormalised, as in Eq. 15 |
| Graph nodes and edges | "Each attack vector as a node, interactions as edges" | | Nodes = the 4 defended zones; node features = zone identity + flag for the zone where the attacker was last seen; edges = consecutive moves between two defended zones in the fold's **training** runs only. **Data fact:** 23 of the 32 folds have no such edge and 9 have one, so in most folds the graph part is a per-node transform of the last-seen zone (that information still reaches the prediction). Moves through undefended positions are not edges (spec: defended zones) |
| Fusion | Z_fused = Concat(Z_t, H_L), then one output layer (Alg. 2 l. 3.1-4.1) | | H_L flattened (4 × 64) and concatenated with Z_t (64). No extra fusion layer (D1.0 v1.2 had one; removed to follow Alg. 2) |
| Output | Softmax over threat classes (Alg. 2 l. 4.1) | | Sigmoid over the next command's 81 ATT&CK labels: CAM-LDS has no threat classes and a command can carry several labels |
| Predictor training | Not reported | EEMARL's protocol 1.2 rule, line for line (`camlds_encoder.variants.train_variant`): AdamW 5e-4, weight decay 0.01, ordinary sampler with batch 32, gradient clip 1.0, validation BCE every 64 updates, keep the lowest, stop after 16 checks without an improvement above 1e-4, cap 9,152; the reloaded checkpoint must reproduce its validation BCE (1e-4); loss on the last position | Training windows: every decision of every training run, including the one before command 0 (empty window, declared entry zone); validation runs select the checkpoint; test runs are never read. The zone input of a window is the recorded zone of the previous command; at decision time a lure handoff can move the attacker to the wired zone, which is what the policy then sees (rare; declared). D1.0 v1.2 used Adam, batch 64, clip 10: replaced by the protocol rule (spec) |
| Explainability | SHAP / LIME explanations (Alg. 2 l. 5.1) | | Not run: a post-hoc explanation never changes an action, so it cannot change E1 or P1 |
| RL algorithm | Tabular Q-learning (Table 10, Appendix Eq. 15) | | **The paper is inconsistent:** Alg. 1 l. 2.5 writes a policy-gradient step (θ ← θ + η ∇ log π · r) with no settings, while Table 10 and Eq. 15 give Q-learning with values. Q-learning is used because its settings are published (as D1.0) |
| RL settings | α 0.30, γ 0.92, ε-decay 0.97 per episode (Table 10) | | ε starts at 1.0 with a floor of 0.05 (assumed; not reported). At 0.97 per episode ε reaches 0.05 after about 99 episodes, so nearly all training is at the floor |
| RL state | "Current system configuration and attacker profile" (Appendix A1 b) | Only what EEMARL's four actors observe together | TGXAI-Net's most likely next phase (ATT&CK tactics in 5 groups) and its risk (highest predicted probability, in thirds) + last-seen defended zone (undefended positions look the same) + high-response load (0-2) + any defended zone compromised + quarter of the horizon (step / 64, capped) = **1,800** states. (D1.0 v1.2's register said 3,600; its code had 1,800. The count is corrected here, the state is the same) |
| Configuration | "Decoy placement, interaction depth, service emulation" | EEMARL's six response classes per defended zone, hard K = 2, EEMARL's arbitration | A configuration is one class per defended zone; legal if at most 2 are high: 1,152 configurations. EEMARL's arbitration therefore never denies a request (tested; the denied count is recorded per cell) |
| Reward | deception gain − risk − resource cost (Alg. 1 l. 2.4); "time attackers are engaged" (Appendix A1 b) | EEMARL's team reward, unchanged: 1 per engaged command + 1 per new technique − 5 at exposure + chain bonus − response cost | The paper gives no weights; EEMARL's reward has a gain, a risk and a cost term. No extra resource term (D1.0 v1.2 added one because the D1.0 reward had no cost) |
| PSO | Swarm of 50, v ← ω v + c1 r1 (pbest − p) + c2 r2 (gbest − p), p ← p + v; ω 0.72, c1 1.4, c2 1.7 (Alg. 1, Table 10) | | Appendix Eq. 13 omits velocity and inertia; Alg. 1 and Table 10 include them, which is used. Classes are coded 0-5 in EEMARL's order; a position is rounded to the nearest code and clipped. Initial velocities N(0, 0.5) (assumed); no velocity clamp (none reported) |
| Capacity repair | | K = 2 | If a particle has more than 2 high genes, the extra ones (chosen at random) become `ordinary` |
| DE | m_i = p_a + F (p_b − p_c) with a, b, c distinct and ≠ i; binomial crossover with one gene always from the mutant (Eqs. 16-17); keep the trial if F(u) > F(p) (Alg. 1); F 0.6, CR 0.75 (Table 10) | | Eq. 18 writes a minimisation with ≤; Alg. 1's maximisation with > is used (the fitness is a value to maximise) |
| Bests and output | Personal and global bests (Alg. 1 l. 2.6); P* ← gbest | | Personal bests are re-evaluated at each new interaction (the state has changed) before the move. gbest is deployed unless ε-greedy explores (uniform over the 1,152) |
| Iterations | "for t = 1 to T: observe d_t" (Alg. 1) | | One generation per attacker command; the swarm persists over the episode and restarts with each episode |
| Diversity maintenance | Not in the paper | | **Declared addition** (D1.0 v1.2, spec): at each interaction, particles whose personal best duplicates another's are redrawn among the configurations no particle holds. Without it the persistent swarm collapsed to one configuration in D1.0 v1.1. Per check the cell records how often gbest equals the exact best of F over all 1,152 configurations, and the mean gap (diagnostic only; it never changes a decision) |
| Fitness | F(p, d_t) is not defined (Alg. 1); Eq. 19 J = ω1 E + ω2 R + ω3 P gives no weights | | F = Q(s_t, p) − 0.01 × (high responses of p / K): the learned value of the configuration minus a small resource term (0.01 as D1.0 v1.2; spec). No knowledge of the environment's payoff table is used |
| Fractional-order dynamics, optimal control | Sec. 3.3.5, Eqs. 5-12 | | Not used: they model the honeypot's own dynamics; here the dynamics are EEMARL's environment, the same for every method |
| Context-aware behavioural analysis | Sec. 3.5 | | Not a separate module: no algorithm is given; its role (reading the attacker's behaviour) is filled by TGXAI-Net |
| Honeypot response and traffic models | Sec. 3.3.1, Eqs. 3-4 | EEMARL's environment | Not used |
| Data, folds, seeds | | CAM-LDS, 32 frozen folds, seeds 0-9; training runs from EEMARL's replay pool (seed 900,000 + s) | The paper's Kaggle / Dionaea data are not used |
| Budget | | 1,998,848 environment steps | TGXAI-Net's supervised pre-training is not counted in environment steps, as for EEMARL's encoders |
| Selection | | EEMARL's rule at EEMARL's ten check points: highest validation E1, then P1, then earliest | |
| Deployment | ε = 0, P* = gbest | | EEMARL's evaluator interleaves episodes in batches, so each episode keeps its own swarm, seeded from the cell seed, the run and the episode's environment draws (never from the evaluation order; tested: batch 1, 3 and a full batch give identical results) |
| Evaluation | | EEMARL's validation/test episodes (seeds 100,000 + s / 200,000 + s), 20 repeats, EEMARL's trace format and replay check; test sealed | |
| Determinism | | `eemarl.device.configure("cpu", 1)`, every RNG seeded from the cell seed | |

## Information boundary

At each decision the method receives only what EEMARL's four actors observe together: the past commands (the
predictor's window), the zone where the attacker was last seen (the declared entry zone before command 0;
undefended positions look the same), the high-response load, the compromise of the defended zones and the time.
It never receives the next command or zone, the exposure flag, goal progress, the payoff table or any test data
(episodes run with `future_sealed = True`; a test changes the future commands and checks that every decision up
to that point is unchanged). Centralising these observations follows ASD-TGXAI's single controller.

**Saved per cell:** TGXAI-Net's tensors (`predictor__*.npy`); the selected Q table as its nonzero entries
(`q_selected_index`, `q_selected_value`); in result.json the predictor's curve, stop reason and window counts, the
zone graph, the final Q table's hash and nonzero count, states visited, high responses per training step, swarm
redraws per decision, and a log at each check (episodes, ε, mean |TD error|, mean reward, Q nonzero, gbest = exact
best share, mean gap). About 0.6 MB per cell.

**Pilot before production (development PC, 2026-12-10; fold 1_autostart_localaccount, seeds 0-1; full budget;
validation only, test episodes not run; output discarded):** both cells ran end to end; no request was denied.
TGXAI-Net stopped on patience (best at 3,072 / 3,840 updates; validation BCE 0.0035 / 0.0033). ε was at its floor
from the first check (about 100,000 training episodes). Validation E1 at the ten checks ranged 3.6-5.05 (seed 0)
and 4.1-6.65 (seed 1) with no steady trend; selected 5.05 (798,720 steps) and 6.65 (598,016 steps). Mean training
reward per step rose from -0.08 to -0.05 (seed 1). 118-125 of the 1,800 states were visited. Validation traces
used 101-115 distinct joint actions and every class. About 16 min per cell with two cells in parallel.

**Swarm finding (pilot):** with one generation per interaction, gbest was the exact best of F over all 1,152
configurations in about 20 % of decisions (mean gap 0.75 in Q units), stable over training; about 10 of the 50
particles were redrawn per decision. ASREF is therefore a weak optimiser of its own fitness here: the literal
Alg. 1 schedule ("for t = 1 to T: observe d_t", T = the interactions) gives it one generation per command while
the state changes at every command. This is the paper's method as specified and as in D1.0 v1.2, not a fault of
the port; running several generations per interaction would be a different reading and is not used.
