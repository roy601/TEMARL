# Stage 3: no-training coordination audit (development data)

Population: all 7 scenarios, seeds 10-12, the diagnostic report bundles (focal run x 3 validation companions x 2 draws), same draws for every policy. 124848 episodes, 64.7 s on the development PC (CPU, rules only).
Global trace digest: `aeba6d47ac4a0c7b12b89b40157ec22694048c693985d876acd9cd1882128fea`. Macro mean over scenarios; P1 over the 6 eligible scenarios (S4 NA).

**Gate: FAIL.** Deployable rules passing (declared or revision 1): none. Non-deployable bounds passing: [('U3_direct_oracle_collector', 'coord:lure_file'), ('U3_direct_oracle_collector', 'coord:lure_file+persona_collector'), ('U3_direct_oracle_collector', 'coord:lure_file+lure_trap')].

## 1. Best value of each endpoint: local controls versus coordinated rules (deployable worlds)

| World | Endpoint | best local control | value | best coordinated rule (handoffs on) | value |
|---|---|---|---:|---|---:|
| W0_parent | E1 | local_greedy | 3.551 | coord:greedy | 3.044 |
| W0_parent | P1 | fixed_3 | 0.289 | coord:greedy | 0.221 |
| W0_parent | depth | fixed_4 | 3.722 | coord:lure_file | 3.001 |
| W0_parent | return | fixed_4 | -5.474 | coord:lure_file | -13.969 |
| W0_parent | cost_per_engaged | fixed_3 | 1.345 | protocol | 1.965 |
| W1_lease_fix | E1 | local_greedy | 3.555 | coord:greedy | 3.144 |
| W1_lease_fix | P1 | fixed_3 | 0.289 | coord:greedy | 0.225 |
| W1_lease_fix | depth | fixed_4 | 3.722 | coord:lure_file | 3.042 |
| W1_lease_fix | return | fixed_4 | -5.474 | coord:lure_file | -13.697 |
| W1_lease_fix | cost_per_engaged | fixed_3 | 1.345 | protocol | 1.888 |
| W2_lease_fix_no_auto_trap | E1 | local_greedy | 3.581 | coord:greedy | 3.284 |
| W2_lease_fix_no_auto_trap | P1 | fixed_3 | 0.289 | coord:lure_file | 0.207 |
| W2_lease_fix_no_auto_trap | depth | fixed_4 | 3.722 | coord:lure_file | 3.052 |
| W2_lease_fix_no_auto_trap | return | fixed_4 | -5.474 | protocol | -9.371 |
| W2_lease_fix_no_auto_trap | cost_per_engaged | fixed_3 | 1.345 | protocol | 1.300 |
| W3_direct_redirect | E1 | local_greedy | 3.581 | coord:greedy | 3.424 |
| W3_direct_redirect | P1 | fixed_3 | 0.289 | coord:lure_file+always_ready | 0.270 |
| W3_direct_redirect | depth | fixed_4 | 3.722 | coord:lure_file | 3.232 |
| W3_direct_redirect | return | fixed_4 | -5.474 | coord:lure_file | -13.404 |
| W3_direct_redirect | cost_per_engaged | fixed_3 | 1.345 | coord:bigram | 2.035 |

cost/engaged excludes locals with E1 <= 1 (fixed_0 engages almost nothing at zero price).

## 2. Gate verdicts (handoffs on, deployable worlds first)

G1 handoffs >= 0.25/bundle; G2 handoffs lift the rule above the local frontier (revision 1) / declared: return, E1, P1 above its handoffs-off twin; G3 not dominated by any local control or cheaper two-rule mixture (revision 1) / declared: equal-cost mixture; G4 team return above every local control.

