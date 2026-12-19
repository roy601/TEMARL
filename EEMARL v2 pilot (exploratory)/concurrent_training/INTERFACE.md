# Concurrent training interface, version 0.1 (EEMARL v2, exploratory, 2026-12-19)

This folder trains EEMARL actors while **two recorded attacks run at the same time**. It is an
engineering pilot with training and validation rollouts. The split manifest supplies IDs for disjointness checks.
Only training and validation runs enter the encoder and simulator paths.

## 1. What is reused, unchanged

| Part | Source | How it is used |
|---|---|---|
| World rules | `../concurrent/sim.py` (concurrent sim 0.2) | Wrapped by `adapter.py`. The file's SHA-256 is part of every cell identity. It is never edited. |
| Per-command rules, reward, costs | EEMARL v.1 (`eemarl/envs/env.py`), through sim 0.2 | Unchanged. The team reward of a tick is sim 0.2's `tick_reward`: the sum of the per-command rewards minus the shared cost of the four executed responses. Cost is charged **once per tick**. |
| Gate (GMU trunk) | v.1 `GatedFusionTrunk`, hash-pinned | One trunk instance. Its three sub-modules (`branch_state`, `branch_intent`, `gate`) are called once per stream slot. |
| Reliability (confidence × recent error) | v.1 `fusion/reliability.py` | Computed per stream, from that stream's own history only. |
| PPO parts | frozen `mappo_cmd` through v.1 `trainer` | `HP`, `Critic`, `ValueNorm`, `compute_gae`, `clipped_policy_loss`, `update_value_scale`, `minibatches`. |
| Encoders | v.1 `registry.load` | Refuses missing or changed checkpoints. |

## 2. World (primary setting)

- `ConcurrentRules(k=1, dead_end_exposure=0.0, partner_capacity=1)`:
  - at most 1 zone runs a high response per tick;
  - a high slot is held for 1 tick only;
  - the rotating zone arbiter is kept;
  - each partner zone takes at most 1 handoff per tick;
  - a lure without a partner has no extra exposure risk.
- Lures that need no handoff reserve nothing: an exposed lure, or a lure on the stream's last command.
  A reservation at tick t redirects that stream's command at tick t+1.
- The world rejects these inputs: unequal numbers of specs and offsets, a negative offset, no offset equal
  to 0, the same run twice, an inconsistent spec, or a command without a recorded position.
- An unfinished stream is never scored as protected. `stream_stats()` raises an error before the end.
- Sensitivity settings, used in the final evaluation only (actors are always trained under the primary
  setting): `K2_dead0`, `K1_dead0.4`, `K2_dead0.4` (`sim.SETTINGS`).

## 3. Bundles (two attacks together)

- **Training bundle:** two *different* training runs of the fold, drawn uniformly with replacement from the
  fold's training runs, plus a start gap d (0–8 ticks).
  - Which stream starts first is a fair coin, so the offsets are symmetric.
  - The uniforms come from the per-cell training generator (seed `TRAIN_BUNDLE_SEED + seed`), in a fixed
    order: pair, gap, order, then the uniforms of stream 1 and of stream 2.
  - This generator is separate from the history-borrowing generator, so all four arms with the same seed
    get the **same sequence of bundles**.
- **Validation bundle:** every pair of the fold's 3 validation runs (3 pairs), × every symmetric schedule
  (offsets (0, d) and (d, 0) for d = 1..8, plus (0, 0): 17 schedules), × repeats.
  - The uniforms of a stream are keyed by (purpose, cell seed, run, repeat), not by fold or partner.
    The same run with the same repeat has the same uniforms in every pair and fold.
  - Arms are compared on identical bundle keys.
- **Key saved with every row:** fold, both source run IDs, offsets, schedule index, repeat, seed of the
  uniforms, setting.
- **Limitation (stated in every summary):** folds S2, S3 and S6 hold only **4 distinct validation attacks**
  in total. They give 9 fold-pairs but only 6 distinct pairs. Pairs share attacks, and repeats are
  simulation draws of the same attacks, so nothing here is an independent sample.

## 4. What an actor sees (the same in all four arms)

The local observation of agent i (`LOCAL2_DIM` = 106) is built only from the state *after* the last tick:

| Index | Content |
|---|---|
| 0–3 | agent one-hot |
| 4 | sighted: some active stream's last zone is my zone (entry zone on arrival, as in v.1) |
| 5 | number of streams sighted in my zone / 2 |
| 6–86 | union of the technique labels of the command each sighted stream executed last |
| 87–92 | my executed response last tick (one-hot) |
| 93 | a command was engaged in my zone last tick |
| 94 | a stream is wired to my zone (a redirect is announced) |
| 95 | my zone has had an unengaged command (compromised), over all streams |
| 96 | number of high responses executed last tick / K |
| 97 | tick / 64 |
| 98–103 | **public zone occupancy after the last tick**: active streams per position / 2 |
| 104, 105 | **my last request**: high granted / high denied by the budget |

Per stream slot s (2 slots, in fixed bundle order):

