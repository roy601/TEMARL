# EEMARL v3 audit rules (coordination factorial, spending curves, own vs shared burn log): casinolimit (goal: none)

**Development data only.** The select runs of folds CL1, CL4 on the exact bundles the frozen learner cells were scored on (seeds 10-19, 240 bundles each, uniform seed = seed + 5000). No evaluation run was read. Every run was already analysed in earlier studies.

Privileged rules see the simulator's present (the command about to execute, its zone, exposure, goal flags). They are references for what a better-informed team could reach; they are not policies and not proven upper bounds.

best_fixed on these data: **fixed low_network** (highest E1 of the five fixed responses). Best deployable rule: **joint:predicted_sum@2+low** (highest E1 of every deployable rule; ties: P1, then cost).

## Levels (mean of the development-fold levels)

| Rule | Deployable | E1 | depth | cost_per_engaged | exposed | cost_per_bundle | useful_high_share | lure_engagements_per_bundle | dead_end_exposures_per_bundle |
|---|---|---|---|---|---|---|---|---|---|
| null | yes | 2.273 | 2.202 | 0.000 | 0.436 | 0.000 | - | 0.000 | 0.000 |
| fixed low_network | yes | 20.801 | 7.950 | 1.007 | 0.637 | 62.663 | - | 0.000 | 0.000 |
| fixed high_environment | yes | 3.945 | 3.452 | 13.231 | 0.537 | 156.656 | 0.327 | 0.000 | 0.000 |
| fixed lure_credential | yes | 2.149 | 2.040 | 9.720 | 0.981 | 62.663 | - | 6.448 | 2.561 |
| fixed lure_file | yes | 2.087 | 1.943 | 9.999 | 0.963 | 62.663 | - | 6.262 | 2.480 |
| fixed high_persona | yes | 4.256 | 3.448 | 12.266 | 0.533 | 156.656 | 0.327 | 0.000 | 0.000 |
| independent:allowed | yes | 11.222 | 6.124 | 0.978 | 0.811 | 32.786 | 0.927 | 3.629 | 1.320 |
| rotating.ordinary.provide:allowed | yes | 16.270 | 7.525 | 1.163 | 0.660 | 56.590 | 0.422 | 7.085 | 0.152 |
| rotating.cheap.none:allowed | yes | 11.223 | 6.124 | 0.978 | 0.811 | 32.788 | 0.927 | 3.629 | 1.320 |
| rotating.cheap.provide:allowed | yes | 16.271 | 7.525 | 1.163 | 0.660 | 56.592 | 0.422 | 7.085 | 0.152 |
| priority.ordinary.none:allowed | yes | 11.222 | 6.124 | 0.978 | 0.811 | 32.786 | 0.927 | 3.629 | 1.320 |
| priority.ordinary.provide:allowed | yes | 16.270 | 7.525 | 1.163 | 0.660 | 56.590 | 0.422 | 7.085 | 0.152 |
| priority.cheap.none:allowed | yes | 11.223 | 6.124 | 0.978 | 0.811 | 32.788 | 0.927 | 3.629 | 1.320 |
| joint:allowed | yes | 16.271 | 7.525 | 1.163 | 0.660 | 56.592 | 0.422 | 7.085 | 0.152 |
| independent:lookup | yes | 15.394 | 7.104 | 0.468 | 0.721 | 21.484 | 0.980 | 1.831 | 0.735 |
| rotating.ordinary.provide:lookup | yes | 18.608 | 7.830 | 0.683 | 0.641 | 37.673 | 0.194 | 3.193 | 0.061 |
| rotating.cheap.none:lookup | yes | 15.394 | 7.104 | 0.468 | 0.721 | 21.484 | 0.980 | 1.831 | 0.735 |
| rotating.cheap.provide:lookup | yes | 18.608 | 7.830 | 0.683 | 0.641 | 37.673 | 0.194 | 3.193 | 0.061 |
| priority.ordinary.none:lookup | yes | 15.394 | 7.104 | 0.468 | 0.721 | 21.484 | 0.980 | 1.831 | 0.735 |
| priority.ordinary.provide:lookup | yes | 18.608 | 7.830 | 0.683 | 0.641 | 37.673 | 0.194 | 3.193 | 0.061 |
| priority.cheap.none:lookup | yes | 15.394 | 7.104 | 0.468 | 0.721 | 21.484 | 0.980 | 1.831 | 0.735 |
| joint:lookup | yes | 18.608 | 7.830 | 0.683 | 0.641 | 37.673 | 0.194 | 3.193 | 0.061 |
| independent:predicted | yes | 16.394 | 7.266 | 0.467 | 0.706 | 22.925 | 0.923 | 1.625 | 0.643 |
| rotating.ordinary.provide:predicted | yes | 19.272 | 7.894 | 0.591 | 0.635 | 34.052 | 0.278 | 3.588 | 0.050 |
| rotating.cheap.none:predicted | yes | 16.394 | 7.266 | 0.467 | 0.706 | 22.925 | 0.923 | 1.625 | 0.643 |
| rotating.cheap.provide:predicted | yes | 19.272 | 7.894 | 0.591 | 0.635 | 34.052 | 0.278 | 3.588 | 0.050 |
| priority.ordinary.none:predicted | yes | 16.394 | 7.266 | 0.467 | 0.706 | 22.925 | 0.923 | 1.625 | 0.643 |
| priority.ordinary.provide:predicted | yes | 19.272 | 7.894 | 0.591 | 0.635 | 34.052 | 0.278 | 3.588 | 0.050 |
| priority.cheap.none:predicted | yes | 16.394 | 7.266 | 0.467 | 0.706 | 22.925 | 0.923 | 1.625 | 0.643 |
| joint:predicted | yes | 19.272 | 7.894 | 0.591 | 0.635 | 34.052 | 0.278 | 3.588 | 0.050 |
| independent:predicted_sum | yes | 18.104 | 7.581 | 0.419 | 0.681 | 22.674 | 0.900 | 1.058 | 0.424 |
| rotating.ordinary.provide:predicted_sum | yes | 19.953 | 7.987 | 0.539 | 0.629 | 32.138 | 0.274 | 2.665 | 0.007 |
| rotating.cheap.none:predicted_sum | yes | 18.104 | 7.581 | 0.419 | 0.681 | 22.674 | 0.900 | 1.058 | 0.424 |
| rotating.cheap.provide:predicted_sum | yes | 19.953 | 7.987 | 0.539 | 0.629 | 32.138 | 0.274 | 2.665 | 0.007 |
| priority.ordinary.none:predicted_sum | yes | 18.104 | 7.581 | 0.419 | 0.681 | 22.674 | 0.900 | 1.058 | 0.424 |
| priority.ordinary.provide:predicted_sum | yes | 19.953 | 7.987 | 0.539 | 0.629 | 32.138 | 0.274 | 2.665 | 0.007 |
| priority.cheap.none:predicted_sum | yes | 18.104 | 7.581 | 0.419 | 0.681 | 22.674 | 0.900 | 1.058 | 0.424 |
| joint:predicted_sum | yes | 19.953 | 7.987 | 0.539 | 0.629 | 32.138 | 0.274 | 2.665 | 0.007 |
| independent:tech | no | 12.121 | 6.561 | 0.915 | 0.847 | 33.031 | 0.951 | 4.471 | 1.683 |
| rotating.ordinary.provide:tech | no | 21.324 | 8.864 | 0.896 | 0.651 | 57.279 | 0.416 | 11.007 | 0.314 |
| rotating.cheap.none:tech | no | 12.121 | 6.561 | 0.915 | 0.847 | 33.032 | 0.951 | 4.471 | 1.683 |
| rotating.cheap.provide:tech | no | 21.325 | 8.864 | 0.896 | 0.651 | 57.280 | 0.416 | 11.007 | 0.314 |
| priority.ordinary.none:tech | no | 12.121 | 6.561 | 0.915 | 0.847 | 33.031 | 0.951 | 4.471 | 1.683 |
| priority.ordinary.provide:tech | no | 21.324 | 8.864 | 0.896 | 0.651 | 57.279 | 0.416 | 11.007 | 0.314 |
| priority.cheap.none:tech | no | 12.121 | 6.561 | 0.915 | 0.847 | 33.032 | 0.951 | 4.471 | 1.683 |
| joint:tech | no | 21.325 | 8.864 | 0.896 | 0.651 | 57.280 | 0.416 | 11.007 | 0.314 |
| independent:lookup@0.1 | yes | 15.471 | 7.086 | 0.455 | 0.721 | 20.979 | 0.983 | 1.831 | 0.739 |
| independent:lookup@0.2 | yes | 15.471 | 7.086 | 0.455 | 0.721 | 20.949 | 0.983 | 1.831 | 0.739 |
| independent:lookup@0.3 | yes | 15.471 | 7.086 | 0.454 | 0.721 | 20.919 | 0.983 | 1.831 | 0.739 |
| independent:lookup@0.5 | yes | 15.471 | 7.086 | 0.453 | 0.721 | 20.889 | - | 1.831 | 0.739 |
| independent:lookup@0.75 | yes | 15.503 | 7.073 | 0.440 | 0.723 | 20.260 | - | 1.836 | 0.743 |
| independent:lookup@1 | yes | 15.503 | 7.073 | 0.440 | 0.723 | 20.260 | - | 1.836 | 0.743 |
| independent:lookup@1.5 | yes | 15.503 | 7.067 | 0.438 | 0.723 | 20.140 | - | 1.835 | 0.743 |
| independent:lookup@2 | yes | 15.503 | 7.067 | 0.438 | 0.723 | 20.140 | - | 1.835 | 0.743 |
| independent:lookup@3 | yes | 15.503 | 7.067 | 0.438 | 0.723 | 20.140 | - | 1.835 | 0.743 |
| independent:lookup@-2 | yes | 5.530 | 4.229 | 5.909 | 0.591 | 98.033 | 0.899 | 0.000 | 0.000 |
| independent:lookup@-1 | yes | 15.553 | 7.444 | 0.957 | 0.655 | 44.690 | 0.905 | 0.813 | 0.271 |
| independent:lookup@-0.5 | yes | 15.580 | 7.325 | 0.614 | 0.709 | 28.669 | 0.965 | 1.583 | 0.616 |
| independent:lookup@-0.25 | yes | 15.394 | 7.104 | 0.471 | 0.721 | 21.660 | 0.982 | 1.831 | 0.736 |
| independent:predicted@0.1 | yes | 16.355 | 7.232 | 0.461 | 0.707 | 22.569 | 0.970 | 1.630 | 0.647 |
| independent:predicted@0.2 | yes | 16.376 | 7.229 | 0.457 | 0.707 | 22.419 | 0.971 | 1.630 | 0.648 |
| independent:predicted@0.3 | yes | 16.416 | 7.228 | 0.453 | 0.708 | 22.270 | 0.955 | 1.630 | 0.650 |
| independent:predicted@0.5 | yes | 16.449 | 7.230 | 0.450 | 0.708 | 22.150 | 1.000 | 1.627 | 0.649 |
| independent:predicted@0.75 | yes | 16.450 | 7.230 | 0.446 | 0.708 | 21.970 | - | 1.627 | 0.649 |
| independent:predicted@1 | yes | 16.450 | 7.230 | 0.446 | 0.708 | 21.970 | - | 1.627 | 0.649 |
| independent:predicted@1.5 | yes | 16.450 | 7.230 | 0.446 | 0.708 | 21.970 | - | 1.627 | 0.649 |
| independent:predicted@2 | yes | 16.459 | 7.228 | 0.408 | 0.708 | 20.140 | - | 1.628 | 0.650 |
| independent:predicted@3 | yes | 16.459 | 7.228 | 0.408 | 0.708 | 20.140 | - | 1.628 | 0.650 |
| independent:predicted@-2 | yes | 5.701 | 4.292 | 5.715 | 0.590 | 97.755 | 0.900 | 0.107 | 0.004 |
| independent:predicted@-1 | yes | 15.806 | 7.469 | 1.142 | 0.645 | 54.111 | 0.919 | 0.811 | 0.252 |
| independent:predicted@-0.5 | yes | 16.288 | 7.352 | 0.649 | 0.699 | 31.710 | 0.934 | 1.529 | 0.575 |
| independent:predicted@-0.25 | yes | 16.415 | 7.311 | 0.511 | 0.705 | 25.129 | 0.936 | 1.611 | 0.629 |
| independent:predicted_sum+low | yes | 19.088 | 7.672 | 1.141 | 0.684 | 65.199 | 0.900 | 1.001 | 0.399 |
| independent:predicted_sum@0.1+low | yes | 19.054 | 7.638 | 1.137 | 0.685 | 64.892 | 0.959 | 1.005 | 0.402 |
| independent:predicted_sum@0.2+low | yes | 19.057 | 7.633 | 1.135 | 0.685 | 64.787 | 0.959 | 1.005 | 0.403 |
| independent:predicted_sum@0.3+low | yes | 19.069 | 7.630 | 1.133 | 0.686 | 64.694 | 0.941 | 1.003 | 0.404 |
| independent:predicted_sum@0.5+low | yes | 19.083 | 7.630 | 1.131 | 0.685 | 64.610 | 1.000 | 1.002 | 0.404 |
| independent:predicted_sum@0.75+low | yes | 19.084 | 7.630 | 1.128 | 0.685 | 64.479 | - | 1.002 | 0.404 |
| independent:predicted_sum@1+low | yes | 19.085 | 7.629 | 1.128 | 0.685 | 64.476 | - | 1.002 | 0.404 |
| independent:predicted_sum@1.5+low | yes | 19.085 | 7.629 | 1.128 | 0.685 | 64.476 | - | 1.002 | 0.404 |
| independent:predicted_sum@2+low | yes | 19.092 | 7.629 | 1.096 | 0.685 | 62.663 | - | 1.004 | 0.404 |
| independent:predicted_sum@3+low | yes | 19.092 | 7.629 | 1.096 | 0.685 | 62.663 | - | 1.004 | 0.404 |
| independent:predicted_sum@-2+low | yes | 7.080 | 4.802 | 6.604 | 0.599 | 140.288 | 0.900 | 0.101 | 0.003 |
| independent:predicted_sum@-1+low | yes | 18.847 | 7.931 | 1.663 | 0.639 | 94.004 | 0.912 | 0.466 | 0.132 |
| independent:predicted_sum@-0.5+low | yes | 19.158 | 7.733 | 1.266 | 0.680 | 72.670 | 0.924 | 0.965 | 0.355 |
| independent:predicted_sum@-0.25+low | yes | 19.101 | 7.684 | 1.171 | 0.684 | 66.956 | 0.923 | 1.017 | 0.397 |
| joint:lookup@0.1 | yes | 18.711 | 7.816 | 0.673 | 0.641 | 37.208 | 0.149 | 3.198 | 0.061 |
| joint:lookup@0.2 | yes | 18.711 | 7.816 | 0.673 | 0.641 | 37.216 | 0.144 | 3.198 | 0.061 |
| joint:lookup@0.3 | yes | 18.711 | 7.816 | 0.673 | 0.641 | 37.225 | 0.143 | 3.200 | 0.061 |
| joint:lookup@0.5 | yes | 18.711 | 7.816 | 0.672 | 0.641 | 37.200 | 0.141 | 3.200 | 0.061 |
| joint:lookup@0.75 | yes | 18.772 | 7.805 | 0.661 | 0.642 | 36.608 | 0.062 | 3.206 | 0.062 |
| joint:lookup@1 | yes | 18.772 | 7.805 | 0.661 | 0.642 | 36.608 | 0.062 | 3.206 | 0.062 |
| joint:lookup@1.5 | yes | 18.773 | 7.798 | 0.659 | 0.642 | 36.510 | 0.042 | 3.212 | 0.062 |
| joint:lookup@2 | yes | 18.773 | 7.798 | 0.659 | 0.642 | 36.510 | 0.042 | 3.212 | 0.062 |
| joint:lookup@3 | yes | 18.773 | 7.798 | 0.659 | 0.642 | 36.510 | 0.042 | 3.212 | 0.062 |
| joint:lookup@-2 | yes | 6.234 | 4.598 | 5.269 | 0.596 | 98.563 | 0.899 | 0.025 | 0.000 |
| joint:lookup@-1 | yes | 16.758 | 7.721 | 0.981 | 0.628 | 49.274 | 0.795 | 1.374 | 0.020 |
| joint:lookup@-0.5 | yes | 18.159 | 7.928 | 0.733 | 0.638 | 39.906 | 0.523 | 2.659 | 0.048 |
| joint:lookup@-0.25 | yes | 18.602 | 7.829 | 0.686 | 0.641 | 37.843 | 0.208 | 3.194 | 0.061 |
| joint:predicted@0.1 | yes | 19.250 | 7.864 | 0.588 | 0.635 | 33.836 | 0.255 | 3.602 | 0.050 |
| joint:predicted@0.2 | yes | 19.280 | 7.862 | 0.585 | 0.635 | 33.715 | 0.243 | 3.610 | 0.050 |
| joint:predicted@0.3 | yes | 19.336 | 7.862 | 0.583 | 0.635 | 33.630 | 0.226 | 3.619 | 0.050 |
| joint:predicted@0.5 | yes | 19.366 | 7.863 | 0.580 | 0.636 | 33.528 | 0.215 | 3.613 | 0.050 |
| joint:predicted@0.75 | yes | 19.366 | 7.862 | 0.578 | 0.636 | 33.402 | 0.196 | 3.613 | 0.050 |
| joint:predicted@1 | yes | 19.366 | 7.862 | 0.578 | 0.636 | 33.397 | 0.195 | 3.613 | 0.050 |
| joint:predicted@1.5 | yes | 19.366 | 7.862 | 0.578 | 0.636 | 33.397 | 0.195 | 3.613 | 0.050 |
| joint:predicted@2 | yes | 19.380 | 7.861 | 0.545 | 0.636 | 31.568 | 0.085 | 3.618 | 0.050 |
| joint:predicted@3 | yes | 19.380 | 7.861 | 0.545 | 0.636 | 31.568 | 0.085 | 3.618 | 0.050 |
| joint:predicted@-2 | yes | 6.423 | 4.630 | 5.102 | 0.594 | 98.312 | 0.899 | 0.121 | 0.000 |
| joint:predicted@-1 | yes | 16.726 | 7.706 | 1.149 | 0.620 | 57.667 | 0.859 | 1.196 | 0.022 |
| joint:predicted@-0.5 | yes | 18.730 | 7.885 | 0.727 | 0.631 | 40.804 | 0.611 | 3.065 | 0.043 |
| joint:predicted@-0.25 | yes | 19.178 | 7.926 | 0.626 | 0.635 | 35.867 | 0.415 | 3.443 | 0.047 |
| joint:predicted_sum+low | yes | 20.906 | 8.065 | 1.163 | 0.637 | 72.716 | 0.275 | 2.439 | 0.007 |
| joint:predicted_sum@0.1+low | yes | 20.884 | 8.037 | 1.161 | 0.637 | 72.499 | 0.251 | 2.450 | 0.007 |
| joint:predicted_sum@0.2+low | yes | 20.894 | 8.032 | 1.159 | 0.637 | 72.403 | 0.241 | 2.455 | 0.007 |
| joint:predicted_sum@0.3+low | yes | 20.916 | 8.030 | 1.157 | 0.638 | 72.339 | 0.228 | 2.464 | 0.007 |
| joint:predicted_sum@0.5+low | yes | 20.932 | 8.029 | 1.154 | 0.637 | 72.261 | 0.219 | 2.468 | 0.007 |
| joint:predicted_sum@0.75+low | yes | 20.929 | 8.029 | 1.153 | 0.637 | 72.160 | 0.201 | 2.466 | 0.007 |
| joint:predicted_sum@1+low | yes | 20.931 | 8.028 | 1.153 | 0.637 | 72.154 | 0.200 | 2.466 | 0.007 |
| joint:predicted_sum@1.5+low | yes | 20.931 | 8.028 | 1.153 | 0.637 | 72.154 | 0.200 | 2.466 | 0.007 |
| joint:predicted_sum@2+low | yes | 20.938 | 8.028 | 1.123 | 0.637 | 70.341 | 0.080 | 2.468 | 0.007 |
| joint:predicted_sum@3+low | yes | 20.938 | 8.028 | 1.123 | 0.637 | 70.341 | 0.080 | 2.468 | 0.007 |
| joint:predicted_sum@-2+low | yes | 7.790 | 5.092 | 6.026 | 0.603 | 140.837 | 0.899 | 0.116 | 0.000 |
| joint:predicted_sum@-1+low | yes | 19.342 | 8.049 | 1.658 | 0.622 | 96.289 | 0.861 | 0.682 | 0.002 |
| joint:predicted_sum@-0.5+low | yes | 20.691 | 8.059 | 1.273 | 0.634 | 78.853 | 0.605 | 2.086 | 0.006 |
| joint:predicted_sum@-0.25+low | yes | 20.925 | 8.083 | 1.187 | 0.637 | 74.282 | 0.407 | 2.370 | 0.005 |
| independent:allowed_burn | yes | 11.562 | 6.180 | 0.223 | 0.769 | 7.729 | 0.941 | 3.002 | 1.152 |
| independent:allowed_burn_own | yes | 11.744 | 6.241 | 0.658 | 0.778 | 23.104 | 0.940 | 3.120 | 1.176 |
| independent:lookup_burn | yes | 15.093 | 7.000 | 0.136 | 0.691 | 6.174 | 0.991 | 1.516 | 0.617 |
| independent:lookup_burn_own | yes | 15.300 | 7.040 | 0.332 | 0.697 | 15.160 | 0.973 | 1.575 | 0.639 |
| independent:predicted_burn | yes | 16.142 | 7.181 | 0.133 | 0.675 | 6.466 | 0.806 | 1.259 | 0.515 |
| independent:predicted_burn_own | yes | 16.307 | 7.213 | 0.347 | 0.683 | 16.948 | 0.879 | 1.346 | 0.544 |
| independent:lookup_burn+low | yes | 16.951 | 7.303 | 1.250 | 0.711 | 63.025 | - | 1.529 | 0.617 |
| independent:lookup_burn_own+low | yes | 16.857 | 7.289 | 1.263 | 0.712 | 63.340 | 0.973 | 1.560 | 0.629 |
| independent:predicted_burn+low | yes | 17.993 | 7.460 | 1.169 | 0.697 | 63.029 | 0.798 | 1.278 | 0.517 |
| independent:predicted_burn_own+low | yes | 17.915 | 7.447 | 1.212 | 0.698 | 65.020 | 0.888 | 1.320 | 0.529 |
| joint:allowed_burn | yes | 16.022 | 7.458 | 0.368 | 0.642 | 17.659 | 0.542 | 6.253 | 0.150 |
| joint:allowed_burn_own | yes | 16.236 | 7.508 | 0.760 | 0.645 | 36.955 | 0.462 | 6.421 | 0.150 |
| joint:lookup_burn | yes | 17.839 | 7.682 | 0.204 | 0.625 | 10.887 | 0.286 | 2.734 | 0.057 |
| joint:lookup_burn_own | yes | 18.114 | 7.735 | 0.478 | 0.631 | 25.672 | 0.195 | 2.820 | 0.058 |
| joint:predicted_burn | yes | 18.494 | 7.734 | 0.197 | 0.621 | 10.929 | 0.273 | 3.056 | 0.046 |
| joint:predicted_burn_own | yes | 18.775 | 7.794 | 0.424 | 0.626 | 23.785 | 0.333 | 3.176 | 0.047 |
| joint:lookup_burn+low | yes | 19.861 | 7.917 | 1.105 | 0.648 | 65.497 | 0.286 | 2.594 | 0.054 |
| joint:lookup_burn_own+low | yes | 19.810 | 7.914 | 1.213 | 0.648 | 71.558 | 0.192 | 2.640 | 0.055 |
| joint:predicted_burn+low | yes | 20.426 | 7.997 | 1.071 | 0.642 | 65.446 | 0.272 | 2.906 | 0.044 |
| joint:predicted_burn_own+low | yes | 20.373 | 7.995 | 1.151 | 0.642 | 70.129 | 0.340 | 2.956 | 0.045 |
| learner IPPO_CF_strict C10 | yes | 19.231 | 7.724 | 0.304 | 0.627 | 17.761 | - | 0.168 | 0.068 |
| learner MAPPO_CF_silent C10 | yes | 20.068 | 7.894 | 0.394 | 0.626 | 23.719 | - | 0.001 | 0.000 |
| learner strict_IPPO C00 | yes | 20.207 | 7.903 | 0.784 | 0.636 | 47.415 | - | 0.082 | 0.032 |

