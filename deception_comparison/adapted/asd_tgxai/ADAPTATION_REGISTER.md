# ASD-TGXAI adaptation register (v1.2)

Every component of the paper (M. Alshehri, Ain Shams Eng. J. 17 (2026) 104061) is listed: kept, borrowed
from TEMARL, changed, or not used, with the reason. Nothing is left out silently. Nothing here is an exact
reconstruction of the author's unreleased implementation.

## Decision method

| Paper component | Where in the paper | Fixed implementation (v1.2) | Status and reason |
|---|---|---|---|
| Overall flow: TGXAI-Net prediction feeds ASREF | Sec. 3.3.5.8, Alg. 1-2 | TGXAI-Net's threat prediction forms the RL state; ASREF chooses the configuration | Kept (central contribution) |
| Temporal model | Alg. 2 l. 1.1-1.2, Eqs. 13-14 | Transformer encoder with positional encoding and multi-head attention, causal mask | Kept; causal so no future command is seen |
| Transformer sizes | not reported | Width 64, 2 layers, 4 heads, window 16 | Borrowed from TEMARL's encoder |
| Structural model | Alg. 2 l. 2.1-2.2, Eq. 15 | Two graph-convolution layers | Kept; the paper gives no depth |
| Graph nodes and edges | "each attack vector as a node" | The 4 defended zones; edges = consecutive zone movements in the fold's training runs only | Changed: no attack-vector graph exists in our data; no test movement is read |
| Fusion | Alg. 2 l. 3.1 | Concatenate temporal and structural features, one fusion layer | Kept |
| Prediction output | Alg. 2 l. 4.1 (softmax over threat classes) | Sigmoid over the next command's 81 ATT&CK labels | Changed: our data has no threat classes; the next command's techniques are the closest progression target |
| Predictor training | not reported | Adam 5e-4, batch 64, at most 9,152 updates, validation BCE every 64 updates, patience 16; fold's training runs only, checkpoint on validation runs | Borrowed from TEMARL protocol 1.2. Training windows are built exactly as the policy sees them at decision time (same past-only window and zone) |
| Explainability (XAI) | Alg. 2 l. 5.1 (SHAP), Eqs. 17-18 (LIME, SHAP) | Gradient-times-input map, available but never used for a decision | Changed: XAI explains, it never changes an action, so it cannot affect E1 or P1; SHAP is not run |
| RL algorithm | Table 10 "Reinforcement Learning (Q-Learning)", Appendix Eq. 15 | Tabular Q-learning | Kept. **The paper is inconsistent:** Alg. 1 l. 2.5 writes a policy-gradient step (θ ← θ + η∇log π·r) with no values given, while Table 10 and Eq. 15 give Q-learning with values. Q-learning is used because its settings are published |
| RL settings | Table 10 | α 0.30, γ 0.92, ε-decay 0.97 per episode | Kept |
| ε start and minimum | not reported | 1.0 and 0.05 | Assumed |
| RL state | Appendix: "current system configuration and attacker profile" | TGXAI's predicted phase and risk + the defended zone where the last command ran (Internet/Firewall look the same) + capacity load + any defended zone compromised + time quarter (3,600 states) | Changed: no encoding is given. Uses only what TEMARL's agents observe together, plus the predictor's output |
| RL reward | Alg. 1 l. 2.4: deception_gain − risk − resource_cost | TEMARL's reward (+1 engaged, +1 new technique, −5 exposure) − 0.01 × share of capacity used | Borrowed + assumed: no weights are given; the 0.01 resource weight is assumed |
| Swarm (PSO) | Alg. 1 l. 1.1-1.4 and Swarm module; Table 10 | Population 50, inertia 0.72, c1 1.4, c2 1.7; **the swarm persists over the attacker's interactions** in an episode (one move per interaction d_t), reset at a new episode | Kept. Appendix Eq. 13 omits inertia; Alg. 1 and Table 10 include it |
| Swarm diversity maintenance (v1.2) | not in the paper | At each new interaction d_t, every particle whose personal best duplicates another's is redrawn (position, personal best, velocity) among the legal configurations no particle holds | **Added.** In v1.1 the persistent swarm collapsed to one configuration (median 1 of 50 distinct personal bests on CasinoLimit), after which PSO and DE cannot move it, so ASREF stopped optimising its own fitness. Re-diversifying when the objective changes is standard for swarms tracking a moving optimum. Chosen on an optimiser check (training/validation runs; `checks/SWARM_DIAGNOSTIC_<world>.txt`), not on E1; v1.1 test results were seen before this change and are kept and reported |
| Differential Evolution | Alg. 1 DE module, Appendix Eqs. 16-18; Table 10 | F 0.60, CR 0.75; mutant from three distinct others; crossover with one forced gene; greedy selection | Kept |
| Personal / global bests | Alg. 1 l. 2.6 | Personal bests re-evaluated at the current interaction (d_t changes), then updated | Kept |
| Output | Alg. 1 "P* ← gbest" | The global best is deployed (unless ε-greedy explores) | Kept |
| Maximum iterations T | Alg. 1 input, not reported | One generation per attacker interaction (T = interactions) | Kept reading of "for t = 1 to T: observe d_t" |
| Fitness F(p, d_t) | Alg. 1 l. 2.2, not defined; Appendix Eq. 19 J = ω1 E + ω2 R + ω3 P, weights not given | Q(s_t, p) − 0.01 × capacity share: the learned value of the configuration in the state built from the threat prediction, minus resource cost | Changed: F is never defined. **No knowledge of the environment's payoff table** is used (that would be information TEMARL must learn). v1.0's payoff-table score and +0.10 current-zone bonus were removed |
| Configuration vector | "decoy placement, interaction depth, service emulation" | One decoy type (or none) per defended zone | Changed to TEMARL's zone-level placement + decoy type (requirement 4) |
| Legal configurations | not given | All 171 joint actions with at most K = 2 decoys; particles rounded, extra decoys dropped at random | TEMARL's capacity rule |
| Fractional-order dynamics and optimal control | Sec. 3.3.5, Eqs. 5-12 | Not used | Not used: it models the honeypot's own dynamics; here the dynamics are TEMARL's environment, shared by every method. ASREF acts on the environment directly, the paper's own online option (Sec. 3.3.5.9 step 5) |
| Context-aware behavioural analysis | Sec. 3.5 (classification, clustering, feedback loops) | Not used as a separate module | No algorithm is specified; its role (reading attacker behaviour) is filled by TGXAI-Net |
| Honeypot response and traffic models | Sec. 3.3.1, Eqs. 3-4 | Not used | The environment's recorded attacker and payoff decide responses for every method |
| Dataset and preprocessing | Sec. 3.1-3.2 (Kaggle honeypot data, Dionaea) | Not used | Same data for every method: CAM-LDS and CasinoLimit |