| World | Rule | G1 | G2 rev/decl | G3 rev/decl | G4 | E1 | P1 | depth | cost | return | best local return | dominated by |
|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|
| W0_parent | coord:bigram | yes | no/no | no/no | no | 2.803 | 0.188 | 2.771 | 17.85 | -16.77 | -5.47 | mixture(fixed_0:0.00,fixed_3:1.00) |
| W0_parent | coord:greedy | yes | yes/no | yes/yes | no | 3.044 | 0.221 | 2.948 | 17.60 | -16.65 | -5.47 | - |
| W0_parent | coord:lure_file | yes | no/no | no/no | no | 2.463 | 0.206 | 3.001 | 14.20 | -13.97 | -5.47 | mixture(fixed_0:0.07,fixed_3:0.93) |
| W0_parent | coord:lure_file+always_ready | yes | no/no | no/no | no | 2.432 | 0.202 | 2.761 | 25.39 | -26.63 | -5.47 | mixture(fixed_0:0.08,fixed_3:0.92) |
| W0_parent | coord:lure_file+lure_trap | yes | no/no | no/no | no | 2.355 | 0.201 | 2.961 | 13.82 | -14.06 | -5.47 | mixture(fixed_0:0.08,fixed_3:0.92) |
| W0_parent | coord:lure_file+persona_collector | yes | no/no | no/no | no | 2.389 | 0.203 | 2.955 | 14.18 | -14.25 | -5.47 | mixture(fixed_0:0.08,fixed_3:0.92) |
| W0_parent | protocol | yes | no/no | no/no | no | 2.828 | 0.123 | 2.376 | 12.83 | -16.50 | -5.47 | mixture(fixed_3:0.66,local_greedy:0.34) |
| W1_lease_fix | coord:bigram | yes | no/yes | no/yes | no | 2.872 | 0.185 | 2.826 | 17.98 | -16.24 | -5.47 | mixture(fixed_3:0.76,local_greedy:0.24) |
| W1_lease_fix | coord:greedy | yes | yes/no | yes/yes | no | 3.144 | 0.225 | 3.013 | 17.49 | -16.21 | -5.47 | - |
| W1_lease_fix | coord:lure_file | yes | no/no | no/no | no | 2.481 | 0.211 | 3.042 | 13.97 | -13.70 | -5.47 | mixture(fixed_0:0.07,fixed_3:0.93) |
| W1_lease_fix | coord:lure_file+always_ready | yes | no/no | no/no | no | 2.475 | 0.206 | 2.787 | 25.39 | -26.45 | -5.47 | mixture(fixed_0:0.07,fixed_3:0.93) |
| W1_lease_fix | coord:lure_file+lure_trap | yes | no/no | no/no | no | 2.357 | 0.206 | 3.002 | 13.59 | -13.85 | -5.47 | mixture(fixed_0:0.07,fixed_3:0.93) |
| W1_lease_fix | coord:lure_file+persona_collector | yes | no/no | no/no | no | 2.413 | 0.208 | 3.001 | 13.95 | -13.97 | -5.47 | mixture(fixed_0:0.07,fixed_3:0.93) |
| W1_lease_fix | protocol | yes | no/no | no/no | no | 2.870 | 0.126 | 2.390 | 12.60 | -16.12 | -5.47 | mixture(fixed_3:0.64,local_greedy:0.36) |
| W2_lease_fix_no_auto_trap | coord:bigram | yes | no/no | no/yes | no | 2.997 | 0.111 | 2.763 | 17.12 | -14.44 | -5.47 | mixture(fixed_3:0.53,local_greedy:0.47) |
| W2_lease_fix_no_auto_trap | coord:greedy | yes | no/no | yes/yes | no | 3.284 | 0.189 | 2.921 | 16.70 | -13.86 | -5.47 | - |
| W2_lease_fix_no_auto_trap | coord:lure_file | yes | no/no | no/no | no | 2.486 | 0.207 | 3.052 | 13.88 | -13.45 | -5.47 | mixture(fixed_0:0.06,fixed_3:0.94) |
| W2_lease_fix_no_auto_trap | coord:lure_file+always_ready | yes | no/no | no/no | no | 2.477 | 0.206 | 2.773 | 25.29 | -26.13 | -5.47 | mixture(fixed_0:0.07,fixed_3:0.93) |
| W2_lease_fix_no_auto_trap | coord:lure_file+lure_trap | yes | no/no | no/no | no | 2.390 | 0.203 | 3.018 | 13.53 | -13.55 | -5.47 | mixture(fixed_0:0.07,fixed_3:0.93) |
| W2_lease_fix_no_auto_trap | coord:lure_file+persona_collector | yes | no/no | no/no | no | 2.418 | 0.202 | 3.009 | 13.85 | -13.73 | -5.47 | mixture(fixed_0:0.07,fixed_3:0.93) |
| W2_lease_fix_no_auto_trap | protocol | no | no/no | no/no | no | 3.246 | 0.042 | 1.956 | 11.01 | -9.37 | -5.47 | mixture(fixed_3:0.40,local_greedy:0.60) |
| W3_direct_redirect | coord:bigram | yes | no/no | no/yes | no | 3.101 | 0.129 | 2.837 | 17.20 | -13.99 | -5.47 | mixture(fixed_3:0.50,local_greedy:0.50) |
| W3_direct_redirect | coord:greedy | yes | yes/no | yes/yes | no | 3.424 | 0.207 | 3.043 | 16.64 | -13.81 | -5.47 | - |
| W3_direct_redirect | coord:lure_file | yes | no/no | no/no | no | 2.791 | 0.254 | 3.232 | 13.97 | -13.40 | -5.47 | mixture(fixed_0:0.00,fixed_3:1.00) |
| W3_direct_redirect | coord:lure_file+always_ready | yes | no/no | no/yes | no | 2.854 | 0.270 | 3.142 | 26.08 | -26.54 | -5.47 | mixture(fixed_3:0.94,local_greedy:0.06) |
| W3_direct_redirect | coord:lure_file+lure_trap | yes | no/no | no/no | no | 2.791 | 0.254 | 3.232 | 13.97 | -13.40 | -5.47 | mixture(fixed_0:0.00,fixed_3:1.00) |
| W3_direct_redirect | coord:lure_file+persona_collector | yes | no/no | no/no | no | 2.656 | 0.245 | 3.094 | 13.83 | -13.70 | -5.47 | mixture(fixed_0:0.03,fixed_3:0.97) |
| S2_failed_zero | coord:bigram | yes | no/yes | no/yes | no | 3.152 | 0.118 | 2.876 | 17.68 | -12.07 | -5.47 | mixture(fixed_3:0.44,local_greedy:0.56) |
| S2_failed_zero | coord:greedy | yes | no/yes | yes/yes | no | 3.849 | 0.256 | 3.329 | 17.43 | -11.43 | -5.47 | - |
| S2_failed_zero | coord:lure_file | yes | yes/no | yes/yes | no | 2.918 | 0.287 | 3.414 | 15.09 | -11.09 | -5.47 | - |
| S2_failed_zero | coord:lure_file+always_ready | yes | no/no | no/yes | no | 2.828 | 0.270 | 3.036 | 27.06 | -23.13 | -5.47 | mixture(fixed_3:0.95,local_greedy:0.05) |
| S2_failed_zero | coord:lure_file+lure_trap | yes | yes/no | yes/yes | no | 2.853 | 0.287 | 3.403 | 14.88 | -11.01 | -5.47 | - |
| S2_failed_zero | coord:lure_file+persona_collector | yes | no/no | no/no | no | 2.765 | 0.284 | 3.348 | 15.05 | -11.51 | -5.47 | mixture(fixed_0:0.01,fixed_3:0.99) |
| S3_failed_half | coord:bigram | yes | yes/no | yes/yes | no | 3.273 | 0.147 | 2.972 | 17.30 | -13.60 | -5.47 | - |
| S3_failed_half | coord:greedy | yes | yes/yes | yes/yes | no | 3.737 | 0.248 | 3.283 | 17.00 | -12.42 | -5.47 | - |
| S3_failed_half | coord:lure_file | yes | yes/no | yes/yes | no | 3.037 | 0.311 | 3.428 | 14.89 | -11.62 | -5.47 | - |
| S3_failed_half | coord:lure_file+always_ready | yes | yes/no | yes/yes | no | 3.139 | 0.313 | 3.371 | 26.70 | -24.80 | -5.47 | - |
| S3_failed_half | coord:lure_file+lure_trap | yes | yes/no | yes/yes | no | 3.037 | 0.311 | 3.428 | 14.89 | -11.62 | -5.47 | - |
| S3_failed_half | coord:lure_file+persona_collector | yes | yes/no | yes/yes | no | 2.857 | 0.306 | 3.289 | 14.94 | -11.97 | -5.47 | - |
| S3_failed_zero | coord:bigram | yes | yes/yes | yes/yes | no | 3.468 | 0.192 | 3.089 | 18.03 | -11.33 | -5.47 | - |
| S3_failed_zero | coord:greedy | yes | yes/yes | yes/yes | no | 4.327 | 0.322 | 3.736 | 17.65 | -10.74 | -5.47 | - |
| S3_failed_zero | coord:lure_file | yes | yes/yes | yes/yes | no | 3.579 | 0.396 | 3.863 | 15.97 | -9.00 | -5.47 | - |
| S3_failed_zero | coord:lure_file+always_ready | yes | yes/yes | yes/yes | no | 3.833 | 0.425 | 3.922 | 28.58 | -20.01 | -5.47 | - |
| S3_failed_zero | coord:lure_file+lure_trap | yes | yes/yes | yes/yes | no | 3.579 | 0.396 | 3.863 | 15.97 | -9.00 | -5.47 | - |
| S3_failed_zero | coord:lure_file+persona_collector | yes | yes/no | yes/yes | no | 3.200 | 0.372 | 3.594 | 15.65 | -10.68 | -5.47 | - |
| S3_fast_network | coord:bigram | yes | no/no | no/yes | no | 3.112 | 0.108 | 2.717 | 17.38 | -14.55 | -5.47 | mixture(fixed_3:0.45,local_greedy:0.55) |
| S3_fast_network | coord:greedy | yes | yes/no | yes/yes | no | 3.435 | 0.192 | 2.841 | 16.54 | -14.81 | -5.47 | - |
| S3_fast_network | coord:lure_file | yes | no/no | no/yes | no | 2.895 | 0.257 | 3.196 | 14.66 | -12.78 | -5.47 | mixture(fixed_3:0.88,local_greedy:0.12) |
| S3_fast_network | coord:lure_file+always_ready | yes | yes/no | yes/yes | no | 2.970 | 0.256 | 3.146 | 26.80 | -26.86 | -5.47 | - |
| S3_fast_network | coord:lure_file+lure_trap | yes | no/no | no/yes | no | 2.895 | 0.257 | 3.196 | 14.66 | -12.78 | -5.47 | mixture(fixed_3:0.88,local_greedy:0.12) |
| S3_fast_network | coord:lure_file+persona_collector | yes | no/no | no/no | no | 2.700 | 0.241 | 3.006 | 14.12 | -13.56 | -5.47 | mixture(fixed_0:0.02,fixed_3:0.98) |
| U0_parent_oracle_collector | coord:bigram | yes | yes/yes | yes/yes | no | 3.376 | 0.216 | 3.031 | 18.33 | -13.94 | -5.47 | - |
| U0_parent_oracle_collector | coord:greedy | yes | yes/yes | yes/yes | no | 3.537 | 0.251 | 3.200 | 18.21 | -13.10 | -5.47 | - |
| U0_parent_oracle_collector | coord:lure_file | yes | no/no | no/no | no | 2.674 | 0.217 | 3.157 | 14.25 | -13.01 | -5.47 | mixture(fixed_0:0.03,fixed_3:0.97) |
| U0_parent_oracle_collector | coord:lure_file+always_ready | yes | no/no | no/no | no | 2.432 | 0.202 | 2.761 | 25.39 | -26.63 | -5.47 | mixture(fixed_0:0.08,fixed_3:0.92) |
| U0_parent_oracle_collector | coord:lure_file+lure_trap | yes | no/no | no/no | no | 2.536 | 0.210 | 3.086 | 13.85 | -13.16 | -5.47 | mixture(fixed_0:0.06,fixed_3:0.94) |
| U0_parent_oracle_collector | coord:lure_file+persona_collector | yes | no/no | no/no | no | 2.672 | 0.217 | 3.156 | 14.25 | -13.01 | -5.47 | mixture(fixed_0:0.03,fixed_3:0.97) |
| U0_parent_oracle_collector | protocol | yes | yes/yes | yes/yes | no | 3.925 | 0.216 | 3.100 | 13.34 | -11.62 | -5.47 | - |
| U3_direct_oracle_collector | coord:bigram | yes | yes/yes | yes/yes | no | 4.337 | 0.182 | 3.675 | 18.02 | -6.10 | -5.47 | - |
| U3_direct_oracle_collector | coord:greedy | yes | yes/yes | yes/yes | no | 5.433 | 0.320 | 4.463 | 17.74 | -5.50 | -5.47 | - |
| U3_direct_oracle_collector | coord:lure_file | yes | yes/yes | yes/yes | yes | 4.852 | 0.393 | 4.695 | 15.93 | -3.64 | -5.47 | - |
| U3_direct_oracle_collector | coord:lure_file+always_ready | yes | yes/yes | yes/yes | no | 5.378 | 0.423 | 5.010 | 28.47 | -13.11 | -5.47 | - |
| U3_direct_oracle_collector | coord:lure_file+lure_trap | yes | yes/yes | yes/yes | yes | 4.852 | 0.393 | 4.695 | 15.93 | -3.64 | -5.47 | - |
| U3_direct_oracle_collector | coord:lure_file+persona_collector | yes | yes/yes | yes/yes | yes | 4.862 | 0.393 | 4.704 | 15.93 | -3.60 | -5.47 | - |

