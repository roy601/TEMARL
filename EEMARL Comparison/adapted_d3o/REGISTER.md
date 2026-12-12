# Adaptation register: adapted D3O-IIoT (version 2.0, EEMARL 2.0-response)

**Paper:** U. Wushishi, A. Hussain, M. I. Khalid, N. Hussain, M. Jamjoom and Z. Ullah (2026), "D3O-IIoT: deep
reinforcement learning-driven dynamic deception orchestration for industrial IoT security", Scientific Reports
16:2389, DOI 10.1038/s41598-025-33426-4. Checked on 2026-12-09 against Eqs. 1-23 (pp. 4-7), Algorithm 1 (p. 8),
the training configuration (p. 9) and the stated parameter count (15,558).

**Status:** an **adapted baseline**, not a reproduction of the paper's numbers (ADDENDUM_1.1_COMPARATORS.md).
Spec: `EEMARL v.1/COMPARATORS.md`, section 4, and the addendum's declared D3O decision (D1.0 v1.1 action mapping;
first response before command 0). Code: `adapted_d3o/d3o.py`. The D1.0 versions 1.0/1.1
(`deception_comparison/adapted/d3o_iiot/`) are the code's starting point only; their results are not reused.

## Components

| Component | Kept from the paper | Borrowed from EEMARL | Changed / assumed (why) |
|---|---|---|---|
| Learner | Single-agent Dueling DQN (Eqs. 9-13): shared 22-128-64 ReLU, value 64-32-1, advantage 64-32-5, mean-subtracted advantages; 15,558 parameters (checked in code) | | Initialisation: PyTorch's default ("random weights", Alg. 1 l. 3) |
| Replay and updates | Uniform replay of 150,000, minibatch 64; one update per environment step once the buffer holds 64 (Alg. 1 l. 18-23) | | |
| Loss and target | Squared TD error against the target network's max (Eq. 14); soft target update τ = 0.001 after every update (Eq. 15) | | The target is masked at an episode end (standard; Eq. 14 and Alg. 1 l. 21 omit the mask, but l. 26 ends the episode there). The max at the next state is over all five decisions, as in Eq. 14 (no mask). Alg. 1 cites the soft update as "Eq. 13" and the gradient as "Eq. 15": numbering slips, the equations used are 14, 15 and 18 |
| Optimiser | Adam, learning rate 1e-4, gradient clipping 1.0 | Adam ε 1e-5 | PyTorch's batched (`foreach`) Adam and soft update: the same maths with fewer calls |
| Exploration | ε-greedy from 1.0, ε ← max(0.08, 0.995 ε) after each episode (Alg. 1 l. 28) | | Eq. 17 writes λ^t; Algorithm 1 decays per episode, which is used (as D1.0). Random decisions are uniform over the executable ones (see Placement) |
| Discount | | 0.99 (EEMARL's γ) | The paper gives γ only as a symbol |
| Reward | Eq. 4 with Profile B weights 0.70 / 0.20 / 0.06 / 0.04 and the decision costs of Eq. 8 (0.05 / 0.03 / 0.02 / 0.08 / 0.001) | | **A** (Eq. 5, attacker trapped / confused / contained) = this command was engaged by a response. **D** (Eq. 6) = engaged commands so far / t_max 25, capped at 1. **F** (Eq. 7) = 0: every CAM-LDS command is an attack command, so the false-positive term never fires. **C** is the paper's cost of the decision taken, not EEMARL's response cost (EEMARL's costs still count in every outcome measure) |
| Actions | Five decisions: honeypot, IP shuffle, fake telemetry, isolation, no-op | EEMARL's response classes, hard K = 2 and EEMARL's arbitration | **Mapping (addendum 1.1, D1.0 v1.1 order):** honeypot → `low_network`, IP shuffle → `high_environment`, fake telemetry → `lure_file`, isolation → `lure_credential` (an access-redirection proxy; true isolation does not exist here), no-op → `ordinary`; `high_persona` is never used |
| Placement | The paper does not choose a zone | | A decision is issued in the zone where the attacker was last seen; before command 0 that is the declared entry zone (reset metadata, shown to EEMARL's actors too). Where that zone has no honeypot (zone 0) only no-op is executable. This follows from placement, not timing: when the entry zone is defended, the first decision can deploy any mechanism. Never reads the next command or zone |
| Persistence | Time-to-live per mechanism: honeypot 25, IP shuffle 18, fake telemetry 22 steps, isolation permanent; no-op keeps the current state (Eq. 23, Alg. 1 l. 17, printed there as "Eq. 19") | | One step = one attacker command. Held by D3O's own controller (one mechanism per defended zone; a new one replaces the old), so the environment is unchanged. Every active mechanism is re-issued each step and passes EEMARL's arbitration each step: with more than two active IP shuffles (high) the rotating arbitration denies the excess (tested; the denied count is recorded per cell). The controller keeps its own record regardless |
| Risk gate | Deception only when the risk score of Eq. 3 exceeds τ | | **Always open.** The four flow features of Eq. 3 do not exist and every command is an attack command. The paper itself gives two thresholds (0.470 with Eq. 3, 0.40 in the training set-up). D1.0 v1.1 opened the gate only after the first command; that restriction is not copied (spec: first response before command 0) |
| State | A 22-dimensional state in [0, 1] (Eq. 2) | Only what EEMARL's four actors observe together | The paper's 22 flow / telemetry features do not exist. The 22 inputs here: last-seen zone (5), D3O attack phase of the last observed command (5; idle before command 0; ATT&CK tactics grouped into the paper's recon / access / lateral / impact phases), active mechanisms per EEMARL class (6, from the controller), last command engaged, lure pending, share of defended zones compromised, high-response load / K, step / horizon, mean remaining TTL. All in [0, 1] by construction (no min-max fitting needed). Never read: exposure flag, goal progress, compromise of undefended positions, the next command or zone |
| Attacker dynamics | | EEMARL's environment | The paper's own simulator (Eqs. 19-22: per-phase engagement / disruption / mislead / containment probabilities) is its environment, not its method; EEMARL's environment replaces it for every method |
| Episode end | Ends at a terminal state (Alg. 1 l. 26) | End of the recorded run, or the attacker's objective | "Trapped" does not end the episode: the recorded attacker continues, as for every method here |
| Data, folds, seeds | | CAM-LDS, 32 frozen folds, seeds 0-9; training runs from EEMARL's replay pool (seed 900,000 + s) | |
| Budget | | 1,998,848 environment steps | The paper trained 200 episodes of at most 200 steps (≤ 40,000 steps). With per-episode decay, ε reaches 0.08 after about 504 episodes, so most training is at the floor |
| Selection | | EEMARL's rule at EEMARL's ten check points: highest validation E1, then P1, then earliest | The paper selects nothing on validation beyond its reward-profile search; Profile B (its selected profile) is used |
| Deployment | Greedy decision (Alg. 1 l. 30) with the same controller | | EEMARL's evaluator runs episodes interleaved in batches, so each episode keeps its own controller (tested: results identical for batch 1 and a full batch) |
| Evaluation | | EEMARL's validation/test episodes (seeds 100,000 + s / 200,000 + s), 20 repeats, EEMARL's trace format and replay check, episode fingerprints in result.json; test sealed | |
| Determinism | | `eemarl.device.configure("cpu", 1)`, every RNG seeded from the cell seed | |

**Saved per cell:** the selected network's tensors (`q_selected__*.npy`), the final network (flat), counts of
the five decisions during training, forced no-op decisions, denied requests, and a log at each check (episodes,
updates, ε, mean TD loss, mean reward) in result.json.

**Timing (development PC, CPU, one core per cell):** about 1.1 ms per environment step, i.e. about 40 min per
full-budget cell (one gradient step per environment step, as in Algorithm 1); 320 cells.

**Pilot before production (development PC; fold 1_autostart_localaccount, seeds 0-1; full budget; validation
only, test episodes not run; output discarded):** the agent learned and did not collapse to no-op. Mean training
reward per step rose from 0.29-0.30 at the first check to 0.33 by the end; ε was at its 0.08 floor from the first
check. Validation E1 was 7.3 and 7.15 at the first check; the selected checks reached 7.55 (401,408 steps) and 8.15
(1,200,128 steps). Training decisions used every mechanism, mostly IP shuffle and honeypot. About 1/3 of decisions
were forced no-ops (last-seen zone undefended). No request was denied. Validation traces used 3 distinct joint
actions. About 51 min per cell with two cells in parallel.

## Version 2.1 (2026-12-12): one correction; version 2.0 kept unchanged

**What was wrong in 2.0 (found in review, confirmed in our code):** where the attacker was last seen in a zone
with no honeypot (zone 0), D3O can only take no-op (about 1/3 of training decisions). The TD target still took
the target network's max over all five decisions at that next state (`d3o.py`, `td_update`). Only no-op is ever
taken in such a state, so the other four Q-values there are never trained and only push the target up. The
paper's Eq. 14 is a max over the decisions the agent can take; in the paper every decision can always be taken,
so the paper never meets this case. The restriction is ours (the zone without a honeypot), so the error is ours.

**Size in 2.0 (measured 2026-12-12 on the saved selected networks, seed 0 of all 32 folds, 2 validation
episodes each; training/validation files only, no test file read):** in 176 of 292 no-honeypot states (60.3 %),
a decision that cannot be taken had the highest Q-value; the max over all five exceeded Q(no-op) by 0.25 on
average, against |Q(no-op)| of about 5.3 (about 5 % inflation of the bootstrap at those states). 16 of the 32
models showed it in more than half of those states.

**The fix (`d3o_v2_1.py`):** each transition also stores the next state's executable decisions (the same
past-only rule as the decision itself: `available`), and the TD target takes the max over those only (standard
invalid-action masking). Nothing else changes: network, state, reward, controller, TTLs, action mapping
(isolation -> `lure_credential` stays the declared proxy; EEMARL has no isolation class), hyper-parameters,
exploration, selection and the deployment policy are version 2.0's own objects (tested). When every decision is
executable, 2.1's update equals 2.0's exactly (tested); replay sampling draws are identical (tested).

**Bookkeeping:** new method name `d3o_iiot_v2_1`, results in `results/d3o_iiot_v2_1/`; `run_comparison.py
--method d3o21`. Version 2.0's frozen code identity and its 320 cells are untouched (tested) and are reported as
superseded, never deleted. Version 2.1 needs its own freeze (user's decision) before its 320 cells. Family 7
replaces 2.0 with 2.1 once 2.1 is frozen and complete; until then `family7.py` refuses to open the test with 2.0
(`SUPERSEDED`, tested). The decision to fix was made from the code and the reviewer's report, before any D3O test
result exists (2.0's test is sealed).

**Saved per cell (2.1 adds):** `masked_next_states`, the number of transitions whose next state allowed no-op only.
