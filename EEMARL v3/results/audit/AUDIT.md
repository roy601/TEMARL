# EEMARL v3 audit (development data, 2026-12-26)

The four checks a reviewer found missing after Stage 1, plus the result verifier. **Development data only**: the select runs of the development folds on the Stage 2 bundles (seeds 10–19 × 240 bundles, paired by seed). Every attack here was already analysed in earlier studies; intervals are conditional on these attacks, not over new attacks. Rules are heuristics, not learned policies; privileged rules are references, not bounds.

Joint coordination needs every honeypot's intention before acting (a centralised reference, or what announce-then-act could reach); the independent rule is each honeypot's own proposal plus the simulator's budget (checked tick by tick, test_v3.py).

## Checks 4 and 5

- Leakage tests (test_v3.py, audit 4): **PASS** — 62/62 checks in 3 worlds (2026-12-26T20:57:17), with the audit checks test_audit_rule_names, test_deployable_rules_ignore_future_commands_zones_and_draws, test_independent_rules_are_local_proposals_under_the_budget, test_own_burn_posterior_reads_only_its_own_zone
- Result verifier (v3_verify.py, audit 5): **FAIL** — 11 run folders, 16220 rule results replayed, 16220 identical (2026-12-26T21:47:54; results/VERIFY.md)

## CAM-LDS

Regression: 520/520 (rule, fold, seed) results of the audit run are identical to the Stage 2 run (26 shared rules).

### 1. Coordination factorial

Levels of the 8 combinations (slot.denied.partner; rotating.ordinary.none = independent, priority.cheap.provide = joint):

| Level | Combination | E1 | P1 | depth | cost_per_bundle | cost_per_engaged |
|---|---|---|---|---|---|---|
| allowed | rotating.ordinary.none | 6.928 | 0.024 | 3.875 | 16.507 | 0.801 |
| allowed | rotating.ordinary.provide | 7.493 | 0.025 | 4.168 | 18.175 | 0.814 |
| allowed | rotating.cheap.none | 6.990 | 0.024 | 4.299 | 16.748 | 0.806 |
| allowed | rotating.cheap.provide | 7.563 | 0.025 | 4.606 | 18.419 | 0.817 |
| allowed | priority.ordinary.none | 6.913 | 0.022 | 3.862 | 16.484 | 0.802 |
| allowed | priority.ordinary.provide | 7.480 | 0.024 | 4.154 | 18.154 | 0.814 |
| allowed | priority.cheap.none | 6.988 | 0.023 | 4.290 | 16.731 | 0.805 |
| allowed | priority.cheap.provide | 7.560 | 0.025 | 4.595 | 18.401 | 0.817 |
| lookup | rotating.ordinary.none | 8.294 | 0.188 | 4.681 | 19.977 | 0.802 |
| lookup | rotating.ordinary.provide | 8.666 | 0.191 | 4.890 | 20.564 | 0.789 |
| lookup | rotating.cheap.none | 8.468 | 0.196 | 5.204 | 20.501 | 0.806 |
| lookup | rotating.cheap.provide | 8.858 | 0.198 | 5.430 | 21.096 | 0.793 |
| lookup | priority.ordinary.none | 8.318 | 0.167 | 4.481 | 19.732 | 0.790 |
| lookup | priority.ordinary.provide | 8.687 | 0.168 | 4.682 | 20.313 | 0.778 |
| lookup | priority.cheap.none | 8.632 | 0.183 | 5.119 | 20.293 | 0.783 |
| lookup | priority.cheap.provide | 9.019 | 0.185 | 5.343 | 20.879 | 0.770 |
| predicted | rotating.ordinary.none | 9.763 | 0.209 | 7.690 | 18.475 | 0.631 |
| predicted | rotating.ordinary.provide | 10.366 | 0.240 | 8.150 | 19.955 | 0.642 |
| predicted | rotating.cheap.none | 9.922 | 0.221 | 7.741 | 18.833 | 0.633 |
| predicted | rotating.cheap.provide | 10.555 | 0.253 | 8.241 | 20.320 | 0.642 |
| predicted | priority.ordinary.none | 9.979 | 0.219 | 7.671 | 18.592 | 0.620 |
| predicted | priority.ordinary.provide | 10.494 | 0.246 | 8.112 | 20.036 | 0.636 |
| predicted | priority.cheap.none | 10.104 | 0.225 | 7.750 | 18.887 | 0.623 |
| predicted | priority.cheap.provide | 10.666 | 0.257 | 8.205 | 20.352 | 0.636 |
| predicted_sum | rotating.ordinary.none | 9.438 | 0.189 | 7.777 | 17.852 | 0.631 |
| predicted_sum | rotating.ordinary.provide | 10.217 | 0.226 | 8.411 | 19.584 | 0.639 |
| predicted_sum | rotating.cheap.none | 9.579 | 0.198 | 7.842 | 18.171 | 0.633 |
| predicted_sum | rotating.cheap.provide | 10.391 | 0.236 | 8.524 | 19.904 | 0.639 |
| predicted_sum | priority.ordinary.none | 9.658 | 0.200 | 7.763 | 17.976 | 0.620 |
| predicted_sum | priority.ordinary.provide | 10.340 | 0.232 | 8.374 | 19.678 | 0.634 |
| predicted_sum | priority.cheap.none | 9.760 | 0.204 | 7.849 | 18.236 | 0.623 |
| predicted_sum | priority.cheap.provide | 10.491 | 0.240 | 8.504 | 19.941 | 0.634 |
| tech | rotating.ordinary.none | 10.726 | 0.230 | 8.273 | 18.516 | 0.575 |
| tech | rotating.ordinary.provide | 12.842 | 0.324 | 9.988 | 20.996 | 0.544 |
| tech | rotating.cheap.none | 10.818 | 0.239 | 8.290 | 18.876 | 0.581 |
| tech | rotating.cheap.provide | 12.930 | 0.332 | 9.995 | 21.344 | 0.550 |
| tech | priority.ordinary.none | 10.454 | 0.200 | 8.066 | 18.276 | 0.582 |
| tech | priority.ordinary.provide | 12.572 | 0.299 | 9.770 | 20.757 | 0.550 |
| tech | priority.cheap.none | 10.662 | 0.221 | 8.161 | 18.699 | 0.584 |
| tech | priority.cheap.provide | 12.764 | 0.316 | 9.852 | 21.155 | 0.552 |

Effect of each part (paired by seed; E1 / P1 / depth / cost per bundle):

| Level | Part | Added to independent | Removed from joint (joint − without) | Main effect (mean of 4 pairs) |
|---|---|---|---|---|
| allowed | slot | -0.01 [-0.02, -0.01] / -0.00 [-0.00, -0.00] / -0.01 [-0.02, -0.01] / -0.02 [-0.03, -0.02] | -0.00 [-0.01, +0.00] / -0.00 [-0.00, -0.00] / -0.01 [-0.01, -0.01] / -0.02 [-0.02, -0.01] | -0.01 [-0.01, -0.00] / -0.00 [-0.00, -0.00] / -0.01 [-0.01, -0.01] / -0.02 [-0.03, -0.01] |
| allowed | denied | +0.06 [+0.05, +0.07] / +0.00 [-0.00, +0.00] / +0.42 [+0.40, +0.45] / +0.24 [+0.24, +0.25] | +0.08 [+0.07, +0.09] / +0.00 [+0.00, +0.00] / +0.44 [+0.42, +0.46] / +0.25 [+0.24, +0.25] | +0.07 [+0.06, +0.08] / +0.00 [-0.00, +0.00] / +0.43 [+0.41, +0.45] / +0.25 [+0.24, +0.25] |
| allowed | partner | +0.57 [+0.53, +0.60] / +0.00 [-0.00, +0.00] / +0.29 [+0.27, +0.31] / +1.67 [+1.66, +1.68] | +0.57 [+0.53, +0.61] / +0.00 [+0.00, +0.00] / +0.30 [+0.29, +0.32] / +1.67 [+1.66, +1.68] | +0.57 [+0.53, +0.61] / +0.00 [-0.00, +0.00] / +0.30 [+0.28, +0.32] / +1.67 [+1.66, +1.68] |
| allowed | **all three** (joint − independent) | +0.63 [+0.59, +0.68] / +0.00 [-0.00, +0.00] / +0.72 [+0.70, +0.74] / +1.89 [+1.89, +1.90] | | |
| lookup | slot | +0.02 [-0.01, +0.06] / -0.02 [-0.02, -0.02] / -0.20 [-0.22, -0.18] / -0.25 [-0.27, -0.22] | +0.16 [+0.12, +0.20] / -0.01 [-0.02, -0.01] / -0.09 [-0.11, -0.06] / -0.22 [-0.26, -0.18] | +0.09 [+0.06, +0.12] / -0.02 [-0.02, -0.01] / -0.14 [-0.16, -0.13] / -0.23 [-0.26, -0.20] |
| lookup | denied | +0.17 [+0.15, +0.20] / +0.01 [+0.00, +0.01] / +0.52 [+0.49, +0.56] / +0.52 [+0.50, +0.55] | +0.33 [+0.31, +0.35] / +0.02 [+0.01, +0.02] / +0.66 [+0.63, +0.69] / +0.57 [+0.55, +0.59] | +0.25 [+0.23, +0.27] / +0.01 [+0.01, +0.01] / +0.59 [+0.56, +0.62] / +0.55 [+0.53, +0.56] |
| lookup | partner | +0.37 [+0.34, +0.40] / +0.00 [+0.00, +0.00] / +0.21 [+0.19, +0.23] / +0.59 [+0.57, +0.60] | +0.39 [+0.35, +0.42] / +0.00 [+0.00, +0.00] / +0.22 [+0.20, +0.25] / +0.59 [+0.57, +0.60] | +0.38 [+0.35, +0.41] / +0.00 [+0.00, +0.00] / +0.21 [+0.20, +0.23] / +0.59 [+0.57, +0.60] |
| lookup | **all three** (joint − independent) | +0.73 [+0.68, +0.77] / -0.00 [-0.01, +0.00] / +0.66 [+0.64, +0.68] / +0.90 [+0.87, +0.93] | | |
| predicted | slot | +0.22 [+0.17, +0.26] / +0.01 [+0.01, +0.01] / -0.02 [-0.06, +0.02] / +0.12 [+0.08, +0.15] | +0.11 [+0.07, +0.15] / +0.00 [+0.00, +0.01] / -0.04 [-0.08, +0.00] / +0.03 [+0.01, +0.06] | +0.16 [+0.12, +0.20] / +0.01 [+0.00, +0.01] / -0.02 [-0.06, +0.01] / +0.07 [+0.05, +0.10] |
| predicted | denied | +0.16 [+0.13, +0.19] / +0.01 [+0.01, +0.02] / +0.05 [+0.03, +0.07] / +0.36 [+0.34, +0.38] | +0.17 [+0.14, +0.20] / +0.01 [+0.01, +0.01] / +0.09 [+0.06, +0.12] / +0.32 [+0.29, +0.34] | +0.16 [+0.14, +0.18] / +0.01 [+0.01, +0.01] / +0.08 [+0.06, +0.10] / +0.33 [+0.32, +0.35] |
| predicted | partner | +0.60 [+0.51, +0.69] / +0.03 [+0.03, +0.04] / +0.46 [+0.39, +0.53] / +1.48 [+1.45, +1.51] | +0.56 [+0.49, +0.64] / +0.03 [+0.03, +0.04] / +0.46 [+0.40, +0.51] / +1.46 [+1.43, +1.49] | +0.58 [+0.50, +0.66] / +0.03 [+0.03, +0.03] / +0.46 [+0.40, +0.53] / +1.47 [+1.44, +1.50] |
| predicted | **all three** (joint − independent) | +0.90 [+0.81, +0.99] / +0.05 [+0.04, +0.05] / +0.52 [+0.45, +0.58] / +1.88 [+1.83, +1.92] | | |
| predicted_sum | slot | +0.22 [+0.17, +0.27] / +0.01 [+0.01, +0.01] / -0.01 [-0.05, +0.02] / +0.12 [+0.09, +0.16] | +0.10 [+0.06, +0.15] / +0.00 [+0.00, +0.01] / -0.02 [-0.06, +0.02] / +0.04 [+0.01, +0.06] | +0.16 [+0.12, +0.20] / +0.01 [+0.00, +0.01] / -0.02 [-0.05, +0.02] / +0.08 [+0.06, +0.10] |
| predicted_sum | denied | +0.14 [+0.12, +0.16] / +0.01 [+0.01, +0.01] / +0.07 [+0.05, +0.08] / +0.32 [+0.30, +0.34] | +0.15 [+0.12, +0.18] / +0.01 [+0.00, +0.01] / +0.13 [+0.10, +0.16] / +0.26 [+0.24, +0.29] | +0.14 [+0.12, +0.16] / +0.01 [+0.01, +0.01] / +0.10 [+0.08, +0.12] / +0.29 [+0.28, +0.31] |
| predicted_sum | partner | +0.78 [+0.69, +0.87] / +0.04 [+0.03, +0.04] / +0.63 [+0.57, +0.70] / +1.73 [+1.70, +1.76] | +0.73 [+0.65, +0.81] / +0.04 [+0.03, +0.04] / +0.66 [+0.59, +0.72] / +1.71 [+1.67, +1.74] | +0.75 [+0.66, +0.84] / +0.04 [+0.03, +0.04] / +0.65 [+0.58, +0.71] / +1.72 [+1.69, +1.75] |
| predicted_sum | **all three** (joint − independent) | +1.05 [+0.96, +1.15] / +0.05 [+0.04, +0.06] / +0.73 [+0.66, +0.80] / +2.09 [+2.05, +2.13] | | |
| tech | slot | -0.27 [-0.29, -0.25] / -0.03 [-0.03, -0.03] / -0.21 [-0.22, -0.20] / -0.24 [-0.26, -0.22] | -0.17 [-0.19, -0.14] / -0.02 [-0.02, -0.01] / -0.14 [-0.16, -0.13] / -0.19 [-0.21, -0.17] | -0.22 [-0.24, -0.20] / -0.02 [-0.02, -0.02] / -0.17 [-0.19, -0.16] / -0.21 [-0.23, -0.19] |
| tech | denied | +0.09 [+0.07, +0.12] / +0.01 [+0.01, +0.01] / +0.02 [+0.00, +0.03] / +0.36 [+0.34, +0.38] | +0.19 [+0.17, +0.22] / +0.02 [+0.01, +0.02] / +0.08 [+0.06, +0.10] / +0.40 [+0.38, +0.42] | +0.14 [+0.12, +0.17] / +0.01 [+0.01, +0.02] / +0.05 [+0.04, +0.06] / +0.38 [+0.37, +0.40] |
| tech | partner | +2.12 [+2.02, +2.21] / +0.09 [+0.09, +0.10] / +1.71 [+1.64, +1.79] / +2.48 [+2.44, +2.52] | +2.10 [+2.01, +2.20] / +0.09 [+0.09, +0.10] / +1.69 [+1.61, +1.77] / +2.46 [+2.42, +2.50] | +2.11 [+2.02, +2.21] / +0.10 [+0.09, +0.10] / +1.70 [+1.63, +1.78] / +2.47 [+2.43, +2.51] |
| tech | **all three** (joint − independent) | +2.04 [+1.94, +2.14] / +0.09 [+0.08, +0.09] / +1.58 [+1.50, +1.66] / +2.64 [+2.60, +2.68] | | |

