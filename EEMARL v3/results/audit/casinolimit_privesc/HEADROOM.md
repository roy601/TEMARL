# EEMARL v3 audit rules (coordination factorial, spending curves, own vs shared burn log): casinolimit (goal: privesc)

**Development data only.** The select runs of folds CL1, CL4 on the exact bundles the frozen learner cells were scored on (seeds 10-19, 240 bundles each, uniform seed = seed + 5000). No evaluation run was read. Every run was already analysed in earlier studies.

Privileged rules see the simulator's present (the command about to execute, its zone, exposure, goal flags). They are references for what a better-informed team could reach; they are not policies and not proven upper bounds.

best_fixed on these data: **fixed low_network** (highest E1 of the five fixed responses). Best deployable rule: **joint:predicted_sum@-0.25+low** (highest E1 of every deployable rule; ties: P1, then cost).

## Levels (mean of the development-fold levels)

| Rule | Deployable | E1 | P1 | depth | cost_per_engaged | exposed | cost_per_bundle | useful_high_share | lure_engagements_per_bundle | dead_end_exposures_per_bundle |
|---|---|---|---|---|---|---|---|---|---|---|
| null | yes | 1.833 | 0.007 | 1.835 | 0.000 | 0.352 | 0.000 | - | 0.000 | 0.000 |
| fixed low_network | yes | 18.683 | 0.011 | 7.438 | 0.734 | 0.557 | 41.047 | - | 0.000 | 0.000 |
| fixed high_environment | yes | 3.412 | 0.074 | 3.107 | 10.166 | 0.470 | 104.064 | 0.322 | 0.000 | 0.000 |
| fixed lure_credential | yes | 2.101 | 0.003 | 2.017 | 6.507 | 0.960 | 41.002 | - | 6.303 | 2.506 |
| fixed lure_file | yes | 1.982 | 0.006 | 1.860 | 6.901 | 0.915 | 41.005 | - | 5.947 | 2.350 |
| fixed high_persona | yes | 3.656 | 0.014 | 3.059 | 9.423 | 0.455 | 103.282 | 0.319 | 0.000 | 0.000 |
| independent:allowed | yes | 10.791 | 0.005 | 5.949 | 0.618 | 0.755 | 19.922 | 0.919 | 3.227 | 1.212 |
| rotating.ordinary.provide:allowed | yes | 14.831 | 0.059 | 7.090 | 0.768 | 0.591 | 34.091 | 0.429 | 5.852 | 0.145 |
| rotating.cheap.none:allowed | yes | 10.791 | 0.005 | 5.949 | 0.618 | 0.755 | 19.922 | 0.919 | 3.227 | 1.212 |
| rotating.cheap.provide:allowed | yes | 14.831 | 0.059 | 7.091 | 0.768 | 0.591 | 34.091 | 0.429 | 5.852 | 0.145 |
| priority.ordinary.none:allowed | yes | 10.791 | 0.005 | 5.949 | 0.618 | 0.755 | 19.922 | 0.919 | 3.227 | 1.212 |
| priority.ordinary.provide:allowed | yes | 14.831 | 0.059 | 7.090 | 0.768 | 0.591 | 34.091 | 0.429 | 5.852 | 0.145 |
| priority.cheap.none:allowed | yes | 10.791 | 0.005 | 5.949 | 0.618 | 0.755 | 19.922 | 0.919 | 3.227 | 1.212 |
| joint:allowed | yes | 14.831 | 0.059 | 7.091 | 0.768 | 0.591 | 34.091 | 0.429 | 5.852 | 0.145 |
| independent:lookup | yes | 14.380 | 0.006 | 6.769 | 0.321 | 0.643 | 13.810 | 0.988 | 1.553 | 0.624 |
| rotating.ordinary.provide:lookup | yes | 16.725 | 0.034 | 7.318 | 0.458 | 0.562 | 22.826 | 0.235 | 2.647 | 0.057 |
| rotating.cheap.none:lookup | yes | 14.380 | 0.006 | 6.769 | 0.321 | 0.643 | 13.810 | 0.988 | 1.553 | 0.624 |
| rotating.cheap.provide:lookup | yes | 16.725 | 0.034 | 7.318 | 0.458 | 0.562 | 22.826 | 0.235 | 2.647 | 0.057 |
| priority.ordinary.none:lookup | yes | 14.380 | 0.006 | 6.769 | 0.321 | 0.643 | 13.810 | 0.988 | 1.553 | 0.624 |
| priority.ordinary.provide:lookup | yes | 16.725 | 0.034 | 7.318 | 0.458 | 0.562 | 22.826 | 0.235 | 2.647 | 0.057 |
| priority.cheap.none:lookup | yes | 14.380 | 0.006 | 6.769 | 0.321 | 0.643 | 13.810 | 0.988 | 1.553 | 0.624 |
| joint:lookup | yes | 16.725 | 0.034 | 7.318 | 0.458 | 0.562 | 22.826 | 0.235 | 2.647 | 0.057 |
| independent:predicted | yes | 15.392 | 0.007 | 6.945 | 0.294 | 0.627 | 13.572 | 0.806 | 1.299 | 0.515 |
| rotating.ordinary.provide:predicted | yes | 17.285 | 0.009 | 7.373 | 0.414 | 0.553 | 21.369 | 0.200 | 2.650 | 0.045 |
| rotating.cheap.none:predicted | yes | 15.392 | 0.007 | 6.945 | 0.294 | 0.627 | 13.572 | 0.806 | 1.299 | 0.515 |
| rotating.cheap.provide:predicted | yes | 17.285 | 0.009 | 7.373 | 0.414 | 0.553 | 21.369 | 0.200 | 2.650 | 0.045 |
| priority.ordinary.none:predicted | yes | 15.392 | 0.007 | 6.945 | 0.294 | 0.627 | 13.572 | 0.806 | 1.299 | 0.515 |
| priority.ordinary.provide:predicted | yes | 17.285 | 0.009 | 7.373 | 0.414 | 0.553 | 21.369 | 0.200 | 2.650 | 0.045 |
| priority.cheap.none:predicted | yes | 15.392 | 0.007 | 6.945 | 0.294 | 0.627 | 13.572 | 0.806 | 1.299 | 0.515 |
| joint:predicted | yes | 17.285 | 0.009 | 7.373 | 0.414 | 0.553 | 21.369 | 0.200 | 2.650 | 0.045 |
| independent:predicted_sum | yes | 16.929 | 0.007 | 7.231 | 0.263 | 0.600 | 13.346 | 0.742 | 0.763 | 0.308 |
| rotating.ordinary.provide:predicted_sum | yes | 17.826 | 0.008 | 7.442 | 0.373 | 0.545 | 19.858 | 0.187 | 1.855 | 0.005 |
| rotating.cheap.none:predicted_sum | yes | 16.929 | 0.007 | 7.231 | 0.263 | 0.600 | 13.346 | 0.742 | 0.763 | 0.308 |
| rotating.cheap.provide:predicted_sum | yes | 17.826 | 0.008 | 7.442 | 0.373 | 0.545 | 19.858 | 0.187 | 1.855 | 0.005 |
| priority.ordinary.none:predicted_sum | yes | 16.929 | 0.007 | 7.231 | 0.263 | 0.600 | 13.346 | 0.742 | 0.763 | 0.308 |
| priority.ordinary.provide:predicted_sum | yes | 17.826 | 0.008 | 7.442 | 0.373 | 0.545 | 19.858 | 0.187 | 1.855 | 0.005 |
| priority.cheap.none:predicted_sum | yes | 16.929 | 0.007 | 7.231 | 0.263 | 0.600 | 13.346 | 0.742 | 0.763 | 0.308 |
| joint:predicted_sum | yes | 17.826 | 0.008 | 7.442 | 0.373 | 0.545 | 19.858 | 0.187 | 1.855 | 0.005 |
| independent:tech | no | 11.896 | 0.014 | 6.457 | 0.585 | 0.819 | 20.716 | 0.944 | 4.213 | 1.616 |
| rotating.ordinary.provide:tech | no | 19.967 | 0.139 | 8.455 | 0.608 | 0.608 | 36.201 | 0.436 | 9.887 | 0.293 |
| rotating.cheap.none:tech | no | 11.896 | 0.014 | 6.457 | 0.585 | 0.819 | 20.716 | 0.944 | 4.213 | 1.616 |
| rotating.cheap.provide:tech | no | 19.970 | 0.139 | 8.455 | 0.608 | 0.608 | 36.203 | 0.436 | 9.888 | 0.293 |
| priority.ordinary.none:tech | no | 11.896 | 0.014 | 6.457 | 0.585 | 0.819 | 20.716 | 0.944 | 4.213 | 1.616 |
| priority.ordinary.provide:tech | no | 19.967 | 0.139 | 8.455 | 0.608 | 0.608 | 36.201 | 0.436 | 9.887 | 0.293 |
| priority.cheap.none:tech | no | 11.896 | 0.014 | 6.457 | 0.585 | 0.819 | 20.716 | 0.944 | 4.213 | 1.616 |
| joint:tech | no | 19.970 | 0.139 | 8.455 | 0.608 | 0.608 | 36.203 | 0.436 | 9.888 | 0.293 |
| independent:lookup@0.1 | yes | 14.460 | 0.006 | 6.753 | 0.311 | 0.643 | 13.392 | 0.981 | 1.555 | 0.625 |
| independent:lookup@0.2 | yes | 14.460 | 0.006 | 6.753 | 0.311 | 0.643 | 13.392 | 0.981 | 1.555 | 0.625 |
| independent:lookup@0.3 | yes | 14.460 | 0.006 | 6.753 | 0.310 | 0.643 | 13.362 | - | 1.555 | 0.625 |
| independent:lookup@0.5 | yes | 14.460 | 0.006 | 6.753 | 0.310 | 0.643 | 13.362 | - | 1.555 | 0.625 |
| independent:lookup@0.75 | yes | 14.504 | 0.006 | 6.742 | 0.296 | 0.645 | 12.761 | - | 1.560 | 0.628 |
| independent:lookup@1 | yes | 14.504 | 0.006 | 6.742 | 0.296 | 0.645 | 12.761 | - | 1.560 | 0.628 |
| independent:lookup@1.5 | yes | 14.504 | 0.006 | 6.737 | 0.294 | 0.645 | 12.671 | - | 1.560 | 0.629 |
| independent:lookup@2 | yes | 14.504 | 0.006 | 6.737 | 0.294 | 0.645 | 12.671 | - | 1.560 | 0.629 |
| independent:lookup@3 | yes | 14.504 | 0.006 | 6.737 | 0.294 | 0.645 | 12.671 | - | 1.560 | 0.629 |
| independent:lookup@-2 | yes | 4.912 | 0.039 | 3.864 | 4.339 | 0.522 | 63.934 | 0.887 | 0.000 | 0.000 |
| independent:lookup@-1 | yes | 14.352 | 0.021 | 7.006 | 0.607 | 0.593 | 26.146 | 0.883 | 0.726 | 0.263 |
| independent:lookup@-0.5 | yes | 14.610 | 0.007 | 6.979 | 0.413 | 0.631 | 18.096 | 0.962 | 1.290 | 0.508 |
| independent:lookup@-0.25 | yes | 14.379 | 0.006 | 6.769 | 0.325 | 0.643 | 13.957 | 0.989 | 1.552 | 0.624 |
| independent:predicted@0.1 | yes | 15.357 | 0.006 | 6.908 | 0.288 | 0.627 | 13.272 | 0.870 | 1.299 | 0.516 |
| independent:predicted@0.2 | yes | 15.381 | 0.006 | 6.906 | 0.285 | 0.627 | 13.122 | 0.968 | 1.299 | 0.517 |
| independent:predicted@0.3 | yes | 15.420 | 0.006 | 6.905 | 0.281 | 0.628 | 12.972 | 0.948 | 1.301 | 0.520 |
| independent:predicted@0.5 | yes | 15.455 | 0.006 | 6.907 | 0.278 | 0.629 | 12.882 | 1.000 | 1.300 | 0.520 |
| independent:predicted@0.75 | yes | 15.456 | 0.006 | 6.907 | 0.274 | 0.629 | 12.702 | - | 1.300 | 0.520 |
| independent:predicted@1 | yes | 15.456 | 0.006 | 6.907 | 0.274 | 0.629 | 12.702 | - | 1.300 | 0.520 |
| independent:predicted@1.5 | yes | 15.456 | 0.006 | 6.907 | 0.274 | 0.629 | 12.702 | - | 1.300 | 0.520 |
| independent:predicted@2 | yes | 15.466 | 0.006 | 6.905 | 0.274 | 0.629 | 12.672 | - | 1.302 | 0.520 |
| independent:predicted@3 | yes | 15.466 | 0.006 | 6.905 | 0.274 | 0.629 | 12.672 | - | 1.302 | 0.520 |
| independent:predicted@-2 | yes | 5.181 | 0.063 | 3.981 | 4.169 | 0.533 | 64.734 | 0.888 | 0.108 | 0.004 |
| independent:predicted@-1 | yes | 14.785 | 0.037 | 7.067 | 0.616 | 0.594 | 27.259 | 0.911 | 0.786 | 0.274 |
| independent:predicted@-0.5 | yes | 15.215 | 0.011 | 7.001 | 0.380 | 0.622 | 17.319 | 0.918 | 1.231 | 0.480 |
| independent:predicted@-0.25 | yes | 15.419 | 0.007 | 6.997 | 0.323 | 0.625 | 14.945 | 0.877 | 1.272 | 0.502 |
| independent:predicted_sum+low | yes | 17.908 | 0.011 | 7.335 | 0.778 | 0.607 | 41.705 | 0.743 | 0.717 | 0.289 |
| independent:predicted_sum@0.1+low | yes | 17.878 | 0.011 | 7.300 | 0.774 | 0.607 | 41.445 | 0.808 | 0.720 | 0.291 |
| independent:predicted_sum@0.2+low | yes | 17.886 | 0.011 | 7.295 | 0.772 | 0.608 | 41.336 | 0.955 | 0.719 | 0.290 |
| independent:predicted_sum@0.3+low | yes | 17.902 | 0.011 | 7.292 | 0.770 | 0.608 | 41.237 | 0.931 | 0.719 | 0.292 |
| independent:predicted_sum@0.5+low | yes | 17.918 | 0.011 | 7.292 | 0.768 | 0.608 | 41.181 | 1.000 | 0.719 | 0.292 |
| independent:predicted_sum@0.75+low | yes | 17.919 | 0.011 | 7.292 | 0.765 | 0.608 | 41.047 | - | 0.719 | 0.292 |
| independent:predicted_sum@1+low | yes | 17.920 | 0.011 | 7.292 | 0.765 | 0.608 | 41.044 | - | 0.719 | 0.292 |
| independent:predicted_sum@1.5+low | yes | 17.920 | 0.011 | 7.292 | 0.765 | 0.608 | 41.044 | - | 0.719 | 0.292 |
| independent:predicted_sum@2+low | yes | 17.927 | 0.011 | 7.291 | 0.765 | 0.608 | 41.031 | - | 0.721 | 0.292 |
| independent:predicted_sum@3+low | yes | 17.927 | 0.011 | 7.291 | 0.765 | 0.608 | 41.031 | - | 0.721 | 0.292 |
| independent:predicted_sum@-2+low | yes | 6.524 | 0.065 | 4.500 | 4.776 | 0.545 | 93.439 | 0.889 | 0.101 | 0.003 |
| independent:predicted_sum@-1+low | yes | 17.667 | 0.041 | 7.513 | 1.011 | 0.587 | 53.552 | 0.894 | 0.447 | 0.150 |
| independent:predicted_sum@-0.5+low | yes | 17.863 | 0.016 | 7.360 | 0.832 | 0.606 | 44.510 | 0.892 | 0.709 | 0.275 |
| independent:predicted_sum@-0.25+low | yes | 17.931 | 0.011 | 7.358 | 0.796 | 0.607 | 42.723 | 0.833 | 0.728 | 0.290 |
| joint:lookup@0.1 | yes | 16.823 | 0.034 | 7.300 | 0.449 | 0.562 | 22.434 | 0.182 | 2.654 | 0.056 |
| joint:lookup@0.2 | yes | 16.823 | 0.034 | 7.300 | 0.449 | 0.562 | 22.434 | 0.182 | 2.654 | 0.056 |
| joint:lookup@0.3 | yes | 16.823 | 0.034 | 7.300 | 0.449 | 0.562 | 22.443 | 0.179 | 2.656 | 0.056 |
| joint:lookup@0.5 | yes | 16.823 | 0.034 | 7.300 | 0.449 | 0.562 | 22.443 | 0.179 | 2.656 | 0.056 |
| joint:lookup@0.75 | yes | 16.892 | 0.034 | 7.292 | 0.437 | 0.563 | 21.859 | 0.068 | 2.662 | 0.057 |
| joint:lookup@1 | yes | 16.892 | 0.034 | 7.292 | 0.437 | 0.563 | 21.859 | 0.068 | 2.662 | 0.057 |
| joint:lookup@1.5 | yes | 16.891 | 0.034 | 7.285 | 0.435 | 0.563 | 21.788 | 0.044 | 2.668 | 0.057 |
| joint:lookup@2 | yes | 16.891 | 0.034 | 7.285 | 0.435 | 0.563 | 21.788 | 0.044 | 2.668 | 0.057 |
| joint:lookup@3 | yes | 16.891 | 0.034 | 7.285 | 0.435 | 0.563 | 21.788 | 0.044 | 2.668 | 0.057 |
| joint:lookup@-2 | yes | 5.133 | 0.040 | 3.989 | 4.166 | 0.525 | 64.101 | 0.887 | 0.008 | 0.000 |
| joint:lookup@-1 | yes | 15.235 | 0.022 | 7.212 | 0.663 | 0.555 | 30.257 | 0.725 | 1.276 | 0.020 |
| joint:lookup@-0.5 | yes | 16.418 | 0.036 | 7.415 | 0.515 | 0.561 | 25.353 | 0.500 | 2.131 | 0.043 |
| joint:lookup@-0.25 | yes | 16.717 | 0.034 | 7.318 | 0.461 | 0.562 | 22.969 | 0.250 | 2.647 | 0.057 |
| joint:predicted@0.1 | yes | 17.262 | 0.008 | 7.336 | 0.409 | 0.553 | 21.124 | 0.167 | 2.651 | 0.045 |
| joint:predicted@0.2 | yes | 17.284 | 0.008 | 7.332 | 0.406 | 0.553 | 20.992 | 0.146 | 2.657 | 0.045 |
| joint:predicted@0.3 | yes | 17.331 | 0.008 | 7.333 | 0.404 | 0.554 | 20.899 | 0.119 | 2.664 | 0.045 |
| joint:predicted@0.5 | yes | 17.366 | 0.008 | 7.334 | 0.401 | 0.554 | 20.818 | 0.106 | 2.661 | 0.045 |
| joint:predicted@0.75 | yes | 17.367 | 0.008 | 7.333 | 0.399 | 0.554 | 20.690 | 0.072 | 2.662 | 0.045 |
| joint:predicted@1 | yes | 17.367 | 0.008 | 7.333 | 0.399 | 0.554 | 20.684 | 0.070 | 2.662 | 0.045 |
| joint:predicted@1.5 | yes | 17.367 | 0.008 | 7.333 | 0.399 | 0.554 | 20.684 | 0.070 | 2.662 | 0.045 |
| joint:predicted@2 | yes | 17.381 | 0.008 | 7.332 | 0.398 | 0.554 | 20.655 | 0.067 | 2.667 | 0.045 |
| joint:predicted@3 | yes | 17.381 | 0.008 | 7.332 | 0.398 | 0.554 | 20.655 | 0.067 | 2.667 | 0.045 |
| joint:predicted@-2 | yes | 5.460 | 0.063 | 4.123 | 3.982 | 0.536 | 65.030 | 0.887 | 0.113 | 0.000 |
| joint:predicted@-1 | yes | 15.581 | 0.039 | 7.276 | 0.676 | 0.556 | 31.521 | 0.773 | 1.206 | 0.022 |
| joint:predicted@-0.5 | yes | 16.881 | 0.013 | 7.392 | 0.485 | 0.553 | 24.543 | 0.480 | 2.410 | 0.040 |
| joint:predicted@-0.25 | yes | 17.244 | 0.012 | 7.418 | 0.438 | 0.555 | 22.607 | 0.342 | 2.539 | 0.042 |
| joint:predicted_sum+low | yes | 18.820 | 0.012 | 7.546 | 0.833 | 0.558 | 46.905 | 0.187 | 1.693 | 0.005 |
| joint:predicted_sum@0.1+low | yes | 18.794 | 0.012 | 7.511 | 0.830 | 0.557 | 46.678 | 0.151 | 1.701 | 0.005 |
| joint:predicted_sum@0.2+low | yes | 18.804 | 0.012 | 7.506 | 0.827 | 0.557 | 46.567 | 0.133 | 1.701 | 0.005 |
| joint:predicted_sum@0.3+low | yes | 18.825 | 0.012 | 7.504 | 0.825 | 0.558 | 46.497 | 0.108 | 1.708 | 0.005 |
| joint:predicted_sum@0.5+low | yes | 18.842 | 0.012 | 7.504 | 0.824 | 0.557 | 46.443 | 0.100 | 1.711 | 0.005 |
| joint:predicted_sum@0.75+low | yes | 18.842 | 0.012 | 7.503 | 0.822 | 0.558 | 46.338 | 0.065 | 1.710 | 0.005 |
| joint:predicted_sum@1+low | yes | 18.844 | 0.012 | 7.503 | 0.822 | 0.558 | 46.331 | 0.063 | 1.710 | 0.005 |
| joint:predicted_sum@1.5+low | yes | 18.844 | 0.012 | 7.503 | 0.822 | 0.558 | 46.331 | 0.063 | 1.710 | 0.005 |
| joint:predicted_sum@2+low | yes | 18.851 | 0.012 | 7.503 | 0.821 | 0.558 | 46.318 | 0.062 | 1.713 | 0.005 |
| joint:predicted_sum@3+low | yes | 18.851 | 0.012 | 7.503 | 0.821 | 0.558 | 46.318 | 0.062 | 1.713 | 0.005 |
| joint:predicted_sum@-2+low | yes | 6.807 | 0.066 | 4.627 | 4.596 | 0.548 | 93.732 | 0.888 | 0.107 | 0.000 |
| joint:predicted_sum@-1+low | yes | 18.076 | 0.042 | 7.615 | 1.043 | 0.562 | 56.528 | 0.766 | 0.698 | 0.002 |
| joint:predicted_sum@-0.5+low | yes | 18.738 | 0.016 | 7.558 | 0.881 | 0.559 | 49.446 | 0.453 | 1.573 | 0.004 |
| joint:predicted_sum@-0.25+low | yes | 18.877 | 0.015 | 7.577 | 0.849 | 0.559 | 47.961 | 0.323 | 1.662 | 0.004 |
| independent:allowed_burn | yes | 11.147 | 0.005 | 6.011 | 0.215 | 0.711 | 7.195 | 0.951 | 2.688 | 1.040 |
| independent:allowed_burn_own | yes | 11.254 | 0.005 | 6.048 | 0.357 | 0.719 | 12.017 | 0.928 | 2.769 | 1.064 |
| independent:lookup_burn | yes | 14.083 | 0.006 | 6.665 | 0.132 | 0.613 | 5.603 | 0.993 | 1.277 | 0.516 |
| independent:lookup_burn_own | yes | 14.255 | 0.006 | 6.697 | 0.208 | 0.619 | 8.880 | 0.980 | 1.326 | 0.535 |
| independent:predicted_burn | yes | 15.093 | 0.007 | 6.847 | 0.130 | 0.597 | 5.905 | 0.798 | 0.994 | 0.408 |
| independent:predicted_burn_own | yes | 15.255 | 0.007 | 6.877 | 0.197 | 0.605 | 9.010 | 0.777 | 1.064 | 0.431 |
| independent:lookup_burn+low | yes | 15.854 | 0.010 | 6.970 | 0.876 | 0.636 | 41.376 | - | 1.280 | 0.516 |
| independent:lookup_burn_own+low | yes | 15.791 | 0.010 | 6.958 | 0.883 | 0.637 | 41.515 | 0.979 | 1.306 | 0.526 |
| independent:predicted_burn+low | yes | 16.860 | 0.011 | 7.130 | 0.820 | 0.621 | 41.394 | 0.793 | 1.002 | 0.407 |
| independent:predicted_burn_own+low | yes | 16.804 | 0.011 | 7.119 | 0.825 | 0.621 | 41.513 | 0.784 | 1.033 | 0.416 |
| joint:allowed_burn | yes | 14.623 | 0.062 | 7.030 | 0.343 | 0.574 | 15.015 | 0.530 | 5.168 | 0.143 |
| joint:allowed_burn_own | yes | 14.792 | 0.061 | 7.072 | 0.484 | 0.576 | 21.434 | 0.474 | 5.264 | 0.144 |
| joint:lookup_burn | yes | 16.070 | 0.034 | 7.184 | 0.194 | 0.548 | 9.306 | 0.259 | 2.248 | 0.053 |
| joint:lookup_burn_own | yes | 16.274 | 0.035 | 7.222 | 0.303 | 0.552 | 14.659 | 0.234 | 2.319 | 0.054 |
| joint:predicted_burn | yes | 16.636 | 0.009 | 7.231 | 0.183 | 0.541 | 9.130 | 0.269 | 2.257 | 0.041 |
| joint:predicted_burn_own | yes | 16.842 | 0.009 | 7.275 | 0.278 | 0.543 | 14.013 | 0.226 | 2.319 | 0.042 |
| joint:lookup_burn+low | yes | 17.956 | 0.038 | 7.435 | 0.809 | 0.572 | 43.455 | 0.260 | 2.139 | 0.051 |
| joint:lookup_burn_own+low | yes | 17.923 | 0.038 | 7.432 | 0.849 | 0.573 | 45.485 | 0.234 | 2.176 | 0.052 |
| joint:predicted_burn+low | yes | 18.424 | 0.013 | 7.496 | 0.784 | 0.564 | 43.250 | 0.271 | 2.116 | 0.039 |
| joint:predicted_burn_own+low | yes | 18.394 | 0.013 | 7.494 | 0.817 | 0.564 | 44.953 | 0.232 | 2.141 | 0.040 |

