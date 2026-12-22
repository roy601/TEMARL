# EEMARL v2 tuning study: strict IPPO versus MAPPO_CF_silent

**Protocol 1.0 (2026-12-23). Status: FROZEN by the study owner on 2026-12-23, before any tuning-study code or
cell.** The owner's decisions are in section 12. Sections 3–9 and 12 and `CRITERIA.json` (the same rule in
machine-readable form) cannot change. The first stage-A run locks a copy of both files (sha256), and every later
run checks it. The local engineering checks (section 10) must pass before stage A. The confirmation stage needs a
separate instruction (section 7). Nothing in this study edits a frozen file.

## 1. Question

Give both learners equal hyperparameter tuning and identical actor inputs, where each honeypot sees only its own
zone and its own history embedding. Does centralised training with counterfactual credit (MAPPO_CF_silent) then
give more engagement (E1), more interaction depth, more protection (P1) or cheaper engagement than textbook
independent learners (strict IPPO)?

Why this study:

1. Every multifront arm used EEMARL v.1's frozen hyperparameters (`mappo_cmd.HP`), which are close to the MAPPO
   paper's defaults. They were never tuned in this world, so "MAPPO = IPPO" could be an artefact of untuned
   settings. Yu et al. (NeurIPS 2022) show that MAPPO's results depend on such settings.
2. The multifront IPPO was not textbook IPPO. Its actor heard the announcements of the other honeypots and saw
   other zones: the occupancy of every zone, the team's high-response load, redirects announced into its zone,
   and the history embedding of every active attacker (it averages over all of them). This study removes all of
   that for every arm.

## 2. Already known (context only, not part of any rule)

These numbers come from the multifront held-out set (400 cells, primary setting), opened on 2026-12-22. The
actors there saw more than the actors in this study will see (section 1), so these numbers are not expected to
repeat.

| Arm (multifront) | P1 | E1 | Depth | Cost per bundle |
|---|---|---|---|---|
| IPPO | 0.347 | 9.819 | 6.487 | 20.762 |
| MAPPO_CF | 0.369 | 10.954 | 9.128 | 21.615 |
| MAPPO_CF_silent | 0.371 | 10.843 | 8.828 | 22.755 |
| IPPO_CF | 0.354 | 10.918 | 9.237 | 22.880 |

Multifront's decision rule used minimums of E1 +0.5 and P1 +0.03. P1 failed (+0.022). The E1 gain came from
counterfactual credit, not from the central critic. So multifront's frozen conclusion for E1 is that it is a
result about the credit rule, not about MAPPO over IPPO (`multifront/CRITERIA.json`, `passes_critic_not_shown`).
This study keeps that meaning (section 8).

## 3. World: unchanged

The world is the frozen concurrent simulator 0.2, setting `K2_dead0.4`:

- K = 2 high responses per tick, dead-end exposure 0.4, partner capacity 1.
- Three native attacks per bundle, aligned starts.
- Response costs [0, 0.1, 0.5, 0.1, 0.1, 0.5].
- EnvConfig: goal_steps 1, beta 0.2, efficacy 1.0, response scores from the D3FEND mapping (0.90 / 0.45 / 0.10 /
  0.05).

The training reward is the frozen configuration's `reward = "proposal"`, with three additions:

| Part | Value |
|---|---|
| Each engaged command | +1 |
| Each engaged command that adds a technique not engaged before in that attack | +1 |
| Each exposure | −5 |
| Each lure chain | +1 |
| Executed response costs | subtracted; the cost factor rises from 0 to 1 over the first half of training |
| Each eligible attack that reaches its goal | −5 (training only; evaluation never uses it) |

Nothing of the world, the reward or the metrics may change.

## 4. Arms

