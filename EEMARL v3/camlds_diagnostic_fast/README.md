# Exact-cache acceleration for the ongoing CAM-LDS diagnostic study

## Verification-worker setup fix

The first full run reached verification but a fresh worker computed its stack identity before applying the one-thread/deterministic setup used during training. The acceleration worker initializer now applies the same original setup before any cell check. Saved identities and hashes remain unchanged. A new regression trains a temporary cell and fully verifies it in a newly spawned process with no job-local setup call. The fast tests now contain seven tests. CUDA equivalence is still checked on PC1.

For an already completed training stage, use `-VerifyOnly -PushResults` on `Run-Fast-PC1.ps1`. This runs the acceleration checks, then full verification/report/auto-push, without scheduling training, encoder preparation or rule generation. Missing cells still fail verification rather than being invented or silently skipped. The original acceleration provenance remains preserved; verification runtime sources are additionally recorded in `VERIFICATION_RUNTIME.json`. If identity still differs, the launcher prints the cell key and saved/current stack information for diagnosis.

This launcher accelerates the existing study without editing any file under `camlds_diagnostic/`, the v1 encoder/trainer, or the environment. Its original scientific identity, model architecture, optimizer, batch size, sampler, early-stopping rule, random seeds, precision, training budget, worker thread count and evaluation remain intact. Runtime changes are recorded separately in `results/ACCELERATION.json` and included in the ordinary verification hash manifest.

## Code bottlenecks found

1. The protocol encoder's `train_variant` calls `_batches` on every update, copying three small ndarray slices to CUDA. `loss.item()` then synchronizes every update; validation, gradient clipping and CPU checkpoint snapshots also require synchronization. Many small operations and custom recurrent cells limit GPU saturation even on a fast card.
2. `Network.local()` computes frozen history features; `critic_inputs()` calls it again, and every counterfactual branch does so again. `Bank.h` already caches encoder embeddings, but the surrounding history/recent-quality aggregation was repeated for unchanged histories.
3. Python simulator stepping and four separate independent-IPPO networks naturally alternate CPU and GPU work. Four-agent CF additionally steps four shadow simulators. These are part of this experiment and are retained.
4. Sixteen processes share one GPU; higher process counts can increase GPU context and scheduling overhead. The launcher does not increase worker counts or change math to manufacture higher utilization. Throughput matters more than a full utilization graph.

## Optimizations

- Cache immutable complete encoder arrays on CUDA, capped at **64 MiB per process**. The original sampled indices select the same ordered, contiguous values. CPU and oversized datasets use the original transfer function. Strong ndarray references prevent id aliasing; LRU eviction bounds memory.
- Cache **2048 frozen local-history feature results per encoder bank**, retaining log insertion order and the exact original NumPy/PyTorch computation on a miss. Return copies, so callers cannot corrupt cached vectors. No RNG calls are added. The encoder bank is not serialized in resume checkpoints.
- Install both caches in the main process and Windows spawned worker initializers. This applies to encoder fitting, rollout, CF, evaluation and full replay without changing scientific files.

## Validation and limits

Six CPU tests passed: exact feature values/order/mutation; exact batches including duplicate and non-monotonic indices; identical encoder curves and weights for all three architectures; baseline-to-fast resume with identical policy/critic weights, curves, diagnostics and full replay for MAPPO+CF and independent IPPO; Windows worker installation; feature microbenchmark.

Development CPU repeated-state feature microbenchmark: **0.0765 s -> 0.0031 s for 500 calls (24.5x for this component only)**. It is not an end-to-end speed estimate. CPU has no host-to-CUDA transfer to benchmark. PC1 runs exact CUDA encoder and policy/resume equivalence checks before enabling the full run; failure stops without rewriting completed artifacts. No CUDA speedup or whole-run time is asserted without PC1 measurements.

All completed original encoders and cells are verified/reused at the original locations. Incomplete policy cells resume the original checkpoints on the same stack. Incomplete encoders can redo unfinished fitting because the original encoder trainer only writes its accepted checkpoint at completion; do not interpret that as losing completed encoders. No result identity is rewritten and no replay tolerance is relaxed.

## Running

Stop the old pipeline and wait for its worker processes to exit before pulling code or starting this one. Do not run both against the same output directory. The same exclusive study lock is used.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\EEMARL v3\camlds_diagnostic_fast\Run-Fast-PC1.ps1" -Workers 16 -Device cuda -PushResults
```

The script runs exact acceleration checks, then the original tests, smoke, encoders, audit, 168 cells, full replay and auto-push stages. The scientific outputs and model weights stay in the original `camlds_diagnostic/results/` directory. Returning to the original launcher remains possible because the frozen scientific code and checkpoint formats have not changed.
