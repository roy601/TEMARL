# Communication plan, Stage 0: arbitration diagnosis (EEMARL v2, exploratory)

Plan: `../COMMUNICATION_MAPPO_PLAN.md` (rev. 3.1). Only **Stage 0** exists here. Stage A and Stage B are not
written; they are decided after the Stage 0 result, with their own criteria locked first.

Stage 0 trains nothing. It reloads the 30 Transformer actors of coordination pilot 0.1
(`allpos_MAPPO`, `allpos_IPPO`; folds S2/S3/S6; seeds 0–4) and re-runs their own final evaluation
(510 bundles, primary setting K=1, 1-tick hold, dead-end 0) three times:

| Rule | Who gets the one high slot when more zones request it |
|---|---|
| `normal` | the simulator's rotating zone order (unchanged). Must reproduce the saved pilot 0.1 rows **exactly** |
| `goal_priority` | privileged goal-priority heuristic: a zone whose stream is about to run a goal-threatening command first, then higher goal progress, then zones with other streams, then requests with no stream; ties by the rotating order. Not an oracle, not a bound (a test shows it can lose protection) |
| `random` | seeded uniform choice among the requesting zones (control) |

Only `arbitrate()` is overridden (subclass of `concurrent/sim.py`'s `ConcurrentEnv`). Proposals, K and every other
rule stay the same; the grant/denial feedback follows the original request. Nothing in `concurrent/` or
`concurrent_training/` is edited.

**Goal-threatening command:** the command's goal flag is true AND its zone after any redirect is the stream's
target. Progress grows exactly when such a command is not engaged; the code checks this on every command.

## Commands (run from this folder)

| Command | What it does |
|---|---|
| `python diagnose.py selftest` | 20 hand-made tests, PASS/FAIL each (CPU, about 1 minute) |
| `python diagnose.py preflight --device cuda` | device; this stack = the controls' `RUN_STACK.json`; 30 control cells complete with `actor.pt`; criteria confirmed |
| `python diagnose.py run --device cuda --workers 12` | 30 cells × 3 rules; resumable; log in `results/stage0/logs/`; exit 1 and "normal replay FAILED" if any cell does not reproduce its saved rows |
| `python diagnose.py summary` | `results/stage0/STAGE0_SUMMARY.md` and `stage0_summary.json` |
| `python diagnose.py verify` | every cell recomputed from its files and every trace re-checked, controls still valid, locks, summary reproduces |
| `python diagnose.py verify --device cuda --rerun 3` | also re-runs 3 cells from their actors (same stack only) and requires byte-identical rows and traces |

The `actor.pt` files exist only on PC 1, so the run is on PC 1, with the same device, software and
`PILOT_THREADS` (default 1) as the pilot 0.1 run. A different stack is refused.

## Files

| File | Content | Part of the cell identity |
|---|---|---|
| `arbitration.py` | `ArbitratedEnv`, `DiagAdapter` (trace), `diag_evaluate`, `classify`, `paired` | yes |
| `stage0_cell.py` | one cell: control check, actor reload, 3 rules, replay check, saved files, cell validity | yes |
| `stage0_analysis.py` | tables, the decision, representative traces, reproduction check | no |
| `diagnose.py` | command line and worker pool (`concurrent_training/pool.py`) | no |
| `STAGE0_CRITERIA.json` | **CONFIRMED** 2026-12-19 (defaults accepted); copied to `results/stage0/CRITERIA_LOCK.json` at the first run | — |
| `test_stage0.py` | the tests | — |

Saved per cell (`results/stage0/cells/<arm>/<fold>/s<seed>/`): `stage0.json`, `rows_<rule>.json.gz`
(pilot 0.1 row format), `trace_<rule>.json.gz` (one record per command and per tick; columns in
`arbitration.CMD_COLUMNS` and `TICK_COLUMNS`).

**Checks on every run and every validation.** Each trace is re-checked against its row, the bundle's episode specs
and uniforms, and the simulator's rules: executed = proposals with denied requests set to 0; request, grant,
denial, cost totals; zones, redirects, engagement, exposure, partner availability and capacity, progress, reward,
termination; every row field it can rebuild. Each Stage 0 cell re-validates its pilot 0.1 control. The Stage 0
code is fingerprinted at start and compared with the disk at every cell. The decision needs an intact criteria
lock (hash and content equal `STAGE0_CRITERIA.json`) and the Stage 0 stack equal to the controls' stack. The
actor's input arrays are not stored (too large): each tick keeps a 48-bit fingerprint, and `verify --rerun`
regenerates them.

## What is reported

- **Replay check.** If any cell's normal rule does not reproduce its saved rows, the decision and every
  comparison are withheld; only the mismatching cells are listed.
- **Part 1, how protection was lost (association only).** Events at goal-threatening commands of eligible streams:
  `D_fail` / `D_success` (the defending zone requested high and was denied; not engaged / engaged),
  `N_fail` / `N_success` (no high request), `G_fail` / `G_success` (high granted), `U` (undefended zone).
  Exposure is a separate flag: an exposed stream's command keeps its request outcome, and the exposed part of
  each `_fail` is shown. A lost stream's pathway (a diagnostic label, not used by the decision) is the class of
  the commands that added its goal progress: the request outcome, `X` if already exposed, `U`, or `multiple`.
  Partner events: handoffs, redirects (engaged / not), chains, capacity blocks, nonterminal lures without any
  partner, and dead ends that needed no handoff (terminal or engagement-exposed lure, not a failure). Slot use of
  every executed high response (goal-threatening command, other command, only exposed streams, partner-only,
  nothing). A non-goal high request is not called unnecessary.
- **Part 2, interventions.** `goal_priority − normal` and `random − normal` for E1, P1, joint protection, exposure,
  cost and denial rate, per fold and seed, with the streams whose outcome changed.
- **S3 case study** with seed-wise MAPPO − IPPO differences and representative traces chosen by a declared rule.

## Decision (locked in STAGE0_CRITERIA.json; Transformer MAPPO; IPPO reported alongside)

Continue to Stage A if **either**:
1. `goal_priority − normal` P1: mean of the 3 fold means ≥ +0.03 and every fold mean > 0; or
2. slot denial-associated loss share ≥ 0.20: lost eligible streams with at least one `D_fail` command
   (requested high, denied, not engaged; also when the stream was already exposed, as the confirmed definition
   says) / lost eligible streams, per cell, then mean over seeds and over folds (N/A left out). The share
   counting only unexposed denials is reported beside it, not used.

A run that is not the declared 30-cell design (production folders and design, all folds, seeds and arms) is a
**development diagnostic**: it shows what the rule would read but gives no project decision.

Otherwise stop the communication training line for this project. This is a screening rule, not evidence against
communication: Stage 0 only moves the slot among the current policy's own requests. The share is an association:
a denied high response is not known to have engaged the command.

## Tested on CPU here (2026-12-19)

20 tests pass: the normal rule equals pilot 0.1 tick by tick (world, observations, critic inputs, rows), and
`diag_evaluate` equals pilot 0.1's `evaluate`; the goal-threatening definition equals the simulator's progress
rule on every command; hand examples (two requests, same zone, partner-only request, exposed stream, ties,
counter-example); exposed-stream denials in the share; partner categories (handoff, capacity block, missing
partner, terminal lure, engagement-exposed lure with a dead-end exposure); trace tampering (13 command fields,
tick records, row fields, a relabelled capacity block) caught; code-change guard; only the slot changes; the
random rule does not depend on batch or order; classification and decision known answers (including N/A and
withheld); and the real entry point on two tiny cells (run with 2 workers, summary, verify, resume, tampering,
an edited criteria lock, an invalid control, a re-hashed tampered trace, development label, re-run check,
production-folder refusal, other-stack refusal, replay mismatch with exit 1).
Planted bugs: 3 (rev. 3) and 10 more after the code review (each review fix removed in turn) were each caught.
Not tested here: CUDA and the real pilot 0.1 actors (they are on PC 1).
