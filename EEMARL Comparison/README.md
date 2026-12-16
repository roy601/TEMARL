# EEMARL Comparison: adapted baselines

Published adaptive-deception methods, each rebuilt inside EEMARL 2.0-response's common environment and run on the
same data, folds, seeds, budget, episodes and outcomes as EEMARL. Each is an **adapted baseline**, not a
reproduction of the paper's numbers. Rules: `ADDENDUM_1.1_COMPARATORS.md`. One register per method.

EEMARL itself (`../EEMARL v.1`) is imported read-only. Nothing here changes its code identity, so EEMARL cells are
unaffected (tested).

| Method | Folder | Status |
|---|---|---|
| Adapted Lin 2026 (closest: a fixed honeypot adapting its response) | `adapted_lin/` | frozen 2026-12-09; 320 cells run; test sealed |
| Adapted DRD-PPO (Li 2025): one centralised PPO over the 897 feasible joint response vectors (Eqs. 10, 12) | `adapted_drdppo/` | frozen 2026-12-09; 320 cells run; test sealed |
| Adapted D3O-IIoT (Wushishi 2026): single-agent Dueling DQN, five mechanisms with TTLs | `adapted_d3o/` | version 2.0 frozen 2026-12-09; 320 cells run; test sealed; **superseded by 2.1** |
| Adapted D3O-IIoT 2.1: version 2.0 with the next-state max over executable decisions only (register: "Version 2.1") | `adapted_d3o/d3o_v2_1.py` | built 2026-12-12; not frozen; not run |
| Adapted ASD-TGXAI (Alshehri 2026): TGXAI-Net prediction as the state of tabular Q-learning; PSO + DE swarm over the 1,152 legal configurations | `adapted_asd/` | frozen 2026-12-10; 320 cells run; test sealed |

## Run (from this folder; CPU is enough for every method)

```
python run_comparison.py test
python run_comparison.py smoke --method lin
python run_comparison.py freeze --method lin --approved-on YYYY-MM-DD   # user's decision, per method
python run_comparison.py run --method lin --workers 16       # 320 cells, ~1 min each; resumable
python run_comparison.py status --method lin
python run_comparison.py validation --method lin              # validation only
python run_comparison.py verify --method lin                  # every recorded file hash of every cell
python run_comparison.py verify --method yu --require-checkpoints   # Yu, on the training PC (model.pt)
```

The same commands with `--method drdppo` (about 10-15 min per cell on one CPU core; 320 cells).
With `--method d3o`: about 40 min per cell (one gradient step per environment step, as in the paper); 320 cells.
With `--method d3o21` (D3O 2.1, replaces 2.0 in Family 7): same cost as `d3o`; freeze it first (user's decision).
With `--method asd`: about 16 min per cell (TGXAI-Net pre-training, then one swarm generation per environment
step); 320 cells.

## Family 7 (joint test opening)

`family7.py`: EEMARL allpos / lstm / gru MAPPO minus each adapted baseline on E1 and P1 (24 contrasts, one Holm
family), with EEMARL's own statistics (paired bootstrap CI, Wilcoxon, Holm; 29 primary runs; seeds and repeats
pooled per run). Descriptive only: the IPPO arms and NoHistory_MAPPO vs each baseline, the unseen-scenario folds,
depth / exposure / cost, per-seed and per-scenario robustness. Every trace is hash-checked and replayed against
the episodes recomputed now, and must have the same episodes as EEMARL's allpos_MAPPO cell.

Run on the PC that holds EEMARL's results (`EEMARL v.1/results_standalone`), after EEMARL's run is complete:

```
python run_comparison.py family7-dry-run     # validation traces only: checks the pipeline (rewritable)
python run_comparison.py open-test           # ONCE, after EEMARL's own `run_eemarl.py open-test`
```

`open-test` refuses unless EEMARL's test was opened, all four methods are frozen and every cell (4 x 320
baseline, 8 x 320 EEMARL) is complete; it records its inputs first and never scores twice. Output:
`results/FAMILY7/OPENED/REPORT.md` and `RESULTS.json`.

## Prediction: EEMARL encoders vs adapted Kuwano (Idea 01 protocol 1.3)

`prediction_kuwano/`: a separate prediction table, not a response comparison. EEMARL's own encoders (allpos
Transformer primary; GRU, LSTM) against Kuwano's predictions sealed on 2026-11-03 (never scored). Rules:
`prediction_kuwano/PROTOCOL_1.3.md` (DRAFT until the user freezes it). Same 1,121 prediction points (every Kuwano
point is EEMARL's test window of the same run and step; checked), protocol 1.0 thresholds, metrics and Section 7
statistics (Holm family of five on the 29 variant folds; 3 scenario folds descriptive with ceilings).

Run on the PC that holds EEMARL's results:

```
python run_comparison.py kuwano-dry-run                      # validation only (rewritable)
python run_comparison.py kuwano-freeze --approved-on YYYY-MM-DD   # user's decision
python run_comparison.py kuwano-open-test                    # ONCE, after EEMARL's own `run_eemarl.py open-test`
```

Adapted Yu 2022 (`prediction_yu/`, register inside): attention seq2seq rebuilt for the same task and trained here
(3 units x 32 folds x 10 seeds = 960 cells, ~1 min each on one CPU core); scored in the same opening as Family Y
(EEMARL's three encoders minus Yu LSTM-seq2seq, Holm over three). Runs on any PC:

```
python run_comparison.py yu-freeze --approved-on YYYY-MM-DD   # user's decision, before the run
python run_comparison.py yu-run --workers 12
python run_comparison.py yu-status
```

Output: `results/KUWANO_val/REPORT.md` (dry run); `results/KUWANO/OPENED/REPORT.md` and `RESULTS.json` (opening).

Results: `results/<method>/cells/<fold>/s<seed>/` (result.json, traces, Q tables, sealed_test.json). Test files
are sealed: nothing here summarises them. The paired comparison with EEMARL's three MAPPO encoder arms (Family 7, 24 contrasts) is run only at the joint
test opening, after EEMARL's own run on CMR is complete.

Freeze note: each method is frozen once, before its own production cells. A method's code identity is
`common/core.py` plus its own files; the runner is not part of it, so registering a new method never
changes a frozen method. The freeze file records the
addendum and EEMARL's code identity (both must stay unchanged) and each method's code; a frozen method is never
re-frozen (a change needs a new addendum version).
