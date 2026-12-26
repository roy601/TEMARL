# EEMARL v3 audit rules (coordination factorial, spending curves, own vs shared burn log): camlds (goal: camlds)

**Development data only.** The select runs of folds MF1, MF4 on the exact bundles the frozen learner cells were scored on (seeds 10-19, 240 bundles each, uniform seed = seed + 5000). No evaluation run was read. Every run was already analysed in earlier studies.

Privileged rules see the simulator's present (the command about to execute, its zone, exposure, goal flags). They are references for what a better-informed team could reach; they are not policies and not proven upper bounds.

best_fixed on these data: **fixed high_environment** (highest E1 of the five fixed responses). Best deployable rule: **joint:predicted_sum@-0.25+low** (highest E1 of every deployable rule; ties: P1, then cost).

## Levels (mean of the development-fold levels)

| Rule | Deployable | E1 | P1 | depth | cost_per_engaged | exposed | cost_per_bundle | useful_high_share | lure_engagements_per_bundle | dead_end_exposures_per_bundle |
|---|---|---|---|---|---|---|---|---|---|---|
| null | yes | 0.781 | 0.000 | 1.025 | 0.000 | 0.146 | 0.000 | - | 0.000 | 0.000 |
| fixed low_network | yes | 3.553 | 0.000 | 5.947 | 1.066 | 0.313 | 11.387 | - | 0.000 | 0.000 |
| fixed high_environment | yes | 4.635 | 0.004 | 3.346 | 2.054 | 0.222 | 28.610 | 0.408 | 0.000 | 0.000 |
| fixed lure_credential | yes | 1.816 | 0.001 | 2.898 | 2.083 | 0.826 | 11.366 | - | 5.449 | 2.172 |
| fixed lure_file | yes | 1.890 | 0.005 | 3.104 | 2.016 | 0.867 | 11.452 | - | 5.669 | 2.239 |
| fixed high_persona | yes | 3.989 | 0.015 | 3.539 | 2.466 | 0.287 | 29.007 | 0.408 | 0.000 | 0.000 |
| independent:allowed | yes | 6.928 | 0.024 | 3.875 | 0.801 | 0.376 | 16.507 | 0.987 | 1.627 | 0.420 |
| rotating.ordinary.provide:allowed | yes | 7.493 | 0.025 | 4.168 | 0.814 | 0.275 | 18.175 | 0.895 | 1.803 | 0.018 |
| rotating.cheap.none:allowed | yes | 6.990 | 0.024 | 4.299 | 0.806 | 0.380 | 16.748 | 0.987 | 1.650 | 0.420 |
| rotating.cheap.provide:allowed | yes | 7.563 | 0.025 | 4.606 | 0.817 | 0.281 | 18.419 | 0.895 | 1.835 | 0.018 |
| priority.ordinary.none:allowed | yes | 6.913 | 0.022 | 3.862 | 0.802 | 0.375 | 16.484 | 0.987 | 1.625 | 0.420 |
| priority.ordinary.provide:allowed | yes | 7.480 | 0.024 | 4.154 | 0.814 | 0.274 | 18.154 | 0.895 | 1.803 | 0.018 |
| priority.cheap.none:allowed | yes | 6.988 | 0.023 | 4.290 | 0.805 | 0.381 | 16.731 | 0.987 | 1.668 | 0.420 |
| joint:allowed | yes | 7.560 | 0.025 | 4.595 | 0.817 | 0.281 | 18.401 | 0.895 | 1.858 | 0.018 |
| independent:lookup | yes | 8.294 | 0.188 | 4.681 | 0.802 | 0.345 | 19.977 | 0.988 | 1.236 | 0.258 |
| rotating.ordinary.provide:lookup | yes | 8.666 | 0.191 | 4.890 | 0.789 | 0.281 | 20.564 | 0.966 | 1.426 | 0.011 |
| rotating.cheap.none:lookup | yes | 8.468 | 0.196 | 5.204 | 0.806 | 0.360 | 20.501 | 0.988 | 1.484 | 0.259 |
| rotating.cheap.provide:lookup | yes | 8.858 | 0.198 | 5.430 | 0.793 | 0.297 | 21.096 | 0.965 | 1.690 | 0.011 |
| priority.ordinary.none:lookup | yes | 8.318 | 0.167 | 4.481 | 0.790 | 0.335 | 19.732 | 0.988 | 1.221 | 0.258 |
| priority.ordinary.provide:lookup | yes | 8.687 | 0.168 | 4.682 | 0.778 | 0.268 | 20.313 | 0.966 | 1.416 | 0.011 |
| priority.cheap.none:lookup | yes | 8.632 | 0.183 | 5.119 | 0.783 | 0.351 | 20.293 | 0.988 | 1.578 | 0.259 |
| joint:lookup | yes | 9.019 | 0.185 | 5.343 | 0.770 | 0.285 | 20.879 | 0.965 | 1.803 | 0.011 |
| independent:predicted | yes | 9.763 | 0.209 | 7.690 | 0.631 | 0.474 | 18.475 | 0.984 | 2.882 | 0.623 |
| rotating.ordinary.provide:predicted | yes | 10.366 | 0.240 | 8.150 | 0.642 | 0.320 | 19.955 | 0.915 | 2.907 | 0.039 |
| rotating.cheap.none:predicted | yes | 9.922 | 0.221 | 7.741 | 0.633 | 0.485 | 18.833 | 0.984 | 3.150 | 0.626 |
| rotating.cheap.provide:predicted | yes | 10.555 | 0.253 | 8.241 | 0.642 | 0.332 | 20.320 | 0.915 | 3.289 | 0.044 |
| priority.ordinary.none:predicted | yes | 9.979 | 0.219 | 7.671 | 0.620 | 0.475 | 18.592 | 0.984 | 2.874 | 0.619 |
| priority.ordinary.provide:predicted | yes | 10.494 | 0.246 | 8.112 | 0.636 | 0.316 | 20.036 | 0.916 | 2.870 | 0.038 |
| priority.cheap.none:predicted | yes | 10.104 | 0.225 | 7.750 | 0.623 | 0.491 | 18.887 | 0.984 | 3.173 | 0.635 |
| joint:predicted | yes | 10.666 | 0.257 | 8.205 | 0.636 | 0.329 | 20.352 | 0.915 | 3.307 | 0.044 |
| independent:predicted_sum | yes | 9.438 | 0.189 | 7.777 | 0.631 | 0.485 | 17.852 | 0.983 | 3.161 | 0.676 |
| rotating.ordinary.provide:predicted_sum | yes | 10.217 | 0.226 | 8.411 | 0.639 | 0.324 | 19.584 | 0.905 | 3.380 | 0.058 |
| rotating.cheap.none:predicted_sum | yes | 9.579 | 0.198 | 7.842 | 0.633 | 0.497 | 18.171 | 0.983 | 3.429 | 0.686 |
| rotating.cheap.provide:predicted_sum | yes | 10.391 | 0.236 | 8.524 | 0.639 | 0.337 | 19.904 | 0.903 | 3.783 | 0.064 |
| priority.ordinary.none:predicted_sum | yes | 9.658 | 0.200 | 7.763 | 0.620 | 0.486 | 17.976 | 0.984 | 3.154 | 0.675 |
| priority.ordinary.provide:predicted_sum | yes | 10.340 | 0.232 | 8.374 | 0.634 | 0.322 | 19.678 | 0.906 | 3.344 | 0.057 |
| priority.cheap.none:predicted_sum | yes | 9.760 | 0.204 | 7.849 | 0.623 | 0.502 | 18.236 | 0.984 | 3.446 | 0.695 |
| joint:predicted_sum | yes | 10.491 | 0.240 | 8.504 | 0.634 | 0.335 | 19.941 | 0.904 | 3.794 | 0.063 |
| independent:tech | no | 10.726 | 0.230 | 8.273 | 0.575 | 0.567 | 18.516 | 0.987 | 4.077 | 0.964 |
| rotating.ordinary.provide:tech | no | 12.842 | 0.324 | 9.988 | 0.544 | 0.343 | 20.996 | 0.868 | 6.420 | 0.112 |
| rotating.cheap.none:tech | no | 10.818 | 0.239 | 8.290 | 0.581 | 0.574 | 18.876 | 0.987 | 4.166 | 0.962 |
| rotating.cheap.provide:tech | no | 12.930 | 0.332 | 9.995 | 0.550 | 0.351 | 21.344 | 0.869 | 6.490 | 0.110 |
| priority.ordinary.none:tech | no | 10.454 | 0.200 | 8.066 | 0.582 | 0.557 | 18.276 | 0.987 | 3.946 | 0.954 |
| priority.ordinary.provide:tech | no | 12.572 | 0.299 | 9.770 | 0.550 | 0.334 | 20.757 | 0.867 | 6.292 | 0.106 |
| priority.cheap.none:tech | no | 10.662 | 0.221 | 8.161 | 0.584 | 0.571 | 18.699 | 0.987 | 4.144 | 0.952 |
| joint:tech | no | 12.764 | 0.316 | 9.852 | 0.552 | 0.349 | 21.155 | 0.868 | 6.474 | 0.106 |
| independent:lookup@0.1 | yes | 8.163 | 0.178 | 4.641 | 0.783 | 0.344 | 19.202 | 0.988 | 1.360 | 0.279 |
| independent:lookup@0.2 | yes | 8.163 | 0.178 | 4.641 | 0.783 | 0.344 | 19.202 | 0.988 | 1.360 | 0.279 |
| independent:lookup@0.3 | yes | 6.510 | 0.085 | 4.013 | 0.769 | 0.467 | 14.956 | 0.998 | 2.109 | 0.714 |
| independent:lookup@0.5 | yes | 6.453 | 0.037 | 4.073 | 0.751 | 0.470 | 14.468 | 0.998 | 2.115 | 0.723 |
| independent:lookup@0.75 | yes | 6.127 | 0.033 | 3.757 | 0.724 | 0.490 | 13.266 | 0.997 | 2.171 | 0.766 |
| independent:lookup@1 | yes | 5.686 | 0.022 | 3.565 | 0.725 | 0.531 | 12.332 | 0.997 | 2.469 | 0.909 |
| independent:lookup@1.5 | yes | 2.845 | 0.002 | 4.939 | 0.521 | 0.688 | 4.449 | - | 3.693 | 1.508 |
| independent:lookup@2 | yes | 2.845 | 0.002 | 4.938 | 0.521 | 0.688 | 4.447 | - | 3.693 | 1.508 |
| independent:lookup@3 | yes | 2.845 | 0.002 | 4.938 | 0.521 | 0.688 | 4.447 | - | 3.693 | 1.508 |
| independent:lookup@-2 | yes | 8.142 | 0.227 | 4.569 | 0.898 | 0.280 | 21.980 | 0.984 | 0.000 | 0.000 |
| independent:lookup@-1 | yes | 8.539 | 0.226 | 4.842 | 0.824 | 0.318 | 21.151 | 0.983 | 0.444 | 0.138 |
| independent:lookup@-0.5 | yes | 8.438 | 0.207 | 4.765 | 0.825 | 0.317 | 20.925 | 0.984 | 0.544 | 0.142 |
| independent:lookup@-0.25 | yes | 8.241 | 0.189 | 4.674 | 0.832 | 0.331 | 20.617 | 0.984 | 0.703 | 0.203 |
| independent:predicted@0.1 | yes | 9.512 | 0.209 | 7.566 | 0.640 | 0.486 | 18.250 | 0.984 | 2.961 | 0.676 |
| independent:predicted@0.2 | yes | 9.639 | 0.216 | 7.647 | 0.631 | 0.499 | 18.206 | 0.984 | 3.195 | 0.701 |
| independent:predicted@0.3 | yes | 9.636 | 0.215 | 7.645 | 0.629 | 0.507 | 18.132 | 0.984 | 3.286 | 0.724 |
| independent:predicted@0.5 | yes | 9.428 | 0.189 | 7.486 | 0.617 | 0.542 | 17.419 | 0.986 | 3.573 | 0.840 |
| independent:predicted@0.75 | yes | 8.831 | 0.165 | 7.244 | 0.604 | 0.583 | 16.026 | 0.987 | 3.821 | 1.002 |
| independent:predicted@1 | yes | 8.131 | 0.105 | 6.872 | 0.599 | 0.608 | 14.701 | 0.988 | 4.031 | 1.124 |
| independent:predicted@1.5 | yes | 6.346 | 0.017 | 6.192 | 0.585 | 0.679 | 11.167 | 0.983 | 4.293 | 1.369 |
| independent:predicted@2 | yes | 2.941 | 0.007 | 4.825 | 0.530 | 0.755 | 4.683 | - | 4.295 | 1.737 |
| independent:predicted@3 | yes | 2.819 | 0.007 | 4.728 | 0.530 | 0.756 | 4.482 | - | 4.326 | 1.749 |
| independent:predicted@-2 | yes | 9.284 | 0.227 | 5.873 | 0.790 | 0.301 | 22.011 | 0.985 | 0.174 | 0.022 |
| independent:predicted@-1 | yes | 9.894 | 0.227 | 7.522 | 0.681 | 0.370 | 20.162 | 0.985 | 1.247 | 0.260 |
| independent:predicted@-0.5 | yes | 10.052 | 0.227 | 7.669 | 0.651 | 0.377 | 19.614 | 0.987 | 1.590 | 0.288 |
| independent:predicted@-0.25 | yes | 10.098 | 0.227 | 7.742 | 0.644 | 0.389 | 19.530 | 0.987 | 1.860 | 0.323 |
| independent:predicted_sum+low | yes | 9.750 | 0.190 | 8.003 | 0.877 | 0.497 | 25.621 | 0.983 | 3.052 | 0.654 |
| independent:predicted_sum@0.1+low | yes | 9.477 | 0.189 | 7.864 | 0.893 | 0.508 | 25.276 | 0.988 | 3.124 | 0.708 |
| independent:predicted_sum@0.2+low | yes | 9.454 | 0.192 | 7.855 | 0.886 | 0.537 | 24.981 | 0.989 | 3.530 | 0.800 |
| independent:predicted_sum@0.3+low | yes | 9.370 | 0.191 | 7.832 | 0.890 | 0.544 | 24.872 | 0.989 | 3.579 | 0.828 |
| independent:predicted_sum@0.5+low | yes | 9.059 | 0.168 | 7.618 | 0.890 | 0.579 | 24.069 | 0.991 | 3.845 | 0.957 |
| independent:predicted_sum@0.75+low | yes | 8.318 | 0.145 | 7.210 | 0.897 | 0.631 | 22.333 | 0.991 | 4.335 | 1.167 |
| independent:predicted_sum@1+low | yes | 7.534 | 0.094 | 6.770 | 0.925 | 0.645 | 20.797 | 0.992 | 4.459 | 1.257 |
| independent:predicted_sum@1.5+low | yes | 5.803 | 0.016 | 6.025 | 0.976 | 0.699 | 16.996 | 0.990 | 4.648 | 1.433 |
| independent:predicted_sum@2+low | yes | 3.139 | 0.007 | 5.037 | 1.230 | 0.749 | 11.591 | - | 4.110 | 1.679 |
| independent:predicted_sum@3+low | yes | 3.082 | 0.007 | 5.000 | 1.241 | 0.749 | 11.489 | - | 4.121 | 1.681 |
| independent:predicted_sum@-2+low | yes | 9.612 | 0.224 | 6.151 | 1.029 | 0.315 | 29.674 | 0.985 | 0.155 | 0.021 |
| independent:predicted_sum@-1+low | yes | 10.189 | 0.223 | 7.766 | 0.914 | 0.382 | 27.884 | 0.985 | 1.190 | 0.246 |
| independent:predicted_sum@-0.5+low | yes | 10.412 | 0.224 | 8.134 | 0.874 | 0.393 | 27.304 | 0.987 | 1.545 | 0.280 |
| independent:predicted_sum@-0.25+low | yes | 10.382 | 0.220 | 8.217 | 0.865 | 0.419 | 26.962 | 0.986 | 1.948 | 0.367 |
| joint:lookup@0.1 | yes | 8.832 | 0.177 | 5.310 | 0.759 | 0.279 | 20.149 | 0.960 | 1.874 | 0.014 |
| joint:lookup@0.2 | yes | 8.832 | 0.177 | 5.310 | 0.759 | 0.279 | 20.149 | 0.960 | 1.874 | 0.014 |
| joint:lookup@0.3 | yes | 8.050 | 0.092 | 5.295 | 0.716 | 0.298 | 17.188 | 0.889 | 3.059 | 0.025 |
| joint:lookup@0.5 | yes | 8.007 | 0.048 | 5.367 | 0.702 | 0.299 | 16.763 | 0.881 | 3.098 | 0.025 |
| joint:lookup@0.75 | yes | 7.755 | 0.048 | 5.220 | 0.692 | 0.306 | 16.055 | 0.835 | 3.185 | 0.027 |
| joint:lookup@1 | yes | 7.292 | 0.035 | 5.011 | 0.719 | 0.305 | 15.687 | 0.778 | 3.511 | 0.028 |
| joint:lookup@1.5 | yes | 4.587 | 0.040 | 6.938 | 0.869 | 0.326 | 11.960 | 0.102 | 5.641 | 0.057 |
| joint:lookup@2 | yes | 4.573 | 0.040 | 6.924 | 0.870 | 0.326 | 11.937 | 0.098 | 5.641 | 0.057 |
| joint:lookup@3 | yes | 4.573 | 0.040 | 6.924 | 0.870 | 0.326 | 11.937 | 0.098 | 5.641 | 0.057 |
| joint:lookup@-2 | yes | 8.776 | 0.217 | 5.181 | 0.846 | 0.286 | 22.325 | 0.984 | 0.396 | 0.000 |
| joint:lookup@-1 | yes | 9.044 | 0.216 | 5.402 | 0.800 | 0.287 | 21.746 | 0.967 | 0.845 | 0.004 |
| joint:lookup@-0.5 | yes | 8.951 | 0.200 | 5.337 | 0.801 | 0.285 | 21.535 | 0.966 | 0.953 | 0.004 |
| joint:lookup@-0.25 | yes | 8.855 | 0.186 | 5.276 | 0.802 | 0.285 | 21.357 | 0.965 | 1.200 | 0.008 |
| joint:predicted@0.1 | yes | 10.598 | 0.259 | 8.216 | 0.641 | 0.332 | 20.352 | 0.899 | 3.473 | 0.043 |
| joint:predicted@0.2 | yes | 10.605 | 0.265 | 8.244 | 0.638 | 0.334 | 20.276 | 0.897 | 3.602 | 0.047 |
| joint:predicted@0.3 | yes | 10.611 | 0.269 | 8.259 | 0.636 | 0.334 | 20.236 | 0.895 | 3.697 | 0.048 |
| joint:predicted@0.5 | yes | 10.292 | 0.236 | 8.161 | 0.645 | 0.336 | 19.838 | 0.859 | 4.187 | 0.057 |
| joint:predicted@0.75 | yes | 9.879 | 0.203 | 8.182 | 0.667 | 0.330 | 19.594 | 0.786 | 4.922 | 0.047 |
| joint:predicted@1 | yes | 9.496 | 0.194 | 8.130 | 0.689 | 0.338 | 19.383 | 0.706 | 5.921 | 0.075 |
| joint:predicted@1.5 | yes | 7.960 | 0.122 | 7.711 | 0.744 | 0.358 | 17.717 | 0.565 | 7.067 | 0.092 |
| joint:predicted@2 | yes | 5.493 | 0.127 | 7.622 | 0.993 | 0.382 | 16.305 | 0.095 | 8.743 | 0.134 |
| joint:predicted@3 | yes | 5.405 | 0.127 | 7.558 | 1.008 | 0.382 | 16.312 | 0.076 | 8.826 | 0.134 |
| joint:predicted@-2 | yes | 10.184 | 0.249 | 7.402 | 0.749 | 0.326 | 22.914 | 0.983 | 0.837 | 0.002 |
| joint:predicted@-1 | yes | 10.629 | 0.251 | 7.937 | 0.670 | 0.325 | 21.317 | 0.954 | 1.923 | 0.017 |
| joint:predicted@-0.5 | yes | 10.750 | 0.261 | 8.076 | 0.646 | 0.326 | 20.837 | 0.948 | 2.356 | 0.020 |
| joint:predicted@-0.25 | yes | 10.786 | 0.265 | 8.139 | 0.643 | 0.325 | 20.832 | 0.944 | 2.570 | 0.020 |
| joint:predicted_sum+low | yes | 10.876 | 0.240 | 8.748 | 0.842 | 0.358 | 27.440 | 0.904 | 3.674 | 0.059 |
| joint:predicted_sum@0.1+low | yes | 10.746 | 0.238 | 8.734 | 0.848 | 0.362 | 27.288 | 0.888 | 3.839 | 0.060 |
| joint:predicted_sum@0.2+low | yes | 10.657 | 0.237 | 8.687 | 0.850 | 0.363 | 27.129 | 0.880 | 4.136 | 0.069 |
| joint:predicted_sum@0.3+low | yes | 10.573 | 0.236 | 8.702 | 0.854 | 0.360 | 27.032 | 0.872 | 4.233 | 0.070 |
| joint:predicted_sum@0.5+low | yes | 10.181 | 0.205 | 8.590 | 0.870 | 0.360 | 26.465 | 0.832 | 4.719 | 0.077 |
| joint:predicted_sum@0.75+low | yes | 9.966 | 0.199 | 8.683 | 0.871 | 0.362 | 25.867 | 0.724 | 6.662 | 0.082 |
| joint:predicted_sum@1+low | yes | 9.437 | 0.182 | 8.524 | 0.902 | 0.363 | 25.256 | 0.640 | 7.348 | 0.095 |
| joint:predicted_sum@1.5+low | yes | 7.882 | 0.114 | 8.030 | 0.976 | 0.385 | 23.017 | 0.492 | 8.096 | 0.109 |
| joint:predicted_sum@2+low | yes | 5.673 | 0.122 | 7.706 | 1.229 | 0.395 | 20.897 | 0.087 | 8.486 | 0.126 |
| joint:predicted_sum@3+low | yes | 5.602 | 0.123 | 7.671 | 1.242 | 0.395 | 20.857 | 0.072 | 8.495 | 0.124 |
| joint:predicted_sum@-2+low | yes | 10.550 | 0.247 | 7.717 | 0.965 | 0.341 | 30.594 | 0.983 | 0.794 | 0.001 |
| joint:predicted_sum@-1+low | yes | 11.076 | 0.249 | 8.279 | 0.871 | 0.344 | 28.921 | 0.954 | 1.838 | 0.015 |
| joint:predicted_sum@-0.5+low | yes | 11.253 | 0.260 | 8.630 | 0.840 | 0.347 | 28.382 | 0.948 | 2.296 | 0.022 |
| joint:predicted_sum@-0.25+low | yes | 11.265 | 0.260 | 8.760 | 0.834 | 0.352 | 28.209 | 0.940 | 2.618 | 0.036 |
| independent:allowed_burn | yes | 6.757 | 0.023 | 3.725 | 0.667 | 0.377 | 13.386 | 0.987 | 1.608 | 0.444 |
| independent:allowed_burn_own | yes | 6.746 | 0.023 | 3.770 | 0.731 | 0.377 | 14.625 | 0.988 | 1.619 | 0.443 |
| independent:lookup_burn | yes | 8.348 | 0.187 | 4.583 | 0.693 | 0.356 | 17.374 | 0.988 | 1.283 | 0.299 |
| independent:lookup_burn_own | yes | 8.140 | 0.181 | 4.560 | 0.743 | 0.356 | 18.160 | 0.989 | 1.282 | 0.300 |
| independent:predicted_burn | yes | 9.533 | 0.195 | 7.306 | 0.532 | 0.491 | 15.198 | 0.987 | 2.722 | 0.693 |
| independent:predicted_burn_own | yes | 9.483 | 0.195 | 7.431 | 0.579 | 0.485 | 16.453 | 0.986 | 2.783 | 0.676 |
| independent:lookup_burn+low | yes | 8.966 | 0.199 | 5.071 | 0.965 | 0.379 | 25.987 | 0.988 | 1.232 | 0.286 |
| independent:lookup_burn_own+low | yes | 8.635 | 0.192 | 4.992 | 1.018 | 0.375 | 26.403 | 0.989 | 1.227 | 0.286 |
| independent:predicted_burn+low | yes | 10.290 | 0.217 | 7.913 | 0.784 | 0.518 | 24.175 | 0.987 | 2.742 | 0.685 |
| independent:predicted_burn_own+low | yes | 10.034 | 0.213 | 7.903 | 0.827 | 0.504 | 24.871 | 0.986 | 2.729 | 0.654 |
| joint:allowed_burn | yes | 7.434 | 0.025 | 4.360 | 0.728 | 0.276 | 16.094 | 0.885 | 1.970 | 0.019 |
| joint:allowed_burn_own | yes | 7.477 | 0.024 | 4.445 | 0.747 | 0.280 | 16.598 | 0.887 | 1.991 | 0.019 |
| joint:lookup_burn | yes | 8.952 | 0.185 | 5.144 | 0.699 | 0.286 | 18.798 | 0.959 | 1.780 | 0.013 |
| joint:lookup_burn_own | yes | 8.902 | 0.181 | 5.168 | 0.714 | 0.286 | 19.094 | 0.959 | 1.815 | 0.013 |
| joint:predicted_burn | yes | 10.383 | 0.239 | 7.956 | 0.582 | 0.321 | 18.097 | 0.909 | 3.058 | 0.042 |
| joint:predicted_burn_own | yes | 10.415 | 0.238 | 7.985 | 0.594 | 0.323 | 18.529 | 0.912 | 3.110 | 0.043 |
| joint:lookup_burn+low | yes | 9.507 | 0.197 | 5.608 | 0.945 | 0.308 | 26.994 | 0.959 | 1.710 | 0.012 |
| joint:lookup_burn_own+low | yes | 9.397 | 0.190 | 5.619 | 0.963 | 0.307 | 27.183 | 0.960 | 1.746 | 0.012 |
| joint:predicted_burn+low | yes | 11.105 | 0.255 | 8.511 | 0.790 | 0.353 | 26.280 | 0.911 | 3.029 | 0.039 |
| joint:predicted_burn_own+low | yes | 11.060 | 0.253 | 8.498 | 0.802 | 0.353 | 26.579 | 0.914 | 3.047 | 0.039 |
| learner IPPO_CF_strict C10 | yes | 10.715 | 0.345 | 8.076 | 0.810 | 0.421 | 26.085 | 0.826 | 4.411 | 0.263 |
| learner MAPPO_CF_silent C10 | yes | 11.051 | 0.376 | 8.840 | 0.714 | 0.364 | 23.695 | 0.854 | 3.848 | 0.074 |
| learner strict_IPPO C00 | yes | 10.541 | 0.313 | 6.949 | 0.713 | 0.359 | 22.660 | 0.963 | 1.917 | 0.084 |

