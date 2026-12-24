# CasinoLimit mission v1.2: pooled decoy redirect, time-based hardening, rule frontier

**Status (2026-12-25):** the test attackers were OPENED on the user's instruction; see "Test attackers" at the end.
The development numbers below come from the *validation* attackers of each fold. Thresholds
and budgets are read on those same attackers. The *test* attackers are not opened: `frontier.py open` refuses without
`--confirm-open OPEN-CL-MISSION-V12`, which needs a separate instruction. v1.1 (`../casinolimit_mission_v1_1/`) and
its learning study (`../casinolimit_mission_learn/`) are unchanged. `CHANGES.md` says what changed and why.

## Why

CasinoLimit has no protection (P1) label. The mission builds one on the recorded attacks:
- the **target** is the deepest machine an attacker reached (its last first-arrival);
- a **breach** is an unengaged production command on that target.

v1.1 protected targets through a handshake between zones (announce, then act). Under PPO the senders stopped
announcing, so v1.2 replaces the handshake with the architecture real deception platforms use: breadcrumbs (lures) on
production hosts, and redirection of the attacker who takes one into a shared high-interaction honeynet.

## World (recorded vs assumed)

| part | source |
|---|---|
| 114 runs; 96 with ≥ 8 commands are used, 65 of them reach a target (bastion 41, meet 18, intranet 6); commands, ATT&CK techniques, machines, timestamps | recorded (CasinoLimit) |
| engagement ρ = best payoff over the command's techniques for the response used | CasinoLimit payoff table from `casinolimit_d1` (copied, same SHA-256 as v1.1) |
| an engaged lure (decoy credential or file) diverts the attacker into one of K pool slots, if one is free; with none free it is a dead end (exposure β) | **assumed** |
| the pool answers every command with its best decoy (full emulation); each pool command risks exposure β(1 − ρ); an exposed attacker returns to its recorded path, burned (decoys no longer engage it) | **assumed** |
| the target is hardened after `harden_minutes` of *recorded* attacker time in the pool (primary 30; the SOC response window) | **assumed**; durations recorded |
| costs: responses (0, 0.1, 0.5, 0.1, 0.1, 0.5); 0.5 per occupied pool slot per tick | declared, as in v1.1 |
| three attackers per bundle, interleaved one command per tick, all starting at tick 0 | **assumed** (same bundles as v1.1) |

Agents see, per zone: the sessions whose last command ran there, with that command's labels; the zone's recent and
past commands; the free pool slots; and, optionally, a per-session anticipation score computed from that session's past
only. Draws are common random numbers keyed by (seed, run, command index, channel).

## Files

