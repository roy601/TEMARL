# EEMARL v.1 environment specification

Frozen with PROTOCOL.md and METRIC_SPEC.md before any full run. Code: `eemarl/envs/env.py` (class `EEMARLEnv`,
a subclass of the frozen D1.0 `env_cmd.CommandEngagementEnv`) and `eemarl/envs/rules.py` (the declared defender
rules). `tests/test_env.py` checks that with every new rule switched off (`rules.D1_EQUIVALENT`) the subclass
reproduces D1.0 exactly, step by step, on all 34 recorded CAM-LDS runs.

"Complex environment" means, operationally: **D1.0 plus four declared defender rules** (typed lure receivers,
dead-end exposure, a chain bonus and a per-decoy cost). No attack is generated, altered or interleaved.

## 1. What each part of the environment is

### 1.1 Recorded facts (from the dataset, unchanged)

| Fact | Source |
|---|---|
| The attack runs, their commands and their order | CAM-LDS command-level corpus (`camlds_encoder/data.py`, `camlds_real_full_arch/pipeline.py`) |
| Each command's technique labels | CAM-LDS labels (81-label vocabulary) |
| The zone in which each command executed | `d1_data.positions`, from the AttackMate execution records (Internet, DMZ, LAN, User, Admin, Firewall) |
| Which commands are goal commands | the dataset's own tactic labels (`d1_data.attach`, D1.0 "d1" goals) |
| Scenario and variant of each run | corpus metadata |
| Fold membership (train / validation / test) | D1.0's frozen 32 folds (`ordered_folds("frozen")`): 29 variant-held-out, 3 scenario-held-out (S2, S3, S6) |

### 1.2 Mappings derived deterministically from the data

| Mapping | Rule |
|---|---|
| Zone index | `POS_ID[zone name]` (fixed table) |
| Defended zones | DMZ, LAN, User, Admin: one defender agent each. Internet and Firewall commands cannot be engaged |
| Target zone and entry zone | scenario metadata (D1.0) |
| P1 eligibility of a run | the scenario is defendable and the run contains at least one goal command |
| History vector h at step t | the frozen encoder applied to the run's commands [max(0, t - 16), t) (window 16); row 0 = 0. Past-only |

### 1.3 Simulated defender effects (D1.0, unchanged)

| Effect | Rule |
|---|---|
| Engagement | the zone's agent has decoy d active and the attacker is not burned: the command engages if u_engage < rho, rho = phi x efficacy x max over the command's labels of PAYOFF[label, d] (`max` aggregation; efficacy 1) |
| Capacity (K = 2) | **soft, never masked**: with n active decoys, phi = 1 if n <= 2, else phi = 2 / n |
| Exposure | an engaged command exposes the decoys if u_burn < beta x (1 - rho), beta = 0.2; once exposed (burned) no decoy engages for the rest of the episode |
| Lures | an engaged credential or file decoy (D1.0 lures) sends the next command to a partner zone, chosen with u_wire among the eligible partner zones; the replay then continues on its recorded path |
| Dead end | an engaged lure with no eligible partner zone is a dead end; it exposes the decoys with probability p_dead (u_dead) |
| Attacker movement | "recorded": each command executes in its recorded zone unless it follows a lure |
| Objective | an un-engaged goal command in the target zone advances progress; progress 1 = objective reached, the episode ends |
| Common random numbers | every uniform (move, lateral, engage, burn, wire, dead) is drawn when the episode spec is made, so all arms and conditions face identical draws |
| Observation | each agent: its own zone only (attacker sighted in my zone, my decoy, my engagement, and the infrastructure signals of D1.0's 97-dimensional local layout) plus h. The MAPPO critic additionally receives the global state during training only |
| Reward ("proposal", shared by the team) | +1 per engaged command, +1 per new technique engaged, -5 on exposure |

### 1.4 Assumed rules added by EEMARL (`rules.PRIMARY`, declared before any run, never tuned)

| Rule | Value | Why |
|---|---|---|
| Typed lure receivers | a lure leads only to another zone holding a **network-resource or environment** decoy (high-interaction types); D1.0: any active decoy | DRD-PPO's "fake honeypots point to real-looking honeypots"; makes zone-type coordination matter |
| Dead-end exposure | p_dead = **0.4** (2 x beta); D1.0: beta | an unanswered lure is more suspicious than an ordinary engagement |
| Chain bonus | **+1** reward when a lured command is engaged in the partner zone | rewards completed lure chains (coordination) |
| Decoy cost | **0.5** per high-interaction decoy-step (network resource, environment), **0.1** per low-interaction decoy-step (credential, file, persona), charged to the shared reward | DRD-PPO (Li et al. 2025) Table 2 resource types, the same split as the adapted DRD-PPO |
| Capacity | **soft** (D1.0 rule) is primary. A hard rule (above K every decoy fails that step) exists as a declared switch (`rules.HARD_CAPACITY`) and is **never** the primary setting | the correction prompt requires the exact K = 2 semantics |
| Lure-redirect switch | on; off only in the `knockout_lure` counterfactual | causal control |

## 2. Excluded on purpose

- **Several attackers at once:** interleaving recorded runs would create attacks that were never recorded.
- **A hard team budget of decoy-steps:** no source gives its size and agents would need a new observation; the
  per-step cost carries the budget pressure.
- **Any change to commands, labels, zones, goal flags, folds or order.**

## 3. Information boundaries (tested in `tests/test_leakage.py`)

- An actor receives only its local observation and h. Changing every command, zone and goal flag from step t on
  leaves the observation and h at step t unchanged (tested).
- `peek_next_zone` / `peek_next_command` raise `LeakageError` in every training environment and every
  learned-policy evaluation (`future_sealed`). Only the two clairvoyant reference policies may read the future,
  through an explicit `allow_future=True`; they are reported as non-deployable upper bounds.
- The metric code never touches an environment; it reads traces only.

## 4. Validity gate

Before any MARL training, a validation-only gate (PROTOCOL.md Section 5) checks that actions change outcomes,
protection is measurable, there is room above fixed, reactive and random placement, and reports history value,
coordination pressure, reachability, P1 prevalence and scenario imbalance.