## 3. All policies per deployable world

### W0_parent: parent physics, unchanged (hash-checked against the saved PC 1 audit)

| Policy (h = handoffs, m = messages) | E1 | P1 | depth | cost/bundle | cost/engaged | team return | return + cost | handoffs/bundle |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| fixed_0|h=1|m=1 | 0.406 | 0.000 | 0.497 | 0.00 | 0.000 | -8.00 | -8.00 | 0.00 |
| fixed_1|h=1|m=1 | 2.466 | 0.000 | 3.609 | 7.76 | 1.509 | -8.26 | -0.50 | 0.00 |
| fixed_2|h=1|m=1 | 1.434 | 0.014 | 1.518 | 19.80 | 7.851 | -28.47 | -8.67 | 0.00 |
| fixed_3|h=1|m=1 | 2.811 | 0.289 | 3.433 | 7.86 | 1.345 | -6.48 | 1.37 | 0.00 |
| fixed_4|h=1|m=1 | 2.805 | 0.273 | 3.722 | 9.01 | 1.379 | -5.47 | 3.53 | 0.00 |
| fixed_5|h=1|m=1 | 1.568 | 0.000 | 1.574 | 19.30 | 8.212 | -24.95 | -5.65 | 0.00 |
| local_greedy|h=1|m=1 | 3.551 | 0.033 | 2.722 | 13.85 | 1.785 | -13.22 | 0.63 | 0.00 |
| local_bigram|h=1|m=1 | 3.187 | 0.056 | 2.721 | 15.49 | 1.680 | -12.57 | 2.92 | 0.00 |
| coord:lure_file|h=1|m=1 | 2.463 | 0.206 | 3.001 | 14.20 | 2.268 | -13.97 | 0.23 | 0.93 |
| coord:lure_file|h=0|m=1 | 2.985 | 0.268 | 3.587 | 13.51 | 1.914 | -9.94 | 3.56 | 0.00 |
| coord:lure_file|h=1|m=0 | 2.805 | 0.273 | 3.722 | 9.01 | 1.379 | -5.47 | 3.53 | 0.00 |
| coord:greedy|h=1|m=1 | 3.044 | 0.221 | 2.948 | 17.60 | 2.319 | -16.65 | 0.95 | 0.98 |
| coord:greedy|h=0|m=1 | 3.227 | 0.034 | 2.661 | 16.20 | 2.189 | -16.23 | -0.03 | 0.00 |
| coord:greedy|h=1|m=0 | 3.555 | 0.033 | 2.728 | 13.81 | 1.778 | -13.16 | 0.64 | 0.00 |
| coord:bigram|h=1|m=1 | 2.803 | 0.188 | 2.771 | 17.85 | 2.268 | -16.77 | 1.08 | 0.87 |
| coord:bigram|h=0|m=1 | 2.716 | 0.052 | 2.537 | 17.78 | 2.137 | -16.51 | 1.27 | 0.00 |
| coord:bigram|h=1|m=0 | 3.187 | 0.056 | 2.713 | 15.48 | 1.680 | -12.58 | 2.89 | 0.00 |
| coord:lure_file+persona_collector|h=1|m=1 | 2.389 | 0.203 | 2.955 | 14.18 | 2.342 | -14.25 | -0.06 | 0.93 |
| coord:lure_file+persona_collector|h=0|m=1 | 2.985 | 0.268 | 3.587 | 13.51 | 1.914 | -9.94 | 3.56 | 0.00 |
| coord:lure_file+lure_trap|h=1|m=1 | 2.355 | 0.201 | 2.961 | 13.82 | 2.296 | -14.06 | -0.24 | 0.92 |
| coord:lure_file+lure_trap|h=0|m=1 | 2.799 | 0.262 | 3.533 | 13.35 | 1.992 | -10.27 | 3.08 | 0.00 |
| coord:lure_file+always_ready|h=1|m=1 | 2.432 | 0.202 | 2.761 | 25.39 | 4.382 | -26.63 | -1.25 | 0.98 |
| coord:lure_file+always_ready|h=0|m=1 | 2.908 | 0.240 | 3.321 | 26.74 | 3.694 | -23.52 | 3.22 | 0.00 |
| protocol|h=1|m=1 | 2.828 | 0.123 | 2.376 | 12.83 | 1.965 | -16.50 | -3.68 | 0.43 |
| protocol|h=0|m=1 | 2.826 | 0.108 | 1.946 | 12.51 | 1.927 | -15.85 | -3.34 | 0.00 |

