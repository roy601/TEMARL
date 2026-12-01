# GAN–DQN smart-grid Tables 2, 3, 5, 7: audit + author diagnostic

**CODE-INCOMPLETE for faithful reproduction; all four scientific tables BLOCKED.** This is an executable audit and reduced author-source diagnostic, not a faithful four-table reproduction. No missing measurements are synthesized. Read `REPRODUCTION_REPORT.md` and `docs/AUDIT.md` first.

## Windows 11 PowerShell (no admin)

Extract this package, open PowerShell in its root. Keep the original supplied author archive unchanged in an accessible directory. Python 3.13 is the tested minor version (Linux 3.13.5, CPU). Windows not actually tested; use Python 3.13 64-bit. No Docker or MATLAB required. Use pip without activating the environment:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py --audit
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe run.py --mode author_original --profile smoke --author-zip "C:\path\to\GAN-DRL-Cyber-Deception-for-Resilient-Smart-Grid-Network-Defense-main.zip" --output .\local-diagnostic
.\.venv\Scripts\python.exe run.py --compare --tables 2,3,5,7
.\.venv\Scripts\python.exe run.py --profile full --tables 2,3,5,7
```

The final command intentionally exits 2; it is **not** an experiment. The diagnostic requires all four tables, CPU, one worker, fresh output. On Windows use `py -3.13` or the exact Python executable path. If torch CPU installation is needed, install `torch==2.10.0` from `https://download.pytorch.org/whl/cpu` first, then install requirements. Tested torch build is 2.10.0+cpu. Package versions are pinned for direct dependencies only; transitive dependencies and platform wheel availability have not been locked or verified. No uv lock claimed.

## Linux

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run.py --audit
.venv/bin/python -m pytest -q
.venv/bin/python run.py --mode author_original --profile smoke --author-zip /path/to/GAN-DRL-Cyber-Deception-for-Resilient-Smart-Grid-Network-Defense-main.zip --output ./local-diagnostic
.venv/bin/python run.py --compare --tables 2,3,5,7
.venv/bin/python run.py --profile full --tables 3
```

Use a fresh `--output` for every diagnostic; no silent overwrite or resume. If original archive hash differs, obtain the exact supplied archive rather than bypassing the guard. No CUDA, full or multiprocessing runs supported by the diagnostic. Audit and comparison display require only Python standard library. Test runner needs pytest, not original author archive. Original source files are extracted into local diagnostic output; no redistribution in this bundle because archive has no explicit license. Do not load untrusted external checkpoints. The runner executes supplied source; inspect the original archive if needed before execution. The included checkpoints were created during the local diagnostic; hashes provided.

## File guide

| Path | Purpose |
|---|---|
| `reference/TARGETS.csv`, `published_tables/` | 28 verified numerical reference cells, no generated outcomes |
| `reference/FROZEN_SHA256.txt` | Frozen registry, decisions and config hash checks |
| `reference/author_inventory.csv` | Every supplied source-file hash |
| `docs/` | Audit, provenance, decisions, changelog |
| `configs/` | Frozen diagnostic overrides and blocked faithful status |
| `run.py` | Fail-closed faithful status + local author-original diagnostic |
| `results/comparisons/` | Per-target NOT ATTEMPTED CSV/Markdown, combined CSV |
| `results/author_original_smoke/` | Actual generated data, training, checkpoints, raw evaluation, trace, diagnostic outputs and logs (not scientific comparisons) |
| `results/status.json` | Machine-readable faithful status |
| `results/test_log.txt`, `tests/` | Executed package and diagnostic integrity checks |

The original paper's full configuration specifies 3000 ×120 DQN steps for one training seed (360,000). Ten seeds × four variants alone imply 14.4 million training steps if all use that schedule, plus evaluation and GAN training; this is a workload estimate, not a validated compute/runtime prediction. Smoke ran CPU only. Exact original full protocol is unresolved. No requirement to write missing core code is imposed on the user; instead this package reports missing author evidence and does not pretend to provide a scientifically valid replacement. No TEMARL changes or experiments performed.