## Shared experimental setting (borrowed from TEMARL)

| Part | Setting |
|---|---|
| Environment | D1.0 (CAM-LDS) and CL-D1.0 (CasinoLimit), unchanged: recorded attacker, payoff table, capacity K = 2, exposure 0.2 |
| Folds | CAM-LDS 32 (29 tested + 3 unseen-scenario, described); CasinoLimit 5 (114 runs, tested) |
| Budget | 2,000,000 environment steps per cell (the paper gives no comparable budget) |
| Selection | Best validation E1 at 10 evenly spaced checks; first maximum wins |
| Seeds and test | Seeds 0-9; validation seed 100000+s; test seed 200000+s; 20 repeats; `compare` checks every test episode is TEMARL's |
| Outcomes and statistics | E1 (both), P1 (CAM-LDS); per-run means, bootstrap CI, Wilcoxon, Holm |

## Information boundary

At each decision the method receives only what TEMARL's four agents observe together: the past commands
(through the predictor's window), the defended zone where the last command ran (Internet and Firewall look
the same), the capacity load, the compromise of the defended zones, and the time. It never receives the next
command or zone, the exposure flag, goal progress, the environment's payoff table, or any test data.
Centralizing these observations follows ASD-TGXAI's centralized controller; it is not decentralized execution.
