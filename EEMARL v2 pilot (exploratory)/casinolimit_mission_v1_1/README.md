# CasinoLimit mission v1.1: a synthetic protection task on recorded movement

**Status:** development environment and rule audit (2026-12-24). It contains no training, no learned policy and no held-out result. What changed from v1.0 and why is in [CHANGES.md](CHANGES.md).

## Why

CasinoLimit records no attacker goal, so P1 cannot be measured on it directly. This environment defines a synthetic but trace-grounded objective:

- **Target.** Each attacker's protected target is the deepest machine it actually reached in its recording.
- **Breach.** An unengaged command on that machine while the attacker is in production.
- **Protection.** Defenders protect the target by luring the attacker into a prepared decoy host before it gets there, then keeping it engaged.

## World

- **Streams.** Three recorded attackers run at the same time. Each live stream runs one recorded command per tick, on its recorded machine (start, bastion, meet, intranet; zone labels DMZ, LAN, User, Admin). Commands are never invented or repeated.
- **Agents.** There are four zone agents, each with one response per tick: null, network_resource, environment, credential, file or persona.
  - environment and persona are *high* responses. K of them execute per tick; the others fall back to null by rotating priority.
  - credential and file are *lures*.
- **Engagement.** A command is engaged with probability rho = max over its techniques of the CasinoLimit payoff ([payoff_cl.json](payoff_cl.json), exported from `casinolimit_d1/cl_world.py`; `python export_payoff.py check` re-derives it).
  - An engagement exposes the deception with probability 0.2 (1 - rho).
  - An exposed (burned) attacker is never engaged again.
- **Handoff.** An engaged lure moves the attacker's next command into the decoy of a zone that is executing a high response that tick. Each zone takes at most one new handoff per tick. With no prepared zone, the lure is a dead end and causes exposure with probability 0.2.
- **Decoy.**
  - A visit lasts 3 commands. 2 engagements contain the attacker.
  - A contained attacker stays in the decoy until it detects it or its recording ends.
  - In a decoy, every command risks exposure.
  - A high-responding zone serves any command with the best decoy's rho (full emulation).
  - Exposure sends the attacker back to its recorded path, burned.
- **Hardening.** After 10 commands spent in decoys, the attacker's target is hardened. This is the incident-response time that deception buys.
- **Costs.** 0, 0.1, 0.5, 0.1, 0.1 and 0.5 per zone per tick, plus 0.01 per message.
- **Messages.** Zone-to-zone preparation requests, delivered one tick later.

## What agents see

Only past, local information:

- sessions whose last command ran in this zone;
- sessions in this zone's decoy;
- the last 16 local technique sets;
- last tick's local commands;
- received requests;
- the zone's own last action and own last send.

Agents never see future commands, targets, other zones' history or the random draws. Tests check this by perturbing future commands and by running the rules without access to hidden state.

## Metrics

| Metric | Definition |
|---|---|
| P1 | Protected eligible streams / eligible streams. Eligible = the attacker reached a new machine: 321 of 540 audit streams |
| E1 | Engaged commands per stream, with the part in decoys shown separately |
| depth | Distinct engaged techniques per stream |
| cost/bundle | Total cost of one bundle |
| cost/engaged | Total cost / total engagements |
| Other counts | Exposure, containment, hardening, handoffs, dead ends |

## Primary development result (K = 1, 180 bundles: 5 folds × 12 bundles × 3 draws)

| Rule | P1 | E1 | depth | cost/engaged |
|---|---:|---:|---:|---:|
| best_fixed | 0.009 | 18.53 | 7.06 | 0.726 |
| independent_local | 0.003 | 15.51 | 6.53 | 0.346 |
| independent_patrol | 0.028 | 12.75 | 5.91 | 1.270 |
| **coordinated_messages** | **0.315** | **20.14** | **7.39** | 0.492 |
| centralized_rule | 0.336 | 19.72 | 7.45 | 0.536 |
| oracle_reference (uses the future) | 0.427 | 20.02 | 7.42 | 0.874 |

Full tables, sensitivity settings and per-fold differences are in [results/SUMMARY.md](results/SUMMARY.md).

## Commands

```
python run_audit.py selftest     # 19 unit tests
python run_audit.py run          # 12,600 evaluations, about 30 s, standard library only
python run_audit.py verify       # full deterministic replay of every evaluation + summary
python export_payoff.py check    # payoff_cl.json equals casinolimit_d1's table (needs numpy/torch)
```

## Limits

- The target, hardening, full emulation, containment thresholds and alert tactics are modelling assumptions. The data supplies only the commands, their techniques and their machines.
- These are development results on previously analysed attackers. Independent evaluation needs the held-out attackers of each fold after the environment and the learning protocol are fixed.
- The reference rules are hand-written. A learned policy (IPPO / MAPPO with counterfactual credit) is the next step.