| Arm | Actor input | Critic | Credit | Role |
|---|---|---|---|---|
| `strict_IPPO` | strict local (below) | local, strict input | GAE (λ), team reward | baseline: textbook independent learners |
| `MAPPO_CF_silent` | strict local (same) | central (multifront's central input; training only) | counterfactual | main arm |
| `IPPO_CF_strict` | strict local (same) | local, strict input | counterfactual | attribution arm: separates the critic from the credit |

**Common to every arm:**

- The actor is multifront's `AnnounceActor` with `listens=False`, so announcements are zeros. This is the same
  network as multifront's silent arm.
- One actor network and one critic network are shared by the four honeypots, which tell themselves apart by the
  agent id. This is standard practice in MAPPO/IPPO benchmarks (Yu et al. 2022). The actor's initial weights
  depend on the seed only.
- Same budget: 696,320 joint ticks, which is 170 PPO updates of 64 bundles × 64 ticks.
- The same sequence of training bundles and the same selection bundles for a given (fold, seed).
- Multifront's checkpoint rule: 10 checks on 120 select bundles, highest per-stream E1, then P1, earliest wins
  ties.

**Strict local input** (per honeypot; field names from `concurrent_training/adapter.py`):

- **Kept:**
  - agent id (`L_AGENT`)
  - an attacker is in my zone (`L_SIGHTED`)
  - number of attackers in my zone (`L_NSEEN`)
  - techniques of the last command of each attacker in my zone, executed in my zone (`L_TECH`)
  - the response I chose last tick (`L_MYACT`). Multifront put the executed response here. After a denial the
    executed response is `ordinary`, which would reveal the denial, so this study uses the honeypot's own
    choice (decision g).
  - I engaged last tick (`L_ENGAGED`)
- **Set to zero** (12 of the 106 dimensions; the actor keeps its size):
  - a redirect announced into my zone (`L_WIRED`), which another honeypot made
  - my zone's compromised flag (`L_COMP`), a simulator flag a real honeypot does not have
  - the team's high-response load (`L_LOAD`)
  - the bundle's tick counter (`L_STEP`), which also counts the time attackers spent in other zones
  - occupancy of every zone (`L_OCC`)
  - my last high request was granted or denied (`L_GRANTED`, `L_DENIED`). A denial shows that other honeypots
    took the team's high slots (decision g).

**History (h).** For honeypot i and attacker k, h(i,k) is the frozen (fold, seed) encoder applied to the last 16
commands of k that honeypot i itself saw executed in its zone. This is its own window, as in Tushit's
`strict_ippo_pilot` (fully independent version). If honeypot i has not seen k, h(i,k) is zero. The reliability
factor (v.1's calibrated confidence score of h, times the recent-error factor) is computed from the same own
window; a zero h gets reliability zero (v.1's rule).

**Pooling.** The actor's pooling mask is the honeypot's own sighted flags instead of multifront's
active-attacker mask, so it averages only over the attackers in its zone now. If there are none, it uses its
state branch alone (the frozen actor's own rule).

**Borrowed histories: off.** Multifront gave 20% of training attackers the history table of another training
run. An own window is built online from the commands the honeypot saw, so there is no table to swap. This
difference from multifront applies to every arm.

**Critic inputs:**

- **Local critic:** the same layout and size as multifront's local critic (304 = 106 + 3 × 64 + 3 + 3).
  Multifront's version held the whole-attack h of every attacker and the active-attacker mask, which show
  attackers in other zones. Here it holds:
  - the strict local input
  - the own-window h of each attacker slot
  - the own sighted flags, which replace multifront's active-attacker mask
  - the own sighted flags again
- **Central critic:** multifront's central input (633 = 329 + 3 × 64 + 4 + 102 + 6), computed from the full
  state. It is used in training only and never reaches an actor. It holds:
  - global state
  - whole-attack h of every attacker
  - agent one-hot
  - the agent's full local input without its id
  - active-attacker mask and sighted flags

**Counterfactual credit** follows multifront's rule (`mf_rollout.py`):
C = [r + γV_i(s′)] − [r_cf + γV_i(s′_cf)], where the branch replays the same tick with the same uniforms and
honeypot i answering `ordinary`. In silent arms nobody hears announcements, so the other honeypots' requests are
the same in the branch. Only the simulator's outcome can differ, for example which high requests are granted.
The critic's targets are GAE returns in every arm.

## 5. Hyperparameter search (identical for every arm)

| Hyperparameter | Values tried | Default (C00) |
|---|---|---|
| learning rate (actor and critic) | 2.5e-4, 5e-4, 1e-3 | 5e-4 |
| PPO epochs | 5, 10, 15 | 10 |
| clip (policy ratio and value clipping) | 0.1, 0.2, 0.3 | 0.2 |
| entropy coefficient at the end (start fixed at 0.05) | 0.005, 0.01, 0.02 | 0.01 |
| GAE λ | 0.90, 0.95, 0.99 | 0.95 |
| critic hidden size | 128, 256 | 128 |

These values stay fixed: γ 0.99, 1 minibatch, max grad norm 10, Huber δ 10, 64 envs × 64 ticks, 10 checks,
actor network sizes, cost ramp 0.5, goal-loss penalty 5.

**Why these six:**

- PPO epochs and clipping are among the implementation factors that Yu et al. (2022) found MAPPO sensitive to.
- Learning rate, entropy coefficient and GAE λ are the usual PPO settings to tune.
- The critic size is included because the central critic's input (633) is about twice the local one (304).
- γ stays fixed because it defines the objective.

**The 12 configurations** come from `make_configs.py` → `configs.json` (sha256 `89e38f60…ec0f`, line endings LF). The design is
balanced: each level of a 3-level factor appears in 4 configs, each critic size in 6. C00 is the default. The
same 12 configs are used for every arm, so the comparison is paired.

| Config | lr | epochs | clip | entropy end | λ | critic |
|---|---|---|---|---|---|---|
| C00 | 5e-4 | 10 | 0.2 | 0.01 | 0.95 | 128 |
| C01 | 2.5e-4 | 15 | 0.3 | 0.005 | 0.90 | 256 |
| C02 | 1e-3 | 10 | 0.2 | 0.005 | 0.99 | 256 |
| C03 | 2.5e-4 | 15 | 0.3 | 0.02 | 0.90 | 256 |
| C04 | 5e-4 | 5 | 0.1 | 0.01 | 0.90 | 128 |
| C05 | 1e-3 | 5 | 0.1 | 0.02 | 0.99 | 128 |
| C06 | 2.5e-4 | 10 | 0.1 | 0.005 | 0.95 | 128 |
| C07 | 2.5e-4 | 10 | 0.2 | 0.01 | 0.99 | 256 |
| C08 | 1e-3 | 15 | 0.1 | 0.005 | 0.95 | 256 |
| C09 | 5e-4 | 5 | 0.3 | 0.01 | 0.99 | 256 |
| C10 | 1e-3 | 15 | 0.3 | 0.02 | 0.90 | 128 |
| C11 | 5e-4 | 5 | 0.2 | 0.02 | 0.95 | 128 |

## 6. Tuning stages (development data only)

Tuning uses only the training and select runs of folds MF1 and MF4, the same two folds as multifront's
development check (`CRITERIA.json`) and the P1 study (`p1_common.PILOT_FOLDS`).

- The folds are cyclic: the select runs of MF1 are the evaluation runs of MF2, and those of MF4 are the
  evaluation runs of MF5 (checked with `mf_folds.parts`). So MF2 and MF5 count as "seen" and never decide
  (section 8).
- The training runs of MF1 and MF4 include the evaluation runs of other folds. During tuning those runs only
  train policies; they are never scored.

- **Stage A, screen:** 3 arms × 12 configs × {MF1, MF4} × seeds {300, 301} = **144 cells**.
- **Stage B, re-test:** for each arm, the 3 best configs of stage A plus C00. If C00 is among the 3 best, the
  4th best joins. Each runs on {MF1, MF4} × seeds {302, 303, 304}, giving 3 arms × 4 × 6 = **72 cells**.
- **Score of one cell:** its selected checkpoint, evaluated on 240 fresh select bundles (uniform draws: cell
  seed + 5000, as in the P1 study).
- **Ranking of the configs of one arm**, in this order:
  1. Configs that pass the guard come before configs that fail it. Guard: the config's mean P1 is at least
     C00's mean P1 − 0.02, on the same folds and seeds. C00 always passes.
  2. Higher mean E1 over the config's cells (4 cells in stage A; 10 cells after stage B).
  3. Ties go to the lower config number.
- **Tuned config:** for each arm, the first of its four stage-B configs in this ranking, using all 10 cells of
  each.

Each arm's ranking uses only its own cells. No arm's choice depends on another arm.

## 7. Confirmation stage (needs the freeze and a separate instruction)

**Cells:** 3 arms × {tuned config, C00} × 5 folds × seeds 10–19 = **300 cells**. If an arm's tuned config is C00,
its cells run once, not twice. Each (fold, seed) gets a new encoder made by the frozen multifront recipe
(`mf_encoders.ensure`), 50 encoders in all.

**Evaluation:** each fold's held-out (eval) runs:

- 480 bundles in `primary`
- 240 bundles in each of `one_high_slot`, `no_dead_end_risk` and `staggered_starts`
- `muted` is skipped. It replaces announcements with zeros, and silent arms already hear zeros, so it would
  equal `primary`.

New seeds mean new uniforms and new bundle draws. But the recorded runs are the ones opened on 2026-12-22, so
**this is a second look at already-opened runs**, and it is labelled so everywhere.

**References** (no training, same bundles):

- every honeypot always answers `ordinary`
- uniformly random responses
- **best fixed response:** one response class for every honeypot, chosen per (fold, seed) on that cell's 240
  fresh select bundles by E1 then P1. All six classes are reported.

## 8. Decision rule

**Family F1 (decides).** The contrast is `MAPPO_CF_silent(tuned) − strict_IPPO(tuned)`, primary setting.

- Decisive folds: **MF1, MF3, MF4**. Apart from the opened multifront held-out itself, their evaluation runs were
  never scored during development or tuning.
- All five folds are reported beside them.
- 10 seeds per fold (10–19), paired by seed (same bundles), using multifront's `analysis.paired`: mean of fold
  means, interval over seeds.

| Endpoint | Minimum | Guard |
|---|---|---|
| E1 (engaged commands per stream) | at least +0.5 | P1 not lower by more than 0.02 |
| Depth (distinct engaged techniques per stream) | at least +0.5 | P1 not lower by more than 0.02 |
| P1 (share of eligible attacks that never reach their goal) | at least +0.03 | E1 not lower by more than 5% |
| Cost per engaged command (a cell's total executed cost ÷ its total engaged commands) | at least 5% lower than strict_IPPO's mean | E1 not lower by more than 5% |

Minimums, guards and percentages all use the mean over the three decisive fold means. "5%" is relative to
strict_IPPO's mean.

An endpoint passes only if all four of these hold:

1. The mean difference over the three decisive fold means reaches its minimum.
2. Its two-sided p, Holm-adjusted over the four endpoints, is below 0.05, with the right sign.
3. All three decisive fold means have the right sign.
4. Its guard holds.

The E1 and P1 minimums are multifront's and were not chosen for this study. The depth minimum (+0.5, half a
technique per attack) and the cost minimum (5%) were set by the study owner before the freeze (section 12).

**Family F2 (attribution; only for endpoints that passed F1).**

- Central critic: `MAPPO_CF_silent − IPPO_CF_strict`
- Credit: `IPPO_CF_strict − strict_IPPO`

These use the same conditions 2–4 (no minimum). Holm is over the two attribution contrasts of each endpoint, as
in multifront.

**Descriptive, decides nothing:**

- the tuning effect (tuned − C00) per arm
- the same contrasts with C00
- the three sensitivity settings
- the references
- all five folds

**What can be claimed** (multifront's wording; `CRITERIA.json` → `conclusions`). Every claim adds "(CAM-LDS
multifront world; second look at opened runs)".

- **F1 passes and the central-critic contrast passes:** "With equal tuning and identical strict local inputs,
  MAPPO with counterfactual credit gives better [endpoint] than strict IPPO, and the central critic is needed for
  it." The method is named "MAPPO with counterfactual credit", never plain MAPPO.
- **F1 passes, the central-critic contrast does not:** "Centralised training with counterfactual credit gives
  better [endpoint] than strict IPPO, but the gain is not shown to need the central critic." As in multifront,
  this is a result about the credit rule, not about MAPPO over IPPO.
- **An endpoint fails:** "Better [endpoint] than strict IPPO is not shown."
- **No endpoint passes:** "After equal tuning, MAPPO_CF_silent and strict IPPO are not shown to differ."

## 9. Rules that cannot change after the first stage-A cell

None of these may change: the grid, the configs, the seeds, the folds, the arms, the input definition, the
endpoints, the minimums, the ranking rule, the decision rule or the settings.

No re-tuning after confirmation results are seen. An engineering bug gets a documented fix, and the whole stage
that used the faulty code runs again.

## 10. Engineering checks before stage A (local; all must pass)

1. **Strict input:** in the input builder, changing anything outside the allow-list leaves every actor input and
   every local critic input unchanged: attackers in other zones, other honeypots' requests and executed
   responses, my own executed response after the team's limit, the team load, redirects, compromise flags and
   the tick.
2. **Own-window h** equals the frozen encoder applied directly to the commands this honeypot saw. The
   reliability factor is checked the same way.
3. **Pooling:** adding an attacker in another zone leaves a honeypot's logits unchanged.
4. **Equivalence:** with the strict input switched off, borrowed histories switched on and the critic at 128,
   the new code reproduces multifront's trainer exactly at a tiny budget, for `MAPPO_CF_silent` and for an IPPO
   arm built with `listens=False` inside the test (multifront itself is not edited).
5. **Critic:** the new critic with 128 hidden units has the same weights as the frozen `M.Critic` for the same
   seed.
6. **Counterfactual branches** copy each honeypot's own windows. The credit equals an explicit replay.
7. **Resume:** a resumed cell equals an uninterrupted one.
8. **Held-out guard:** no stage-A/B code path can read an evaluation run. Tested as in the P1 study.
9. **Identity:** each cell's identity includes arm, config, fold, seed, budget, input definition and code hashes.
10. **Timing:** a smoke run on PC 2 measures the cell time and the encoder time. Own-window h needs encoder calls
    during rollouts.

## 11. Compute (estimates)

These are based on PC 2's teacher pilot: IPPO 117 s and MAPPO_CF 220 s per cell, 4 workers, CUDA. The
counterfactual arms are assumed to take as long as MAPPO_CF. Own-window h may be slower; check 10 measures it.

| Stage | Cells | PC 2, 4 workers |
|---|---|---|
| A | 144 | ~1.9 h |
| B | 72 | ~0.9 h |
| Confirmation (training) | 300 | ~3.9 h |
| Encoders (10 for tuning, 50 for confirmation) and held-out evaluation | — | measured in check 10 |

With PC 1 and PC 2 together, each with 4 workers, the times roughly halve.

## 12. Decisions taken by the study owner (2026-12-23)

| # | Decision | Taken | Not taken |
|---|---|---|---|
| a | History h | own window (Tushit's strict version) | whole-attack h of the attackers in my zone (the proposal's "shared context") |
| b | Attribution arm IPPO_CF_strict | kept | dropped |
| c | Cost minimum | 5% lower | another value |
| d | Depth minimum | +0.5 per stream | another value |
| e | Decisive folds | MF1, MF3, MF4 | all five (MF2 and MF5 were scored in tuning) |
| f | Parameter sharing | one shared actor and one shared critic, as in multifront | separate networks per honeypot (Tushit's fully independent version) |
| g | Own-request feedback | `L_GRANTED`, `L_DENIED` zeroed; `L_MYACT` shows the chosen response (section 4) | kept |
| h | Extra seeds for the decisive contrasts | none: 10 seeds (10–19) per fold | seeds 20–29 on MF1, MF3, MF4 |

Why (g): it is the strictest reading of "an independent learner sees only its own zone". It also widens the
gap between what the local and the central critic know.

## 13. Limitations

- **Second look:** the recorded evaluation runs were opened on 2026-12-22. New seeds give new draws, not new
  attacks.
- **No unseen attack family:** every fold tests new runs of families seen in training. The proposal's
  generalisation question is not tested here.
- **Simulated world:** the overlap of the three attacks, the response effects and the dead-end risk are
  simulated. In this world P1 cannot exceed about 0.62 for any policy.
- **Endpoints chosen after looking:** depth and cost per engaged command were added after the opened multifront
  secondary analysis (2026-12-22) showed MAPPO_CF ahead of IPPO on them. They are tested on new seeds of the
  same runs.
- **Encoder mismatch:** the encoder was trained on whole-attack histories. An own window skips the commands
  executed in other zones, so the encoder sees a different kind of input. This affects every arm's actor
  equally.
- **Small search:** 12 configurations, 2 tuning folds.
- **Reported alongside:** multifront's opened result and EEMARL v.1's sealed test (MAPPO worse than IPPO, both
  Holm p = 0.0405), as multifront does.