## Headroom against each comparator (paired by seed on identical bundles)

Gate (provisional, PLAN.md Stage 1): GO if the best rule's gain, with the frozen guard holding, is at least 2 x the frozen minimum (E1 0.5, depth 0.5, P1 0.03, cost per engaged 5% of the comparator).

### against best_fixed (fixed low_network)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 20.801 | 0.500 | rotating.cheap.provide:tech | +0.523 [0.255, 0.791] | joint:predicted_sum@2+low | +0.137 [0.085, 0.188] | **NO-GO** |
| depth | 7.950 | 0.500 | rotating.ordinary.provide:tech | +0.914 [0.857, 0.970] | joint:predicted_sum@-0.25+low | +0.133 [0.113, 0.152] | **NO-GO** |
| cost_per_engaged | 1.007 | 0.050 | rotating.ordinary.provide:predicted_sum | -0.467 [-0.474, -0.461] | rotating.ordinary.provide:predicted_sum | -0.467 [-0.474, -0.461] | **GO** |

Rules better than best_fixed on every metric by at least its minimum: rotating.cheap.provide:tech, joint:tech, rotating.ordinary.provide:tech, priority.ordinary.provide:tech

### against best_deployable (joint:predicted_sum@2+low)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 20.938 | 0.500 | rotating.cheap.provide:tech | +0.387 [0.139, 0.635] | joint:predicted_sum@3+low | +0.000 | **NO-GO** |
| depth | 8.028 | 0.500 | rotating.ordinary.provide:tech | +0.836 [0.778, 0.895] | joint:predicted_sum@-0.25+low | +0.055 [0.044, 0.067] | **NO-GO** |
| cost_per_engaged | 1.123 | 0.056 | rotating.ordinary.provide:predicted_sum | -0.583 [-0.591, -0.576] | rotating.ordinary.provide:predicted_sum | -0.583 [-0.591, -0.576] | **GO** |