### W1_lease_fix: correction: stale ACK leases released

| Policy (h = handoffs, m = messages) | E1 | P1 | depth | cost/bundle | cost/engaged | team return | return + cost | handoffs/bundle |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| fixed_0|h=1|m=1 | 0.406 | 0.000 | 0.497 | 0.00 | 0.000 | -8.00 | -8.00 | 0.00 |
| fixed_1|h=1|m=1 | 2.466 | 0.000 | 3.609 | 7.76 | 1.509 | -8.26 | -0.50 | 0.00 |
| fixed_2|h=1|m=1 | 1.434 | 0.014 | 1.518 | 19.80 | 7.851 | -28.47 | -8.67 | 0.00 |
| fixed_3|h=1|m=1 | 2.811 | 0.289 | 3.433 | 7.86 | 1.345 | -6.48 | 1.37 | 0.00 |
| fixed_4|h=1|m=1 | 2.805 | 0.273 | 3.722 | 9.01 | 1.379 | -5.47 | 3.53 | 0.00 |
| fixed_5|h=1|m=1 | 1.568 | 0.000 | 1.574 | 19.30 | 8.212 | -24.95 | -5.65 | 0.00 |
| local_greedy|h=1|m=1 | 3.555 | 0.033 | 2.728 | 13.81 | 1.778 | -13.17 | 0.64 | 0.00 |
| local_bigram|h=1|m=1 | 3.187 | 0.056 | 2.721 | 15.48 | 1.680 | -12.57 | 2.91 | 0.00 |
| coord:lure_file|h=1|m=1 | 2.481 | 0.211 | 3.042 | 13.97 | 2.180 | -13.70 | 0.27 | 0.88 |
| coord:lure_file|h=0|m=1 | 2.985 | 0.268 | 3.587 | 13.51 | 1.914 | -9.94 | 3.56 | 0.00 |
| coord:lure_file|h=1|m=0 | 2.805 | 0.273 | 3.722 | 9.01 | 1.379 | -5.47 | 3.53 | 0.00 |
| coord:greedy|h=1|m=1 | 3.144 | 0.225 | 3.013 | 17.49 | 2.271 | -16.21 | 1.28 | 1.01 |
| coord:greedy|h=0|m=1 | 3.227 | 0.034 | 2.661 | 16.20 | 2.189 | -16.23 | -0.03 | 0.00 |
| coord:greedy|h=1|m=0 | 3.555 | 0.033 | 2.728 | 13.81 | 1.778 | -13.16 | 0.64 | 0.00 |
| coord:bigram|h=1|m=1 | 2.872 | 0.185 | 2.826 | 17.98 | 2.204 | -16.24 | 1.74 | 0.88 |
| coord:bigram|h=0|m=1 | 2.716 | 0.052 | 2.537 | 17.78 | 2.137 | -16.51 | 1.27 | 0.00 |
| coord:bigram|h=1|m=0 | 3.187 | 0.056 | 2.713 | 15.48 | 1.680 | -12.58 | 2.89 | 0.00 |
| coord:lure_file+persona_collector|h=1|m=1 | 2.413 | 0.208 | 3.001 | 13.95 | 2.255 | -13.97 | -0.02 | 0.88 |
| coord:lure_file+persona_collector|h=0|m=1 | 2.985 | 0.268 | 3.587 | 13.51 | 1.914 | -9.94 | 3.56 | 0.00 |
| coord:lure_file+lure_trap|h=1|m=1 | 2.357 | 0.206 | 3.002 | 13.59 | 2.213 | -13.85 | -0.27 | 0.87 |
| coord:lure_file+lure_trap|h=0|m=1 | 2.799 | 0.262 | 3.533 | 13.35 | 1.992 | -10.27 | 3.08 | 0.00 |
| coord:lure_file+always_ready|h=1|m=1 | 2.475 | 0.206 | 2.787 | 25.39 | 4.342 | -26.45 | -1.06 | 0.93 |
| coord:lure_file+always_ready|h=0|m=1 | 2.908 | 0.240 | 3.321 | 26.74 | 3.694 | -23.52 | 3.22 | 0.00 |
| protocol|h=1|m=1 | 2.870 | 0.126 | 2.390 | 12.60 | 1.888 | -16.12 | -3.52 | 0.44 |
| protocol|h=0|m=1 | 2.826 | 0.108 | 1.946 | 12.51 | 1.927 | -15.85 | -3.34 | 0.00 |

### W2_lease_fix_no_auto_trap: correction + declared model choice: traps start only through a handoff

