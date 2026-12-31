> Historical v1.0 review. The default code is now v1.1; see README.md and CHANGES_v11.md.
> These preview numbers must not be attributed to v1.1.

# Review of the role-network world (aarf_v1_pilot v0.2) and what this folder changes

Scope: Tushit Roy's role-network world (`EEMARL v3/aarf_v1_pilot/world.py`, v0.2) and BC pilot
(`aarf_bc_pilot/`), read in full; checked against the project's frozen v1 world rules and the two
papers the world is adapted from:

- **AARF**: Wang et al., *AARF: Autonomous Attack Response Framework for Honeypots*, Mathematics 12 (2024) 1508.
- **CAGE 4**: Kiely et al., *Exploring the Efficacy of Multi-Agent Reinforcement Learning for Autonomous Cyber
  Defence: A CAGE Challenge 4 Perspective*, AAAI 2025.

Tushit's files are unchanged. The corrected world is a fork in `rn_world.py`. A test replays the
uncorrected world step for step against Tushit's code: rewards, observations, events and summaries are
identical on 36 training bundles (`test_rn_world.LegacyEquivalence`).

## 1. The three corrections

The v0.2 world gives the coordination protocol three advantages that a deployed honeynet does not have.

| | v0.2 behaviour (code) | Why it is wrong | Corrected world | Source |
|---|---|---|---|---|
| **F1 free bait** | A handoff starts when the source honeypot shows a lure (3/4) and the request is valid. No draw decides whether the attacker took the bait. | An attacker who ignored the lure is still moved into the next decoy. | Only an **engaged** lure command (the same `u_engage < rho` draw as every engagement) is followed. The attacker moves on its **next** command, to a ready receiver. With no ready receiver it is a dead end, exposed with probability 0.4. | v1 rules `lure_redirect`, `dead_end_exposure 0.4`. AARF §4.1: "All the defensive functional actions are completed based on the response success"; AARF §3.2: redirection into the honeynet. |
| **F2 oracle collection** | The collection server scores each command with the **maximum over response classes 1–5** and pays for one class. | It answers with the best service for a command it has not yet seen. No real server chooses its response after the command. | The collector serves **its own executed class**, like every other honeypot. The v0.2 payload is kept as a stress world (`full_image_collection`). | AARF §4.1: "Each honeypot has the same response actions"; CAGE 4: a decoy is a fixed service. |
| **F3 free hold** | A command that is not engaged inside a decoy carries **no risk**. | An attacker inside a decoy whose command fails meets a non-working fake service, the clearest identification signal. | A failed command inside a decoy is exposed with probability beta × 1.0 = 0.2: the worst-response case (rho = 0) of v1's beta·(1−rho). A missed command at production is never exposed. | AARF §4.3 (Eq. 5): "The worse the honeypot's response action is, the higher the probability of an attacker seeing through it", set to (0.1, 0.2) in their experiments (§5.1); exposure ends their episode (§5). |

The other aspects of the v0.2 world are kept as they are:
- roles, edges and capacity k = 2;
- trap 6 ticks, request lifetime 3 ticks, goal-loss penalty 5;
- the protocol, rewards and v1 hyperparameters.

Small consequences of F1 are tested: expired requests are removed, and a warning stays while its bait is
being followed. The observation, actor input and critic input layouts are v0.2's. The only addition is the
pending-follow state, which is appended to the **critic's** global input only (tested).

**F2 is a modelling choice, not only a bug fix.** A "full-image" server that hosts every service at once is
conceivable. If one is assumed, it should cost all five services and still choose before the command. The
study default is "own class"; `full_image_collection` reports the alternative on the same draws.

### One change to the cloning step

Tushit's clone learns the protocol from recorded training ticks only. In the corrected world it failed the
2% cloning gate on 3 of 4 development pairs. The clone was exact on its training ticks, but 0.3–0.6% of its
validation decisions differed from the protocol.

Almost every difference was the choice between the two equal-price lures. The protocol makes it with a
fixed compatibility table (`E.PAYOFF`, the published tactic mapping) over the command's technique set.
Training trap states contain only 38–39 of the 81 techniques. Techniques 24 and 65, which favour
`lure_file`, never occur there but do occur in validation runs. Because the absolute values in the
corrected world are small (E1 ≈ 2), these few decisions moved E1 by about 3%.

The clone is now also trained on copies of the same training ticks in which each honeypot's technique set
is re-drawn uniformly from the vocabulary, keeping its size. The protocol labels every copy: 8 copies per
tick in which a honeypot holds a trap, 1 copy otherwise. No validation or test run is read. With the
copies, student and teacher were identical on all four development pairs (E1, P1, depth and cost per
engaged equal to four decimals).

