# Unseen-scenario check of the tuning-study confirmation actors (protocol 1.0)

Status: written 2026-12-23, after the confirmation held-out results were read (09:41). It is frozen only by the
study owner, with `python unseen.py freeze --approved-on YYYY-MM-DD`. The run refuses to start without that freeze.

## 1. Why

The confirmation stage evaluated 32 held-out runs from 5 of the 7 CAM-LDS scenarios (S1, S2, S3, S6 and S7). Two
scenarios are never part of any multifront bundle:

- **S4** (run `4`, 22 commands). Its target zone has no honeypot, so P1 is undefined for it.
- **S5** (run `5`, 3 commands). It is shorter than the 5-command minimum. Its target is the LAN.

The study owner asked for results on all scenarios. This check plays the already-trained confirmation actors on
bundles that contain S4 or S5. No actor is trained or changed.

## 2. What "unseen" means here

- **Unseen by the policy.** S4 and S5 never appear in a training, checkpoint-selection or evaluation bundle of any
  actor.
- **Not unseen by the history encoder.** Multifront's encoder recipe (`mf_folds.encoder_fold`) adds the two
  unusable runs to every encoder's training data.
- **One recorded run each.** Every number is an anecdote about one attack, replayed with new random draws. Seeds
  give new draws, not new attacks.
- **Little to engage.** A stream ends when its attacker reaches its goal. S4 reaches its undefended target after
  about 6 commands, and S5 meets its goal within its first commands. So few commands can count for E1.

## 3. Design (fixed before any of these bundles is played)

- **Actors:** the confirmation cells, with the same configs (strict_IPPO C00; MAPPO_CF_silent C10 and C00;
  IPPO_CF_strict C10 and C00), all 5 folds, seeds 10–19. That is 250 cells.
- **References:** each of the six fixed response classes and uniformly random responses. "Best fixed" is the class
  the confirmation stage chose per (fold, seed) on select bundles. It is not chosen again.
- **Bundles:** each fold's held-out triples, with one slot replaced:
  - **variant S4:** (run 4, LAN held-out run, User held-out run). S4 takes the DMZ slot; it passes the DMZ and the
    LAN.
  - **variant S5:** (DMZ held-out run, run 5, User held-out run). S5 takes the LAN slot.
- **Bundle counts and draws:** 240 bundles per variant per (fold, seed). Starts follow multifront's aligned rule
  (recorded zone visits only). Uniforms are seeded with 75,000,000 and the cell seed. The world is `primary`
  (K=2, dead-end exposure 0.4).
- **Re-score check:** before playing, each actor must reproduce its stored select score exactly.

## 4. What is reported (descriptive only; nothing is decided)

- For the unseen stream:
  - E1 (engaged commands)
  - depth
  - exposed share
  - commands replayed before the stream ended
  - P1 (S5 only)
- For the two known-family streams in the same bundles: E1 and P1.
- Per arm, config and reference: the mean of the five fold means.
- The three contrasts of the confirmation rule (F1 pair, central critic, credit), with tuned configs. Each is given
  as mean [95% interval over seeds] using multifront's `analysis.paired`. No minimum, no Holm and no PASS/FAIL.

## 5. What may be written

- "On the two CAM-LDS scenarios never seen by the policy (S4, S5; one run each; encoder trained on their commands),
  the confirmation actors gave …".
- Never call this a test of generalisation to unseen attack types.
- Never let it change the confirmation decision.
