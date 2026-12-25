# EEMARL thesis performance-evaluation checklist: item-by-item audit (2026-12-25)

Status values:
- **Done**: the evidence, the metric definition and the result location are all recorded.
- **Partial**: some of the item is recorded; the gap is stated.
- **Missing**: not done yet; the fix is stated.
- **N/A**: does not apply; the reason is given.
- **Writing**: the evidence exists, and the thesis text must state it as written here.

Evidence files are listed in [SOURCE_MAP.md](SOURCE_MAP.md), which gives the file, the commit and the evidence type for each one. The new files are:
- `out/`: generated on the dev PC by `build_evidence.py` and `figures.py`;
- `out_pc1/`: produced on PC 1 by `pc1_encoder_metrics.py`. Not run yet.

Short names used below:
- **v1 TEST** = `EEMARL v.1/results_standalone/OPENED/TEST_REPORT.md` (a840bee5f).
- **CONF** = `EEMARL v2 pilot (exploratory)/tuning_study/results/confirmation/CONFIRMATION.md` (cab062f67).
- **MF** = `EEMARL v2 pilot (exploratory)/multifront/results/SUMMARY.md` (00164984a).
- **F7** = `EEMARL Comparison/results/FAMILY7/OPENED/REPORT.md` (f88ead4b3).

## 0. Scope, claims and evidence lock

| # | Item | Status | Evidence / what to do |
|---|---|---|---|
| 0.1 | Four fixed honeypots; responses adapt | Writing | ENVIRONMENT_SPEC (v.1). Write "four fixed honeypots (DMZ, LAN, User, Admin); the response of each adapts". Never write "adaptive placement". |
| 0.2 | Replayed attacks; engagement, exposure and cost simulated with fixed probabilities | Writing | v.1 PROTOCOL.md line 14: "All constants are declared assumptions". Say this in the method and again in the limitations. |
| 0.3 | Six thesis questions kept separate | Done | Section 12 order below: prediction, deception, history/encoder, MAPPO vs IPPO, credit, adapted papers. |
| 0.4 | File + commit + protocol + evidence type for every table | Done | SOURCE_MAP.md. |
| 0.5 | Frozen protocols unchanged after results | Done | Frozen files untouched; open-test refuses on a freeze mismatch (v.1 `report.open_test`); tuning freeze 46ed0611c. |
| 0.6 | Previously opened data marked honestly | Done (in files) / Writing | CONF line 3: "new seeds give new draws, not new attacks". The encoder test was opened once (2026-12-17). Repeat both facts in the thesis. |
| 0.7 | Scenario folds are not "unseen attack families" | Writing | Use "scenario-held-out folds (whole CAM-LDS scenarios held out within the known dataset)". The validation "unseen" claim was already retracted. |
| 0.8 | No deployment or unseen-family generalisation claim | Writing | See 13.5. |
| 0.9 | MAPPO_CF named distinctly | Writing | Use "MAPPO with counterfactual credit (MAPPO_CF)". Plain MAPPO is the v1 arm, and it lost to IPPO in v1 TEST 6e. |

## 1. Dataset, splits and task

| # | Item | Status | Evidence / what to do |
|---|---|---|---|
| 1.1 | 34 runs / 7 scenarios; unit of split | Done | out/DATASET.md: 34 runs; S1 18, S2 2, S3 6, S4 1, S5 1, S6 5, S7 1; 904 commands; 81 parent techniques. Unit of split = recorded attack run. |
| 1.2 | 32 folds: 29 variant + 3 scenario | Done | out/FOLD_MANIFEST.md. The scenario folds hold out S2, S3 and S6. |
| 1.3 | Fold manifest with run IDs | Done | out/fold_manifest.csv: fold, family, split, run ID, scenario. |
| 1.4 | No leakage across train/val/test | Done | FOLD_MANIFEST.md: leakage check PASS (no run in two splits of a fold). Each scenario-held-out test scenario is absent from its training split: PASS. |
| 1.5 | Variant folds primary; scenario folds descriptive | Done | v1 TEST "Unseen-scenario folds (descriptive)"; v.1 analysis.py docstring. |
| 1.6 | How repeats are formed; not independent | Done | v.1 PROTOCOL.md line 24: seeds and repeats are averaged per attack run; n = 29 runs. 20 evaluation repeats per cell. |
| 1.7 | P1 eligibility rule and exclusions | Done | DATASET.md: 33 of 34 eligible. Run "4" is excluded because its scenario is not defendable or it has no goal command (D1.0 rule, camlds_real_full_arch/env_cmd.py). |
| 1.8 | Fixed honeypots + six response classes | Writing | Six classes: ordinary, low network, high environment, high persona, credential lure, file lure (ENVIRONMENT_SPEC). |
| 1.9 | Resource constraints per experiment | Done | v1 and adapted baselines: K = 2 high-interaction slots, rotating start t mod 4. Multifront: K = 2, dead-end exposure 0.4, partner capacity 1 (multifront/PROTOCOL.json; tuning PROTOCOL.md line 48). **Report this too:** in v1 TEST 6b, budget_off changes E1 and P1 by exactly 0.000 in all 29 runs. In the single-attack v1 world the K budget never binds, so v1 cannot test coordination under a budget. |
| 1.10 | Table of environment assumptions (simulated vs measured) | Missing | Write one compact table from ENVIRONMENT_SPEC. Measured from data: commands, technique labels, scenario. Simulated: engagement probability, exposure, cost, K, lures, dead ends. About 15 minutes of writing. |

