# Stage 1: claim verification against saved 7de818e22 artifacts

89 of 89 checks agree. Read-only recomputation on the development PC (CPU); no CUDA rerun.

| Doc | Claim | Expected | Found | Agrees | Note |
|---|---|---|---|---|---|
| checklist | PC1 selftests | 22 | 22 | yes |  |
| checklist | selftests passed | True | True | yes |  |
| checklist | PC1 smoke tests | 4 | 4 | yes |  |
| checklist | smoke passed | True | True | yes |  |
| checklist | verified cells | 168 | 168 | yes |  |
| checklist | full replay | True | True | yes |  |
| checklist | VERIFY passed | True | True | yes |  |
| checklist | proof-listed files | 2570 | 2570 | yes |  |
| checklist | SHA-256 mismatches over proof-listed files | 0 | 0 | yes |  |
| checklist | bytes checked | 555522677 | 555522677 | yes |  |
| checklist | stack is CUDA RTX 4080 SUPER | True | True | yes |  |
| checklist | stored initial/final/selected primary episodes | 14688 | 14688 | yes |  |
| checklist | max |recomputed - saved| cell metric (focal and all-stream summaries, 3 checkpoints) | 0.0 | 0.0 | yes |  |
| checklist | Appendix A: 96 numbers (8 arms x 3 checkpoints x 4 metrics) reproduced to printed precision | 0 | 0 | yes |  |
| checklist | selected P1 below initial P1 in all 8 arms | 8 | 8 | yes |  |
| checklist | MAPPO+CF selected cost above IPPO in 3 of 4 inputs | 3 | 3 | yes |  |
| checklist | MAPPO+CF selected E1 above IPPO (overall macro), inputs | 4 | 4 | yes | "usually beats" holds overall; per scenario the sign varies (Appendix B) |
| checklist | Appendix C overall rule rows (5 rules x 4 metrics) | 0 | 0 | yes |  |
| checklist | fixed lure_file P1 above every selected learner arm | True | True | yes |  |
| checklist | fixed lure_file depth above every selected learner arm | True | True | yes |  |
| checklist | MAPPO+CF initial high executed agent-ticks | 34939 | 34939 | yes |  |
| checklist | MAPPO+CF initial K denials | 17592 | 17592 | yes |  |
| checklist | MAPPO+CF report episodes per checkpoint | 2448 | 2448 | yes |  |
| checklist | MAPPO+CF final high_executed_agent_ticks | 0 | 0 | yes |  |
| checklist | MAPPO+CF final acks | 0 | 0 | yes |  |
| checklist | MAPPO+CF final handoffs | 0 | 0 | yes |  |
| checklist | MAPPO+CF final collector_commands | 0 | 0 | yes |  |
| checklist | MAPPO+CF final k_denials | 0 | 0 | yes |  |
| checklist | MAPPO+CF selected high_executed_agent_ticks | 0 | 0 | yes |  |
| checklist | MAPPO+CF selected acks | 0 | 0 | yes |  |
| checklist | MAPPO+CF selected handoffs | 0 | 0 | yes |  |
| checklist | MAPPO+CF selected collector_commands | 0 | 0 | yes |  |
| checklist | MAPPO+CF selected k_denials | 0 | 0 | yes |  |
| checklist | MAPPO+CF initial acks | 0 | 0 | yes |  |
| checklist | MAPPO+CF initial handoffs | 0 | 0 | yes |  |
| checklist | MAPPO+CF initial collector_commands | 0 | 0 | yes |  |
| checklist | Independent IPPO initial high executed agent-ticks | 34939 | 34939 | yes |  |
| checklist | Independent IPPO initial K denials | 17592 | 17592 | yes |  |
| checklist | Independent IPPO report episodes per checkpoint | 2448 | 2448 | yes |  |
| checklist | Independent IPPO final high_executed_agent_ticks | 0 | 0 | yes |  |
| checklist | Independent IPPO final acks | 0 | 0 | yes |  |
| checklist | Independent IPPO final handoffs | 0 | 0 | yes |  |
| checklist | Independent IPPO final collector_commands | 0 | 0 | yes |  |
| checklist | Independent IPPO final k_denials | 0 | 0 | yes |  |
| checklist | Independent IPPO selected high_executed_agent_ticks | 0 | 0 | yes |  |
| checklist | Independent IPPO selected acks | 0 | 0 | yes |  |
| checklist | Independent IPPO selected handoffs | 0 | 0 | yes |  |
| checklist | Independent IPPO selected collector_commands | 0 | 0 | yes |  |
| checklist | Independent IPPO selected k_denials | 0 | 0 | yes |  |
| checklist | Independent IPPO initial acks | 0 | 0 | yes |  |
| checklist | Independent IPPO initial handoffs | 0 | 0 | yes |  |
| checklist | Independent IPPO initial collector_commands | 0 | 0 | yes |  |
| checklist | MAPPO+CF selected request-ticks without ACK | 31989 | 31989 | yes |  |
| checklist | IPPO selected request-ticks without ACK | 29607 | 29607 | yes |  |
| checklist | MAPPO+CF high-response share first 8 updates (%) | 14.0 | 14.01 | yes |  |
| checklist | MAPPO+CF high-response share last 8 updates below 0.02% | True | True | yes | found 0.0113% |
| checklist | MAPPO+CF mean team reward/tick, first 8 | -0.695 | -0.6948 | yes |  |
| checklist | MAPPO+CF mean team reward/tick, last 8 | -0.003 | -0.0026 | yes |  |
| checklist | Independent IPPO high-response share first 8 updates (%) | 21.4 | 21.4 | yes |  |
| checklist | IPPO high-response share last 8 updates (%) | 0.32 | 0.32 | yes |  |
| checklist | Independent IPPO mean team reward/tick, first 8 | -0.807 | -0.8073 | yes |  |
| checklist | Independent IPPO mean team reward/tick, last 8 | -0.027 | -0.027 | yes |  |
| checklist | MAPPO+CF selection-set E1 at update 0 | 3.594 | 3.5942 | yes |  |
| checklist | MAPPO+CF selection-set E1 rises to | 5.099 | 5.0992 | yes | this is the FINAL update (128). At the selected update it is 5.514, chosen on these same 6 bundles (optimistic by construction) |
| checklist | Independent IPPO selection-set E1 at update 0 | 3.594 | 3.5942 | yes |  |
| checklist | Independent IPPO selection-set E1 rises to | 4.814 | 4.8135 | yes | this is the FINAL update (128). At the selected update it is 5.080, chosen on these same 6 bundles (optimistic by construction) |
| checklist | MAPPO+CF no_handoffs deltas exactly zero in every cell | 0.0 | 0.0 | yes |  |
| checklist | MAPPO+CF failed_exposure_half deltas exactly zero in every cell | 0.0 | 0.0 | yes |  |
| checklist | MAPPO+CF slow_network deltas exactly zero in every cell | 0.0 | 0.0 | yes |  |
| checklist | Independent IPPO no_handoffs deltas exactly zero in every cell | 0.0 | 0.0 | yes |  |
| checklist | Independent IPPO failed_exposure_half deltas exactly zero in every cell | 0.0 | 0.0 | yes |  |
| checklist | Independent IPPO slow_network deltas exactly zero in every cell | 0.0 | 0.0 | yes |  |
| checklist | MAPPO+CF production cost/bundle | 1.996 | 1.996 | yes |  |
| checklist | MAPPO+CF standby cost/bundle | 3.04 | 3.04 | yes |  |
| checklist | IPPO production cost/bundle | 1.813 | 1.813 | yes |  |
| checklist | IPPO standby cost/bundle | 1.577 | 1.577 | yes |  |
| checklist | MAPPO+CF extra cost/bundle vs IPPO | 1.645 | 1.645 | yes |  |
| checklist | standby part of the extra cost | 1.463 | 1.463 | yes |  |
| checklist | Transformer MAPPO+CF visited-history micro-F1 | 0.358 | 0.358 | yes |  |
| checklist | Transformer Independent IPPO visited-history micro-F1 | 0.359 | 0.359 | yes |  |
| checklist | GRU MAPPO+CF visited-history micro-F1 | 0.531 | 0.531 | yes |  |
| checklist | GRU Independent IPPO visited-history micro-F1 | 0.533 | 0.533 | yes |  |
| checklist | LSTM MAPPO+CF visited-history micro-F1 | 0.527 | 0.527 | yes |  |
| checklist | LSTM Independent IPPO visited-history micro-F1 | 0.514 | 0.514 | yes |  |
| design | on-policy ticks per cell = 128 x 16 x 64 | 131072 | 131072 | yes |  |
| design | MAPPO+CF one-tick CF branches per cell | {524288} | {524288} | yes |  |
| design | IPPO CF branches per cell | {0} | {0} | yes |  |
| design | evaluate every 16 updates | 16 | 16 | yes |  |
| design | focal runs per scenario S1..S7 | {'1': 18, '2': 2, '3': 6, '4': 1, '5': 1, '6': 5, '7': 1} | {'1': 18, '2': 2, '3': 6, '4': 1, '5': 1, '6': 5, '7': 1} | yes |  |
