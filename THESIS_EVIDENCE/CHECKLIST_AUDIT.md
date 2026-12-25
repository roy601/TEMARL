# EEMARL thesis performance-evaluation checklist: item-by-item audit (2026-12-25)

Status values:
- **Done**: the evidence, the metric definition and the result location are all recorded.
- **Partial**: some of the item is recorded; the gap is stated.
- **Missing**: not done yet; the fix is stated.
- **N/A**: does not apply; the reason is given.
- **Writing**: the evidence exists, and the thesis text must state it as written here.

Evidence files are listed in [SOURCE_MAP.md](SOURCE_MAP.md), which gives the file, the commit and the evidence type for each one. The new files are:
- `out/`: generated on the dev PC by `build_evidence.py` and `figures.py`;
- `out_pc1/`: produced on PC 1 by `pc1_encoder_metrics.py`, including the seen / unseen-context section.

Short names used below:
- **v1 TEST** = `EEMARL v.1/results_standalone/OPENED/TEST_REPORT.md` (a840bee5f).
- **CONF** = `EEMARL v2 pilot (exploratory)/tuning_study/results/confirmation/CONFIRMATION.md` (cab062f67).
- **MF** = `EEMARL v2 pilot (exploratory)/multifront/results/SUMMARY.md` (00164984a).
- **F7** = `EEMARL Comparison/results/FAMILY7/OPENED/REPORT.md` (f88ead4b3).

## Review 2026-12-25: corrections to this audit

Each claim was checked against code, data and raw records. Corrected:

1. **Variant folds are within-scenario and overlap with training.** Each variant fold trains only on the same scenario's other variants. 54.7% of variant test windows have an exact training context; 51.1% an exact (context, target) pair (out/WINDOW_OVERLAP.md).
2. **Simple baselines beat the encoders on held-out scenarios.** The repeat_previous baseline was frozen before opening, but the audit had missed it. It scores micro-F1 0.393 on scenario folds against 0.107–0.116 for the encoders (opened KUWANO report). A count-based lookup (post hoc) scores 0.226 there, and 0.823 on variant folds.
2a. **Threshold note corrected:** in the Kuwano/Yu comparison the EEMARL encoders also choose thresholds per cell on validation. There is no asymmetry in the baselines' favour.
2b. **6a stated precisely:** both the P1 point estimate and the scenario-balanced E1 favour best_fixed. Neither is significant after Holm.
3. **S4, S5 and S7 are never a test run in the 32 v1 folds.** Coverage there is S1, S3, S6 (variant) and S2, S3, S6 (scenario). The three-attack world tests S7 in its held-out runs and S4/S5 only in a descriptive unseen check (57752dd13).
4. **The history input is the recorded ATT&CK labels** of past commands, so results are conditional on perfect technique annotation (not a general upper bound). This was undisclosed.
5. **The three-attack world trains with a −5 goal-loss penalty and a cost ramp.** "No direct P1 reward" holds for v1 only.
6. **"K never binds" was cited from the wrong table.** The evidence is Table 5 `denied_request_share` = 0.000, not 6b.
7. **"GPU-hours" was wrong.** It is summed cell time (237 h), and the cells ran concurrently.
8. **The v1 freeze date is 2026-12-12, not 2026-12-07** (that earlier freeze was withdrawn).
9. **Encoder training time is not recorded.** The audit had pointed to the encoder records, which have no time field.
10. **The P1 failure numbers (51–57%) were uncommitted scratch results** and are removed.
11. **6g is preregistered (F6).**
12. **2.9 is Partial:** seed spread only, no run-level interval.
13. **The gate figure's truncated axis is fixed.**
14. **The run 4 reason is stated exactly:** S4's goal is on the undefended firewall.

## 0. Scope, claims and evidence lock

| # | Item | Status | Evidence / what to do |
|---|---|---|---|
| 0.1 | Four fixed honeypots; responses adapt | Writing | ENVIRONMENT_SPEC (v.1). Write "four fixed honeypots (DMZ, LAN, User, Admin); the response of each adapts". Never write "adaptive placement". |
| 0.2 | Replayed attacks; engagement, exposure and cost simulated with fixed probabilities | Writing | v.1 PROTOCOL.md line 14: "All constants are declared assumptions". Say this in the method and again in the limitations. |
| 0.3 | Six thesis questions kept separate | Done | Section 12 order below: prediction, deception, history/encoder, MAPPO vs IPPO, credit, adapted papers. |
| 0.4 | File + commit + protocol + evidence type for every table | Done | SOURCE_MAP.md. |
| 0.5 | Frozen protocols unchanged after results | Done | Frozen files untouched. v1: freeze approved 2026-12-12 (FREEZE_RESPONSE.json); an earlier 2026-12-07 freeze was withdrawn on 2026-12-08 before any test output (v.1 PROTOCOL.md line 4). Test opened once, 2026-12-17 20:33 (OPENED.json). `open-test` refuses on a freeze mismatch. Tuning freeze 46ed0611c. |
| 0.6 | Previously opened data marked honestly | Done (in files) / Writing | CONF line 3: "new seeds give new draws, not new attacks". The encoder test was opened once (2026-12-17). Repeat both facts in the thesis. |
| 0.7 | Scenario folds are not "unseen attack families" | Writing | Use "scenario-held-out folds (whole CAM-LDS scenarios held out within the known dataset)". The validation "unseen" claim was already retracted. |
| 0.8 | No deployment or unseen-family generalisation claim | Writing | See 13.5. |
| 0.9 | MAPPO_CF named distinctly | Writing | Use "MAPPO with counterfactual credit (MAPPO_CF)". Plain MAPPO is the v1 arm, and it lost to IPPO in v1 TEST 6e. |