## Headroom against each comparator (paired by seed on identical bundles)

Gate (provisional, PLAN.md Stage 1): GO if the best rule's gain, with the frozen guard holding, is at least 2 x the frozen minimum (E1 0.5, depth 0.5, P1 0.03, cost per engaged 5% of the comparator).

### against best_fixed (fixed high_environment)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 4.635 | 0.500 | rotating.cheap.provide:tech | +8.295 [8.145, 8.445] | joint:predicted_sum@-0.25+low | +6.630 [6.493, 6.767] | **GO** |
| P1 | 0.004 | 0.030 | rotating.cheap.provide:tech | +0.329 [0.318, 0.339] | joint:predicted@0.3 | +0.266 [0.255, 0.276] | **GO** |
| depth | 3.346 | 0.500 | rotating.cheap.provide:tech | +6.650 [6.548, 6.751] | joint:predicted_sum@-0.25+low | +5.415 [5.337, 5.492] | **GO** |
| cost_per_engaged | 2.054 | 0.103 | independent:predicted_burn | -1.522 [-1.543, -1.500] | independent:predicted_burn | -1.522 [-1.543, -1.500] | **GO** |

Rules better than best_fixed on every metric by at least its minimum: rotating.cheap.provide:tech, rotating.ordinary.provide:tech, joint:tech, priority.ordinary.provide:tech, joint:predicted_sum@-0.25+low (deployable), joint:predicted_sum@-0.5+low (deployable), joint:predicted_burn+low (deployable), joint:predicted_sum@-1+low (deployable)

