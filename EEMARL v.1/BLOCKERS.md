# Remaining work before scientific results (updated 2026-12-06)

Order: (1) comparator ports, (2) full gate on the final code, (3) freeze, (4) production run on PC 2, (5) report, (6) open-test.

1. **Published response-baseline ports.** Specified in COMPARATORS.md (adapted DRD-PPO, ASD-TGXAI, Lin 2026, D3O-IIoT); not implemented. They must be implemented, tested and listed in SOURCE_MANIFEST.json before the freeze. The D1.0 placement adaptations are code starting points only; their results are never reused. Until they run, no superiority over published methods is claimed.
2. **Full response validation gate.** PASSED on 2026-12-06 on the current code (EG1-EG4; COMPLETION_REPORT.md). Rerun it after the comparator code is added (the freeze checks the gate's code hashes). A fail stops the study for review; the environment is not retuned.
3. **Freeze.** The user's decision, after reviewing gate, protocol and comparator specification.
4. **Encoders on PC 2.** Adopt all 960 protocol 1.2 checkpoints (the `.pt` files are on PC 2; this PC has the 960 records only). Smoke encoders are tiny fixtures, never substitutes.
5. **Production run on PC 2.** First `repeat-check` on PC 2 (bitwise repeatability on that machine). Then 2,560 main + 320 diagnostic RL cells, 1,280 adapted-baseline cells, references and response interventions, all on one software stack.
6. **Prediction comparisons.** Kuwano code exists but is not integrated as a matched-target prediction table here.
7. **Declared limits, not blockers.** Budget-off and lure-off are evaluation interventions, not retrained arms. Response classes are abstract (PROTOCOL.md decision). CAM-LDS records no attacker reaction to responses; payoff mapping, global exposure, one-step handoff and fixed topology are assumptions.

CasinoLimit is outside this study (separate environment and protocol); it is not a precondition of this freeze.