- `mask_s`: the stream has started and has not ended.
- `sighted_s`: the stream's last zone is my zone.
- History arms only: `h_s` = row `t_s` of the stream's own past-only history table (commands [0, t_s)).
  A borrowed table uses row min(t_s, last).
- History arms only: `recent_s` = the recent-error factor, computed from commands j < t_s only.

**Never given to the actor:**
- the current or any unrevealed command or zone;
- future goal flags;
- uniforms;
- response scores;
- exposure state or goal progress;
- run or scenario names;
- the other stream's history mixed into this stream's slot;
- the critic's extra inputs.

The MAPPO and IPPO actors receive exactly the same arrays.

## 5. Two-stream gate (new design; tested in `test_coordination.py`)

```
a   = branch_state(local)                                   shared state branch
b_s = branch_intent(h_s)                                    per stream
g_s = gate([a, b_s, 1 - r_s, sighted_s])                    the v.1 gate, per stream
r_s = confidence(h_s) x recent_s x valid(h_s) x ready       v.1 reliability, per stream
o_s = r_s (g_s a + (1 - g_s) b_s) + (1 - r_s) a             v.1 fallback, per stream
NoHistory: h_s = 0, gate entropy input 0.5, o_s = g_s a + (1 - g_s) b_s(0)
f   = mean of o_s over active slots   (f = a if no slot is active)
logits = head(f)                                            v.1 head
```

- With one active stream, this is exactly the v.1 GatedActor formula. This is tested against the trunk's
  own `forward`.
- Swapping the two stream slots gives identical logits (tested).

## 6. Critic inputs (training only)

- **MAPPO:**
  - for each slot: zone one-hot, the last command, exposed, goal progress, pending redirect zone, commands
    processed so far, active, ended, started;
  - shared: last executed responses, compromised zones, load and tick;
  - `h_1`, `h_2` and the agent one-hot.
  - 362 inputs.
- **IPPO:** the agent's own local observation, plus `h_1`, `h_2`, the two masks and the two sighted flags.
  238 inputs.

## 7. Training loop

- 64 bundles in parallel × 64 ticks per rollout. The PPO settings are v.1's `HP`.
- The **budget counts processed commands**: one tick processes one command per active stream.
  - Every arm stops at the first update that reaches 1,024,000 commands, the pilot5 budget.
  - The number of updates can differ between arms and is reported.
- Rewards and done flags:
  - The team reward is given at every tick.
  - `done` = the bundle has ended. This is a true terminal: every bundle ends on its own, so there is no
    time-limit truncation.
  - A stream that ends inside a bundle only changes the masks; it is not a terminal.
  - The rollout boundary is bootstrapped with the critic's value, as in v.1.
- Actions:
  - PPO log-probabilities use the **proposed** (sampled) actions.
  - The executed actions (after the budget) are kept separately, for diagnostics.
- GAE, advantage normalisation, the clipped policy loss, and the value clipping in normalised units are
  v.1's.
- **Curriculum (cost ramp only):**
  - Costs are multiplied by c = min(1, commands so far / (0.5 × budget)), set at the start of each update.
  - An exposure ramp is a **no-op** at dead-end exposure 0, so it is not applied.
  - Evaluation always uses the full costs.
- **History borrowing (history arms):** each stream independently uses, with probability 0.2 (v.1's
  `BORROWED_SHARE`), the history table of another training run. The recent-error factor is then scored
  against this stream's own commands, as in v.1. NoHistory draws no random numbers for this.
- **Checkpoint:**
  - 10 validation checks, evenly spaced in processed commands.
  - The best check is the one with the highest per-stream E1, then P1. On a tie, the earliest wins.
  - The checks use `SELECT_REPEATS` repeats of every validation bundle.
  - The metric, the repeats and the update are stored.
- **Resume:** state is saved at every validation check (models, optimisers, value normaliser, RNGs,
  in-flight bundles, bundle generator). A resumed run equals an uninterrupted run (tested for both a
  history arm and a NoHistory arm). A digest detects interrupted writes and damaged state.
  The cell identity fingerprints the commands, ordered source rows, recorded zones and goal flags as well as code.
  Production checks the encoder record against its requested architecture, fold, seed, location, update cap and the identity of its original training and validation windows.

## 8. Outcomes (per evaluated bundle row; summaries show numerators and denominators)

- E1 per stream (engaged commands).
- P1 per eligible stream (protected = ended without reaching the goal).
- **Joint protection:** all eligible streams of the bundle protected, over bundles with at least one
  eligible stream.
- Depth, exposure.
- Cost per tick, per command and per bundle.
- Executed high agent-ticks.
- Same-zone ticks, multi-stream ticks.
- High requests, grants and budget denials. A **capacity block** is counted separately: a partner zone
  existed but was full.
- Useful vs idle high responses: did a command arrive in that zone in that tick?
- Handoff reservations, redirects, redirected engagements, chains, dead ends, dead-end exposures.

Arms are compared **paired by fold and seed**, on identical bundle keys.
