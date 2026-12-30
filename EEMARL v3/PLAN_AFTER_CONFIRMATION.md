# EEMARL v3 after the confirmation: CasinoLimit diagnosis, one objective pilot, the encoder study

Status 2026-12-30. Written after both openings. Nothing here changes the confirmation's verdict, which stays as
frozen: CAM-LDS PASS on all four endpoints, CasinoLimit FAIL on all four (no difference from comparator (a)).
Everything below is exploratory work done after the opening. Its runs use development data (select runs) unless a
step says otherwise.

## 1. The results that stand

| Dataset | E1: v3 − (a) | P(better) E1 | P1 | depth | cost per engaged | Verdict |
|---|---|---|---|---|---|---|
| CAM-LDS (`51fdf5d0e`) | +0.367 [+0.302, +0.431] | 0.90 | +0.075 (P 1.00) | +0.693 (P 1.00) | −0.167 (P 1.00) | PASS (4/4) |
| CasinoLimit (`6dd518c3f`) | +0.007 [−0.001, +0.015] | 0.57 | +0.000 (P 0.50) | +0.001 (P 0.57) | −0.001 (P 0.58) | FAIL (4/4) |

On CasinoLimit, strict IPPO equals (a) exactly. In 26 of the 30 decisive mappo_cf cells, the chosen policy was the
start, which is the BC clone of (a).

## 2. Why CasinoLimit gives no gain (measured from the saved cells; decisive folds CL1, CL3, CL4)

All the numbers below were checked against `results/confirm_casinolimit_final` (training curves, diagnostics, opening
jobs) and Stage 1 (`PLAN.md` 5.1).

**2.1 The learner optimised the training reward, and on CasinoLimit that reward points away from E1.**
The training reward is the simulator's tick reward: +1 per engaged command (+1 depth bonus for a new technique, +1
chain bonus, −5 per exposure), minus every executed response's cost (low 0.1, high 0.5 per tick), minus 5 when an
eligible attack reaches its goal. The Lagrangian adds only λ·(cost − c*·engaged), and λ ended at 0. The table compares
rollouts in the first 30 updates with the last 30 (per joint tick, mean of the 30 cells).

| | engaged | cost | other terms (depth, chain, exposure, goal) | training reward |
|---|---|---|---|---|
| CasinoLimit mappo_cf | 0.512 → 0.491 | 0.348 → 0.074 | −0.109 → +0.041 | 0.054 → 0.458 |
| CasinoLimit ippo | 0.514 → 0.474 | 0.365 → 0.141 | −0.191 → +0.040 | −0.042 → 0.373 |
| CAM-LDS mappo_cf | 0.978 → 1.121 | 0.694 → 0.625 | −0.069 → +0.158 | 0.216 → 0.654 |

On CasinoLimit about two thirds of the reward gain is cost cut, and engagement falls. On CAM-LDS the same reward rose
together with engagement. Greedy on the selection runs, CasinoLimit mappo_cf went from E1 19.00 to 18.49, P1 0.8% to
0.7%, depth 7.44 to 7.31 and cost per engaged 0.62 to 0.13. Its proposals moved from low_network to ordinary
(ordinary 24.8% → 81.5%, low_network 69.5% → 17.3%).

**2.2 The likely mechanism: the standing decoys.** Comparator (a) is the highest-E1 deployable rule because it keeps
standing low_network decoys in start, bastion and meet. In the Stage 1 addendum (development data), standing decoys add
+0.71 to +1.04 E1 on CasinoLimit (privesc), but they add +0.46 to +0.79 cost per engaged command, which comes to
roughly 9–15 reward units per attack. At this reward's prices, they are a bad trade, and a reward-maximising learner
removes them. The selection rule (highest E1) then refuses those cheaper policies, so the start comes back. The pattern
fits: the cost cut is about the size of the decoys' cost, and so is the E1 loss. Section 3 (D2–D3) tests this
directly.

**2.3 Nothing else is learnable from the deployable inputs on CasinoLimit.** Large headroom exists only with
privileged information: the best privileged rule reaches E1 25.0, P1 0.215 and cost 0.22, against 18.7, 0.011 and
0.73 for fixed low_network. That headroom comes from knowing the current command plus coordination. With deployable
inputs:
- No deployable rule beats fixed low_network (Stage 1).
- Encoder v3's gate G1 failed on CasinoLimit (+0.56 E1 over the count lookup).

**2.4 P1 is lost before the decision matters.** Under (a), only 886 of 19,763 privilege-escalation goal commands in the
target zone were engaged (decisive evaluation folds). Of the 18,877 misses, 60.4% came after the attacker was already
exposed (Stage 1 on development data: 46–63%). One unengaged goal command ends the attack (goal_steps 1).

**2.5 The selection guard on P1 is inactive on CasinoLimit.** The guard allows a P1 loss of 0.02, and the start's P1 is
0.008, so no checkpoint was ever excluded by it. Of 300 later mappo_cf checkpoints, 4 beat the start's E1 and 14
raised P1, every one of them while losing 0.44–0.99 E1. A P1-first selection would therefore only trade E1 for a very
small P1 gain. It is not pursued (section 5).

