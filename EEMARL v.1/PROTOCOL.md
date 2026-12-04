# EEMARL v.1 protocol

Status: **written 2026-12-05, before the validation gate and before any full-budget cell.** Frozen together with
METRIC_SPEC.md, ENVIRONMENT_SPEC.md and every `.py` file of `eemarl/`, `scripts/` and `checks/` by
`scripts/run_eemarl.py freeze --approved-on YYYY-MM-DD` (FREEZE.json). The RL, counterfactual, reference and
test-opening stages refuse to run if any frozen file changed; a change needs EEMARL v.1.1 (a new version, never
an edit).

## 1. Question and scope

Does history-aware multi-agent placement (TEMARL: Transformer `allpos` encoder + gated fusion + MAPPO) engage and
delay recorded attackers better than the same system without history, with a different learner or with a
different encoder, and is its placement **causally** better than fixed or randomised placement, in an
environment where zone and decoy-type coordination matters?

Dataset: **CAM-LDS only** (CasinoLimit is BLOCKERS.md B3). Pre-existing disclosure: the CAM-LDS test runs were
opened before (D1.0 on 2026-11-22; encoder Stage 1 on 2026-11-10), so every EEMARL test result is post hoc with
respect to the dataset. EEMARL's own test outputs stay sealed (only their SHA-256 is recorded) until `open-test`.

## 2. Data and folds

D1.0's frozen 32 folds (`ordered_folds("frozen")`): 29 variant-held-out folds (one test run each; the primary
units) and 3 scenario-held-out folds (S2, S3, S6; 13 test runs; descriptive only). Train, validation and test runs
are disjoint in every fold (checked by `audit` and `tests/test_leakage.py`). Commands keep their recorded order.

## 3. Environment

