# Concurrent replay simulator, engineering version 0.2 (exploratory, 2026-12-18)

Two distinct recorded attacks are replayed at the same time against the same four zone agents. This folder holds the simulator, its tests, and a heuristic check with no learning.
- Nothing in `EEMARL v.1` is changed.
- The per-command rules are copied from `eemarl/envs/env.py`. A test checks them against v.1: one stream with K=2 and dead-end 0.4 gives exactly the v.1 episode, step by step.
- **This is exploratory work, started after the final v.1 test was opened and seen.** Response effects and the overlap of two attacks are simulated, not observed.
- **There is no training interface yet.** Concurrent MAPPO or IPPO cannot be trained here.

| File | What it is |
|---|---|
| `sim.py` | the simulator and its four rules (version 0.2) |
| `heuristics.py` | one joint rule with four switchable parts; 24 combinations |
| `compare.py` | the heuristic comparison, written to `results/v0.2/`; `python compare.py verify` recomputes every saved number |
| `test_sim.py` | 15 tests |

Version 0.1 results (`results/HEURISTICS.md`, `results/heuristics.json`, commit `fa969e0c3`) are kept unchanged but superseded. Its terminal-lure rule and its wording were wrong (see below).

## The four rules

| Rule | Decision |
|---|---|
| **1. Same zone** | Each zone executes one response per tick. With two streams in one zone, that response applies to both commands. Each command's engagement, exposure and dead-end draws use its own stream's uniforms. |
| **2. Shared high slots** | At most K zones execute a high response per tick (primary K=1). Requests are served in rotating zone-ID priority, `(t + j) mod 4`, as in v.1. A denied request falls back to ordinary, as in v.1. A slot lasts one tick (1-tick hold). |
| **3. Lure partners** | A lure needs a handoff only if it was not exposed and the stream has a next command. Only such a lure reserves a partner: another zone executing high in the same tick, at most `partner_capacity` handoffs each (primary 1). Without an open partner it is a dead end, with the dead-end exposure draw (primary 0; v.1 used 0.4). **A terminal or exposed lure reserves nothing and blocks no one**: with a partner zone nothing happens, without one it is a dead end with the dead-end draw, exactly as in v.1. |
| **4. Protection (P1)** | Per eligible stream (v.1's `p1` flag): protected only if the stream ended without completing its goal. An unfinished stream is never counted as protected, and scoring an unfinished episode raises an error. |

Exposure, goal progress, the depth set and the chain state are per stream. The response cost is charged once per tick for the four executed responses.

**Version 0.2 correction (rule 3).** In 0.1 a terminal lure (the stream's last command) also reserved partner capacity, although no handoff can follow. That could block another stream's real handoff. The review found 3,472 terminal allocations with 17 capacity blocks. After the fix, the 0.1 headline numbers moved very little: at most 0.00025 E1, 0 P1 and 0 cost per episode; capacity blocks and dead ends changed by at most 0.03 per episode.

The simulator counts per stream: lure engagements, terminal lures, exposed lures, handoffs reserved, redirects, redirects engaged, lure chains, dead ends, capacity blocks and dead-end exposures.

## Tests (`python test_sim.py`, 15 pass)

- One stream, K=2, dead-end 0.4: rewards, events and final statistics equal v.1's `EEMARLEnv` over 30 episodes with random actions. The only allowed difference is the `wired` field of a terminal lure. It did not occur in these 30 episodes, so the dedicated tests below cover it.
- Same zone: one response is applied to both commands.
- Budget: K is respected, the rotating priority holds, and denied requests are counted.
- Partner capacity: two lures with one partner give one handoff and one capacity block; with capacity 2 both are handed off; reservations, redirects, engaged redirects and chains are counted separately.
- A terminal lure reserves nothing (also in the same zone and with the input order swapped); an exposed lure reserves nothing; a terminal lure without a partner is a dead end as in v.1.
- Rules and reset reject bad K, capacity, dead-end probability, offsets, duplicate runs and inconsistent specs.
- Dead-end exposure is 0 or 1 as set; protection is scored only on finished episodes.
- For all 24 rules: swapping the input order of the streams gives identical results.
- The view holds only the command executed last.
- The `allowed` rules run with nothing but the response scores and the view; the privileged levels fail that test, as they should.
- Every rule stays within K, for K=1 and K=2, so the simulator never has to deny a request.
- `rotating/ordinary/none` gives exactly the actions the simulator's own budget rule would execute.
- Each switch changes only its own part (hand-made wants with known answers).

A one-off check (not in the test file) confirmed that the five 0.1 rules equal their 0.2 combinations, action for action (27,155 decisions, 0 differences).

## Heuristic comparison (`python compare.py`, about 2 minutes with 4 processes)

**Data**
- The validation splits of S2, S3 and S6 are the only splits with more than one run: 4 distinct attacks (`1_autostart_localaccount`, `2_cron`, `3_ssh_apt`, `6_macro_binary`). No test split is read.
- They give 6 pairs. **The pairs share attacks, so they are not 6 independent samples.** "Pairs higher / lower" below is a description, not a test.
- 17 synthetic start schedules per pair (offsets 0 to 8) and 20 uniform draws per run. **These draws are repeats of the same 4 attacks, not new attacks.**
- 24 rules × 4 settings × (6 pairs × 17 × 20 + 4 runs alone × 20) = 203,520 episodes. Every episode row is saved (`results/v0.2/episodes_<setting>.json.gz`).
- `summary.json` carries a fingerprint of the data, the draws, the configuration and rules, the v.1 execution code and the local code. `python compare.py verify` checks the file hashes, row counts, labels and ranges, and recomputes every aggregate and contrast from the rows. It also fails if the code or data changed since the run. A second run gave byte-identical files.

**The rules.** One joint rule with four parts (`heuristics.py`):

| Part | Values |
|---|---|
| information and local response rule (held constant within a comparison) | `allowed`: the command executed last, as v.1 agents see it · `current`: PRIVILEGED, the current command · `current_goal`: PRIVILEGED, also which current commands are goal commands in their target zone, and the zone answers those first |
| slot allocation | `rotating` (the simulator's own rule) · `priority` (goal commands first if known, then larger score margin) |
| denied high want | `ordinary` (as v.1) · `cheap` (the best cheap response) |
| partner provision | `none` · `provide` (an idle zone acts as a lure partner if a slot is left) |

`independent` = rotating / ordinary / none. The **joint rule** = priority / cheap / provide (0.1 called it "coordinated").
- The privileged levels are **privileged-information references**: they are neither policies nor proven upper bounds. They are not optimal planners, and a learned policy could do better or worse.
- The joint rule's parts need the agents to share their wants before acting. So it is a centralised reference, not a decentralised policy.

**Results, primary setting (K=1, 1-tick hold, dead-end 0).** E1 is per stream, P1 per eligible stream, cost per episode. "Together / alone": both streams at once / each stream replayed alone.

| Rule | E1 together / alone | P1 together / alone | Both eligible streams protected | Cost |
|---|---|---|---|---|
| allowed, independent | 6.16 / 6.96 | 0.030 / 0.025 | 0.000 | 8.85 |
| allowed, joint rule | 6.26 / 6.94 | 0.025 / 0.025 | 0.000 | 10.52 |
| current, independent | 13.06 / 16.84 | 0.378 / 0.550 | 0.100 | 10.41 |
| current, joint rule | 13.39 / 17.10 | 0.379 / 0.550 | 0.109 | 13.35 |
| current_goal, independent | 13.10 / 16.84 | 0.437 / 0.550 | 0.175 | 9.20 |
| current_goal, goal-first slot only | 13.56 / 16.84 | 0.510 / 0.550 | 0.248 | 9.46 |
| current_goal, joint rule | 13.99 / 17.10 | 0.504 / 0.550 | 0.243 | 13.21 |

**One part changed at a time** (information and local rule constant; paired by pair, schedule, draw and stream; brackets: pairs higher / lower of 6 dependent pairs):

| Change | Setting | E1 | P1 | Cost |
|---|---|---|---|---|
| current_goal: slot only (goal-first vs rotating) | primary | +0.46 (3/1) | **+0.073 (4/0)** | +0.26 |
| current_goal: denied → cheap only | primary | +0.19 (3/2) | +0.013 (3/2) | +0.36 |
| current_goal: partner provision only | primary | +0.55 (5/0) | +0.010 (5/0) | +3.58 |
| current_goal: all three (joint rule) | primary | +0.89 (5/1) | +0.067 (5/1) | +4.01 |
| current: slot only (margin priority vs rotating) | primary | −0.25 (0/4) | −0.026 (0/4) | −0.10 |
| current: all three | primary | +0.32 (4/2) | +0.001 (4/2) | +2.94 |
| allowed: all three | primary | +0.10 (4/2) | −0.006 (2/2) | +1.67 |
| current_goal: partner provision only | K=2, dead-end 0 | +0.65 (6/0) | +0.012 (5/0) | +3.75 |
| current_goal: slot only | K=1, dead-end 0.4 | +0.61 (4/0) | +0.065 (4/0) | +0.27 |
| current_goal: partner provision only | K=1, dead-end 0.4 | +5.11 (6/0) | **+0.249 (6/0)** | +3.56 |
| current_goal: all three | K=1, dead-end 0.4 | +5.44 (6/0) | +0.303 (6/0) | +3.99 |
| current_goal: partner provision only | K=2, dead-end 0.4 | +5.53 (6/0) | +0.264 (6/0) | +3.77 |

Information contrasts (independent rule): current vs allowed, primary: +6.90 E1, +0.348 P1 (6/0), +1.56 cost. current_goal vs current changes the local rule too: +0.04 E1, +0.059 P1 (4/2), −1.21 cost.

All 24 rules, all settings and all contrasts (with E1, P1, joint protection, cost, cost per tick, executed high agent-ticks, unserved high wants, capacity blocks, reservations, engaged redirects, chains, dead ends and terminal lures) are in `results/v0.2/HEURISTICS.md` and `summary.json`.

## Reading (descriptive; 4 attacks, simulated effects)

1. **Concurrency costs protection in this simulator.** With the current command and goal commands known, the independent rule protects 0.550 of eligible streams alone and 0.437 together.
2. **In the primary setting the P1 gain comes from goal-first slot allocation.**
   - Slot allocation alone gives +0.073 P1 (4 pairs higher, 0 lower) at +0.26 cost. That recovers about two thirds of the 0.113 concurrency loss.
   - Partner provision and cheap fallback add little P1 (+0.010, +0.013) and most of the cost (+3.58 for partners).
   - The full joint rule (+0.067) is no better than the slot change alone.
   - Margin-based priority without goal information lowers P1 (−0.026, 0/4). Coordination helps P1 here only when it is aimed at protection.
3. **With K=2 and two streams the budget never binds** (0 unserved high wants). Slot allocation and the denied fallback then change nothing; only partner provision acts.
4. **With dead-end 0.4, partner provision dominates** (+0.25 to +0.26 P1, 6/0, about +5 E1).
   - This effect also exists for a single stream: alone, current_goal P1 is 0.200 without partners and 0.550 with them.
   - So it is mainly the v.1 lure mechanic, not a concurrency effect.
5. **These particular `allowed` rules performed poorly** (P1 about 0.03, even alone). They react to the command executed last. This shows that these rules are too late; it does not show that allowed information cannot reach P1.
   - Predicting the current command from history is one route; others (for example a rule that anticipates the next command's zone) were not tried.
   - The privileged levels show what these response rules do *with* that information; they are not bounds.
6. **Coordination costs more** in every setting, mostly from partner high responses.

## What this means for the next step (MAPPO vs IPPO in this world)

- In this simulator, coordination can raise P1 at the same budget only when it allocates the shared slot toward goal commands (primary), or provides lure partners (dead-end 0.4). Both need knowledge of which current command threatens the goal: privileged here, to be predicted by a learned policy.
- Whether a centralised critic (MAPPO) learns this better than IPPO is not tested. It needs the training interface below.
- **Dead-end value.** The decisions pasted with the 2026-12-18 review set 0 as primary and 0.4 as a sensitivity. With 0, the coordination signal is the goal-first slot (+0.07 P1). With 0.4, it is partner provision (+0.25 P1), which mostly exists without concurrency too.

## Not done yet

- **No training interface.** It needs per-agent observations, the history input for two streams, the reward per tick, and a matching evaluation. Until then concurrent MAPPO or IPPO cannot run.
- **No evidence beyond these 4 traces.** Path C (new run-grouped train, validation and held-out test bundles) is needed for that.
- **No allowed-information rule that predicts the current command.**
- The "40% same zone / 40% slot" attribution of the 0.1 README was a one-off diagnostic that cannot be reproduced from saved code. It is withdrawn.