## Headroom against each comparator (paired by seed on identical bundles)

Gate (provisional, PLAN.md Stage 1): GO if the best rule's gain, with the frozen guard holding, is at least 2 x the frozen minimum (E1 0.5, depth 0.5, P1 0.03, cost per engaged 5% of the comparator).

### against best_fixed (fixed low_network)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 18.683 | 0.500 | rotating.cheap.provide:tech | +1.287 [1.019, 1.554] | joint:predicted_sum@-0.25+low | +0.195 [0.121, 0.268] | **GO** |
| P1 | 0.011 | 0.030 | rotating.cheap.provide:tech | +0.128 [0.120, 0.137] | joint:predicted_sum@-1+low | +0.031 [0.027, 0.035] | **GO** |
| depth | 7.438 | 0.500 | rotating.cheap.provide:tech | +1.017 [0.961, 1.072] | joint:predicted_sum@-1+low | +0.177 [0.153, 0.202] | **GO** |
| cost_per_engaged | 0.734 | 0.037 | rotating.ordinary.provide:predicted_sum | -0.361 [-0.365, -0.357] | rotating.ordinary.provide:predicted_sum | -0.361 [-0.365, -0.357] | **GO** |

Rules better than best_fixed on every metric by at least its minimum: rotating.cheap.provide:tech, joint:tech, rotating.ordinary.provide:tech, priority.ordinary.provide:tech

