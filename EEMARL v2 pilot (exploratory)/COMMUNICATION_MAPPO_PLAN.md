# Plan: communication for MAPPO in the concurrent pilot (EEMARL v2, exploratory, DRAFT 2026-12-19)

Status: **plan only.** Nothing is implemented or run. The study owner decides each step and freezes the
criteria before any production cell.

## 1. Why this, and the honest risk

**Result so far.** In coordination pilot 0.1 (60 cells, validation only), Transformer MAPPO − IPPO was MIXED
on E1, P1 and joint protection (−0.159 / −0.011 / +0.001).
- Both arms get the same team reward and identical actor inputs.
- The MAPPO critic was better: explained variance 0.495 against 0.434, higher in 13 of 15 pairs.
- The policies were still equal. So a better critic alone did not change behaviour.

**What communication changes.** It is an *actor* change. During execution, agents exchange information in
the same tick. MAPPO and IPPO are training methods. Both can train a communicating actor, so this plan gives
communication to **both**. A MAPPO coordination claim needs MAPPO+comm to beat IPPO+comm; a gain over
no-comm alone belongs to communication, not to MAPPO.

**The main risk (known before any code).**

1. **Little private information.** Every actor already sees:
   - both streams' history embeddings `h_1` and `h_2`;
   - the public zone occupancy and the number of high responses of the last tick.

   Only these inputs are private:
   - engaged / wired / compromised for its own zone;
   - its own last response;
   - its own last grant or denial;
   - technique labels of its own zone's last command, which are also inside `h_s`.

2. **The heuristic ceiling with legal information is about zero.** In `concurrent/results/v0.2/HEURISTICS.md`
   (primary setting), a central rule with the pooled past-only information gains P1 −0.006 over the
   independent rule; slot allocation alone gains +0.000. The only coordination gain is P1 +0.073 (goal-first
   slot), and it needs privileged information (current command and goal commands) that actors never get.
   - Learned policies (P1 ≈ 0.26) already beat the allowed-information heuristics (≈ 0.03), so this is not
     a proof of zero gain. It is still the strongest evidence available, and it points to a small effect.

3. **Fixed evaluation material.** 4 distinct validation attacks, 6 distinct pairs and 15 dependent pairs
   per contrast. A random sign flip of pilot 0.1's paired differences reaches CONSISTENT + by chance about
   6–8% of the time per metric, and about 11% for "any of E1/P1/joint".

So the plan starts with a cheap **ceiling test** (Stage A). It runs learned communication (Stage B) only if
sharing information can help at all.

## 2. Fixed design rules (both stages)

- **Same world and protocol as pilot 0.1:**
  - concurrent sim 0.2 (K=1, 1-tick hold, dead-end 0);
  - folds S2/S3/S6, seeds 0–4;
  - budget 1,024,000 processed commands, cost ramp, v.1 HP;
  - the same training bundles (seed 910,000 + cell seed), history borrowing, checkpoint rule and selection
    bundles (seed 61,000,000);
  - final evaluation of 510 bundles × 4 settings (seed 62,000,000).
- **Controls are reused, not re-run.** `allpos_MAPPO` and `allpos_IPPO` from
  `concurrent_training/results/` (30 cells).
  - This is valid only if the new code does not change those cells. So:
  - **never edit** `concurrent_training/*.py` (its numerical files are hashed into the 60 completed cells),
    `concurrent/sim.py`, `heuristics.py`, `compare.py`, `common/core.py` or any frozen v.1 file;
  - new code lives in `EEMARL v2 pilot (exploratory)/communication/` and imports the existing modules.
- **Zero-initialised communication.**
  - Every new input enters through a projection initialised to zero. At update 0 a communicating actor
    gives exactly the same logits as the pilot 0.1 actor with the same seed.
  - Any later difference is learned, not an initialisation effect.
- **Communication carries only actor information.** A sender's message is computed only from that agent's
  own actor arrays (past-only). It never uses the critic's inputs, the current command, goal flags, response
  scores or exposure state.
- **Same-tick, one round.** All four agents read their inputs, send, receive, then act. Execution stays
  decentralised apart from this exchange.
- **Shared parameters** across the four agents, as in pilot 0.1 (agent one-hot in the input).
- **One configuration per stage.** Message size, delay, learning rate and every other setting are fixed
  here and never tuned after results.

## 3. Stage A: shared-observation ceiling (go / no-go)

**Question:** if every agent could see *all* four agents' actor inputs (perfect, free communication), would
anything improve?

**Actor (`share`).**
```
a_i  = branch_state(local_i) + P · [local_j for the 3 other agents, ordered by agent id]   (P zero-init)
rest = pilot 0.1 two-stream gate and v.1 head, unchanged
```

**Critics.**
- MAPPO: unchanged global state.
- IPPO: its own (now larger) actor input, plus `h_1`, `h_2`, masks and sighted flags.

**Arms:** `allpos_MAPPO_share`, `allpos_IPPO_share`. 30 cells, about 25 minutes on PC 1 with 12 workers.