Rules better than best_deployable on every metric by at least its minimum: **none**

### against IPPO_CF_strict C10

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 19.231 | 0.500 | rotating.cheap.provide:tech | +2.094 [1.685, 2.502] | joint:predicted_sum@2+low | +1.707 [1.416, 1.998] | **GO** |
| depth | 7.724 | 0.500 | rotating.ordinary.provide:tech | +1.140 [1.055, 1.225] | joint:predicted_sum@-0.25+low | +0.359 [0.296, 0.422] | **GO** |
| cost_per_engaged | 0.304 | 0.015 | joint:predicted_burn | -0.107 [-0.173, -0.041] | joint:predicted_burn | -0.107 [-0.173, -0.041] | **GO** |

Rules better than IPPO_CF_strict C10 on every metric by at least its minimum: **none**

### against MAPPO_CF_silent C10

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 20.068 | 0.500 | rotating.cheap.provide:tech | +1.257 [0.984, 1.529] | joint:predicted_sum@2+low | +0.870 [0.672, 1.068] | **GO** |
| depth | 7.894 | 0.500 | rotating.ordinary.provide:tech | +0.970 [0.917, 1.022] | joint:predicted_sum@-0.25+low | +0.189 [0.154, 0.223] | **NO-GO** |
| cost_per_engaged | 0.394 | 0.020 | rotating.ordinary.provide:predicted_sum | +0.146 [0.096, 0.196] | rotating.ordinary.provide:predicted_sum | +0.146 [0.096, 0.196] | **NO-GO** |