| file | role |
|---|---|
| `mission.py` | environment, rule families (independent / centralized × threshold × idle response; best_fixed; null), scorers |
| `common.py` | corpus, folds, bundles (validation bundles identical to v1.1's) |
| `anticipate.py` | per-fold predictors of "a new machine within the next 5 commands": `bag` (logistic on order-free summaries) and `seq` (2-layer Transformer over the last 16 commands). Trained on the fold's training attackers, early-stopped on its validation attackers. Writes `scores/` |
| `frontier.py` | 8 settings, 1,040 configurations in all, 180 validation episodes each. Writes `results/rows.jsonl`, `MANIFEST.json`, `FRONTIER.md`. `verify` replays 40 random configurations |
| `auc_need.py` | noisy-oracle study: how high the anticipation AUC must be before it changes P1 |
| `test_mission.py` | 26 tests: mechanics, cost, hardening, release, past-only observation, past-only predictor features, score-table coverage, bundles identical to v1.1 |

## Commands (dev PC, CPU, about 10 minutes in all)

```
python anticipate.py                 # ~40 s
python -m unittest test_mission -v
python frontier.py run               # ~7 min
python frontier.py report
python frontier.py verify
python auc_need.py K3_release
python auc_need.py primary
```

## Development result (validation attackers; see `results/FRONTIER.md`)

Primary setting (K = 1 slot, hardening at 30 min, β = 0.2). B = best_fixed cost per bundle = 40.3.

| rule | P1 | E1 | depth | cost/bundle | cost/engaged |
|---|---|---|---|---|---|
| best_fixed (decoy 1 everywhere) | 0.009 | 18.53 | 7.06 | 40.3 | 0.726 |
| lure whenever a slot is free (no information) | **0.380** | **19.99** | **7.38** | **34.1** | **0.568** |
| same, past-only Transformer score (best threshold) | 0.377 | 19.82 | 7.38 | 33.9 | 0.571 |
| same, REFERENCE oracle "new machine within 5" | 0.324 | 20.13 | 7.54 | 26.7 | 0.442 |
| same, REFERENCE oracle "will reach a new machine" | 0.383 | 20.04 | 7.39 | 33.5 | 0.557 |

- **Redirect works.** Lure-when-free beats best_fixed on all four metrics. Its P1 is +0.371 [+0.318, +0.422] (paired
  bootstrap over 60 bundles), at lower cost.
- **Information adds almost nothing.** At matched cost, the past-only predictors match the random control in every
  setting (|difference| ≤ 0.020). The only interval that excludes 0 is negative: seq at β = 0.4, −0.012
  [−0.026, −0.003]. Perfect knowledge of who will move adds ≤ +0.01 with K = 1.
- **Coordination adds nothing.** Centralized minus independent is at most 0.006 in absolute value on the frontier
  (0.009 at any single threshold), and exactly 0 when slots ≥ attackers. With the free-slot count visible, the only
  conflicts left are between attackers on the same machine.
- **Where decisions could matter.** With an elastic pool (K = 3, slot freed after hardening) and a binding budget
  (0.75 B), perfect anticipation would add +0.125 [+0.067, +0.180]. The predictors capture +0.012 to +0.016 of it.
  The noisy-oracle study (`AUC_NEED_K3_release.md`) shows why: at AUC 0.77 an idealised signal also gives only about
  +0.02, and about +0.06 needs AUC ≥ 0.90. The real predictors reach 0.74–0.82. With K = 1 (`AUC_NEED_primary.md`),
  even a perfect signal adds only +0.012 at 0.75 B and nothing at B.
- **The assumptions move P1 most.** P1 of lure-when-free:

  | setting | P1 |
  |---|---|
  | hardening at 10 min | 0.442 |
  | hardening at 30 min (primary) | 0.380 |
  | hardening at 60 min | 0.305 |
  | β = 0.4 | 0.274 |
  | K = 2 at B | 0.509 |
  | K = 3 at B | 0.528 |

  The ranking "redirect ≫ best_fixed" holds in all eight settings.

## What this means for learning

With K = 1 at budget B, a simple rule is already at the top of the frontier. Even perfect information moves P1 by
≤ 0.01, so a learned policy has no protection headroom there. With coordination value ≈ 0, IPPO and MAPPO cannot
differ on P1 in this world.

The only headroom found is lure timing under a binding budget with an elastic pool. There the limit is prediction
quality (AUC ≥ 0.90 needed), not the policy. These are development findings: an independent number needs the test
attackers, which need a separate instruction.

## Test attackers (opened 2026-12-25, on the user's instruction)

`frontier.py open` produced `results/rows_test.jsonl`, `FRONTIER_TEST.md` and `MANIFEST_test.json`; verify PASS.
`FRONTIER_TEST.md` re-reads thresholds on the test attackers, so it is optimistic. The independent read-out is
`fixed_test.py` → `results/TEST_FIXED.md`: every threshold, mixture and budget is chosen on validation and
applied unchanged to the test attackers.

Primary (K = 1, B from validation):

| rule | P1 | E1 | depth | cost/bundle |
|---|---|---|---|---|
| best_fixed | 0.011 | 18.26 | 7.36 | 39.8 |
| lure-when-free (random signal) | **0.388** | **19.32** | **7.84** | **34.5** |
| same, seq (Transformer) score | 0.383 | 19.33 | 7.83 | 34.2 |

- Redirect versus best_fixed: +0.377 [+0.336, +0.418]. It is positive in all eight settings (+0.24 to +0.54).
- Predictors versus random at the validation-chosen budget: |difference| ≤ 0.018 in every setting. Every interval
  either includes 0 or is negative (seq: K2 −0.018, harden60 −0.011).
- Centralized minus independent (seq, at B): −0.003 to 0.000.
- Elastic pool at 0.75 B: the oracle reference gives +0.096 [+0.049, +0.138] over random; seq gives −0.003.
- The development conclusions hold on held-out attackers.