### 2. Matched spending

Spending curves (price 0 = the rule itself; each price makes a high response worth price × 0.4 less against a cheap one; a negative price is a subsidy, so the rule spends more; partner provision is not priced):

| Rule | Coordination | Price | E1 | P1 | depth | cost_per_bundle | cost_per_engaged |
|---|---|---|---|---|---|---|---|
| lookup | independent | -2 | 8.142 | 0.227 | 4.569 | 21.980 | 0.898 |
| lookup | independent | -1 | 8.539 | 0.226 | 4.842 | 21.151 | 0.824 |
| lookup | independent | -0.5 | 8.438 | 0.207 | 4.765 | 20.925 | 0.825 |
| lookup | independent | -0.25 | 8.241 | 0.189 | 4.674 | 20.617 | 0.832 |
| lookup | independent | 0 | 8.294 | 0.188 | 4.681 | 19.977 | 0.802 |
| lookup | independent | 0.1 | 8.163 | 0.178 | 4.641 | 19.202 | 0.783 |
| lookup | independent | 0.2 | 8.163 | 0.178 | 4.641 | 19.202 | 0.783 |
| lookup | independent | 0.3 | 6.510 | 0.085 | 4.013 | 14.956 | 0.769 |
| lookup | independent | 0.5 | 6.453 | 0.037 | 4.073 | 14.468 | 0.751 |
| lookup | independent | 0.75 | 6.127 | 0.033 | 3.757 | 13.266 | 0.724 |
| lookup | independent | 1 | 5.686 | 0.022 | 3.565 | 12.332 | 0.725 |
| lookup | independent | 1.5 | 2.845 | 0.002 | 4.939 | 4.449 | 0.521 |
| lookup | independent | 2 | 2.845 | 0.002 | 4.938 | 4.447 | 0.521 |
| lookup | independent | 3 | 2.845 | 0.002 | 4.938 | 4.447 | 0.521 |
| lookup | joint | -2 | 8.776 | 0.217 | 5.181 | 22.325 | 0.846 |
| lookup | joint | -1 | 9.044 | 0.216 | 5.402 | 21.746 | 0.800 |
| lookup | joint | -0.5 | 8.951 | 0.200 | 5.337 | 21.535 | 0.801 |
| lookup | joint | -0.25 | 8.855 | 0.186 | 5.276 | 21.357 | 0.802 |
| lookup | joint | 0 | 9.019 | 0.185 | 5.343 | 20.879 | 0.770 |
| lookup | joint | 0.1 | 8.832 | 0.177 | 5.310 | 20.149 | 0.759 |
| lookup | joint | 0.2 | 8.832 | 0.177 | 5.310 | 20.149 | 0.759 |
| lookup | joint | 0.3 | 8.050 | 0.092 | 5.295 | 17.188 | 0.716 |
| lookup | joint | 0.5 | 8.007 | 0.048 | 5.367 | 16.763 | 0.702 |
| lookup | joint | 0.75 | 7.755 | 0.048 | 5.220 | 16.055 | 0.692 |
| lookup | joint | 1 | 7.292 | 0.035 | 5.011 | 15.687 | 0.719 |
| lookup | joint | 1.5 | 4.587 | 0.040 | 6.938 | 11.960 | 0.869 |
| lookup | joint | 2 | 4.573 | 0.040 | 6.924 | 11.937 | 0.870 |
| lookup | joint | 3 | 4.573 | 0.040 | 6.924 | 11.937 | 0.870 |
| predicted | independent | -2 | 9.284 | 0.227 | 5.873 | 22.011 | 0.790 |
| predicted | independent | -1 | 9.894 | 0.227 | 7.522 | 20.162 | 0.681 |
| predicted | independent | -0.5 | 10.052 | 0.227 | 7.669 | 19.614 | 0.651 |
| predicted | independent | -0.25 | 10.098 | 0.227 | 7.742 | 19.530 | 0.644 |
| predicted | independent | 0 | 9.763 | 0.209 | 7.690 | 18.475 | 0.631 |
| predicted | independent | 0.1 | 9.512 | 0.209 | 7.566 | 18.250 | 0.640 |
| predicted | independent | 0.2 | 9.639 | 0.216 | 7.647 | 18.206 | 0.631 |
| predicted | independent | 0.3 | 9.636 | 0.215 | 7.645 | 18.132 | 0.629 |
| predicted | independent | 0.5 | 9.428 | 0.189 | 7.486 | 17.419 | 0.617 |
| predicted | independent | 0.75 | 8.831 | 0.165 | 7.244 | 16.026 | 0.604 |
| predicted | independent | 1 | 8.131 | 0.105 | 6.872 | 14.701 | 0.599 |
| predicted | independent | 1.5 | 6.346 | 0.017 | 6.192 | 11.167 | 0.585 |
| predicted | independent | 2 | 2.941 | 0.007 | 4.825 | 4.683 | 0.530 |
| predicted | independent | 3 | 2.819 | 0.007 | 4.728 | 4.482 | 0.530 |
| predicted | joint | -2 | 10.184 | 0.249 | 7.402 | 22.914 | 0.749 |
| predicted | joint | -1 | 10.629 | 0.251 | 7.937 | 21.317 | 0.670 |
| predicted | joint | -0.5 | 10.750 | 0.261 | 8.076 | 20.837 | 0.646 |
| predicted | joint | -0.25 | 10.786 | 0.265 | 8.139 | 20.832 | 0.643 |
| predicted | joint | 0 | 10.666 | 0.257 | 8.205 | 20.352 | 0.636 |
| predicted | joint | 0.1 | 10.598 | 0.259 | 8.216 | 20.352 | 0.641 |
| predicted | joint | 0.2 | 10.605 | 0.265 | 8.244 | 20.276 | 0.638 |
| predicted | joint | 0.3 | 10.611 | 0.269 | 8.259 | 20.236 | 0.636 |
| predicted | joint | 0.5 | 10.292 | 0.236 | 8.161 | 19.838 | 0.645 |
| predicted | joint | 0.75 | 9.879 | 0.203 | 8.182 | 19.594 | 0.667 |
| predicted | joint | 1 | 9.496 | 0.194 | 8.130 | 19.383 | 0.689 |
| predicted | joint | 1.5 | 7.960 | 0.122 | 7.711 | 17.717 | 0.744 |
| predicted | joint | 2 | 5.493 | 0.127 | 7.622 | 16.305 | 0.993 |
| predicted | joint | 3 | 5.405 | 0.127 | 7.558 | 16.312 | 1.008 |
| predicted_sum+low | independent | -2 | 9.612 | 0.224 | 6.151 | 29.674 | 1.029 |
| predicted_sum+low | independent | -1 | 10.189 | 0.223 | 7.766 | 27.884 | 0.914 |
| predicted_sum+low | independent | -0.5 | 10.412 | 0.224 | 8.134 | 27.304 | 0.874 |
| predicted_sum+low | independent | -0.25 | 10.382 | 0.220 | 8.217 | 26.962 | 0.865 |
| predicted_sum+low | independent | 0 | 9.750 | 0.190 | 8.003 | 25.621 | 0.877 |
| predicted_sum+low | independent | 0.1 | 9.477 | 0.189 | 7.864 | 25.276 | 0.893 |
| predicted_sum+low | independent | 0.2 | 9.454 | 0.192 | 7.855 | 24.981 | 0.886 |
| predicted_sum+low | independent | 0.3 | 9.370 | 0.191 | 7.832 | 24.872 | 0.890 |
| predicted_sum+low | independent | 0.5 | 9.059 | 0.168 | 7.618 | 24.069 | 0.890 |
| predicted_sum+low | independent | 0.75 | 8.318 | 0.145 | 7.210 | 22.333 | 0.897 |
| predicted_sum+low | independent | 1 | 7.534 | 0.094 | 6.770 | 20.797 | 0.925 |
| predicted_sum+low | independent | 1.5 | 5.803 | 0.016 | 6.025 | 16.996 | 0.976 |
| predicted_sum+low | independent | 2 | 3.139 | 0.007 | 5.037 | 11.591 | 1.230 |
| predicted_sum+low | independent | 3 | 3.082 | 0.007 | 5.000 | 11.489 | 1.241 |
| predicted_sum+low | joint | -2 | 10.550 | 0.247 | 7.717 | 30.594 | 0.965 |
| predicted_sum+low | joint | -1 | 11.076 | 0.249 | 8.279 | 28.921 | 0.871 |
| predicted_sum+low | joint | -0.5 | 11.253 | 0.260 | 8.630 | 28.382 | 0.840 |
| predicted_sum+low | joint | -0.25 | 11.265 | 0.260 | 8.760 | 28.209 | 0.834 |
| predicted_sum+low | joint | 0 | 10.876 | 0.240 | 8.748 | 27.440 | 0.842 |
| predicted_sum+low | joint | 0.1 | 10.746 | 0.238 | 8.734 | 27.288 | 0.848 |
| predicted_sum+low | joint | 0.2 | 10.657 | 0.237 | 8.687 | 27.129 | 0.850 |
| predicted_sum+low | joint | 0.3 | 10.573 | 0.236 | 8.702 | 27.032 | 0.854 |
| predicted_sum+low | joint | 0.5 | 10.181 | 0.205 | 8.590 | 26.465 | 0.870 |
| predicted_sum+low | joint | 0.75 | 9.966 | 0.199 | 8.683 | 25.867 | 0.871 |
| predicted_sum+low | joint | 1 | 9.437 | 0.182 | 8.524 | 25.256 | 0.902 |
| predicted_sum+low | joint | 1.5 | 7.882 | 0.114 | 8.030 | 23.017 | 0.976 |
| predicted_sum+low | joint | 2 | 5.673 | 0.122 | 7.706 | 20.897 | 1.229 |
| predicted_sum+low | joint | 3 | 5.602 | 0.123 | 7.671 | 20.857 | 1.242 |

