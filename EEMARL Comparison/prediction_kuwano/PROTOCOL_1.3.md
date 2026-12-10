# Idea 01 protocol 1.3: EEMARL's encoders vs adapted Kuwano and adapted Yu 2022

**Status: DRAFT, declared 2026-12-10.** No test number of either side of this comparison has been computed.
Only the user freezes it (`python run_comparison.py kuwano-freeze --approved-on YYYY-MM-DD`). The freeze records the
SHA-256 of this file, `kuwano_eemarl.py`, `prediction_yu/yu.py` and `tests/test_kuwano_eemarl.py`. After the freeze, any change needs a new
version.

**Amends:** Idea 01 protocols 1.0 (frozen 2026-11-03), 1.1 and 1.2 (`idea01_kuwano/`). Anything not listed under
"What changes" is unchanged from them.

## 1. Why a new version

- EEMARL's `PROTOCOL.md` says: "Protocol 1.2 checkpoints and their Stage 1 test scores are not used and are not
  reported for these encoders." EEMARL trained its own encoders on 2026-12-08 under the protocol 1.2 rule and
  sealed their test logits unread.
- So protocol 1.2's Stage 2 (Kuwano against the protocol 1.2 encoders) does not describe EEMARL.
- This version replaces only "our model". Protocol 1.2's Stage 2 with the old encoders is not run here.

## 2. What changes

| Item | Protocols 1.0-1.2 | Protocol 1.3 |
|---|---|---|
| Our model | the protocol 1.2 encoders (`camlds_encoder/out/variants`) | EEMARL's encoders: `allpos` Transformer (primary), `gru_allpos` and `lstm_allpos`. 32 folds x seeds 0-9 = 960, in `EEMARL v.1/results_standalone/encoders`. Test logits sealed by `eemarl/encoders/sealed.py` |
| Where it runs | - | the PC that holds EEMARL's results |
| When the test opens | Stage 2, after Stage 1 | once, only after (a) this version is frozen and (b) EEMARL's own `run_eemarl.py open-test`, which opens the encoders' Table 1T |

## 3. What does not change

**Kuwano.**
- Kuwano is represented by the predictions sealed on 2026-11-03 (`idea01_kuwano/sealed/predictions.jsonl`, LF
  SHA-256 `65f30998…1ccb`, 8,968 lines). They are used as they are; nothing about Kuwano is rerun.
- Conditions:
  - K-A-val is the primary comparator.
  - K-A-pub and K-B-val are also in the Holm family.
  - The full-history conditions and the two context baselines (repeat-previous, label-prior) are descriptive.
- Kuwano's thresholds were selected on validation in November 2026 and are already built into the sealed decisions.

**Task (1.0 Section 4).**
- A prediction point is every test step except a run's first.
- The target is that step's set of parent techniques, over 81 labels. The window is 16 steps.
- Measured on 2026-12-10: every Kuwano point of every condition and fold is EEMARL's test window of the same run,
  position, exec_index and source row, in the same order. That is 790 variant-held-out and 331 scenario-held-out
  points per condition. The code checks this again before any opening.

**Folds.** 29 variant-held-out folds (primary) and 3 scenario-held-out folds (descriptive). These are EEMARL's 32
folds.

**Our threshold (1.0 Section 6.1).**
- Selected per encoder, fold and seed from (0.1, 0.2, 0.3, 0.4, 0.5).
- The rule maximises validation micro-F1; ties go to the smallest value.
- Only validation windows are used, scored by the verified checkpoint. The checkpoint must match its SHA-256 and its
  training identity, and it must reproduce its recorded validation BCE.
- EEMARL itself uses a fixed 0.3 (Table 1T). That is reported as a descriptive sensitivity and is never tested.

**Metrics (1.0 Section 6).**
- The metric code is `metrics_cmd.py` (pinned).
- Micro-F1 per fold is primary. Exact-set accuracy, macro-F1, precision@1 and recall@3/5 are descriptive.
- Kuwano's 0/1 decisions are passed to the metric code at 0.5. Its ranking comes from the sealed top-10, which is
  enough because precision@1 and recall@3/5 need only the top 5.
- Targets come from EEMARL's test target matrix (the one Table 1T uses), built from the same corpus steps
  (`steps.jsonl`, pinned).

**Analysis (1.0 Section 7).**
- For each fold, d_f = encoder micro-F1 (mean over the 10 seeds) minus Kuwano's micro-F1.
- Reported over the 29 folds:
  - the mean of d_f with a 95 % bootstrap CI (10,000 resamples over folds, seed 20261103);
  - a two-sided Wilcoxon signed-rank test.
- The Holm family has five contrasts:
  - Transformer vs K-A-val (primary);
  - Transformer vs K-A-pub;
  - Transformer vs K-B-val;
  - GRU vs K-A-val;
  - LSTM vs K-A-val.
- "Outperforms" is said only if the CI excludes 0 and the Holm p < 0.05. Otherwise the result is "no difference
  shown"; equivalence is never claimed.
- Beside every contrast:
  - the per-scenario means (S1, S3, S6), and whether the sign holds in every scenario (18 of the 29 folds are S1
    variants, so they are not independent);
  - the seed spread per fold: mean, SD, and the share of seeds above K-A-val.
