# CasinoLimit mission v1.1: rule audit (development)

DEVELOPMENT RESULT: validation attackers of the five legacy folds, hand-written rules, no training. Protection target = each attacker's deepest recorded machine (synthetic objective on recorded movement). Not comparable with the CasinoLimit transfer E1 (three concurrent attackers, mission rules).

## Primary (K = 1)

| Rule | P1 | contained | hardened | E1/stream | E1 in decoy | depth | exposed | cost/bundle | cost/engaged | handoffs | dead ends |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| null_policy | 0.000 | 0.000 | 0.000 | 1.565 | 0.000 | 1.580 | 0.313 | 0.000 | 0.000 | 0.000 | 0.000 |
| best_fixed | 0.009 | 0.000 | 0.000 | 18.528 | 0.000 | 7.059 | 0.506 | 40.331 | 0.726 | 0.000 | 0.000 |
| independent_local | 0.003 | 0.000 | 0.000 | 15.509 | 0.000 | 6.531 | 0.472 | 16.078 | 0.346 | 0.000 | 0.000 |
| independent_patrol | 0.028 | 0.040 | 0.025 | 12.754 | 0.431 | 5.907 | 0.624 | 48.598 | 1.270 | 1.511 | 0.467 |
| coordinated_messages | 0.315 | 0.349 | 0.299 | 20.141 | 9.222 | 7.385 | 0.557 | 29.747 | 0.492 | 1.100 | 0.222 |
| centralized_rule | 0.336 | 0.383 | 0.333 | 19.717 | 8.611 | 7.448 | 0.552 | 31.729 | 0.536 | 1.111 | 0.261 |
| oracle_reference | 0.427 | 0.486 | 0.427 | 20.020 | 12.794 | 7.415 | 0.591 | 52.495 | 0.874 | 1.417 | 0.578 |

Eligible streams (attacker reached a new machine): 321 of 540.

## All settings: P1 / E1 / cost per engaged

| Setting | null_policy | best_fixed | independent_local | independent_patrol | coordinated_messages | centralized_rule | oracle_reference |
|---|---:|---:|---:|---:|---:|---:|---:|
| primary | 0.00 / 1.6 / 0.00 | 0.01 / 18.5 / 0.73 | 0.00 / 15.5 / 0.35 | 0.03 / 12.8 / 1.27 | 0.31 / 20.1 / 0.49 | 0.34 / 19.7 / 0.54 | 0.43 / 20.0 / 0.87 |
| K2 | 0.00 / 1.6 / 0.00 | 0.01 / 18.5 / 0.73 | 0.00 / 15.5 / 0.35 | 0.35 / 19.7 / 1.19 | 0.32 / 20.2 / 0.49 | 0.42 / 20.8 / 0.57 | 0.60 / 20.4 / 1.04 |
| K4 | 0.00 / 1.6 / 0.00 | 0.01 / 18.5 / 0.73 | 0.00 / 15.5 / 0.35 | 0.36 / 20.1 / 1.18 | 0.32 / 20.2 / 0.49 | 0.42 / 20.8 / 0.57 | 0.62 / 20.6 / 1.05 |
| no_messages | 0.00 / 1.6 / 0.00 | 0.01 / 18.5 / 0.73 | 0.00 / 15.5 / 0.35 | 0.03 / 12.8 / 1.27 | 0.00 / 16.7 / 0.22 | 0.34 / 19.7 / 0.54 | 0.43 / 20.0 / 0.87 |
| no_handoffs | 0.00 / 1.6 / 0.00 | 0.01 / 18.5 / 0.73 | 0.00 / 15.5 / 0.35 | 0.00 / 16.1 / 0.98 | 0.00 / 15.6 / 0.33 | 0.00 / 15.5 / 0.37 | 0.00 / 7.4 / 2.12 |
| end_at_containment | 0.00 / 1.6 / 0.00 | 0.01 / 18.5 / 0.73 | 0.00 / 15.5 / 0.35 | 0.04 / 12.7 / 1.23 | 0.35 / 11.7 / 0.31 | 0.45 / 11.4 / 0.34 | 0.69 / 5.6 / 1.00 |
| response_5 | 0.00 / 1.6 / 0.00 | 0.01 / 18.5 / 0.73 | 0.00 / 15.5 / 0.35 | 0.10 / 12.9 / 1.35 | 0.35 / 20.1 / 0.50 | 0.37 / 19.7 / 0.54 | 0.46 / 20.0 / 0.88 |
| response_20 | 0.00 / 1.6 / 0.00 | 0.01 / 18.5 / 0.73 | 0.00 / 15.5 / 0.35 | 0.00 / 12.8 / 1.25 | 0.27 / 20.1 / 0.48 | 0.28 / 19.7 / 0.52 | 0.35 / 20.0 / 0.86 |
| no_hardening | 0.00 / 1.6 / 0.00 | 0.01 / 18.5 / 0.73 | 0.00 / 15.5 / 0.35 | 0.00 / 12.8 / 1.25 | 0.08 / 20.1 / 0.43 | 0.08 / 19.7 / 0.47 | 0.13 / 20.0 / 0.83 |
| no_full_emulation | 0.00 / 1.6 / 0.00 | 0.01 / 18.5 / 0.73 | 0.00 / 15.5 / 0.35 | 0.01 / 12.1 / 1.33 | 0.01 / 12.7 / 0.44 | 0.02 / 11.7 / 0.54 | 0.09 / 5.4 / 2.93 |

