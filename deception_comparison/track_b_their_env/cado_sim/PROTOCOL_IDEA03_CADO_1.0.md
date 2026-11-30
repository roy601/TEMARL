# Protocol IDEA03-CADO 1.0: TEMARL inside CADO's simulator

**Status: DRAFT, 2026-11-30 (revised after an independent code review). Becomes FROZEN only when `spec_cado.py --freeze <date>` is run after the
user's explicit "freeze". At that point no cell has been trained and CADO's evaluation seeds have never
been played by TEMARL.**

## 1. Question

On CADO's own task, episodes and metrics, does TEMARL's history-aware learned policy achieve higher
defensive utility than CADO (Huang et al., Future Internet 2026), whose code we reproduced 208/208?

- **Family P (primary, 1 test):** TEMARL vs CADO, defensive utility.
- **Family R (3 tests):** TEMARL vs Static, Adaptive and Consensus, defensive utility.
- **Family H (1 test):** TEMARL vs NoHistory (h = 0), defensive utility: does the history help here?
- **Descriptive (no test, no claim):** CADO's other Table 2 metrics for every policy; the
  out-of-distribution attacker (`slow_blend`).

## 2. Arms and design

The design decisions are `DESIGN.md` CB1-CB9, frozen with this file. In short:

- **Arms:** TEMARL (frozen alert-history encoder + PPO) and NoHistory (the same PPO with h = 0), for
  training seeds 0-9: **20 cells**.
- **Budget:** 2,000,000 simulated alerts per cell; the checkpoint with the best mean validation utility
  (seeds 100-129, all 12 scenario-attacker pairs) at 10 evenly spaced points.
- **CADO's side, unchanged:** the authors' `run_experiments.py` (SHA-256 checked against their
  manifest); its 4 policies are scored on the same episodes by the same `evaluate_episode`.

## 3. Test (sealed until the single opening)

- **Episodes:** CADO's Table 2 episodes: seeds 0-29 x 3 scenarios x 4 attackers (360), plus the
  out-of-distribution block: seeds 0-29 x 3 scenarios x `slow_blend` (90).
- Each cell plays them once, greedily, at the end of its training; the metrics go into
  `sealed_test.json`, and only its SHA-256 goes into `result.json`. Nobody reads them before the opening.

## 4. Analysis (frozen; `evaluate_cado.py`)

- **Unit:** CADO's seed (30 units). A unit's value = the mean over its 12 episodes; for TEMARL and
  NoHistory, also averaged over the 10 training seeds.
- **Per comparison:** mean paired difference over the 30 units, 95% bootstrap CI (10,000 resamples of
  units, seed 20261103), two-sided Wilcoxon signed-rank test; Holm correction within each family.
- **Verdict:** "TEMARL outperforms X" if the CI is above 0 and Holm p < 0.05; "X outperforms TEMARL" if
  the CI is below 0 and Holm p < 0.05; otherwise "no difference shown".
- **Descriptive:** per policy, the mean and 95% bootstrap CI of utility, redirection precision,
  engagement rate, benign false redirect rate, unsafe action rate and normalised cost (CADO's Table 2
  metrics); and the out-of-distribution block (utility, unsafe action rate, benign false redirect rate).

## 5. Order of work

1. The user approves `DESIGN.md` and this file and says "freeze". `spec_cado.py --freeze <date>`, run in
   the draft folder, **copies** the files below into `deception_comparison/frozen/idea03_cado_1.0/` and
   writes `SPEC_CADO.json` there: their SHA-256, the authors' two simulator files (also checked against
   the authors' own `SHA256SUMS.txt`), the Python, NumPy, SciPy, pandas and PyTorch versions, and the
   draft's git commit. The draft folder stays editable; **every step below runs from the frozen copy**,
   and its check fails if any pinned file, the file list or a version changes.
2. `run_cado.py run` trains the 20 cells (it refuses unless the check passes); test outputs sealed. A cell
   that was interrupted after playing the test episodes stops with an error instead of playing them again.
3. `evaluate_cado.py --validation-dry-run`: every cell's saved policy must reproduce its validation
   utility exactly; the dry run records each cell's file fingerprints.
4. `evaluate_cado.py --open-test`, **once**. It refuses unless all 20 cells exist, each was trained
   under this freeze record, each is unchanged since the dry run, every sealed file matches its SHA-256
   and the dry run passed. It computes everything first, then writes `TEST_OPENED.json` and the results
   together; never again.

Pinned files: this protocol, `DESIGN.md`, `cado_temarl.py`, `run_cado.py`, `evaluate_cado.py`,
`spec_cado.py`, the two test files, and the authors' `run_experiments.py` and
`generate_cado_architecture.py`.

**Versions.** If a later protocol version is frozen and run, every run version is reported, including
any result that does not favour TEMARL.

## 6. Known limits (stated with every result)

One agent (CB1); a synthetic simulator (CADO's own scope note); TEMARL learns from 2,000,000 simulated
alerts while CADO's rules are hand-set; CADO's evaluation episodes are public, so this is a comparison
on a known benchmark, not on unseen data.