## 1. Dataset, splits and task

| # | Item | Status | Evidence / what to do |
|---|---|---|---|
| 1.1 | 34 runs / 7 scenarios; unit of split | Done | out/DATASET.md: 34 runs; S1 18, S2 2, S3 6, S4 1, S5 1, S6 5, S7 1; 904 commands; 81 parent techniques. Unit of split = recorded attack run. **Tested:** S1, S3, S6 (variant folds) and S2, S3, S6 (scenario folds). In the 32 v1 folds S4, S5 and S7 are training-only. The three-attack world tests S7 (held-out) and S4/S5 in its descriptive unseen check (tuning_study/results/unseen/UNSEEN.md, 57752dd13; unseen by the policy, but the encoders were trained on those commands). Never write "all CAM-LDS scenarios" for v1. |
| 1.2 | 32 folds: 29 variant + 3 scenario | Done | out/FOLD_MANIFEST.md. Scenario folds hold out S2, S3, S6. **Variant folds train only on the same scenario's other variants** (S1: 16 runs, S3: 4, S6: 3). |
| 1.3 | Fold manifest with run IDs | Done | out/fold_manifest.csv: fold, family, split, run ID, scenario. |
| 1.4 | No leakage across train/val/test | Done (run level) + caveat | No run in two splits (PASS). Each scenario-held-out test scenario is absent from training (PASS). But variant folds share content with training: 54.7% of test windows have an exact training context and 51.1% an exact (context, target) pair (out/WINDOW_OVERLAP.md). Not a split violation, but it must be reported with every variant-fold result. |
| 1.5 | Variant folds primary; scenario folds descriptive | Done | v1 TEST "Unseen-scenario folds (descriptive)"; v.1 analysis.py docstring. |
| 1.6 | How repeats are formed; not independent | Done | v.1 PROTOCOL.md line 24: seeds and repeats are averaged per attack run; n = 29 runs. 20 evaluation repeats per cell. |
| 1.7 | P1 eligibility rule and exclusions | Done | DATASET.md: 33 of 34 eligible. Run "4" (S4) is excluded because its goal (defence evasion on the firewall) is in an undefended zone (D1.0 scenario table, camlds_real_full_arch/d1_data.py). Run 4 is never a test run. Goal reached = one unengaged goal command in the target zone (goal_steps = 1). |
| 1.8 | Fixed honeypots + six response classes | Writing | Six classes: ordinary, low network, high environment, high persona, credential lure, file lure (ENVIRONMENT_SPEC). |
| 1.9 | Resource constraints per experiment | Done | v1 and adapted baselines: K = 2 high-interaction slots, rotating start t mod 4. Multifront: K = 2, dead-end exposure 0.4, partner capacity 1 (multifront/PROTOCOL.json; tuning PROTOCOL.md line 48). **Report too:** the learned v1 policies never exceed K: `denied_request_share` = 0.000 for all eight arms (v1 TEST Table 5; random 0.031), and budget_off changes nothing (6b). v1 therefore cannot test coordination under a binding budget. |
| 1.10 | Table of environment assumptions (simulated vs measured) | Done | ENVIRONMENT_ASSUMPTIONS.md: recorded vs derived vs simulated, single-attack and three-attack worlds. |

## 2. Prediction evaluation (encoder)

