# Figures (descriptive)

## gate_by_zone.png: history weight 1 - g per zone, EEMARL TEST Table 7 (commit a840bee5f)

g weights the current state, 1 - g weights history. Descriptive: a gate value does not prove that history caused a decision (the causal tests are Table 6c history_zero / history_shuffled). g is a 64-unit vector: mean g and the quantiles use each step's unit-average, the saturation share counts units (metrics/compute.py), so a 0.48 unit share above 0.95 is consistent with p75 = 0.875. NoHistory arms keep the same gate with h replaced by zeros (fusion/gmu.py), so their 1 - g (about 0.08) is the weight given to an all-zero input. On scenario-held-out folds the history arms give history about that same weight (descriptive).

| split | arm | mean g | mean history weight | share of the 64 gate units > 0.95 | steps |
|---|---|---|---|---|---|
| known | allpos_MAPPO | 0.850 | 0.150 | 0.478 | 117398 |
| known | allpos_IPPO | 0.845 | 0.155 | 0.478 | 119832 |
| known | lstm_MAPPO | 0.842 | 0.158 | 0.473 | 119852 |
| known | lstm_IPPO | 0.846 | 0.154 | 0.482 | 120421 |
| known | gru_MAPPO | 0.843 | 0.157 | 0.469 | 119370 |
| known | gru_IPPO | 0.843 | 0.157 | 0.473 | 118807 |
| known | NoHistory_MAPPO | 0.918 | 0.082 | 0.434 | 114842 |
| known | NoHistory_IPPO | 0.918 | 0.082 | 0.435 | 114102 |
| unseen | allpos_MAPPO | 0.921 | 0.079 | 0.625 | 49663 |
| unseen | allpos_IPPO | 0.919 | 0.081 | 0.620 | 49979 |
| unseen | lstm_MAPPO | 0.924 | 0.076 | 0.640 | 49886 |
| unseen | lstm_IPPO | 0.923 | 0.077 | 0.638 | 49575 |
| unseen | gru_MAPPO | 0.918 | 0.082 | 0.617 | 50082 |
| unseen | gru_IPPO | 0.918 | 0.082 | 0.617 | 49853 |
| unseen | NoHistory_MAPPO | 0.920 | 0.080 | 0.439 | 49770 |
| unseen | NoHistory_IPPO | 0.923 | 0.077 | 0.456 | 49897 |

## perf_vs_cost.png: tuning-study confirmation, primary setting (commit cab062f67)

Cost is the simulator's abstract defence-resource score per engaged command, not money and not compute. Same setting and cost definition for every point; do not mix with v1 or adapted-baseline cost columns.

| kind | arm / reference | E1 ↑ | cost per engaged ↓ | P1 ↑ |
|---|---|---|---|---|
| learned | strict_IPPO C00 | 9.878 | 0.679 | 0.295 |
| learned | MAPPO_CF_silent C10 | 10.439 | 0.778 | 0.364 |
| learned | MAPPO_CF_silent C00 | 10.456 | 0.798 | 0.378 |
| learned | IPPO_CF_strict C10 | 10.161 | 0.840 | 0.342 |
| learned | IPPO_CF_strict C00 | 9.558 | 0.873 | 0.328 |
| reference | fixed_null_response | 0.710 | 0.000 | 0.001 |
| reference | fixed_decoy_network_resource | 3.118 | 1.209 | 0.002 |
| reference | fixed_decoy_environment | 4.193 | 2.248 | 0.005 |
| reference | fixed_decoy_credential | 1.685 | 2.197 | 0.011 |
| reference | fixed_decoy_file | 1.835 | 2.053 | 0.013 |
| reference | fixed_decoy_persona | 3.697 | 2.697 | 0.019 |
| reference | random | 3.666 | 2.110 | 0.027 |
| reference | best_fixed | 4.067 | 2.434 | 0.013 |