Joint − independent at matched spending (per seed, interpolated along the other rule's curve; only seeds whose spending lies inside that curve; raw differences, so for cost per engaged lower is better):

| Rule | Comparison | Seeds inside | E1 | P1 | depth | cost_per_engaged |
|---|---|---|---|---|---|---|
| lookup | joint at the independent rule's spending | 20/20 | +0.47 [+0.43, +0.52] | -0.01 [-0.02, -0.01] | +0.61 [+0.58, +0.64] | -0.04 [-0.05, -0.04] |
| lookup | independent at the joint rule's spending | 20/20 | +0.63 [+0.59, +0.67] | -0.02 [-0.02, -0.02] | +0.59 [+0.57, +0.62] | -0.06 [-0.06, -0.05] |
| predicted | joint at the independent rule's spending | 20/20 | -1.10 [-1.20, -0.99] | -0.05 [-0.07, -0.04] | +0.21 [+0.12, +0.30] | +0.09 [+0.08, +0.10] |
| predicted | independent at the joint rule's spending | 20/20 | +0.82 [+0.74, +0.89] | +0.03 [+0.03, +0.04] | +0.69 [+0.63, +0.74] | -0.05 [-0.06, -0.05] |
| predicted_sum+low | joint at the independent rule's spending | 20/20 | -0.04 [-0.14, +0.05] | -0.00 [-0.01, +0.00] | +0.45 [+0.38, +0.53] | +0.01 [-0.00, +0.02] |
| predicted_sum+low | independent at the joint rule's spending | 20/20 | +0.54 [+0.44, +0.64] | +0.02 [+0.01, +0.02] | +0.78 [+0.69, +0.86] | -0.04 [-0.05, -0.03] |

Pareto frontier of the deployable rules and the frozen learners on E1, P1, depth, cost_per_bundle (cost per bundle lower is better; levels, descriptive):

| Rule | E1 | P1 | depth | cost_per_bundle |
|---|---|---|---|---|
| joint:predicted_sum@-0.25+low | 11.265 | 0.260 | 8.760 | 28.209 |
| joint:predicted_burn+low | 11.105 | 0.255 | 8.511 | 26.280 |
| joint:predicted+low | 11.103 | 0.257 | 8.517 | 27.886 |
| MAPPO_CF_silent C10 | 11.051 | 0.376 | 8.840 | 23.695 |
| joint:predicted@-0.25 | 10.786 | 0.265 | 8.139 | 20.832 |
| joint:predicted | 10.666 | 0.257 | 8.205 | 20.352 |
| joint:predicted@0.3 | 10.611 | 0.269 | 8.259 | 20.236 |
| strict_IPPO C00 | 10.541 | 0.313 | 6.949 | 22.660 |
| priority.ordinary.provide:predicted | 10.494 | 0.246 | 8.112 | 20.036 |
| joint:predicted_sum | 10.491 | 0.240 | 8.504 | 19.941 |
| joint:predicted_burn_own | 10.415 | 0.238 | 7.985 | 18.529 |
| rotating.cheap.provide:predicted_sum | 10.391 | 0.236 | 8.524 | 19.904 |
| joint:predicted_burn | 10.383 | 0.239 | 7.956 | 18.097 |
| priority.ordinary.provide:predicted_sum | 10.340 | 0.232 | 8.374 | 19.678 |
| joint:predicted@0.5 | 10.292 | 0.236 | 8.161 | 19.838 |
| rotating.ordinary.provide:predicted_sum | 10.217 | 0.226 | 8.411 | 19.584 |
| priority.ordinary.none:predicted_sum | 9.658 | 0.200 | 7.763 | 17.976 |
| independent:predicted_burn | 9.533 | 0.195 | 7.306 | 15.198 |
| joint:predicted@1 | 9.496 | 0.194 | 8.130 | 19.383 |
| independent:predicted_burn_own | 9.483 | 0.195 | 7.431 | 16.453 |
| independent:predicted_sum | 9.438 | 0.189 | 7.777 | 17.852 |
| independent:predicted@0.5 | 9.428 | 0.189 | 7.486 | 17.419 |
| independent:predicted@1 | 8.131 | 0.105 | 6.872 | 14.701 |
| joint:predicted@1.5 | 7.960 | 0.122 | 7.711 | 17.717 |
| independent:allowed_burn | 6.757 | 0.023 | 3.725 | 13.386 |
| independent:allowed_burn_own | 6.746 | 0.023 | 3.770 | 14.625 |
| independent:lookup@0.5 | 6.453 | 0.037 | 4.073 | 14.468 |
| independent:predicted@1.5 | 6.346 | 0.017 | 6.192 | 11.167 |
| independent:lookup@0.75 | 6.127 | 0.033 | 3.757 | 13.266 |
| independent:lookup@1 | 5.686 | 0.022 | 3.565 | 12.332 |
| joint:predicted@2 | 5.493 | 0.127 | 7.622 | 16.305 |
| joint:lookup@1.5 | 4.587 | 0.040 | 6.938 | 11.960 |
| joint:lookup@2 | 4.573 | 0.040 | 6.924 | 11.937 |
| joint:lookup@3 | 4.573 | 0.040 | 6.924 | 11.937 |
| independent:predicted@2 | 2.941 | 0.007 | 4.825 | 4.683 |
| independent:lookup@1.5 | 2.845 | 0.002 | 4.939 | 4.449 |
| independent:lookup@2 | 2.845 | 0.002 | 4.938 | 4.447 |
| independent:lookup@3 | 2.845 | 0.002 | 4.938 | 4.447 |
| independent:predicted@3 | 2.819 | 0.007 | 4.728 | 4.482 |
| null | 0.781 | 0.000 | 1.025 | 0.000 |

- deployable rules better than **IPPO_CF_strict C10** on every metric at once: **none**
- deployable rules better than **MAPPO_CF_silent C10** on every metric at once: **none**
- deployable rules better than **strict_IPPO C00** on every metric at once: **none**
- deployable rules better than **best_fixed** on every metric at once: joint:predicted_sum@-0.25+low, joint:predicted_sum@-0.5+low, joint:predicted_burn+low, joint:predicted+low, joint:predicted_burn_own+low, joint:predicted_sum+low, joint:predicted@-0.25, joint:predicted@-0.5 (+131 more)

### 3. Burn posterior: own decoy log − shared decoy log

| Rule | E1 | P1 | depth | cost_per_bundle |
|---|---|---|---|---|
| independent:allowed_burn | -0.01 [-0.04, +0.02] | -0.00 [-0.00, +0.00] | +0.04 [+0.03, +0.06] | +1.24 [+1.18, +1.29] |
| independent:lookup_burn | -0.21 [-0.24, -0.17] | -0.01 [-0.01, -0.00] | -0.02 [-0.04, -0.01] | +0.79 [+0.72, +0.85] |
| independent:predicted_burn | -0.05 [-0.10, +0.00] | -0.00 [-0.00, +0.00] | +0.12 [+0.09, +0.16] | +1.25 [+1.18, +1.33] |
| independent:lookup_burn+low | -0.33 [-0.36, -0.30] | -0.01 [-0.01, -0.00] | -0.08 [-0.10, -0.06] | +0.42 [+0.37, +0.47] |
| independent:predicted_burn+low | -0.26 [-0.30, -0.21] | -0.00 [-0.01, -0.00] | -0.01 [-0.04, +0.02] | +0.70 [+0.64, +0.75] |
| joint:allowed_burn | +0.04 [+0.02, +0.06] | -0.00 [-0.00, -0.00] | +0.08 [+0.06, +0.10] | +0.50 [+0.45, +0.56] |
| joint:lookup_burn | -0.05 [-0.07, -0.02] | -0.00 [-0.01, -0.00] | +0.02 [+0.01, +0.04] | +0.30 [+0.25, +0.35] |
| joint:predicted_burn | +0.03 [+0.01, +0.06] | -0.00 [-0.00, +0.00] | +0.03 [+0.01, +0.05] | +0.43 [+0.38, +0.48] |
| joint:lookup_burn+low | -0.11 [-0.13, -0.09] | -0.01 [-0.01, -0.00] | +0.01 [-0.01, +0.03] | +0.19 [+0.15, +0.22] |
| joint:predicted_burn+low | -0.05 [-0.07, -0.02] | -0.00 [-0.00, +0.00] | -0.01 [-0.03, +0.00] | +0.30 [+0.27, +0.33] |

Calibration under independent:predicted_burn_own. 'All logged': every active attack the posterior has logged, per tick (own log: every honeypot that logged it, also long after it left). 'In view': only the decision-relevant pairs, once per (honeypot, attack) with the attack in that honeypot's view at decision time; this is the comparison of the two logs.

| Posterior | Pairs | Observations | Exposed share | Brier | Brier of the base rate | ECE |
|---|---|---|---|---|---|---|
| shared log | all logged | 277569 | 0.210 | 0.0599 | 0.1659 | 0.0049 |
| own log (per honeypot) | all logged | 362304 | 0.234 | 0.1279 | 0.1791 | 0.0704 |
| shared log | in view | 262005 | 0.212 | 0.0600 | 0.1670 | 0.0043 |
| own log (per honeypot) | in view | 257793 | 0.215 | 0.1238 | 0.1690 | 0.0690 |

## CasinoLimit, goal privesc

Regression: 520/520 (rule, fold, seed) results of the audit run are identical to the Stage 2 run (26 shared rules).

### 1. Coordination factorial

Levels of the 8 combinations (slot.denied.partner; rotating.ordinary.none = independent, priority.cheap.provide = joint):

| Level | Combination | E1 | P1 | depth | cost_per_bundle | cost_per_engaged |
|---|---|---|---|---|---|---|
| allowed | rotating.ordinary.none | 10.791 | 0.005 | 5.949 | 19.922 | 0.618 |
| allowed | rotating.ordinary.provide | 14.831 | 0.059 | 7.090 | 34.091 | 0.768 |
| allowed | rotating.cheap.none | 10.791 | 0.005 | 5.949 | 19.922 | 0.618 |
| allowed | rotating.cheap.provide | 14.831 | 0.059 | 7.091 | 34.091 | 0.768 |
| allowed | priority.ordinary.none | 10.791 | 0.005 | 5.949 | 19.922 | 0.618 |
| allowed | priority.ordinary.provide | 14.831 | 0.059 | 7.090 | 34.091 | 0.768 |
| allowed | priority.cheap.none | 10.791 | 0.005 | 5.949 | 19.922 | 0.618 |
| allowed | priority.cheap.provide | 14.831 | 0.059 | 7.091 | 34.091 | 0.768 |
| lookup | rotating.ordinary.none | 14.380 | 0.006 | 6.769 | 13.810 | 0.321 |
| lookup | rotating.ordinary.provide | 16.725 | 0.034 | 7.318 | 22.826 | 0.458 |
| lookup | rotating.cheap.none | 14.380 | 0.006 | 6.769 | 13.810 | 0.321 |
| lookup | rotating.cheap.provide | 16.725 | 0.034 | 7.318 | 22.826 | 0.458 |
| lookup | priority.ordinary.none | 14.380 | 0.006 | 6.769 | 13.810 | 0.321 |
| lookup | priority.ordinary.provide | 16.725 | 0.034 | 7.318 | 22.826 | 0.458 |
| lookup | priority.cheap.none | 14.380 | 0.006 | 6.769 | 13.810 | 0.321 |
| lookup | priority.cheap.provide | 16.725 | 0.034 | 7.318 | 22.826 | 0.458 |
| predicted | rotating.ordinary.none | 15.392 | 0.007 | 6.945 | 13.572 | 0.294 |
| predicted | rotating.ordinary.provide | 17.285 | 0.009 | 7.373 | 21.369 | 0.414 |
| predicted | rotating.cheap.none | 15.392 | 0.007 | 6.945 | 13.572 | 0.294 |
| predicted | rotating.cheap.provide | 17.285 | 0.009 | 7.373 | 21.369 | 0.414 |
| predicted | priority.ordinary.none | 15.392 | 0.007 | 6.945 | 13.572 | 0.294 |
| predicted | priority.ordinary.provide | 17.285 | 0.009 | 7.373 | 21.369 | 0.414 |
| predicted | priority.cheap.none | 15.392 | 0.007 | 6.945 | 13.572 | 0.294 |
| predicted | priority.cheap.provide | 17.285 | 0.009 | 7.373 | 21.369 | 0.414 |
| predicted_sum | rotating.ordinary.none | 16.929 | 0.007 | 7.231 | 13.346 | 0.263 |
| predicted_sum | rotating.ordinary.provide | 17.826 | 0.008 | 7.442 | 19.858 | 0.373 |
| predicted_sum | rotating.cheap.none | 16.929 | 0.007 | 7.231 | 13.346 | 0.263 |
| predicted_sum | rotating.cheap.provide | 17.826 | 0.008 | 7.442 | 19.858 | 0.373 |
| predicted_sum | priority.ordinary.none | 16.929 | 0.007 | 7.231 | 13.346 | 0.263 |
| predicted_sum | priority.ordinary.provide | 17.826 | 0.008 | 7.442 | 19.858 | 0.373 |
| predicted_sum | priority.cheap.none | 16.929 | 0.007 | 7.231 | 13.346 | 0.263 |
| predicted_sum | priority.cheap.provide | 17.826 | 0.008 | 7.442 | 19.858 | 0.373 |
| tech | rotating.ordinary.none | 11.896 | 0.014 | 6.457 | 20.716 | 0.585 |
| tech | rotating.ordinary.provide | 19.967 | 0.139 | 8.455 | 36.201 | 0.608 |
| tech | rotating.cheap.none | 11.896 | 0.014 | 6.457 | 20.716 | 0.585 |
| tech | rotating.cheap.provide | 19.970 | 0.139 | 8.455 | 36.203 | 0.608 |
| tech | priority.ordinary.none | 11.896 | 0.014 | 6.457 | 20.716 | 0.585 |
| tech | priority.ordinary.provide | 19.967 | 0.139 | 8.455 | 36.201 | 0.608 |
| tech | priority.cheap.none | 11.896 | 0.014 | 6.457 | 20.716 | 0.585 |
| tech | priority.cheap.provide | 19.970 | 0.139 | 8.455 | 36.203 | 0.608 |

Effect of each part (paired by seed; E1 / P1 / depth / cost per bundle):

| Level | Part | Added to independent | Removed from joint (joint − without) | Main effect (mean of 4 pairs) |
|---|---|---|---|---|
| allowed | slot | +0.00 / +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 / +0.00 |
| allowed | denied | +0.00 [-0.00, +0.00] / +0.00 / +0.00 [-0.00, +0.00] / +0.00 [-0.00, +0.00] | +0.00 [-0.00, +0.00] / +0.00 / +0.00 [-0.00, +0.00] / +0.00 [+0.00, +0.00] | +0.00 [-0.00, +0.00] / +0.00 / +0.00 [-0.00, +0.00] / +0.00 [+0.00, +0.00] |
| allowed | partner | +4.04 [+3.92, +4.15] / +0.05 [+0.05, +0.06] / +1.14 [+1.10, +1.18] / +14.17 [+14.12, +14.22] | +4.04 [+3.92, +4.15] / +0.05 [+0.05, +0.06] / +1.14 [+1.10, +1.18] / +14.17 [+14.12, +14.22] | +4.04 [+3.92, +4.15] / +0.05 [+0.05, +0.06] / +1.14 [+1.10, +1.18] / +14.17 [+14.12, +14.22] |
| allowed | **all three** (joint − independent) | +4.04 [+3.92, +4.15] / +0.05 [+0.05, +0.06] / +1.14 [+1.10, +1.18] / +14.17 [+14.12, +14.22] | | |
| lookup | slot | +0.00 / +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 / +0.00 |
| lookup | denied | +0.00 / +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 / +0.00 |
| lookup | partner | +2.34 [+2.22, +2.47] / +0.03 [+0.03, +0.03] / +0.55 [+0.52, +0.58] / +9.02 [+9.00, +9.03] | +2.34 [+2.22, +2.47] / +0.03 [+0.03, +0.03] / +0.55 [+0.52, +0.58] / +9.02 [+9.00, +9.03] | +2.34 [+2.22, +2.47] / +0.03 [+0.03, +0.03] / +0.55 [+0.52, +0.58] / +9.02 [+9.00, +9.03] |
| lookup | **all three** (joint − independent) | +2.34 [+2.22, +2.47] / +0.03 [+0.03, +0.03] / +0.55 [+0.52, +0.58] / +9.02 [+9.00, +9.03] | | |
| predicted | slot | +0.00 / +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 / +0.00 |
| predicted | denied | +0.00 / +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 / +0.00 |
| predicted | partner | +1.89 [+1.78, +2.01] / +0.00 [+0.00, +0.00] / +0.43 [+0.40, +0.45] / +7.80 [+7.76, +7.83] | +1.89 [+1.78, +2.01] / +0.00 [+0.00, +0.00] / +0.43 [+0.40, +0.45] / +7.80 [+7.76, +7.83] | +1.89 [+1.78, +2.01] / +0.00 [+0.00, +0.00] / +0.43 [+0.40, +0.45] / +7.80 [+7.76, +7.83] |
| predicted | **all three** (joint − independent) | +1.89 [+1.78, +2.01] / +0.00 [+0.00, +0.00] / +0.43 [+0.40, +0.45] / +7.80 [+7.76, +7.83] | | |
| predicted_sum | slot | +0.00 / +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 / +0.00 |
| predicted_sum | denied | +0.00 / +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 / +0.00 |
| predicted_sum | partner | +0.90 [+0.84, +0.96] / +0.00 [+0.00, +0.00] / +0.21 [+0.20, +0.22] / +6.51 [+6.48, +6.54] | +0.90 [+0.84, +0.96] / +0.00 [+0.00, +0.00] / +0.21 [+0.20, +0.22] / +6.51 [+6.48, +6.54] | +0.90 [+0.84, +0.96] / +0.00 [+0.00, +0.00] / +0.21 [+0.20, +0.22] / +6.51 [+6.48, +6.54] |
| predicted_sum | **all three** (joint − independent) | +0.90 [+0.84, +0.96] / +0.00 [+0.00, +0.00] / +0.21 [+0.20, +0.22] / +6.51 [+6.48, +6.54] | | |
| tech | slot | +0.00 / +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 / +0.00 |
| tech | denied | +0.00 / +0.00 / +0.00 / +0.00 [+0.00, +0.00] | +0.00 [-0.00, +0.01] / +0.00 [-0.00, +0.00] / +0.00 [-0.00, +0.00] / +0.00 [-0.00, +0.01] | +0.00 [-0.00, +0.00] / +0.00 [-0.00, +0.00] / +0.00 [-0.00, +0.00] / +0.00 [-0.00, +0.00] |
| tech | partner | +8.07 [+7.82, +8.32] / +0.13 [+0.12, +0.13] / +2.00 [+1.95, +2.05] / +15.49 [+15.36, +15.61] | +8.07 [+7.82, +8.32] / +0.13 [+0.12, +0.13] / +2.00 [+1.95, +2.05] / +15.49 [+15.36, +15.61] | +8.07 [+7.82, +8.32] / +0.13 [+0.12, +0.13] / +2.00 [+1.95, +2.05] / +15.49 [+15.36, +15.61] |
| tech | **all three** (joint − independent) | +8.07 [+7.82, +8.32] / +0.13 [+0.12, +0.13] / +2.00 [+1.95, +2.05] / +15.49 [+15.36, +15.61] | | |

### 2. Matched spending

Spending curves (price 0 = the rule itself; each price makes a high response worth price × 0.4 less against a cheap one; a negative price is a subsidy, so the rule spends more; partner provision is not priced):

| Rule | Coordination | Price | E1 | P1 | depth | cost_per_bundle | cost_per_engaged |
|---|---|---|---|---|---|---|---|
| lookup | independent | -2 | 4.912 | 0.039 | 3.864 | 63.934 | 4.339 |
| lookup | independent | -1 | 14.352 | 0.021 | 7.006 | 26.146 | 0.607 |
| lookup | independent | -0.5 | 14.610 | 0.007 | 6.979 | 18.096 | 0.413 |
| lookup | independent | -0.25 | 14.379 | 0.006 | 6.769 | 13.957 | 0.325 |
| lookup | independent | 0 | 14.380 | 0.006 | 6.769 | 13.810 | 0.321 |
| lookup | independent | 0.1 | 14.460 | 0.006 | 6.753 | 13.392 | 0.311 |
| lookup | independent | 0.2 | 14.460 | 0.006 | 6.753 | 13.392 | 0.311 |
| lookup | independent | 0.3 | 14.460 | 0.006 | 6.753 | 13.362 | 0.310 |
| lookup | independent | 0.5 | 14.460 | 0.006 | 6.753 | 13.362 | 0.310 |
| lookup | independent | 0.75 | 14.504 | 0.006 | 6.742 | 12.761 | 0.296 |
| lookup | independent | 1 | 14.504 | 0.006 | 6.742 | 12.761 | 0.296 |
| lookup | independent | 1.5 | 14.504 | 0.006 | 6.737 | 12.671 | 0.294 |
| lookup | independent | 2 | 14.504 | 0.006 | 6.737 | 12.671 | 0.294 |
| lookup | independent | 3 | 14.504 | 0.006 | 6.737 | 12.671 | 0.294 |
| lookup | joint | -2 | 5.133 | 0.040 | 3.989 | 64.101 | 4.166 |
| lookup | joint | -1 | 15.235 | 0.022 | 7.212 | 30.257 | 0.663 |
| lookup | joint | -0.5 | 16.418 | 0.036 | 7.415 | 25.353 | 0.515 |
| lookup | joint | -0.25 | 16.717 | 0.034 | 7.318 | 22.969 | 0.461 |
| lookup | joint | 0 | 16.725 | 0.034 | 7.318 | 22.826 | 0.458 |
| lookup | joint | 0.1 | 16.823 | 0.034 | 7.300 | 22.434 | 0.449 |
| lookup | joint | 0.2 | 16.823 | 0.034 | 7.300 | 22.434 | 0.449 |
| lookup | joint | 0.3 | 16.823 | 0.034 | 7.300 | 22.443 | 0.449 |
| lookup | joint | 0.5 | 16.823 | 0.034 | 7.300 | 22.443 | 0.449 |
| lookup | joint | 0.75 | 16.892 | 0.034 | 7.292 | 21.859 | 0.437 |
| lookup | joint | 1 | 16.892 | 0.034 | 7.292 | 21.859 | 0.437 |
| lookup | joint | 1.5 | 16.891 | 0.034 | 7.285 | 21.788 | 0.435 |
| lookup | joint | 2 | 16.891 | 0.034 | 7.285 | 21.788 | 0.435 |
| lookup | joint | 3 | 16.891 | 0.034 | 7.285 | 21.788 | 0.435 |
| predicted | independent | -2 | 5.181 | 0.063 | 3.981 | 64.734 | 4.169 |
| predicted | independent | -1 | 14.785 | 0.037 | 7.067 | 27.259 | 0.616 |
| predicted | independent | -0.5 | 15.215 | 0.011 | 7.001 | 17.319 | 0.380 |
| predicted | independent | -0.25 | 15.419 | 0.007 | 6.997 | 14.945 | 0.323 |
| predicted | independent | 0 | 15.392 | 0.007 | 6.945 | 13.572 | 0.294 |
| predicted | independent | 0.1 | 15.357 | 0.006 | 6.908 | 13.272 | 0.288 |
| predicted | independent | 0.2 | 15.381 | 0.006 | 6.906 | 13.122 | 0.285 |
| predicted | independent | 0.3 | 15.420 | 0.006 | 6.905 | 12.972 | 0.281 |
| predicted | independent | 0.5 | 15.455 | 0.006 | 6.907 | 12.882 | 0.278 |
| predicted | independent | 0.75 | 15.456 | 0.006 | 6.907 | 12.702 | 0.274 |
| predicted | independent | 1 | 15.456 | 0.006 | 6.907 | 12.702 | 0.274 |
| predicted | independent | 1.5 | 15.456 | 0.006 | 6.907 | 12.702 | 0.274 |
| predicted | independent | 2 | 15.466 | 0.006 | 6.905 | 12.672 | 0.274 |
| predicted | independent | 3 | 15.466 | 0.006 | 6.905 | 12.672 | 0.274 |
| predicted | joint | -2 | 5.460 | 0.063 | 4.123 | 65.030 | 3.982 |
| predicted | joint | -1 | 15.581 | 0.039 | 7.276 | 31.521 | 0.676 |
| predicted | joint | -0.5 | 16.881 | 0.013 | 7.392 | 24.543 | 0.485 |
| predicted | joint | -0.25 | 17.244 | 0.012 | 7.418 | 22.607 | 0.438 |
| predicted | joint | 0 | 17.285 | 0.009 | 7.373 | 21.369 | 0.414 |
| predicted | joint | 0.1 | 17.262 | 0.008 | 7.336 | 21.124 | 0.409 |
| predicted | joint | 0.2 | 17.284 | 0.008 | 7.332 | 20.992 | 0.406 |
| predicted | joint | 0.3 | 17.331 | 0.008 | 7.333 | 20.899 | 0.404 |
| predicted | joint | 0.5 | 17.366 | 0.008 | 7.334 | 20.818 | 0.401 |
| predicted | joint | 0.75 | 17.367 | 0.008 | 7.333 | 20.690 | 0.399 |
| predicted | joint | 1 | 17.367 | 0.008 | 7.333 | 20.684 | 0.399 |
| predicted | joint | 1.5 | 17.367 | 0.008 | 7.333 | 20.684 | 0.399 |
| predicted | joint | 2 | 17.381 | 0.008 | 7.332 | 20.655 | 0.398 |
| predicted | joint | 3 | 17.381 | 0.008 | 7.332 | 20.655 | 0.398 |
| predicted_sum+low | independent | -2 | 6.524 | 0.065 | 4.500 | 93.439 | 4.776 |
| predicted_sum+low | independent | -1 | 17.667 | 0.041 | 7.513 | 53.552 | 1.011 |
| predicted_sum+low | independent | -0.5 | 17.863 | 0.016 | 7.360 | 44.510 | 0.832 |
| predicted_sum+low | independent | -0.25 | 17.931 | 0.011 | 7.358 | 42.723 | 0.796 |
| predicted_sum+low | independent | 0 | 17.908 | 0.011 | 7.335 | 41.705 | 0.778 |
| predicted_sum+low | independent | 0.1 | 17.878 | 0.011 | 7.300 | 41.445 | 0.774 |
| predicted_sum+low | independent | 0.2 | 17.886 | 0.011 | 7.295 | 41.336 | 0.772 |
| predicted_sum+low | independent | 0.3 | 17.902 | 0.011 | 7.292 | 41.237 | 0.770 |
| predicted_sum+low | independent | 0.5 | 17.918 | 0.011 | 7.292 | 41.181 | 0.768 |
| predicted_sum+low | independent | 0.75 | 17.919 | 0.011 | 7.292 | 41.047 | 0.765 |
| predicted_sum+low | independent | 1 | 17.920 | 0.011 | 7.292 | 41.044 | 0.765 |
| predicted_sum+low | independent | 1.5 | 17.920 | 0.011 | 7.292 | 41.044 | 0.765 |
| predicted_sum+low | independent | 2 | 17.927 | 0.011 | 7.291 | 41.031 | 0.765 |
| predicted_sum+low | independent | 3 | 17.927 | 0.011 | 7.291 | 41.031 | 0.765 |
| predicted_sum+low | joint | -2 | 6.807 | 0.066 | 4.627 | 93.732 | 4.596 |
| predicted_sum+low | joint | -1 | 18.076 | 0.042 | 7.615 | 56.528 | 1.043 |
| predicted_sum+low | joint | -0.5 | 18.738 | 0.016 | 7.558 | 49.446 | 0.881 |
| predicted_sum+low | joint | -0.25 | 18.877 | 0.015 | 7.577 | 47.961 | 0.849 |
| predicted_sum+low | joint | 0 | 18.820 | 0.012 | 7.546 | 46.905 | 0.833 |
| predicted_sum+low | joint | 0.1 | 18.794 | 0.012 | 7.511 | 46.678 | 0.830 |
| predicted_sum+low | joint | 0.2 | 18.804 | 0.012 | 7.506 | 46.567 | 0.827 |
| predicted_sum+low | joint | 0.3 | 18.825 | 0.012 | 7.504 | 46.497 | 0.825 |
| predicted_sum+low | joint | 0.5 | 18.842 | 0.012 | 7.504 | 46.443 | 0.824 |
| predicted_sum+low | joint | 0.75 | 18.842 | 0.012 | 7.503 | 46.338 | 0.822 |
| predicted_sum+low | joint | 1 | 18.844 | 0.012 | 7.503 | 46.331 | 0.822 |
| predicted_sum+low | joint | 1.5 | 18.844 | 0.012 | 7.503 | 46.331 | 0.822 |
| predicted_sum+low | joint | 2 | 18.851 | 0.012 | 7.503 | 46.318 | 0.821 |
| predicted_sum+low | joint | 3 | 18.851 | 0.012 | 7.503 | 46.318 | 0.821 |

Joint − independent at matched spending (per seed, interpolated along the other rule's curve; only seeds whose spending lies inside that curve; raw differences, so for cost per engaged lower is better):

| Rule | Comparison | Seeds inside | E1 | P1 | depth | cost_per_engaged |
|---|---|---|---|---|---|---|
| lookup | joint at the independent rule's spending | 0/20 | - | - | - | - |
| lookup | independent at the joint rule's spending | 20/20 | +2.05 [+1.90, +2.21] | +0.03 [+0.02, +0.03] | +0.29 [+0.26, +0.33] | -0.07 [-0.08, -0.06] |
| predicted | joint at the independent rule's spending | 0/20 | - | - | - | - |
| predicted | independent at the joint rule's spending | 20/20 | +2.27 [+2.15, +2.39] | -0.01 [-0.01, -0.01] | +0.34 [+0.32, +0.37] | -0.06 [-0.07, -0.06] |
| predicted_sum+low | joint at the independent rule's spending | 0/20 | - | - | - | - |
| predicted_sum+low | independent at the joint rule's spending | 20/20 | +0.93 [+0.84, +1.02] | -0.01 [-0.01, -0.00] | +0.12 [+0.10, +0.13] | -0.04 [-0.05, -0.04] |

Pareto frontier of the deployable rules and the frozen learners on E1, P1, depth, cost_per_bundle (cost per bundle lower is better; levels, descriptive):

| Rule | E1 | P1 | depth | cost_per_bundle |
|---|---|---|---|---|
| joint:predicted_sum@-0.25+low | 18.877 | 0.015 | 7.577 | 47.961 |
| joint:predicted_sum@2+low | 18.851 | 0.012 | 7.503 | 46.318 |
| joint:predicted_sum@3+low | 18.851 | 0.012 | 7.503 | 46.318 |
| joint:predicted_sum@1+low | 18.844 | 0.012 | 7.503 | 46.331 |
| joint:predicted_sum@1.5+low | 18.844 | 0.012 | 7.503 | 46.331 |
| joint:predicted_sum@0.5+low | 18.842 | 0.012 | 7.504 | 46.443 |
| joint:predicted_sum@0.75+low | 18.842 | 0.012 | 7.503 | 46.338 |
| joint:predicted_sum@0.3+low | 18.825 | 0.012 | 7.504 | 46.497 |
| joint:predicted_sum+low | 18.820 | 0.012 | 7.546 | 46.905 |
| joint:predicted_sum@0.2+low | 18.804 | 0.012 | 7.506 | 46.567 |
| joint:predicted_sum@0.1+low | 18.794 | 0.012 | 7.511 | 46.678 |
| joint:predicted_sum@-0.5+low | 18.738 | 0.016 | 7.558 | 49.446 |
| fixed_1 | 18.683 | 0.011 | 7.438 | 41.047 |
| joint:predicted_burn+low | 18.424 | 0.013 | 7.496 | 43.250 |
| joint:predicted_burn_own+low | 18.394 | 0.013 | 7.494 | 44.953 |
| joint:lookup_sum+low | 18.375 | 0.022 | 7.470 | 47.957 |
| joint:predicted_sum@-1+low | 18.076 | 0.042 | 7.615 | 56.528 |
| joint:lookup_burn+low | 17.956 | 0.038 | 7.435 | 43.455 |
| independent:predicted_sum@-0.25+low | 17.931 | 0.011 | 7.358 | 42.723 |
| independent:predicted_sum@2+low | 17.927 | 0.011 | 7.291 | 41.031 |
| independent:predicted_sum@3+low | 17.927 | 0.011 | 7.291 | 41.031 |
| joint:lookup_burn_own+low | 17.923 | 0.038 | 7.432 | 45.485 |
| independent:predicted_sum@1+low | 17.920 | 0.011 | 7.292 | 41.044 |
| independent:predicted_sum@1.5+low | 17.920 | 0.011 | 7.292 | 41.044 |
| independent:predicted_sum@0.75+low | 17.919 | 0.011 | 7.292 | 41.047 |
| independent:predicted_sum+low | 17.908 | 0.011 | 7.335 | 41.705 |
| rotating.ordinary.provide:predicted_sum | 17.826 | 0.008 | 7.442 | 19.858 |
| rotating.cheap.provide:predicted_sum | 17.826 | 0.008 | 7.442 | 19.858 |
| priority.ordinary.provide:predicted_sum | 17.826 | 0.008 | 7.442 | 19.858 |
| joint:predicted_sum | 17.826 | 0.008 | 7.442 | 19.858 |
| independent:predicted_sum@-1+low | 17.667 | 0.041 | 7.513 | 53.552 |
| joint:lookup_sum | 17.341 | 0.018 | 7.380 | 21.193 |
| joint:predicted@0.2 | 17.284 | 0.008 | 7.332 | 20.992 |
| joint:predicted@0.1 | 17.262 | 0.008 | 7.336 | 21.124 |
| joint:predicted@-0.25 | 17.244 | 0.012 | 7.418 | 22.607 |
| independent:predicted_sum | 16.929 | 0.007 | 7.231 | 13.346 |
| rotating.cheap.none:predicted_sum | 16.929 | 0.007 | 7.231 | 13.346 |
| priority.ordinary.none:predicted_sum | 16.929 | 0.007 | 7.231 | 13.346 |
| priority.cheap.none:predicted_sum | 16.929 | 0.007 | 7.231 | 13.346 |
| joint:lookup2_burn+low | 16.911 | 0.039 | 7.270 | 45.600 |
| joint:lookup@0.75 | 16.892 | 0.034 | 7.292 | 21.859 |
| joint:lookup@1 | 16.892 | 0.034 | 7.292 | 21.859 |
| joint:lookup@1.5 | 16.891 | 0.034 | 7.285 | 21.788 |
| joint:lookup@2 | 16.891 | 0.034 | 7.285 | 21.788 |
| joint:lookup@3 | 16.891 | 0.034 | 7.285 | 21.788 |
| joint:predicted@-0.5 | 16.881 | 0.013 | 7.392 | 24.543 |
| joint:predicted_burn_own | 16.842 | 0.009 | 7.275 | 14.013 |
| joint:lookup@0.5 | 16.823 | 0.034 | 7.300 | 22.443 |
| joint:lookup@0.1 | 16.823 | 0.034 | 7.300 | 22.434 |
| joint:lookup@0.2 | 16.823 | 0.034 | 7.300 | 22.434 |
| rotating.ordinary.provide:lookup | 16.725 | 0.034 | 7.318 | 22.826 |
| rotating.cheap.provide:lookup | 16.725 | 0.034 | 7.318 | 22.826 |
| priority.ordinary.provide:lookup | 16.725 | 0.034 | 7.318 | 22.826 |
| joint:lookup | 16.725 | 0.034 | 7.318 | 22.826 |
| joint:predicted_burn | 16.636 | 0.009 | 7.231 | 9.130 |
| joint:lookup@-0.5 | 16.418 | 0.036 | 7.415 | 25.353 |
| joint:lookup_burn_own | 16.274 | 0.035 | 7.222 | 14.659 |
| joint:lookup_burn | 16.070 | 0.034 | 7.184 | 9.306 |
| joint:predicted@-1 | 15.581 | 0.039 | 7.276 | 31.521 |
| independent:predicted_burn_own | 15.255 | 0.007 | 6.877 | 9.010 |
| independent:predicted_burn | 15.093 | 0.007 | 6.847 | 5.905 |
| joint:lookup2_burn | 15.014 | 0.035 | 6.991 | 11.594 |
| rotating.cheap.provide:allowed | 14.831 | 0.059 | 7.091 | 34.091 |
| joint:allowed | 14.831 | 0.059 | 7.091 | 34.091 |
| rotating.ordinary.provide:allowed | 14.831 | 0.059 | 7.090 | 34.091 |
| priority.ordinary.provide:allowed | 14.831 | 0.059 | 7.090 | 34.091 |
| joint:allowed_burn_own | 14.792 | 0.061 | 7.072 | 21.434 |
| joint:allowed_burn | 14.623 | 0.062 | 7.030 | 15.015 |
| independent:lookup_burn | 14.083 | 0.006 | 6.665 | 5.603 |
| joint:predicted_sum@-2+low | 6.807 | 0.066 | 4.627 | 93.732 |
| independent:predicted_sum@-2+low | 6.524 | 0.065 | 4.500 | 93.439 |
| joint:predicted@-2 | 5.460 | 0.063 | 4.123 | 65.030 |
| independent:predicted@-2 | 5.181 | 0.063 | 3.981 | 64.734 |
| fixed_2 | 3.412 | 0.074 | 3.107 | 104.064 |
| null | 1.833 | 0.007 | 1.835 | 0.000 |

- deployable rules better than **best_fixed** on every metric at once: **none**

### 3. Burn posterior: own decoy log − shared decoy log

| Rule | E1 | P1 | depth | cost_per_bundle |
|---|---|---|---|---|
| independent:allowed_burn | +0.11 [+0.06, +0.16] | -0.00 [-0.00, +0.00] | +0.04 [+0.02, +0.05] | +4.82 [+4.74, +4.90] |
| independent:lookup_burn | +0.17 [+0.14, +0.21] | +0.00 | +0.03 [+0.02, +0.04] | +3.28 [+3.22, +3.33] |
| independent:predicted_burn | +0.16 [+0.12, +0.20] | +0.00 [-0.00, +0.00] | +0.03 [+0.02, +0.04] | +3.10 [+3.05, +3.16] |
| independent:lookup_burn+low | -0.06 [-0.08, -0.04] | +0.00 | -0.01 [-0.02, -0.01] | +0.14 [+0.14, +0.14] |
| independent:predicted_burn+low | -0.06 [-0.08, -0.03] | +0.00 | -0.01 [-0.02, -0.01] | +0.12 [+0.11, +0.12] |
| joint:allowed_burn | +0.17 [+0.11, +0.22] | -0.00 [-0.00, +0.00] | +0.04 [+0.03, +0.06] | +6.42 [+6.25, +6.59] |
| joint:lookup_burn | +0.20 [+0.16, +0.25] | +0.00 [-0.00, +0.00] | +0.04 [+0.03, +0.05] | +5.35 [+5.17, +5.54] |
| joint:predicted_burn | +0.21 [+0.17, +0.25] | +0.00 [-0.00, +0.00] | +0.04 [+0.03, +0.05] | +4.88 [+4.77, +5.00] |
| joint:lookup_burn+low | -0.03 [-0.05, -0.02] | +0.00 [-0.00, +0.00] | -0.00 [-0.00, -0.00] | +2.03 [+1.96, +2.10] |
| joint:predicted_burn+low | -0.03 [-0.05, -0.01] | +0.00 [-0.00, +0.00] | -0.00 [-0.01, +0.00] | +1.70 [+1.65, +1.76] |

Calibration under independent:predicted_burn_own. 'All logged': every active attack the posterior has logged, per tick (own log: every honeypot that logged it, also long after it left). 'In view': only the decision-relevant pairs, once per (honeypot, attack) with the attack in that honeypot's view at decision time; this is the comparison of the two logs.

| Posterior | Pairs | Observations | Exposed share | Brier | Brier of the base rate | ECE |
|---|---|---|---|---|---|---|
| shared log | all logged | 759613 | 0.557 | 0.0404 | 0.2467 | 0.0010 |
| own log (per honeypot) | all logged | 1219282 | 0.625 | 0.2612 | 0.2343 | 0.2366 |
| shared log | in view | 759613 | 0.557 | 0.0404 | 0.2467 | 0.0010 |
| own log (per honeypot) | in view | 759598 | 0.557 | 0.2355 | 0.2467 | 0.2028 |

## CasinoLimit, no goal

Regression: 520/520 (rule, fold, seed) results of the audit run are identical to the Stage 2 run (26 shared rules).

### 1. Coordination factorial

Levels of the 8 combinations (slot.denied.partner; rotating.ordinary.none = independent, priority.cheap.provide = joint):

| Level | Combination | E1 | depth | cost_per_bundle | cost_per_engaged |
|---|---|---|---|---|---|
| allowed | rotating.ordinary.none | 11.222 | 6.124 | 32.786 | 0.978 |
| allowed | rotating.ordinary.provide | 16.270 | 7.525 | 56.590 | 1.163 |
| allowed | rotating.cheap.none | 11.223 | 6.124 | 32.788 | 0.978 |
| allowed | rotating.cheap.provide | 16.271 | 7.525 | 56.592 | 1.163 |
| allowed | priority.ordinary.none | 11.222 | 6.124 | 32.786 | 0.978 |
| allowed | priority.ordinary.provide | 16.270 | 7.525 | 56.590 | 1.163 |
| allowed | priority.cheap.none | 11.223 | 6.124 | 32.788 | 0.978 |
| allowed | priority.cheap.provide | 16.271 | 7.525 | 56.592 | 1.163 |
| lookup | rotating.ordinary.none | 15.394 | 7.104 | 21.484 | 0.468 |
| lookup | rotating.ordinary.provide | 18.608 | 7.830 | 37.673 | 0.683 |
| lookup | rotating.cheap.none | 15.394 | 7.104 | 21.484 | 0.468 |
| lookup | rotating.cheap.provide | 18.608 | 7.830 | 37.673 | 0.683 |
| lookup | priority.ordinary.none | 15.394 | 7.104 | 21.484 | 0.468 |
| lookup | priority.ordinary.provide | 18.608 | 7.830 | 37.673 | 0.683 |
| lookup | priority.cheap.none | 15.394 | 7.104 | 21.484 | 0.468 |
| lookup | priority.cheap.provide | 18.608 | 7.830 | 37.673 | 0.683 |
| predicted | rotating.ordinary.none | 16.394 | 7.266 | 22.925 | 0.467 |
| predicted | rotating.ordinary.provide | 19.272 | 7.894 | 34.052 | 0.591 |
| predicted | rotating.cheap.none | 16.394 | 7.266 | 22.925 | 0.467 |
| predicted | rotating.cheap.provide | 19.272 | 7.894 | 34.052 | 0.591 |
| predicted | priority.ordinary.none | 16.394 | 7.266 | 22.925 | 0.467 |
| predicted | priority.ordinary.provide | 19.272 | 7.894 | 34.052 | 0.591 |
| predicted | priority.cheap.none | 16.394 | 7.266 | 22.925 | 0.467 |
| predicted | priority.cheap.provide | 19.272 | 7.894 | 34.052 | 0.591 |
| predicted_sum | rotating.ordinary.none | 18.104 | 7.581 | 22.674 | 0.419 |
| predicted_sum | rotating.ordinary.provide | 19.953 | 7.987 | 32.138 | 0.539 |
| predicted_sum | rotating.cheap.none | 18.104 | 7.581 | 22.674 | 0.419 |
| predicted_sum | rotating.cheap.provide | 19.953 | 7.987 | 32.138 | 0.539 |
| predicted_sum | priority.ordinary.none | 18.104 | 7.581 | 22.674 | 0.419 |
| predicted_sum | priority.ordinary.provide | 19.953 | 7.987 | 32.138 | 0.539 |
| predicted_sum | priority.cheap.none | 18.104 | 7.581 | 22.674 | 0.419 |
| predicted_sum | priority.cheap.provide | 19.953 | 7.987 | 32.138 | 0.539 |
| tech | rotating.ordinary.none | 12.121 | 6.561 | 33.031 | 0.915 |
| tech | rotating.ordinary.provide | 21.324 | 8.864 | 57.279 | 0.896 |
| tech | rotating.cheap.none | 12.121 | 6.561 | 33.032 | 0.915 |
| tech | rotating.cheap.provide | 21.325 | 8.864 | 57.280 | 0.896 |
| tech | priority.ordinary.none | 12.121 | 6.561 | 33.031 | 0.915 |
| tech | priority.ordinary.provide | 21.324 | 8.864 | 57.279 | 0.896 |
| tech | priority.cheap.none | 12.121 | 6.561 | 33.032 | 0.915 |
| tech | priority.cheap.provide | 21.325 | 8.864 | 57.280 | 0.896 |

Effect of each part (paired by seed; E1 / P1 / depth / cost per bundle):

| Level | Part | Added to independent | Removed from joint (joint − without) | Main effect (mean of 4 pairs) |
|---|---|---|---|---|
| allowed | slot | +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 |
| allowed | denied | +0.00 [+0.00, +0.00] / +0.00 [+0.00, +0.00] / +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] / +0.00 [+0.00, +0.00] / +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] / +0.00 [+0.00, +0.00] / +0.00 [+0.00, +0.00] |
| allowed | partner | +5.05 [+4.89, +5.20] / +1.40 [+1.35, +1.45] / +23.80 [+23.79, +23.81] | +5.05 [+4.89, +5.20] / +1.40 [+1.35, +1.45] / +23.80 [+23.79, +23.81] | +5.05 [+4.89, +5.20] / +1.40 [+1.35, +1.45] / +23.80 [+23.79, +23.81] |
| allowed | **all three** (joint − independent) | +5.05 [+4.89, +5.20] / +1.40 [+1.35, +1.45] / +23.81 [+23.80, +23.81] | | |
| lookup | slot | +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 |
| lookup | denied | +0.00 / +0.00 / +0.00 [+0.00, +0.00] | +0.00 / +0.00 / +0.00 [+0.00, +0.00] | +0.00 / +0.00 / +0.00 [+0.00, +0.00] |
| lookup | partner | +3.21 [+3.06, +3.37] / +0.73 [+0.69, +0.76] / +16.19 [+16.18, +16.19] | +3.21 [+3.06, +3.37] / +0.73 [+0.69, +0.76] / +16.19 [+16.18, +16.19] | +3.21 [+3.06, +3.37] / +0.73 [+0.69, +0.76] / +16.19 [+16.18, +16.19] |
| lookup | **all three** (joint − independent) | +3.21 [+3.06, +3.37] / +0.73 [+0.69, +0.76] / +16.19 [+16.18, +16.19] | | |
| predicted | slot | +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 |
| predicted | denied | +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 |
| predicted | partner | +2.88 [+2.72, +3.04] / +0.63 [+0.59, +0.66] / +11.13 [+11.09, +11.16] | +2.88 [+2.72, +3.04] / +0.63 [+0.59, +0.66] / +11.13 [+11.09, +11.16] | +2.88 [+2.72, +3.04] / +0.63 [+0.59, +0.66] / +11.13 [+11.09, +11.16] |
| predicted | **all three** (joint − independent) | +2.88 [+2.72, +3.04] / +0.63 [+0.59, +0.66] / +11.13 [+11.09, +11.16] | | |
| predicted_sum | slot | +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 |
| predicted_sum | denied | +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 |
| predicted_sum | partner | +1.85 [+1.77, +1.93] / +0.41 [+0.39, +0.43] / +9.46 [+9.44, +9.48] | +1.85 [+1.77, +1.93] / +0.41 [+0.39, +0.43] / +9.46 [+9.44, +9.48] | +1.85 [+1.77, +1.93] / +0.41 [+0.39, +0.43] / +9.46 [+9.44, +9.48] |
| predicted_sum | **all three** (joint − independent) | +1.85 [+1.77, +1.93] / +0.41 [+0.39, +0.43] / +9.46 [+9.44, +9.48] | | |
| tech | slot | +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 | +0.00 / +0.00 / +0.00 |
| tech | denied | +0.00 / +0.00 / +0.00 [+0.00, +0.00] | +0.00 [-0.00, +0.00] / +0.00 / +0.00 [+0.00, +0.00] | +0.00 [-0.00, +0.00] / +0.00 / +0.00 [+0.00, +0.00] |
| tech | partner | +9.20 [+8.98, +9.43] / +2.30 [+2.24, +2.37] / +24.25 [+24.23, +24.27] | +9.20 [+8.98, +9.43] / +2.30 [+2.24, +2.37] / +24.25 [+24.23, +24.26] | +9.20 [+8.98, +9.43] / +2.30 [+2.24, +2.37] / +24.25 [+24.23, +24.27] |
| tech | **all three** (joint − independent) | +9.20 [+8.98, +9.43] / +2.30 [+2.24, +2.37] / +24.25 [+24.23, +24.27] | | |