**2.6 What the saved files cannot show.** Only the chosen checkpoint of each cell is saved (`actor.pt`, kept on PC 1
only). The final and intermediate policies are not saved. So the decision-level analysis needs new cells that save
every checkpoint (section 3).

## 3. Plan

### Step A: one pilot run that also serves the diagnosis (development data)

- **Question.** If the response cost enters training only as the constraint (cost per engaged ≤ c*, c* = the start's
  cost, as now), and no longer also as a direct reward term, does the learner stop trading E1 for cost on CasinoLimit,
  while keeping its CAM-LDS gains?
- **Arms.** Both are EEMARL v3 (`mappo_cf`) with the confirmation's settings, starts, budget, selection and seeds. Only
  the cost weight differs:
  - R0: the current training reward, team − (1 + λ)·cost. It repeats the confirmation and supplies the diagnosis.
  - R1: team − λ·cost. The cost then counts only through the Lagrangian. This is the constrained-MDP form (Altman
    1999): maximise engagement subject to a cost limit. It makes the training objective match the decision order
    (E1 first, cost as a limit). The counterfactual credit's own-cost term changes the same way: (1 + λ) becomes λ.
- **Cells.** 2 arms × 2 datasets × 2 development folds (MF1, MF4; CL1, CL4) × seeds 10–14 = 40 cells, plus 20 BC starts
  (the starts' .pt files are on PC 1 only, so they are rebuilt). Every cell saves all 11 checkpoints. Each update also
  records the training reward split into engagement, cost, depth and chain, exposure, and goal loss.
- **Code.** A new file. It wraps `v3_stage4.collect`, `advantages` and `evaluate` in memory, and no frozen file is
  edited. The regression check: with cost weight 1, the wrapped code must reproduce `v3_stage4.train_cell` bit for bit
  (smoke cells, and one full cell).
- **Compute.** About 4 hours on PC 2: starts about 25 minutes, then 40 cells at about 5,000 s each with 22 workers, in
  two rounds.

### Step B: diagnosis from Step A's saved checkpoints (no training; development select runs)

| | Analysis | Answers |
|---|---|---|
| D1 | The reward split per update (R0 and R1, both datasets) | which reward term drives the policy |
| D2 | Start against final policy, greedy, on the same bundles and uniforms; responses grouped by decision class: (i) standing decoy, no attack in the zone; (ii) answer to an attack's command; (iii) goal command in its target zone; (iv) arrival command in a new zone | which decisions changed |
| D3 | Restoration: the final policy, with the start's response put back for one decision class at a time, played on the same bundles | how much E1, P1, depth and cost each class costs |

D2 and D3 can be computed without simulator branches. Both actors read the same features, so the mixed policy takes
the start's action in the restored class and the final policy's action everywhere else.

**Gate GD (written before the analysis).** The mechanism in 2.2 counts as confirmed if restoring class (i) recovers at
least 80% of the final policy's E1 loss against the start on CasinoLimit.

### Step C: decision on R1 (rule fixed now, before Step A runs)

The rule is the confirmation's own `decide()` (P(better) ≥ 0.75, Holm, every fold, the guards), applied to development
data (2 folds × 5 seeds = 10 pairs):

| Outcome | Reading | Next |
|---|---|---|
| CasinoLimit R1 passes E1 against (a), and CAM-LDS R1 still passes all four against (a) | the cost weight caused the CasinoLimit failure | Step D (optional) |
| CasinoLimit R1 fails E1 against (a) | the information limit (2.3) binds even without the cost pull | stop; report the diagnosis |
| CasinoLimit R1 passes, but CAM-LDS R1 loses an endpoint that R0 passes (likely cost) | a trade-off between the two objectives | stop; report both |

An extra arm with cost weight 0.5 is added only if R1 is unstable (λ oscillating, or the cost cap failing in most
cells). A single in-between value would be an arbitrary number, so it is not added for any other reason.

### Step D (optional, only after a Step C pass): what such a result may claim

- Both evaluation splits are already opened, so no new run on them is a confirmation. An R1 version (call it v3.1)
  could only be reported as "exploratory, after the opening". Its numbers would come from new seeds (30–39) on the
  already-scored evaluation runs, labelled as such.
- The frozen v3 verdict stays the main result.
- A real confirmation of v3.1 needs attack data that neither study has seen. Nothing like that is in hand.

## 4. The encoder study (GRU / LSTM / Transformer), checked 2026-12-30

- **Code.** `v3_arch.py`, `test_arch.py` (18/18: the numpy predictor equals the torch network, causality, state trees,
  compaction, parameter counts) and `Run-Arch.ps1`. Smoke runs pass on both datasets with both architectures. Worker
  processes were checked to load the study's encoder (the transformer's weight fingerprint in a start's record equals
  its own record).