## 2. Effect of each correction (exploration draws, not study seeds)

Protocol and controls, all three folds, validation runs, development seeds 90–92 (never used in the
study). E1 = engaged commands per attack stream (two concurrent attacks per episode); P1 = share of
protection-eligible attacks whose goal was not reached.

| World | Protocol E1 | Protocol P1 | Handoffs per episode |
|---|---:|---:|---:|
| v0.2 (uncorrected) | 11.94 | 0.526 | 1.33 |
| F1 only | 8.21 | 0.380 | |
| F2 only | 6.31 | 0.353 | |
| F3 only | 8.07 | 0.278 | |
| F1 + F2 | 4.80 | 0.281 | |
| F1 + F3 | 4.10 | 0.117 | |
| F2 + F3 | 2.66 | 0.040 | |
| **corrected (F1 + F2 + F3)** | **1.97** | **0.048** | 0.55 |
| corrected, F3 at 0.1 (AARF's lower bound) | 2.72 | 0.097 | |

What the table shows:
- `fixed_1` is identical in every world (E1 2.95, P1 0): the corrections touch only the mechanisms they name.
- Without handoffs (`no_handoffs`), only F3 changes the result (P1 0.145 → 0.031).
- `local_greedy` (no coordination) has P1 0.034 and E1 4.13 in the corrected world.
- Two other deployable coordination rules were tried in the corrected world: lure only when credible, and
  greedy collection. Neither beat its own no-handoff version by more than 0.01 in P1.

**Consequence.** Most of the coordination gain in v0.2 came from the three shortcuts. In the corrected
world, the protocol is not better than the simple non-coordinating rules. The study's feasibility gate
(below and `results/AUDIT.md`) tests this on the study seeds 10–19. It uses Tushit's unchanged margins
against the same 8 references.

### The study audit, previewed on the development PC

The rule policies never read the history embedding. This was checked on S3/s10 for all 18 rules: the
results are identical with a trained encoder and a stand-in. So the study audit (seeds 10–19, validation
SELECT draws) can be previewed exactly before PC 1 runs it. Means over the 10 seeds:

| Fold | Rule | E1 | P1 | depth | cost / engaged | handoffs |
|---|---|---:|---:|---:|---:|---:|
| S2 | protocol | 3.129 | 0.067 | 2.964 | 2.692 | 0.933 |
| S2 | protocol, v0.2 world | 14.158 | 0.554 | 11.514 | 0.733 | 1.581 |
| S2 | no_handoffs | 2.751 | 0.032 | 3.203 | 2.795 | 0 |
| S2 | local_greedy | 4.451 | 0.049 | 3.186 | 2.195 | 0 |
| S2 | fixed_1 | 2.692 | 0.000 | 5.225 | 1.717 | 0 |
| S3 | protocol | 2.553 | 0.125 | 2.554 | 2.370 | 0.528 |
| S3 | protocol, v0.2 world | 10.268 | 0.507 | 8.708 | 0.798 | 1.331 |
| S3 | no_handoffs | 1.990 | 0.092 | 2.307 | 2.729 | 0 |
| S3 | local_greedy | 4.194 | 0.085 | 3.258 | 1.715 | 0 |
| S3 | fixed_1 | 2.625 | 0.008 | 5.325 | 1.207 | 0 |
| S6 | protocol | 3.000 | 0.117 | 3.133 | 2.136 | 0.861 |
| S6 | protocol, v0.2 world | 11.257 | 0.453 | 10.322 | 0.731 | 1.089 |
| S6 | no_handoffs | 3.389 | 0.114 | 3.954 | 1.836 | 0 |
| S6 | local_greedy | 3.744 | 0.087 | 3.936 | 2.070 | 0 |
| S6 | fixed_1 | 3.200 | 0.008 | 5.775 | 1.467 | 0 |

**The feasibility gate fails in all three folds** (14, 12 and 14 of the 33 checks fail):
- Against `local_greedy`, the protocol loses on E1 in every fold.
- Against `fixed_1`, it loses on depth and cost per engaged in every fold.
- Against `no_handoffs`, it keeps a small P1 lead in S2 (+0.035) and S3 (+0.033) but not in S6 (+0.003).

The coordination advantage that remains is small, P1 only and fold-dependent. It is paid for with lower
engagement, less depth and a higher cost than simple rules.

## 3. What the pipeline does with that

The study run (`Run-PC1.ps1`) has 3 folds × seeds 10–19 × 4 arms = 120 cells.

- **Audit.** Every rule is played on the validation SELECT draws and replayed byte for byte. If the gate
  fails, the run **stops before cloning and PPO**, as in Tushit's design. `-IgnoreGate` continues as an
  explicitly exploratory run; that is the study owner's decision, and the summary marks it.
- **Encoders.** 30 new history encoders are trained for seeds 10–19 with the unchanged protocol 1.2 recipe,
  on training and validation runs only. No encoder is reused or substituted.
- **Clone.** The protocol is cloned on training runs, with Tushit's 2% cloning gate.
- **PPO.** Matched starts for the four arms, then KL-anchored PPO. The checkpoint is chosen on SELECT
  draws; every result is reported on separate REPORT draws.
- **Verify.** Every cell is replayed exactly. Matched rules and the stress worlds are run on the same REPORT
  draws.
- **Test split.** Stays closed in code until `CRITERIA.md` is frozen and a separate instruction is given.

### Evaluation-only stress worlds (CAGE 4 style, no retraining)

| Stress world | Change | CAGE 4 / AARF counterpart |
|---|---|---|
| `stealthy_attacker` | a production command is logged with probability 0.5 | Stealthy Red (detection rates lowered) |
| `better_decoy_detection` | beta × 2 | Improved Decoy Detection (DiscoverDeception 0.5 → 1) |
| `slow_deployment` | high responses need 3 consecutive ticks instead of 2 | action durations (Deploy Decoy = 2 steps) |
| `lenient_identification` | failed decoy commands exposed at 0.1 | AARF's lower identification bound |
| `full_image_collection` | the v0.2 collection payload | F2 sensitivity |

Not modelled: CAGE 4's Aggressive Red (faster attacker). The attacker here replays recorded CAM-LDS
command traces, so its speed is fixed by the data.

## 4. Assumptions that remain (disclose; not fixed here)

1. **Non-adaptive attacker.** Commands come from recorded traces. Deception affects the attacker only
   through the engagement and exposure draws. CAGE 4 and AARF both use reactive attackers.
2. **Perfect labeller.** Honeypots observe the true technique labels of each command.
3. **Few evaluation attacks.** Each fold has only 3 validation runs, so every fold's evaluation uses the
   same 3 attacks (all pairs × 3 offsets × repeats). Seeds give new draws, encoders and training, not new
   attacks. This is a re-confirmation on new draws, not a test on unseen attacks.
4. **Admin is never on an attack path.** No run in any fold, training or validation, reaches the Admin
   zone. The Admin honeypot can only be reached by a handoff.
5. **One goal command** (`goal_steps 1`). Protection is lost at the first goal command served by
   production.
6. **Topology is annotation only.** Role edges join physically linked gateways (tested), but routes and
   hosts never change any metric (tested by patching them).
7. **Learners.**
   - `v1_IPPO` is parameter-shared independent PPO with a local critic.
   - The MAPPO critic reads privileged global state (centralised training only).
   - The counterfactual credit is one-step against "ordinary", bootstrapped by the critic.
8. **Capacity.** At most k = 2 honeypots can run a high response in the same tick, in rotating order.

## 5. Thesis checklist (supervisor items) for this run

| Item | Status |
|---|---|
| ≥ 5 seeds, mean ± std | 10 seeds × 3 folds = 30 paired units |
| Learning curves | 11 points per cell, selection draws (`figures/learning_curves.png`) |
| ≥ 3 state-of-the-art comparators | **not in this world.** The adapted baselines (Lin, DRD-PPO, D3O, ASD-TGXAI, Hawkeyes) were run in the EEMARL Comparison environment |
| Other datasets | **not in this world.** It is built on CAM-LDS zones and roles; CasinoLimit has no counterpart |
| Simple baselines | 12 rules (ordinary, fixed_1–5, local_greedy, protocol and its ablations) |
| Ablations | muted messages, no handoffs, credit rule and critic contrasts, PPO vs its clone start |
| Significance | Welch–Satterthwaite t interval, Holm over four endpoints, bootstrap P(better) |
| Inference time (CPU + GPU), parameters | `timing` stage on PC 1 |
| Explainability | occlusion importance of input groups; decision timelines with the GMU history weight |
| Correct and failed examples | cause of every protected and lost attack, with timelines |
| Splits, seeds, hyperparameters, hardware | `PREFLIGHT.json`, `IDENTITY.json`, stack in every result |
| Hyperparameter sensitivity | **not done** (v1 hyperparameters fixed) |
| Robustness | five stress worlds above (evaluation only) |

The CUDA path changes where the PPO arithmetic runs, not the method. PC 1 replays every cell on the same
device. As with the encoder study, the device must be stated in the thesis.