Rules better than MAPPO_CF_silent C10 on every metric by at least its minimum: **none**

### against strict_IPPO C00

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 20.207 | 0.500 | rotating.cheap.provide:tech | +1.117 [0.794, 1.441] | joint:predicted_sum@2+low | +0.731 [0.486, 0.975] | **GO** |
| depth | 7.903 | 0.500 | rotating.ordinary.provide:tech | +0.961 [0.904, 1.018] | joint:predicted_sum@-0.25+low | +0.180 [0.140, 0.220] | **NO-GO** |
| cost_per_engaged | 0.784 | 0.039 | rotating.ordinary.provide:predicted_sum | -0.245 [-0.392, -0.097] | rotating.ordinary.provide:predicted_sum | -0.245 [-0.392, -0.097] | **GO** |

Rules better than strict_IPPO C00 on every metric by at least its minimum: **none**

## Value of information and of coordination (paired contrasts, mean of fold means)

| Contrast | E1 | depth | cost_per_engaged |
|---|---|---|---|
| independent:lookup - independent:allowed | +4.172 [3.993, 4.351] | +0.981 [0.928, 1.033] | -0.511 [-0.521, -0.500] |
| independent:tech - independent:lookup | -3.273 [-3.522, -3.024] | -0.544 [-0.619, -0.469] | +0.448 [0.434, 0.461] |
| independent:lookup_burn - independent:lookup | -0.301 [-0.404, -0.197] | -0.105 [-0.131, -0.079] | -0.332 [-0.338, -0.325] |
| independent:predicted - independent:lookup | +1.000 [0.887, 1.113] | +0.162 [0.130, 0.194] | -0.001 [-0.004, 0.003] |
| independent:tech - independent:predicted | -4.272 [-4.484, -4.061] | -0.706 [-0.773, -0.639] | +0.448 [0.435, 0.461] |
| independent:predicted_burn - independent:lookup_burn | +1.049 [0.943, 1.155] | +0.181 [0.155, 0.207] | -0.003 [-0.003, -0.002] |
| independent:predicted_burn+low - independent:lookup_burn+low | +1.043 [0.918, 1.168] | +0.157 [0.128, 0.186] | -0.080 [-0.090, -0.070] |
| independent:tech - independent:allowed | +0.900 [0.760, 1.039] | +0.437 [0.391, 0.483] | -0.063 [-0.076, -0.051] |
| independent:allowed_burn - independent:allowed | +0.340 [0.213, 0.467] | +0.056 [0.025, 0.088] | -0.755 [-0.768, -0.743] |
| joint:lookup - joint:allowed | +2.337 [2.154, 2.520] | +0.305 [0.254, 0.356] | -0.480 [-0.491, -0.468] |
| joint:tech - joint:lookup | +2.716 [2.441, 2.991] | +1.034 [0.972, 1.096] | +0.213 [0.202, 0.225] |
| joint:lookup_burn - joint:lookup | -0.769 [-0.858, -0.680] | -0.148 [-0.169, -0.127] | -0.479 [-0.489, -0.469] |
| joint:predicted - joint:lookup | +0.664 [0.544, 0.783] | +0.064 [0.040, 0.088] | -0.092 [-0.096, -0.087] |
| joint:tech - joint:predicted | +2.053 [1.772, 2.333] | +0.970 [0.911, 1.029] | +0.305 [0.294, 0.316] |
| joint:predicted_burn - joint:lookup_burn | +0.655 [0.560, 0.750] | +0.052 [0.030, 0.075] | -0.007 [-0.009, -0.006] |
| joint:predicted_burn+low - joint:lookup_burn+low | +0.565 [0.470, 0.659] | +0.081 [0.061, 0.100] | -0.034 [-0.040, -0.029] |
| joint:tech - joint:allowed | +5.053 [4.756, 5.351] | +1.339 [1.266, 1.412] | -0.266 [-0.283, -0.250] |
| joint:allowed_burn - joint:allowed | -0.250 [-0.351, -0.148] | -0.068 [-0.089, -0.046] | -0.795 [-0.811, -0.779] |
| joint:allowed - independent:allowed | +5.049 [4.894, 5.205] | +1.401 [1.352, 1.451] | +0.184 [0.173, 0.195] |
| joint:allowed_burn - independent:allowed_burn | +4.460 [4.285, 4.634] | +1.277 [1.215, 1.340] | +0.145 [0.141, 0.148] |
| joint:lookup - independent:lookup | +3.214 [3.059, 3.370] | +0.726 [0.694, 0.757] | +0.215 [0.210, 0.221] |
| joint:lookup_burn - independent:lookup_burn | +2.746 [2.596, 2.896] | +0.682 [0.655, 0.710] | +0.068 [0.066, 0.071] |
| joint:predicted - independent:predicted | +2.878 [2.716, 3.041] | +0.628 [0.592, 0.663] | +0.125 [0.119, 0.130] |
| joint:predicted_burn - independent:predicted_burn | +2.352 [2.228, 2.475] | +0.554 [0.525, 0.582] | +0.064 [0.061, 0.066] |
| joint:predicted_sum - independent:predicted_sum | +1.849 [1.770, 1.928] | +0.407 [0.386, 0.428] | +0.121 [0.118, 0.123] |
| joint:tech - independent:tech | +9.203 [8.975, 9.431] | +2.304 [2.242, 2.365] | -0.019 [-0.030, -0.008] |
| joint:allowed_burn_own - independent:allowed_burn_own | +4.492 [4.320, 4.665] | +1.267 [1.208, 1.326] | +0.102 [0.092, 0.112] |
| joint:lookup_burn_own - independent:lookup_burn_own | +2.814 [2.686, 2.942] | +0.694 [0.665, 0.723] | +0.146 [0.141, 0.152] |
| joint:predicted_burn_own - independent:predicted_burn_own | +2.469 [2.338, 2.600] | +0.582 [0.551, 0.612] | +0.077 [0.073, 0.081] |

