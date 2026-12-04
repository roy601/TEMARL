# Thesis-level decisions (dated; each records who decided, when and why)

## 2026-11-30: the history encoder is presented as pluggable (three encoders)

- **Decided by:** the supervisor, confirmed in writing to the student on 2026-11-30.
- **Decision:** TEMARL is presented as a history-aware MARL deception framework whose history encoder
  is pluggable: Transformer, GRU and LSTM are all evaluated. The Transformer stays the pre-registered
  primary arm in every frozen protocol; no frozen protocol is changed.
- **Why:** the encoder prediction test (protocol 1.2, opened 2026-11-10) showed no difference between
  the Transformer and GRU or LSTM on CAM-LDS (micro-F1 0.861 / 0.866 / 0.863), and CL 1.0 (opened
  2026-11-13) showed the same on CasinoLimit.
- **What was known when it was decided:** the encoder prediction results on both datasets; the D1.0
  main, D1.1 and D1.0 sensitivity deception results on CAM-LDS (all opened). The CasinoLimit deception
  test (CL-D1.0) was NOT opened.
- **Consequences:**
  - CAM-LDS: "GRU vs no history" and "LSTM vs no history" were not pre-registered; they are reported as
    post-hoc and descriptive, computed from the already-scored cells, nothing rerun.
  - CasinoLimit: an analysis-only addendum to CL-D1.0, frozen BEFORE its test is opened, adds "each
    encoder vs no history" as confirmatory tests on the already-trained cells.

## 2026-11-30: Wang 2020 is not compared (rule D7 kept)

- **Decided by:** the student, 2026-11-30.
- **Decision:** D1.0's rule D7 is kept: Wang 2020's replication failed (not calibrated-replicated), so it
  is reported as "not compared", with that reason. The descriptive arm in
  `deception_comparison/track_a_our_env/wang2020/` is not run.
- **Why:** besides the failed replication, using it in our environment needs invented parts (its decoys
  have no type), the same kind of problem as moving CADO into our environment.
- **Consequence:** deception comparators: Hawkeyes (full system, our environment, both datasets) and CADO
  (exploratory, single-agent, done). H-MARL and CAGE 4 are cyber-defence papers and are not run as
  deception comparisons (reproducibility chapter only).

## 2026-12-03: adapted baselines replace "replicate first" (rule D7 relaxed)

- **Decided by:** the student, 2026-12-03.
- **Decision:** published deception methods enter as **adapted baselines**: each paper's core adaptive
  decision method is reimplemented from its description inside TEMARL's common environment (same datasets,
  folds, observations, capacity, training budget, seeds, test repeats, outcomes E1/P1 and statistics).
  Exact reproduction of a paper's own numbers is no longer required. Missing details are filled with
  TEMARL's declared settings; every kept, borrowed and assumed component is documented per method. Each is
  called "adapted X", never "X reproduced".
- **Methods:** Hawkeyes (gated, ungated; already coded), QMIX (coded), Wang 2020 (coded), and new adapters
  for ASD-TGXAI, Lin et al. 2026, DRD-PPO (Li et al. 2025), D3O-IIoT, and He et al. 2024 (after its full
  text is read). Left out: CADO (becomes greedy; compared separately), Co-ADAM (invalid results),
  Q-Cowrie, Foureye 2.
- **No freeze for this round** (student's decision). Disclosed in any write-up: TEMARL's CAM-LDS test was
  opened on 2026-11-22 and CasinoLimit's on 2026-12-01, before these baselines were run; comparator
  settings are taken from the papers or TEMARL's defaults and are never tuned on test.

## 2026-12-04: adapted Hawkeyes arms; He et al. 2024 not adapted for now

- **Decided by:** the student, 2026-12-04.
- **Hawkeyes:** the main arm is **ungated** (the paper's MARL variant, Scenario 2), with the same information as
  TEMARL's agents and no target-zone knowledge. The **gated** arm (Eq. 5) needs the target zone, which TEMARL is
  never told, so it runs on CAM-LDS only and is reported descriptively, never as the main result. CAM-LDS P1 is
  Hawkeyes' headline outcome. Code: `deception_comparison/adapted/hawkeyes/` v1.0; the draft in
  `track_a_our_env/hawkeyes/` is superseded.
- **He et al. 2024 (IEEE TIFS):** its core is a game against a learning attacker; against replayed attacks
  little of the method would remain. Not adapted unless the full text shows otherwise; cited in related work.