### 2. Matched spending

Spending curves (price 0 = the rule itself; each price makes a high response worth price × 0.4 less against a cheap one; a negative price is a subsidy, so the rule spends more; partner provision is not priced):

| Rule | Coordination | Price | E1 | depth | cost_per_bundle | cost_per_engaged |
|---|---|---|---|---|---|---|
| lookup | independent | -2 | 5.530 | 4.229 | 98.033 | 5.909 |
| lookup | independent | -1 | 15.553 | 7.444 | 44.690 | 0.957 |
| lookup | independent | -0.5 | 15.580 | 7.325 | 28.669 | 0.614 |
| lookup | independent | -0.25 | 15.394 | 7.104 | 21.660 | 0.471 |
| lookup | independent | 0 | 15.394 | 7.104 | 21.484 | 0.468 |
| lookup | independent | 0.1 | 15.471 | 7.086 | 20.979 | 0.455 |
| lookup | independent | 0.2 | 15.471 | 7.086 | 20.949 | 0.455 |
| lookup | independent | 0.3 | 15.471 | 7.086 | 20.919 | 0.454 |
| lookup | independent | 0.5 | 15.471 | 7.086 | 20.889 | 0.453 |
| lookup | independent | 0.75 | 15.503 | 7.073 | 20.260 | 0.440 |
| lookup | independent | 1 | 15.503 | 7.073 | 20.260 | 0.440 |
| lookup | independent | 1.5 | 15.503 | 7.067 | 20.140 | 0.438 |
| lookup | independent | 2 | 15.503 | 7.067 | 20.140 | 0.438 |
| lookup | independent | 3 | 15.503 | 7.067 | 20.140 | 0.438 |
| lookup | joint | -2 | 6.234 | 4.598 | 98.563 | 5.269 |
| lookup | joint | -1 | 16.758 | 7.721 | 49.274 | 0.981 |
| lookup | joint | -0.5 | 18.159 | 7.928 | 39.906 | 0.733 |
| lookup | joint | -0.25 | 18.602 | 7.829 | 37.843 | 0.686 |
| lookup | joint | 0 | 18.608 | 7.830 | 37.673 | 0.683 |
| lookup | joint | 0.1 | 18.711 | 7.816 | 37.208 | 0.673 |
| lookup | joint | 0.2 | 18.711 | 7.816 | 37.216 | 0.673 |
| lookup | joint | 0.3 | 18.711 | 7.816 | 37.225 | 0.673 |
| lookup | joint | 0.5 | 18.711 | 7.816 | 37.200 | 0.672 |
| lookup | joint | 0.75 | 18.772 | 7.805 | 36.608 | 0.661 |
| lookup | joint | 1 | 18.772 | 7.805 | 36.608 | 0.661 |
| lookup | joint | 1.5 | 18.773 | 7.798 | 36.510 | 0.659 |
| lookup | joint | 2 | 18.773 | 7.798 | 36.510 | 0.659 |
| lookup | joint | 3 | 18.773 | 7.798 | 36.510 | 0.659 |
| predicted | independent | -2 | 5.701 | 4.292 | 97.755 | 5.715 |
| predicted | independent | -1 | 15.806 | 7.469 | 54.111 | 1.142 |
| predicted | independent | -0.5 | 16.288 | 7.352 | 31.710 | 0.649 |
| predicted | independent | -0.25 | 16.415 | 7.311 | 25.129 | 0.511 |
| predicted | independent | 0 | 16.394 | 7.266 | 22.925 | 0.467 |
| predicted | independent | 0.1 | 16.355 | 7.232 | 22.569 | 0.461 |
| predicted | independent | 0.2 | 16.376 | 7.229 | 22.419 | 0.457 |
| predicted | independent | 0.3 | 16.416 | 7.228 | 22.270 | 0.453 |
| predicted | independent | 0.5 | 16.449 | 7.230 | 22.150 | 0.450 |
| predicted | independent | 0.75 | 16.450 | 7.230 | 21.970 | 0.446 |
| predicted | independent | 1 | 16.450 | 7.230 | 21.970 | 0.446 |
| predicted | independent | 1.5 | 16.450 | 7.230 | 21.970 | 0.446 |
| predicted | independent | 2 | 16.459 | 7.228 | 20.140 | 0.408 |
| predicted | independent | 3 | 16.459 | 7.228 | 20.140 | 0.408 |
| predicted | joint | -2 | 6.423 | 4.630 | 98.312 | 5.102 |
| predicted | joint | -1 | 16.726 | 7.706 | 57.667 | 1.149 |
| predicted | joint | -0.5 | 18.730 | 7.885 | 40.804 | 0.727 |
| predicted | joint | -0.25 | 19.178 | 7.926 | 35.867 | 0.626 |
| predicted | joint | 0 | 19.272 | 7.894 | 34.052 | 0.591 |
| predicted | joint | 0.1 | 19.250 | 7.864 | 33.836 | 0.588 |
| predicted | joint | 0.2 | 19.280 | 7.862 | 33.715 | 0.585 |
| predicted | joint | 0.3 | 19.336 | 7.862 | 33.630 | 0.583 |
| predicted | joint | 0.5 | 19.366 | 7.863 | 33.528 | 0.580 |
| predicted | joint | 0.75 | 19.366 | 7.862 | 33.402 | 0.578 |
| predicted | joint | 1 | 19.366 | 7.862 | 33.397 | 0.578 |
| predicted | joint | 1.5 | 19.366 | 7.862 | 33.397 | 0.578 |
| predicted | joint | 2 | 19.380 | 7.861 | 31.568 | 0.545 |
| predicted | joint | 3 | 19.380 | 7.861 | 31.568 | 0.545 |
| predicted_sum+low | independent | -2 | 7.080 | 4.802 | 140.288 | 6.604 |
| predicted_sum+low | independent | -1 | 18.847 | 7.931 | 94.004 | 1.663 |
| predicted_sum+low | independent | -0.5 | 19.158 | 7.733 | 72.670 | 1.266 |
| predicted_sum+low | independent | -0.25 | 19.101 | 7.684 | 66.956 | 1.171 |
| predicted_sum+low | independent | 0 | 19.088 | 7.672 | 65.199 | 1.141 |
| predicted_sum+low | independent | 0.1 | 19.054 | 7.638 | 64.892 | 1.137 |
| predicted_sum+low | independent | 0.2 | 19.057 | 7.633 | 64.787 | 1.135 |
| predicted_sum+low | independent | 0.3 | 19.069 | 7.630 | 64.694 | 1.133 |
| predicted_sum+low | independent | 0.5 | 19.083 | 7.630 | 64.610 | 1.131 |
| predicted_sum+low | independent | 0.75 | 19.084 | 7.630 | 64.479 | 1.128 |
| predicted_sum+low | independent | 1 | 19.085 | 7.629 | 64.476 | 1.128 |
| predicted_sum+low | independent | 1.5 | 19.085 | 7.629 | 64.476 | 1.128 |
| predicted_sum+low | independent | 2 | 19.092 | 7.629 | 62.663 | 1.096 |
| predicted_sum+low | independent | 3 | 19.092 | 7.629 | 62.663 | 1.096 |
| predicted_sum+low | joint | -2 | 7.790 | 5.092 | 140.837 | 6.026 |
| predicted_sum+low | joint | -1 | 19.342 | 8.049 | 96.289 | 1.658 |
| predicted_sum+low | joint | -0.5 | 20.691 | 8.059 | 78.853 | 1.273 |
| predicted_sum+low | joint | -0.25 | 20.925 | 8.083 | 74.282 | 1.187 |
| predicted_sum+low | joint | 0 | 20.906 | 8.065 | 72.716 | 1.163 |
| predicted_sum+low | joint | 0.1 | 20.884 | 8.037 | 72.499 | 1.161 |
| predicted_sum+low | joint | 0.2 | 20.894 | 8.032 | 72.403 | 1.159 |
| predicted_sum+low | joint | 0.3 | 20.916 | 8.030 | 72.339 | 1.157 |
| predicted_sum+low | joint | 0.5 | 20.932 | 8.029 | 72.261 | 1.154 |
| predicted_sum+low | joint | 0.75 | 20.929 | 8.029 | 72.160 | 1.153 |
| predicted_sum+low | joint | 1 | 20.931 | 8.028 | 72.154 | 1.153 |
| predicted_sum+low | joint | 1.5 | 20.931 | 8.028 | 72.154 | 1.153 |
| predicted_sum+low | joint | 2 | 20.938 | 8.028 | 70.341 | 1.123 |
| predicted_sum+low | joint | 3 | 20.938 | 8.028 | 70.341 | 1.123 |

