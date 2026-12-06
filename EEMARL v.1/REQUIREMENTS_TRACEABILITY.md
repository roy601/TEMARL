# Response requirement traceability
| Requirement | Runtime | Evidence |
|---|---|---|
| Fixed honeypots and high-response arbitration | envs/env.py, rules.py | test_env.py |
| Eight arms, parameter sharing, critic boundary | arms.py, marl/trainer.py | test_arms.py, test_marl.py |
| Gated fusion and matched concat capacity | fusion/gmu.py | test_fusion.py |
| No future observation leakage | envs/env.py, encoder bank | test_leakage.py |
| Response metrics and exact replay | metrics/trace.py, compute.py | test_metrics.py |
| Response interventions | counterfactuals/interventions.py, cells.py | test_counterfactuals.py, smoke |
| Response classes = declared D1.0 payoff columns, no effect-promising names | envs/rules.py, env.py import check | test_env.py ResponseClassesAndCounters |
| Unique validation run grouping, own scenario per run, fixed P1 from P1 joint | envs/gate.py | test_gate.py, full gate output run_multiplicity |
| Hard gate EG1-EG4; joint vs local privileged references; coordination events | envs/gate.py, PROTOCOL.md | test_gate.py |
| Budget denials counted per episode | envs/env.py | test_env.py, test_gate.py |
| Tampered trace fields (executed actions, events, rewards, episode and derived fields) rejected | metrics/trace.py replay_check | test_metrics.py TraceIntegrity |
| Counterfactuals reproduce and never overwrite the cell trace | cells.py | test_counterfactuals.py CounterfactualIntegrity |
| Software recorded; single-thread jobs | paths.software, run_eemarl.py, report.smoke | smoke report, result.json, GATE.json |
| Design delta from v1 | DESIGN_DELTA.md | - |
| Resume identity/normalisation | marl/trainer.py | test_marl.py, smoke resume |
| Hashed artifacts and report completion | cells.py, comparisons | integrity checks; completion marker last |
| Data and environment fingerprint saved per cell (spec 3) | marl/trainer.py identity, cells.py `run_identity_sha256` | test_counterfactuals.py | result.json |
| Full-cell manifest (spec 9) | comparisons/analysis.py `cell_manifest` | test_counterfactuals.CellManifest | CELL_MANIFEST.json |
| Random reference independent of batching | envs/gate.py `RandomPolicy`, `episode_key` | test_gate.TestBatchInvariance | - |
| Saved identity verified before counting | cells.py `expected_identity`, `cell_complete`, `references_complete`, `counterfactual_complete` | test_counterfactuals.IdentityVerification | CELL_MANIFEST.json |
| Crash recovery only from identical sealed inputs | comparisons/report.py `opening_inputs`, `open_test` | test_metrics.TestOpening | OPENING_INPUTS.json |
| Repeatability on the production machine | scripts/run_eemarl.py `repeat-check` | run on PC 2 | REPEATABILITY.json |
| Abstract response classes decision | PROTOCOL.md | test_env.ResponseClassesAndCounters | - |
| Comparators specified before freeze | COMPARATORS.md | not implemented | BLOCKERS.md 1 |
| Published baselines/full results | not complete | BLOCKERS.md |
