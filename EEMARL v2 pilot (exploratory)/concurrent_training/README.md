# Concurrent training: the coordination pilot (EEMARL v2, exploratory, 2026-12-19)

## What this is

EEMARL actors, trained while **two recorded attacks run at the same time** against the four zone agents.
- **World:** concurrent sim 0.2 (`../concurrent/sim.py`), wrapped and never edited. K=1, 1-tick hold,
  dead-end exposure 0.
- **Arms:** four, compared on identical bundles:

| Arm | History | Learner |
|---|---|---|
| `allpos_MAPPO` | Transformer | MAPPO |
| `allpos_IPPO` | Transformer | IPPO |
| `NoHistory_MAPPO` | none | MAPPO |
| `NoHistory_IPPO` | none | IPPO |

- **Pilot:** 3 folds (S2, S3, S6) × 5 seeds (0–4) × 4 arms = **60 cells**. Validation data only. No test
  episode enters training, checkpoint selection, calibration or evaluation. Preflight checks split membership by run ID.

The full interface (observations, two-stream gate, critic inputs, budget, outcomes) is in
[INTERFACE.md](INTERFACE.md).

**Limitation:** S2, S3 and S6 together hold only 4 distinct validation attacks.
- They give 9 fold-pairs, but only 6 distinct pairs.
- Pairs share attacks; repeats are simulation draws of the same attacks.
- The overlap of two attacks in time is synthetic.
- So this is an engineering pilot. No outcome here is an independent sample.

## Files