## Burn posterior (deployable, shared decoy logs): calibration under each rule

| Rule | Observations | Exposed share | Brier | Brier of the base rate | ECE |
|---|---|---|---|---|---|
| null | 1140840 | 0.440 | 0.1277 | 0.2464 | 0.0026 |
| fixed low_network | 1140840 | 0.631 | 0.0221 | 0.2327 | 0.0003 |
| fixed high_environment | 1140840 | 0.546 | 0.0855 | 0.2479 | 0.0019 |
| fixed lure_credential | 1140840 | 0.949 | 0.0199 | 0.0482 | 0.0004 |
| fixed lure_file | 1140840 | 0.943 | 0.0221 | 0.0540 | 0.0003 |
| fixed high_persona | 1140840 | 0.537 | 0.0800 | 0.2486 | 0.0024 |
| independent:allowed | 1140840 | 0.773 | 0.0191 | 0.1753 | 0.0005 |
| rotating.ordinary.provide:allowed | 1140840 | 0.655 | 0.0237 | 0.2259 | 0.0022 |
| rotating.cheap.none:allowed | 1140840 | 0.773 | 0.0191 | 0.1753 | 0.0005 |
| rotating.cheap.provide:allowed | 1140840 | 0.655 | 0.0237 | 0.2259 | 0.0022 |
| priority.ordinary.none:allowed | 1140840 | 0.773 | 0.0191 | 0.1753 | 0.0005 |
| priority.ordinary.provide:allowed | 1140840 | 0.655 | 0.0237 | 0.2259 | 0.0022 |
| priority.cheap.none:allowed | 1140840 | 0.773 | 0.0191 | 0.1753 | 0.0005 |
| joint:allowed | 1140840 | 0.655 | 0.0237 | 0.2259 | 0.0022 |
| independent:lookup | 1140840 | 0.712 | 0.0201 | 0.2052 | 0.0004 |
| rotating.ordinary.provide:lookup | 1140840 | 0.638 | 0.0230 | 0.2309 | 0.0010 |
| rotating.cheap.none:lookup | 1140840 | 0.712 | 0.0201 | 0.2052 | 0.0004 |
| rotating.cheap.provide:lookup | 1140840 | 0.638 | 0.0230 | 0.2309 | 0.0010 |
| priority.ordinary.none:lookup | 1140840 | 0.712 | 0.0201 | 0.2052 | 0.0004 |
| priority.ordinary.provide:lookup | 1140840 | 0.638 | 0.0230 | 0.2309 | 0.0010 |
| priority.cheap.none:lookup | 1140840 | 0.712 | 0.0201 | 0.2052 | 0.0004 |
| joint:lookup | 1140840 | 0.638 | 0.0230 | 0.2309 | 0.0010 |
| independent:predicted | 1140840 | 0.698 | 0.0200 | 0.2108 | 0.0003 |
| rotating.ordinary.provide:predicted | 1140840 | 0.633 | 0.0226 | 0.2324 | 0.0008 |
| rotating.cheap.none:predicted | 1140840 | 0.698 | 0.0200 | 0.2108 | 0.0003 |
| rotating.cheap.provide:predicted | 1140840 | 0.633 | 0.0226 | 0.2324 | 0.0008 |
| priority.ordinary.none:predicted | 1140840 | 0.698 | 0.0200 | 0.2108 | 0.0003 |
| priority.ordinary.provide:predicted | 1140840 | 0.633 | 0.0226 | 0.2324 | 0.0008 |
| priority.cheap.none:predicted | 1140840 | 0.698 | 0.0200 | 0.2108 | 0.0003 |
| joint:predicted | 1140840 | 0.633 | 0.0226 | 0.2324 | 0.0008 |
| independent:predicted_sum | 1140840 | 0.668 | 0.0210 | 0.2217 | 0.0003 |
| rotating.ordinary.provide:predicted_sum | 1140840 | 0.622 | 0.0226 | 0.2351 | 0.0004 |
| rotating.cheap.none:predicted_sum | 1140840 | 0.668 | 0.0210 | 0.2217 | 0.0003 |
| rotating.cheap.provide:predicted_sum | 1140840 | 0.622 | 0.0226 | 0.2351 | 0.0004 |
| priority.ordinary.none:predicted_sum | 1140840 | 0.668 | 0.0210 | 0.2217 | 0.0003 |
| priority.ordinary.provide:predicted_sum | 1140840 | 0.622 | 0.0226 | 0.2351 | 0.0004 |
| priority.cheap.none:predicted_sum | 1140840 | 0.668 | 0.0210 | 0.2217 | 0.0003 |
| joint:predicted_sum | 1140840 | 0.622 | 0.0226 | 0.2351 | 0.0004 |
| independent:tech | 1140840 | 0.813 | 0.0151 | 0.1522 | 0.0005 |
| rotating.ordinary.provide:tech | 1140840 | 0.654 | 0.0195 | 0.2264 | 0.0036 |
| rotating.cheap.none:tech | 1140840 | 0.813 | 0.0151 | 0.1522 | 0.0005 |
| rotating.cheap.provide:tech | 1140840 | 0.654 | 0.0195 | 0.2264 | 0.0036 |
| priority.ordinary.none:tech | 1140840 | 0.813 | 0.0151 | 0.1522 | 0.0005 |
| priority.ordinary.provide:tech | 1140840 | 0.654 | 0.0195 | 0.2264 | 0.0036 |
| priority.cheap.none:tech | 1140840 | 0.813 | 0.0151 | 0.1522 | 0.0005 |
| joint:tech | 1140840 | 0.654 | 0.0195 | 0.2264 | 0.0036 |
| independent:lookup@0.1 | 1140840 | 0.712 | 0.0200 | 0.2051 | 0.0004 |
| independent:lookup@0.2 | 1140840 | 0.712 | 0.0200 | 0.2051 | 0.0004 |
| independent:lookup@0.3 | 1140840 | 0.712 | 0.0200 | 0.2051 | 0.0004 |
| independent:lookup@0.5 | 1140840 | 0.712 | 0.0200 | 0.2051 | 0.0004 |
| independent:lookup@0.75 | 1140840 | 0.713 | 0.0200 | 0.2048 | 0.0004 |
| independent:lookup@1 | 1140840 | 0.713 | 0.0200 | 0.2048 | 0.0004 |
| independent:lookup@1.5 | 1140840 | 0.713 | 0.0200 | 0.2047 | 0.0004 |
| independent:lookup@2 | 1140840 | 0.713 | 0.0200 | 0.2047 | 0.0004 |
| independent:lookup@3 | 1140840 | 0.713 | 0.0200 | 0.2047 | 0.0004 |
| independent:lookup@-2 | 1140840 | 0.599 | 0.0657 | 0.2403 | 0.0025 |
| independent:lookup@-1 | 1140840 | 0.655 | 0.0241 | 0.2258 | 0.0005 |
| independent:lookup@-0.5 | 1140840 | 0.694 | 0.0212 | 0.2122 | 0.0004 |
| independent:lookup@-0.25 | 1140840 | 0.712 | 0.0201 | 0.2052 | 0.0004 |
| independent:predicted@0.1 | 1140840 | 0.698 | 0.0200 | 0.2106 | 0.0003 |
| independent:predicted@0.2 | 1140840 | 0.698 | 0.0200 | 0.2106 | 0.0003 |
| independent:predicted@0.3 | 1140840 | 0.698 | 0.0200 | 0.2106 | 0.0004 |
| independent:predicted@0.5 | 1140840 | 0.699 | 0.0200 | 0.2106 | 0.0004 |
| independent:predicted@0.75 | 1140840 | 0.699 | 0.0200 | 0.2106 | 0.0004 |
| independent:predicted@1 | 1140840 | 0.699 | 0.0200 | 0.2106 | 0.0004 |
| independent:predicted@1.5 | 1140840 | 0.699 | 0.0200 | 0.2106 | 0.0004 |
| independent:predicted@2 | 1140840 | 0.698 | 0.0200 | 0.2107 | 0.0004 |
| independent:predicted@3 | 1140840 | 0.698 | 0.0200 | 0.2107 | 0.0004 |
| independent:predicted@-2 | 1140840 | 0.593 | 0.0657 | 0.2413 | 0.0016 |
| independent:predicted@-1 | 1140840 | 0.651 | 0.0248 | 0.2272 | 0.0004 |
| independent:predicted@-0.5 | 1140840 | 0.688 | 0.0209 | 0.2147 | 0.0004 |
| independent:predicted@-0.25 | 1140840 | 0.696 | 0.0201 | 0.2117 | 0.0005 |
| independent:predicted_sum+low | 1140840 | 0.674 | 0.0197 | 0.2196 | 0.0003 |
| independent:predicted_sum@0.1+low | 1140840 | 0.675 | 0.0197 | 0.2195 | 0.0003 |
| independent:predicted_sum@0.2+low | 1140840 | 0.675 | 0.0197 | 0.2195 | 0.0003 |
| independent:predicted_sum@0.3+low | 1140840 | 0.675 | 0.0197 | 0.2194 | 0.0003 |
| independent:predicted_sum@0.5+low | 1140840 | 0.675 | 0.0197 | 0.2195 | 0.0003 |
| independent:predicted_sum@0.75+low | 1140840 | 0.675 | 0.0197 | 0.2195 | 0.0003 |
| independent:predicted_sum@1+low | 1140840 | 0.675 | 0.0197 | 0.2195 | 0.0003 |
| independent:predicted_sum@1.5+low | 1140840 | 0.675 | 0.0197 | 0.2195 | 0.0003 |
| independent:predicted_sum@2+low | 1140840 | 0.674 | 0.0197 | 0.2196 | 0.0003 |
| independent:predicted_sum@3+low | 1140840 | 0.674 | 0.0197 | 0.2196 | 0.0003 |
| independent:predicted_sum@-2+low | 1140840 | 0.606 | 0.0520 | 0.2389 | 0.0006 |
| independent:predicted_sum@-1+low | 1140840 | 0.643 | 0.0230 | 0.2295 | 0.0004 |
| independent:predicted_sum@-0.5+low | 1140840 | 0.669 | 0.0201 | 0.2215 | 0.0003 |
| independent:predicted_sum@-0.25+low | 1140840 | 0.674 | 0.0197 | 0.2197 | 0.0003 |
| joint:lookup@0.1 | 1140840 | 0.638 | 0.0230 | 0.2309 | 0.0009 |
| joint:lookup@0.2 | 1140840 | 0.638 | 0.0230 | 0.2309 | 0.0009 |
| joint:lookup@0.3 | 1140840 | 0.638 | 0.0230 | 0.2309 | 0.0009 |
| joint:lookup@0.5 | 1140840 | 0.638 | 0.0230 | 0.2309 | 0.0009 |
| joint:lookup@0.75 | 1140840 | 0.638 | 0.0229 | 0.2308 | 0.0009 |
| joint:lookup@1 | 1140840 | 0.638 | 0.0229 | 0.2308 | 0.0009 |
| joint:lookup@1.5 | 1140840 | 0.639 | 0.0229 | 0.2308 | 0.0009 |
| joint:lookup@2 | 1140840 | 0.639 | 0.0229 | 0.2308 | 0.0009 |
| joint:lookup@3 | 1140840 | 0.639 | 0.0229 | 0.2308 | 0.0009 |
| joint:lookup@-2 | 1140840 | 0.602 | 0.0605 | 0.2397 | 0.0020 |
| joint:lookup@-1 | 1140840 | 0.624 | 0.0254 | 0.2345 | 0.0009 |
| joint:lookup@-0.5 | 1140840 | 0.632 | 0.0236 | 0.2325 | 0.0009 |
| joint:lookup@-0.25 | 1140840 | 0.638 | 0.0230 | 0.2309 | 0.0010 |
| joint:predicted@0.1 | 1140840 | 0.633 | 0.0226 | 0.2323 | 0.0008 |
| joint:predicted@0.2 | 1140840 | 0.633 | 0.0226 | 0.2324 | 0.0008 |
| joint:predicted@0.3 | 1140840 | 0.633 | 0.0226 | 0.2324 | 0.0008 |
| joint:predicted@0.5 | 1140840 | 0.633 | 0.0226 | 0.2324 | 0.0008 |
| joint:predicted@0.75 | 1140840 | 0.633 | 0.0226 | 0.2323 | 0.0008 |
| joint:predicted@1 | 1140840 | 0.633 | 0.0226 | 0.2323 | 0.0008 |
| joint:predicted@1.5 | 1140840 | 0.633 | 0.0226 | 0.2323 | 0.0008 |
| joint:predicted@2 | 1140840 | 0.633 | 0.0226 | 0.2324 | 0.0008 |
| joint:predicted@3 | 1140840 | 0.633 | 0.0226 | 0.2324 | 0.0008 |
| joint:predicted@-2 | 1140840 | 0.596 | 0.0610 | 0.2408 | 0.0014 |
| joint:predicted@-1 | 1140840 | 0.623 | 0.0264 | 0.2349 | 0.0007 |
| joint:predicted@-0.5 | 1140840 | 0.630 | 0.0232 | 0.2331 | 0.0008 |
| joint:predicted@-0.25 | 1140840 | 0.632 | 0.0227 | 0.2325 | 0.0009 |
| joint:predicted_sum+low | 1140840 | 0.634 | 0.0212 | 0.2322 | 0.0003 |
| joint:predicted_sum@0.1+low | 1140840 | 0.634 | 0.0212 | 0.2321 | 0.0003 |
| joint:predicted_sum@0.2+low | 1140840 | 0.634 | 0.0212 | 0.2322 | 0.0003 |
| joint:predicted_sum@0.3+low | 1140840 | 0.633 | 0.0212 | 0.2322 | 0.0003 |
| joint:predicted_sum@0.5+low | 1140840 | 0.633 | 0.0212 | 0.2322 | 0.0003 |
| joint:predicted_sum@0.75+low | 1140840 | 0.633 | 0.0212 | 0.2322 | 0.0003 |
| joint:predicted_sum@1+low | 1140840 | 0.633 | 0.0212 | 0.2322 | 0.0003 |
| joint:predicted_sum@1.5+low | 1140840 | 0.633 | 0.0212 | 0.2322 | 0.0003 |
| joint:predicted_sum@2+low | 1140840 | 0.633 | 0.0212 | 0.2323 | 0.0003 |
| joint:predicted_sum@3+low | 1140840 | 0.633 | 0.0212 | 0.2323 | 0.0003 |
| joint:predicted_sum@-2+low | 1140840 | 0.608 | 0.0492 | 0.2383 | 0.0006 |
| joint:predicted_sum@-1+low | 1140840 | 0.628 | 0.0238 | 0.2336 | 0.0004 |
| joint:predicted_sum@-0.5+low | 1140840 | 0.633 | 0.0214 | 0.2324 | 0.0002 |
| joint:predicted_sum@-0.25+low | 1140840 | 0.633 | 0.0212 | 0.2324 | 0.0003 |
| independent:allowed_burn | 1140840 | 0.742 | 0.0401 | 0.1915 | 0.0013 |
| independent:allowed_burn_own | 1140840 | 0.748 | 0.0300 | 0.1883 | 0.0007 |
| independent:lookup_burn | 1140840 | 0.687 | 0.0409 | 0.2152 | 0.0013 |
| independent:lookup_burn_own | 1140840 | 0.692 | 0.0316 | 0.2131 | 0.0010 |
| independent:predicted_burn | 1140840 | 0.672 | 0.0405 | 0.2204 | 0.0011 |
| independent:predicted_burn_own | 1140840 | 0.679 | 0.0313 | 0.2181 | 0.0007 |
| independent:lookup_burn+low | 1140840 | 0.705 | 0.0194 | 0.2079 | 0.0004 |
| independent:lookup_burn_own+low | 1140840 | 0.707 | 0.0192 | 0.2072 | 0.0004 |
| independent:predicted_burn+low | 1140840 | 0.692 | 0.0195 | 0.2133 | 0.0003 |
| independent:predicted_burn_own+low | 1140840 | 0.693 | 0.0193 | 0.2127 | 0.0002 |
| joint:allowed_burn | 1140840 | 0.639 | 0.0417 | 0.2306 | 0.0040 |
| joint:allowed_burn_own | 1140840 | 0.643 | 0.0327 | 0.2297 | 0.0039 |
| joint:lookup_burn | 1140840 | 0.626 | 0.0409 | 0.2342 | 0.0025 |
| joint:lookup_burn_own | 1140840 | 0.629 | 0.0322 | 0.2335 | 0.0019 |
| joint:predicted_burn | 1140840 | 0.620 | 0.0404 | 0.2356 | 0.0022 |
| joint:predicted_burn_own | 1140840 | 0.622 | 0.0320 | 0.2350 | 0.0015 |
| joint:lookup_burn+low | 1140840 | 0.646 | 0.0216 | 0.2285 | 0.0009 |
| joint:lookup_burn_own+low | 1140840 | 0.647 | 0.0216 | 0.2284 | 0.0009 |
| joint:predicted_burn+low | 1140840 | 0.641 | 0.0214 | 0.2301 | 0.0007 |
| joint:predicted_burn_own+low | 1140840 | 0.642 | 0.0214 | 0.2299 | 0.0007 |

Encoder v3 weights used (sha256 of the arrays): CL1 `a8af1e3711b3`, CL4 `238a2952bd35`

## Run

- code identity: `ee4c6644bfd59424`
- jobs: 20, seconds per job (median): 580
- written 2026-12-26T21:15:56
