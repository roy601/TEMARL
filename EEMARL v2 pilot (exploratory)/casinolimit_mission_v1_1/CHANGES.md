# Mission v1.1: changes against v1.0 (2026-12-24)

v1.0 (`../casinolimit_mission/`, Tushit Roy, commit 58b7df5d4) is unchanged and its results are still reproducible.
All v1.1 results come from development data: the validation attackers of the five legacy folds.

| # | v1.0 | v1.1 | Problem it fixes |
|---|---|---|---|
| 1 | The attacker moves through a synthetic stage ladder, advancing at command index L*(j+1)/5 | Each command runs on its **recorded** CasinoLimit machine | Progression had no relation to what the attacker did |
| 2 | The target is the Admin asset, fixed for every attacker | Each attacker's target is the **deepest machine it actually reached**: the machine of its last first arrival. 65 of 114 runs are eligible (target bastion 41, meet 18, intranet 6). A breach is an unengaged production command on the target, the CAM-LDS P1 rule with goal_steps 1 | P1 grounded in the trace instead of a counter |
| 3 | An oracle `mission_attempt` sensor told agents when an attempt happened | **Removed.** Observations are past and local only: sessions whose last command ran here, local decoy sessions, the last 16 local technique sets, last tick's local commands, inbox, own last action and own last send. Rules raise an alert on last tick's Lateral Movement or Initial Access command | Information leak; the encoder had no role |
| 4 | Engagement probabilities 0.05 to 0.75 were set by hand | CasinoLimit world model: rho = max payoff over the command's techniques (casinolimit_d1 payoff, exported to `payoff_cl.json`), exposure beta (1 - rho) with beta 0.2, dead-end exposure beta, costs 0 / 0.1 / 0.5 / 0.1 / 0.1 / 0.5 | E1 and cost now share one engagement model with the other CasinoLimit results (the world still differs: three concurrent attackers, mission rules) |
| 5 | Containment ended the stream | **Post-containment phase:** a contained attacker stays in the decoy until it detects the deception or its recording ends. The `end_at_containment` setting keeps v1.0's behaviour | Containment removed engagement by construction (E1 -6) |
| 6 | Handoffs went to the ring successor only | Any other zone executing a high response can receive, chosen by a draw, at most one new handoff per zone per tick (the CL world's rule). Messages are zone-to-zone preparation requests delivered one tick later | Removed the imposed ring |
| 7 | Rules: independent_local, independent_patrol, coordinated_messages | Adds null_policy, best_fixed (always decoy_network_resource), centralized_rule (one controller sees all four local observations), and oracle_reference (knows which streams have not yet reached their target; future information, reference only) | Fairer comparison and a headroom reference |
| 8 | Settings: primary, no_messages, no_handoffs, K4 | Adds K2, end_at_containment, response_5, response_20, no_hardening, no_full_emulation | Sensitivity checks on the new assumptions |

## Two assumptions added during development, after a first audit gave P1 of about 0 for every rule

Both were added after looking at development results. Both are switchable and reported as sensitivity settings.

1. **Full emulation in a decoy host** (`decoy_full_emulation`).
   - *What it does:* a zone executing a high response (environment or persona) engages a decoyed command with the best decoy's rho for that command.
   - *Why:* without it, Discovery commands (63% of all commands) engage at 0.1 inside a decoy. Containment almost never happened: 1.6% for coordinated_messages.
   - *What it represents:* a high-interaction honeypot is a full fake host, so it can answer any command.
   - *Effect when switched off:* every rule's P1 is ≤ 0.09.
2. **Incident-response hardening** (`response_commands` = 10).
   - *What it does:* once an attacker has spent 10 commands in decoys, its target is hardened and cannot be breached.
   - *Why:* deception buys defenders time to respond. Without this, an escaped attacker is burned and breaches on reaching the target, which left P1 at about 0.08 even for the best rules.
   - *Sensitivity:* P1 for coordinated_messages is 0.35 with R = 5, 0.27 with R = 20, and 0.08 with no hardening.

## Choice of alert tactics

Lateral Movement and Initial Access are the ATT&CK tactics of moving to another host. The share of these tactics was checked over all runs:

| Tactic | Share of all commands | Share of the 3 commands before a new-machine arrival |
|---|---:|---:|
| Lateral Movement | 0.10 | 0.44 |
| Initial Access | 0.014 | 0.18 |

That check used every run, test attackers included. The alert is a fixed rule of the hand-written reference policies, not a learned parameter.
