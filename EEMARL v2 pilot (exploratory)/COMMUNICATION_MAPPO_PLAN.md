# Plan: communication for MAPPO in the concurrent pilot (EEMARL v2, exploratory, 2026-12-19, rev. 3.1)

**Status.**
- **Stage 0 is implemented and tested on CPU** in `communication/` (see its README). It has not run yet: the
  pilot 0.1 actors are only on PC 1. Its criteria (`communication/STAGE0_CRITERIA.json`) were confirmed by the
  study owner on 2026-12-19, before any Stage 0 result.
- **Stages A and B are plan only.** Each stage's criteria are written as code and locked before that stage's
  first result. A change after a result needs a written reason and runs as a new exploratory revision.

**Revision history.**
- **Rev. 1** (review 1): diagnosis first; "shared-observation pilot"; softer stop rule; capacity control; RNG
  isolation; gradient test; matched donors; control-identity checks; E1 margin; illustrative chance numbers.
- **Rev. 2** (review 2, §9): Stage 0 overrides only the simulator's `arbitrate`, so denial feedback is kept; the
  goal rule is a privileged heuristic, not an oracle or a bound; critics stay exactly as in pilot 0.1.
- **Rev. 3** (reviews 3 and 4 and the revised full plan, §9): goal flag in the threat definition; success and
  failure events; per-cell shares with N/A; both Stage 0 criteria for Transformer MAPPO; Stage A continuation on
  P1 with E1 guards on both comparisons; a Stage B message-branch capacity control; per-cell donor coverage and a
  message-difference rule; three separate interpretations; the wording "communication-enabled"; per-stage locks.
  Stage 0 is now code.
- **Rev. 3.1** (code review of the Stage 0 commit, §9): exposed-stream denials counted in the declared share;
  criteria-lock integrity; trace re-checked against rows, specs and rules; partner categories; more trace fields
  and a re-run check; controls re-validated; code-change guard; development runs give no decision; a failed
  replay exits nonzero. Stage 0 has still not run.

## 1. Why this, and the honest risk

**Result so far.** In coordination pilot 0.1 (60 cells, validation only), Transformer MAPPO − IPPO showed **no
consistent advantage** on E1, P1 or joint protection (−0.159 / −0.011 / +0.001, all MIXED). This is not a
test of equality.
- Both arms get the same team reward and identical actor inputs.
- The MAPPO critic fitted better (explained variance 0.495 against 0.434, higher in 13 of 15 pairs), but no
  consistent policy advantage followed.

**What communication changes.** It is an *actor* change: during execution, agents exchange information in the
same tick. MAPPO and IPPO are training methods, and both can train a communicating actor, so communication is
given to **both**. A MAPPO coordination claim needs MAPPO+comm to beat IPPO+comm; a gain over no-comm alone
belongs to the communication architecture, not to MAPPO.

**Wording.** An actor that exchanges messages is *communication-enabled*. Whether that helps is judged by the
baseline comparisons (§5.5); whether the policy depends on the messages is judged by the donor intervention. If a
mechanism criterion fails, the result is reported as inconclusive or limited.

**Known risks before any code.**
1. **Little private information.** Every actor already sees both streams' history embeddings, the public zone
   occupancy and the number of high responses of the last tick. Only engaged / wired / compromised for its own
   zone, its own last response, its own last grant or denial and its own zone's last labels (also inside `h_s`)
   are private.
2. **Heuristic evidence points to a small effect.** In `concurrent/results/v0.2/HEURISTICS.md` (primary setting),
   pooled past-only information gains P1 −0.006 over the independent rule. The only coordination gain is P1
   +0.073 (goal-first slot), and it uses privileged information. Learned policies (P1 ≈ 0.26) already beat these
   hand rules (≈ 0.03), so none of this limits what learned communication can do.
3. **Fixed evaluation material.** 4 distinct validation attacks, 6 distinct pairs, 15 dependent pairs per
   contrast. Sign-flip numbers (≈ 6–8% per metric, 11% for any of three) are an illustrative diagnostic, not a
   false-positive rate.

## 2. Stage 0: arbitration diagnosis (implemented; no training)

### 2.1 Inputs and the replay check
- The 30 Transformer actors of pilot 0.1 (`allpos_MAPPO`, `allpos_IPPO` × S2/S3/S6 × seeds 0–4) and each cell's
  own final bundles (510, seed 62,000,000), primary setting.