ENVIRONMENT_SPEC.md: frozen D1.0 replay environment + four declared defender rules (`rules.PRIMARY`): typed lure
receivers, dead-end exposure 0.4, chain bonus 1, decoy cost 0.5 / 0.1. K = 2 with D1.0's **soft** capacity rule
(never masked; above K each decoy's engagement probability is scaled by K / n). Identical for every arm.

## 4. Arms

| Arm | Encoder (h) | Learner | Actor | Critic input |
|---|---|---|---|---|
| `allpos_MAPPO` (**TEMARL**) | Transformer, all-position loss | MAPPO | gated fusion | global state + h + agent id |
| `allpos_IPPO` | Transformer, all-position loss | IPPO | gated fusion | own local observation + h |
| `lstm_MAPPO` | LSTM (protocol 1.2 `ForgetGateLSTMCell`) | MAPPO | gated fusion | global state + h + agent id |
| `lstm_IPPO` | LSTM | IPPO | gated fusion | own local observation + h |
| `gru_MAPPO` | GRU (protocol 1.2 `ChoGRUCell`) | MAPPO | gated fusion | global state + h + agent id |
| `gru_IPPO` | GRU | IPPO | gated fusion | own local observation + h |
| `NoHistory_MAPPO` | none (h = 0; the history branch is disabled) | MAPPO | gated fusion, history off | global state + 0 + agent id |
| `NoHistory_IPPO` | none | IPPO | gated fusion, history off | own local observation + 0 |
| `allpos_concat_MAPPO` (diagnostic) | Transformer | MAPPO | concatenation, no gate | global state + h + agent id |

Gated fusion (`eemarl/fusion/gmu.py`, the unchanged `GatedFusionTrunk`, class hash pinned):
a = ReLU(LN(W_s s)), b = ReLU(LN(W_h h)), g = sigmoid(W_g [a, b, 0.5, sighted]), **z = g * a + (1 - g) * b**
(g weights the current state, 1 - g weights history; gate bias 2.0). The actor (shared by the 4 agents; agent
identity in the local observation) reads its local observation and h only. MAPPO and IPPO of the same encoder use
**the same encoder checkpoint** per (fold, seed).

## 5. Validation-only environment gate (run before any MARL training)

Per fold, references are fitted on the fold's **training** runs and scored on its **validation** runs only
(seed 300000, 20 repeats per validation run); no test run is read:
none, random, best fixed (the best constant joint action over all 6^4 = 1,296, fitted per outcome on the training
runs, seed 400000, 5 repeats), greedy (reactive), planner (history-aware: best decoy for the predicted next
command, transitions from the training runs), clairvoyant (joint; sees the next zone and command; ceiling,
non-deployable) and clairvoyant-local (each agent alone).

Unit = fold (32). Per-fold difference, bootstrap 95% CI over folds (10,000, seed 20261103).

**Hard criteria (all must pass, else no MARL training and a failure report):**

| ID | Criterion | Pass if |
|---|---|---|
| EG1 | protection is measurable | without decoys, the attacker reaches its objective in >= 50% of P1-eligible validation episodes |
| EG2 | actions change outcomes | CI of best fixed - none (E1) > 0 **and** CI of clairvoyant - none (P1) > 0 |
| EG3 | headroom above simple placement | CI of clairvoyant - max(best fixed, greedy) > 0 for **both** E1 and P1 |
| EG4 | room above random | CI of clairvoyant - random (E1) > 0 |

**Reported, never pass/fail:** history value (planner - greedy, E1 and P1), coordination value (clairvoyant -
clairvoyant-local), multi-decoy share and lure chains of the clairvoyant, defended zones visited per run, zone
change rate, folds with P1-eligible runs, scenario units, and every reference's mean E1, P1 and cost.

Decision recorded before the gate ran (2026-12-05): history value was first coded as a hard criterion (EG5). It
was moved to "reported" because a hard history criterion would let a negative answer block the experiment that
asks the question (family F1). No gate criterion had been computed when this was decided (the smoke run computes
none).

## 6. Encoders

Protocol 1.2's rule (`camlds_encoder/out/budget.json`, `variants.train_variant`): training windows of the fold
only; validation BCE every 64 optimiser updates (batch 32); the lowest-validation-BCE state is kept; stop after
16 checks without an improvement larger than 1e-4; safety caps 9,152 updates (Transformer) and 18,304 (GRU, LSTM),
which none of the 960 protocol 1.2 trainings reached. The budget is in **optimiser updates**; epochs are reported
only as updates x 32 / training windows.

`encoders` stage: for each (encoder, fold, seed 0-9), adopt the protocol 1.2 checkpoint if it exists and
reproduces its recorded validation BCE (tolerance 1e-4), else (with `--train-missing`) train it under the same
rule. Each record holds the checkpoint SHA-256; RL loads an encoder only through `registry.load`, which checks it.
The encoder is frozen during RL. Test windows are never read (tested).

Table 1 (prediction) reports the already opened Stage 1 test numbers (Micro-F1, Macro-F1, exact-set accuracy,
threshold 0.3); they are not re-scored.

## 7. MARL training and selection

- D1.0 hyperparameters (`mappo_cmd.HP`): Adam lr 5e-4, 64 environments x 64-step rollouts, 10 PPO epochs, 1
  minibatch, clip 0.2, gamma 0.99, GAE lambda 0.95, entropy 0.01, gradient-norm clip 10, Huber delta 10, critic
  width 128, actor head 64, value normalisation.
- Budget: **2,000,000 environment steps** per cell under D1.0's convention: floor(2,000,000 / 4,096) = **488 PPO
  updates = 1,998,848 environment steps**, identical for every arm (never epochs).
- Seeds 0-9 for every arm and fold: 9 arms x 32 folds x 10 seeds = **2,880 cells** (2,560 main).
- Validation at 10 points (updates round(488 k / 10), k = 1..10) on the fold's validation runs, 20 repeats, seed
  100000 + seed. **Checkpoint = highest validation E1, then highest validation P1, then the earliest.**
- Test: 20 repeats per test run, seed 200000 + seed; outputs sealed. Every evaluation writes a step trace.
- Resumable: the full training state (networks, optimisers, value normaliser, environments, random states) is
  saved at every validation point; a resumed cell is bit-identical to an uninterrupted one (tested).
- A cell counts as complete only if it has the full budget, 20 repeats, the current version and a sealed test
  whose SHA-256 matches (`cells.cell_complete`).

## 8. Counterfactual controls and reference policies

For every complete cell (all 9 arms), on validation and test, the saved policy is re-evaluated on the same
episodes under each condition of METRIC_SPEC.md Section 9 (`dynamic`, `best_fixed`, `zone_frozen`,
`random_matched`, the five knockouts and, for history arms, `history_zero` and `history_shuffled`). The `dynamic`
condition must reproduce the cell's own trace byte for byte, or the cell's counterfactuals are rejected.

Reference policies (none, random, best fixed, greedy, planner, clairvoyant, clairvoyant-local) are evaluated on
exactly the arms' episodes for every (fold, seed); the clairvoyant ones are labelled non-deployable.

## 9. Statistics

- Unit: **attack run**; seeds and repeats are pooled per run (METRIC_SPEC.md Section 2). Primary set: the 29
  variant-held-out test runs. Unseen-scenario folds: descriptive.
- Paired comparison over runs: mean difference, bootstrap 95% CI (10,000 resamples, seed 20261103), two-sided
  Wilcoxon signed-rank, Cohen's dz, wins/losses/ties. Holm correction **within each family**.
- Scenarios are imbalanced (gate: S1 holds 21 of 38 validation scenario units), so every level and every family
  contrast is also reported scenario-balanced (each scenario weighted equally); per-seed and per-scenario
  breakdowns of the F1-F4 contrasts show whether a result is carried by one seed or one scenario (descriptive).
- Verdict "difference shown" only if the CI excludes 0 **and** the Holm-adjusted p < 0.05; otherwise "no
  difference shown". Equivalence is never claimed (no equivalence margin was preregistered); overlapping CIs are
  never read as equivalence.

Preregistered families (primary metrics E1 and P1):

| Family | Contrasts |
|---|---|
| F1 history | TEMARL vs NoHistory_MAPPO |
| F2 learner | TEMARL vs allpos_IPPO |
| F3 encoder | TEMARL vs lstm_MAPPO, TEMARL vs gru_MAPPO |
| F4 dynamic vs fixed | TEMARL (dynamic) vs TEMARL's best fixed placement |
| F5 placement kinds | TEMARL (dynamic) vs each of the five knockouts: Delta E1(k), Delta P1(k), 10 tests |
| F6 vs references | each of the 8 arms vs random and vs best fixed placement, 32 tests |

Everything else is descriptive: all other metric levels (with bootstrap CIs), the causal contrasts of the other
arms, gate statistics, the anticipatory engagement share (TEMARL vs NoHistory), gated vs concatenation, and the
unseen-scenario folds.

## 10. Order of work and opening

1. tests and smoke run pass; 2. PROTOCOL/METRIC_SPEC/ENVIRONMENT_SPEC committed; 3. validation gate; 4. if it
passes, `freeze`; 5. encoders, RL, counterfactuals, references (resumable, on the GPU PC); 6. `report`
(validation-level only); 7. `open-test` **once**, only when every expected cell, counterfactual and reference
evaluation exists. `open-test` writes OPENED.json before computing, so a second opening is refused.
