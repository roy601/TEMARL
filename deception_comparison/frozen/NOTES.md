# Notes on the frozen protocols (dated; the frozen folders themselves are never edited)

## idea03_cado_1.0

- **2026-11-30, before any cell was trained.** Run inside the frozen copy, the test
  `FreezeRecord.test_draft_folder_is_not_frozen` (tests/test_cado_protocol.py) FAILS by design: it asserts
  that the folder it runs from has no `SPEC_CADO.json`, which is true of the draft folder and false of the
  frozen copy. `Guards.test_not_frozen_yet` skips there for the same reason. Every other test passes; the
  failure touches no code that trains, evaluates or scores. The frozen test is not edited (that would break
  the freeze); the draft's test is corrected to skip in a frozen folder. Expected result of the frozen
  suite: `FAILED (failures=1, skipped=1)` with only that test failing. Observed on GPU PC 1 the same day.
