# CasinoLimit transfer of the tuning-study design (EEMARL v2, exploratory)

This folder runs the CAM-LDS tuning-study confirmation design on a second dataset, CasinoLimit:

- **Arms.** strict_IPPO C00, MAPPO_CF_silent C10 and IPPO_CF_strict C10. The configurations come from the CAM-LDS
  tuning; nothing is tuned here.
- **World.** Three attacks at once, with the same world, budget, checkpoint rule, evaluation and references.
- **Endpoints.** E1, depth and cost per engaged command. There is no P1, because CasinoLimit records no attacker
  goal.

`PROTOCOL_CL.md` is the plan and `CRITERIA_CL.json` is the decision rule. Both were **frozen on 2026-12-24**
(`FREEZE.json`).

This run must be reported as **a follow-up on previously analysed folds**: CL 1.0 and CL-D1.0 already opened these
attackers.

## Files

| File | Role |
|---|---|
| `ct_setup.py` | Wiring. Import it first. It loads the CasinoLimit world (CL-D1.0) into the frozen EEMARL v.1, multifront and tuning-study code, and checks every module and width. No file on disk is edited. |
| `ct_folds.py` | Folds CL1–CL5, from CL 1.0's split (registered as `mf_folds`) |
| `ct_bundles.py` | Bundles of three distinct runs: a balanced deal for select and eval, uniform draws for training (registered as `mf_bundles`) |
| `ct_core.py` | Plan, design, training and evaluation wrappers, and the decision |
| `cltransfer.py` | The command line |
| `test_cltransfer.py` | 23 checks (`python cltransfer.py selftest`), including the leakage checks of PROTOCOL_CL.md section 10 |
| `Run-CL.ps1` | The PC 1 script |

## Commands

```
python cltransfer.py selftest --workers 4      # any computer
python cltransfer.py smoke --device cpu        # tiny sandboxed run in a temporary folder + worker pool + timing
python cltransfer.py freeze --approved-on YYYY-MM-DD   # the study owner's decision; then commit and push FREEZE.json

.\Run-CL.ps1 -Workers 12          # PC 1: checks, 50 encoders, 150 cells, verify (no held-out run)
.\Run-CL.ps1 -Workers 12 -Open    # only on the study owner's separate decision: the one opening

python cltransfer.py status
python cltransfer.py verify --results-only     # any computer, from the pushed results
```

## What is stored

Everything is stored under `results/`:

- training cells: `cells/<arm>/<config>/<fold>/s<seed>/result.json` with their gzipped diagnostics and score rows;
- held-out evaluations: `heldout/`, written only after the opening;
- the decision: `CASINOLIMIT.json` and `CASINOLIMIT.md`.

Actor weights (`actor.pt`) and the encoders stay on the computer that made them. Their SHA-256 is recorded. The
encoders are in `EEMARL v.1/results_standalone/tuning_study/`, under the fold names CL1–CL5.