### against best_deployable (joint:predicted_sum@-0.25+low)

| Metric | Comparator level | Minimum | Best rule (any information) | Gain | Best deployable rule | Gain | Gate |
|---|---|---|---|---|---|---|---|
| E1 | 18.877 | 0.500 | rotating.cheap.provide:tech | +1.092 [0.833, 1.351] | joint:predicted_sum@2+low | -0.027 [-0.082, 0.028] | **GO** |
| P1 | 0.015 | 0.030 | rotating.cheap.provide:tech | +0.124 [0.115, 0.133] | joint:predicted_sum@-1+low | +0.027 [0.023, 0.030] | **GO** |
| depth | 7.577 | 0.500 | rotating.cheap.provide:tech | +0.877 [0.819, 0.936] | joint:predicted_sum@-1+low | +0.038 [0.014, 0.062] | **NO-GO** |
| cost_per_engaged | 0.849 | 0.042 | rotating.cheap.provide:tech | -0.241 [-0.249, -0.234] | fixed low_network | -0.115 [-0.118, -0.112] | **GO** |

Rules better than best_deployable on every metric by at least its minimum: rotating.cheap.provide:tech, joint:tech, rotating.ordinary.provide:tech, priority.ordinary.provide:tech

## Value of information and of coordination (paired contrasts, mean of fold means)