## 2. Prediction evaluation (encoder)

| # | Item | Status | Evidence / what to do |
|---|---|---|---|
| 2.1 | Target defined: multi-label technique set of the next step, window 16 | Done | encoder_record.json: window 16, 81 labels; protocol 1.2. |
| 2.2 | Label construction; threshold chosen on train/val only | Done | Frozen threshold 0.3 (protocol 1.2); `test_used: false` in all 960 encoder records (checked). |
| 2.3 | Micro-F1 primary, with TP/FP/FN definition | Done / Writing | v1 TEST Table 1T. Formula: 2TP / (2TP + FP + FN), pooled over windows and labels. |
| 2.4 | Macro-F1 | Done | Table 1T. Transformer variant macro-F1 0.785. |
| 2.5 | Exact-set accuracy; Hamming loss | Done | out_pc1/ENCODER_EXTRA.md (b3c5a09c9). Variant folds: exact-set 0.835 / 0.856 / 0.858 (Transformer / LSTM / GRU); Hamming 0.005 / 0.004 / 0.004. |
| 2.6 | Micro/macro precision and recall | Done | ENCODER_EXTRA.md. Transformer, variant folds: micro-P 0.863, micro-R 0.889; macro-P 0.801, macro-R 0.797. Scenario-held-out: micro-P 0.158, micro-R 0.135. |
| 2.7 | Per-frequency-band F1; error summary | Done | ENCODER_EXTRA.md. Variant folds, Transformer: rare 0.767, mid 0.860, frequent 0.968. Scenario-held-out: rare 0.035, mid 0.017, frequent 0.364. |
| 2.8 | Variant vs scenario reported separately | Done | Table 1T: variant 0.876; scenario-held-out 0.145. |
| 2.9 | Uncertainty at the right unit | Done | Table 1T: mean [min, max] over 10 seeds, pooled windows per seed. Windows are not treated as independent. |
| 2.10 | Comparison with adapted Kuwano / Yu | Done | KUWANO/OPENED/REPORT.md (a840bee5f). Both are labelled "adapted". |
| 2.11 | No head-to-head with paper-reported scores | Writing | Put paper-reported scores (if used) in a separate table with "different dataset/task; not comparable". |
| 2.12 | Disclose that the encoder test was already opened | Writing | "Opened once on 2026-12-17." The extra metrics are a re-analysis of the same outputs, not fresh evidence. |
| 2.13 | Correct/failed examples with error categories | Done | ENCODER_EXTRA.md (Transformer, seed 0, variant folds, 790 windows): exact 657; extra labels 36; missed 22; wrong set 53; missed a label never in training 22. Example: at window 12 of racecondition runs, 14 discovery techniques are predicted for a single T1059 step. "Long-range dependency" was not analysed. |
| 2.14 | No future, goal or hidden state, and no test-fitted threshold, in the input | Done | Window uses past commands only (registry data `windows`); threshold frozen; test_used false. |
| 2.15 | Exact-set / unseen-scenario F1 from the saved outputs only | Done | Both come from the sealed logits (Table 1T `encoder_test_results`). The PC 1 script also checks that its micro-F1 equals Table 1T. |

## 3. Deception / RL core