### against best_deployable (joint:predicted_sum@-0.25+low)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 11.265 | 0.500 | rotating.cheap.provide:tech | +1.665 [1.543, 1.787] | joint:predicted_sum@-0.5+low | -0.012 [-0.037, 0.014] | **GO** |
| P1 | 0.260 | 0.030 | rotating.cheap.provide:tech | +0.072 [0.065, 0.080] | joint:predicted@-0.25 | +0.005 [0.001, 0.010] | **GO** |
| depth | 8.760 | 0.500 | rotating.cheap.provide:tech | +1.235 [1.144, 1.326] | joint:predicted_sum+low | -0.013 [-0.060, 0.034] | **GO** |
| cost_per_engaged | 0.834 | 0.042 | rotating.ordinary.provide:tech | -0.290 [-0.296, -0.284] | joint:predicted@-0.25 | -0.191 [-0.195, -0.186] | **GO** |

Rules better than best_deployable on every metric by at least its minimum: rotating.cheap.provide:tech, rotating.ordinary.provide:tech, joint:tech, priority.ordinary.provide:tech

### against IPPO_CF_strict C10

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 10.715 | 0.500 | rotating.cheap.provide:tech | +2.216 [2.011, 2.420] | - | - | **GO** |
| P1 | 0.345 | 0.030 | rotating.cheap.provide:tech | -0.013 [-0.030, 0.004] | joint:predicted@0.3 | -0.076 [-0.093, -0.059] | **NO-GO** |
| depth | 8.076 | 0.500 | rotating.cheap.provide:tech | +1.920 [1.478, 2.361] | - | - | **GO** |
| cost_per_engaged | 0.810 | 0.040 | rotating.ordinary.provide:tech | -0.265 [-0.306, -0.225] | joint:predicted_burn | -0.228 [-0.267, -0.188] | **GO** |

