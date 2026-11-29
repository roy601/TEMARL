# Deception comparison: TEMARL against the reproduced deception papers

Started 2026-11-29. **Draft: nothing here is frozen, and no test set is touched.** Every comparison
runs only after its protocol is frozen on the user's explicit "freeze" (STANDARD.md requirement 10).

This folder is separate from the frozen studies. It **imports** D1.0's environment
(`camlds_real_full_arch/env_cmd.py`), CasinoLimit's world (`casinolimit_d1/cl_world.py`) and the
reproduced code in `reproductions/`, and **never edits them**.

## Two tracks (decided by the user 2026-11-29)

A comparator must keep its paper's distinctive mechanism. Checked for each reproduced deception paper:

| Paper | Distinctive mechanism | Track |
|---|---|---|
| Hawkeyes (Computer Networks 2026) | one A2C agent per honeypot picks where it goes; a high-level gate restricts the choice | **A**: their method in our environment (protocol D1.2) |
| CADO (Future Internet 2026) | per-alert deception intensity from alert confidence, severity, stage and an attacker profile, with bounded adaptation | **B**: TEMARL in their simulator (Idea 03). In our environment it would reduce to our greedy policy |
| H-MARL (RLJ 2025) | a master policy chooses between investigate and recover sub-policies | **B**: TEMARL in CAGE 4 (Idea 03). Our environment has no investigate or recover actions |
| CAGE 4, team cybermonic (AI Magazine 2025) | a graph neural network over a large host network | **B**: TEMARL in CAGE 4 (Idea 03). Over 4 zones the graph network is a small MLP |
| QMIX (Rashid et al. 2018) | value factorisation for cooperative MARL | **A**: standard MARL baseline |
| Wang 2020 (IEEE Access) | tabular Q-learning over alarm states | **A**, descriptive only (its replication failed; relaxing D7 needs the user's decision) |

CasinoLimit records no attacker goal, so it has **no protection outcome (P1)**: there, every
comparison is on engagement (E1) only.

## Folders

| Folder | What | Status |
|---|---|---|
| `track_a_our_env/hawkeyes/` | Hawkeyes adapted into our environment | design drafted, adapter coded, tests |
| `track_a_our_env/qmix/` | QMIX baseline | not started |
| `track_a_our_env/wang2020/` | Wang 2020 descriptive arm | waits for the D7 decision |
| `track_b_their_env/cado_sim/` | TEMARL in CADO's simulator | not started |
| `track_b_their_env/cage4/` | TEMARL in CAGE 4 (vs H-MARL, cybermonic) | not started |

## Rules

1. No pinned file of D1.0, D1.1, CL-D1.0 or any reproduction is edited.
2. Training and checkpoint selection use training and validation runs only. No test spec is built
   until the protocol is frozen; the test is opened once.
3. Every adaptation is written in the comparator's `DESIGN.md` before any run, with the paper's
   source for what is kept and a reason for what is changed. The write-up says "adapted X".
4. Each comparator keeps its published hyperparameters; anything tuned gets TEMARL's
   validation-only budget.