Joint − independent at matched spending (per seed, interpolated along the other rule's curve; only seeds whose spending lies inside that curve; raw differences, so for cost per engaged lower is better):

| Rule | Comparison | Seeds inside | E1 | depth | cost_per_engaged |
|---|---|---|---|---|---|
| lookup | joint at the independent rule's spending | 0/20 | - | - | - |
| lookup | independent at the joint rule's spending | 20/20 | +2.85 [+2.64, +3.05] | +0.38 [+0.34, +0.42] | -0.11 [-0.12, -0.10] |
| predicted | joint at the independent rule's spending | 0/20 | - | - | - |
| predicted | independent at the joint rule's spending | 20/20 | +3.04 [+2.89, +3.18] | +0.53 [+0.50, +0.56] | -0.11 [-0.12, -0.10] |
| predicted_sum+low | joint at the independent rule's spending | 0/20 | - | - | - |
| predicted_sum+low | independent at the joint rule's spending | 20/20 | +1.74 [+1.64, +1.84] | +0.33 [+0.31, +0.34] | -0.10 [-0.11, -0.10] |

Pareto frontier of the deployable rules and the frozen learners on E1, depth, cost_per_bundle (cost per bundle lower is better; levels, descriptive):

| Rule | E1 | depth | cost_per_bundle |
|---|---|---|---|
| joint:predicted_sum@2+low | 20.938 | 8.028 | 70.341 |
| joint:predicted_sum@3+low | 20.938 | 8.028 | 70.341 |
| joint:predicted_sum@0.5+low | 20.932 | 8.029 | 72.261 |
| joint:predicted_sum@1+low | 20.931 | 8.028 | 72.154 |
| joint:predicted_sum@1.5+low | 20.931 | 8.028 | 72.154 |
| joint:predicted_sum@0.75+low | 20.929 | 8.029 | 72.160 |
| joint:predicted_sum@-0.25+low | 20.925 | 8.083 | 74.282 |
| joint:predicted_sum@0.3+low | 20.916 | 8.030 | 72.339 |
| joint:predicted_sum+low | 20.906 | 8.065 | 72.716 |
| joint:predicted_sum@0.2+low | 20.894 | 8.032 | 72.403 |
| joint:predicted_sum@0.1+low | 20.884 | 8.037 | 72.499 |
| fixed_1 | 20.801 | 7.950 | 62.663 |
| joint:predicted_burn+low | 20.426 | 7.997 | 65.446 |
| strict_IPPO C00 | 20.207 | 7.903 | 47.415 |
| MAPPO_CF_silent C10 | 20.068 | 7.894 | 23.719 |
| rotating.ordinary.provide:predicted_sum | 19.953 | 7.987 | 32.138 |
| rotating.cheap.provide:predicted_sum | 19.953 | 7.987 | 32.138 |
| priority.ordinary.provide:predicted_sum | 19.953 | 7.987 | 32.138 |
| joint:predicted_sum | 19.953 | 7.987 | 32.138 |
| IPPO_CF_strict C10 | 19.231 | 7.724 | 17.761 |
| joint:predicted_burn | 18.494 | 7.734 | 10.929 |
| joint:lookup_burn | 17.839 | 7.682 | 10.887 |
| independent:predicted_burn | 16.142 | 7.181 | 6.466 |
| independent:lookup_burn | 15.093 | 7.000 | 6.174 |
| null | 2.273 | 2.202 | 0.000 |

- deployable rules better than **IPPO_CF_strict C10** on every metric at once: **none**
- deployable rules better than **MAPPO_CF_silent C10** on every metric at once: **none**
- deployable rules better than **strict_IPPO C00** on every metric at once: **none**
- deployable rules better than **best_fixed** on every metric at once: **none**

### 3. Burn posterior: own decoy log − shared decoy log

| Rule | E1 | depth | cost_per_bundle |
|---|---|---|---|
| independent:allowed_burn | +0.18 [+0.15, +0.22] | +0.06 [+0.05, +0.07] | +15.38 [+15.24, +15.51] |
| independent:lookup_burn | +0.21 [+0.17, +0.24] | +0.04 [+0.03, +0.05] | +8.99 [+8.89, +9.08] |
| independent:predicted_burn | +0.16 [+0.12, +0.21] | +0.03 [+0.02, +0.04] | +10.48 [+10.39, +10.58] |
| independent:lookup_burn+low | -0.09 [-0.12, -0.07] | -0.01 [-0.02, -0.01] | +0.31 [+0.31, +0.32] |
| independent:predicted_burn+low | -0.08 [-0.11, -0.05] | -0.01 [-0.02, -0.01] | +1.99 [+1.99, +2.00] |
| joint:allowed_burn | +0.21 [+0.15, +0.28] | +0.05 [+0.03, +0.07] | +19.30 [+18.85, +19.74] |
| joint:lookup_burn | +0.27 [+0.22, +0.33] | +0.05 [+0.04, +0.07] | +14.78 [+14.45, +15.11] |
| joint:predicted_burn | +0.28 [+0.23, +0.33] | +0.06 [+0.05, +0.07] | +12.86 [+12.62, +13.09] |
| joint:lookup_burn+low | -0.05 [-0.07, -0.03] | -0.00 [-0.01, +0.00] | +6.06 [+5.90, +6.22] |
| joint:predicted_burn+low | -0.05 [-0.09, -0.02] | -0.00 [-0.01, +0.00] | +4.68 [+4.58, +4.78] |

Calibration under independent:predicted_burn_own. 'All logged': every active attack the posterior has logged, per tick (own log: every honeypot that logged it, also long after it left). 'In view': only the decision-relevant pairs, once per (honeypot, attack) with the attack in that honeypot's view at decision time; this is the comparison of the two logs.

| Posterior | Pairs | Observations | Exposed share | Brier | Brier of the base rate | ECE |
|---|---|---|---|---|---|---|
| shared log | all logged | 1140840 | 0.679 | 0.0313 | 0.2181 | 0.0007 |
| own log (per honeypot) | all logged | 2292020 | 0.768 | 0.3816 | 0.1780 | 0.3746 |
| shared log | in view | 1140840 | 0.679 | 0.0313 | 0.2181 | 0.0007 |
| own log (per honeypot) | in view | 1140824 | 0.679 | 0.4039 | 0.2181 | 0.3794 |

## Run

- written 2026-12-26T21:47:56; audit runs' code identity: camlds `55856a1c7154`, cl_privesc `0dfcc911d584`, cl_none `ee4c6644bfd5`