Rules better than IPPO_CF_strict C10 on every metric by at least its minimum: **none**

### against MAPPO_CF_silent C10

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 11.051 | 0.500 | - | - | - | - | **NO-GO** |
| P1 | 0.376 | 0.030 | rotating.cheap.provide:tech | -0.043 [-0.056, -0.031] | joint:predicted@0.3 | -0.106 [-0.120, -0.093] | **NO-GO** |
| depth | 8.840 | 0.500 | - | - | - | - | **NO-GO** |
| cost_per_engaged | 0.714 | 0.036 | rotating.ordinary.provide:tech | -0.170 [-0.209, -0.131] | joint:predicted | -0.078 [-0.116, -0.040] | **GO** |

Rules better than MAPPO_CF_silent C10 on every metric by at least its minimum: **none**

### against strict_IPPO C00

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 10.541 | 0.500 | rotating.cheap.provide:tech | +2.390 [2.203, 2.576] | - | - | **GO** |
| P1 | 0.313 | 0.030 | rotating.cheap.provide:tech | +0.019 [-0.002, 0.040] | joint:predicted@0.3 | -0.044 [-0.066, -0.022] | **NO-GO** |
| depth | 6.949 | 0.500 | rotating.cheap.provide:tech | +3.046 [2.567, 3.526] | - | - | **GO** |
| cost_per_engaged | 0.713 | 0.036 | rotating.ordinary.provide:tech | -0.168 [-0.224, -0.113] | joint:predicted_burn | -0.131 [-0.188, -0.073] | **GO** |

Rules better than strict_IPPO C00 on every metric by at least its minimum: **none**

## Value of information and of coordination (paired contrasts, mean of fold means)