## Primary, by fold: coordinated_messages - independent_local

| Fold | P1 | E1 | depth | cost/engaged |
|---|---:|---:|---:|---:|
| CL1 | +0.317 | +3.528 | +0.361 | +0.133 |
| CL2 | +0.200 | +3.167 | +0.648 | +0.110 |
| CL3 | +0.397 | +5.009 | +0.926 | +0.238 |
| CL4 | +0.204 | +4.083 | +0.648 | +0.146 |
| CL5 | +0.358 | +7.370 | +1.685 | +0.068 |

## Primary, by fold: coordinated_messages - independent_patrol

| Fold | P1 | E1 | depth | cost/engaged |
|---|---:|---:|---:|---:|
| CL1 | +0.317 | +6.185 | +1.352 | -0.688 |
| CL2 | +0.178 | +5.472 | +1.009 | -0.503 |
| CL3 | +0.385 | +8.907 | +1.750 | -0.608 |
| CL4 | +0.167 | +4.926 | +0.833 | -0.530 |
| CL5 | +0.309 | +11.444 | +2.444 | -1.843 |

## Primary, by fold: coordinated_messages - best_fixed

| Fold | P1 | E1 | depth | cost/engaged |
|---|---:|---:|---:|---:|
| CL1 | +0.302 | +0.481 | +0.083 | -0.156 |
| CL2 | +0.200 | +0.380 | +0.056 | -0.205 |
| CL3 | +0.385 | +2.157 | +0.472 | -0.072 |
| CL4 | +0.204 | +1.806 | +0.028 | -0.159 |
| CL5 | +0.358 | +3.241 | +0.991 | -0.579 |

## Primary, by fold: centralized_rule - coordinated_messages

| Fold | P1 | E1 | depth | cost/engaged |
|---|---:|---:|---:|---:|
| CL1 | +0.048 | -1.231 | +0.139 | +0.090 |
| CL2 | +0.156 | +1.176 | +0.324 | +0.025 |
| CL3 | -0.090 | -1.991 | -0.167 | +0.060 |
| CL4 | +0.148 | +2.213 | +0.519 | +0.025 |
| CL5 | -0.049 | -2.287 | -0.500 | +0.064 |

## Primary, by fold: oracle_reference - centralized_rule

| Fold | P1 | E1 | depth | cost/engaged |
|---|---:|---:|---:|---:|
| CL1 | +0.032 | +1.204 | -0.028 | +0.398 |
| CL2 | +0.178 | +0.574 | +0.046 | +0.347 |
| CL3 | +0.115 | +0.731 | +0.185 | +0.339 |
| CL4 | +0.093 | -1.426 | -0.278 | +0.399 |
| CL5 | +0.062 | +0.435 | -0.093 | +0.216 |

P1 = protected eligible streams / eligible streams, pooled over bundles. Breach = an unengaged production command on the attacker's target machine (CAM-LDS P1 rule, goal_steps 1); the stream ends there. Commands consumed inside a decoy never breach. After response_commands (primary 10) attacker commands spent in decoys the target is hardened (incident-response time bought by deception) and can no longer be breached. Cost/engaged = total cost / total engagements. oracle_reference knows which streams have not yet reached their target (future information): an upper reference, not a policy.
