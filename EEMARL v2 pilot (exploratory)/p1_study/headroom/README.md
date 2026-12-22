# Headroom analyses behind pilot 2 (development data, 2026-12-22)

**Question.** Is there a P1 gain in the multi-front world that MAPPO (a central critic) can get and IPPO cannot,
at the same E1?

These are exploratory scripts, run on the CPU PC (one process each). They use development data only: the training
or select runs of MF1 and MF4, with development seed 100. No script reads a fold's evaluation (held-out) runs.

The hand rules are **privileged**: they see the current command and its goal flag. They are references, not proven
upper bounds. The scripts have no tests and are not part of any cell identity.

## Answer

No. The team part of P1 is already learned by both learners, and the part that is left is per honeypot.

| channel | measured (select MF1 / MF4 unless noted) | output |
|---|---|---|
| lure partner provision (a partner zone runs high so an engaged lure does not dead-end) | rule P1 +0.175 / +0.219 over no provision; training runs +0.186 / +0.085. The learners already do this: dead-end losses of 360 eligible attacks, IPPO 13 / 7, MAPPO_CF 1 / 8 | `f_*.txt`, `f*t.txt`, `a2_*.txt` |
| who gets the 2 high slots (priority) | +0.02 to +0.04; a denied request answered cheap: about 0; the K limit never binds for these rules | `f_*.txt` |
| deliberate lure relay of goal commands | -0.003 to +0.006 | `r_*_select.txt` |
| one honeypot engaging attacks in transit to another zone (only S3 moves) | P1 -0.005 to +0.014 at E1 -0.7 to -2.3; score thresholds 0.5-0.9 change nothing | `u1s`, `u4s` (select), `u1t`, `u4t` (training) |
| slot hand-over at DMZ goal commands | both slots held by other zones in 0.00 of DMZ goal commands | `o_*.txt` |
| reference: independent vs joint rule (both privileged) | P1 0.314 / 0.239 vs 0.511 / 0.469 | `r_*_select.txt` |

**Where P1 is lost instead.** For LAN and User targets, learned P1 is above the joint rule or at most 0.033 below it.
The gap is DMZ: 0.19-0.37 against 0.50-0.53. It comes from goal commands the DMZ honeypot does not engage while the attack is
still unexposed (`a2_*.txt`). At DMZ goal commands the actors choose a response scoring 0.76-0.82; the best scores
0.90. LAN and User are answered at 0.900 already (`rp_*.txt`).

An oracle on top of the development actors answers every goal command with the best response (`oracle.py`,
`o_*.txt`). Only goal commands that are not redirected are covered.

| fold, learner | P1 actor -> oracle | E1 actor -> oracle |
|---|---|---|
| MF1 IPPO | 0.478 -> 0.522 | 10.64 -> 11.16 |
| MF1 MAPPO_CF | 0.500 -> 0.558 | 11.69 -> 12.29 |
| MF4 IPPO | 0.383 -> 0.478 | 10.46 -> 10.91 |
| MF4 MAPPO_CF | 0.375 -> 0.494 | 11.15 -> 11.84 |

The MAPPO_CF - IPPO P1 gap moves from +0.007 to +0.026 on average. That is one seed, well inside seed noise: step 5
saw P1 of the same arm vary by about 0.10 across seeds. Only the DMZ honeypot sees a DMZ attack, so no teammate and
no central critic adds this information.

A ridge probe from the history row to the response scores, fitted on training runs (`rp_*.txt`), picks the best
response at DMZ goal commands in MF4 (score 0.900). In MF1 it picks hardly better than the actors (0.822 vs 0.815),
and the first goal command is not predictable (0.700). That is the case for pilot 2's teacher, given to both
learners alike. The samples are small: 14-16 goal commands per fold.

## Files and how they were run

From `EEMARL v2 pilot (exploratory)/p1_study`, with `MF=../multifront`:

| script | what | command | output |
|---|---|---|---|
| `goals.py` | goal-command structure of the runs (data only) | `python headroom/goals.py $MF` | printed |
| `dev_actors.py` | the development actors: multi-front trainer, full budget, seed 100 (CPU: 13-19 min each) | `python headroom/dev_actors.py $MF MF1 MAPPO_CF 100 2 headroom/dev_actors` (also IPPO, MF4) | `dev_actors/*.json` curves; the `.pt` weights stay on the computer (git-ignored) |
| `factorial.py` | privileged rules, one part of coordination switched at a time | `python headroom/factorial.py $MF MF1 select 120` (training: `train 216`, MF4 `train 156`) | `f_MF*.txt`, `f1t.txt`, `f4t.txt` |
| `relay_rules.py` | lure relay of goal commands | `python headroom/relay_rules.py $MF MF1 select 120` | `r_MF*_select.txt` |
| `attrib.py` | losses per target zone and exposure place, development actors | `python headroom/attrib.py $MF MF1` | `a2_MF*.txt` |
| `upstream.py` | the cross-honeypot channel (attacks in transit) | `python headroom/upstream.py $MF MF1 select 120` | `u1s`, `u4s`, `u1t`, `u4t` |
| `respprobe.py` | is the best response to the coming goal command in the history? | `python headroom/respprobe.py $MF . MF1` | `rp_MF*.txt` |
| `oracle.py` | development actors + best answers at goal commands; slot hand-over | `python headroom/oracle.py $MF MF1 MAPPO_CF` | `o_MF*_*.txt` |

`factorial.py` and `upstream.py` give training-run bundles uniforms by setting
`B.PURPOSE["train"] = 74_000_000` inside their own process only. No file of `multifront/` is changed.
`respprobe.py` run from this folder on 2026-12-22 reproduced `outputs/rp_MF4.txt` exactly.