| Contrast | E1 | P1 | depth | cost_per_engaged |
|---|---|---|---|---|
| independent:lookup - independent:allowed | +1.366 [1.319, 1.414] | +0.165 [0.155, 0.174] | +0.807 [0.778, 0.835] | +0.000 [-0.004, 0.005] |
| independent:tech - independent:lookup | +2.432 [2.283, 2.580] | +0.041 [0.033, 0.050] | +3.591 [3.490, 3.692] | -0.227 [-0.235, -0.219] |
| independent:lookup_burn - independent:lookup | +0.053 [-0.005, 0.112] | -0.002 [-0.007, 0.004] | -0.098 [-0.127, -0.069] | -0.108 [-0.117, -0.100] |
| independent:predicted - independent:lookup | +1.469 [1.338, 1.601] | +0.020 [0.012, 0.028] | +3.008 [2.926, 3.091] | -0.171 [-0.180, -0.162] |
| independent:tech - independent:predicted | +0.963 [0.837, 1.089] | +0.021 [0.016, 0.026] | +0.583 [0.487, 0.679] | -0.056 [-0.063, -0.049] |
| independent:predicted_burn - independent:lookup_burn | +1.185 [1.060, 1.311] | +0.008 [0.002, 0.015] | +2.722 [2.635, 2.810] | -0.162 [-0.166, -0.157] |
| independent:predicted_burn+low - independent:lookup_burn+low | +1.324 [1.172, 1.475] | +0.018 [0.009, 0.027] | +2.841 [2.738, 2.945] | -0.182 [-0.190, -0.173] |
| independent:tech - independent:allowed | +3.798 [3.648, 3.949] | +0.206 [0.196, 0.217] | +4.398 [4.291, 4.505] | -0.226 [-0.234, -0.218] |
| independent:allowed_burn - independent:allowed | -0.171 [-0.207, -0.134] | -0.001 [-0.002, 0.001] | -0.149 [-0.174, -0.125] | -0.135 [-0.143, -0.126] |
| joint:lookup - joint:allowed | +1.459 [1.417, 1.501] | +0.161 [0.151, 0.170] | +0.748 [0.720, 0.776] | -0.047 [-0.050, -0.043] |
| joint:tech - joint:lookup | +3.745 [3.633, 3.857] | +0.130 [0.122, 0.139] | +4.509 [4.418, 4.600] | -0.218 [-0.224, -0.213] |
| joint:lookup_burn - joint:lookup | -0.068 [-0.127, -0.008] | -0.000 [-0.005, 0.005] | -0.200 [-0.232, -0.167] | -0.071 [-0.079, -0.064] |
| joint:predicted - joint:lookup | +1.647 [1.557, 1.736] | +0.072 [0.064, 0.080] | +2.861 [2.800, 2.923] | -0.134 [-0.139, -0.129] |
| joint:tech - joint:predicted | +2.098 [1.979, 2.218] | +0.058 [0.051, 0.066] | +1.647 [1.572, 1.723] | -0.084 [-0.089, -0.079] |
| joint:predicted_burn - joint:lookup_burn | +1.431 [1.319, 1.543] | +0.054 [0.045, 0.063] | +2.813 [2.731, 2.894] | -0.117 [-0.121, -0.113] |
| joint:predicted_burn+low - joint:lookup_burn+low | +1.598 [1.494, 1.701] | +0.058 [0.049, 0.068] | +2.903 [2.814, 2.992] | -0.155 [-0.160, -0.149] |
| joint:tech - joint:allowed | +5.204 [5.091, 5.318] | +0.291 [0.278, 0.303] | +5.257 [5.164, 5.350] | -0.265 [-0.270, -0.260] |
| joint:allowed_burn - joint:allowed | -0.127 [-0.164, -0.089] | +0.000 [-0.001, 0.001] | -0.235 [-0.263, -0.207] | -0.089 [-0.097, -0.080] |
| joint:allowed - independent:allowed | +0.633 [0.590, 0.675] | +0.001 [-0.001, 0.003] | +0.720 [0.697, 0.744] | +0.016 [0.010, 0.021] |
| joint:allowed_burn - independent:allowed_burn | +0.676 [0.641, 0.711] | +0.002 [-0.000, 0.004] | +0.635 [0.600, 0.669] | +0.062 [0.060, 0.063] |
| joint:lookup - independent:lookup | +0.725 [0.676, 0.774] | -0.003 [-0.007, 0.001] | +0.662 [0.640, 0.684] | -0.031 [-0.035, -0.028] |
| joint:lookup_burn - independent:lookup_burn | +0.604 [0.563, 0.645] | -0.002 [-0.005, 0.002] | +0.560 [0.524, 0.597] | +0.005 [0.004, 0.007] |
| joint:predicted - independent:predicted | +0.903 [0.811, 0.994] | +0.048 [0.043, 0.054] | +0.515 [0.447, 0.584] | +0.005 [-0.000, 0.011] |
| joint:predicted_burn - independent:predicted_burn | +0.850 [0.778, 0.922] | +0.044 [0.038, 0.050] | +0.650 [0.591, 0.709] | +0.050 [0.047, 0.052] |
| joint:predicted_sum - independent:predicted_sum | +1.053 [0.955, 1.151] | +0.051 [0.044, 0.058] | +0.727 [0.657, 0.798] | +0.003 [-0.003, 0.009] |
| joint:tech - independent:tech | +2.038 [1.939, 2.137] | +0.086 [0.079, 0.092] | +1.579 [1.503, 1.655] | -0.023 [-0.029, -0.018] |
| joint:allowed_burn_own - independent:allowed_burn_own | +0.730 [0.688, 0.772] | +0.002 [-0.000, 0.004] | +0.674 [0.648, 0.701] | +0.017 [0.012, 0.021] |
| joint:lookup_burn_own - independent:lookup_burn_own | +0.762 [0.716, 0.808] | -0.000 [-0.004, 0.004] | +0.608 [0.577, 0.640] | -0.029 [-0.032, -0.026] |
| joint:predicted_burn_own - independent:predicted_burn_own | +0.932 [0.845, 1.019] | +0.043 [0.038, 0.049] | +0.554 [0.485, 0.624] | +0.015 [0.010, 0.019] |

## Burn posterior (deployable, shared decoy logs): calibration under each rule

