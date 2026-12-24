# Mission v1.2: changes against v1.1 (2026-12-25, development)

v1.1 is unchanged in `../casinolimit_mission_v1_1/` (commit a0661c339). Its learning study (`../casinolimit_mission_learn/`)
is unchanged as well. The evidence that motivated each change comes from that study's development run and from the
diagnosis that followed it.

| # | v1.1 | v1.2 | Why (evidence) |
|---|---|---|---|
| 1 | A lure hands the attacker to another zone that is *executing* a HIGH decoy. The zones agree on this through an announce-then-act message one tick earlier. | An engaged lure diverts the attacker into a shared pool of K high-interaction decoy hosts (SDN or firewall redirection to a honeynet), if a slot is free. With no free slot the lure is a dead end (exposure β). | Under PPO the sender stopped announcing ("unravelling": send-given-alert fell from 1.0 to 0.86 for IPPO, 0.29 for MAPPO_CF and 0.0 for IPPO_CF). The handshake was a protocol we invented; real deception platforms redirect to a decoy pool. |
| 2 | Hardening after 10 decoy commands. | Hardening after `harden_minutes` (primary 30) of *recorded* attacker time in the pool. Each command's duration is the gap to the next recorded command. The last command, or one with a missing time, gets the run's median gap. | 10 commands is a median of 11.3 min, but with a wide spread (IQR 5.6–25.2). SOC response is bounded by time, not by a command count. The timestamps were checked: 8,201 commands, none missing, no negative gaps, 81 gaps over 1 h. |
| 3 | K cap on executed HIGH responses (primary K = 1); partner capacity 1. | No cap on production responses. The scarce resource is the K pool slots (primary 1), at 0.5 per occupied slot per tick. | The pool is the real scarce resource of a redirect architecture. |
| 4 | Zone-to-zone messages. | No messages. Every zone sees the orchestrator's free-slot count (`pool_free`). | Without a handshake there is nothing to announce. Pool status is what a redirect controller exposes. |
| 5 | Alert = fixed tactic rule (Lateral Movement or Initial Access). | Optional `scorer(run_id, index)` per observed session, computed from that session's past commands only. Signals: tactic (the v1.1 alert, per session), random (control), bag and seq predictors (`anticipate.py`), and two references that use the future (oracle, oracle_ever). | v1.1 left no place for an encoder. The frontier needs a past-only anticipation signal, and an equal-rate random control to measure its information value. |
| 6 | Fixed rule modes (null, best_fixed, independent, coordinated, centralized, oracle). | Rule families: independent or centralized × signal × threshold × idle response, plus best_fixed and null. Budget B = best_fixed cost per bundle. Frontier values come from the concave hull of (cost, P1), since mixing thresholds is a policy. | v1.1 had no declared operating point. P1 was driven by lure frequency (always-lure 0.517 against the coordinated rule's 0.315 in v1.1). |
| 7 | Settings K2, K4, no_messages, no_handoffs, end_at_containment, response_5/20, no_hardening, no_full_emulation. | Settings K2, K3, harden10, harden60, beta0.4, release, K3_release. | They match the new mechanism. In v1.1, β and hardening were the sensitivities that moved P1 most. |
| 8 | — | `release_on_harden` (sensitivity): the slot is freed once the target is hardened. | Tests whether recycling slots changes the allocation problem. |
| 9 | — | Each session in the observation carries the labels of its own last command (`last`). The lure is chosen for that session. | v1.1 chose the lure from the zone's last command, which may belong to another attacker. |

Unchanged from v1.1:
- the CasinoLimit payoff table (`payoff_cl.json`, same SHA-256);
- engagement (ρ = max over a command's techniques);
- exposure β(1 − ρ) on engaged production commands;
- the target (the attacker's last first-arrival at a machine) and the breach rule (an unengaged production command on the target, unless hardened);
- response costs;
- the validation bundles (12 × 3 repeats per fold, same draws and seeds);
- common random numbers keyed by (seed, run, command index, channel).

New in v1.2:
- full emulation in the pool (ρ = best decoy for each command);
- exposure β(1 − ρ) on every pool command.
