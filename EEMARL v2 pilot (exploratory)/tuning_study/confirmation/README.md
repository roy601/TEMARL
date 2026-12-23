# Tuning study 1.0: confirmation stage

This folder runs PROTOCOL.md sections 7 and 8 of the tuning study (frozen in commit 46ed0611c). It was built on
2026-12-23, after stages A and B, on the study owner's instruction. Nothing in the frozen files changed.

## What runs

| Step | What | Data read |
|---|---|---|
| `encoders` | 50 encoders (MF1–MF5 × seeds 10–19), multifront's recipe | training and select runs |
| `train` | 250 cells: strict_IPPO C00; MAPPO_CF_silent C10 and C00; IPPO_CF_strict C10 and C00. Section 7 plans 300 cells, but strict_IPPO's tuned config is C00, so its cells run once | training and select runs |
| `open` | once: every cell and the references on the held-out runs, then the decision | **held-out (eval) runs** |

The training is the tuning study's own `ts_cell.run_cell`. The code, design and identity are the same; only the
folder (`results/confirmation/`), the folds and the seeds differ. The tuned configs are worked out again from the
stage-A/B cells. They must equal `results/tuning/TUNED.json`, and they are locked in `TUNED_LOCK.json` at the
first run.

## Implementation choices (made before any held-out run was read; the protocol does not fix them)

- **Re-score check.** Before the held-out evaluation, each saved actor is played again on its cell's 240 fresh
  select bundles. It must reproduce the stored score exactly, which shows the reloaded actor is the trained one.
- **Random reference.** For each bundle, the generator is seeded with (74,000,000, cell seed, setting, bundle index).
- **References** use no observation and no history, because a fixed or random policy reads nothing. A test checks
  that the rows are identical with or without the encoder's history tables.
- **Best fixed response.** The class with the highest (E1, P1) on the cell's 240 fresh select bundles in the
  primary world. On a tie, the lower class index wins (0 = `null_response`, i.e. ordinary).
- **Undefined values.** A metric with no denominator (for example, a denial rate without any high request) is
  shown as "-" in the descriptive tables. If an endpoint is undefined in a decisive cell, the decision refuses to
  run instead of skipping that cell.
- **Folder.** The code lives in its own folder, so that no stage-A/B file (`tuning_study/*.py`) contains a path to
  the held-out runs. The tuning checks (check 8, check 9) and the identities of the finished stage-A/B cells stay
  unchanged.

## Decision

Section 8 as frozen in `CRITERIA.json`:

- **F1.** `MAPPO_CF_silent(C10) − strict_IPPO(C00)`, primary setting, decisive folds MF1, MF3 and MF4, seeds
  10–19, paired by seed, using multifront's `analysis.paired`. Holm over the four endpoints.
- An endpoint passes only if all four conditions hold: the minimum is reached, the Holm-adjusted p is below 0.05
  with the right sign, all three decisive fold means have the right sign, and the guard holds.
- **F2.** Run only for endpoints that passed F1. Holm over its two contrasts.
- **Conclusions.** The frozen sentences.

Everything else is descriptive.

## Commands

```
.\Run-Confirm.ps1            # checks, encoders, training, verify (no held-out run)
.\Run-Confirm.ps1 -Open      # only on the study owner's decision: opens the held-out runs once
python confirm.py verify --results-only   # any computer, from the pushed results
```

## Unseen-scenario check (added 2026-12-23, after the confirmation was read; descriptive only)

`UNSEEN_PROTOCOL.md`, `cf_unseen.py` and `unseen.py`. The 250 confirmation actors, and the references, are played
on bundles in which S4 (run 4) or S5 (run 5) replaces one held-out run.

- These two scenarios are never in a policy's training, selection or evaluation bundles.
- The encoders were trained on their commands.
- There is one run each, the results are descriptive only, and they cannot change the confirmation decision.

The run refuses until the study owner freezes the protocol:

```
python "EEMARL v2 pilot (exploratory)/tuning_study/confirmation/unseen.py" freeze --approved-on YYYY-MM-DD
python "EEMARL v2 pilot (exploratory)/tuning_study/confirmation/unseen.py" run --device cuda --workers 12
python "EEMARL v2 pilot (exploratory)/tuning_study/confirmation/unseen.py" verify
```