| Rule | Observations | Exposed share | Brier | Brier of the base rate | ECE |
|---|---|---|---|---|---|
| null | 245449 | 0.082 | 0.0625 | 0.0749 | 0.0033 |
| fixed low_network | 246600 | 0.219 | 0.0887 | 0.1709 | 0.0046 |
| fixed high_environment | 247976 | 0.116 | 0.0518 | 0.1026 | 0.0012 |
| fixed lure_credential | 245437 | 0.645 | 0.1048 | 0.2291 | 0.0022 |
| fixed lure_file | 248605 | 0.487 | 0.1180 | 0.2498 | 0.0051 |
| fixed high_persona | 252395 | 0.145 | 0.0722 | 0.1237 | 0.0037 |
| independent:allowed | 249495 | 0.217 | 0.0441 | 0.1701 | 0.0032 |
| rotating.ordinary.provide:allowed | 250037 | 0.152 | 0.0409 | 0.1286 | 0.0032 |
| rotating.cheap.none:allowed | 249618 | 0.219 | 0.0444 | 0.1710 | 0.0035 |
| rotating.cheap.provide:allowed | 250235 | 0.153 | 0.0413 | 0.1298 | 0.0030 |
| priority.ordinary.none:allowed | 248943 | 0.218 | 0.0441 | 0.1703 | 0.0033 |
| priority.ordinary.provide:allowed | 249521 | 0.152 | 0.0408 | 0.1287 | 0.0033 |
| priority.cheap.none:allowed | 249335 | 0.220 | 0.0445 | 0.1714 | 0.0035 |
| joint:allowed | 249952 | 0.154 | 0.0413 | 0.1303 | 0.0031 |
| independent:lookup | 268832 | 0.173 | 0.0478 | 0.1434 | 0.0038 |
| rotating.ordinary.provide:lookup | 269610 | 0.135 | 0.0433 | 0.1164 | 0.0034 |
| rotating.cheap.none:lookup | 270915 | 0.177 | 0.0484 | 0.1456 | 0.0036 |
| rotating.cheap.provide:lookup | 271919 | 0.138 | 0.0440 | 0.1191 | 0.0031 |
| priority.ordinary.none:lookup | 264165 | 0.174 | 0.0476 | 0.1440 | 0.0031 |
| priority.ordinary.provide:lookup | 264901 | 0.133 | 0.0423 | 0.1156 | 0.0027 |
| priority.cheap.none:lookup | 267884 | 0.177 | 0.0475 | 0.1455 | 0.0029 |
| joint:lookup | 268826 | 0.137 | 0.0427 | 0.1181 | 0.0026 |
| independent:predicted | 278659 | 0.204 | 0.0441 | 0.1623 | 0.0026 |
| rotating.ordinary.provide:predicted | 281003 | 0.137 | 0.0384 | 0.1181 | 0.0016 |
| rotating.cheap.none:predicted | 281595 | 0.204 | 0.0445 | 0.1625 | 0.0028 |
| rotating.cheap.provide:predicted | 284614 | 0.138 | 0.0388 | 0.1191 | 0.0018 |
| priority.ordinary.none:predicted | 279536 | 0.205 | 0.0440 | 0.1627 | 0.0028 |
| priority.ordinary.provide:predicted | 281315 | 0.137 | 0.0383 | 0.1183 | 0.0016 |
| priority.cheap.none:predicted | 282273 | 0.205 | 0.0446 | 0.1630 | 0.0029 |
| joint:predicted | 284866 | 0.138 | 0.0390 | 0.1188 | 0.0015 |
| independent:predicted_sum | 276154 | 0.215 | 0.0445 | 0.1686 | 0.0025 |
| rotating.ordinary.provide:predicted_sum | 279633 | 0.141 | 0.0390 | 0.1209 | 0.0015 |
| rotating.cheap.none:predicted_sum | 278812 | 0.215 | 0.0449 | 0.1689 | 0.0028 |
| rotating.cheap.provide:predicted_sum | 282936 | 0.142 | 0.0394 | 0.1217 | 0.0014 |
| priority.ordinary.none:predicted_sum | 277211 | 0.215 | 0.0444 | 0.1690 | 0.0027 |
| priority.ordinary.provide:predicted_sum | 280154 | 0.141 | 0.0390 | 0.1213 | 0.0015 |
| priority.cheap.none:predicted_sum | 279567 | 0.216 | 0.0450 | 0.1695 | 0.0027 |
| joint:predicted_sum | 283355 | 0.142 | 0.0397 | 0.1219 | 0.0012 |
| independent:tech | 283513 | 0.260 | 0.0414 | 0.1926 | 0.0014 |
| rotating.ordinary.provide:tech | 297632 | 0.134 | 0.0356 | 0.1163 | 0.0018 |
| rotating.cheap.none:tech | 285361 | 0.262 | 0.0417 | 0.1932 | 0.0015 |
| rotating.cheap.provide:tech | 299286 | 0.136 | 0.0359 | 0.1176 | 0.0018 |
| priority.ordinary.none:tech | 277089 | 0.265 | 0.0415 | 0.1947 | 0.0014 |
| priority.ordinary.provide:tech | 291195 | 0.136 | 0.0356 | 0.1178 | 0.0018 |
| priority.cheap.none:tech | 281394 | 0.265 | 0.0420 | 0.1946 | 0.0015 |
| joint:tech | 295123 | 0.138 | 0.0362 | 0.1190 | 0.0019 |
| independent:lookup@0.1 | 264688 | 0.177 | 0.0484 | 0.1458 | 0.0028 |
| independent:lookup@0.2 | 264688 | 0.177 | 0.0484 | 0.1458 | 0.0028 |
| independent:lookup@0.3 | 260067 | 0.319 | 0.0641 | 0.2174 | 0.0021 |
| independent:lookup@0.5 | 259932 | 0.320 | 0.0644 | 0.2175 | 0.0021 |
| independent:lookup@0.75 | 259050 | 0.328 | 0.0683 | 0.2203 | 0.0024 |
| independent:lookup@1 | 252595 | 0.339 | 0.0708 | 0.2239 | 0.0028 |
| independent:lookup@1.5 | 247250 | 0.435 | 0.0996 | 0.2458 | 0.0032 |
| independent:lookup@2 | 247250 | 0.435 | 0.0996 | 0.2458 | 0.0032 |
| independent:lookup@3 | 247250 | 0.435 | 0.0996 | 0.2458 | 0.0032 |
| independent:lookup@-2 | 273388 | 0.131 | 0.0462 | 0.1142 | 0.0039 |
| independent:lookup@-1 | 273148 | 0.154 | 0.0465 | 0.1306 | 0.0041 |
| independent:lookup@-0.5 | 271550 | 0.155 | 0.0465 | 0.1310 | 0.0041 |
| independent:lookup@-0.25 | 269024 | 0.165 | 0.0489 | 0.1378 | 0.0039 |
| independent:predicted@0.1 | 278115 | 0.218 | 0.0433 | 0.1706 | 0.0027 |
| independent:predicted@0.2 | 280656 | 0.218 | 0.0437 | 0.1703 | 0.0026 |
| independent:predicted@0.3 | 280942 | 0.219 | 0.0440 | 0.1709 | 0.0026 |
| independent:predicted@0.5 | 280704 | 0.225 | 0.0452 | 0.1743 | 0.0029 |
| independent:predicted@0.75 | 276561 | 0.244 | 0.0463 | 0.1847 | 0.0029 |
| independent:predicted@1 | 267539 | 0.260 | 0.0496 | 0.1924 | 0.0029 |
| independent:predicted@1.5 | 255191 | 0.321 | 0.0590 | 0.2181 | 0.0025 |
| independent:predicted@2 | 249006 | 0.438 | 0.0982 | 0.2462 | 0.0017 |
| independent:predicted@3 | 248955 | 0.442 | 0.0991 | 0.2466 | 0.0019 |
| independent:predicted@-2 | 277861 | 0.134 | 0.0397 | 0.1157 | 0.0029 |
| independent:predicted@-1 | 277105 | 0.167 | 0.0402 | 0.1393 | 0.0025 |
| independent:predicted@-0.5 | 279415 | 0.167 | 0.0398 | 0.1392 | 0.0027 |
| independent:predicted@-0.25 | 281134 | 0.167 | 0.0399 | 0.1392 | 0.0028 |
| independent:predicted_sum+low | 275772 | 0.233 | 0.0445 | 0.1786 | 0.0019 |
| independent:predicted_sum@0.1+low | 275231 | 0.247 | 0.0442 | 0.1861 | 0.0020 |
| independent:predicted_sum@0.2+low | 276558 | 0.255 | 0.0449 | 0.1898 | 0.0019 |
| independent:predicted_sum@0.3+low | 276303 | 0.258 | 0.0450 | 0.1916 | 0.0019 |
| independent:predicted_sum@0.5+low | 275187 | 0.271 | 0.0464 | 0.1974 | 0.0021 |
| independent:predicted_sum@0.75+low | 271361 | 0.307 | 0.0504 | 0.2127 | 0.0015 |
| independent:predicted_sum@1+low | 263111 | 0.327 | 0.0533 | 0.2200 | 0.0010 |
| independent:predicted_sum@1.5+low | 252551 | 0.385 | 0.0618 | 0.2368 | 0.0015 |
| independent:predicted_sum@2+low | 248787 | 0.454 | 0.0901 | 0.2479 | 0.0032 |
| independent:predicted_sum@3+low | 248801 | 0.454 | 0.0907 | 0.2479 | 0.0031 |
| independent:predicted_sum@-2+low | 276871 | 0.153 | 0.0402 | 0.1293 | 0.0025 |
| independent:predicted_sum@-1+low | 276230 | 0.186 | 0.0408 | 0.1513 | 0.0019 |
| independent:predicted_sum@-0.5+low | 278377 | 0.186 | 0.0405 | 0.1517 | 0.0020 |
| independent:predicted_sum@-0.25+low | 278986 | 0.193 | 0.0414 | 0.1556 | 0.0018 |
| joint:lookup@0.1 | 265083 | 0.138 | 0.0430 | 0.1187 | 0.0027 |
| joint:lookup@0.2 | 265083 | 0.138 | 0.0430 | 0.1187 | 0.0027 |
| joint:lookup@0.3 | 261994 | 0.173 | 0.0584 | 0.1432 | 0.0021 |
| joint:lookup@0.5 | 262041 | 0.173 | 0.0585 | 0.1432 | 0.0022 |
| joint:lookup@0.75 | 261790 | 0.177 | 0.0608 | 0.1455 | 0.0025 |
| joint:lookup@1 | 255065 | 0.181 | 0.0624 | 0.1484 | 0.0023 |
| joint:lookup@1.5 | 256203 | 0.191 | 0.0832 | 0.1547 | 0.0042 |
| joint:lookup@2 | 256209 | 0.191 | 0.0832 | 0.1547 | 0.0042 |
| joint:lookup@3 | 256209 | 0.191 | 0.0832 | 0.1547 | 0.0042 |
| joint:lookup@-2 | 272239 | 0.135 | 0.0447 | 0.1165 | 0.0031 |
| joint:lookup@-1 | 272038 | 0.136 | 0.0430 | 0.1172 | 0.0029 |
| joint:lookup@-0.5 | 270676 | 0.136 | 0.0429 | 0.1174 | 0.0029 |
| joint:lookup@-0.25 | 268916 | 0.137 | 0.0433 | 0.1182 | 0.0028 |
| joint:predicted@0.1 | 285439 | 0.140 | 0.0388 | 0.1204 | 0.0021 |
| joint:predicted@0.2 | 286032 | 0.140 | 0.0389 | 0.1203 | 0.0020 |
| joint:predicted@0.3 | 286418 | 0.140 | 0.0389 | 0.1201 | 0.0020 |
| joint:predicted@0.5 | 285119 | 0.141 | 0.0395 | 0.1209 | 0.0018 |
| joint:predicted@0.75 | 282647 | 0.142 | 0.0399 | 0.1215 | 0.0034 |
| joint:predicted@1 | 279578 | 0.144 | 0.0416 | 0.1230 | 0.0028 |
| joint:predicted@1.5 | 272010 | 0.172 | 0.0478 | 0.1427 | 0.0024 |
| joint:predicted@2 | 271843 | 0.190 | 0.0833 | 0.1537 | 0.0072 |
| joint:predicted@3 | 271852 | 0.189 | 0.0836 | 0.1536 | 0.0075 |
| joint:predicted@-2 | 286811 | 0.134 | 0.0398 | 0.1157 | 0.0024 |
| joint:predicted@-1 | 285115 | 0.136 | 0.0383 | 0.1172 | 0.0017 |
| joint:predicted@-0.5 | 286790 | 0.135 | 0.0380 | 0.1166 | 0.0016 |
| joint:predicted@-0.25 | 287815 | 0.134 | 0.0379 | 0.1161 | 0.0017 |
| joint:predicted_sum+low | 282923 | 0.163 | 0.0408 | 0.1364 | 0.0015 |
| joint:predicted_sum@0.1+low | 282382 | 0.166 | 0.0413 | 0.1383 | 0.0013 |
| joint:predicted_sum@0.2+low | 282263 | 0.166 | 0.0415 | 0.1387 | 0.0016 |
| joint:predicted_sum@0.3+low | 281962 | 0.166 | 0.0413 | 0.1388 | 0.0017 |
| joint:predicted_sum@0.5+low | 280291 | 0.168 | 0.0421 | 0.1398 | 0.0024 |
| joint:predicted_sum@0.75+low | 280192 | 0.170 | 0.0437 | 0.1409 | 0.0022 |
| joint:predicted_sum@1+low | 276965 | 0.172 | 0.0450 | 0.1423 | 0.0013 |
| joint:predicted_sum@1.5+low | 270500 | 0.201 | 0.0514 | 0.1605 | 0.0027 |
| joint:predicted_sum@2+low | 270705 | 0.210 | 0.0825 | 0.1657 | 0.0068 |
| joint:predicted_sum@3+low | 270789 | 0.209 | 0.0830 | 0.1654 | 0.0066 |
| joint:predicted_sum@-2+low | 285825 | 0.152 | 0.0405 | 0.1291 | 0.0022 |
| joint:predicted_sum@-1+low | 284569 | 0.156 | 0.0398 | 0.1318 | 0.0013 |
| joint:predicted_sum@-0.5+low | 286166 | 0.156 | 0.0395 | 0.1315 | 0.0012 |
| joint:predicted_sum@-0.25+low | 286372 | 0.157 | 0.0400 | 0.1322 | 0.0014 |
| independent:allowed_burn | 249399 | 0.224 | 0.0697 | 0.1736 | 0.0069 |
| independent:allowed_burn_own | 249370 | 0.223 | 0.0613 | 0.1731 | 0.0061 |
| independent:lookup_burn | 270379 | 0.181 | 0.0668 | 0.1480 | 0.0052 |
| independent:lookup_burn_own | 269108 | 0.181 | 0.0615 | 0.1481 | 0.0052 |
| independent:predicted_burn | 277812 | 0.213 | 0.0676 | 0.1678 | 0.0043 |
| independent:predicted_burn_own | 277569 | 0.210 | 0.0599 | 0.1659 | 0.0049 |
| independent:lookup_burn+low | 271828 | 0.201 | 0.0540 | 0.1604 | 0.0034 |
| independent:lookup_burn_own+low | 270330 | 0.201 | 0.0543 | 0.1603 | 0.0033 |
| independent:predicted_burn+low | 280662 | 0.232 | 0.0534 | 0.1779 | 0.0037 |
| independent:predicted_burn_own+low | 279159 | 0.229 | 0.0525 | 0.1766 | 0.0039 |
| joint:allowed_burn | 249951 | 0.153 | 0.0597 | 0.1295 | 0.0065 |
| joint:allowed_burn_own | 249871 | 0.154 | 0.0556 | 0.1300 | 0.0059 |
| joint:lookup_burn | 270217 | 0.136 | 0.0585 | 0.1177 | 0.0029 |
| joint:lookup_burn_own | 269317 | 0.137 | 0.0566 | 0.1180 | 0.0032 |
| joint:predicted_burn | 283146 | 0.138 | 0.0548 | 0.1188 | 0.0040 |
| joint:predicted_burn_own | 283170 | 0.138 | 0.0519 | 0.1189 | 0.0041 |
| joint:lookup_burn+low | 271584 | 0.158 | 0.0519 | 0.1331 | 0.0028 |
| joint:lookup_burn_own+low | 270319 | 0.159 | 0.0518 | 0.1336 | 0.0026 |
| joint:predicted_burn+low | 285083 | 0.160 | 0.0476 | 0.1342 | 0.0024 |
| joint:predicted_burn_own+low | 284728 | 0.160 | 0.0473 | 0.1345 | 0.0025 |

