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
| Adapted D3O-IIoT (Wushishi 2026): single-agent Dueling DQN, five mechanisms with TTLs | `adapted_d3o/` | frozen 2026-12-09; 320 cells run; test sealed |
| Adapted ASD-TGXAI (Alshehri 2026): TGXAI-Net prediction as the state of tabular Q-learning; PSO + DE swarm over the 1,152 legal configurations | `adapted_asd/` | implemented, tested; not frozen, not run |

## Run (from this folder; CPU is enough for every method)

```
python run_comparison.py test
python run_comparison.py smoke --method lin
python run_comparison.py freeze --method lin --approved-on YYYY-MM-DD   # user's decision, per method
python run_comparison.py run --method lin --workers 16       # 320 cells, ~1 min each; resumable
python run_comparison.py status --method lin
python run_comparison.py validation --method lin              # validation only
```

The same commands with `--method drdppo` (about 10-15 min per cell on one CPU core; 320 cells).
With `--method d3o`: about 40 min per cell (one gradient step per environment step, as in the paper); 320 cells.
With `--method asd`: about 16 min per cell (TGXAI-Net pre-training, then one swarm generation per environment
step); 320 cells.

Results: `results/<method>/cells/<fold>/s<seed>/` (result.json, traces, Q tables, sealed_test.json). Test files
are sealed: nothing here summarises them. The paired comparison with EEMARL's three MAPPO encoder arms (Family 7, 24 contrasts) is run only at the joint
test opening, after EEMARL's own run on CMR is complete.

Freeze note: each method is frozen once, before its own production cells. A method's code identity is
`common/core.py` plus its own files; the runner is not part of it, so registering a new method never
changes a frozen method. The freeze file records the
addendum and EEMARL's code identity (both must stay unchanged) and each method's code; a frozen method is never
re-frozen (a change needs a new addendum version).