| File | Role | Part of the cell identity? |
|---|---|---|
| `common.py` | paths, imports, code fingerprint | yes |
| `bundles.py` | training and validation bundles (pairs, schedules, keyed draws) | yes |
| `adapter.py` | past-only observations, critic inputs, counters around sim 0.2 | yes |
| `actor.py` | two-stream gated actor (v.1 gate per stream, mean over active streams) | yes |
| `train.py` | concurrent MAPPO / IPPO training (v.1's PPO parts), resume, checkpoint rule | yes |
| `evaluate.py` | greedy evaluation and the bundle-row summary | yes |
| `cell.py` | one cell: train, final evaluation in 4 settings, saved rows, validity checks | yes |
| `analysis.py` | summary, contrasts and verdicts from the saved cells | no (its hash is in `summary.json`) |
| `pilot.py` | command line: selftest, preflight, smoke, plan, run, verify, summary | no |
| `pool.py` | persistent spawned workers, liveness, heartbeats, progress lines | no |
| `CRITERIA.json` | design, engineering pass, contrasts and verdict rule (**CONFIRMED** by the study owner on 2026-12-19, unchanged from the draft) | locked at the first run |
| `test_coordination.py`, `testjobs.py` | CPU regression tests | – |

## Commands

From the `concurrent_training` folder, using the lab Python environment:
```
python pilot.py selftest                       one PASS/FAIL line each; exit 1 on any FAIL
python pilot.py preflight --device cuda        device, every encoder the plan needs, data, criteria
python pilot.py smoke --device cuda            4 tiny cells + interrupt/resume equivalence (Transformer and NoHistory)
python pilot.py plan                           complete / missing / invalid per cell
python pilot.py run --device cuda --workers 12 the 60 cells; resumable; progress every 60 s; results/logs/run_*.log
python pilot.py summary                        results/SUMMARY.md + results/summary.json
python pilot.py verify --require-actor         check the saved actors, rows and regenerated summary on the training PC
```

How `run` behaves:
- It refuses to start while `CRITERIA.json` is a draft.
- It refuses another device or software stack than the one already in `results/RUN_STACK.json`.
- Run it again after any stop: complete cells are skipped, and an unfinished cell continues from its last
  validation check.
- Each worker checks the numerical source against its startup fingerprint. A source change during a cell
  causes publication to fail and requires a fresh process.
- A results folder accepts one training controller at a time. Each cell also has a process-held lock.
  Retrying a cell checks the saved state digest, code, data, encoder and device stack, including thread count.
  An incomplete checkpoint save restarts that cell. Encoder records must also match the training and validation windows of the requested fold.
- Each worker writes a heartbeat (`results/heartbeat/`): PID, phase, update, processed commands. A heartbeat
  older than `--stall-seconds` (default 1800) is printed as a WARNING. A heartbeat that cannot be written
  (for example a file held by antivirus) is a WARNING only; the cell keeps training.
- A worker that dies is reported as "worker lost". The others continue, and the exit code is 1.

## Saved per cell (`results/cells/<arm>/<fold>/s<seed>/`)

**`result.json`**
- the identity;
- the training curve (including an untrained check at update 0, which can never be selected);
- the checkpoint choice (metric, repeats, update);
- the four final summaries;
- the diagnostics;
- the hashes;
- the stack.

**`rows_<setting>.json.gz`**
- One row per evaluated bundle: 510 per setting = 10 repeats × 3 pairs × 17 schedules.
- Each row holds the bundle key (fold, both runs, offsets, schedule, repeat, draw seed, setting), the
  bundle totals, and one record per stream.
- `verify` decodes every row, checks the keys, ranges and the counters against the simulator totals, and
  recomputes every stored summary.

**`actor.pt`**
- Stays on the PC that made it. Its SHA-256 is in `result.json`.

## Result table definitions (`SUMMARY.md`)

All numbers are means over the 15 cells of an arm (5 seeds × 3 folds). Inside a cell:

| Metric | Unit | Definition |
|---|---|---|
| E1 | per stream | engaged commands of one attack |
| P1 | per eligible stream | share of attacks that ended without reaching their goal |
| joint_protection | per bundle | share of bundles in which every eligible attack was protected |
| cost_per_bundle / _per_command | – | executed response cost (charged once per tick) per bundle, or per processed command |
| denial_rate | – | high requests turned into ordinary responses by the K=1 budget, divided by high requests |
| high_agent_ticks_per_bundle | per bundle | executed high responses |
| useful_high_share | – | executed high responses in a zone that received a command in that tick, divided by all executed high responses |
| handoffs_reserved_per_bundle | per bundle | lures that reserved a partner |
| redirects_engaged_per_bundle | per bundle | redirected commands that were engaged |
| lure_chains_per_bundle | per bundle | redirected commands engaged by a high response (v.1's chain bonus) |
| capacity_blocks_per_bundle | per bundle | lures whose partner zones were all full. Counted separately from budget denials. |
| exposed, depth | per stream | exposed: the deception was exposed. depth: distinct techniques engaged. |

How contrasts are reported:
- Contrasts are paired by fold and seed: 15 differences per contrast.
- For each contrast the table shows the mean, the three fold means, and the number of positive and
  negative differences.
- Verdict rule (`CRITERIA.json`):
  - Applies to E1, P1 and joint protection in the primary setting across the declared folds and seeds.
    Sensitivity settings, resource metrics and smaller development plans report descriptive differences.
  - **CONSISTENT +/−**: all 3 fold means have that sign, and at least 10 of the 15 differences have it.
  - **NO DIFFERENCE**: every difference is 0.
  - **MIXED**: anything else.
- A CONSISTENT verdict is a direction worth a matched follow-up, not a general effect.

The engineering pass needs every cell complete and valid. It also needs at least 12 of 15 cells per arm whose
selected checkpoint beats the untrained actor's E1 on the same selection bundles.
Checkpoint selection and final pilot evaluation reuse the same source validation attacks with different draws.

## Initial CPU checks (before the integrity review)

- `python pilot.py selftest`: 27/27 PASS. This includes the real `run` entry point with 3 persistent
  spawned workers, then `summary` and `verify`.
- `python pilot.py smoke --device cpu --smoke-encoder`: PASS. The resume equivalence is exact for
  allpos_MAPPO and NoHistory_IPPO.
- One full-size cell (NoHistory_IPPO, S2, seed 0, 1,024,000 commands) ran on 1 CPU thread through the
  real CLI, in a scratch folder.
- On this PC the history arms use a small **SMOKE encoder** (128-update cap, git-ignored folder), because
  the adopted encoder checkpoints exist only on PC 1.
- CUDA has not been run here. `preflight --device cuda` and `smoke --device cuda` on PC 1 are the CUDA checks.
## Simultaneous MAPPO versus fully independent IPPO

`run_independent_pilot.py` trains 20 fresh cells across S2/S3 and five
paired seeds. Both recorded streams start at tick zero with K=1. Each actor
uses only its own executed action, engagement, grant and denial feedback,
zone ID, and locally observed command labels and history. Each stream has a
separate history window per agent. The encoder is frozen and uses its
validation-calibrated reliability prior. Shared occupancy, peer observations,
and borrowed histories are excluded from both actors.

MAPPO uses a shared actor and a central critic. Independent IPPO uses four
separate local actors, critics, optimizers and value normalizers. Both use the
original concurrent team reward, the same cost curriculum, and a ceiling of
1,024,000 processed commands per cell. A two-command tick is atomic, so a run
can finish one command short of the ceiling. Checkpoint selection uses E1
first, then P1, on the same selection bundles. Reporting uses different
draws on the same validation traces. This comparison varies parameter
sharing and critic inputs.

Run `selftest`, `preflight --device cuda`, `smoke --device cuda`, and
`run --device cuda --workers 3`. Preflight loads the existing frozen S2/S3
encoders used by the single-stream independent comparison. Completed cells
are verified and reused. Interrupted cells restart. The report, paired
episode rows and selected actor weights are under `independent_results/`.

Run `run_concurrent_fog.py smoke --device cuda` then `run --device cuda`
to replay those saved actors at 0%, 20%, 50%, and 90% local sighting dropout.
Masks are fixed by bundle and shared by both learners. Dropout hides the current
sighting and prevents it entering local history. Prior visible history and
own response feedback remain. No policies are trained or reselected.
Results go under `fog_results/`.
