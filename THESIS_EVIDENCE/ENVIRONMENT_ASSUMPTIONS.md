# Environment assumptions: what is recorded and what is simulated

The simulator replays recorded CAM-LDS attacks. A decision affects only the simulated defender side; the attacker
never reacts. The table separates what comes from the data from what is a declared assumption. Values are from
`EEMARL v.1/ENVIRONMENT_SPEC.md` (single-attack world, v1 test, adapted baselines, Family 7) and
`EEMARL v2 pilot (exploratory)/multifront/PROTOCOL.json` (three-attack world, multifront and the tuning-study
confirmation).

**Source** column:
- **R** = recorded in CAM-LDS;
- **D** = derived from the recordings by a fixed rule;
- **S** = simulated / declared assumption, not measured on a deployed honeypot.

## Shared by both worlds

| Element | Value / rule | Source | Note |
|---|---|---|---|
| Attack commands, order, timing order | 34 recorded runs, 904 commands, frozen order | R | Replayed unchanged; the attacker does not adapt to any response |
| ATT&CK technique labels | 81 parent techniques, multi-label per command | R (labelled dataset) | |
| Scenario, variant, recorded zone of each command | as recorded | R | |
| Goal command and P1 eligibility | 33 of 34 runs eligible (run "4" excluded) | D (D1.0 rule) | P1 = the eligible episode never reaches its goal |
| Honeypots | four fixed interfaces: DMZ, LAN, User, Admin; Internet/firewall undefended | S | Never moved or created; only the response changes |
| Response classes | ordinary, low_network, high_environment, lure_credential, lure_file, high_persona | S | Abstract classes. No banner, filesystem, pacing or data leak is simulated |
| Engagement probability | ordinary 0.05; others = the inherited D1.0 payoff column for the command's technique, times efficacy | S | Pre-drawn uniforms shared across arms (paired comparisons) |
| Response cost per step | ordinary 0, low/lure 0.1, high 0.5 | S | Abstract defence-resource score, not money and not compute |
| High-interaction budget | K = 2 high responses (classes 2 and 5) per step; low responses unlimited | S | v1 arbitration starts at agent t mod 4; extra high requests execute as ordinary |
| Lure handoff | a successful lure may redirect the next recorded command to a partner honeypot running a high response | S | The redirected command is replayed unchanged: a compatibility assumption |
| Failed partner lookup (dead end) | exposure with probability 0.4 | S | |
| Exposure | once exposed, no further command engages in that episode | S | |
| Team reward | +1 engagement, +1 if a new technique is engaged, −5 exposure, +1 completed chain, minus response costs; no direct P1 reward | S | |
| Decision timing | decision at step t uses commands [0, t) only; first decision before command 0 with empty history | S (protocol) | No future command, goal or zone in any input |

## Single-attack world (v1 test, adapted baselines, Family 7)

| Element | Value | Source | Note |
|---|---|---|---|
| Attacks at once | 1 | S | In v1 TEST Table 6b, `budget_off` changes nothing in all 29 runs: K never binds here |
| Training budget | 1,998,848 environment steps (488 PPO updates) per cell | S (protocol) | |
| Evaluation | 20 repeats per run per seed, 10 seeds | S (protocol) | Repeats are averaged per attack run |

## Three-attack world (multifront, tuning-study confirmation)

| Element | Value | Source | Note |
|---|---|---|---|
| Attacks at once | 3, one native target zone each (DMZ, LAN, User) | S | Admin is a supporter, never a native target |
| Start offsets | up to 20 steps, keep 0.9, recorded zone visits only | S | |
| K, dead-end exposure, partner capacity | 2, 0.4, 1 | S | K and the dead-end risk are v1's own values, chosen before the pilot |
| Folds | 5 (MF1–MF5); decisive folds MF1, MF3, MF4 | D (fixed rule) | Runs "4" and "5" are used for the encoder only |
| Training budget | 696,320 joint ticks (170 PPO updates × 64 bundles × 64 ticks) | S (protocol) | Counterfactual arms replay 1.5–1.7 extra simulator ticks per real tick |
| Sensitivity settings | one_high_slot, no_dead_end_risk, staggered_starts | S | Descriptive only; frozen before running |

## What this means for the claims

- Engagement, exposure and cost are model outputs, not attacker behaviour observed against a deployed honeypot.
  The results show how the policies behave under these declared rules.
- The attacker is replayed, not adaptive. Any real attacker reaction to a response (leaving, probing the decoy)
  is outside the model.
- The CasinoLimit mission environment adds further synthetic elements: target, full emulation, hardening time and
  pool service (see its README). Keep it in its own section as an exploratory extension.