| Policy (h = handoffs, m = messages) | E1 | P1 | depth | cost/bundle | cost/engaged | team return | return + cost | handoffs/bundle |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| fixed_0|h=1|m=1 | 0.406 | 0.000 | 0.497 | 0.00 | 0.000 | -8.00 | -8.00 | 0.00 |
| fixed_1|h=1|m=1 | 2.466 | 0.000 | 3.609 | 7.76 | 1.509 | -8.26 | -0.50 | 0.00 |
| fixed_2|h=1|m=1 | 1.606 | 0.000 | 1.531 | 19.23 | 6.513 | -24.20 | -4.98 | 0.00 |
| fixed_3|h=1|m=1 | 2.811 | 0.289 | 3.433 | 7.86 | 1.345 | -6.48 | 1.37 | 0.00 |
| fixed_4|h=1|m=1 | 2.805 | 0.273 | 3.722 | 9.01 | 1.379 | -5.47 | 3.53 | 0.00 |
| fixed_5|h=1|m=1 | 1.568 | 0.000 | 1.574 | 19.30 | 8.212 | -24.95 | -5.65 | 0.00 |
| local_greedy|h=1|m=1 | 3.581 | 0.033 | 2.674 | 12.88 | 1.701 | -10.90 | 1.98 | 0.00 |
| local_bigram|h=1|m=1 | 3.171 | 0.012 | 2.663 | 14.67 | 1.647 | -11.10 | 3.56 | 0.01 |
| coord:lure_file|h=1|m=1 | 2.486 | 0.207 | 3.052 | 13.88 | 2.164 | -13.45 | 0.43 | 0.90 |
| coord:lure_file|h=0|m=1 | 2.836 | 0.257 | 3.545 | 13.14 | 1.929 | -9.67 | 3.47 | 0.00 |
| coord:lure_file|h=1|m=0 | 2.805 | 0.273 | 3.722 | 9.01 | 1.379 | -5.47 | 3.53 | 0.00 |
| coord:greedy|h=1|m=1 | 3.284 | 0.189 | 2.921 | 16.70 | 2.111 | -13.86 | 2.84 | 0.90 |
| coord:greedy|h=0|m=1 | 3.592 | 0.033 | 2.639 | 14.85 | 1.915 | -12.65 | 2.20 | 0.00 |
| coord:greedy|h=1|m=0 | 3.581 | 0.033 | 2.674 | 12.86 | 1.699 | -10.87 | 1.99 | 0.00 |
| coord:bigram|h=1|m=1 | 2.997 | 0.111 | 2.763 | 17.12 | 2.105 | -14.44 | 2.68 | 0.78 |
| coord:bigram|h=0|m=1 | 3.073 | 0.012 | 2.568 | 16.62 | 1.857 | -12.94 | 3.68 | 0.00 |
| coord:bigram|h=1|m=0 | 3.171 | 0.012 | 2.663 | 14.65 | 1.643 | -11.05 | 3.60 | 0.00 |
| coord:lure_file+persona_collector|h=1|m=1 | 2.418 | 0.202 | 3.009 | 13.85 | 2.237 | -13.73 | 0.12 | 0.90 |
| coord:lure_file+persona_collector|h=0|m=1 | 2.836 | 0.257 | 3.545 | 13.14 | 1.929 | -9.67 | 3.47 | 0.00 |
| coord:lure_file+lure_trap|h=1|m=1 | 2.390 | 0.203 | 3.018 | 13.53 | 2.189 | -13.55 | -0.02 | 0.89 |
| coord:lure_file+lure_trap|h=0|m=1 | 2.836 | 0.257 | 3.545 | 13.14 | 1.929 | -9.67 | 3.47 | 0.00 |
| coord:lure_file+always_ready|h=1|m=1 | 2.477 | 0.206 | 2.773 | 25.29 | 4.320 | -26.13 | -0.84 | 0.94 |
| coord:lure_file+always_ready|h=0|m=1 | 2.900 | 0.240 | 3.306 | 26.53 | 3.669 | -22.91 | 3.62 | 0.00 |
| protocol|h=1|m=1 | 3.246 | 0.042 | 1.956 | 11.01 | 1.300 | -9.37 | 1.63 | 0.00 |
| protocol|h=0|m=1 | 3.246 | 0.042 | 1.956 | 11.01 | 1.300 | -9.37 | 1.63 | 0.00 |

### W3_direct_redirect: declared single-hop alternative: production lure -> collector

| Policy (h = handoffs, m = messages) | E1 | P1 | depth | cost/bundle | cost/engaged | team return | return + cost | handoffs/bundle |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| fixed_0|h=1|m=1 | 0.406 | 0.000 | 0.497 | 0.00 | 0.000 | -8.00 | -8.00 | 0.00 |
| fixed_1|h=1|m=1 | 2.466 | 0.000 | 3.609 | 7.76 | 1.509 | -8.26 | -0.50 | 0.00 |
| fixed_2|h=1|m=1 | 1.606 | 0.000 | 1.531 | 19.23 | 6.513 | -24.20 | -4.98 | 0.00 |
| fixed_3|h=1|m=1 | 2.811 | 0.289 | 3.433 | 7.86 | 1.345 | -6.48 | 1.37 | 0.00 |
| fixed_4|h=1|m=1 | 2.805 | 0.273 | 3.722 | 9.01 | 1.379 | -5.47 | 3.53 | 0.00 |
| fixed_5|h=1|m=1 | 1.568 | 0.000 | 1.574 | 19.30 | 8.212 | -24.95 | -5.65 | 0.00 |
| local_greedy|h=1|m=1 | 3.581 | 0.033 | 2.674 | 12.86 | 1.699 | -10.87 | 1.99 | 0.00 |
| local_bigram|h=1|m=1 | 3.171 | 0.012 | 2.667 | 14.66 | 1.646 | -11.10 | 3.56 | 0.01 |
| coord:lure_file|h=1|m=1 | 2.791 | 0.254 | 3.232 | 13.97 | 2.077 | -13.40 | 0.57 | 0.75 |
| coord:lure_file|h=0|m=1 | 2.771 | 0.263 | 3.635 | 13.28 | 1.962 | -9.90 | 3.38 | 0.00 |
| coord:lure_file|h=1|m=0 | 2.805 | 0.273 | 3.722 | 9.01 | 1.379 | -5.47 | 3.53 | 0.00 |
| coord:greedy|h=1|m=1 | 3.424 | 0.207 | 3.043 | 16.64 | 2.105 | -13.81 | 2.83 | 0.64 |
| coord:greedy|h=0|m=1 | 3.453 | 0.033 | 2.641 | 14.82 | 2.039 | -13.13 | 1.70 | 0.00 |
| coord:greedy|h=1|m=0 | 3.581 | 0.033 | 2.674 | 12.86 | 1.699 | -10.87 | 1.99 | 0.00 |
| coord:bigram|h=1|m=1 | 3.101 | 0.129 | 2.837 | 17.20 | 2.035 | -13.99 | 3.21 | 0.53 |
| coord:bigram|h=0|m=1 | 3.026 | 0.012 | 2.568 | 16.57 | 1.899 | -13.18 | 3.38 | 0.00 |
| coord:bigram|h=1|m=0 | 3.171 | 0.012 | 2.663 | 14.65 | 1.643 | -11.05 | 3.60 | 0.00 |
| coord:lure_file+persona_collector|h=1|m=1 | 2.656 | 0.245 | 3.094 | 13.83 | 2.231 | -13.70 | 0.13 | 0.76 |
| coord:lure_file+persona_collector|h=0|m=1 | 2.771 | 0.263 | 3.635 | 13.28 | 1.962 | -9.90 | 3.38 | 0.00 |
| coord:lure_file+lure_trap|h=1|m=1 | 2.791 | 0.254 | 3.232 | 13.97 | 2.077 | -13.40 | 0.57 | 0.75 |
| coord:lure_file+lure_trap|h=0|m=1 | 2.771 | 0.263 | 3.635 | 13.28 | 1.962 | -9.90 | 3.38 | 0.00 |
| coord:lure_file+always_ready|h=1|m=1 | 2.854 | 0.270 | 3.142 | 26.08 | 4.381 | -26.54 | -0.46 | 0.90 |
| coord:lure_file+always_ready|h=0|m=1 | 2.694 | 0.240 | 3.448 | 26.72 | 3.903 | -23.76 | 2.96 | 0.00 |

