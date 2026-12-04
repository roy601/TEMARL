# EEMARL v.1 metric specification

Frozen with PROTOCOL.md and ENVIRONMENT_SPEC.md (FREEZE.json holds their SHA-256) **before the EEMARL test is
opened**. The code is `eemarl/metrics/compute.py` (formulas) and `eemarl/metrics/trace.py` (trace fields and
derived events). `tests/test_metrics.py` checks every formula on a hand-built trace whose values were worked
out by hand, recomputes the metrics from a real traced evaluation, and checks that tampering is detected.

## 1. Where the numbers come from

Every metric is computed **from step traces only** (one `.npz` per evaluation, `results/cells/<arm>/<fold>/s<seed>/traces/`).
A trace stores, for every step of every evaluation episode: the step index, the attacker's zone before and
after the step, whether the zone was reached by following a lure, the joint action, the decoys before the
action, the number of active decoys, the capacity factor phi, the engagement probability rho, whether the
command was engaged, exposure, lure, partner zone, dead end, chain, goal command, target zone, goal progress,
objective reached, new technique, the five reward components (engage, depth, exposure, chain, cost), the
termination reason, the command's technique labels, hashes of the local observations, global state and history
vector, and the gate statistics of each agent (mean, std, units below 0.05 and above 0.95).

Observations are stored by hash because they are a deterministic function of the episode (the recorded attack
and its pre-drawn uniforms) and the earlier joint actions. `trace.replay_check` re-runs each episode from the
recorded actions and verifies every observation hash, engagement and reward.

Derived fields (`trace.derive`), stored and re-derived by the tests:

| Field | Definition at step t |
|---|---|
| `eligible` | the attacker's zone after the step is defended (DMZ, LAN, User, Admin; one agent each) |
| `covered` | eligible and the agent of that zone has an active decoy (action != null) |
| `changed` | t > 0 and the joint action differs from the decoys before the step |
| `n_act`, `n_deact` | agents that switch a decoy on (null -> type) / off (type -> null) |
| `n_realloc` | min(n_act, n_deact): a decoy withdrawn in one zone and placed in another in the same step |
| `n_switch` | agents that keep a decoy but change its type |
| `category` | of a covered step: **lure** if the zone was reached by following a lure; else **reactive** if the zone equals the zone before the step (the zone where the attacker was last observed); else **anticipatory** |

## 2. Unit of analysis and aggregation

- **Episode counts** (`episode_counts`): one row of raw numerators and denominators per evaluation episode.
- **Run value** (`run_metrics`): the statistical unit is the **recorded attack run**. A run's episodes (all
  seeds 0-9 and all 20 evaluation repeats) are pooled with equal weight:
  - "mean" metrics: the mean of the per-episode value over the run's episodes;
  - "ratio" metrics: sum of the numerator / sum of the denominator over the run's episodes (pooled ratio), so an
    episode with a zero denominator never creates an undefined value;
  - a run whose pooled denominator is 0 has **no value** for that metric (missing, never 0);
  - "per 100" metrics: pooled ratio x 100.
- P1 and time to target use **P1-eligible runs only** (runs whose recorded attack reaches its target zone's goal
  commands; `spec.p1`). Other runs have no P1 value.
- Primary summary: the **29 variant-held-out test runs**. The 3 unseen-scenario folds (S2, S3, S6; 13 runs) are
  reported separately and are descriptive only.
- Levels: mean over runs with a bootstrap 95% CI. Comparisons: paired over runs (PROTOCOL.md Section 9).
- Scenarios are imbalanced (the gate: S1 holds most units), so every level and every family contrast is also
  reported **scenario-balanced**: the mean over scenarios of the per-scenario mean over runs.

## 3. Prediction (Table 1; not recomputed by EEMARL)