**Gate rule (decided before the run):**
- Stage B goes ahead only if `share − no-comm` is CONSISTENT + on P1 or E1 for **at least one** learner
  (MAPPO_share − MAPPO, or IPPO_share − IPPO), primary setting, using the locked consistency rule.
- Otherwise the coordination line is **closed**. Learned messages are functions of these same inputs, so
  they cannot carry more.

`MAPPO_share − IPPO_share` is reported as descriptive only. Stage A makes no claim.

## 4. Stage B: learned communication (only if Stage A passes)

**Actor (`comm`, CommNet-style mean channel).**
```
f_j  = pilot 0.1 fused feature of agent j
m_j  = tanh(W_m f_j)                        message, 8 numbers
f_i' = f_i + W_r · mean_{j != i} m_j        W_r zero-init
logits_i = v.1 head(f_i')
```
- The message channel is differentiable: gradients flow from agent i's loss into agent j's message within
  the tick.
- PPO log-probabilities are recomputed at update time with the current messages from the stored joint
  inputs of the tick.

**Critics.**
- MAPPO: unchanged global state. Messages are functions of it.
- IPPO: its own actor input, plus `h_1`, `h_2`, masks and sighted flags, plus the received message mean
  (gradient stopped).

**Arms:** `allpos_MAPPO_comm`, `allpos_IPPO_comm`. 30 cells, about 25 minutes on PC 1.

**Decided metrics and rule (frozen in a new CRITERIA.json before the run):**

| Role | Contrast | Metric | Claim if |
|---|---|---|---|
| **Primary (novelty)** | MAPPO_comm − IPPO_comm | **P1 only** (a single metric limits chance wins) | CONSISTENT + **and** E1 not CONSISTENT − |
| Mechanism (required for any "communication" wording) | comm actor with its messages vs the same actor with received messages replaced by messages from another bundle (shuffled) | E1, P1 | drop CONSISTENT for that arm |
| Secondary | MAPPO_comm − MAPPO, IPPO_comm − IPPO, interaction | E1, P1, joint | descriptive |

**Stop rule (written before the run):**
- If the primary contrast is not CONSISTENT +, MAPPO coordination is closed.
- The thesis then reports MAPPO = IPPO, with and without communication, as the finding.
- There is no second message design.

**Reading:**
- A pass is exploratory: 4 validation attacks, dependent pairs, chance ≈ 6–7% for P1 alone.
- Confirmation would need a new frozen protocol and new held-out data. None exists now: the CAM-LDS and
  CasinoLimit test sets are already opened.

## 5. Implementation (new folder `communication/`)

| File | Content |
|---|---|
| `INTERFACE.md` | inputs, message, critics, what is never given, the arms |
| `comm_actor.py` | `SharedObsActor`, `CommActor`; both reduce to the pilot 0.1 actor when the projection is zero |
| `comm_train.py` | a copy of `concurrent_training/train.py` with tick-grouped rows (the four agents of a tick stay together for the forward pass); `train.py` itself is never edited |
| `cell.py`, `pilot.py` | identity (includes the pilot 0.1 code identity + new files), cell run and validity, CLI (`selftest`, `preflight`, `smoke`, `plan`, `run`, `verify`, `summary`); reuses `concurrent_training/pool.py` |
| `analysis.py` | contrasts against the reused pilot 0.1 control cells, the shuffled-message mechanism test, the locked rule |
| `CRITERIA.json` | DRAFT until the study owner confirms it |
| `test_communication.py` | the tests below |

**Tests (CPU, before any GPU run):**
1. **Equivalence:**
   - with the projection held at zero, `comm_train` gives bit-identical results to
     `concurrent_training/train.py` for a tiny cell (same seed);
   - at update 0 the logits equal the pilot 0.1 actor's.
2. **Leakage:**
   - a message changes only when its sender's own actor arrays change;
   - current or future commands, goal flags, critic inputs and exposure state never change any message or
     logit.
3. **Grouping:** a message from env e never reaches env e′. Permuting the four agents permutes the outputs
   (equivariance).
4. **Same arrays:** MAPPO and IPPO comm actors receive identical arrays and messages.
5. **Gradient path:** agent i's loss gives a non-zero gradient to `W_m` through agent j's message.
6. **Shuffle control:** shuffled messages come from another bundle of the same fold, with the same tick
   index where available.
7. **Rollout = update:** the messages recomputed at update equal the rollout messages before the first
   step.
8. The existing checks, adapted: resume equality, corrupt or stale results, locks, worker loss, criteria
   lock, run stack.

## 6. Cost and time

| Step | Work | Machine |
|---|---|---|
| Stage A code + tests | about 1 day | this PC (CPU) |
| Stage A run | 30 cells, about 25 min + preflight/smoke | PC 1 |
| Stage B code + tests (only if A passes) | about 1 day | this PC |
| Stage B run | 30 cells, about 25 min | PC 1 |

## 7. Decisions for the study owner

1. Start with Stage A as the go/no-go (recommended), or go straight to Stage B.
2. The Stage A gate rule and the Stage B primary rule (P1 only, E1 not worse) and stop rule, as written.
3. Transformer arms only (recommended). NoHistory communication arms would add 60 cells and more chances
   for a chance win.