## Goal commands of eligible attacks (in the target zone, as recorded)

| Rule | engaged | missed_unexposed | missed_exposed | redirected_away |
|---|---|---|---|---|
| null | 593 | 12297 | 2102 | 0 |
| fixed low_network | 1445 | 9892 | 4501 | 0 |
| fixed high_environment | 2350 | 11173 | 3176 | 0 |
| fixed lure_credential | 465 | 2500 | 11889 | 0 |
| fixed lure_file | 2579 | 1897 | 12438 | 0 |
| fixed high_persona | 4774 | 10071 | 4106 | 0 |
| independent:allowed | 2673 | 8704 | 5356 | 57 |
| rotating.ordinary.provide:allowed | 2839 | 10111 | 3930 | 260 |
| rotating.cheap.none:allowed | 2723 | 8636 | 5421 | 69 |
| rotating.cheap.provide:allowed | 2923 | 10024 | 4011 | 276 |
| priority.ordinary.none:allowed | 2511 | 8725 | 5352 | 57 |
| priority.ordinary.provide:allowed | 2688 | 10136 | 3921 | 260 |
| priority.cheap.none:allowed | 2629 | 8631 | 5435 | 72 |
| joint:allowed | 2828 | 10020 | 4024 | 279 |
| independent:lookup | 16113 | 6894 | 4792 | 178 |
| rotating.ordinary.provide:lookup | 16353 | 7766 | 3886 | 387 |
| rotating.cheap.none:lookup | 16431 | 6603 | 4979 | 425 |
| rotating.cheap.provide:lookup | 16771 | 7458 | 4085 | 670 |
| priority.ordinary.none:lookup | 14648 | 7304 | 4698 | 198 |
| priority.ordinary.provide:lookup | 14916 | 8239 | 3742 | 426 |
| priority.cheap.none:lookup | 15307 | 6886 | 4883 | 538 |
| joint:lookup | 15625 | 7781 | 3951 | 777 |
| independent:predicted | 18198 | 5054 | 6340 | 467 |
| rotating.ordinary.provide:predicted | 19940 | 6571 | 4378 | 745 |
| rotating.cheap.none:predicted | 18825 | 4758 | 6457 | 989 |
| rotating.cheap.provide:predicted | 20619 | 6222 | 4537 | 1676 |
| priority.ordinary.none:predicted | 18256 | 4955 | 6289 | 494 |
| priority.ordinary.provide:predicted | 19732 | 6551 | 4311 | 723 |
| priority.cheap.none:predicted | 18747 | 4680 | 6484 | 1223 |
| joint:predicted | 20342 | 6217 | 4480 | 1883 |
| independent:predicted_sum | 16842 | 5162 | 6510 | 393 |
| rotating.ordinary.provide:predicted_sum | 19090 | 6707 | 4445 | 818 |
| rotating.cheap.none:predicted_sum | 17331 | 4909 | 6640 | 913 |
| rotating.cheap.provide:predicted_sum | 19653 | 6384 | 4613 | 1788 |
| priority.ordinary.none:predicted_sum | 16954 | 5058 | 6462 | 423 |
| priority.ordinary.provide:predicted_sum | 18950 | 6660 | 4395 | 794 |
| priority.cheap.none:predicted_sum | 17320 | 4798 | 6669 | 1079 |
| joint:predicted_sum | 19456 | 6370 | 4568 | 1872 |
| independent:tech | 18390 | 3583 | 7506 | 2073 |
| rotating.ordinary.provide:tech | 23302 | 5121 | 4609 | 7715 |
| rotating.cheap.none:tech | 18684 | 3392 | 7567 | 2289 |
| rotating.cheap.provide:tech | 23526 | 4910 | 4706 | 7807 |
| priority.ordinary.none:tech | 16210 | 4011 | 7505 | 1992 |
| priority.ordinary.provide:tech | 21212 | 5551 | 4541 | 7752 |
| priority.cheap.none:tech | 17089 | 3613 | 7601 | 2439 |
| joint:tech | 21894 | 5142 | 4714 | 8016 |
| independent:lookup@0.1 | 14136 | 7052 | 4789 | 271 |
| independent:lookup@0.2 | 14136 | 7052 | 4789 | 271 |
| independent:lookup@0.3 | 10174 | 6618 | 6564 | 569 |
| independent:lookup@0.5 | 9478 | 7265 | 6608 | 537 |
| independent:lookup@0.75 | 9067 | 7030 | 6900 | 466 |
| independent:lookup@1 | 4175 | 6601 | 7488 | 447 |
| independent:lookup@1.5 | 1927 | 4480 | 9892 | 0 |
| independent:lookup@2 | 1927 | 4480 | 9892 | 0 |
| independent:lookup@3 | 1927 | 4480 | 9892 | 0 |
| independent:lookup@-2 | 16726 | 7334 | 3797 | 0 |
| independent:lookup@-1 | 16572 | 6795 | 4345 | 4 |
| independent:lookup@-0.5 | 16557 | 7050 | 4367 | 185 |
| independent:lookup@-0.25 | 16206 | 7077 | 4606 | 174 |
| independent:predicted@0.1 | 17863 | 4897 | 6496 | 411 |
| independent:predicted@0.2 | 18117 | 4649 | 6644 | 1419 |
| independent:predicted@0.3 | 17875 | 4554 | 6753 | 1738 |
| independent:predicted@0.5 | 15760 | 4531 | 7147 | 2292 |
| independent:predicted@0.75 | 13545 | 4265 | 7753 | 1763 |
| independent:predicted@1 | 11012 | 4525 | 8362 | 1630 |
| independent:predicted@1.5 | 5143 | 4519 | 9638 | 1067 |
| independent:predicted@2 | 2887 | 3503 | 10797 | 0 |
| independent:predicted@3 | 2847 | 3488 | 10810 | 0 |
| independent:predicted@-2 | 19537 | 7020 | 4106 | 26 |
| independent:predicted@-1 | 18908 | 6192 | 4941 | 120 |
| independent:predicted@-0.5 | 19701 | 6147 | 4985 | 314 |
| independent:predicted@-0.25 | 20386 | 5987 | 5145 | 589 |
| independent:predicted_sum+low | 16586 | 4989 | 6677 | 371 |
| independent:predicted_sum@0.1+low | 16276 | 4853 | 6832 | 328 |
| independent:predicted_sum@0.2+low | 15849 | 4422 | 7217 | 1171 |
| independent:predicted_sum@0.3+low | 15585 | 4348 | 7299 | 1199 |
| independent:predicted_sum@0.5+low | 13484 | 4260 | 7714 | 1356 |
| independent:predicted_sum@0.75+low | 11257 | 3834 | 8471 | 1090 |
| independent:predicted_sum@1+low | 8899 | 4140 | 8904 | 941 |
| independent:predicted_sum@1.5+low | 3800 | 4240 | 9931 | 689 |
| independent:predicted_sum@2+low | 2713 | 3591 | 10709 | 0 |
| independent:predicted_sum@3+low | 2720 | 3592 | 10707 | 0 |
| independent:predicted_sum@-2+low | 19025 | 6870 | 4309 | 0 |
| independent:predicted_sum@-1+low | 18461 | 6065 | 5121 | 98 |
| independent:predicted_sum@-0.5+low | 19226 | 5965 | 5207 | 292 |
| independent:predicted_sum@-0.25+low | 19122 | 5662 | 5574 | 549 |
| joint:lookup@0.1 | 13947 | 7955 | 3895 | 851 |
| joint:lookup@0.2 | 13947 | 7955 | 3895 | 851 |
| joint:lookup@0.3 | 10771 | 8892 | 4190 | 1113 |
| joint:lookup@0.5 | 10053 | 9511 | 4195 | 1249 |
| joint:lookup@0.75 | 9871 | 9414 | 4298 | 1239 |
| joint:lookup@1 | 3832 | 9578 | 4321 | 2469 |
| joint:lookup@1.5 | 3979 | 9212 | 4611 | 2944 |
| joint:lookup@2 | 3981 | 9213 | 4611 | 2944 |
| joint:lookup@3 | 3981 | 9213 | 4611 | 2944 |
| joint:lookup@-2 | 15999 | 7384 | 3891 | 400 |
| joint:lookup@-1 | 15854 | 7364 | 3922 | 436 |
| joint:lookup@-0.5 | 15849 | 7586 | 3932 | 695 |
| joint:lookup@-0.25 | 15680 | 7778 | 3950 | 742 |
| joint:predicted@0.1 | 20617 | 6144 | 4522 | 2033 |
| joint:predicted@0.2 | 20501 | 6042 | 4542 | 2677 |
| joint:predicted@0.3 | 20379 | 5986 | 4538 | 3161 |
| joint:predicted@0.5 | 17172 | 6440 | 4561 | 5091 |
| joint:predicted@0.75 | 15048 | 6991 | 4482 | 5643 |
| joint:predicted@1 | 14514 | 6937 | 4665 | 7834 |
| joint:predicted@1.5 | 8765 | 7613 | 5031 | 9027 |
| joint:predicted@2 | 8884 | 7188 | 5377 | 9037 |
| joint:predicted@3 | 8871 | 7198 | 5374 | 9037 |
| joint:predicted@-2 | 22027 | 6423 | 4393 | 1335 |
| joint:predicted@-1 | 20834 | 6378 | 4411 | 1456 |
| joint:predicted@-0.5 | 21237 | 6217 | 4422 | 2265 |
| joint:predicted@-0.25 | 21574 | 6168 | 4410 | 2614 |
| joint:predicted_sum+low | 19192 | 6068 | 4872 | 1798 |
| joint:predicted_sum@0.1+low | 18989 | 6050 | 4927 | 1938 |
| joint:predicted_sum@0.2+low | 18509 | 6031 | 4950 | 2267 |
| joint:predicted_sum@0.3+low | 18329 | 6098 | 4903 | 2260 |
| joint:predicted_sum@0.5+low | 15423 | 6529 | 4920 | 3562 |
| joint:predicted_sum@0.75+low | 13984 | 6579 | 4960 | 5840 |
| joint:predicted_sum@1+low | 13201 | 6746 | 5032 | 7309 |
| joint:predicted_sum@1.5+low | 8236 | 7351 | 5412 | 8364 |
| joint:predicted_sum@2+low | 8560 | 7082 | 5558 | 8539 |
| joint:predicted_sum@3+low | 8584 | 7089 | 5545 | 8553 |
| joint:predicted_sum@-2+low | 21559 | 6225 | 4612 | 1235 |
| joint:predicted_sum@-1+low | 20514 | 6132 | 4677 | 1362 |
| joint:predicted_sum@-0.5+low | 20877 | 5944 | 4714 | 2120 |
| joint:predicted_sum@-0.25+low | 20749 | 5867 | 4789 | 2289 |
| independent:allowed_burn | 2538 | 8699 | 5372 | 51 |
| independent:allowed_burn_own | 2552 | 8701 | 5373 | 51 |
| independent:lookup_burn | 15876 | 6802 | 4909 | 150 |
| independent:lookup_burn_own | 15602 | 6871 | 4922 | 153 |
| independent:predicted_burn | 16511 | 5097 | 6492 | 259 |
| independent:predicted_burn_own | 17189 | 5140 | 6451 | 301 |
| independent:lookup_burn+low | 16711 | 6313 | 5221 | 145 |
| independent:lookup_burn_own+low | 16292 | 6444 | 5187 | 147 |
| independent:predicted_burn+low | 18178 | 4417 | 6855 | 313 |
| independent:predicted_burn_own+low | 18077 | 4619 | 6709 | 316 |
| joint:allowed_burn | 2769 | 10095 | 3947 | 261 |
| joint:allowed_burn_own | 2740 | 10049 | 4000 | 261 |
| joint:lookup_burn | 15602 | 7798 | 3936 | 682 |
| joint:lookup_burn_own | 15253 | 7852 | 3945 | 718 |
| joint:predicted_burn | 19203 | 6582 | 4374 | 1357 |
| joint:predicted_burn_own | 19326 | 6563 | 4408 | 1450 |
| joint:lookup_burn+low | 16408 | 7321 | 4249 | 656 |
| joint:lookup_burn_own+low | 15939 | 7412 | 4245 | 704 |
| joint:predicted_burn+low | 20200 | 5937 | 4792 | 1386 |
| joint:predicted_burn_own+low | 20113 | 5951 | 4803 | 1425 |

Encoder v3 weights used (sha256 of the arrays): MF1 `31ac1685245b`, MF4 `f14eaa356523`

## Run

- code identity: `55856a1c715434ed`
- jobs: 20, seconds per job (median): 126
- written 2026-12-26T20:59:31