- **Encoders.** All 20 are trained (2 architectures × 2 datasets × 5 folds), with the same settings as the GRU. Their
  inner-validation losses are close to the GRU's (CAM-LDS score head: LSTM 0.016–0.041, Transformer 0.012–0.044, GRU
  0.015–0.040).
- **Speed and memory.** Comparator (a) on the same selection bundles: the Transformer is 1.3× the GRU's time, the LSTM
  1.0×. Peak extra memory of that play: GRU +22 MB, LSTM +25 MB, Transformer +29 MB (CasinoLimit, 120 bundles). The run
  time is therefore about the GRU's: about 5 hours per encoder on CAM-LDS and about 6 on CasinoLimit (PC 1, 26
  workers). The same worker counts are safe.
- **Sanity check (development data, 120–240 selection bundles, one seed).** Comparator (a)'s E1 with each encoder is
  within ±0.6 of the GRU's (CAM-LDS MF1, 240 bundles: GRU 10.09, Transformer 10.27; CasinoLimit CL1, 120 bundles: GRU
  18.17, LSTM 18.29, Transformer 18.32).
- **Expectation.** On CasinoLimit the learner will most likely keep the start again under R0 (section 2). The
  CasinoLimit encoder runs then mostly compare comparator (a) across encoders. This is useful but the least valuable
  of the four runs, so it is run last.

## 5. Not pursued, and why

- **A larger budget.** Both learners already moved far from the rule (greedy agreement with it at the last checkpoint:
  mappo_cf 41.8%, ippo 49.4%). More updates would push further along the same reward.
- **P1-first selection.** In 14 of 300 checkpoints P1 rose, each time with an E1 loss of 0.44–0.99. Choosing a
  selection rule after the opening, on the opened data, would also be a post-hoc choice.
- **Changing comparator (a).** It was frozen before the training, and it is the right reference: the highest-E1
  deployable rule.

## 6. Schedule

The study owner's decisions of 2026-12-30: all runs go on PC 1, using it fully, with the PPO update on PC 1's GPU.

| Computer | Work | Hours |
|---|---|---|
| PC 1 | encoder study, all four runs one after another, PPO update on the GPU (`Run-Arch-All.ps1 -Device cuda`: CAM-LDS LSTM, CAM-LDS Transformer, CasinoLimit LSTM, CasinoLimit Transformer) | ~10–12 (estimate; the CPU alone ~21) |
| PC 1 | optional: the GRU with the GPU update (`-WithGru`): what the device alone changes; its BC starts are the confirmation's own (copied) | ~3–4 more |
| PC 1 | Step A (20 starts, 40 cells), if approved | ~4 |
| dev PC | build Step A's code and its regression checks; later the Step B analysis | — |

The estimate assumes the probe's expected speed-up of the training loop (about x3); the BC starts stay on the CPU
(CasinoLimit's take about 1.4 h per run). The probe prints its own figure before the training starts.

**The GPU update (`v3_gpu.py`, 2026-12-30).** 68–75% of a cell's time is the PPO update: a full batch of 16,384 rows,
10–15 epochs, on the CPU with one thread per process. The rest is the simulator (21–27%) and the checkpoint
evaluations. `v3_gpu.py` moves only the update's epochs to the GPU. The frozen files are unchanged: it replaces
Stage 4's update in memory, as `v3_arch.py` replaces the encoder.
- Checked on the dev PC, which has no GPU (`test_gpu.py`, 13 checks). The GPU code path, run with the CPU as its
  device, equals the frozen update bit for bit: weights, Adam states, value normaliser, random generator and
  statistics, at a real update's size. A whole smoke cell through it equals the frozen cell. Two pool workers run
  their cells through it. The probe's processes start, wait and time together.
- Checked on PC 1 before any training (the probe; the run stops if it fails). One update from the same state, on the
  CPU and on the GPU, must change the weights the same way within 1%. The probe also measures the GPU memory per
  process and K processes updating at once. From these it sets how many workers update on the GPU; the rest keep
  the CPU update.
- What it changes. GPU float32 sums differ from the CPU's in the last bits, and an RL run amplifies such
  differences. So a GPU cell is an equally valid run of the same training, not a copy of a CPU cell. The difference
  acts like another random draw, not a bias. Still, a comparison with the CPU GRU then changes the device as well as
  the encoder. The optional GRU run with the GPU update measures that part directly (compare table: gru (GPU) − gru).
  For the report: "the encoder study's PPO updates ran on a GPU; the confirmation's ran on the CPU".
- Records. Every cell's `DEVICE.json` says where its updates ran. `GPU_PROBE.json` in each run's folder keeps the
  probe's numbers.

## 7. References

- Altman, E. (1999). *Constrained Markov Decision Processes*. Chapman & Hall/CRC.
- Tessler, C., Mankowitz, D. J., Mannor, S. (2019). Reward Constrained Policy Optimization. ICLR.
- Amodei, D. et al. (2016). Concrete Problems in AI Safety. arXiv:1606.06565 (reward misspecification).
