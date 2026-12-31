# Role network, corrected world: full CAM-LDS run

The role-network study of `EEMARL v3/aarf_v1_pilot` (Tushit Roy), rebuilt as a full CAM-LDS run:

- 3 folds (S2, S3, S6) × seeds 10–19 × 4 arms = 120 cells.
- Arms: `v1_MAPPO_CF` (EEMARL: MAPPO with counterfactual credit), `v1_IPPO_CF`, `v1_MAPPO`, `v1_IPPO`.
- The world corrects three shortcuts of v0.2 (free bait, oracle collection, free hold in decoys) and adds
  evaluation-only stress worlds in the style of CAGE 4. **Read [REVIEW.md](REVIEW.md) first.**

Tushit's folders are not changed; this folder imports nothing from their results. A test replays the
uncorrected world step for step against Tushit's code (`test_rn_world.LegacyEquivalence`).

## Run on PC 1

```powershell
cd C:\Users\user5\TEMARL
git pull --no-rebase --no-edit origin main
powershell -ExecutionPolicy Bypass -File ".\EEMARL v3\role_network_full\Run-PC1.ps1"
```

| Option | Effect |
|---|---|
| (none) | Stops after the audit if the coordination gate fails. This is the default, by design. |
| `-IgnoreGate` | Continues past a failed gate as an **exploratory** run (the study owner's decision; the summary says so). |
| `-PushResults` | Commits and pushes `results/` without weights (`*.pt` stay on PC 1). |
| `-Device cpu` | Everything on the CPU. The default is `cuda`. |
| `-Workers N` | At most N worker processes (default 20; capped by CPU threads − 2 and free memory / 1.5 GB). |

The same command resumes after an interruption: finished encoders, clones, cells and updates are kept.
A different code version, configuration or device stops with "preserve existing output" (`IDENTITY.json`).
To restart, move `results/` away; never mix versions.

### Stages

| Stage | What it does | Output in `results/` |
|---|---|---|
| selftest | 41 unit tests, including the step-for-step equivalence with Tushit's world | `SELFTEST.json` |
| encoders | 30 history encoders for seeds 10–19: unchanged protocol 1.2 recipe, training and validation runs only, CPU | `ENCODERS.json` |
| preflight | design checks (120 cells, v1 hyperparameters, pilot BC and gate settings); on `cuda`, runs every GPU operation once in deterministic mode | `PREFLIGHT.json` |
| audit | every rule on the validation SELECT draws, replayed byte for byte; the coordination feasibility gate (exit 3 = FAIL) | `AUDIT.md`, `AUDIT.json` |
| clone | the protocol cloned on training runs for each fold and seed; the 2% cloning gate | `GATE.md`, `bc/` |
| gate | cloning gate replay (training labels rebuilt and compared) | `GATE_VERIFY.json` |
| smoke | a tiny run, interrupted and resumed, that must match exactly | `SMOKE.json` |
| run | the 120 cells (KL-anchored PPO from the clone; checkpoint chosen on SELECT draws) | `cells/` |
| verify | every cell replayed exactly; all rules and the stress worlds on the same REPORT draws | `VERIFY.json`, `MATCHED_RULES.json` |
| timing | parameter counts; inference time on CPU and GPU | `TIMING.json` |
| summary | mean ± std, paired contrasts, curves, ablations, stress, failure causes, explainability | `SUMMARY.md`, `summary.json`, `figures/` |

### Time on PC 1 (estimate from a measurement on the development PC)

One full-size update takes:

| Arm | World steps on the CPU | PPO update |
|---|---:|---:|
| counterfactual arms | 8–9 s (four shadow steps per honeypot per tick) | 1.4–2.8 s |
| other arms | ~2 s | 1.4–2.8 s |

The GPU shortens only the PPO update; most of the speed comes from running many CPU workers. Estimates:
- default run, which stops at a failed gate: about 15 minutes;
- full run with `-IgnoreGate`: about 2–4 hours.

## Encoders

New encoders are needed: none exist for seeds 10–19. They are trained here with the unchanged protocol 1.2
recipe (`registry.adopt`), on the CPU, about 30 s each. The records live in
`EEMARL v.1/results_standalone/role_network_full/` (not pushed). Hashes, validation scores and parameter
counts are in `results/ENCODERS.json`.

## Rules of the study

- Evaluation uses the **validation attacks** of each fold with new draws: a re-confirmation on new draws,
  not a test on unseen attacks.
- SELECT draws choose checkpoints and run the gates. REPORT draws give every reported number.
- The test split is closed in code (`rn_common.test_runs`). It opens only after `CRITERIA.md` is frozen (its
  sha256 in `rn_common.FROZEN_CRITERIA_SHA`, committed) and a separate instruction (`opentest --open`).
- The draft decision rule is in [CRITERIA_DRAFT.md](CRITERIA_DRAFT.md); the study owner freezes it.
- The disclosure for the thesis: the device the PPO updates ran on (stack in every `result.json`).

## Development preview

`preview.json` runs the whole command chain on a small plan (2 folds × 2 seeds, 8 PPO updates, the full
cloning spec) into `results_preview/`, with its own encoder folder. Its numbers are not results.

```bash
RN_CONFIG=preview.json python run_rn.py selftest --device cpu   # then encoders, preflight, audit, ...
```

## Files

| File | Content |
|---|---|
| `rn_world.py` | the corrected world (`WorldRules`, stress worlds); `legacy` = v0.2 |
| `rn_rules.py` | rule policies, audit, feasibility gate |
| `rn_bc.py` | protocol cloning, label copies, cloning gate |
| `rn_learning.py`, `rn_train.py` | v1 learners, counterfactual credit, PPO, one cell, exact replay |
| `rn_stats.py`, `rn_report.py` | paired statistics (v3 revision 1 rule), summary, figures, timing |
| `run_rn.py`, `Run-PC1.ps1` | stages and the PC 1 wrapper |
| `test_rn_world.py`, `test_rn_pipeline.py` | unit tests |
| `config.json`, `topology.json` | study configuration; Tushit's topology, unchanged |
