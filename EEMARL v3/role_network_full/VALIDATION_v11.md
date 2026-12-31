# Validation of role-network v1.1

Development CPU validation, not a performance result:

- Full suite: 54 tests passed (131.032 seconds), including old-world step equivalence, tiny CF/non-CF
  training and exact evaluation replay, interrupted/resumed training equality, input boundaries,
  service persistence and host costing/capacity, route cuts/latency/contention and non-mutating shadows.
- A one-pair S3 rule audit and its full exact replay are regression fixtures, not the study audit.
- PowerShell wrapper parser: PASS. Python compilation: PASS. git diff --check: PASS.
- An additional targeted replay check covers streaming the audit rather than retaining all traces in RAM.
- Full S2/S3/S6 x seeds 10-19 audit and GPU runtime have not been executed here. Run the PC1 command.

Parameters are declared synthetic assumptions, not calibrated network delay or detection measurements.
The gate margins are unchanged. Passing software tests does not establish a coordination or MAPPO benefit.
