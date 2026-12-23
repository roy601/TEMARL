# Stage A ranking (development data: select runs of MF1 and MF4, seeds 300-301)

Score: the selected checkpoint on 240 fresh select bundles per cell. Guard: mean P1 at least C00's - 0.02.

**strict_IPPO: stage B runs C00, C08, C01, C04**

| rank | config | mean E1 | mean P1 | guard | cells |
|---|---|---|---|---|---|
| 1 | C00 | 11.155 | 0.385 | pass | 4 |
| 2 | C08 | 11.086 | 0.396 | pass | 4 |
| 3 | C01 | 11.046 | 0.416 | pass | 4 |
| 4 | C04 | 10.914 | 0.374 | pass | 4 |
| 5 | C11 | 10.835 | 0.387 | pass | 4 |
| 6 | C10 | 11.194 | 0.329 | FAIL | 4 |
| 7 | C03 | 11.036 | 0.340 | FAIL | 4 |
| 8 | C02 | 10.982 | 0.357 | FAIL | 4 |
| 9 | C06 | 10.745 | 0.336 | FAIL | 4 |
| 10 | C05 | 10.689 | 0.340 | FAIL | 4 |
| 11 | C09 | 10.486 | 0.327 | FAIL | 4 |
| 12 | C07 | 10.070 | 0.299 | FAIL | 4 |

**MAPPO_CF_silent: stage B runs C02, C10, C03, C00**

| rank | config | mean E1 | mean P1 | guard | cells |
|---|---|---|---|---|---|
| 1 | C02 | 11.631 | 0.434 | pass | 4 |
| 2 | C10 | 11.615 | 0.434 | pass | 4 |
| 3 | C03 | 11.606 | 0.434 | pass | 4 |
| 4 | C08 | 11.569 | 0.425 | pass | 4 |
| 5 | C05 | 11.509 | 0.419 | pass | 4 |
| 6 | C00 | 11.434 | 0.435 | pass | 4 |
| 7 | C04 | 11.412 | 0.424 | pass | 4 |
| 8 | C07 | 11.408 | 0.422 | pass | 4 |
| 9 | C09 | 11.330 | 0.422 | pass | 4 |
| 10 | C01 | 11.193 | 0.420 | pass | 4 |
| 11 | C11 | 11.385 | 0.412 | FAIL | 4 |
| 12 | C06 | 11.284 | 0.411 | FAIL | 4 |

**IPPO_CF_strict: stage B runs C10, C00, C02, C05**

| rank | config | mean E1 | mean P1 | guard | cells |
|---|---|---|---|---|---|
| 1 | C10 | 11.603 | 0.427 | pass | 4 |
| 2 | C00 | 11.193 | 0.380 | pass | 4 |
| 3 | C02 | 11.073 | 0.376 | pass | 4 |
| 4 | C05 | 10.910 | 0.378 | pass | 4 |
| 5 | C11 | 10.795 | 0.378 | pass | 4 |
| 6 | C01 | 10.782 | 0.367 | pass | 4 |
| 7 | C04 | 10.672 | 0.371 | pass | 4 |
| 8 | C09 | 10.656 | 0.370 | pass | 4 |
| 9 | C08 | 11.047 | 0.340 | FAIL | 4 |
| 10 | C06 | 10.675 | 0.354 | FAIL | 4 |
| 11 | C03 | 10.617 | 0.357 | FAIL | 4 |
| 12 | C07 | 10.501 | 0.353 | FAIL | 4 |
