# Tuned configurations (development data: select runs of MF1 and MF4; no held-out run was read)

Ranking over all 10 cells of each stage-B configuration (seeds 300-304). Guard: mean P1 at least C00's - 0.02.

| arm | tuned config | hyperparameters |
|---|---|---|
| strict_IPPO | **C00** | {'lr': 0.0005, 'ppo_epochs': 10, 'clip': 0.2, 'entropy_coef': 0.01, 'gae_lambda': 0.95, 'critic_hidden': 128} |
| MAPPO_CF_silent | **C10** | {'lr': 0.001, 'ppo_epochs': 15, 'clip': 0.3, 'entropy_coef': 0.02, 'gae_lambda': 0.9, 'critic_hidden': 128} |
| IPPO_CF_strict | **C10** | {'lr': 0.001, 'ppo_epochs': 15, 'clip': 0.3, 'entropy_coef': 0.02, 'gae_lambda': 0.9, 'critic_hidden': 128} |

**strict_IPPO (stage B, 10 cells per config)**

| rank | config | mean E1 | mean P1 | guard | cells |
|---|---|---|---|---|---|
| 1 | C00 | 10.864 | 0.361 | pass | 10 |
| 2 | C04 | 10.740 | 0.358 | pass | 10 |
| 3 | C01 | 10.731 | 0.377 | pass | 10 |
| 4 | C08 | 10.651 | 0.330 | FAIL | 10 |

**MAPPO_CF_silent (stage B, 10 cells per config)**

| rank | config | mean E1 | mean P1 | guard | cells |
|---|---|---|---|---|---|
| 1 | C10 | 11.553 | 0.423 | pass | 10 |
| 2 | C02 | 11.491 | 0.421 | pass | 10 |
| 3 | C00 | 11.398 | 0.430 | pass | 10 |
| 4 | C03 | 11.333 | 0.425 | pass | 10 |

**IPPO_CF_strict (stage B, 10 cells per config)**

| rank | config | mean E1 | mean P1 | guard | cells |
|---|---|---|---|---|---|
| 1 | C10 | 11.332 | 0.403 | pass | 10 |
| 2 | C00 | 10.988 | 0.376 | pass | 10 |
| 3 | C02 | 10.837 | 0.370 | pass | 10 |
| 4 | C05 | 10.707 | 0.368 | pass | 10 |

Information only (decides nothing): mean over the same 10 cells, per arm and tuned config.

| arm | config | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|---|
| strict_IPPO | C00 | 10.864 | 0.361 | 7.870 | 0.6362 |
| MAPPO_CF_silent | C10 | 11.553 | 0.423 | 8.970 | 0.7214 |
| MAPPO_CF_silent | C00 | 11.398 | 0.430 | 8.636 | 0.7437 |
| IPPO_CF_strict | C10 | 11.332 | 0.403 | 8.417 | 0.8023 |
| IPPO_CF_strict | C00 | 10.988 | 0.376 | 7.893 | 0.7656 |

Next: the confirmation stage (PROTOCOL.md section 7). It reads the held-out runs and needs a separate instruction.
