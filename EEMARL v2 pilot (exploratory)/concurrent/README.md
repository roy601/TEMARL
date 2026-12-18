# Concurrent replay simulator, engineering version 0.1 (exploratory, 2026-12-18)

Two distinct recorded attacks are replayed at the same time against the same four zone agents. This folder holds the simulator, its tests, and a heuristic check with no learning.
- Nothing in `EEMARL v.1` is changed.
- The per-command rules are copied from `eemarl/envs/env.py`. A test checks them against v.1: one stream with K=2 and dead-end 0.4 gives exactly the v.1 episode, step by step.

| File | What it is |
|---|---|
| `sim.py` | the simulator and its four rules |
| `heuristics.py` | the reference rules (allowed and privileged) |
| `compare.py` | the heuristic check, written to `results/` |
| `test_sim.py` | 9 tests |

## The four rules

| Rule | Decision in version 0.1 |
|---|---|
| **1. Same zone** | Each zone executes one response per tick. With two streams in one zone, that response applies to both commands. Each command's engagement, exposure and dead-end draws use its own stream's uniforms. |
| **2. Shared high slots** | At most K zones execute a high response per tick (primary K=1). Requests are served in rotating zone-ID priority, `(t + j) mod 4`, as in v.1. A denied request falls back to ordinary, as in v.1. A slot lasts one tick (1-tick hold). |
| **3. Lure partners** | A successful lure needs a partner: another zone executing high in the same tick. Each partner takes at most one handoff per tick. Lures are served in rotating zone order, then rotating stream order. Without an open partner, the lure is a dead end, with an extra exposure risk (primary 0; v.1 used 0.4). The simulator counts separately: partner found, handoff engaged (the redirected command was engaged), chain (engaged with a high response), dead end, and capacity block. |
| **4. Protection (P1)** | Per eligible stream (v.1's `p1` flag): protected only if the stream ended without completing its goal. Each stream executes one command per tick, so no command waits in a queue. An unfinished stream is never counted as protected, and scoring an unfinished episode raises an error. |

Exposure, goal progress, the depth set and the chain state are per stream, because each stream is a different attacker. The response cost is charged once per tick for the four executed responses.

## Tests (`python test_sim.py`, all 9 pass)

- One stream, K=2, dead-end 0.4: rewards, events and final statistics equal v.1's `EEMARLEnv` over more than 30 episodes with random actions.
- Same zone: one response is applied to both commands.
- Budget: K is respected, the rotating priority holds, and denied requests are counted.
- Partner capacity:
  - two lures with one partner give one handoff and one capacity block;
  - with capacity 2, both lures are handed off;
  - partner found, handoff engaged and chain are counted separately.
- Dead-end exposure is 0 or 1 as set.
- Protection: the goal completed gives not protected; an unfinished episode cannot be scored.
- Swapping the input order of the streams gives identical results, for every heuristic.
- The view holds only the command executed last.
- The allowed heuristics run with nothing but the response scores and the view; the privileged ones fail that test, as they should.
- The coordinated rules never request beyond K.

## Heuristic check (`python compare.py`, about 90 s)

**Data**
- The validation splits of S2, S3 and S6 are the only splits with more than one run: 4 distinct attacks, 6 pairs. No test split is read.
- 17 start schedules per pair (offsets 0 to 8), 20 uniform draws per run, matched across all heuristics and settings.
- This reuses the same 4 traces many times. It is an engineering check of the rules and the workload, not evidence about attacks in general.

**Heuristics** (all respond to the command's response scores):

| Heuristic | Information | Rule |
|---|---|---|
| independent | allowed: the command executed last in its own zone, and announced redirects | each zone asks for its own best response; the budget rule decides |
| coordinated | allowed (same) | the zones join their wants: slots go by score margin; a denied zone uses its best cheap response instead of ordinary; idle zones become lure partners |
| independent_privileged | sees the current command (sealed from learned policies) | as independent |
| coordinated_privileged | as above | as coordinated |
| protection_first_privileged | as above, and sees which commands are goal commands in their target zone | as coordinated, but a zone with a goal command answers that command, and goal zones get the slots first |

The privileged rows are ceilings, not policies. A learned policy can at best approach them by predicting the current command from history.

**Results.** E1 is per stream. For E1 and P1, the first number is with both streams together and the second is with each stream alone. Cost is per episode.

Primary setting (K=1, 1-tick hold, dead-end 0):

| Heuristic | E1 | P1 | Cost | Partner found for engaged lures |
|---|---|---|---|---|
| independent | 6.16 / 6.96 | 0.030 / 0.025 | 8.85 | 0.19 |
| coordinated | 6.26 / 6.94 | 0.025 / 0.025 | 10.52 | 0.88 |
| independent_privileged | 13.06 / 16.84 | 0.378 / 0.550 | 10.41 | 0.17 |
| coordinated_privileged | 13.39 / 17.10 | 0.379 / 0.550 | 13.35 | 0.92 |
| protection_first_privileged | 13.99 / 17.10 | **0.504** / 0.550 | 13.21 | 0.90 |

Paired differences, matched by pair, schedule and draw. "Pairs better" counts the 6 attack pairs, which are the real units.

| Contrast | Primary (K=1, dead-end 0) | K=2, dead-end 0 | K=1, dead-end 0.4 | K=2, dead-end 0.4 (v.1 values) |
|---|---|---|---|---|
| coordinated − independent, P1 | −0.006 (2/6) | −0.007 (1/6) | +0.005 (3/6) | +0.004 (3/6) |
| coordinated − independent, E1 | +0.10 (4/6) | −0.04 (3/6) | +1.09 (6/6) | +0.93 (5/6) |
| privileged: coordinated − independent, P1 | +0.001 (4/6) | +0.010 (4/6) | +0.181 (6/6) | +0.201 (6/6) |
| privileged: protection-first − independent, P1 | **+0.126 (5/6)** | +0.074 (5/6) | +0.289 (6/6) | +0.252 (6/6) |
| privileged: protection-first − independent, E1 | +0.93 (5/6) | +0.72 (6/6) | +4.61 (6/6) | +4.63 (6/6) |
| privileged: protection-first − independent, cost | +2.80 | +2.55 | +3.08 | +2.86 |

All numbers are in `results/HEURISTICS.md` and `results/heuristics.json`.

## Reading

1. **The workload exists.**
   - With K=1, about 0.09 high requests per tick are denied.
   - In 16% of ticks both streams are in the same zone.
   - Even with perfect information, running two attacks together lowers P1 from 0.55 (each alone) to 0.38.
   - Of the streams protected alone but lost together, about 40% are lost to the same zone, about 40% to the slot, and the rest to an earlier exposure. This was a one-off diagnostic and is not in `compare.py`.
2. **The allowed heuristics cannot test P1.**
   - They react one command late and protect almost nothing (P1 0.025), even alone. The privileged reference reaches 0.55 alone.
   - So protection depends first on predicting the current command. That is the history encoder's job, not the slot rule's.
3. **Coordination raises P1 only when it aims at protection.**
   - Primary setting: joining wants by score margin gives no P1, even with perfect information (+0.001).
   - Giving the zone response and the slot to goal commands first recovers most of the concurrency loss: +0.126 P1, 5 of 6 pairs, at about +2.8 cost per episode.
4. **The dead-end rule decides how much lure partners are worth.**
   - With dead-end 0.4, a lure without a partner can expose the deception. Partner provision then matters a lot: privileged coordination gives +0.18 P1 and +4.1 E1, 6 of 6 pairs.
   - With dead-end 0 (the proposed primary), partners matter little, and the gain must come from slot and same-zone choices.
5. **Coordination costs more** in every setting: +1.5 to +3 per episode, mostly from partner high responses.

## What this means for the next step (MAPPO vs IPPO in this world)

- There is room for coordination to raise P1 at the same budget. The ceiling is +0.13 P1 in the primary setting and +0.25 to +0.29 with dead-end 0.4.
- But that gain needs two things a learned policy must supply:
  - predicting which command threatens the goal (history);
  - aiming the shared slot at it (the coordination a centralised critic could teach).
- A margin-style coordination learned without a protection aim would not raise P1 here.
- **Decision for the user:** the primary dead-end value, 0 or 0.4.
  - Dead-end 0 removes the exposure confound, but also most of the partner channel.
  - Dead-end 0.4 is v.1's value, and there partner coordination is the larger effect.

## Not done yet

- **No training interface yet.** It would need per-agent observations, the history input of two streams, and the reward per tick.
- **No evidence beyond these 4 traces.** Path C (new run-grouped train, validation and held-out test bundles) is needed for that.
- **No allowed-information heuristic that predicts the current command.** Such a rule could test protection without privileged information.