| # | Item | Status | Evidence / what to do |
|---|---|---|---|
| 3.1 | E1 definition and unit | Done / Writing | v1: engaged commands per attack episode (METRIC_SPEC). Multifront/CONF: per stream. State the unit in every table caption. |
| 3.2 | P1 definition | Done / Writing | Share of eligible episodes/streams that never reach the goal command; not a per-command success rate. |
| 3.3 | Depth definition | Done | Distinct engaged ATT&CK techniques per stream (CONF; v1 Table 5b). |
| 3.4 | Exposure, joint protection, denial, capacity block, cost | Done | CONF columns; multifront metric code keeps denial_rate (K budget) separate from capacity_blocks (partner capacity). |
| 3.5 | Cost denominator stated | Done / Writing | v1: normalised cost. F7: normalised cost for every method. CONF: cost_per_engaged and cost_per_bundle. Never put these in one column (see 13.3). |
| 3.6 | Mean ± CI over ≥ 5 seeds + paired differences | Done | v1: 10 seeds, paired bootstrap over 29 runs. CONF: 10 seeds × 5 folds, paired by seed. |
| 3.7 | Learning curves vs env steps, with seed spread | Done (v1 arms) | out/LEARNING_CURVES.md + learning_curves.png: validation E1 and P1 at 10 checkpoints, mean ± SD over seeds, deterministic evaluation. Tuning-study curves exist in every cell's result.json (`curve`) but are not plotted. Optional. |
| 3.8 | Sample efficiency at the frozen budget | Done | COMPUTE.md: v1 = 1,998,848 env steps (488 updates). CONF = 696,320 joint ticks (170 updates × 64 bundles × 64 ticks). Evaluation draw counts are in each report. |
| 3.9 | Checkpoint rule frozen before confirmation | Done | v1: highest validation E1, then eligible P1, then earliest (v.1 PROTOCOL). CONF: same family of rules, frozen in tuning PROTOCOL.md (46ed0611c) before the confirmation runs. |
| 3.10 | Absolute + paired for MAPPO_CF vs strict IPPO; decisive vs descriptive folds | Done | CONF: decisive folds MF1, MF3, MF4; all five folds descriptive; absolute table + contrasts. |
| 3.11 | Frozen outcomes stated accurately | Done | CONF: **P1 PASS, depth PASS, E1 FAIL, cost_per_engaged FAIL.** |
| 3.12 | Attribution arms; no central-critic claim for P1 | Done / Writing | CONF F2: depth needs the central critic (+0.604, PASS). P1 central critic FAIL (+0.0169); P1 credit PASS (+0.0406). So **the P1 gain is about the credit rule, not MAPPO over IPPO.** |
| 3.13 | Simple / fixed / random baselines | Done | v1 Table 6g; CONF references (null, 5 fixed responses, random, best_fixed). |
| 3.14 | Primary vs sensitivity settings separate | Done | CONF: one_high_slot, no_dead_end_risk and staggered_starts are descriptive sections, frozen in PROTOCOL.md before running. |
| 3.15 | Multifront setting stated; not mixed with v1 | Writing | Three simultaneous attacks, one per target zone, K = 2. Always in its own table. |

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
| 4.9 | Simple strong baselines | Done | See 3.13. In v1 TEST 6a, dynamic − best_fixed is "no difference shown" (E1 +1.21, P1 −0.085). Report it. |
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
| 5.6 | HP search space, budget, selection, freeze point | Done | tuning PROTOCOL.md lines 146–212: 12 configs, stages A/B, selection on validation, freeze 46ed0611c; stages A+B results 00fef3fb0. v1 HPs were fixed defaults, never tuned. Say so. |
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
| 7.2 | Wall-clock per cell and total; encoder time separately | Partial | Per cell and per arm: COMPUTE.md (history arms about 324–336 s median; about 17–30 GPU-h per arm). **Encoder training time is not recorded** (encoder_record.json has updates and stopping data, no seconds). Write "not recorded". |
| 7.3 | Inference latency and throughput | Missing | Not measured. Either write "not measured" or add a small timing script on PC 1 (batch 1 and 64, CPU and GPU). |
| 7.4 | Parameters and checkpoint sizes | Partial | Parameters: encoders 77,713 / 77,793 / 77,920; actor 23,622; critic MAPPO 42,249 vs IPPO 37,699 (central critic +4,550). Checkpoint SHA-256 hashes are recorded; sizes are not. PC 1 command below. |
| 7.5 | Peak GPU memory, host RAM | N/A, "not measured" | Write "not measured". |
| 7.6 | Performance-vs-cost plot, one cost definition | Done | out/perf_vs_cost.png (CONF primary setting, cost per engaged). |
| 7.7 | Simulator cost ≠ compute cost | Writing | Cost = abstract defence-resource score, not money. |
| 7.8 | No efficiency win for MAPPO_CF | Done / Writing | CONF cost_per_engaged FAIL (+0.112). |

