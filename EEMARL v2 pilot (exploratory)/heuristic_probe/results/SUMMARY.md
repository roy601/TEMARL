# S3 prediction-informed heuristic probe

Exploratory validation evaluation, no training. Five frozen encoders, reused S3 attack chains, synthetic concurrency. The heuristic uses declared simulator payoffs and costs. Its score is predicted immediate engagement minus cost, not a protection or full-return objective. All five paired differences are shown without a significance or PASS claim.

| Method | E1 | P1 | Depth | Exposure | Cost/bundle | Joint protection |
|---|---|---|---|---|---|---|
| Heuristic | 7.3631 | 0.2298 | 8.5127 | 0.2078 | 6.0795 | 0.0196 |
| baseline/allpos_MAPPO | 8.3171 | 0.2325 | 8.3580 | 0.2161 | 9.2277 | 0.0043 |
| baseline/allpos_IPPO | 8.8875 | 0.2757 | 8.9182 | 0.2110 | 9.0435 | 0.0165 |
| schedule/allpos_MAPPO | 8.8476 | 0.2639 | 8.9302 | 0.1967 | 9.1022 | 0.0161 |
| schedule/allpos_IPPO | 8.8584 | 0.2722 | 9.0355 | 0.1998 | 9.4521 | 0.0129 |

## Heuristic minus baseline/allpos_MAPPO

| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |
|---|---|---|
| E1 | -0.9539 | -0.9647 / -0.0725 / -1.4235 / -2.2363 / -0.0725 |
| P1 | -0.0027 | +0.0078 / +0.0245 / -0.0520 / -0.0461 / +0.0520 |
| depth | +0.1547 | -0.1873 / +1.3186 / -0.3206 / -0.9461 / +0.9088 |
| exposed | -0.0082 | +0.0010 / -0.0608 / +0.0412 / +0.0020 / -0.0245 |
| cost_per_bundle | -3.1482 | -3.3765 / -3.8094 / -2.2282 / -2.3908 / -3.9361 |
| joint_protection | +0.0153 | +0.0255 / +0.0137 / +0.0020 / +0.0000 / +0.0353 |

## Heuristic minus baseline/allpos_IPPO

| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |
|---|---|---|
| E1 | -1.5243 | -0.8922 / -1.9578 / -1.4863 / -2.7784 / -0.5069 |
| P1 | -0.0459 | +0.0088 / -0.0912 / -0.0569 / -0.1373 / +0.0471 |
| depth | -0.4055 | +0.2510 / -0.9941 / -0.4255 / -1.4578 / +0.5990 |
| exposed | -0.0031 | +0.0363 / -0.0392 / +0.0422 / -0.0324 / -0.0225 |
| cost_per_bundle | -2.9640 | -4.4467 / -2.0778 / -2.2422 / -2.5598 / -3.4937 |
| joint_protection | +0.0031 | +0.0255 / -0.0294 / -0.0059 / -0.0098 / +0.0353 |

## Heuristic minus schedule/allpos_MAPPO

| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |
|---|---|---|
| E1 | -1.4845 | -0.6422 / -1.5186 / -1.3343 / -1.9922 / -1.9353 |
| P1 | -0.0341 | +0.0147 / -0.0029 / -0.0225 / -0.0647 / -0.0951 |
| depth | -0.4175 | -0.1725 / -0.6010 / +0.0284 / -0.4284 / -0.9137 |
| exposed | +0.0112 | +0.0363 / -0.0804 / +0.0863 / +0.0039 / +0.0098 |
| cost_per_bundle | -3.0227 | -6.5645 / -2.1082 / -1.8657 / -2.0422 / -2.5329 |
| joint_protection | +0.0035 | +0.0255 / +0.0118 / +0.0235 / +0.0000 / -0.0431 |

## Heuristic minus schedule/allpos_IPPO

| Metric | Mean | Seeds 0 / 1 / 2 / 3 / 4 |
|---|---|---|
| E1 | -1.4953 | -0.8804 / -1.8490 / -2.0167 / -1.7225 / -1.0078 |
| P1 | -0.0424 | -0.0049 / -0.1039 / -0.0814 / -0.0755 / +0.0539 |
| depth | -0.5227 | -0.5176 / -0.9961 / -0.7941 / -0.6225 / +0.3167 |
| exposed | +0.0080 | +0.0422 / -0.0745 / +0.0451 / +0.0118 / +0.0157 |
| cost_per_bundle | -3.3726 | -5.3641 / -1.9965 / -2.3520 / -5.0737 / -2.0769 |
| joint_protection | +0.0067 | +0.0255 / -0.0216 / +0.0039 / +0.0000 / +0.0255 |

## Heuristic proposals at goal-threatening decisions

| Seed | Decisions | ordinary | low_network | high_environment | lure_credential | lure_file | high_persona |
|---|---|---|---|---|---|---|---|
| 0 | 1779 | 322 | 62 | 0 | 396 | 587 | 412 |
| 1 | 1548 | 308 | 63 | 0 | 385 | 536 | 256 |
| 2 | 1429 | 299 | 66 | 0 | 352 | 526 | 186 |
| 3 | 1399 | 294 | 66 | 0 | 368 | 550 | 121 |
| 4 | 1705 | 309 | 72 | 0 | 363 | 603 | 358 |

Goal flags are used only for retrospective reporting. Actors never receive them. No actual next command, target, hidden exposure, or random draw is read by the heuristic. Same-zone commands share one response, and ordinary K=1 arbitration applies. This one rule ignores future exposure and partner value; weak performance does not rule out other heuristics. Good evaluation performance would motivate a separate training-only imitation experiment; it does not establish that warm-start will help.