- Each control cell is checked with `concurrent_training`'s own validator (identity, rows, actor hash, stack).
- **Normal replay first.** Under the normal rule every cell must reproduce its saved rows **exactly**, on the
  controls' device, software stack and thread count (`concurrent_training/results/RUN_STACK.json`; another stack
  is refused). If any cell does not, every Stage 0 comparison is withheld and the mismatching cells are listed.

### 2.2 Goal-threatening command
A command is goal-threatening if **its goal flag is true AND** its effective zone, after any pending redirect, is
the stream's target. This is the simulator's progress rule: progress grows exactly when such a command is not
engaged. The code checks this equality on every command. Requesting or getting high is not part of the
definition. Tests include a target-zone command with the goal flag false, and redirects away from and into the
target.

### 2.3 Part 1: how protection was lost (association only)
**Trace:** per command: tick, stream, recorded zone, executed zone, target, raw goal flag, defending agent,
goal-threatening, request, grant, proposed and executed response, engagement, exposure (from engagement, before
and now), goal progress before/after, redirect, wire, capacity block, dead end, dead-end exposure, new technique,
chain, reward, objective, end. Per tick: proposed, normal-rule and executed responses, slot use, cost and a 48-bit
fingerprint of the actor's input arrays (the arrays are too large to keep; `verify --rerun` regenerates them).
Every saved trace is re-checked against its row, the bundle's episode specs and uniforms, and the simulator's
rules (budget, engagement, exposure, partners and capacity, progress, reward, termination). Privileged fields are
used only in the diagnosis, never by an actor.

**Events** at goal-threatening commands of eligible streams (overlapping counts are the main diagnosis):

| Code | Event |
|---|---|
| D_fail / D_success | the defending zone requested high and was denied; not engaged / engaged |
| N_fail / N_success | the defending zone did not request high; not engaged / engaged |
| G_fail / G_success | high was granted; not engaged / engaged |
| exposed (separate flag) | the stream was already exposed; the request outcome above is still counted, and the exposed part of each `_fail` is shown |
| U | no agent defends the zone |
| partner events | handoff; redirect (engaged / not engaged); chain; capacity block; nonterminal unexposed lure without any partner; dead end that needed no handoff (terminal or engagement-exposed lure) |
| partner failure (per stream) | capacity block, missing partner, or redirected command not engaged |

- `N_fail` is not called a policy mistake: other responses have their own payoff and risk.
- A lost stream's **pathway** is the class of the commands that added its goal progress (`multiple` if they
  differ): the request outcome, or `X` if the stream was already exposed, or `U`. Pathways are diagnostic labels,
  kept apart from the events and the share; they are not causal attributions.
- **Slot use** of every executed high response: goal-threatening command / other command of an unexposed stream /
  only exposed streams / partner-only (no command, took a handoff) / nothing. A non-goal high request is not
  called unnecessary: it can bring engagement, depth or partner support.
- **Slot denial-associated protection loss share:** lost eligible streams with at least one `D_fail` command
  (requested high, denied, not engaged; exposed or not, as confirmed) / lost eligible streams. Per cell (N/A when
  no eligible stream was lost), then mean over seeds and over folds (N/A left out). The share counting only
  denials on unexposed streams is reported beside it, not used. Association only: a denied high response is not
  known to have engaged the command.

### 2.4 Part 2: arbitration interventions
A subclass of `ConcurrentEnv` overrides **only** `arbitrate(proposed)`; `sim.py` is not edited. The simulator's
own `step` still receives the original proposals, so counters, grant/denial feedback and next observations
follow the original request. Under every rule the number of high responses is min(K, requests), and a losing
request falls back to response 0. Actor weights, bundles and simulator uniforms are the same; after the first
changed decision the policy acts on its own new observations.

| Rule | Who gets the slot |
|---|---|
| normal | the simulator's rotating zone order; must reproduce pilot 0.1 exactly (tested tick by tick) |
| goal_priority | privileged heuristic: (1) a goal-threatening command in the zone, (2) then that stream's goal progress, (3) zones with only other streams next, (4) requests with no stream (e.g. partner-only) last; ties by the rotating order; same-zone streams count once; exposure not used |
| random | seeded uniform choice; seed [64,000,000, cell seed, 4 words of SHA-256(bundle key), tick], independent of batch and worker order (tested) |