## 4. Handoff funnel (per bundle; denominators in the first columns)

A follow starts when a lure engages while the source holds a valid ACK lease. Outcomes are per stream that started a follow.

| World | Rule | lure-engaged production cmds | follows started | admitted | admitted: burned in trap | burned in collection | burned back in production | goal lost | survived | not admitted: goal lost in flight | not admitted: other | decoy cmds | decoy engaged | decoy failed-response exposures | decoy engaged exposures |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| W0_parent | coord:lure_file | 5.23 | 1.24 | 0.79 | 0.41 | 0.05 | 0.00 | 0.16 | 0.17 | 0.15 | 0.06 | 4.66 | 1.88 | 0.35 | 0.13 |
| W0_parent | coord:greedy | 1.77 | 1.01 | 0.75 | 0.34 | 0.22 | 0.00 | 0.05 | 0.14 | 0.05 | 0.03 | 7.83 | 3.18 | 0.73 | 0.20 |
| W0_parent | coord:bigram | 1.67 | 0.90 | 0.72 | 0.35 | 0.12 | 0.02 | 0.07 | 0.15 | 0.01 | 0.02 | 7.20 | 3.29 | 0.58 | 0.17 |
| W0_parent | protocol | 0.29 | 0.53 | 0.45 | 0.00 | 0.37 | 0.00 | 0.00 | 0.08 | 0.00 | 0.08 | 10.80 | 4.97 | 0.94 | 0.37 |
| W1_lease_fix | coord:lure_file | 5.29 | 1.21 | 0.74 | 0.36 | 0.06 | 0.04 | 0.12 | 0.16 | 0.15 | 0.05 | 4.71 | 1.91 | 0.31 | 0.14 |
| W1_lease_fix | coord:greedy | 1.69 | 1.02 | 0.73 | 0.30 | 0.25 | 0.00 | 0.03 | 0.15 | 0.05 | 0.02 | 8.18 | 3.35 | 0.71 | 0.23 |
| W1_lease_fix | coord:bigram | 1.63 | 0.89 | 0.69 | 0.31 | 0.14 | 0.02 | 0.07 | 0.16 | 0.01 | 0.01 | 7.46 | 3.42 | 0.55 | 0.18 |
| W1_lease_fix | protocol | 0.29 | 0.55 | 0.48 | 0.00 | 0.39 | 0.00 | 0.00 | 0.09 | 0.00 | 0.07 | 11.08 | 5.15 | 0.96 | 0.38 |
| W2_lease_fix_no_auto_trap | coord:lure_file | 5.29 | 1.21 | 0.77 | 0.38 | 0.05 | 0.04 | 0.13 | 0.16 | 0.15 | 0.02 | 4.53 | 1.86 | 0.29 | 0.14 |
| W2_lease_fix_no_auto_trap | coord:greedy | 1.86 | 1.00 | 0.63 | 0.33 | 0.10 | 0.01 | 0.04 | 0.15 | 0.09 | 0.01 | 3.73 | 1.53 | 0.31 | 0.12 |
| W2_lease_fix_no_auto_trap | coord:bigram | 1.65 | 0.88 | 0.61 | 0.31 | 0.10 | 0.00 | 0.05 | 0.15 | 0.02 | 0.01 | 4.07 | 1.76 | 0.27 | 0.14 |
| W2_lease_fix_no_auto_trap | protocol | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| W3_direct_redirect | coord:lure_file | 4.90 | 1.02 | 0.84 | 0.00 | 0.62 | 0.00 | 0.00 | 0.22 | 0.16 | 0.02 | 5.78 | 2.71 | 0.46 | 0.16 |
| W3_direct_redirect | coord:greedy | 1.79 | 0.69 | 0.63 | 0.00 | 0.47 | 0.00 | 0.00 | 0.16 | 0.06 | 0.01 | 4.38 | 1.93 | 0.28 | 0.19 |
| W3_direct_redirect | coord:bigram | 1.58 | 0.59 | 0.58 | 0.00 | 0.42 | 0.00 | 0.00 | 0.15 | 0.02 | 0.00 | 4.31 | 1.71 | 0.27 | 0.15 |
| U0_parent_oracle_collector | coord:lure_file | 5.23 | 1.24 | 0.79 | 0.41 | 0.04 | 0.00 | 0.16 | 0.18 | 0.15 | 0.06 | 4.76 | 2.37 | 0.34 | 0.13 |
| U0_parent_oracle_collector | coord:greedy | 1.76 | 1.01 | 0.75 | 0.34 | 0.10 | 0.00 | 0.05 | 0.26 | 0.05 | 0.03 | 8.81 | 4.74 | 0.59 | 0.23 |
| U0_parent_oracle_collector | coord:bigram | 1.67 | 0.90 | 0.72 | 0.35 | 0.06 | 0.02 | 0.07 | 0.21 | 0.01 | 0.02 | 7.76 | 4.44 | 0.53 | 0.17 |
| U0_parent_oracle_collector | protocol | 0.29 | 0.52 | 0.44 | 0.00 | 0.20 | 0.00 | 0.00 | 0.25 | 0.00 | 0.07 | 12.42 | 7.71 | 0.74 | 0.40 |
| U3_direct_oracle_collector | coord:lure_file | 4.95 | 0.97 | 0.81 | 0.00 | 0.25 | 0.00 | 0.00 | 0.56 | 0.14 | 0.02 | 9.62 | 8.50 | 0.00 | 0.25 |
| U3_direct_oracle_collector | coord:greedy | 1.76 | 0.67 | 0.61 | 0.00 | 0.22 | 0.00 | 0.00 | 0.40 | 0.05 | 0.01 | 7.36 | 6.59 | 0.00 | 0.21 |
| U3_direct_oracle_collector | coord:bigram | 1.57 | 0.59 | 0.57 | 0.00 | 0.23 | 0.00 | 0.00 | 0.33 | 0.02 | 0.00 | 7.33 | 6.57 | 0.00 | 0.23 |
| S3_failed_zero | coord:lure_file | 4.95 | 0.97 | 0.81 | 0.00 | 0.23 | 0.00 | 0.00 | 0.58 | 0.14 | 0.02 | 9.60 | 4.55 | 0.00 | 0.23 |
| S3_failed_zero | coord:greedy | 1.77 | 0.68 | 0.62 | 0.00 | 0.22 | 0.00 | 0.00 | 0.40 | 0.06 | 0.01 | 6.72 | 3.28 | 0.00 | 0.22 |
| S3_failed_zero | coord:bigram | 1.57 | 0.59 | 0.57 | 0.00 | 0.22 | 0.00 | 0.00 | 0.35 | 0.02 | 0.00 | 6.99 | 3.12 | 0.00 | 0.22 |

