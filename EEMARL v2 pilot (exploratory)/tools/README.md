# Export PC 2 EEMARL test snapshots

`Restore-PC2-All-Tests.ps1` is an upload/export utility. It does not train models, open sealed tests, delete backups, overwrite active results, or force-push history.

Scope per available snapshot:
- Every directory of `EEMARL v2 pilot (exploratory)` is archived separately, including its source, tests, configs, results and available weights. Top-level plans/docs are a separate group.
- Shared v.1 source/config/test files are captured from the same snapshot. Raw data/output trees are excluded from this source selection.
- Every v.1 `results*` directory is a separate artifact group, including available weights. Sealed outputs, caches, temporary files, locks and environment packages are excluded.
- The current PC 2 HEAD history is preserved as a Git bundle, including unpublished commits reachable from that HEAD. Uncommitted EEMARL code is preserved by the file snapshots.

Sources: backup directories named `PC2_*` or `BEFORE_GOAL_LOSS_*` under `C:\Users\CMR\TEMARL_backups`, plus current `C:\Users\CMR\TEMARL`. Older partial backups may contain no source code; that is marked in each manifest. Current code is never substituted as historical code.

Each snapshot/group gets its own commit under `PC2_RESTORED_TESTS/`. Weights and the history bundle use LFS; other files over the normal Git file limit are also configured for LFS. Payload byte hashes and available/recovered/missing model references are recorded in `MANIFEST.json`. Missing models are recovered from another snapshot only on an exact expected hash match. Unavailable models are listed; a successful upload does not mean those missing weights have been recreated. Existing mismatched model bytes stop publication.

Publishing happens in a new local worktree based on `origin/main`; the original working tree is not merged/reset. Final upload is a regular push to `main`. Authentication, Git LFS installation/quota and server limits must allow the operation. Failures preserve original data and the publishing worktree. The helper does not change billing or bypass server restrictions.

Testing: PowerShell parsing, manifest hash helper and nested LFS paths with spaces were checked. An isolated temporary Git repository exercised exports of distinct backup/current source versions, uncommitted source, V1 support code/model artifacts, missing-model reporting, sealed-file exclusions, separate commits and HEAD bundles. Actual PC 2 data and remote uploads were not available locally; fixture uploads were intentionally suppressed.
