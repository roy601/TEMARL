# Remaining work before scientific results (updated 2026-12-08)

No earlier result is reused: the 2026-12-07 freeze was withdrawn and every stage runs again from the start in
`results_standalone/` (PROTOCOL.md).

Order on the production PC (PC 2, CMR), from the `EEMARL v.1` folder:

1. **Choose the device by measurement.** `python scripts/bench_device.py --device cpu --workers 20`, then
   `--device cuda --workers 1` and `--device cuda --workers 8`. Pick the fastest; never mix devices.
2. **Code checks.** `audit`, `test`, then `repeat-check --device <chosen>` (smoke twice, must be identical).
   On CUDA this is also the first real test of deterministic GPU training; a deterministic-algorithm error or a
   FAIL stops the study on that device.
3. **Full response gate.** `gate --workers N` on the final code. A fail stops for review; no retuning.
4. **Freeze.** The user's decision, after reviewing gate, protocol and the reliability fallback.
5. **Encoders.** `encoders --device <chosen>`: 960 encoders trained here (protocol 1.2 rule), each followed by
   sealed test logits. Interrupted encoder training restarts that encoder from zero (no mid-encoder resume).
6. **RL.** `rl --device <chosen>`: 2,560 main + 320 diagnostic cells. Then `counterfactual`, `references`,
   `report`; review; then `open-test` once (user's decision).

Declared limits, not blockers: the reliability fallback is calibrated in-sample on validation and is not a
detector of every wrong history (Table 1b); budget-off and lure-off are evaluation interventions, not retrained
arms; response classes are abstract; CAM-LDS records no attacker reaction to responses. Published-method
baselines (COMPARATORS.md) are outside this run. Kuwano prediction comparison is not integrated.

CasinoLimit is outside this study (separate environment and protocol).