| Contrast | E1 | P1 | depth | cost_per_engaged |
|---|---|---|---|---|
| independent:lookup - independent:allowed | +3.589 [3.445, 3.733] | +0.001 [0.000, 0.002] | +0.820 [0.776, 0.865] | -0.297 [-0.302, -0.292] |
| independent:tech - independent:lookup | -2.484 [-2.675, -2.293] | +0.008 [0.006, 0.011] | -0.313 [-0.366, -0.259] | +0.263 [0.256, 0.271] |
| independent:lookup_burn - independent:lookup | -0.297 [-0.398, -0.197] | +0.000 [-0.000, 0.001] | -0.104 [-0.127, -0.081] | -0.189 [-0.193, -0.185] |
| independent:predicted - independent:lookup | +1.012 [0.901, 1.124] | +0.001 [0.001, 0.002] | +0.176 [0.143, 0.208] | -0.027 [-0.030, -0.024] |
| independent:tech - independent:predicted | -3.496 [-3.664, -3.328] | +0.007 [0.004, 0.009] | -0.488 [-0.534, -0.442] | +0.291 [0.284, 0.297] |
| independent:predicted_burn - independent:lookup_burn | +1.010 [0.914, 1.106] | +0.001 [0.001, 0.002] | +0.182 [0.154, 0.210] | -0.002 [-0.002, -0.002] |
| independent:predicted_burn+low - independent:lookup_burn+low | +1.006 [0.892, 1.121] | +0.002 [0.000, 0.003] | +0.161 [0.130, 0.191] | -0.056 [-0.064, -0.049] |
| independent:tech - independent:allowed | +1.105 [1.000, 1.211] | +0.009 [0.007, 0.012] | +0.507 [0.470, 0.544] | -0.033 [-0.039, -0.027] |
| independent:allowed_burn - independent:allowed | +0.356 [0.240, 0.472] | +0.000 [-0.000, 0.001] | +0.062 [0.033, 0.090] | -0.403 [-0.409, -0.396] |
| joint:lookup - joint:allowed | +1.894 [1.760, 2.028] | -0.025 [-0.029, -0.021] | +0.228 [0.184, 0.272] | -0.310 [-0.316, -0.303] |
| joint:tech - joint:lookup | +3.245 [2.957, 3.533] | +0.105 [0.097, 0.113] | +1.136 [1.076, 1.196] | +0.149 [0.141, 0.157] |
| joint:lookup_burn - joint:lookup | -0.654 [-0.734, -0.575] | +0.000 [-0.001, 0.001] | -0.134 [-0.153, -0.115] | -0.265 [-0.270, -0.259] |
| joint:predicted - joint:lookup | +0.561 [0.455, 0.667] | -0.026 [-0.028, -0.024] | +0.054 [0.032, 0.077] | -0.045 [-0.048, -0.042] |
| joint:tech - joint:predicted | +2.684 [2.387, 2.981] | +0.131 [0.122, 0.139] | +1.082 [1.022, 1.141] | +0.194 [0.187, 0.202] |
| joint:predicted_burn - joint:lookup_burn | +0.565 [0.473, 0.658] | -0.025 [-0.027, -0.023] | +0.047 [0.024, 0.069] | -0.011 [-0.012, -0.009] |
| joint:predicted_burn+low - joint:lookup_burn+low | +0.468 [0.388, 0.548] | -0.025 [-0.027, -0.022] | +0.061 [0.042, 0.080] | -0.025 [-0.029, -0.022] |
| joint:tech - joint:allowed | +5.139 [4.842, 5.436] | +0.080 [0.071, 0.090] | +1.364 [1.295, 1.433] | -0.160 [-0.170, -0.150] |
| joint:allowed_burn - joint:allowed | -0.208 [-0.299, -0.117] | +0.002 [0.000, 0.005] | -0.061 [-0.081, -0.041] | -0.425 [-0.434, -0.416] |
| joint:allowed - independent:allowed | +4.040 [3.925, 4.155] | +0.054 [0.051, 0.058] | +1.141 [1.100, 1.183] | +0.150 [0.144, 0.155] |
| joint:allowed_burn - independent:allowed_burn | +3.476 [3.347, 3.605] | +0.057 [0.052, 0.061] | +1.019 [0.967, 1.071] | +0.127 [0.124, 0.130] |
| joint:lookup - independent:lookup | +2.344 [2.222, 2.467] | +0.029 [0.026, 0.031] | +0.549 [0.521, 0.577] | +0.137 [0.134, 0.140] |
| joint:lookup_burn - independent:lookup_burn | +1.987 [1.868, 2.107] | +0.029 [0.026, 0.031] | +0.519 [0.494, 0.544] | +0.061 [0.059, 0.063] |
| joint:predicted - independent:predicted | +1.893 [1.779, 2.007] | +0.002 [0.000, 0.003] | +0.428 [0.401, 0.454] | +0.119 [0.116, 0.122] |
| joint:predicted_burn - independent:predicted_burn | +1.543 [1.455, 1.630] | +0.002 [0.001, 0.003] | +0.384 [0.362, 0.407] | +0.053 [0.051, 0.055] |
| joint:predicted_sum - independent:predicted_sum | +0.897 [0.838, 0.956] | +0.001 [0.000, 0.002] | +0.210 [0.196, 0.225] | +0.110 [0.108, 0.112] |
| joint:tech - independent:tech | +8.073 [7.824, 8.323] | +0.126 [0.118, 0.134] | +1.998 [1.948, 2.049] | +0.023 [0.017, 0.029] |
| joint:allowed_burn_own - independent:allowed_burn_own | +3.538 [3.399, 3.678] | +0.057 [0.053, 0.060] | +1.024 [0.975, 1.072] | +0.127 [0.123, 0.131] |
| joint:lookup_burn_own - independent:lookup_burn_own | +2.019 [1.906, 2.131] | +0.029 [0.026, 0.032] | +0.525 [0.498, 0.551] | +0.095 [0.092, 0.097] |
| joint:predicted_burn_own - independent:predicted_burn_own | +1.587 [1.499, 1.674] | +0.002 [0.001, 0.003] | +0.398 [0.373, 0.423] | +0.081 [0.079, 0.084] |