| # | Item | Status | Evidence / what to do |
|---|---|---|---|
| 2.1 | Target defined: multi-label technique set of the next step, window 16 | Done + disclosure | Target = technique set of command t; input = recorded technique sets of commands t−16 … t−1, multi-hot and left-padded (Temarl_Test_v1_L1/command_data.windows). **The input is the ground-truth labels**, so a perfect command → technique labeller is assumed. State this as a limitation. |
| 2.2 | Label construction; threshold chosen on train/val only | Done | Table 1T: threshold 0.3, selected on validation in protocol 1.2, then frozen. `test_used: false` in all 960 encoder records (checked). In the Kuwano/Yu comparison (protocol 1.3), every side chooses per cell on validation micro-F1: EEMARL encoders from (0.1 … 0.5), adapted Yu from (0.02 … 0.5); Kuwano's thresholds were set on validation in November 2026; the fixed 0.3 is a sensitivity there. Note: 125–186 of 320 encoder cells chose a grid edge, mostly 0.5 (REPORT "Thresholds selected on validation"). |
| 2.3 | Micro-F1 primary, with TP/FP/FN definition | Done / Writing | v1 TEST Table 1T. Formula: 2TP / (2TP + FP + FN), pooled over windows and labels. |
| 2.4 | Macro-F1 | Done | Table 1T. Transformer variant macro-F1 0.785. |
| 2.5 | Exact-set accuracy; Hamming loss | Done | out_pc1/ENCODER_EXTRA.md (b3c5a09c9). Variant folds: exact-set 0.835 / 0.856 / 0.858 (Transformer / LSTM / GRU); Hamming 0.005 / 0.004 / 0.004. |
| 2.6 | Micro/macro precision and recall | Done | ENCODER_EXTRA.md. Transformer, variant folds: micro-P 0.863, micro-R 0.889; macro-P 0.801, macro-R 0.797. Scenario-held-out: micro-P 0.158, micro-R 0.135. |
| 2.7 | Per-frequency-band F1; error summary | Done | ENCODER_EXTRA.md. Variant folds, Transformer: rare 0.767, mid 0.860, frequent 0.968. Scenario-held-out: rare 0.035, mid 0.017, frequent 0.364. Bands exclude labels with zero training positives (counted in 8.7). |
| 2.8 | Variant vs scenario reported separately | Done + caveat | Table 1T: variant 0.876 (Transformer) / 0.889 (LSTM) / 0.888 (GRU); scenario-held-out 0.145 / 0.150 / 0.138. **Simple baselines:** repeat_previous (previous command's technique set; frozen in protocol 1.3 before opening) scores 0.393 on scenario folds vs encoders 0.107–0.116, and 0.370 vs 0.861–0.866 on variant folds (KUWANO REPORT, mean over folds). A count-based lookup (post hoc, out/WINDOW_OVERLAP.md) scores 0.823 on variant folds and 0.226 on scenario folds. On a held-out scenario both beat every encoder. Seen vs unseen context (ENCODER_EXTRA.md, variant folds): when the exact 16-step history is in training (432 windows), the encoders score 0.908–0.926, no better than the lookup (0.927). When it is not (358 windows), they score 0.817–0.821 against the lookup's 0.636 (+0.18). The real encoder gain is on unseen histories within a known scenario. |
| 2.9 | Uncertainty at the right unit | Partial | Table 1T: mean [min, max] over 10 training seeds, windows pooled per seed. This covers training randomness only; there is no interval over attack runs. Write that, or add a run-level bootstrap on PC 1. |
| 2.10 | Comparison with adapted Kuwano / Yu | Done | KUWANO/OPENED/REPORT.md (a840bee5f), both labelled "adapted". Variant folds, micro-F1 (mean over folds): encoders 0.861–0.866; adapted Yu 0.733–0.782; adapted Kuwano K-A-val 0.196. Scenario folds: encoders 0.107–0.116; Yu 0.080–0.084; K-A-val 0.147; repeat_previous 0.393 (descriptive). |
| 2.11 | No head-to-head with paper-reported scores | Writing | Put paper-reported scores (if used) in a separate table with "different dataset/task; not comparable". |
| 2.12 | Disclose that the encoder test was already opened | Writing | "Opened once on 2026-12-17." The extra metrics are a re-analysis of the same outputs, not fresh evidence. |
| 2.13 | Correct/failed examples with error categories | Done | ENCODER_EXTRA.md (Transformer, seed 0, variant folds, 790 windows): exact 657; extra labels 36; missed 22; wrong set 53; missed a label never in training 22. Example: at window 12 of racecondition runs, 14 discovery techniques are predicted for a single T1059 step. "Long-range dependency" was not analysed. |
| 2.14 | No future, goal or hidden state, and no test-fitted threshold, in the input | Done + disclosure | Window = commands [t−16, t) → target command t (checked in command_data.windows). Threshold frozen; test_used false. The input uses recorded labels (see 2.1). |
| 2.15 | Exact-set / unseen-scenario F1 from the saved outputs only | Done | Both come from the sealed logits (Table 1T `encoder_test_results`). The PC 1 script also checks that its micro-F1 equals Table 1T. |

## 3. Deception / RL core

| # | Item | Status | Evidence / what to do |
|---|---|---|---|
| 3.1 | E1 definition and unit | Done / Writing | v1: engaged commands per attack episode (METRIC_SPEC). Multifront/CONF: per stream. State the unit in every table caption. |
| 3.2 | P1 definition | Done / Writing | Share of eligible episodes/streams that never reach the goal: one unengaged goal command in the target zone reaches it (goal_steps = 1). Not a per-command success rate. |
| 3.3 | Depth definition | Done | Distinct engaged ATT&CK techniques per stream (CONF; v1 Table 5b). |
| 3.4 | Exposure, joint protection, denial, capacity block, cost | Done | CONF columns; multifront metric code keeps denial_rate (K budget) separate from capacity_blocks (partner capacity). |
| 3.5 | Cost denominator stated | Done / Writing | v1: normalised cost. F7: normalised cost for every method. CONF: cost_per_engaged and cost_per_bundle. Never put these in one column (see 13.3). |
| 3.6 | Mean ± CI over ≥ 5 seeds + paired differences | Done | v1: 10 seeds, paired bootstrap over 29 runs. CONF: 10 seeds × 5 folds, paired by seed. |
| 3.7 | Learning curves vs env steps, with seed spread | Done (v1 arms) | out/LEARNING_CURVES.md + learning_curves.png: validation E1 and P1 at 10 checkpoints, mean ± SD over seeds. Greedy (argmax) actions (marl/evaluate.py), 20 repeats. Tuning-study curves exist in every cell's result.json (`curve`) but are not plotted. Optional. |
| 3.8 | Sample efficiency at the frozen budget | Done | COMPUTE.md: v1 = 1,998,848 env steps (488 updates). CONF = 696,320 joint ticks (170 updates × 64 bundles × 64 ticks). Evaluation draw counts are in each report. |
| 3.9 | Checkpoint rule frozen before confirmation | Done | v1: highest validation E1, then eligible P1, then earliest (v.1 PROTOCOL; freeze 2026-12-12). CONF: multifront's rule (10 checks on 120 select bundles; per-stream E1, then P1, earliest), frozen in tuning PROTOCOL.md line 84 (46ed0611c) before the confirmation runs. |
| 3.10 | Absolute + paired for MAPPO_CF vs strict IPPO; decisive vs descriptive folds | Done | CONF: decisive folds MF1, MF3, MF4; all five folds descriptive; absolute table + contrasts. |
| 3.11 | Frozen outcomes stated accurately | Done | CONF: **P1 PASS, depth PASS, E1 FAIL, cost_per_engaged FAIL.** |
| 3.12 | Attribution arms; no central-critic claim for P1 | Done / Writing | CONF F2: depth needs the central critic (+0.604, PASS). P1 central critic FAIL (+0.0169); P1 credit PASS (+0.0406). So **the P1 gain is about the credit rule, not MAPPO over IPPO.** |
| 3.13 | Simple / fixed / random baselines | Done | v1 Table 6g (F6, every arm vs random and best_fixed) and Table 2 references (none, random, best_fixed, greedy, planner, two clairvoyant upper references); CONF references (null, 5 fixed responses, random, best_fixed). Prediction: repeat_previous and label_prior (KUWANO report). |
| 3.14 | Primary vs sensitivity settings separate | Done | CONF: one_high_slot, no_dead_end_risk and staggered_starts are descriptive sections, frozen in PROTOCOL.md before running. |
| 3.15 | Multifront setting stated; not mixed with v1 | Writing | Three simultaneous attacks, one per target zone, K = 2. Its training reward adds **−5 for each eligible attack that reaches its goal** and a cost ramp (tuning PROTOCOL.md §3); v1 has neither. Always in its own table. |

## 4. Comparison with existing work

| # | Item | Status | Evidence / what to do |
|---|---|---|---|
| 4.1 | At least three published methods, with relevance | Done | Prediction: Kuwano, Yu. Deception: Lin, DRD-PPO, ASD-TGXAI 2.0, D3O-IIoT 2.1. |
| 4.2 | Labelled "adapted" | Done / Writing | Every one is adapted (reimplemented in the EEMARL common environment); none is a reproduction. |
| 4.3 | Prediction vs deception families not merged | Done | KUWANO report vs F7 report. |
| 4.4 | Adapted values vs papers' own values separated | Missing (writing) | If paper values are quoted, use a separate table headed "as reported by the authors; different data/metric". |
| 4.5 | Paper-native results not comparable | Writing | One sentence under that table. |
| 4.6 | Environment, reward mapping, budget, version caveats | Done | EEMARL Comparison/README.md + ADDENDUM_1.1_COMPARATORS.md + v.1 COMPARATORS.md. D3O: **v2.1 is the comparison version** (F7 METHOD_MODULES uses `adapted_d3o.d3o_v2_1`; cells 733a2f8cf). v2.0 is validation history only. |
| 4.7 | Multifront beside the baselines only as descriptive | Writing | Different concurrency and cost denominator. Keep separate. |
| 4.8 | Matched comparisons within EEMARL | Done | v1: same folds, seeds, draws, budget. CONF: equal tuning budget (12 configs per arm), same seeds and bundles. |
| 4.9 | Simple strong baselines | Done | See 3.13. v1 TEST 6a (F4, Holm): dynamic − best_fixed E1 +1.21 [−0.12, 2.49], P1 −0.085 [−0.169, −0.001], Holm p 0.147 both, "no difference shown". The P1 point estimate and the scenario-balanced E1 (−0.49) favour the fixed response. Prediction: repeat_previous beats every encoder on scenario-held-out folds (2.8). |
| 4.9a | Learner labels in F7 and v1 | Writing | F7 and v1 "MAPPO" = the original v1 MAPPO (central critic, **no counterfactual credit**). v1 "IPPO" = **parameter-shared IPPO**: one actor shared by the four agents (with an agent ID) plus a local critic (EEMARL v.1/eemarl/marl/trainer.py:24). It is not the fully independent strict IPPO. MAPPO_CF and strict IPPO appear only in multifront and the tuning-study confirmation (CONF). Never caption F7 or v1 as "MAPPO_CF vs strict IPPO". |
| 4.10 | No "beats all papers" | Writing | Use F7's verdicts per contrast (15 of 24 contrasts "difference shown"). |

## 5. Ablation and sensitivity

| # | Item | Status | Evidence / what to do |
|---|---|---|---|
| 5.1 | One component at a time | Done (for the components tested) | History (6d), learner (6e), encoder (6f), gated fusion vs concat (supporting), central critic and credit (CONF F2), K budget and lure knockouts (6b), history_zero / history_shuffled (6c). Communication: the multifront "silent" arm. Reward shaping: goal-loss pilots, development only. |
| 5.2 | Control / change / held constant stated before results | Done | Families declared in v.1 PROTOCOL.md and tuning PROTOCOL.md before opening. |
| 5.3 | Paired E1, P1, depth, exposure, cost | Partial | CONF gives all of them. v1 Tables 6d–6f give E1 and P1 only; v1 Table 5a gives levels of the others. Add one sentence. |
| 5.4 | Ablation table: strict IPPO C00, IPPO_CF, MAPPO_CF C10, MAPPO_CF C00 | Done | CONF descriptive primary table and contrasts. |
| 5.5 | P1/depth over strict IPPO; only depth attributed to the critic | Done / Writing | See 3.12. |
| 5.6 | HP search space, budget, selection, freeze point | Done | tuning PROTOCOL.md lines 146–212: 12 configs, stages A/B, selection on validation, freeze 46ed0611c; stages A+B results 00fef3fb0. v1 hyperparameters are the D1.0 values (marl/trainer.py:50), not tuned in this study. Say so. |
| 5.7 | C00/C10 not called the "same config" | Done / Writing | Tuned: strict_IPPO C00, MAPPO_CF C10, IPPO_CF C10. Say "equal tuning budget, different selected configs". |
| 5.8 | Sensitivity shown separately | Done | CONF sections. |
| 5.9 | Cost/protection trade-off | Done / Writing | MAPPO_CF C10 vs strict IPPO: P1 +0.058, depth +1.88, but cost per engaged +0.112 (FAIL) and E1 not shown. Figure: out/perf_vs_cost.png. |

## 6. Statistical validation

| # | Item | Status | Evidence / what to do |
|---|---|---|---|
| 6.1 | Unit, resampling, CI, test | Done | v1: attack run, paired bootstrap 10,000 (seed 20261103), paired Wilcoxon (v.1 analysis.py). CONF: mean of fold means, interval over seeds paired by seed (multifront `analysis.paired`). |
| 6.2 | Effect, interval, p, correction, direction | Done | v1 Tables 6a–6g; CONF. |
| 6.3 | Frozen Holm family | Done | v1: Holm within each of the 6 families. CONF: Holm over the 4 endpoints; F2 over the 2 attribution contrasts. |
| 6.4 | Per-fold / per-seed direction | Done | CONF "By fold". v1 "Robustness" table: per seed and per scenario. |
| 6.5 | All four pass conditions kept | Done | CONF lists all four for each endpoint. |
| 6.6 | "Not shown" when a criterion fails | Done | CONF uses "not decided (this endpoint failed)"; v1 uses "no difference shown". |
| 6.7 | No significance for descriptive results | Writing | Sensitivity, scenario-held-out and F7-adjacent descriptive tables get no p-values in the text. |
| 6.8 | Intervals cover training randomness only | Done / Writing | CONF line 3 says so. Write it again under the v1 tables (bootstrap over 29 reused runs, not over the population of attacks). |
| 6.9 | Repeats and command rows not independent | Done | v.1 PROTOCOL.md line 24. |

## 7. Efficiency

| # | Item | Status | Evidence / what to do |
|---|---|---|---|
| 7.1 | Hardware and stack | Done | COMPUTE.md / RUN_STACK.json: RTX 4080 SUPER, CUDA 12.4, cuDNN 90100, torch 2.4.1+cu124, Python 3.12.3, Windows 11, deterministic algorithms on, torch threads 1. |
| 7.2 | Wall-clock per cell and total; encoder time separately | Partial | Per cell: COMPUTE.md (history arms 324–336 s median). Summed cell time: 17–30 h per arm, 237 h for all 2,880 cells. This is **not GPU occupancy**: the whole study took at most about 5.4 days (2026-12-12 11:46 → 2026-12-17 20:33), so cells ran concurrently; the worker count was not recorded. **Encoder training time: not recorded.** |
| 7.3 | Inference latency and throughput | Missing | Not measured. Either write "not measured" or add a small timing script on PC 1 (batch 1 and 64, CPU and GPU). |
| 7.4 | Parameters and checkpoint sizes | Partial | Parameters: encoders 77,713 / 77,793 / 77,920; actor 23,622; critic MAPPO 42,249 vs IPPO 37,699 (central critic +4,550). Checkpoint SHA-256 hashes are recorded; sizes are not. PC 1 command below. |
| 7.5 | Peak GPU memory, host RAM | N/A, "not measured" | Write "not measured". |
| 7.6 | Performance-vs-cost plot, one cost definition | Done | out/perf_vs_cost.png (CONF primary setting, cost per engaged). |
| 7.7 | Simulator cost ≠ compute cost | Writing | Cost = abstract defence-resource score, not money. |
| 7.8 | No efficiency win for MAPPO_CF | Done / Writing | CONF cost_per_engaged FAIL (+0.112). |

## 8. Robustness and generalisation

| # | Item | Status | Evidence / what to do |
|---|---|---|---|
| 8.1 | Variant vs scenario folds; what each shows | Done / Writing | Variant = a new variant of a known scenario, trained only on its sibling variants; about half of the test windows repeat training windows (1.4). Scenario = a whole scenario held out inside CAM-LDS (3 scenarios, descriptive). Neither tests unseen attack families. |
| 8.2 | Stress tests already run | Done | CONF sensitivity (one slot, no dead-end risk, staggered starts). D1.0 sensitivity (efficacy 0.5 / 0.75, execution, mean, random_walk, reward) is for the **earlier D1.0 architecture**; label it so or leave it out. The "fog" runs in casinolimit_real_full_arch are an older architecture: do not report them as EEMARL. |
| 8.3 | Degradation from primary for both learners | Partial | The CONF numbers allow it (e.g. one_high_slot: strict IPPO E1 9.88 → 7.78, MAPPO_CF 10.44 → 7.63). Add a small "change from primary" table; it is arithmetic only. |
| 8.3a | Unseen-scenario check (three-attack world) | Done (descriptive) | tuning_study/results/unseen/UNSEEN.md (57752dd13): S4 and S5 inserted as attacks the policy never saw; the encoders did see their commands. One recorded run each; decides nothing. |
| 8.4 | Missing / noisy history tests | Done | v1 Table 6c: history_zero and history_shuffled per arm (frozen definitions, descriptive). |
| 8.5 | Training-data fraction curves | N/A, future work | Not run. Say so. |
| 8.6 | No cross-dataset generalisation claim | Done / Writing | CasinoLimit transfer reuses the CAM-LDS-tuned configurations (C00/C10) but trains new encoders and policies on CasinoLimit. Nothing trained on CAM-LDS is evaluated on CasinoLimit. Call it "second dataset", not cross-dataset transfer of a trained model. |
| 8.7 | Labels absent from training | Done | ENCODER_EXTRA.md: variant folds 30 / 1,158 test positives (2.6%) never in training; scenario-held-out 196 / 437 (**44.9%**). So even perfect prediction of every seen label caps micro-recall at 0.55 on scenario folds. Observed 0.135, and F1 on frequent labels is only 0.36. Absent labels explain part of the 0.145, not all of it. |

## 9. Interpretability and error analysis

| # | Item | Status | Evidence / what to do |
|---|---|---|---|
| 9.1 | Interpretable figure | Done | out/gate_by_zone.png: history weight 1 − g per zone, bars from zero. Variant folds about 0.15. Scenario folds about 0.08, the same weight the NoHistory arms give an all-zero input (descriptive). |
| 9.2 | Gate plot is descriptive, not causal | Done | Stated in the figure title and FIGURES.md; the causal checks are 6c history_zero / history_shuffled. |
| 9.3 | Encoder correct/failed cases | Done | See 2.13 (ENCODER_EXTRA.md Examples). |
| 9.4 | Example defence episodes (response, after K, engagement, exposure, goal, cost) | Missing | Needs v1 traces (.npz, PC 1 only). A trace-dump script can be written on request. |
| 9.5 | RL failures grouped by type | Partial | Recorded: learned v1 policies have zero K denials (Table 5). The earlier P1 failure grouping (2026-12-22) used uncommitted scratch scripts on one development seed, so **its numbers must not be cited**. A committed grouping on v1 test traces needs PC 1 (trace script on request). |
| 9.6 | Counterfactual replay only as a diagnostic | Writing | 6c and the mission "alternative-response" numbers are counterfactual diagnostics, not proof that training reaches them. |
| 9.7 | Mission environment kept separate | Done / Writing | CasinoLimit mission: use **v1.2.1 corrected** (0a423c0a6; fold-local validation selection, all 96 attackers, full replay verification PASS on both splits). v1.2 is superseded. It is rule-frontier evidence. It has no trained-policy evidence: v1.1 learning was development only and its held-out set is unopened. Label it **exploratory extension**. |
| 9.8 | Causes vs correlation | Writing | Phrase the 9.5 groups as "associated with". |

## 10. Calibration, subgroups, deployment

| # | Item | Status | Evidence / what to do |
|---|---|---|---|
| 10.1 | Calibration (ECE / Brier) | Done | ENCODER_EXTRA.md (aabd4b0eb). The pooled Brier/ECE (variant 0.003 / 0.001–0.002; scenario about 0.02) are dominated by easy negatives. On the positive entries (the true techniques), variant folds: mean probability 0.85, Brier on positives 0.11, ECE on candidate entries (q ≥ 0.1) 0.04–0.06, classwise ECE max 0.03. Calibrated well; the sparse middle bins are overconfident (q 0.55 → 27% positive). Scenario-held-out: mean probability on true techniques 0.12–0.13, Brier on positives 0.86, ECE on candidates 0.43–0.48. Predictions with q ≥ 0.9 are right only 25% of the time (Transformer reliability table), and T1219 gets q 0.001 at a 12% positive rate. **On held-out scenarios the encoder is confidently wrong;** the small pooled ECE hid this. Descriptive re-analysis of the opened test. |
| 10.2 | Demographic subgroups | N/A | CAM-LDS attack traces carry no gender, age, region or language attributes. The per-scenario breakdown in v1 TEST is the only relevant subgroup. |
| 10.3 | Edge / quantisation / deployment | N/A, future work | No deployment target is defined. |
| 10.4 | Simulation is not a deployment test | Writing | Limitations section. |

## 11. Reproducibility

| # | Item | Status | Evidence / what to do |
|---|---|---|---|
| 11.1 | Provenance and licence | Done | EEMARL v.1/camlds_real/PROVENANCE.md: Zenodo 10.5281/zenodo.18390561 (a newer version deliberately not used); data CC BY 4.0; label code GPL-3.0. |
| 11.2 | Splits, seeds, budgets, HPs, rewards, draw IDs | Done | fold_manifest.csv; v.1 PROTOCOL / ENVIRONMENT_SPEC / METRIC_SPEC; tuning configs.json; each result.json `config`, `hp` and seed. |
| 11.3 | Commit hashes | Done | SOURCE_MAP.md; each result.json `code` / `frozen_sha256`. |
| 11.4 | Versions, hardware, determinism | Done | RUN_STACK.json, CONFIRM_HOST.json. |
| 11.5 | All planned cells complete | Done | v1 open_test refuses unless every cell exists. D3O 2.1 VERIFY PASS (5,120 files hashed). F7 dry-run replayed 3,840 traces before opening. |
| 11.6 | Tables recomputed from raw cells | Partial | The open-test reports are generated from raw traces by code. The PC 1 script re-checks Table 1T micro-F1 from the logits. A full independent re-run of v1 analysis on PC 1 is possible (`report.open_test` writes the same files); not done separately. |
| 11.7 | Weights and hashes preserved; location documented | Partial | SHA-256 is recorded for every checkpoint. The .pt files, traces and sealed logits are **on PC 1 only (DESKTOP-GPO5752), gitignored, with no backup**: EEMARL v.1/results_standalone/ and the results/ folders of multifront, tuning_study, casinolimit_transfer and casinolimit_costweight. The listing command is in REPRODUCE.md. The P1 pilots ran on DESKTOP-JV86IM7 (development only). |
| 11.8 | Code and artifacts available | Done | GitHub repo roy601/TEMARL; data under CC BY 4.0. |
| 11.9 | "How to reproduce" commands + expected output | Done | REPRODUCE.md. Expected outputs were checked on 2026-12-25 (build_evidence, figures, comparison status 4×320/320, confirmation VERIFY PASS, mission fixed-report VERIFY PASS). The multifront verify and encoder metrics need PC 1. |
| 11.10 | Figure/table → source → command → commit | Done | SOURCE_MAP.md. |

## 12. Results-section order (recommended layout and its sources)

| § | Content | Source |
|---|---|---|
| 12.1 | Dataset, splits, simulator, metrics | out/DATASET.md, FOLD_MANIFEST.md, ENVIRONMENT_SPEC, METRIC_SPEC, assumptions table (1.10) |
| 12.2 | Prediction | Table 1T + out_pc1/ENCODER_EXTRA.md + KUWANO report |
| 12.3 | Main deception | v1 TEST Table 2/5 (8 arms, single attack) → CONF (MAPPO_CF vs strict IPPO, multifront), each in its own table |
| 12.4 | Ablations | v1 6d–6f, gated vs concat, 6b/6c; CONF F2 + C00/C10 |
| 12.5 | Adapted papers | KUWANO (prediction), F7 (deception), separate |
| 12.6 | Robustness | CONF sensitivity + change-from-primary table; v1 per-seed/per-scenario; scenario-held-out (descriptive) |
| 12.7 | Efficiency | COMPUTE.md, perf_vs_cost.png; "not measured" items |
| 12.8 | Errors and interpretability | gate_by_zone.png, encoder examples, WINDOW_OVERLAP.md; a P1 failure grouping only after a committed analysis |
| 12.9 | Limitations and claim boundary | Section 13 below |

## 13. Examiner-readiness gate

| # | Item | Status | Note |
|---|---|---|---|
| 13.1 | Every table: question, unit, ↑/↓, n, split, uncertainty | Writing | Checked when writing; the source files carry the unit and n. |
| 13.2 | Every claim points to a file | Done | SOURCE_MAP.md. |
| 13.3 | No incompatible cost denominators in one table | Writing | v1/F7 normalised cost ≠ CONF cost per engaged ≠ cost per bundle. Never one sortable column. |
| 13.4 | No unrecorded number | Writing | Write "not recorded" for: encoder training time, latency, memory, checkpoint sizes (until measured), data-fraction curves. |
| 13.5 | Broad phrases only if supported | Writing | Not supported: "all CAM-LDS scenarios" (v1 never tests S4, S5, S7), "predicts techniques from raw commands" (input = recorded labels), "unseen attacks", "MAPPO beats IPPO" (plain MAPPO lost in v1 6e; in CONF the P1 gain is credit-based), "real-world protection", "generalises across datasets". Supported: "on CAM-LDS variant folds…", "MAPPO with counterfactual credit improves depth and P1 over strict IPPO under equal tuning". |
| 13.6 | Conclusion has positive and negative findings | Writing | Positive: history helps E1 (v1 6d, +1.03, Holm 0.0008); MAPPO_CF > strict IPPO on depth and P1 (P1 via the credit rule). Negative: E1 and cost failed in CONF; plain MAPPO < IPPO in v1 (6e); the Transformer is worse than LSTM on E1 and P1 and worse than GRU on P1 (6f); dynamic is not shown better than best_fixed (6a, P1 point estimate favours fixed); scenario-held-out F1 0.145, below repeat_previous (0.393) and a count-based lookup (0.226); CasinoLimit transfer E1 FAIL. |
| 13.7 | A second person can reproduce | Partial | Blocked by 11.7 (PC 1-only artifacts, no backup). Commands and expected outputs: REPRODUCE.md. |

## Known items (end of checklist)

| Item | Status |
|---|---|
| Exact-set and unseen-scenario F1 from saved outputs | **Resolved.** Both are in Table 1T, computed from the sealed logits. The PC 1 script re-checks micro-F1 = Table 1T. |
| D3O-IIoT v2.1 used in the final report | **Resolved.** F7 uses `d3o_v2_1` (cells 733a2f8cf). Mention v2.0 only as superseded validation. |
| MAPPO confirmation labelled MAPPO_CF, primary setting, 5 folds, seeds 10–19, decisive folds separate | **Resolved in the file** (CONF). Keep the label when copying. |
| No common cost column for EEMARL and baselines | **Writing rule.** F7 already uses normalised cost for every method in one setting; CONF cost is a different denominator. |
| Mission environment: core or exploratory? | **Recommendation: exploratory extension.** It has rule-frontier evidence only (validation-fixed rules, test attackers opened); no trained policy passed. Your decision. |
| Measured efficiency and learning curves | Learning curves **done** (out/learning_curves.png). Compute and parameters **done**. Latency, memory, encoder time and checkpoint size **not measured**; write that, or measure on PC 1. |

## PC 1 commands (from the repo root `C:\Users\user5\TEMARL`)

```powershell
git pull --no-rebase --no-edit
.\thesis_env\Scripts\python.exe THESIS_EVIDENCE\pc1_encoder_metrics.py
# expected: "spec_d1 ... PASS", then "micro-F1 equals Table 1T for every encoder and family: PASS", then "wrote ...ENCODER_EXTRA.md"

# checkpoint sizes (7.4), mean size per kind:
Get-ChildItem "EEMARL v.1\results_standalone" -Recurse -Filter *.pt | Group-Object { $_.Name } | ForEach-Object { "{0}: {1} files, mean {2:N0} bytes" -f $_.Name, $_.Count, ($_.Group | Measure-Object Length -Average).Average }
```

After the 2026-12-25 review, run the script once more: it adds the seen / unseen-context section; all earlier numbers stay identical. Send back THESIS_EVIDENCE\out_pc1\ENCODER_EXTRA.md and encoder_extra.json, or push them when asked. If the Table 1T check prints FAIL, stop and report it; do not use the numbers.
