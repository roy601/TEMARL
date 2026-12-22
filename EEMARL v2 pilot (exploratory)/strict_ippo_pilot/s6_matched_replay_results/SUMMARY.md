# S6 matched defender replay

Saved cost-only policies, 200 fresh draws per S6 validation trace and seed. The previous checkpoint selection is fixed.

| Seed | Learner | Update | E1 | P1 | Depth | Cost | High requests denied / total | Goal-zone denials | Engaged despite denial |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | MAPPO | 100 | 6.520 | 0.83% | 7.533 | 3.322 | 0/2987 | 0 | 0 |
| 0 | IPPO | 250 | 6.213 | 1.50% | 7.378 | 3.108 | 0/2951 | 0 | 0 |
| 1 | MAPPO | 125 | 6.792 | 19.00% | 8.253 | 3.503 | 0/3086 | 0 | 0 |
| 1 | IPPO | 25 | 4.795 | 0.33% | 6.970 | 2.679 | 0/1437 | 0 | 0 |
| 2 | MAPPO | 175 | 5.843 | 1.83% | 6.953 | 3.337 | 0/3180 | 0 | 0 |
| 2 | IPPO | 225 | 8.132 | 19.33% | 8.697 | 3.741 | 0/3188 | 0 | 0 |
| 3 | MAPPO | 175 | 6.992 | 3.00% | 7.225 | 3.627 | 0/3579 | 0 | 0 |
| 3 | IPPO | 75 | 7.105 | 17.50% | 8.235 | 3.952 | 0/2973 | 0 | 0 |
| 4 | MAPPO | 75 | 5.893 | 18.67% | 7.603 | 2.876 | 0/2204 | 0 | 0 |
| 4 | IPPO | 25 | 4.385 | 0.33% | 6.425 | 2.260 | 0/822 | 0 | 0 |

| Seed | Both protected | MAPPO only | Independent IPPO only | Both lost |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 5 | 0 | 4 | 591 |
| 1 | 2 | 112 | 0 | 486 |
| 2 | 11 | 0 | 105 | 484 |
| 3 | 16 | 2 | 89 | 493 |
| 4 | 2 | 110 | 0 | 488 |

## Terminal failures when only the other learner protected

| Seed | Learner that lost | already exposed | no defender | local budget denial | ordinary | low_network | lure failed | high failed |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | MAPPO | 0 | 0 | 0 | 0 | 4 | 0 | 0 |
| 0 | IPPO | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2 | MAPPO | 8 | 0 | 0 | 0 | 0 | 0 | 97 |
| 2 | IPPO | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 3 | MAPPO | 11 | 0 | 0 | 0 | 0 | 0 | 78 |
| 3 | IPPO | 2 | 0 | 0 | 0 | 0 | 0 | 0 |

## All goal progress steps

| Seed | Learner | already exposed | no defender | local budget denial | ordinary | low_network | lure failed | high failed |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | MAPPO | 156 | 0 | 0 | 3 | 259 | 0 | 177 |
| 0 | IPPO | 146 | 0 | 0 | 112 | 194 | 1 | 138 |
| 1 | MAPPO | 169 | 0 | 0 | 115 | 167 | 0 | 35 |
| 1 | IPPO | 168 | 0 | 0 | 124 | 220 | 0 | 86 |
| 2 | MAPPO | 159 | 0 | 0 | 122 | 165 | 0 | 143 |
| 2 | IPPO | 162 | 0 | 0 | 123 | 160 | 0 | 39 |
| 3 | MAPPO | 151 | 0 | 0 | 51 | 173 | 0 | 207 |
| 3 | IPPO | 174 | 0 | 0 | 121 | 160 | 0 | 40 |
| 4 | MAPPO | 153 | 0 | 0 | 128 | 170 | 0 | 37 |
| 4 | IPPO | 141 | 0 | 0 | 121 | 336 | 0 | 0 |

## Steps where the objective was reached

