# GAN–DQN smart-grid reconstruction — revision 2

**Read REPRODUCTION_REPORT.md before running.** All four original tables remain scientifically BLOCKED. This package supplies a newly executed **Level 1 equivalent** repair attempt, not a validated reproduction. No smoke output is compared with published numbers. The full-profile equivalent run is implemented, but has not been executed; no scientific matches are asserted.

## Requirements and installation
Tested: Linux, Python 3.13.5, PyTorch 2.10.0 CPU; pinned top-level packages in `requirements.txt`. Windows/CUDA are untested. Keep the original author ZIP (not redistributed because no license was found) beside this extracted folder. The runner checks its exact SHA-256 before extracting it locally. It runs with one worker; `--resume` resumes at verified completed method/seed boundaries, not mid-training episodes. A CUDA install may require the appropriate PyTorch wheel per official instructions. No Docker or administrator access required.

Windows PowerShell (run inside this directory):

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe run.py --audit
$author = "..\GAN-DRL-Cyber-Deception-for-Resilient-Smart-Grid-Network-Defense-main.zip"
.\.venv\Scripts\python.exe run.py --mode equivalent --profile smoke --tables 2,3,5,7 --author-zip $author --output results/local_smoke
.\.venv\Scripts\python.exe analyze.py --input results/local_smoke
.\.venv\Scripts\python.exe run.py --mode equivalent --profile full --tables 2,3,5,7 --device cpu --author-zip $author --output results/local_full --resume
.\.venv\Scripts\python.exe analyze.py --input results/local_full
```

Linux:

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pytest -q
.venv/bin/python run.py --audit
AUTHOR=../GAN-DRL-Cyber-Deception-for-Resilient-Smart-Grid-Network-Defense-main.zip
.venv/bin/python run.py --mode equivalent --profile smoke --author-zip "$AUTHOR" --output results/local_smoke
.venv/bin/python analyze.py --input results/local_smoke
.venv/bin/python run.py --mode equivalent --profile full --author-zip "$AUTHOR" --output results/local_full --resume
.venv/bin/python analyze.py --input results/local_full
```

For a single table choose `--tables 3` (or 2,5,7), with a fresh output directory. Full CUDA option: change `--device cpu` to `--device cuda` with an appropriate CUDA-enabled PyTorch environment and a fresh output path. Missing CUDA fails explicitly. Do not combine runs with different profile or selected tables in the same output directory. `--compare` prints the original faithful eligibility status, not a numerical claim. The new runner defaults to `faithful` and exits 2 because essential original definitions are missing. For unmodified author smoke, use `author_diagnostic.py --mode author_original --profile smoke --author-zip ... --output ...` (old implementation only). Do not treat its outputs as validated.

## File map
`run.py` trains distinct DQN variants and evaluates paired held-out traffic; `reconstructed_env.py` adds an event ledger and measured DUS snapshots; `corrected_metrics.py` implements metric definitions; `analyze.py` aggregates seed outcomes and writes per-table equivalent outputs with SD/CI where defined. `configs/reconstruction.json` and `RECONSTRUCTION_SHA256.txt` specify frozen settings. `reference/TARGETS.csv` retains all 28 original values and pre-existing tolerances; targets are never passed into training. `results/equivalent_smoke/` is actual new output; `results/smoke.log`, `resume.log`, `test_log.txt` are actual execution logs. `legacy_results/` is the previous invalid author diagnostic, preserved for audit only. `docs/REPORT_v1.md`, `AUDIT.md`, `PROVENANCE.md`, and `DECISIONS.md` preserve the original audit; the new report supersedes the old implementation status. No original author files redistributed; local extracted source is excluded from the delivered ZIP.
