# Standalone EEMARL (2026-12-08)

Copy this whole folder to the training PC. No sibling project folder or existing encoder checkpoint is required. Install Python 3.10+ and `pip install -r requirements.txt`; install a CUDA-compatible PyTorch build separately if using NVIDIA GPU.

Dataset: the bundled `camlds_real/out/steps.jsonl` and `vocab.json` are byte-identical copies of the verified CAM-LDS corpus. Execution records and sidecar files are included for environment zones/goals. Raw syslog/PCAP detection is not performed.

From inside this folder:

Run order on the production PC (details and reasons: BLOCKERS.md):

```powershell
python scripts/run_eemarl.py audit
python scripts/run_eemarl.py test
python scripts/bench_device.py --device cpu --workers 20      # timing only; choose CPU or CUDA from these
python scripts/bench_device.py --device cuda --workers 1
python scripts/bench_device.py --device cuda --workers 8
python scripts/bench_device.py --device cuda --workers 20
python scripts/run_eemarl.py repeat-check --device <chosen>
python scripts/run_eemarl.py gate --workers 20
python scripts/run_eemarl.py freeze --approved-on YYYY-MM-DD    # user's decision
python scripts/run_eemarl.py encoders --device <chosen> --workers <N>
python scripts/run_eemarl.py rl --device <chosen> --workers <N>
```

One results folder = one device and software stack: the first production stage writes `RUN_STACK.json`
(needs a passing `repeat-check` on the same stack) and later stages refuse a different stack. Every process runs
PyTorch in deterministic mode. `--arms`, `--folds` and `--seeds` are validated (unknown names are errors) and
honoured by `encoders`, `rl`, `counterfactual` (and `--folds`/`--seeds` by `references`).

The encoder stage always trains locally, or reuses a verified completed training from this standalone output. After training and validation-only selection, each encoder's test logits are sealed unread (`eemarl/encoders/sealed.py`); `open-test` scores them (Table 1T). The protocol 1.2 Stage 1 test scores describe other checkpoints and are not reported for these encoders. It never adopts the former repository's pretrained models. Transformer allpos, GRU and LSTM use the same 32 folds and seeds 0–9. `--train-missing` is now a compatibility flag; it is not needed to enable training. NoHistory has no encoder.

New files go to `results_standalone/encoders_trained` and records to `results_standalone/encoders`. Missing/corrupt checkpoint or mismatched training identity triggers retraining. Interrupted encoder training restarts the unfinished cell; it does not resume an optimizer mid-cell. Completed compatible cells are retained. Use an empty output directory for a wholly new experiment.

Bundled dependency folders retain their original relative layouts and source hashes. Historical metadata and old prediction results included for compatibility are not newly trained results. The package needs Python dependencies, but no other project directory.

The existing RL runner's protocol-freeze requirement has NOT been removed or executed in this packaging change. Encoder training does not require that new freeze. Full GPU training has not been performed here.

## Architecture and training

Four permanent honeypots choose abstract responses. The eight main arms are Transformer allpos, GRU, LSTM and NoHistory, each with MAPPO and parameter-sharing IPPO. Gated fusion remains in the history arms. Encoders select the lowest validation loss checkpoint with the existing patience rule and per-architecture update caps; they remain frozen during RL.

Additional commands (from this folder):

```powershell
python scripts/run_eemarl.py test
python scripts/run_eemarl.py smoke
```

RL, reference evaluation, counterfactuals and test reporting retain their existing commands and protocol requirements. This packaging change does not freeze the protocol or start the full study. Earlier completion reports and result directories describe earlier revisions; do not present them as results of this new standalone training.

## Verification on 2026-12-08

A fresh copy in an unrelated temporary directory, excluding all result folders and model weights, passed the manifest audit, all 114 tests and the nine-arm CPU smoke run (later on 2026-12-08, after the reliability fallback and run-safety changes: 131 tests, CPU repeat-check PASS with deterministic mode; after the recent-error-aware fallback and borrowed-history training: 149 tests, CPU repeat-check PASS). Smoke includes small local encoder training, RL training, validation trace replay and an interrupted/resumed RL cell. The bundled steps.jsonl and vocab.json were byte-for-byte equal to the original camlds_real/out files. This is an integration check, not full-budget or GPU validation.

## GPU training on the lab PC

The command-line default is now `--device cuda`. Encoder training, all MAPPO/IPPO arms (including NoHistory), neural evaluation, smoke and repeat-check use that device. CUDA stages first test a GPU forward/backward operation and stop if CUDA is unavailable; they never silently fall back to CPU. Install a CUDA-enabled PyTorch build appropriate for the lab PC before running.

The default for neural CUDA stages is one worker to avoid launching many competing training processes on the 16 GB GPU. An explicit `--workers` overrides this. Dataset parsing, the NumPy simulator, rule-based reference policies, statistics and file I/O remain on CPU. A CPU profile (2026-12-08) found about 75% of a cell's time in the PPO network update (16,384 samples x 10 epochs), so the GPU may help; `scripts/bench_device.py` measures it on the real machine before the device is chosen.

```powershell
python scripts/run_eemarl.py smoke --device cuda
python scripts/run_eemarl.py encoders --device cuda --workers 1
# Once the existing protocol requirements are satisfied:
python scripts/run_eemarl.py rl --device cuda --workers 1
```

For an intentional CPU diagnostic, pass `--device cpu`. Unit tests remain CPU tests. GPU execution has not been verified on this development PC (its PyTorch is CPU-only); run the smoke command above on the lab PC first. No training budget, split, reward or model architecture was changed for GPU support.
