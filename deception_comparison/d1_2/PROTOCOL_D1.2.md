# Protocol D1.2: TEMARL against published comparators in TEMARL's environment

**Status: DRAFT, 2026-11-30. Becomes FROZEN only when `spec_d12.py --freeze <date>` is run after the
user's explicit "freeze". It must be frozen BEFORE CasinoLimit's test (CL-D1.0) is opened.**

D1.0 (Section 1) assigned "than published deception methods" to a later protocol; D1.1 renumbered it D1.2.
D1.0's rule D7 applies: a comparator enters only after its own replication. Decisions of 2026-11-30
(`THESIS_DECISIONS.md`): Hawkeyes is the deception comparator (two arms); QMIX is a standard MARL
baseline; Wang 2020 is not compared (D7); CADO was compared separately (IDEA03-CADO 1.0); H-MARL and
CAGE 4 are not deception comparators.

## 1. Arms

| Arm | Method | Design |
|---|---|---|
| `hawkeyes_gated` | adapted Hawkeyes (Do Hoang et al., Computer Networks 2026), its main method with the gate (Eq. 5) | `HAWKEYES_DESIGN.md` HA1-HA10 |
| `hawkeyes_ungated` | adapted Hawkeyes without the gate: the paper's own MARL variant (its Scenario 2) | the same, `gated = False` |
| `qmix` | QMIX (Rashid et al., ICML 2018), PyMARL settings | `QMIX_DESIGN.md` QA1-QA7 |

TEMARL's side is **not rerun**: its already-trained, already-sealed main cells are used (CAM-LDS: D1.0
`allpos`/MAPPO, test opened 2026-11-22; CasinoLimit: CL-D1.0 `allpos`/MAPPO, setting lr5e-04_ep10).

## 2. Data, cells and seeds

- **CAM-LDS:** D1.0's 32 folds (frozen order), training seeds 0-9: 3 arms x 32 x 10 = **960 cells**.
- **CasinoLimit:** CL-D1.0's 5 folds, training seeds 0-9: 3 x 5 x 10 = **150 cells**.
- Per cell: training on the fold's training runs only; 2,000,000 environment steps; checkpoint chosen on
  the fold's validation runs (validation randomness 100000 + seed, 20 repeats) by each design's rule;
  test: the fold's test runs, randomness 200000 + seed, 20 repeats (D1.0's and CL-D1.0's units and draws),
  played once at the end of training, sealed (`sealed_test.json`; only its SHA-256 in `result.json`).
- Environment: D1.0's primary setting (proposal reward, recorded movement, efficacy 1) and CL-D1.0's main
  setting (its payoff table), loaded unchanged and checked against their freeze records on every load.

## 3. Analysis (frozen; `evaluate_d12.py`, reusing D1.0's `evaluate_d1` functions unchanged)

- **Unit:** the test run, exactly as D1.0 and CL-D1.0: per unit, the outcome averaged over the 20 repeats,
  then over the 10 training seeds (`evaluate_d1.per_run`). CAM-LDS primary units: the 29 runs of the
  variant-held-out folds (P1 excludes S4, as D1.0); the 3 unseen-scenario folds are descriptive.
  CasinoLimit: the 114 attackers (E1 only: CasinoLimit has no P1).
- **Per comparison:** mean paired difference (TEMARL minus comparator), 95% bootstrap CI (10,000 resamples
  of units, seed 20261103), two-sided Wilcoxon signed-rank; Holm within each family (`evaluate_d1`).
- **Verdict:** "TEMARL outperforms X" if the CI excludes 0 on the positive side and Holm p < 0.05; "X
  outperforms TEMARL" if on the negative side; otherwise "no difference shown".
- **Family C (CAM-LDS, 4 tests):** TEMARL vs `hawkeyes_gated` on P1; TEMARL vs `hawkeyes_ungated` on P1;
  TEMARL vs `qmix` on E1; TEMARL vs `qmix` on P1. (Hawkeyes is a protection method: P1 is its comparison.)
- **Family L (CasinoLimit, 3 tests):** TEMARL vs each of the three arms on E1. Stated with every result:
  Hawkeyes was not designed for engagement, and CasinoLimit offers no protection outcome.
- **Descriptive (no test, no claim):** each arm's means; Hawkeyes vs TEMARL on E1 (CAM-LDS); the unseen-
  scenario folds; Hawkeyes' idle-honeypot share at the kept checkpoint (HA10), primary and unseen folds
  separately. QMIX stores its replay buffer in float16 (QA6).

## 4. Order of work

1. The user approves this file and both designs and says "freeze". `spec_d12.py --freeze <date>` copies
   the files below into `deception_comparison/frozen/d1_2/` and pins them by SHA-256, with the Hawkeyes
   rebuild's code, D1.0's and CL-D1.0's freeze records and the package versions. Every later step runs
   from the frozen copy and refuses if anything changed.
2. `run_d12.py run --world camlds` and `--world casinolimit` (separate processes; PC 1 and PC 2):
   resumable; each cell saves its model, then writes `TEST_STARTED.json` before its first test episode; a
   cell with that marker but no `result.json` stops with an error instead of playing its test again. Failed
   workers are listed in `FAILED_CELLS.txt` and the run exits with code 1.
3. `evaluate_d12.py --validation-dry-run --world <w>` on the PC that holds the models: every saved policy
   must reproduce its recorded validation summary exactly; per-cell fingerprints recorded.
4. `evaluate_d12.py --open-test --world <w>`, **once per world**. It refuses unless every cell exists,
   was trained under this freeze, is unchanged since the dry run, every sealed file matches its SHA-256,
   and **TEMARL's own test is already opened** (CAM-LDS: D1.0, done; CasinoLimit: CL-D1.0, opened first).
   It checks each cell's world, arm, fold, seed and environment setting, and TEMARL's cells (main
   `allpos`/MAPPO, same setting), and the unit counts (29 CAM-LDS runs, 114 CasinoLimit attackers). It
   computes everything, writes the results, then `TEST_OPENED.json` with the results' SHA-256.

Pinned files: this protocol, `run_d12.py`, `evaluate_d12.py`, `spec_d12.py`, `tests/test_d12.py`, and the
comparator code copied with them: `common.py`, `hawkeyes_d12.py`, `qmix_d12.py`, `HAWKEYES_DESIGN.md`,
`QMIX_DESIGN.md`; plus, by hash, `reproductions/hawkeyes2025/run.py` and `hawk_env.py`, D1.0's
`evaluate_d1.py` and `SPEC_D1.json`, and CL-D1.0's `SPEC_CL_D1.json`, `run_cl.py`, `cl_world.py` and
`spec_cl_d1.py` (both freeze records are also checked on every load).

**Versions.** Every frozen version that is run is reported, whatever it shows.

## 5. Known limits (stated with every result)

- CAM-LDS: TEMARL's test results are already known (opened 2026-11-22) while the comparators run; their
  settings are fixed here with no tuning on test. CasinoLimit is the clean test.
- Hawkeyes: partially replicated (1 of 6 Table 3 targets); adapted action space (zone x decoy type);
  it is told the target zone and TEMARL is not; its gate leaves one usable zone in 23 of 32 CAM-LDS folds
  (hence the ungated arm).
- QMIX is not a deception method; it answers whether a different MARL algorithm without the history
  encoder does as well.