## 5. Request-ticks without an ACK, by first blocking reason (per bundle)

These are request-ticks, not unique sessions (one request can wait several ticks).

| World | Rule | request-ticks | with lease | receiver not preparing | preparing, not ready yet | denied by K | other high service | receiver reserved | receiver busy | K full |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| W0_parent | coord:lure_file | 13.06 | 6.60 | 2.05 | 2.10 | 0.00 | 0.00 | 1.56 | 0.74 | 0.00 |
| W0_parent | coord:greedy | 11.25 | 5.11 | 1.94 | 2.07 | 0.55 | 0.08 | 0.92 | 0.58 | 0.00 |
| W0_parent | coord:bigram | 10.61 | 4.78 | 1.79 | 1.77 | 0.35 | 0.06 | 1.21 | 0.66 | 0.00 |
| W0_parent | protocol | 7.57 | 3.27 | 1.50 | 1.39 | 0.39 | 0.03 | 0.56 | 0.42 | 0.00 |
| W1_lease_fix | coord:lure_file | 13.16 | 6.44 | 2.22 | 2.24 | 0.00 | 0.00 | 1.52 | 0.74 | 0.00 |
| W1_lease_fix | coord:greedy | 11.34 | 5.11 | 2.07 | 2.18 | 0.54 | 0.11 | 0.76 | 0.58 | 0.00 |
| W1_lease_fix | coord:bigram | 10.74 | 4.90 | 1.84 | 1.84 | 0.31 | 0.07 | 1.10 | 0.67 | 0.00 |
| W1_lease_fix | protocol | 7.73 | 3.45 | 1.59 | 1.54 | 0.32 | 0.09 | 0.32 | 0.43 | 0.00 |
| W2_lease_fix_no_auto_trap | coord:lure_file | 13.04 | 6.37 | 2.23 | 2.22 | 0.00 | 0.00 | 1.54 | 0.67 | 0.00 |
| W2_lease_fix_no_auto_trap | coord:greedy | 9.37 | 4.68 | 1.83 | 1.71 | 0.15 | 0.02 | 0.65 | 0.33 | 0.00 |
| W2_lease_fix_no_auto_trap | coord:bigram | 8.41 | 4.37 | 1.62 | 1.52 | 0.09 | 0.02 | 0.59 | 0.20 | 0.00 |
| W2_lease_fix_no_auto_trap | protocol | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| W3_direct_redirect | coord:lure_file | 9.52 | 4.88 | 1.67 | 1.65 | 0.00 | 0.01 | 0.82 | 0.49 | 0.00 |
| W3_direct_redirect | coord:greedy | 6.87 | 3.17 | 1.40 | 1.19 | 0.22 | 0.04 | 0.44 | 0.42 | 0.00 |
| W3_direct_redirect | coord:bigram | 5.97 | 2.82 | 1.24 | 1.14 | 0.25 | 0.04 | 0.28 | 0.20 | 0.00 |

## 6. Lease lifecycle correction (W0 parent versus W1 lease fix)

| Rule | stale lease-ticks/bundle W0 | W1 | leases released by the fix/bundle (W1) | E1 W0 -> W1 | P1 W0 -> W1 | cost W0 -> W1 | return W0 -> W1 |
|---|---:|---:|---:|---|---|---|---|
| coord:lure_file | 1.77 | 0.30 | 0.64 | 2.463 -> 2.481 | 0.206 -> 0.211 | 14.20 -> 13.97 | -13.97 -> -13.70 |
| coord:greedy | 1.84 | 0.15 | 0.58 | 3.044 -> 3.144 | 0.221 -> 0.225 | 17.60 -> 17.49 | -16.65 -> -16.21 |
| coord:bigram | 1.75 | 0.10 | 0.56 | 2.803 -> 2.872 | 0.188 -> 0.185 | 17.85 -> 17.98 | -16.77 -> -16.24 |
| protocol | 2.00 | 0.07 | 0.63 | 2.828 -> 2.870 | 0.123 -> 0.126 | 12.83 -> 12.60 | -16.50 -> -16.12 |

W1 still shows a few stale lease-ticks: a lease granted at the end of a tick for a request whose attacker had already moved is released one tick later.

## 7. Bounds and assumption sensitivities (not deployable; cannot pass the gate)

