# Multi-front pilot: three attacks at once, announce-then-act, counterfactual credit

Exploratory EEMARL v2 pilot. Status: **code and checks ready, no production cell has been run, criteria confirmed
by the study owner on 2026-12-21.** Nothing in EEMARL v.1 or in the earlier v2 pilots is edited.

## Question

Three recorded attacks press the DMZ, LAN and User honeypots at the same time. Is MAPPO better than IPPO once each
honeypot is paid for *its own* effect on the team?

The name of the proposed method is **MAPPO with counterfactual credit** (`MAPPO_CF`). It is never called plain MAPPO.

## Why this world

Earlier v2 pilots replayed two attacks with one high-response slot and no dead-end risk. In that world the best
coordinated hand rule tested gains almost nothing over the best uncoordinated one (P1 +0.005 when 60% of the commands
are known), so a learner had almost no coordination benefit to find. With one attack per target zone, K = 2 and dead-end
risk 0.4 (both EEMARL v.1's own values) the same comparison gives P1 +0.072 (+0.199 with every command known). This was a
scratch study on training runs before this code was written; its scripts are not in this folder. It is the reason for the
design, not a result.

The Admin honeypot is never a native target (no recorded attack enters that zone). It acts as a supporter: it can hold
the high response that a lure in another zone needs, and it can receive a redirected attacker.

## What happens in one tick

1. Each active attack sends its next recorded command. The honeypots do not see it.
2. The honeypots answer one after another. Zones with a visible (or just redirected) attacker speak first, quiet zones last;
   inside a group the order is the simulator's rotating zone priority. Only public information decides the order.
3. Each honeypot announces the response it has chosen (3 bits). Everyone who speaks later in the same tick hears it.
4. The frozen simulator (`../concurrent/sim.py`) applies the budget (K = 2), the lures, redirects and dead ends.

The announcement is given to MAPPO **and** IPPO. The base actor is the earlier pilots' gated history/state actor; the
announcements enter through a small residual head that starts at zero.

## Counterfactual credit

For honeypot *i* in one tick:

`C_i = [r + 0.99 V_i(s')] - [r_cf + 0.99 V_i(s'_cf)]`

The second bracket is the same tick replayed by the simulator with the same random draws, in which *i* answers `ordinary`.
Honeypots that spoke before *i* keep their responses. Honeypots that speak after *i* decide again with the same draws.
`C_i` is 0 when *i* answered `ordinary` or when no executed response changes. If both branches leave every attack in the
same state, only the reward difference counts. The simulator is used this way in training only; at evaluation every
honeypot uses its own inputs and the announcements.

The idea is not new: COMA (Foerster et al., arXiv 1705.08926) compares an agent's action with a counterfactual, and
Dr.Reinforce (Castellini et al., arXiv 2012.11258) uses the known reward function for the difference, as here. Deciding
one after another is used by MAT (Wen et al., arXiv 2205.14953) and HAPPO updates agents in sequence (Kuba et al., arXiv
2109.11251). What is specific here is the exact one-tick replay on recorded attacks and the honeypot setting.

## Arms

| Arm | Critic | Credit | Hears announcements | Training |
|---|---|---|---|---|
| `IPPO` | local | GAE (0.95) | yes | 696,320 ticks |
| `MAPPO` | central | GAE (0.95) | yes | same |
| **`MAPPO_CF`** | central | counterfactual | yes | same |
| `IPPO_CF` | local | counterfactual | yes | same |
| `MAPPO_CF_silent` | central | counterfactual | no | same |
| `IPPO_TD`, `MAPPO_TD` | local, central | one-step advantage | yes | same |
| `IPPO_long` | local | GAE (0.95) | yes | three times as long |

Every arm has the same encoder, actor network and inputs, initial actor weights, training bundles, reward and schedules, and
170 PPO updates (`IPPO_long`: 510). The critics are the earlier pilots' own: local 304 inputs, central 633 inputs (global state
plus the agent's local input).

The last two rows are controls. The `_TD` arms show whether a gain comes from the counterfactual or only from dropping the
lambda tail. `IPPO_long` answers "would IPPO catch up?": the counterfactual arms replay 1.5 to 1.7 extra simulator ticks per real
tick, so at equal ticks they use the simulator about 2.6 times as much as IPPO. `IPPO_long` uses it more than they do.

## Data

32 of the 34 recorded CAM-LDS runs are usable: 21 aim at the DMZ, 6 at the LAN, 5 at the User zone. Run 4 (firewall target)
and run 5 (three commands) only add sequences to the encoder's training. Five folds: inside each target zone, run *i* belongs
to part *i mod 5*; fold *k* evaluates part *k*, chooses checkpoints on part *k+1* and trains on the other three. Encoders are
trained again for each fold.

Start times are chosen from the recorded **zone visits only**: of all start triples up to 20 ticks apart, those with at
least 90% of the largest possible overlap. Random starts are one of the sensitivity settings.

## What the audit showed (before any production cell)

`audit_credit.py` compares gradient estimators at the same policy, on training runs only. "Useful" is the expected cosine
between ONE batch gradient and the true policy gradient (1 = perfect).

| Estimator | central critic: mean of 9 | local critic: mean of 9 | central, update 60 | local, update 60 |
|---|---|---|---|---|
| GAE 0.95 (v.1's rule) | 0.50 | 0.50 | 0.35 | 0.36 |
| one-step advantage | 0.80 | 0.75 | 0.69 | 0.70 |
| **counterfactual credit** | 0.93 | 0.89 | 0.89 | 0.79 |
| counterfactual + lambda tail 0.5 | 0.82 | 0.82 | 0.71 | 0.68 |
| counterfactual + lambda tail 0.8 | 0.64 | 0.68 | 0.50 | 0.51 |

Nine snapshots: folds MF1, MF2, MF4 after 5, 20 and 60 updates of one GAE-trained path each (seed 0), 40 independent rollouts per
snapshot. The unbiased reference (full returns) scores 0.38 by the same measure. Numbers per snapshot: `audit/`, or
`python audit_credit.py table`.

Read it this way:

- With GAE the central critic gives no better gradient than the local one. That fits the earlier pilots, where MAPPO never beat IPPO.
- The counterfactual credit gives almost twice the usable signal of GAE with either critic. Adding a lambda tail makes it worse,
  so the planned one-step form is kept.
- The central critic helps the counterfactual only later in training, and three paths are too few to be sure. The contrast
  `MAPPO_CF - IPPO_CF` is therefore the uncertain one.
- A better gradient does not guarantee a better final policy. Only the held-out run can show that.

## Development check (before any production cell)

IPPO and MAPPO_CF were trained once at full length on two folds with seed 100, which the pilot never uses, and measured on the
select split. The question was only whether they learn. They do:

| Fold | Arm | E1 before -> after training | P1 before -> after |
|---|---|---|---|
| MF1 | IPPO | 3.2 -> 10.6 | 0.03 -> 0.48 |
| MF1 | MAPPO_CF | 3.2 -> 11.7 | 0.03 -> 0.50 |
| MF4 | IPPO | 3.5 -> 10.5 | 0.04 -> 0.38 |
| MF4 | MAPPO_CF | 3.5 -> 11.2 | 0.04 -> 0.38 |

One seed per fold: this is no evidence about which arm is better. It did show a weakness of the first draft of the criteria,
which used P1 only. P1 counts an attack as protected only if every goal command is engaged, so no policy can pass 0.62 (MF1) or
0.63 (MF4) on average. In 9 of the 12 attacks both arms already reach about the P1 of a hand rule that sees the current command.
In the other three (1_validaccount_pam, 1_sudo_sshkey, 2_rootkit) both arms reach only 0 to 0.17 and that rule 0.6 to 0.7; the
likely reason is that their goal commands are not anticipated, which better coordination does not fix. P1 alone therefore leaves
little room for any coordination method, so the criteria now judge E1 and P1, the two metrics of EEMARL v.1's sealed test.
E1 was higher for MAPPO_CF in both folds, so this change also makes a pass more likely; it is stated here for that reason.

A select run of one fold is an evaluation run of another. This check compared the two arms on the evaluation runs of MF2 and MF5,
so the summary also shows the mean over the other three folds. The runs were made before two later clean-ups of the code that
keep the same rules. Files: `development/`, `development_check.py`.

## Decision

See `CRITERIA.json`. `MAPPO_CF - IPPO` on the held-out runs, two endpoints, each decided on its own:

| Endpoint | Needed difference | The other metric |
|---|---|---|
| E1 | at least +0.5 engaged commands per attack | P1 at most 0.02 lower |
| P1 | at least +0.03 | E1 at most 5% lower |

Both also need a Holm-corrected p below 0.05 and the same direction in at least 4 of 5 folds. If neither passes, the
MAPPO-over-IPPO claim is dropped and this line stops. If one passes, six Holm-corrected contrasts say what is responsible. The
one that matters most is `MAPPO_CF - IPPO_CF`: if it does not pass, the result is about the credit rule, not about MAPPO over IPPO.

The held-out runs stay sealed until every cell is complete. `open-heldout` reads them once, for all cells together.

## Run (PC 1)

```
powershell -ExecutionPolicy Bypass -File ".\EEMARL v2 pilot (exploratory)\multifront\Run-PC1.ps1" -Stage small
```

`small` = 40 cells (seed 0): self-test, smoke test, encoders, training, learning check. It reports only whether cells learn, not
which arm is better, and its cells count in the main run if nothing changes. Then `-Stage main` (all 400 cells) and, after the
owner's decision, `-Stage open`. Paste the same line again after any stop.

**Speed change (2026-12-22, after the small stage, before the main stage).** The simulator needs many network calls on tiny
batches. With 12 workers sharing the GPU these calls took about 96% of a cell's time (7 to 12 s per update; one CPU core
needs 0.5 to 1.2 s). The bundles are now played by a copy of the actor on the CPU (`ROLLOUT_DEVICE` in `mf_train.py`), and
the PPO updates stay on the GPU. Held-out evaluation also runs on the CPU. Method, budget, arms, folds, seeds and criteria
are the same. On a CPU the old and the new code give bit-identical networks for all eight arms. On a GPU the random draws of
the rollout now come from the CPU generator, so numbers differ from the first small stage like another random stream would.
Its 40 cells are therefore trained again, for every arm; no arm had been compared, and the old ones stay in git (`dfd482124`).

## Limits

- Exploratory. Every run was already used in earlier studies of this project, so "held out" means held out from this pilot's
  training and checkpoint choice.
- New runs of attack families that were seen in training. The User zone has one family and the LAN zone one usable family, so
  nothing here is about unseen attack families.
- The overlap of the attacks, the response effects and the dead-end risk are simulated, not measured.
- Intervals cover training randomness on these five folds only.
- EEMARL v.1's sealed test found MAPPO worse than IPPO (E1 -0.488, P1 -0.034, both Holm p = 0.0405). That result stands and is
  always shown next to this one.