## 8. Robustness and generalisation

| # | Item | Status | Evidence / what to do |
|---|---|---|---|
| 8.1 | Variant vs scenario folds; what each shows | Done / Writing | Variant = new variants of known scenarios. Scenario = whole known-dataset scenario held out (3 scenarios, descriptive). |
| 8.2 | Stress tests already run | Done | CONF sensitivity (one slot, no dead-end risk, staggered starts). D1.0 sensitivity (efficacy 0.5 / 0.75, execution, mean, random_walk, reward) is for the **earlier D1.0 architecture**; label it so or leave it out. The "fog" runs in casinolimit_real_full_arch are an older architecture: do not report them as EEMARL. |
| 8.3 | Degradation from primary for both learners | Partial | The CONF numbers allow it (e.g. one_high_slot: strict IPPO E1 9.88 → 7.78, MAPPO_CF 10.44 → 7.63). Add a small "change from primary" table; it is arithmetic only. |
| 8.4 | Missing / noisy history tests | Done | v1 Table 6c: history_zero and history_shuffled per arm (frozen definitions, descriptive). |
| 8.5 | Training-data fraction curves | N/A, future work | Not run. Say so. |
| 8.6 | No cross-dataset generalisation claim | Done / Writing | CasinoLimit runs were trained and evaluated on CasinoLimit; none trains on CAM-LDS and tests on CasinoLimit. Call them "second dataset", not cross-dataset transfer of a trained model. |
| 8.7 | Labels absent from training | Done | ENCODER_EXTRA.md: variant folds 30 / 1,158 test positives (2.6%) never in training; scenario-held-out 196 / 437 (**44.9%**). So even perfect prediction of every seen label caps micro-recall at 0.55 on scenario folds. Observed 0.135, and F1 on frequent labels is only 0.36. Absent labels explain part of the 0.145, not all of it. |

## 9. Interpretability and error analysis

| # | Item | Status | Evidence / what to do |
|---|---|---|---|
| 9.1 | Interpretable figure | Done | out/gate_by_zone.png (Table 7 per zone). History weight (1 − g) is about 0.15 on variant folds and about 0.08 on scenario folds. |
| 9.2 | Gate plot is descriptive, not causal | Done | Stated in the figure title and FIGURES.md; the causal checks are 6c history_zero / history_shuffled. |
| 9.3 | Encoder correct/failed cases | Done | See 2.13 (ENCODER_EXTRA.md Examples). |
| 9.4 | Example defence episodes (response, after K, engagement, exposure, goal, cost) | Missing | Needs v1 traces (.npz, PC 1 only). A trace-dump script can be written on request. |
| 9.5 | RL failures grouped by type | Partial | P1 diagnosis (p1_study, multifront development data): early exposure 51–57%, unlucky draws, wrong response at goal entry. These are development data, not the v1 test. Denied-by-K in v1 = 0 (6b budget_off = 0). The full grouping on v1 test traces needs PC 1. |
| 9.6 | Counterfactual replay only as a diagnostic | Writing | 6c and the mission "alternative-response" numbers are counterfactual diagnostics, not proof that training reaches them. |
| 9.7 | Mission environment kept separate | Done / Writing | CasinoLimit mission: use **v1.2.1 corrected** (0a423c0a6; fold-local validation selection, all 96 attackers, full replay verification PASS on both splits). v1.2 is superseded. It is rule-frontier evidence. It has no trained-policy evidence: v1.1 learning was development only and its held-out set is unopened. Label it **exploratory extension**. |
| 9.8 | Causes vs correlation | Writing | Phrase the 9.5 groups as "associated with". |

## 10. Calibration, subgroups, deployment