## Burn posterior (deployable, shared decoy logs): calibration under each rule

| Rule | Observations | Exposed share | Brier | Brier of the base rate | ECE |
|---|---|---|---|---|---|
| null | 760431 | 0.324 | 0.1375 | 0.2189 | 0.0035 |
| fixed low_network | 760366 | 0.515 | 0.0282 | 0.2498 | 0.0005 |
| fixed high_environment | 778328 | 0.421 | 0.1057 | 0.2438 | 0.0026 |
| fixed lure_credential | 758451 | 0.926 | 0.0288 | 0.0687 | 0.0005 |
| fixed lure_file | 758845 | 0.919 | 0.0308 | 0.0741 | 0.0005 |
| fixed high_persona | 766390 | 0.417 | 0.0957 | 0.2431 | 0.0030 |
| independent:allowed | 759090 | 0.677 | 0.0262 | 0.2186 | 0.0007 |
| rotating.ordinary.provide:allowed | 767461 | 0.544 | 0.0305 | 0.2481 | 0.0033 |
| rotating.cheap.none:allowed | 759090 | 0.677 | 0.0262 | 0.2186 | 0.0007 |
| rotating.cheap.provide:allowed | 767461 | 0.544 | 0.0305 | 0.2481 | 0.0033 |
| priority.ordinary.none:allowed | 759090 | 0.677 | 0.0262 | 0.2186 | 0.0007 |
| priority.ordinary.provide:allowed | 767461 | 0.544 | 0.0305 | 0.2481 | 0.0033 |
| priority.cheap.none:allowed | 759090 | 0.677 | 0.0262 | 0.2186 | 0.0007 |
| joint:allowed | 767461 | 0.544 | 0.0305 | 0.2481 | 0.0033 |
| independent:lookup | 759413 | 0.602 | 0.0267 | 0.2397 | 0.0008 |
| rotating.ordinary.provide:lookup | 761270 | 0.524 | 0.0293 | 0.2494 | 0.0015 |
| rotating.cheap.none:lookup | 759413 | 0.602 | 0.0267 | 0.2397 | 0.0008 |
| rotating.cheap.provide:lookup | 761270 | 0.524 | 0.0293 | 0.2494 | 0.0015 |
| priority.ordinary.none:lookup | 759413 | 0.602 | 0.0267 | 0.2397 | 0.0008 |
| priority.ordinary.provide:lookup | 761270 | 0.524 | 0.0293 | 0.2494 | 0.0015 |
| priority.cheap.none:lookup | 759413 | 0.602 | 0.0267 | 0.2397 | 0.0008 |
| joint:lookup | 761270 | 0.524 | 0.0293 | 0.2494 | 0.0015 |
| independent:predicted | 759554 | 0.579 | 0.0267 | 0.2437 | 0.0007 |
| rotating.ordinary.provide:predicted | 760802 | 0.517 | 0.0286 | 0.2497 | 0.0012 |
| rotating.cheap.none:predicted | 759554 | 0.579 | 0.0267 | 0.2437 | 0.0007 |
| rotating.cheap.provide:predicted | 760802 | 0.517 | 0.0286 | 0.2497 | 0.0012 |
| priority.ordinary.none:predicted | 759554 | 0.579 | 0.0267 | 0.2437 | 0.0007 |
| priority.ordinary.provide:predicted | 760802 | 0.517 | 0.0286 | 0.2497 | 0.0012 |
| priority.cheap.none:predicted | 759554 | 0.579 | 0.0267 | 0.2437 | 0.0007 |
| joint:predicted | 760802 | 0.517 | 0.0286 | 0.2497 | 0.0012 |
| independent:predicted_sum | 759583 | 0.540 | 0.0278 | 0.2484 | 0.0006 |
| rotating.ordinary.provide:predicted_sum | 760470 | 0.506 | 0.0285 | 0.2500 | 0.0006 |
| rotating.cheap.none:predicted_sum | 759583 | 0.540 | 0.0278 | 0.2484 | 0.0006 |
| rotating.cheap.provide:predicted_sum | 760470 | 0.506 | 0.0285 | 0.2500 | 0.0006 |
| priority.ordinary.none:predicted_sum | 759583 | 0.540 | 0.0278 | 0.2484 | 0.0006 |
| priority.ordinary.provide:predicted_sum | 760470 | 0.506 | 0.0285 | 0.2500 | 0.0006 |
| priority.cheap.none:predicted_sum | 759583 | 0.540 | 0.0278 | 0.2484 | 0.0006 |
| joint:predicted_sum | 760470 | 0.506 | 0.0285 | 0.2500 | 0.0006 |
| independent:tech | 762591 | 0.726 | 0.0217 | 0.1989 | 0.0006 |
| rotating.ordinary.provide:tech | 791349 | 0.534 | 0.0258 | 0.2488 | 0.0047 |
| rotating.cheap.none:tech | 762591 | 0.726 | 0.0217 | 0.1989 | 0.0006 |
| rotating.cheap.provide:tech | 791393 | 0.534 | 0.0258 | 0.2488 | 0.0047 |
| priority.ordinary.none:tech | 762591 | 0.726 | 0.0217 | 0.1989 | 0.0006 |
| priority.ordinary.provide:tech | 791349 | 0.534 | 0.0258 | 0.2488 | 0.0047 |
| priority.cheap.none:tech | 762591 | 0.726 | 0.0217 | 0.1989 | 0.0006 |
| joint:tech | 791393 | 0.534 | 0.0258 | 0.2488 | 0.0047 |
| independent:lookup@0.1 | 759410 | 0.602 | 0.0265 | 0.2397 | 0.0007 |
| independent:lookup@0.2 | 759410 | 0.602 | 0.0265 | 0.2397 | 0.0007 |
| independent:lookup@0.3 | 759410 | 0.602 | 0.0265 | 0.2397 | 0.0007 |
| independent:lookup@0.5 | 759410 | 0.602 | 0.0265 | 0.2397 | 0.0007 |
| independent:lookup@0.75 | 759384 | 0.602 | 0.0264 | 0.2395 | 0.0008 |
| independent:lookup@1 | 759384 | 0.602 | 0.0264 | 0.2395 | 0.0008 |
| independent:lookup@1.5 | 759384 | 0.603 | 0.0264 | 0.2395 | 0.0008 |
| independent:lookup@2 | 759384 | 0.603 | 0.0264 | 0.2395 | 0.0008 |
| independent:lookup@3 | 759384 | 0.603 | 0.0264 | 0.2395 | 0.0008 |
| independent:lookup@-2 | 773495 | 0.481 | 0.0835 | 0.2496 | 0.0028 |
| independent:lookup@-1 | 765502 | 0.539 | 0.0310 | 0.2485 | 0.0006 |
| independent:lookup@-0.5 | 762069 | 0.577 | 0.0282 | 0.2441 | 0.0006 |
| independent:lookup@-0.25 | 759413 | 0.602 | 0.0267 | 0.2397 | 0.0008 |
| independent:predicted@0.1 | 759437 | 0.580 | 0.0267 | 0.2437 | 0.0007 |
| independent:predicted@0.2 | 759437 | 0.579 | 0.0267 | 0.2437 | 0.0007 |
| independent:predicted@0.3 | 759416 | 0.579 | 0.0266 | 0.2437 | 0.0007 |
| independent:predicted@0.5 | 759391 | 0.580 | 0.0267 | 0.2437 | 0.0007 |
| independent:predicted@0.75 | 759391 | 0.580 | 0.0267 | 0.2437 | 0.0007 |
| independent:predicted@1 | 759391 | 0.580 | 0.0267 | 0.2437 | 0.0007 |
| independent:predicted@1.5 | 759391 | 0.580 | 0.0267 | 0.2437 | 0.0007 |
| independent:predicted@2 | 759394 | 0.579 | 0.0267 | 0.2437 | 0.0007 |
| independent:predicted@3 | 759394 | 0.579 | 0.0267 | 0.2437 | 0.0007 |
| independent:predicted@-2 | 784206 | 0.470 | 0.0834 | 0.2491 | 0.0013 |
| independent:predicted@-1 | 769227 | 0.538 | 0.0308 | 0.2486 | 0.0005 |
| independent:predicted@-0.5 | 759894 | 0.572 | 0.0274 | 0.2448 | 0.0007 |
| independent:predicted@-0.25 | 759541 | 0.576 | 0.0268 | 0.2442 | 0.0008 |
| independent:predicted_sum+low | 760090 | 0.548 | 0.0262 | 0.2477 | 0.0004 |
| independent:predicted_sum@0.1+low | 760027 | 0.548 | 0.0262 | 0.2477 | 0.0004 |
| independent:predicted_sum@0.2+low | 760002 | 0.548 | 0.0262 | 0.2477 | 0.0004 |
| independent:predicted_sum@0.3+low | 760002 | 0.548 | 0.0262 | 0.2477 | 0.0004 |
| independent:predicted_sum@0.5+low | 760005 | 0.547 | 0.0262 | 0.2478 | 0.0004 |
| independent:predicted_sum@0.75+low | 760005 | 0.547 | 0.0262 | 0.2478 | 0.0004 |
| independent:predicted_sum@1+low | 760005 | 0.547 | 0.0262 | 0.2478 | 0.0004 |
| independent:predicted_sum@1.5+low | 760005 | 0.547 | 0.0262 | 0.2478 | 0.0004 |
| independent:predicted_sum@2+low | 760005 | 0.547 | 0.0262 | 0.2478 | 0.0004 |
| independent:predicted_sum@3+low | 760005 | 0.547 | 0.0262 | 0.2478 | 0.0004 |
| independent:predicted_sum@-2+low | 783570 | 0.482 | 0.0663 | 0.2497 | 0.0007 |
| independent:predicted_sum@-1+low | 770274 | 0.525 | 0.0284 | 0.2494 | 0.0004 |
| independent:predicted_sum@-0.5+low | 760513 | 0.546 | 0.0266 | 0.2479 | 0.0004 |
| independent:predicted_sum@-0.25+low | 760206 | 0.547 | 0.0262 | 0.2478 | 0.0004 |
| joint:lookup@0.1 | 761267 | 0.523 | 0.0292 | 0.2494 | 0.0014 |
| joint:lookup@0.2 | 761267 | 0.523 | 0.0292 | 0.2494 | 0.0014 |
| joint:lookup@0.3 | 761267 | 0.523 | 0.0292 | 0.2494 | 0.0014 |
| joint:lookup@0.5 | 761267 | 0.523 | 0.0292 | 0.2494 | 0.0014 |
| joint:lookup@0.75 | 761236 | 0.524 | 0.0291 | 0.2494 | 0.0014 |
| joint:lookup@1 | 761236 | 0.524 | 0.0291 | 0.2494 | 0.0014 |
| joint:lookup@1.5 | 761236 | 0.524 | 0.0291 | 0.2494 | 0.0014 |
| joint:lookup@2 | 761236 | 0.524 | 0.0291 | 0.2494 | 0.0014 |
| joint:lookup@3 | 761236 | 0.524 | 0.0291 | 0.2494 | 0.0014 |
| joint:lookup@-2 | 773825 | 0.483 | 0.0812 | 0.2497 | 0.0031 |
| joint:lookup@-1 | 766206 | 0.507 | 0.0321 | 0.2500 | 0.0013 |
| joint:lookup@-0.5 | 764494 | 0.515 | 0.0300 | 0.2498 | 0.0013 |
| joint:lookup@-0.25 | 761270 | 0.524 | 0.0293 | 0.2494 | 0.0015 |
| joint:predicted@0.1 | 760676 | 0.517 | 0.0286 | 0.2497 | 0.0012 |
| joint:predicted@0.2 | 760667 | 0.517 | 0.0286 | 0.2497 | 0.0012 |
| joint:predicted@0.3 | 760638 | 0.517 | 0.0286 | 0.2497 | 0.0012 |
| joint:predicted@0.5 | 760613 | 0.517 | 0.0286 | 0.2497 | 0.0012 |
| joint:predicted@0.75 | 760613 | 0.517 | 0.0286 | 0.2497 | 0.0012 |
| joint:predicted@1 | 760613 | 0.517 | 0.0286 | 0.2497 | 0.0012 |
| joint:predicted@1.5 | 760613 | 0.517 | 0.0286 | 0.2497 | 0.0012 |
| joint:predicted@2 | 760616 | 0.517 | 0.0286 | 0.2497 | 0.0012 |
| joint:predicted@3 | 760616 | 0.517 | 0.0286 | 0.2497 | 0.0012 |
| joint:predicted@-2 | 785581 | 0.471 | 0.0811 | 0.2491 | 0.0016 |
| joint:predicted@-1 | 773183 | 0.505 | 0.0321 | 0.2500 | 0.0011 |
| joint:predicted@-0.5 | 762359 | 0.516 | 0.0292 | 0.2497 | 0.0014 |
| joint:predicted@-0.25 | 762029 | 0.516 | 0.0288 | 0.2497 | 0.0013 |
| joint:predicted_sum+low | 760915 | 0.517 | 0.0270 | 0.2497 | 0.0004 |
| joint:predicted_sum@0.1+low | 760847 | 0.517 | 0.0270 | 0.2497 | 0.0004 |
| joint:predicted_sum@0.2+low | 760816 | 0.517 | 0.0270 | 0.2497 | 0.0004 |
| joint:predicted_sum@0.3+low | 760816 | 0.516 | 0.0270 | 0.2497 | 0.0004 |
| joint:predicted_sum@0.5+low | 760819 | 0.516 | 0.0270 | 0.2497 | 0.0004 |
| joint:predicted_sum@0.75+low | 760816 | 0.516 | 0.0270 | 0.2497 | 0.0004 |
| joint:predicted_sum@1+low | 760816 | 0.516 | 0.0270 | 0.2497 | 0.0004 |
| joint:predicted_sum@1.5+low | 760816 | 0.516 | 0.0270 | 0.2497 | 0.0004 |
| joint:predicted_sum@2+low | 760816 | 0.516 | 0.0270 | 0.2497 | 0.0004 |
| joint:predicted_sum@3+low | 760816 | 0.516 | 0.0270 | 0.2497 | 0.0004 |
| joint:predicted_sum@-2+low | 785048 | 0.482 | 0.0648 | 0.2497 | 0.0009 |
| joint:predicted_sum@-1+low | 773541 | 0.509 | 0.0290 | 0.2499 | 0.0004 |
| joint:predicted_sum@-0.5+low | 762683 | 0.517 | 0.0273 | 0.2497 | 0.0006 |
| joint:predicted_sum@-0.25+low | 762301 | 0.516 | 0.0270 | 0.2498 | 0.0004 |
| independent:allowed_burn | 759159 | 0.638 | 0.0506 | 0.2310 | 0.0013 |
| independent:allowed_burn_own | 759186 | 0.645 | 0.0403 | 0.2290 | 0.0012 |
| independent:lookup_burn | 759454 | 0.574 | 0.0501 | 0.2446 | 0.0014 |
| independent:lookup_burn_own | 759475 | 0.579 | 0.0409 | 0.2438 | 0.0012 |
| independent:predicted_burn | 759594 | 0.552 | 0.0497 | 0.2473 | 0.0015 |
| independent:predicted_burn_own | 759613 | 0.557 | 0.0404 | 0.2467 | 0.0010 |
| independent:lookup_burn+low | 759906 | 0.593 | 0.0258 | 0.2414 | 0.0006 |
| independent:lookup_burn_own+low | 759906 | 0.595 | 0.0256 | 0.2411 | 0.0006 |
| independent:predicted_burn+low | 760062 | 0.572 | 0.0260 | 0.2448 | 0.0004 |
| independent:predicted_burn_own+low | 760065 | 0.574 | 0.0258 | 0.2446 | 0.0004 |
| joint:allowed_burn | 767887 | 0.527 | 0.0506 | 0.2493 | 0.0054 |
| joint:allowed_burn_own | 767734 | 0.530 | 0.0414 | 0.2491 | 0.0050 |
| joint:lookup_burn | 761362 | 0.511 | 0.0492 | 0.2499 | 0.0027 |
| joint:lookup_burn_own | 761374 | 0.514 | 0.0402 | 0.2498 | 0.0025 |
| joint:predicted_burn | 760631 | 0.504 | 0.0482 | 0.2500 | 0.0024 |
| joint:predicted_burn_own | 760750 | 0.506 | 0.0395 | 0.2500 | 0.0018 |
| joint:lookup_burn+low | 761812 | 0.532 | 0.0277 | 0.2490 | 0.0013 |
| joint:lookup_burn_own+low | 761816 | 0.533 | 0.0277 | 0.2489 | 0.0014 |
| joint:predicted_burn+low | 761037 | 0.526 | 0.0274 | 0.2493 | 0.0012 |
| joint:predicted_burn_own+low | 761069 | 0.526 | 0.0273 | 0.2493 | 0.0012 |