Goal priority is **not** an optimal policy, an oracle or an upper bound. A test shows it losing protection:
moving the slot to the current goal command can cost a later one. A partner-only request ranked last can lose a
handoff; this is reported as part of the result.

**Report:** `goal_priority − normal` and `random − normal` for E1, P1, joint protection, exposure, cost and denial
rate, per fold and seed, with the eligible streams whose outcome changed and the number of changed decisions.
P1 always comes from full trajectories. Each number is the effect of *that* intervention on *these* policies;
it does not measure the reward's cause or what communication could gain.

Response or partner replays are not part of Stage 0. If Part 1 shows that `N_fail`, `G_fail` or partner failures
are common, a targeted replay may follow, declared as a post-hoc diagnostic.

### 2.5 S3 case study
The same tables for S3 (largest mean P1 gap in pilot 0.1), seed-wise MAPPO − IPPO differences, and
representative traces chosen by a declared rule: the normal trace of seed 0; for each pathway, the first lost
eligible stream in bundle order, then slot order.

### 2.6 Gate to Stage A (confirmed 2026-12-19; locked at the first run)
For **Transformer MAPPO** (IPPO's numbers reported alongside, not used):
1. `goal_priority − normal` P1: mean of the 3 fold means ≥ **+0.03** and every fold mean > 0; **or**
2. slot denial-associated protection loss share ≥ **0.20**.

Otherwise the communication training line stops for this project; the report says that, under this screening
rule, no further training was done. This is a project time-saving rule, **not** evidence against communication:
Stage 0 only moves the slot among the current policy's requests, while a communicating policy could learn new
requests and responses.

## 3. Fixed design rules (Stages A and B)

- **Same world and protocol as pilot 0.1:** concurrent sim 0.2 (K=1, 1-tick hold, dead-end 0); S2/S3/S6, seeds
  0–4; 1,024,000 processed commands, cost ramp, v.1 HP; same training bundles (910,000 + cell seed), history
  borrowing, checkpoint rule and selection bundles (61,000,000); final evaluation 510 bundles × 4 settings
  (62,000,000).
- **Critics unchanged** (MAPPO: global state, `h_1`, `h_2`, agent one-hot; IPPO: own local observation, `h_1`,
  `h_2`, masks, sighted flags). The only difference between a new arm and its reused control is the actor. A
  critic that also sees new information would need new controls; it is not part of this plan.
- **Controls reused, not re-run:** `allpos_MAPPO` and `allpos_IPPO` from `concurrent_training/results/`, each
  checked with that folder's validator; the run stack must equal its `RUN_STACK.json`.
- **Never edited:** `concurrent_training/*.py` (hashed into the 60 cells), `concurrent/sim.py`, `heuristics.py`,
  `compare.py`, `EEMARL Comparison/common/core.py`, frozen v.1 files. New code imports or subclasses them.
- **Zero-initialised new inputs, isolated randomness.** The base actor and critic are built first with exactly
  the pilot 0.1 random sequence; new layers use a separate seeded generator (global CPU/CUDA RNG state saved and
  restored); new inputs enter through zero-initialised projections.
- **Messages carry only actor information:** computed from the sender's own past-only actor arrays; never critic
  inputs, current or future commands, goal flags, response scores, simulator uniforms or raw exposure state. An
  observed compromised flag that is already an actor input may change a message; raw exposure may not.
- **Same tick, one round; shared parameters;** agents are not exchangeable (each has a zone, via the one-hot).
- **Parameter counts and resource use** of every arm are reported next to the results.
- **One configuration per stage.** Message size, learning rate and every setting are fixed here, never tuned
  after results.

## 4. Stage A: shared-observation pilot (only if the Stage 0 gate passes)

**Question:** with this architecture and budget, does seeing the other agents' allowed local inputs improve the
policy?

```
a_i  = branch_state(local_i) + P · concat(local_j for the 3 other agents, agent-ID order)   (P zero-init)
rest = pilot 0.1 two-stream gate and v.1 head, unchanged
```
**Arms:** `allpos_MAPPO_share`, `allpos_IPPO_share` (30 cells, about 25 minutes on PC 1).

**Capacity control** (`..._share_capacity`, 15 cells per learner whose `share − original` result passes):
`concat(local_i, local_i, local_i)` through the same projection size and parameter count, with no other-agent
input. It is a same-parameter local control; equal expressiveness is not claimed.

**Shuffled-context control** (evaluation only): the trained `share` actor with the other agents' vectors from a
matched donor (§5.3 rules). It is an information intervention, not "no information".

**Continuation to Stage B (locked before Stage A runs).** For a learner, **both**
- `share − original` and
- `share − capacity`

must be **P1 CONSISTENT +** (all 3 fold means > 0 and ≥ 10 of 15 pairs > 0), and in **both** comparisons the mean
E1 difference must be ≥ **−0.5** with no fold mean below **−1.0**. P1 is the primary continuation metric; E1 is a
loss guard. If only E1 improves, Stage B may run only as a declared **engagement-focused branch** with its own
E1 rule written before it runs; it cannot support a protection or coordination claim. Otherwise the report
says that no information-sharing benefit was established with this architecture and budget.
`MAPPO_share − IPPO_share` is descriptive only.

## 5. Stage B: learned communication (only if Stage A passes)

### 5.1 Actor (CommNet-style mean channel)
```
f_j  = pilot 0.1 fused feature of agent j
m_j  = tanh(W_m f_j)                        message, 8 numbers
f_i' = f_i + W_r · mean_{j != i} m_j        W_r zero-init; W_m from a separate seeded generator
logits_i = v.1 head(f_i')
```
- At the first update only `W_r` gets a gradient; `W_m` gets one once `W_r` is non-zero.
- Rollouts store the four agents' inputs of a tick together. At update, the tick's messages are recomputed
  together; log-probabilities use the sampled (proposed) actions; old log-probabilities stay fixed from the
  rollout; executed actions are kept for diagnostics; no agent of another environment enters a message group.
- Critics unchanged (§3), so no message buffer is needed for them.

**Arms:** `allpos_MAPPO_comm`, `allpos_IPPO_comm` (30 cells).

### 5.2 Message-branch capacity control
`..._comm_local`: the same message network, but agent i receives its **own** message through `W_r` (same
parameters, no other-agent information). Run for every learner whose `comm − no-comm` P1 is CONSISTENT +. Without
it, a gain is not attributed to other agents' information.

### 5.3 Donor bank and message intervention
- Built once from each trained comm actor's own normal final evaluation (primary setting). Entry: policy, fold,
  seed, bundle key, tick, number of active streams, public occupancy, sender agent, messages.
- A receiver keeps its own local input and gets the received mean from a **donor of the same actor**, another
  bundle (the same bundle excluded) with the same fold, tick, active-stream count and occupancy; donor seed
  63,000,000. Each intervention trajectory looks up donors from its own current past-only context.
- No matching donor: the own messages are kept and the tick is logged as unmatched (fallback).
- **Coverage per cell:** matched-tick share, fully covered bundles, fallback count, donor source distribution. A
  cell below **80%** matched ticks is **inconclusive**; no CONSISTENT label is given from an incomplete paired set.
- **Message difference:** per matched tick, the distance between the donor and own received message. The rule
  for "changed enough" is written in the Stage B criteria before any intervention result. Proposed: a tick is
  changed if the L2 distance is ≥ 0.25 × the cell's RMS spread of received messages in the normal run; a cell's
  intervention is effective if ≥ 50% of its matched ticks changed. Cells below it are reported as limited.
- P1 always comes from full normal and intervention trajectories, never from selected ticks.

### 5.4 Pass rule (locked before Stage B runs)
The primary contrast `Transformer MAPPO_comm − Transformer IPPO_comm` passes only if:
1. P1 is CONSISTENT +;
2. the mean E1 difference is ≥ **−0.5**;
3. no fold-mean E1 difference is below **−1.0**.

Fold-wise E1 is always reported. −0.5 is about 5% of per-stream E1 (≈ 9.6) and smaller than the S3 fold gap
pilot 0.1 called MIXED (−0.546).

### 5.5 Three separate readings
| Comparison | What it can show |
|---|---|
| `comm − no-comm` (same learner) | gain from adding the communication-enabled architecture |
| `comm − comm_local` | whether that gain needs other agents' information |
| own messages − donor messages | message sensitivity (dependence), not by itself benefit or a natural-world mechanism |
| `MAPPO_comm − IPPO_comm` | learner difference within that architecture (the MAPPO claim) |

A communication-improvement claim needs the baseline contrast and the mechanism evidence together; MAPPO_comm
beating IPPO_comm alone does not show that communication improved on the earlier model.

**Stop rule.** If the primary rule fails, the MAPPO-advantage line stops. The thesis reports that no consistent
MAPPO advantage was found in this setting, with or without communication; it does not say that communication or
MAPPO cannot work. Other communication results are reported on their own evidence. There is no second message
design. A pass is exploratory (4 validation attacks, dependent pairs); confirmation would need a new frozen
protocol and new held-out data, which do not exist now.

## 6. Files

| File | Stage | Status |
|---|---|---|
| `communication/arbitration.py`, `stage0_cell.py`, `stage0_analysis.py`, `diagnose.py`, `STAGE0_CRITERIA.json`, `test_stage0.py`, `README.md` | 0 | implemented, CPU-tested |
| `INTERFACE.md` | A/B | inputs, messages, what is never given, unchanged critics, parameter counts; per contrast the full list of what differs |
| `comm_actor.py` | A/B | shared, capacity, comm and comm_local actors; each reduces to the pilot 0.1 actor when its projection is zero |
| `comm_train.py` | A/B | copy of `concurrent_training/train.py` with tick-grouped rows (`train.py` itself never edited) |
| `donors.py`, `cell.py`, `pilot.py`, `analysis.py`, `CRITERIA_A.json`, `CRITERIA_B.json`, `test_communication.py` | A/B | donors, identity and control validation, CLI (reuses `concurrent_training/pool.py`), contrasts and pass rules as code, tests |

Artifact identity always includes numerical source hashes, data and bundles, encoder and actor hashes, training
configuration, intervention and RNG definition, donor and matching settings, stack and criteria. Missing evidence
never produces a PASS.

## 7. Tests

**Stage 0 (done, 20 tests, all pass on CPU; rev. 3.1 added 4 tests and extended the end-to-end test):** normal rule = pilot 0.1 tick by tick (world, observations, critic
inputs, rows, two settings); `diag_evaluate` = pilot 0.1's `evaluate`; goal-threatening definition = simulator
progress on every command (3 rules × 2 settings); target without goal flag, redirect away from and into the
target; hand examples (two requests with denial feedback, same-zone streams, zone without stream, partner-only
request, exposed stream, ties, counter-example lowering protection); only the slot changes; random rule
independent of batch and order; classification and gate known answers (N/A, withheld); replay comparison; real
entry point on two tiny cells (2 workers, summary, verify, resume, tampering, criteria lock, production refusal,
replay mismatch with a nonzero exit, criteria-lock tampering, an invalid control, a re-hashed tampered trace,
development label, re-run check); exposed-stream denials; partner categories; trace tampering (13 fields, ticks,
row fields, partner relabelling); code-change guard. Three planted bugs (rev. 3) and ten more (rev. 3.1) were
each caught.

**Stages A and B (to write):** actor equivalence at zero projection and unchanged base RNG; full-training
equivalence with new paths frozen and outside the optimiser and clipping; leakage (future commands, goal flags,
critic inputs and raw exposure never change a message; observed inputs may); edge cases (empty history, zero
reliability, inactive slot, finished stream, same-zone streams); joint grouping and batch-row order;
sender-order invariance of the mean; zone relabelling; same protocol for both learners; gradient path; rollout =
update log-probabilities before the first step; donors (keys, same-bundle exclusion, same-actor source, coverage,
fallback, message difference); pass rules (P1 pass with an E1 failure fails); control identity; resume, corrupt
files, locks, worker loss, 50+ jobs on 12 workers; CLI run → summary → verify.

## 8. Cost and time

| Step | Work | Machine |
|---|---|---|
| Stage 0 code + tests | done | this PC |
| Stage 0 run | 30 actors × 3 rules × 510 bundles; minutes on 12 workers | PC 1 (actors are there) |
| Stage A (only if the gate passes) | about 1 day code; 30 cells ≈ 25 min (+15 per passing learner) | this PC / PC 1 |
| Stage B (only if Stage A passes) | about 1 day code; 30 cells ≈ 25 min (+ controls) | this PC / PC 1 |

Runtimes are estimates; the first real jobs update them.

## 9. Review points and what changed

**Review 2 (rev. 2):** goal-first is not an oracle or bound (renamed, counter-example test); a small Stage 0 gain
does not limit communication (time-saving gate, D-share path); converting losing requests before the simulator
loses denial feedback (subclass overrides only `arbitrate`); goal priority specified (goal flag + target,
same-zone, partner, ties); response/partner replays only post hoc; denials are not causes (association vs
intervention); new critic inputs with old controls mix two changes (critics unchanged); shuffled context still
carries information; capacity control for every passing learner; "same messages" test replaced by same access
and protocol; batch-row and sender-order tests instead of agent equivariance; separate actor and training
equivalence; donor bank specified; P1 + mean E1 + fold E1 in one coded rule.

**Reviews 3–4 and the revised full plan (rev. 3):**

| # | Point | Decision | Where |
|---|---|---|---|
| 1 | which learner the Stage 0 criteria use | both criteria for Transformer MAPPO; IPPO reported alongside | §2.6 |
| 2 | mechanism decision rule | donor drop = message sensitivity; benefit needs the baseline contrast | §5.5 |
| 3 | Stage A E1 loss limit | mean ≥ −0.5 and every fold ≥ −1.0, on both Stage A comparisons | §4 |
| 4 | tuning across stages | each stage's criteria locked before its results; changes = new revision with reason | status, §3 |
| 5 | 80% overall coverage can hide a weak cell | per-cell coverage; weak cell inconclusive; no CONSISTENT from incomplete pairs | §5.3 |
| 6 | a matched donor may barely change the message | message difference and fallback reported; "changed enough" rule fixed before results | §5.3 |
| 7 | three different readings | baseline gain / message sensitivity / learner difference reported separately | §5.5 |
| 8 | Stage A "E1 or P1" too broad | P1 primary, E1 guard; E1-only = declared engagement-focused branch | §4 |
| 9 | Stage B capacity | local-input message-branch control (`comm_local`) | §5.2 |
| 10 | "denial-caused loss" sounds causal | "slot denial-associated protection loss" | §2.3 |
| 11 | goal flag in the threat definition | required; test with target matched but goal flag false | §2.2, tests |
| 12 | my earlier "cannot use the word communication" was wrong | withdrawn: message exchange is communication-enabled; benefit judged by the tests | §1 |
| 13 | success and failure events; non-goal high not "unnecessary"; per-cell shares with N/A and equal weights | adopted | §2.3 |
| 14 | P1 from full trajectories; same-actor donors excluding the same bundle; raw exposure vs observed compromise | adopted | §3, §5.3 |
| 15 | random-rule RNG key; replay on the original stack; declared representative traces | adopted (coded) | §2.1, §2.4, §2.5 |

**Code review of the Stage 0 commit 21ee35da7 (rev. 3.1):**

| # | Point | Decision |
|---|---|---|
| 1 | an exposed stream's denied request was hidden in `X`, so the share's numerator was incomplete | request outcome and exposure are separate flags; the share counts every requested + denied + unengaged threat command (the confirmed wording); unexposed-only share reported beside it; `X` kept only as a diagnostic pathway |
| 2 | the summary accepted an edited criteria lock | no decision unless the lock's hash and content equal `STAGE0_CRITERIA.json` and it is confirmed |
| 3 | a trace could disagree with its row | every trace re-checked against its row, the bundle's specs and uniforms and the simulator's rules, at the run and at every validation |
| 4 | every dead end counted as a partner failure | separate categories; only capacity blocks, missing partners and unengaged redirects are failures |
| 5 | missing trace fields | target, raw goal flag, reward components, engagement exposure, tick cost and an actor-input fingerprint; `verify --rerun N` re-runs cells and requires identical files |
| 6 | the summary did not re-check the controls | each Stage 0 cell re-validates its pilot 0.1 control; Stage 0 stack must equal the controls' stack |
| 7 | Stage 0 code could change during a run | startup fingerprint compared with the disk at every cell and before the end of a run |
| 8 | a development subset gave CONTINUE/STOP | "DEVELOPMENT DIAGNOSTIC" unless the declared 30-cell design |
| 9 | a failed normal replay still exited 0 | "evaluation finished, but the normal replay FAILED", exit 1 |

## 10. Decisions

1. Stage 0 first: **decided** (implemented).
2. Stage 0 gate: **confirmed 2026-12-19** (defaults accepted; `communication/STAGE0_CRITERIA.json`).
3. Stage B pass rule (P1 CONSISTENT +, mean E1 ≥ −0.5, no fold E1 below −1.0): default accepted; written into
   `CRITERIA_B.json` and locked before Stage B runs.
4. Transformer arms only.
5. Stage A and B start only after the study owner has seen the Stage 0 result.
