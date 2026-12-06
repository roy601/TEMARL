# Published-method comparators for 2.0-response (specification, 2026-12-06)

Status: **specified, not implemented.** Written before the full response gate and before any 2.0-response
result. Each port must be implemented, tested and listed in SOURCE_MANIFEST.json **before the freeze**, so the
freeze covers its code (the gate is then rerun because the code hashes change; its criteria do not depend on
comparator code). Every port is called **"adapted X"**: the paper's decision method, rebuilt in this environment.
It is not a reproduction of the paper's numbers. Original-paper numbers stay in the separate, unranked
Table 9 (`ADAPTATION_REGISTERS/ORIGINAL_PAPER_NUMBERS.md`). The D1.0 placement adaptations in
`deception_comparison/adapted/` are the starting point for the code; their results are **not** reused.

## Rules shared by every adapted baseline

| Item | Rule |
|---|---|
| Environment | `EEMARLEnv` with the primary rules, unchanged: four permanent honeypots, six abstract response classes, hard K = 2 on `high_environment` / `high_persona` with the same rotating arbitration, lure handoff, exposure, costs |
| First-command timing | User-approved 2026-12-06: each method selects its first response before command 0; common reset observations and empty history. No forced ordinary/no-update warm-up step. Record the first transition in learning. Future commands and their actual recorded zones are unavailable. The declared scenario entry is reset metadata, not a revealed command. |
| Action interface | Each step the method proposes one response class per defended zone (a zone it does not act in plays `ordinary`). Proposals go through the same arbitration as EEMARL; proposed, executed and denied actions are traced |
| Information | Only what EEMARL's four actors observe together (union of the four local observations) plus the past commands, for methods that use history. Never the next command or zone: episodes run with `future_sealed = True` (a peek raises `LeakageError`). Using the union of local observations gives a centralised method more than any single EEMARL actor sees; this is declared, as in D1.0 |
| Data, folds, seeds | CAM-LDS, the 32 frozen folds (29 primary, 3 unseen-scenario descriptive), seeds 0-9 |
| Training budget | 1,998,848 environment steps per cell (EEMARL's achieved budget), training runs sampled as for EEMARL |
| Checkpoint selection | EEMARL's validation-only rule at the same evaluation points: highest validation E1, then eligible validation P1, then earliest |
| Evaluation | `cells.eval_specs` episodes in the same order (common random numbers), 20 repeats, greedy deployment, the same trace format and replay check, batch-size invariance test, sealed test outputs, run-identity fingerprint, cell manifest |
| Outcomes | E1 and P1 (confirmatory); depth, exposure, chains, cost, response-hit rate (descriptive), METRIC_SPEC.md definitions |
| Statistics | Family 7 (PROTOCOL.md): TEMARL (allpos_MAPPO) minus each adapted baseline, E1 and P1 = 8 paired run-level contrasts, 95% paired bootstrap interval, Wilcoxon, Holm within the family, positive / negative / tied run counts; NoHistory_MAPPO vs each baseline is descriptive |
| Register | One adaptation register per port: every paper component kept, borrowed from EEMARL, changed or not used, with the reason |

Acceptance tests before freeze (each port): the paper's update rule numerically (PPO clip, Bellman target,
dueling aggregation, PSO/DE update as applicable); no future access; arbitration unchanged; the same episodes as
EEMARL; budget reached; batch-size invariance; sealed test output and identity check; a smoke cell.

## Headline adapted baselines (4 x 32 folds x 10 seeds = 1,280 cells)

### 1. Adapted DRD-PPO (Li, Zhao and Wu, Sci. Rep. 2025)
- **Kept:** one centralised PPO agent choosing the whole configuration each step (Alg. 1); actor with one hidden
  layer of 32 (Table 2); learning rate 0.005, discount 0.9, clip 0.2, no entropy term (as D1.0 v1.0).
- **Mapping:** the paper's H-honeypot (high interaction, cost 0.5) = the two high classes (EEMARL cost 0.5); the
  F-honeypot (low interaction, cost 0.1) = `low_network`, `lure_credential`, `lure_file` (cost 0.1). The paper's
  limit of 2 H-honeypots = K = 2. Action set: one softmax over the 1,152 joint response vectors with at most two
  high classes (the paper masks illegal changes), so arbitration never denies a request; this is declared.