| # | Item | Status | Evidence / what to do |
|---|---|---|---|
| 10.1 | Calibration (ECE / Brier) | Done (with caveat) | ENCODER_EXTRA.md. Variant folds: Brier 0.003, ECE 0.001–0.002. Scenario-held-out: Brier and ECE about 0.02. Computed over all 81 labels per window, so easy negatives dominate and the numbers look small. No reliability plot. |
| 10.2 | Demographic subgroups | N/A | CAM-LDS attack traces carry no gender, age, region or language attributes. The per-scenario breakdown in v1 TEST is the only relevant subgroup. |
| 10.3 | Edge / quantisation / deployment | N/A, future work | No deployment target is defined. |
| 10.4 | Simulation is not a deployment test | Writing | Limitations section. |

## 11. Reproducibility

| # | Item | Status | Evidence / what to do |
|---|---|---|---|
| 11.1 | Provenance and licence | Done | EEMARL v.1/camlds_real/PROVENANCE.md: data CC BY 4.0, code GPL-3.0. |
| 11.2 | Splits, seeds, budgets, HPs, rewards, draw IDs | Done | fold_manifest.csv; v.1 PROTOCOL / ENVIRONMENT_SPEC / METRIC_SPEC; tuning configs.json; each result.json `config`, `hp` and seed. |
| 11.3 | Commit hashes | Done | SOURCE_MAP.md; each result.json `code` / `frozen_sha256`. |
| 11.4 | Versions, hardware, determinism | Done | RUN_STACK.json, CONFIRM_HOST.json. |
| 11.5 | All planned cells complete | Done | v1 open_test refuses unless every cell exists. D3O 2.1 VERIFY PASS (5,120 files hashed). F7 dry-run replayed 3,840 traces before opening. |
| 11.6 | Tables recomputed from raw cells | Partial | The open-test reports are generated from raw traces by code. The PC 1 script re-checks Table 1T micro-F1 from the logits. A full independent re-run of v1 analysis on PC 1 is possible (`report.open_test` writes the same files); not done separately. |
| 11.7 | Weights and hashes preserved; location documented | Partial | SHA-256 is recorded for every checkpoint. The .pt files, traces and sealed logits are **on PC 1 only, gitignored, with no backup**. Back them up (external disk or cloud) and write the location in the thesis appendix. |
| 11.8 | Code and artifacts available | Done | GitHub repo roy601/TEMARL; data under CC BY 4.0. |
| 11.9 | "How to reproduce" commands + expected output | Partial | Each study README has commands (v.1, multifront, tuning_study Run-Tuning.ps1, EEMARL Comparison). Collect them into one appendix page. The expected outputs are in this audit (leakage PASS, Table 1T match PASS, VERIFY PASS). |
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
| 12.8 | Errors and interpretability | gate_by_zone.png, encoder examples, P1 diagnosis (dev) |
| 12.9 | Limitations and claim boundary | Section 13 below |

## 13. Examiner-readiness gate

| # | Item | Status | Note |
|---|---|---|---|
| 13.1 | Every table: question, unit, ↑/↓, n, split, uncertainty | Writing | Checked when writing; the source files carry the unit and n. |
| 13.2 | Every claim points to a file | Done | SOURCE_MAP.md. |
| 13.3 | No incompatible cost denominators in one table | Writing | v1/F7 normalised cost ≠ CONF cost per engaged ≠ cost per bundle. Never one sortable column. |
| 13.4 | No unrecorded number | Writing | Write "not recorded" for: encoder training time, latency, memory, checkpoint sizes (until measured), data-fraction curves. |
| 13.5 | Broad phrases only if supported | Writing | Not supported: "unseen attacks", "MAPPO beats IPPO" (plain MAPPO lost in v1 6e; in CONF the P1 gain is credit-based), "real-world protection", "generalises across datasets". Supported: "on CAM-LDS variant folds…", "MAPPO with counterfactual credit improves depth and P1 over strict IPPO under equal tuning". |
| 13.6 | Conclusion has positive and negative findings | Writing | Positive: history helps E1 (v1 6d, +1.03, Holm 0.0008); MAPPO_CF > strict IPPO on depth and P1. Negative: E1 and cost failed in CONF; plain MAPPO < IPPO in v1; Transformer is not better than LSTM/GRU; dynamic vs best_fixed not shown; scenario-held-out F1 0.145; CasinoLimit transfer E1 FAIL. |
| 13.7 | A second person can reproduce | Partial | Blocked by 11.7 (PC 1-only artifacts) and 11.9 (one reproduce page). |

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

Send back THESIS_EVIDENCE\out_pc1\ENCODER_EXTRA.md and encoder_extra.json, or push them when asked. If the Table 1T check prints FAIL, stop and report it; do not use the numbers.
