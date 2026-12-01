# Changes

- Original archive bytes preserved by user; no author source included or edited. Archive SHA checked before extraction; source is extracted into a new output directory.
- Added audit, frozen reference registry, explicit fail-closed faithful runner, and diagnostic-only runner. Corrected path case by invoking `SRC` directly; smoke overrides documented before run; stripped target reference config section. No algorithm/metric modifications.
- Author-original smoke results retained, including generated dataset, models, raw per-episode aggregates, first proposed trace, logs, diagnostic tables and hashes. Tables 4/6 removed as separate targets after author evaluator produced them internally. Original code output filenames may say seconds/hours; those labels are not validated.
- No faithful/equivalent algorithm implementation, no uv lock, no CUDA or Windows validation, no full/resume support for blocked scientific tasks. Missing essentials are described in AUDIT.md.
