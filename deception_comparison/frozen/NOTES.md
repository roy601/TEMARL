# Notes on the frozen protocols (dated; the frozen folders themselves are never edited)

## idea03_cado_1.0

- **2026-11-30, before any cell was trained.** Run inside the frozen copy, the test
  `FreezeRecord.test_draft_folder_is_not_frozen` (tests/test_cado_protocol.py) FAILS by design: it asserts
  that the folder it runs from has no `SPEC_CADO.json`, which is true of the draft folder and false of the
  frozen copy. `Guards.test_not_frozen_yet` skips there for the same reason. Every other test passes; the
  failure touches no code that trains, evaluates or scores. The frozen test is not edited (that would break
  the freeze); the draft's test is corrected to skip in a frozen folder. Expected result of the frozen
  suite: `FAILED (failures=1, skipped=1)` with only that test failing. Observed on GPU PC 1 the same day.
- **2026-11-30, during the run (deviation, recorded before the opening).** The run was first started with
  `--workers 8`, stopped with Ctrl+C within minutes, and restarted with `--workers 20` to finish in one
  round. One cell process of the first start, `nohistory s1`, was not stopped by Ctrl+C and completed on
  its own (3.5 min, best validation utility 0.7205); the restarted run had already started its own
  `nohistory s1`, which also completed (7.0 min, 0.7205) and overwrote the first cell's files (22 Python
  processes were counted while both ran). So that cell played CADO's evaluation episodes twice, against the
  protocol's "each cell plays them once". Both plays used the same frozen code, seed and data, and the
  code is deterministic on this PC (the rehearsal gave identical numbers twice), so both sealed outputs are
  expected to be identical; neither was read, and there was no choice between them (the second overwrote
  the first). Every other cell ran once.
