# Design delta: EEMARL v.1 (placement, runtime 1.0) -> 2.0-response

Required by the correction prompt (`EEMARL_v1_CORRECTION_PROMPT.md`, Scope and provenance). The change follows the
thesis proposal (fixed honeypots, adaptive deceptive responses; `proposal/Group 2_Honeypot_Fall25 (2).pdf`, action
space "changing service banners, altering filesystem structures, controlling the pace of fake data leaks"). It was
made before any 2.0-response result existed. It was NOT made before the D1.0 results or the v1 placement gate,
which had been viewed (PROTOCOL.md, LIMITATIONS.md).

## Retained (unchanged in behaviour)

| Component | Where | Note |
|---|---|---|
| CAM-LDS runs, labels, order, recorded zones, goal definition, 32 folds | frozen D1.0 imports, SOURCE_MANIFEST.json | read-only |
| D1.0 replay engine: recorded movement, goal progress, global exposure ("burned"), per-step uniforms | `envs/env.py` subclasses `env_cmd.CommandEngagementEnv` | uniforms shared by every arm |
| D1.0 payoff table | used as the compatibility of the five special response classes | declared re-use, see Replaced |
| 97-dimensional local observation layout | legacy slots now hold the previous response and high-response load | shape compatibility only |
| Protocol 1.2 encoders (allpos, LSTM, GRU), adoption with hash and validation check | `encoders/registry.py` | 960 checkpoints still to adopt (BLOCKERS 2) |
| Gated fusion actor `GatedFusionTrunk` (g weights state, 1-g history, e = 0.5 constant) | `fusion/gmu.py` | "learned weighting", not a reliability detector |
| Eight arms + concat diagnostic; parameter-sharing MAPPO (global critic) and IPPO (local critic) | `arms.py`, `marl/trainer.py` | concat width now capacity-matched |
| Budget 488 updates = 1,998,848 steps; checkpoint rule E1, then P1, then earliest; seeds 0-9; 20 repeats | `marl/trainer.py`, `cells.py` | |
| Leakage guard (`future_sealed`, `LeakageError`) | `envs/env.py`, `marl/evaluate.py` | |
| Step traces, sealing of test outputs, report pipeline | `metrics/trace.py`, `cells.py`, `comparisons/` | extended, see below |

## Replaced

| v1 (placement) | 2.0-response | Why |
|---|---|---|
| Agents switch a decoy on/off and choose its type per zone | four permanent honeypots; agents choose one of six abstract response classes per step | proposal |
| Soft K = 2 (efficacy scaled by K/n, never enforced) | hard K = 2 on high-interaction classes; deterministic rotating arbitration (start at agent t mod 4); denied requests execute `ordinary` and are counted | review: "never call a soft penalty a hard limit" |
| Typed lure receivers (network-resource, environment decoys) | lure classes `lure_credential`, `lure_file` hand off to a zone holding a high class (`high_environment`, `high_persona`) | response semantics |
| Decoy type names | neutral class names stating cost class, lure role and inherited column (`rules.INHERITED_COLUMN`, import check) | 2026-12-06 fix: the 2026-12-05 names (banner, sandbox, paced output) promised effects that are not simulated |
| Placement metrics (coverage, reallocation, placement precision, response time, anticipatory share, capacity use) | response metrics (METRIC_SPEC.md): response hit rate, budget use, denied share, response change rate, normalised response cost, horizon-capped target score | review findings 4, 5 |
| Placement counterfactuals (zone_frozen, random_matched, zone/type/reactive/anticipatory knockouts) | random response, lure-off, budget-off, history zero / shuffled; all closed-loop total effects | review finding 3 |
| Gate references from the D1.0 gate module; 32 folds as units | references re-implemented in `envs/gate.py`; bootstrap over 7 unique validation runs (descriptive) | review finding 8 |
| Gate coordination diagnostic | privileged JOINT heuristic (holds a receiver for its lure, completes chains) vs the same heuristic acting LOCALLY; coordination events per reference | 2026-12-06 fix: the 2026-12-05 version compared one policy with itself (always 0) |
| Resume identity (arm, seed, steps, hp) | SHA-256 fingerprint of arm, seed, budget, hp, env config, rules, train runs, validation specs, window and encoder weights | review finding 10 |
| ValueNorm: old normalised values kept while statistics change | critic output layer rescaled to preserve raw predictions (PopArt-style); old values re-normalised under the new statistics | review finding 9 |
| `cell_complete`: sealed summary hash only | also actor, validation/test traces and diagnostics hashes; counterfactual and reference completeness checks | review finding 10 |
| `open_test` wrote OPENED.json first | report and results written first, marker last (recoverable) | review finding 11 |
| Random reference: one generator shared by every episode of an evaluation batch | one generator per episode (policy seed + hash of the episode's own random numbers) | 2026-12-06 fix (external review): actions changed with the batch size |
| Run fingerprint computed for resume only (pickle) | canonical fingerprint saved in result.json and recomputed before a cell, reference set or counterfactual record is counted | 2026-12-06 fix (external review) |
| Test-opening retry could rebuild from changed artifacts | first attempt pins input hashes (OPENING_INPUTS.json); retries only from identical inputs | 2026-12-06 fix (external review) |
| Trace replay checked observations, engagement and total reward | also executed actions, every event field metrics read, each reward component, labels, episode fields and derived fields | 2026-12-06 fix: 8 of 9 tamper types passed the old check |
| Outputs in `results/` | outputs in `results_response/`; freeze file FREEZE_RESPONSE.json | v1 outputs stay historical |

## Invalidated (must not be used for 2.0-response)

- Everything under `results/`: the v1 gate PASS of 2026-12-05 (`results/gate/GATE.json`) was computed in the
  placement environment and says nothing about the response environment. The response gate has **not** run.
- The v1 smoke report and completion counts (`results/SMOKE_REPORT.json`, `results/COMPLETION.json`).
- The D1.0-equivalence test of the v1 environment (the response environment no longer reproduces D1.0 by design).
- v1 metric definitions and families F4/F5 (redefined in METRIC_SPEC.md and PROTOCOL.md).
- D1.0-world adapted-baseline numbers (Lin, ASD-TGXAI, DRD-PPO, Hawkeyes): different environment; not comparable.