| Seed | Learner | already exposed | no defender | local budget denial | ordinary | low_network | lure failed | high failed |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | MAPPO | 156 | 0 | 0 | 3 | 259 | 0 | 177 |
| 0 | IPPO | 146 | 0 | 0 | 112 | 194 | 1 | 138 |
| 1 | MAPPO | 169 | 0 | 0 | 115 | 167 | 0 | 35 |
| 1 | IPPO | 168 | 0 | 0 | 124 | 220 | 0 | 86 |
| 2 | MAPPO | 159 | 0 | 0 | 122 | 165 | 0 | 143 |
| 2 | IPPO | 162 | 0 | 0 | 123 | 160 | 0 | 39 |
| 3 | MAPPO | 151 | 0 | 0 | 51 | 173 | 0 | 207 |
| 3 | IPPO | 174 | 0 | 0 | 121 | 160 | 0 | 40 |
| 4 | MAPPO | 153 | 0 | 0 | 128 | 170 | 0 | 37 |
| 4 | IPPO | 141 | 0 | 0 | 121 | 336 | 0 | 0 |

## Goal responses in seeds 0, 2, and 3

| Seed | Learner | Proposed | Executed | Already exposed | Opportunities | Engaged |
| ---: | --- | --- | --- | --- | ---: | ---: |
| 0 | MAPPO | high_environment | high_environment | False | 263 | 86 |
| 0 | MAPPO | high_environment | high_environment | True | 41 | 0 |
| 0 | MAPPO | low_network | low_network | False | 283 | 24 |
| 0 | MAPPO | low_network | low_network | True | 115 | 0 |
| 0 | MAPPO | ordinary | ordinary | False | 3 | 0 |
| 0 | IPPO | high_environment | high_environment | False | 234 | 96 |
| 0 | IPPO | high_environment | high_environment | True | 11 | 0 |
| 0 | IPPO | low_network | low_network | False | 208 | 14 |
| 0 | IPPO | low_network | low_network | True | 50 | 0 |
| 0 | IPPO | lure_file | lure_file | False | 6 | 5 |
| 0 | IPPO | lure_file | lure_file | True | 1 | 0 |
| 0 | IPPO | ordinary | ordinary | False | 119 | 7 |
| 0 | IPPO | ordinary | ordinary | True | 84 | 0 |
| 2 | MAPPO | high_environment | high_environment | False | 248 | 105 |
| 2 | MAPPO | high_environment | high_environment | True | 47 | 0 |
| 2 | MAPPO | low_network | low_network | False | 185 | 20 |
| 2 | MAPPO | low_network | low_network | True | 34 | 0 |
| 2 | MAPPO | ordinary | ordinary | False | 125 | 3 |
| 2 | MAPPO | ordinary | ordinary | True | 78 | 0 |
| 2 | IPPO | high_environment | high_environment | False | 3 | 0 |
| 2 | IPPO | high_persona | high_persona | False | 434 | 398 |
| 2 | IPPO | high_persona | high_persona | True | 49 | 0 |
| 2 | IPPO | low_network | low_network | False | 181 | 21 |
| 2 | IPPO | low_network | low_network | True | 42 | 0 |
| 2 | IPPO | ordinary | ordinary | False | 127 | 4 |
| 2 | IPPO | ordinary | ordinary | True | 71 | 0 |
| 3 | MAPPO | high_environment | high_environment | False | 358 | 151 |
| 3 | MAPPO | high_environment | high_environment | True | 48 | 0 |
| 3 | MAPPO | low_network | low_network | False | 185 | 12 |
| 3 | MAPPO | low_network | low_network | True | 27 | 0 |
| 3 | MAPPO | ordinary | ordinary | False | 52 | 1 |
| 3 | MAPPO | ordinary | ordinary | True | 76 | 0 |
| 3 | IPPO | high_persona | high_persona | False | 440 | 400 |
| 3 | IPPO | high_persona | high_persona | True | 55 | 0 |
| 3 | IPPO | low_network | low_network | False | 171 | 11 |
| 3 | IPPO | low_network | low_network | True | 43 | 0 |
| 3 | IPPO | ordinary | ordinary | False | 124 | 3 |
| 3 | IPPO | ordinary | ordinary | True | 76 | 0 |

IPPO denotes independent IPPO. Goal counts use eligible commands that ran in the target zone after simulator redirection. Failure categories prioritize prior exposure, then no defender, then local denial, then the executed response. The comparison describes observed decisions. It does not test alternative actions. Paired episodes share draws but trajectories can diverge. Fresh draws reuse the same validation traces.