From the already opened protocol 1.2 Stage 1 file (`camlds_encoder/out_test/STAGE1_RESULTS.json`), threshold
0.3 (validation-selected): **Micro-F1** (pooled over labels and windows), **Macro-F1** (mean of per-label F1),
**exact-set accuracy** (share of windows whose predicted label set equals the true next command's label set).

## 4. Deception

| Metric | Kind | Definition | Direction |
|---|---|---|---|
| **E1** | mean | engaged commands per episode | higher |
| **Decoy hit rate** (`decoy_hit_rate`) | mean | **episode level**: share of attack episodes with at least one engaged command ("percentage of attacks that contacted or were trapped by a placed decoy") | higher |
| Command hit rate (`command_hit_rate`) | ratio | **event level**, reported separately and never mixed with the above: engaged commands / commands in defended zones | higher |
| **Exposure rate** (`exposure_rate`) | mean | share of episodes in which the attacker recognised a decoy (burned; after that no decoy engages) | lower |
| **Efficiency** (`decoy_efficiency`) | ratio | engaged commands / active decoy-steps | higher |

## 5. Protection (CAM-LDS only)

| Metric | Kind | Definition | Direction |
|---|---|---|---|
| **P1** | mean (P1-eligible) | share of episodes in which the attacker did **not** reach its objective (protected) | higher |
| **Time to target** (`time_to_target`) | mean (P1-eligible) | min(T, H) / H, where T = number of commands until the objective was reached (objective at step index t gives T = t + 1) and H = the episode horizon (the recorded run's number of commands). Protected episodes are censored at H (value 1) | higher |

## 6. Interaction depth

| Metric | Kind | Definition |
|---|---|---|
| **Distinct techniques** | mean | number of distinct technique labels over the engaged commands of the episode |
| **Lure chains** | mean | engaged commands that were reached by following a lure (completed chains) per episode |
| **Longest engagement** | mean | longest run of consecutive engaged commands in the episode |

## 7. Placement

| Metric | Kind | Definition | Direction |
|---|---|---|---|
| **Coverage** | ratio | covered eligible commands / eligible commands (eligible = the attacker's zone is defended; correction prompt 7.2) | higher |
| Coverage, all commands (`coverage_all_commands`) | ratio | covered commands / all commands (the user's wording "percentage of commands where the attacker's zone had an active decoy"; commands in undefended zones count as uncovered) | higher |
| **Normalised cost** | ratio | total decoy cost / (K x 0.5 x H) = the maximum possible cost under K = 2 over the horizon (correction prompt 7.2). Cost per active decoy per step: 0.5 high-interaction (network resource, environment), 0.1 low-interaction (credential, file, persona); counts number, type and duration of decoys. The soft K rule never masks, so a policy deploying more than K decoys can exceed 1 | lower |
| Cost per step (`cost_per_step_norm`) | ratio | the same with the episode length L instead of H | lower |
| Share of the maximum spend (`cost_share_of_max_spend`) | ratio | total cost / (4 x 0.5 x H): all 4 agents holding a high-interaction decoy for the whole attack; always in [0, 1] | lower |
| **Change rate** | ratio | steps whose placement changed / (L - 1) transitions | descriptive |
| Changes, activations, deactivations, reallocations per 100 steps | ratio x 100 | events / L x 100 | descriptive |
| Type switch rate | ratio | type switches / (agent, step) pairs with a decoy before and after (t > 0) | descriptive |
| **Successful reallocation** | ratio | over steps t with a reallocation and a full window (t + 3 <= L): the share in which the attacker is **engaged in one of the newly placed zones** within steps t .. t + 2 (H = 3) | higher |
| Successful reallocation, any zone (sensitivity) | ratio | the same, counting any engagement within the window | higher |
| Successful reallocation H = 1, H = 5 (sensitivity) | ratio | the same with windows 1 and 5; never used for selection | higher |
| Placement precision | ratio | newly placed decoys (zone switched on at t, full window) engaged in their zone within H = 3 / newly placed decoys | higher |
| Unproductive change share | ratio | changed steps (full window) with no engagement within H = 3 / changed steps | lower |
| **Capacity use** | ratio | active decoy-steps / (K x L), K = 2. The soft capacity rule never masks decoys, so values above 1 mean deployment beyond capacity (each decoy then engages with probability scaled by K / n) | descriptive |
| Over-capacity share | ratio | steps with more than K active decoys / L | descriptive |
| **Response time** | ratio | for each entry of the attacker into a defended zone (zone after the step differs from the zone before it): the number of steps until the first step whose zone is covered by a decoy that can engage the command; pooled mean over entries answered before the next entry or the end of the episode | lower |
| Response censored share | ratio | entries never answered / entries | lower |

## 8. Placement kinds (anticipatory placement)

Every active decoy at step t has one kind: **reactive** if its zone is the zone where the attacker was last
observed (the zone before the step), **lure-partner** if its zone is where the previous step's lure pointed, and
**anticipatory** otherwise. (For covered steps this agrees with `category` in Section 1.)

| Metric | Definition |
|---|---|
| **E1 share of kind k** (`anticipatory_engagement_share`, `reactive_`, `lure_`) | engaged commands of kind k / all engaged commands |
| **Anticipatory engagement share** | the anticipatory E1 share (headline supporting metric: TEMARL vs NoHistory) |
| **Yield of kind k** (`anticipatory_yield`, `reactive_yield`, `lure_partner_yield`) | engaged decoy-steps of kind k / active decoy-steps of kind k |
| Anticipatory precision | anticipatory decoy-steps whose zone the attacker entered / anticipatory decoy-steps |
| Cost per engagement of kind k | cost of kind-k decoy-steps / engaged kind-k decoy-steps |

## 9. Causal placement contribution (counterfactual)

Each condition re-evaluates **the same saved policy on the same episodes (same pre-drawn uniforms)**;
the policy keeps acting on what it observes (closed loop). For condition c:

**Delta E1(c) = E1(dynamic policy) - E1(policy under condition c)**, and **Delta P1(c)** the same, paired over
attack runs. With c = a placement-kind knockout this is the user's **Delta E1(k)**, the counterfactual
contribution of kind k.

| Condition | What changes | Estimand |
|---|---|---|
| `dynamic` | nothing; must reproduce the cell's own trace byte for byte | none (check) |
| `best_fixed` | the best constant joint placement fitted on the fold's training runs (by E1) replaces the policy | value of dynamic over fixed placement (**Delta E1, Delta P1**) |
| `zone_frozen` | decoys only in the two zones the policy used most on validation; the policy's type there (or its most frequent type) | value of moving decoys between zones |
| `random_matched` | zones and types redrawn at random, keeping the number of decoys and the steps at which placement changes | value of the zone and type choice |
| `knockout_zone` | zones redrawn, types kept | value of the zone choice |
| `knockout_type` | types redrawn, zones kept | value of the type choice |
| `knockout_reactive` | no decoy in the zone where the attacker was last observed | contribution of reactive placements |
| `knockout_anticipatory` | no decoy outside that zone and the lure-target zone | contribution of anticipatory placements |
| `knockout_lure` | engaged lures neither redirect nor dead-end | contribution of lure chains |
| `history_zero` | h = 0 at evaluation (history arms) | reliance on h |
| `history_shuffled` | h borrowed from another recorded run of the fold's training split | sensitivity only |

Random draws use `np.random.default_rng([500000, condition id, episode index])`: identical for every arm.

## 10. Gate statistics (Table 7)

In the gated actor, z = g * a + (1 - g) * b, where a is the current-state branch and b the history branch:
**g weights the current state and 1 - g weights history**. Over every traced step and agent: mean and standard
deviation of the per-agent mean gate (exact), quantiles p5/p25/p50/p75/p95 from a 100-bin histogram (resolution
0.01), the share of the 64 gate units below 0.05 and above 0.95, the per-zone mean, and the history weight
1 - mean g. Reported separately for variant-held-out and unseen-scenario runs.