## Goal commands of eligible attacks (in the target zone, as recorded)

| Rule | engaged | missed_unexposed | missed_exposed | redirected_away |
|---|---|---|---|---|
| null | 205 | 3889 | 2900 | 0 |
| fixed low_network | 263 | 2369 | 4395 | 0 |
| fixed high_environment | 2377 | 2535 | 3797 | 0 |
| fixed lure_credential | 42 | 357 | 6464 | 0 |
| fixed lure_file | 98 | 897 | 5902 | 0 |
| fixed high_persona | 684 | 3075 | 3664 | 0 |
| independent:allowed | 131 | 1281 | 5527 | 0 |
| rotating.ordinary.provide:allowed | 634 | 1933 | 4506 | 315 |
| rotating.cheap.none:allowed | 131 | 1281 | 5527 | 0 |
| rotating.cheap.provide:allowed | 634 | 1933 | 4506 | 315 |
| priority.ordinary.none:allowed | 131 | 1281 | 5527 | 0 |
| priority.ordinary.provide:allowed | 634 | 1933 | 4506 | 315 |
| priority.cheap.none:allowed | 131 | 1281 | 5527 | 0 |
| joint:allowed | 634 | 1933 | 4506 | 315 |
| independent:lookup | 167 | 1836 | 4966 | 0 |
| rotating.ordinary.provide:lookup | 200 | 2248 | 4367 | 201 |
| rotating.cheap.none:lookup | 167 | 1836 | 4966 | 0 |
| rotating.cheap.provide:lookup | 200 | 2248 | 4367 | 201 |
| priority.ordinary.none:lookup | 167 | 1836 | 4966 | 0 |
| priority.ordinary.provide:lookup | 200 | 2248 | 4367 | 201 |
| priority.cheap.none:lookup | 167 | 1836 | 4966 | 0 |
| joint:lookup | 200 | 2248 | 4367 | 201 |
| independent:predicted | 185 | 1942 | 4850 | 0 |
| rotating.ordinary.provide:predicted | 255 | 2448 | 4332 | 76 |
| rotating.cheap.none:predicted | 185 | 1942 | 4850 | 0 |
| rotating.cheap.provide:predicted | 255 | 2448 | 4332 | 76 |
| priority.ordinary.none:predicted | 185 | 1942 | 4850 | 0 |
| priority.ordinary.provide:predicted | 255 | 2448 | 4332 | 76 |
| priority.cheap.none:predicted | 185 | 1942 | 4850 | 0 |
| joint:predicted | 255 | 2448 | 4332 | 76 |
| independent:predicted_sum | 192 | 2053 | 4738 | 0 |
| rotating.ordinary.provide:predicted_sum | 246 | 2506 | 4278 | 52 |
| rotating.cheap.none:predicted_sum | 192 | 2053 | 4738 | 0 |
| rotating.cheap.provide:predicted_sum | 246 | 2506 | 4278 | 52 |
| priority.ordinary.none:predicted_sum | 192 | 2053 | 4738 | 0 |
| priority.ordinary.provide:predicted_sum | 246 | 2506 | 4278 | 52 |
| priority.cheap.none:predicted_sum | 192 | 2053 | 4738 | 0 |
| joint:predicted_sum | 246 | 2506 | 4278 | 52 |
| independent:tech | 663 | 596 | 6148 | 23 |
| rotating.ordinary.provide:tech | 2346 | 1213 | 4658 | 862 |
| rotating.cheap.none:tech | 663 | 596 | 6148 | 23 |
| rotating.cheap.provide:tech | 2349 | 1212 | 4658 | 863 |
| priority.ordinary.none:tech | 663 | 596 | 6148 | 23 |
| priority.ordinary.provide:tech | 2346 | 1213 | 4658 | 862 |
| priority.cheap.none:tech | 663 | 596 | 6148 | 23 |
| joint:tech | 2349 | 1212 | 4658 | 863 |
| independent:lookup@0.1 | 166 | 1834 | 4968 | 0 |
| independent:lookup@0.2 | 166 | 1834 | 4968 | 0 |
| independent:lookup@0.3 | 166 | 1834 | 4968 | 0 |
| independent:lookup@0.5 | 166 | 1834 | 4968 | 0 |
| independent:lookup@0.75 | 163 | 1824 | 4978 | 0 |
| independent:lookup@1 | 163 | 1824 | 4978 | 0 |
| independent:lookup@1.5 | 163 | 1823 | 4979 | 0 |
| independent:lookup@2 | 163 | 1823 | 4979 | 0 |
| independent:lookup@3 | 163 | 1823 | 4979 | 0 |
| independent:lookup@-2 | 1717 | 2443 | 4126 | 0 |
| independent:lookup@-1 | 995 | 1963 | 4726 | 0 |
| independent:lookup@-0.5 | 319 | 1873 | 4920 | 0 |
| independent:lookup@-0.25 | 167 | 1836 | 4966 | 0 |
| independent:predicted@0.1 | 160 | 1945 | 4851 | 0 |
| independent:predicted@0.2 | 160 | 1945 | 4851 | 0 |
| independent:predicted@0.3 | 159 | 1940 | 4857 | 0 |
| independent:predicted@0.5 | 158 | 1940 | 4858 | 0 |
| independent:predicted@0.75 | 158 | 1940 | 4858 | 0 |
| independent:predicted@1 | 158 | 1940 | 4858 | 0 |
| independent:predicted@1.5 | 158 | 1940 | 4858 | 0 |
| independent:predicted@2 | 159 | 1940 | 4858 | 0 |
| independent:predicted@3 | 159 | 1940 | 4858 | 0 |
| independent:predicted@-2 | 2854 | 2160 | 4240 | 0 |
| independent:predicted@-1 | 1309 | 1866 | 4718 | 0 |
| independent:predicted@-0.5 | 251 | 1965 | 4798 | 0 |
| independent:predicted@-0.25 | 192 | 1966 | 4824 | 0 |
| independent:predicted_sum+low | 243 | 1952 | 4811 | 0 |
| independent:predicted_sum@0.1+low | 220 | 1951 | 4814 | 0 |
| independent:predicted_sum@0.2+low | 219 | 1951 | 4815 | 0 |
| independent:predicted_sum@0.3+low | 219 | 1947 | 4819 | 0 |
| independent:predicted_sum@0.5+low | 220 | 1948 | 4818 | 0 |
| independent:predicted_sum@0.75+low | 220 | 1948 | 4818 | 0 |
| independent:predicted_sum@1+low | 220 | 1948 | 4818 | 0 |
| independent:predicted_sum@1.5+low | 220 | 1948 | 4818 | 0 |
| independent:predicted_sum@2+low | 220 | 1948 | 4818 | 0 |
| independent:predicted_sum@3+low | 220 | 1948 | 4818 | 0 |
| independent:predicted_sum@-2+low | 2807 | 1998 | 4385 | 0 |
| independent:predicted_sum@-1+low | 1424 | 1839 | 4718 | 0 |
| independent:predicted_sum@-0.5+low | 328 | 1939 | 4794 | 0 |
| independent:predicted_sum@-0.25+low | 268 | 1952 | 4810 | 0 |
| joint:lookup@0.1 | 199 | 2245 | 4370 | 201 |
| joint:lookup@0.2 | 199 | 2245 | 4370 | 201 |
| joint:lookup@0.3 | 199 | 2245 | 4370 | 201 |
| joint:lookup@0.5 | 199 | 2245 | 4370 | 201 |
| joint:lookup@0.75 | 195 | 2238 | 4377 | 201 |
| joint:lookup@1 | 195 | 2238 | 4377 | 201 |
| joint:lookup@1.5 | 195 | 2237 | 4378 | 201 |
| joint:lookup@2 | 195 | 2237 | 4378 | 201 |
| joint:lookup@3 | 195 | 2237 | 4378 | 201 |
| joint:lookup@-2 | 1744 | 2413 | 4148 | 0 |
| joint:lookup@-1 | 1122 | 2343 | 4340 | 1 |
| joint:lookup@-0.5 | 420 | 2222 | 4379 | 219 |
| joint:lookup@-0.25 | 200 | 2248 | 4367 | 201 |
| joint:predicted@0.1 | 228 | 2455 | 4329 | 76 |
| joint:predicted@0.2 | 226 | 2455 | 4329 | 75 |
| joint:predicted@0.3 | 224 | 2455 | 4330 | 74 |
| joint:predicted@0.5 | 223 | 2451 | 4335 | 74 |
| joint:predicted@0.75 | 223 | 2450 | 4336 | 74 |
| joint:predicted@1 | 223 | 2450 | 4336 | 74 |
| joint:predicted@1.5 | 223 | 2450 | 4336 | 74 |
| joint:predicted@2 | 224 | 2450 | 4336 | 74 |
| joint:predicted@3 | 224 | 2450 | 4336 | 74 |
| joint:predicted@-2 | 3068 | 2122 | 4273 | 0 |
| joint:predicted@-1 | 1790 | 2198 | 4373 | 13 |
| joint:predicted@-0.5 | 536 | 2435 | 4318 | 55 |
| joint:predicted@-0.25 | 446 | 2419 | 4337 | 62 |
| joint:predicted_sum+low | 294 | 2347 | 4410 | 44 |
| joint:predicted_sum@0.1+low | 270 | 2352 | 4407 | 44 |
| joint:predicted_sum@0.2+low | 268 | 2353 | 4407 | 43 |
| joint:predicted_sum@0.3+low | 268 | 2353 | 4407 | 43 |
| joint:predicted_sum@0.5+low | 269 | 2353 | 4407 | 43 |
| joint:predicted_sum@0.75+low | 269 | 2352 | 4408 | 42 |
| joint:predicted_sum@1+low | 269 | 2352 | 4408 | 42 |
| joint:predicted_sum@1.5+low | 269 | 2352 | 4408 | 42 |
| joint:predicted_sum@2+low | 269 | 2352 | 4408 | 42 |
| joint:predicted_sum@3+low | 269 | 2352 | 4408 | 42 |
| joint:predicted_sum@-2+low | 3024 | 1954 | 4421 | 0 |
| joint:predicted_sum@-1+low | 1835 | 2061 | 4485 | 2 |
| joint:predicted_sum@-0.5+low | 586 | 2301 | 4428 | 32 |
| joint:predicted_sum@-0.25+low | 493 | 2314 | 4421 | 33 |
| independent:allowed_burn | 143 | 1445 | 5361 | 0 |
| independent:allowed_burn_own | 143 | 1395 | 5412 | 0 |
| independent:lookup_burn | 176 | 2007 | 4794 | 0 |
| independent:lookup_burn_own | 177 | 1954 | 4847 | 0 |
| independent:predicted_burn | 190 | 2134 | 4657 | 0 |
| independent:predicted_burn_own | 195 | 2063 | 4727 | 0 |
| independent:lookup_burn+low | 219 | 1797 | 4977 | 0 |
| independent:lookup_burn_own+low | 219 | 1788 | 4986 | 0 |
| independent:predicted_burn+low | 239 | 1919 | 4844 | 0 |
| independent:predicted_burn_own+low | 240 | 1910 | 4853 | 0 |
| joint:allowed_burn | 679 | 2038 | 4384 | 310 |
| joint:allowed_burn_own | 668 | 2019 | 4405 | 309 |
| joint:lookup_burn | 197 | 2330 | 4285 | 208 |
| joint:lookup_burn_own | 205 | 2307 | 4306 | 205 |
| joint:predicted_burn | 254 | 2531 | 4247 | 54 |
| joint:predicted_burn_own | 257 | 2514 | 4263 | 63 |
| joint:lookup_burn+low | 240 | 2107 | 4485 | 207 |
| joint:lookup_burn_own+low | 242 | 2104 | 4486 | 208 |
| joint:predicted_burn+low | 294 | 2308 | 4444 | 53 |
| joint:predicted_burn_own+low | 295 | 2307 | 4444 | 58 |

Encoder v3 weights used (sha256 of the arrays): CL1 `a8af1e3711b3`, CL4 `238a2952bd35`

## Run

- code identity: `0dfcc911d58477a2`
- jobs: 20, seconds per job (median): 381
- written 2026-12-26T21:06:03
