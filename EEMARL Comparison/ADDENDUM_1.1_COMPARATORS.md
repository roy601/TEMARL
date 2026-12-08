# Protocol addendum 1.1: adapted baselines for EEMARL 2.0-response

Written 2026-12-09, **after** the EEMARL freeze (made automatically by the CMR run script once the response gate
passed) and **before** any EEMARL RL result or any comparator result was seen. This is a declared post-freeze
addition. It changes nothing in EEMARL: no EEMARL file is edited, and comparator code lives in this separate
folder so EEMARL's execution-code identity (and therefore every running or finished EEMARL cell) is unaffected.
A test checks this.

## Requirements (user, 2026-12-03; action line updated 2026-12-09 for the fixed-honeypot environment)

In one line: we reproduce each paper's core adaptive idea inside EEMARL's common environment, not its original
published numbers.

1. Select papers with a relevant adaptive deception method.
2. Exact reproduction of the paper's results is not required.
3. Reimplement the paper's decision method from its available description.
4. Fill missing implementation details using EEMARL's declared settings.
5. Run every adapted method on the same EEMARL dataset, splits and environment.
6. Give every method the same observations and available information.
7. Convert its actions into EEMARL's **zone-level response-class actions**: one of the six abstract response
   classes per defended zone, hard K = 2 on high responses, the same arbitration. (The 2026-12-03 wording, "decoy
   placement and decoy-type actions", described the D1.0 environment; EEMARL 2.0-response has four permanent
   honeypots and no placement decision.)
8. Use the same training budget, seeds and evaluation episodes where applicable.
9. Compare all methods using the same outcomes, mainly E1 (engagement) and P1 (defence success).
10. Clearly call it an adapted baseline, not an exact reproduction.
11. Document every borrowed, changed and assumed component (one register per method).
12. Keep the original published method as intact as possible; use EEMARL components only where information is
    missing.

## Fixed settings for every adapted baseline

| Item | Setting |
|---|---|
| Environment | `EEMARLEnv` with the primary rules (`response_v2`), unchanged, imported read-only from `EEMARL v.1` |
| Information | Only what EEMARL's actors can observe: the zone where the attacker was last seen (the declared entry zone before command 0, which is reset metadata) and the commands already observed. Every training and evaluation episode runs with `future_sealed = True`, so asking for the next command or zone raises `LeakageError` |
| First decision | Each method chooses its first response before command 0 (user decision 2026-12-06); no forced no-op step; the first transition is learned from like any other |
| Data and folds | CAM-LDS, the 32 frozen folds (29 primary, 3 unseen-scenario descriptive), seeds 0-9 |
| Budget | 1,998,848 environment steps per cell (EEMARL's achieved budget); training runs sampled by EEMARL's replay pool with seed 900,000 + seed |
| Checkpoint selection | EEMARL's rule at EEMARL's ten validation points (updates round(488 k / 10) x 4,096 steps): highest validation E1, then validation P1, then the earliest |
| Evaluation | `cells.eval_specs` episodes in the same order (validation seed 100,000 + s, test seed 200,000 + s), 20 repeats, greedy deployment, EEMARL's trace format; test outputs written sealed and never summarised before the joint opening |
| Outcomes | E1 and P1 (confirmatory); depth, exposure, cost (descriptive) |
| Statistics | Family 7, extended by this addendum (user decision 2026-12-09, before any result): **EEMARL allpos_MAPPO, lstm_MAPPO and gru_MAPPO** (all three encoders) minus each adapted baseline, on E1 and P1, paired by test run: 3 arms x 4 baselines x 2 outcomes = 24 contrasts in one Holm family; 95 % paired bootstrap interval, Wilcoxon signed-rank, positive / negative / tied run counts. The frozen PROTOCOL.md named only allpos_MAPPO; the two added arms are declared here. Descriptive only (no tests): the IPPO arms and NoHistory_MAPPO vs each baseline; the 3 unseen-scenario folds |
| Selection on test | Never. No comparator setting is chosen on test data |
| Freeze | Each method's code is frozen by `run_comparison.py freeze --method X` (user's decision) before its production cells; production cells refuse to run on code that differs from the frozen hashes or on a different EEMARL code identity |

## Methods and order

Closest deception method first: Lin 2026, then DRD-PPO, D3O-IIoT, ASD-TGXAI (specifications in
`EEMARL v.1/COMPARATORS.md`). Hawkeyes and Wang 2020 are context only: their decision is honeypot placement, which
does not exist with permanent honeypots.

Declared decision for D3O-IIoT (2026-12-09): keep the D1.0 v1.1 action mapping (honeypot -> `low_network`,
IP shuffle -> `high_environment`, fake telemetry -> `lure_file`, isolation -> `lure_credential`, no-op ->
`ordinary`; `high_persona` unused) and allow a first response before command 0.

## Disclosure

EEMARL's own test is still sealed. Earlier TEMARL/D1.0 tests (CAM-LDS 2026-11-22, CasinoLimit 2026-12-01) were
opened before; those D1.0 baseline results are not reused here.