- **Reward:** +1 if the command is engaged, otherwise -1, minus the executed response cost (Eqs. 5-6, R1 = 1).
- **Borrowed from EEMARL:** critic, GAE 0.95, epochs, rollout schedule, budget, selection.
- **State:** union of the four local observations + executed high and low counts / K.

### 2. Adapted ASD-TGXAI (Alshehri, Ain Shams Eng. J. 2026)
- **Kept:** TGXAI-Net threat prediction (causal Transformer + two graph-convolution layers over the defended
  zones, edges from training-run movements only) feeding a tabular Q-learning state; PSO + DE swarm search over
  configurations (population 50, inertia 0.72, c1 1.4, c2 1.7, F 0.6, CR 0.75); Q-learning α 0.30, γ 0.92,
  ε-decay 0.97 per episode (ε 1.0 to 0.05, assumed); swarm diversity maintenance of D1.0 v1.2 (declared addition).
- **Mapping:** a configuration is one response class per defended zone, legal if at most two are high (1,152).
- **Fitness:** Q(s, p) - 0.01 x (executed high responses / K), the v1.2 form with the capacity share read as the
  high-interaction budget share. No knowledge of the payoff table.
- **Reward:** EEMARL's team reward (it already includes response costs).
- **Predictor training:** protocol 1.2 rule (training windows only, validation BCE, patience 16).

### 3. Adapted Lin et al. 2026 (IEEE TMLCN)
- **Kept:** tabular Q-learning with the small-state setting (state = the current ATT&CK tactic, kill-chain
  order, 14 tactics), ε-greedy (ε0 0.8, ε_min 0.01, ρ 0.95, reset per episode), α 1e-4, γ 0.90, Lin's
  tactic-depth reward (-5 at disconnection = exposure; |T| + 1 at the final tactic; index + 1 for a deeper tactic;
  1 to sustain; 0 if no response engaged the command), as D1.0 v1.1.
- **Mapping:** Lin's single adaptive honeypot = the permanent honeypot of the zone where the attacker was last
  seen; it chooses among the six response classes, every other zone plays `ordinary`. This is the closest
  published match to a fixed-honeypot response study. Lin's concrete moves (delay, modify, block) have no
  simulated counterpart; the abstract classes stand in for them (declared).
- **First command:** use the common pre-command decision at t=0 with empty history. Lin has no observed tactic yet: a dedicated `START` Q-table state must select the first response, and its transition must update normally. This additional state is a declared adaptation; no first-command tactic is supplied.

### 4. Adapted D3O-IIoT (Sci. Rep. 2026)
- **Kept:** single-agent Dueling DQN (22-128-64 trunk, value 64-32-1, advantage 64-32-5), Adam 1e-4, replay
  150,000, minibatch 64, soft target update 0.001, ε 1.0 x 0.995 per episode to 0.08, reward
  0.70 A + 0.20 D - 0.06 F - 0.04 C with the paper's action costs, mechanism TTLs (25 / 18 / 22 steps, isolation
  permanent) held by D3O's own controller, as D1.0 v1.1. Discount 0.99 (not reported by the paper).
- **Mapping (D1.0 v1.1 order kept):** honeypot -> `low_network`, IP shuffle -> `high_environment`, fake telemetry
  -> `lure_file`, isolation -> `lure_credential` (access-redirection proxy, not true isolation), no-op ->
  `ordinary`; `high_persona` unused. The response is issued in the zone where the attacker was last seen; an
  active TTL re-issues it each step and it passes arbitration each step.
- **State:** the 22 inputs of D1.0 v1.1 (only information EEMARL's actors can see).
- **Timing requirement:** the historical adapter's first-command no-op restriction must not be copied. Its EEMARL port remains pending and must permit a pre-command initial response without reading the actual first command/zone; action authority/mapping still requires a separate decision.

## Context only (not run, not ranked)

| Method | Why not a headline baseline here |
|---|---|
| Hawkeyes (Do Hoang et al. 2026) | Its decision is which subnet groups two honeypots cover. Here every zone has a permanent honeypot, so that decision does not exist. Reading it as "allocate the K = 2 high-interaction budget" would change its decision object from location to response level. That adaptation is not specified, so Hawkeyes stays in Table 9 |
| Wang et al. 2020 | Placement by Q-learning over honeypot positions; same reason |
| DeepOP, Yu 2022, Kuwano | Prediction methods: a separate matched-target prediction table, not a response comparison (Kuwano code exists, integration pending, BLOCKERS.md) |

The user may add or drop a comparator **before the freeze**; after it, a change needs a new protocol version.