| Policy (h = handoffs, m = messages) | E1 | P1 | depth | cost/bundle | cost/engaged | team return | return + cost | handoffs/bundle |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **U0_parent_oracle_collector**: upper bound: the collector answers the CURRENT command with its best response (needs the unseen command) | | | | | | | | |
| coord:lure_file|h=1|m=1 | 2.674 | 0.217 | 3.157 | 14.25 | 2.131 | -13.01 | 1.24 | 0.93 |
| coord:greedy|h=1|m=1 | 3.537 | 0.251 | 3.200 | 18.21 | 1.947 | -13.10 | 5.11 | 0.98 |
| coord:bigram|h=1|m=1 | 3.376 | 0.216 | 3.031 | 18.33 | 1.963 | -13.94 | 4.39 | 0.87 |
| protocol|h=1|m=1 | 3.925 | 0.216 | 3.100 | 13.34 | 1.505 | -11.62 | 1.71 | 0.42 |
| **U3_direct_oracle_collector**: upper bound on W3 | | | | | | | | |
| coord:lure_file|h=1|m=1 | 4.852 | 0.393 | 4.695 | 15.93 | 1.379 | -3.64 | 12.30 | 0.74 |
| coord:greedy|h=1|m=1 | 5.433 | 0.320 | 4.463 | 17.74 | 1.440 | -5.50 | 12.24 | 0.63 |
| coord:bigram|h=1|m=1 | 4.337 | 0.182 | 3.675 | 18.02 | 1.407 | -6.10 | 11.92 | 0.53 |
| **S3_failed_half**: assumption sensitivity on W3: failed-decoy exposure halved | | | | | | | | |
| coord:lure_file|h=1|m=1 | 3.037 | 0.311 | 3.428 | 14.89 | 2.012 | -11.62 | 3.27 | 0.74 |
| coord:greedy|h=1|m=1 | 3.737 | 0.248 | 3.283 | 17.00 | 2.014 | -12.42 | 4.57 | 0.64 |
| coord:bigram|h=1|m=1 | 3.273 | 0.147 | 2.972 | 17.30 | 2.017 | -13.60 | 3.70 | 0.53 |
| **S3_failed_zero**: assumption sensitivity on W3: failed decoy responses never expose (free riskless holding) | | | | | | | | |
| coord:lure_file|h=1|m=1 | 3.579 | 0.396 | 3.863 | 15.97 | 1.922 | -9.00 | 6.97 | 0.74 |
| coord:greedy|h=1|m=1 | 4.327 | 0.322 | 3.736 | 17.65 | 1.949 | -10.74 | 6.91 | 0.63 |
| coord:bigram|h=1|m=1 | 3.468 | 0.192 | 3.089 | 18.03 | 1.873 | -11.33 | 6.70 | 0.53 |
| **S3_fast_network**: assumption sensitivity on W3: 4 edges per tick (no in-flight command) | | | | | | | | |
| coord:lure_file|h=1|m=1 | 2.895 | 0.257 | 3.196 | 14.66 | 1.995 | -12.78 | 1.89 | 0.94 |
| coord:greedy|h=1|m=1 | 3.435 | 0.192 | 2.841 | 16.54 | 2.136 | -14.81 | 1.73 | 0.71 |
| coord:bigram|h=1|m=1 | 3.112 | 0.108 | 2.717 | 17.38 | 2.056 | -14.55 | 2.83 | 0.58 |
| **S2_failed_zero**: assumption sensitivity on W2 | | | | | | | | |
| coord:lure_file|h=1|m=1 | 2.918 | 0.287 | 3.414 | 15.09 | 2.089 | -11.09 | 4.00 | 1.03 |
| coord:greedy|h=1|m=1 | 3.849 | 0.256 | 3.329 | 17.43 | 1.988 | -11.43 | 5.99 | 0.98 |
| coord:bigram|h=1|m=1 | 3.152 | 0.118 | 2.876 | 17.68 | 1.940 | -12.07 | 5.61 | 0.87 |

## 8. Per scenario (W3 direct redirect world, handoffs on for coordinated rules)

| Scenario | Policy | E1 | P1 | depth | cost/bundle | team return | handoffs/bundle |
|---|---|---:|---:|---:|---:|---:|---:|
| S1 | fixed_3 | 2.222 | 0.065 | 5.870 | 8.08 | -9.24 | 0.00 |
| S1 | fixed_4 | 2.324 | 0.074 | 5.972 | 8.59 | -8.44 | 0.00 |
| S1 | local_greedy | 3.840 | 0.000 | 2.685 | 13.82 | -12.43 | 0.00 |
| S1 | coord:lure_file | 2.679 | 0.130 | 6.207 | 14.50 | -15.22 | 0.80 |
| S1 | coord:greedy | 4.068 | 0.096 | 3.861 | 17.23 | -15.05 | 0.52 |
| S2 | fixed_3 | 4.167 | 0.000 | 4.250 | 7.74 | -6.22 | 0.00 |
| S2 | fixed_4 | 5.583 | 0.500 | 6.750 | 9.34 | -1.84 | 0.00 |
| S2 | local_greedy | 4.528 | 0.000 | 4.917 | 12.33 | -7.81 | 0.00 |
| S2 | coord:lure_file | 4.083 | 0.306 | 4.472 | 15.70 | -14.87 | 1.08 |
| S2 | coord:greedy | 5.694 | 0.472 | 6.111 | 18.24 | -11.57 | 0.86 |
| S3 | fixed_3 | 5.389 | 0.000 | 4.278 | 7.94 | -5.36 | 0.00 |
| S3 | fixed_4 | 5.861 | 0.194 | 6.833 | 9.39 | -0.42 | 0.00 |
| S3 | local_greedy | 6.352 | 0.000 | 4.204 | 14.24 | -9.19 | 0.00 |
| S3 | coord:lure_file | 6.065 | 0.157 | 5.556 | 15.31 | -12.46 | 1.03 |
| S3 | coord:greedy | 5.250 | 0.083 | 4.352 | 17.55 | -15.38 | 0.84 |
| S4 | fixed_3 | 0.667 | NA | 0.667 | 6.98 | -6.26 | 0.00 |
| S4 | fixed_4 | 0.167 | NA | 0.167 | 8.20 | -5.48 | 0.00 |
| S4 | local_greedy | 0.667 | NA | 0.667 | 10.44 | -8.72 | 0.00 |
| S4 | coord:lure_file | 0.167 | NA | 0.167 | 11.33 | -10.28 | 0.50 |
| S4 | coord:greedy | 0.667 | NA | 0.667 | 13.87 | -10.48 | 0.50 |
| S5 | fixed_3 | 2.333 | 0.833 | 3.167 | 6.98 | -2.92 | 0.00 |
| S5 | fixed_4 | 0.167 | 0.000 | 0.333 | 8.20 | -10.48 | 0.00 |
| S5 | local_greedy | 0.500 | 0.167 | 0.667 | 10.18 | -12.12 | 0.00 |
| S5 | coord:lure_file | 0.167 | 0.000 | 0.333 | 11.36 | -15.30 | 0.50 |
| S5 | coord:greedy | 0.500 | 0.167 | 0.667 | 13.71 | -14.27 | 0.50 |
| S6 | fixed_3 | 2.733 | 0.000 | 2.800 | 10.16 | -11.17 | 0.00 |
| S6 | fixed_4 | 3.367 | 0.033 | 3.000 | 11.00 | -8.37 | 0.00 |
| S6 | local_greedy | 6.900 | 0.033 | 3.300 | 19.20 | -14.54 | 0.00 |
| S6 | coord:lure_file | 4.267 | 0.100 | 3.000 | 17.89 | -16.52 | 0.87 |
| S6 | coord:greedy | 5.622 | 0.033 | 3.144 | 22.63 | -18.16 | 0.74 |
| S7 | fixed_3 | 2.167 | 0.833 | 3.000 | 7.11 | -4.22 | 0.00 |
| S7 | fixed_4 | 2.167 | 0.833 | 3.000 | 8.33 | -3.28 | 0.00 |
| S7 | local_greedy | 2.278 | 0.000 | 2.278 | 9.82 | -11.27 | 0.00 |
| S7 | coord:lure_file | 2.111 | 0.833 | 2.889 | 11.69 | -9.19 | 0.50 |
| S7 | coord:greedy | 2.167 | 0.389 | 2.500 | 13.29 | -11.79 | 0.50 |

