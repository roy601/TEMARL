# Response requirement traceability
| Requirement | Runtime | Evidence |
|---|---|---|
| Fixed honeypots and high-response arbitration | envs/env.py, rules.py | test_env.py |
| Eight arms, parameter sharing, critic boundary | arms.py, marl/trainer.py | test_arms.py, test_marl.py |
| Gated fusion and matched concat capacity | fusion/gmu.py | test_fusion.py |
| No future observation leakage | envs/env.py, encoder bank | test_leakage.py |
| Response metrics and exact replay | metrics/trace.py, compute.py | test_metrics.py |
| Response interventions | counterfactuals/interventions.py, cells.py | test_counterfactuals.py, smoke |
| Unique validation run grouping | envs/gate.py | full gate output run_multiplicity |
| Resume identity/normalisation | marl/trainer.py | test_marl.py, smoke resume |
| Hashed artifacts and report completion | cells.py, comparisons | integrity checks; completion marker last |
| Published baselines/full results | not complete | BLOCKERS.md |