- Scenario-held-out folds are reported per fold with their ceilings and are never tested.
- Ceilings:
  - unseen-label rate: the share of test label instances whose label is absent from the fold's training runs
    (applies to the encoders and K-B);
  - unsupported share: the share whose label no ATT&CK v11 group uses (applies to K-A).
- The statistics code is EEMARL's own (`eemarl.comparisons.analysis`, which uses D1.0's `evaluate_d1`). It has the
  same resamples and seed, and Wilcoxon two-sided with zero_method "wilcox".

## 3a. Adapted Yu 2022 (added 2026-12-10, before any Yu cell was run)

**What it is.**
- Adapted Yu et al. 2022 is the attention seq2seq of *Security and Communication Networks* 2022 (doi
  10.1155/2022/6012232), rebuilt for this task. Components are in `prediction_yu/REGISTER.md`.
- It is trained here on CAM-LDS: 3 units (LSTM, GRU, RNN) x 32 folds x seeds 0-9 = 960 cells. It uses EEMARL's
  training and validation windows and EEMARL's training rule wherever the paper is silent.
- Its code is frozen by the user (`yu-freeze`) before `yu-run`.

**Its threshold.**
- The predicted set is the arg-max technique (the paper's decoding) plus every technique at or above a threshold.
- The threshold is chosen per cell on validation micro-F1 from (0.02, 0.05, 0.1, 0.2, 0.3, 0.5), ties to the
  smallest. The grid differs from ours because a softmax spreads probability over the 81 labels.

**Sealing.** Test probabilities come from the test inputs only. They are written sealed with their SHA-256, and are
read only at this protocol's opening.

**Family Y (separate from the Kuwano family).**
- Three contrasts: EEMARL Transformer, GRU and LSTM, each minus adapted Yu LSTM-seq2seq (the paper's best unit).
- Per-fold micro-F1 is the mean over 10 seeds on both sides, over the 29 variant folds.
- Statistics are the same as above, with Holm over the three. Per-scenario means are shown beside each contrast.

**Descriptive only:**
- Yu GRU and RNN;
- Yu units vs K-A-val;
- the other metrics;
- the scenario-held-out folds.

**Opening.** The opening refuses unless adapted Yu is frozen and all 960 cells are complete and unchanged.

## 4. What is already known (disclosure)

- **Old encoders.** Protocol 1.2 Stage 1 opened the old encoders' test numbers on 2026-11-10. EEMARL's encoders have
  the same architectures and training rule, so the rough test level of our side is not blind.
- **Kuwano.** Kuwano's test numbers have never been computed. Nothing here was chosen after seeing them, and every
  rule above is protocol 1.0's.
- **EEMARL's encoders.** Their own test numbers (Table 1T) are not opened yet.

## 5. Order of work

1. This draft, its code and its tests are committed.
1a. Adapted Yu: the user freezes it (`yu-freeze --approved-on YYYY-MM-DD`) and runs `yu-run` on any PC, then the
    results are committed and pulled on the PC holding EEMARL's results.
2. On the PC holding EEMARL's results, run `python run_comparison.py kuwano-dry-run`. This is validation only. It
   checks:
   - the pinned inputs;
   - the alignment;
   - the 960 sealed encoder files (presence and hashes; they are never read);
   - the thresholds;
   - a pipeline run of the statistics on validation numbers, which is not a result.

   A bug found here is fixed in this draft before the freeze.
3. The user freezes this version (`kuwano-freeze --approved-on YYYY-MM-DD`).
4. EEMARL's own test is opened (`run_eemarl.py open-test`, the user's action).
5. Run `python run_comparison.py kuwano-open-test`, once.
   - It writes `results/KUWANO/OPENED/REPORT.md` and `RESULTS.json`.
   - Every attempt is logged before any work.
   - A retry is allowed only with identical inputs.
   - After the opening, nothing changes.

## 6. Pinned inputs (LF-normalised SHA-256)

| File | SHA-256 |
|---|---|
| `idea01_kuwano/sealed/predictions.jsonl` | `65f309988b61de24e1e3fe74f92079fe4edbbbe7fc2c7bd596b0b64ebfca1ccb` |
| `idea01_kuwano/spec.py` (1.0) | `e35e8cb2cf4ec5ea6ba739eb75cd62effa6f313aef7825b44274e28f4ddf07a0` |
| `idea01_kuwano/PROTOCOL.md` (1.0) | `52a690df0f046c55d4d945efa9c1877ee4f337b236e46b4ca06084f431ba8a49` |
| `idea01_kuwano/PROTOCOL_1.2.md` | `a88b9ed2369db6c76fa80de395f7750dfa4e1ceccea5678601cb09f66f960822` |
| `camlds_real/out/steps.jsonl` (Kuwano's copy) | `2d0886115d8082ef9dba5d2d001cd65f241ef5a84e4c0bf16d173e71fa0bff42` |
| `EEMARL v.1/camlds_real/out/steps.jsonl` (EEMARL's copy) | `2d0886115d8082ef9dba5d2d001cd65f241ef5a84e4c0bf16d173e71fa0bff42` |
| `EEMARL v.1/Temarl_Test_v1_L1/metrics_cmd.py` | `a2aa8aa7bb1e4225981ed9e25c4530c27fc8958528bb2d2b68e7d80dead1ccfa` |

Every encoder cell is checked through EEMARL's own records: the sealed logits SHA-256 and the checkpoint SHA-256.
