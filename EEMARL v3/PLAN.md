# EEMARL v3 plan

Version 0.12, 2026-12-30. **Status: Stage 0 done; Stage 1 done on development data (GO, section 5.1); Stage 2 in
progress: first pass done, G1 passes on CAM-LDS and fails on CasinoLimit (section 5.2); audit done on PC 1 (section
5.3); 62 checks pass. Stage 3 (CAM-LDS only) done on development data: 0.2 failed the gate on P1 (−3.7%, MF4); 0.3
(rule branch + slot-order feature) PASSES (every endpoint within 0.14% of the teacher; section 5.4). Stage 4
pilot (team inputs, the study owner's decision of 2026-12-27) done on PC 2, all 60 cells, development data: the
counterfactual credit rule improves the start on all four endpoints, the central critic adds nothing to it, and E1
stays below comparator (a) (section 5.5). Stage 4 0.2 pilot (KL anchor released at a quarter of the
budget) done on PC 2: small, not significant gains over 0.1; `ippo_cf` now ties comparator (a) on E1 (section 5.6).
Comparator (a) decided 2026-12-28: `joint:predicted_burn` with standing decoys in DMZ, LAN and User (Stage 1
addendum). Stage 4 0.3 (BC start of (a), tuned configurations, c* = the start's cost, budget x2; section 5.7) done
on PC 2: `mappo_cf` beats comparators (a) and (b) by the provisional minimum on P1, depth and cost, but not on E1
(+0.25 against (a)), and the central critic still adds nothing over the credit rule. Stage 4 0.4 (0.3 with the
budget x3) done on PC 2: E1 +0.33 against (a), still below the minimum; the budget lever is used up (section 5.9).
Decisions of 2026-12-29: one last lever (0.5, a privileged central critic, with a stop rule); only comparator (a)
decides; the method is EEMARL v3; `ippo_cf` is not run in the confirmation; CasinoLimit stays in it (section 5.9).
Stage 4 0.5 built, not yet run. Stage 4C (own-zone actors) done on the dev PC: the central critic adds nothing
there either (section 5.10). Confirmation built 2026-12-30 (section 5.11): CasinoLimit's comparator (a) =
`joint:predicted_sum+low[start,bastion,meet]`; arms EEMARL v3, (a), strict IPPO; CRITERIA_v3.md FROZEN 2026-12-30, revision 1 the same day before any confirmation training (condition 1 = P(better than (a)) ≥ 0.75 on every endpoint; the first freeze's minima reported); EEMARL v3 = mappo_cf (0.5 missed its stop rule).** CasinoLimit goal rule: `privesc`
(the study owner's decision, 2026-12-26). CRITERIA_v3.md is frozen (2026-12-30). No v3 code has built an evaluation bundle; see 5.11 for the encoder
deviation.

EEMARL = Encoder-Enhanced Multi-Agent Reinforcement Learning for Adaptive Honeypot Deception. Four fixed honeypots
choose one of six responses per tick; only the responses adapt.

## 1. Aim

Win on all four endpoints (**E1, P1, depth, cost per engaged command**) on **CAM-LDS and CasinoLimit**, in one
three-attack world, against:

- **(a) the strongest deployable rule**, chosen on development data. The candidates are every deployable rule of
  Stage 1 (fixed, presence, allowed and lookup rules, with their burn, summed and standing-decoy variants) plus Stage
  2's `predicted` rule. One rule per dataset is chosen by E1 (section 8);
- **(b) strict IPPO**, with the same inputs, budget, warm start and tuning. Since 2026-12-29 (the study owner's
  decision, section 5.9) (b) is a reported ablation, not a decisive comparator: only (a) decides.

Each endpoint is decided by criteria frozen before the confirmation. A failed endpoint is reported as failed.

**Development or independent evaluation.** Every CAM-LDS and CasinoLimit attack was analysed in earlier studies. On
these datasets, v3's confirmation is a re-confirmation on **new draws** (new seeds and bundles), not on new attacks. The
only independent test is a third dataset that stays sealed until v3 is frozen (section 4).

## 2. Diagnosis: what the earlier results show

| Endpoint | CAM-LDS (three-attack world) | CasinoLimit | Cause |
|---|---|---|---|
| E1 | Tuning confirmation: MAPPO_CF_silent − strict IPPO **+0.397**, short of the 0.5 minimum; MF3 −0.091 | Transfer: −0.096; best_fixed 21.21 vs strict IPPO 20.63 | The learners do not know what the next command is, where it executes, or whether its attacker is exposed |
| P1 | PASS +0.058 (credit rule only). Even the best response leaks each goal command 10% of the time, so the world caps P1 at about 0.62 (MF1 0.619, MF4 0.631; dev data) | Undefined in the transfer world | Goal commands are missed while the attack is still unexposed, mostly at DMZ. At the first goal command a ridge probe from the history picks a response scoring 0.70, against 0.90 for the best (P1 study, dev data) |
| Depth | PASS | +0.002 | CasinoLimit: both learners stop at the same simple policy |
| Cost per engaged | **FAIL +0.112 (worse)**; counterfactual credit alone +0.183, central critic −0.071 | PASS −0.315 (credit rule only) | Counterfactual credit learns partner provision without knowing when a lure will need it (below) |

Facts found while building Stage 0 (development score bundles of the frozen cells):

- **High responses in idle zones.** strict IPPO's high responses meet an arriving command in 96% of cases
  (`useful_high_share`; MF1 0.996, MF4 0.930). MAPPO_CF_silent's do so in 85%, and it engages lures 3.85 times per
  bundle against strict IPPO's 1.92 (Stage 1, section 5.1). Its extra high responses act as lure partners: that is where
  its P1 and E1 gain comes from, and also its cost.
- **Announcements may cut that cost, but not consistently.** In multifront (opened, exploratory), MAPPO_CF with
  announcements − MAPPO_CF_silent: cost per bundle −1.14 [−2.09, −0.19] on average, yet cheaper in only 2 of 5 folds;
  E1 +0.11 (Holm p 0.07). A honeypot that hears a lure announced can provide a partner only when one is needed, so v3
  tests announcements again as a component with its own ablation (section 6.5).
- **Partner provision carries the team's P1.** P1-study factorial (privileged rules, MF1 select): provision raises P1
  from 0.314 to 0.489 and E1 from 10.44 to 13.54, and cuts dead-end exposures from 0.342 to 0.061 per stream.
- **CasinoLimit attackers are mostly exposed.** 63–64% of the frozen learners' streams end exposed (runs are long:
  median 41 commands). The learners almost never lure (0.001–0.17 lure engagements per bundle). strict IPPO pays 47.4
  cost per bundle against 23.7 (MAPPO_CF_silent) and 17.8 (IPPO_CF_strict) at similar E1 (Stage 1, no-goal world).

## 3. World rules that stay fixed

Efficacy 1.0, β 0.2, the payoff table, K = 2 high slots, dead-end exposure 0.4, partner capacity 1, one-tick hold, costs
(high 0.5, low and lure 0.1, ordinary 0), cost charged for every executed response, recorded movement, goal_steps 1,
three attacks per bundle with aligned starts (multifront).

**Why.** Changing them changes the numbers without making the defence better, and a reviewer would see it first. The
one world addition is CasinoLimit's goal (section 6.2). Without it, P1 does not exist there. With goal rule `none`, the
CasinoLimit world is the frozen transfer world spec for spec (tested).

## 4. Data, folds and seeds

- **Development reads only TRAIN and SELECT runs.** v3 development scores the select runs of MF1 and MF4 (CAM-LDS) and
  CL1 and CL4 (CasinoLimit). This is the tuning study's practice. `v3_setup.dev_bundles` has no evaluation split.
- **Decisive confirmation folds: MF1, MF3, MF4 and CL1, CL3, CL4.** Their evaluation runs are never scored in v3
  development. MF2, MF5, CL2 and CL5 are reported but do not decide, because their evaluation runs are the development
  select runs.
- **Seeds.** Development uses the learner seeds 10–19 (paired bundles). The confirmation uses new seeds, fixed in
  CRITERIA_v3 before the run.
- **Third dataset (independent test).** It is chosen against the requirement list R1–R9 before v3 is frozen, and stays
  sealed until the confirmation is opened. Candidate: Windows-APT 2025 (36 Caldera scenarios, CC BY); whether its
  command sequences can be recovered is not yet verified.

## 5. Stages and gates

| Stage | Work | Where | Gate to the next stage | Status |
|---|---|---|---|---|
| 0 | v3 world wiring, CasinoLimit goal, deployable burn posterior, rules, 30 checks (regression, leakage, goal) | any PC | All checks pass; frozen numbers reproduced exactly | **done** |
| 1 | Headroom: every rule by information level on the learners' own development bundles | any PC (CPU, ~30 min) | Per endpoint and dataset: headroom ≥ 2 × minimum against each comparator (section 5.1) | **done (development data): GO, see 5.1** |
| 2 | Encoder v3 on development folds, judged as a decision rule: the joint rule on its predictions (level `predicted`) in the Stage 1 harness | any PC (CPU: minutes) | G1–G4 of section 5.2 | first pass done (encoder 0.2): G1 CAM-LDS pass, CasinoLimit fail; G2 pass; G3 fail; G4 pass |
| 3 | v3 actor inputs (decision features, deception memory); greedy rule on predictions; behaviour cloning | PC 1 | BC policy within 2% of its rule on every endpoint | **done (development data, CAM-LDS): 0.3 PASS** (within 0.14% on every endpoint); 0.2 FAIL (P1 −3.7%); section 5.4 |
| 4 | MARL: MAPPO with counterfactual team credit, local cost, cost Lagrangian, announce-then-act; equal HPO for all learned arms | PC 1, ~1 day | Development pilot | **0.1 pilot done on PC 2 (60 cells): credit rule helps, central critic adds nothing, E1 < comparator (a) (section 5.5); 0.2 pilot done: no clear gain over 0.1, `ippo_cf` ties (a) on E1 (section 5.6)** |
| 5 | Development pilot → power analysis → CRITERIA_v3 (minima, seeds, folds); **the study owner freezes it** | PC 1 | Frozen criteria | |
| 6 | Confirmation on both datasets, opened once (**the study owner's decision**) | PC 1, 10–15 h per dataset | – | |
| 7 | Third dataset, independent test | PC 1 | Dataset passes R1–R9 | |
| 8 | THESIS_EVIDENCE and checklist update | any PC | – | |

### 5.1 Stage 1 result (development data)

The select runs of MF1 and MF4 (CAM-LDS) and of CL1 and CL4 (CasinoLimit) were scored on the frozen learners' own score
bundles (seeds 10–19 × 240 bundles), paired by seed. All 47 rules ran in every world: the CAM-LDS world and the four
CasinoLimit goal rules. Reports: `results/headroom/<dataset>_<goal>/HEADROOM.md`.

Privileged rules see the simulator's present: the command about to execute, its zone, exposure and goal flags. They
are references, not policies, and not proven upper bounds. Deployable rules use only what a defender can log.

**Levels.** In the table, a dash means P1 is not defined.

| World | Rule or learner | E1 | P1 | depth | cost/eng |
|---|---|---|---|---|---|
| CAM-LDS | best_fixed (fixed high_environment) | 4.64 | 0.004 | 3.35 | 2.054 |
| | best deployable rule (joint:lookup_burn+low) | 9.51 | 0.197 | 5.61 | 0.945 |
| | count lookup alone (joint:lookup) | 9.02 | 0.185 | 5.34 | 0.770 |
| | strict IPPO C00 | 10.54 | 0.313 | 6.95 | 0.713 |
| | MAPPO_CF_silent C10 | 11.05 | 0.376 | 8.84 | 0.714 |
| | best privileged (joint:current_goal_burn) | 15.08 | 0.445 | 11.42 | 0.440 |
| CL, goal privesc | best_fixed = best deployable (fixed low_network) | 18.68 | 0.011 | 7.44 | 0.734 |
| | best privileged | 25.02 | 0.215 | 9.38 | 0.219 |
| CL, goal arrival | best_fixed = best deployable (fixed low_network) | 19.02 | 0.239 | 7.40 | 0.718 |
| | best privileged | 25.34 | 0.438 | 9.43 | 0.221 |
| CL, no goal (frozen world) | best_fixed = best deployable (fixed low_network) | 20.80 | – | 7.95 | 1.007 |
| | strict IPPO C00 | 20.21 | – | 7.90 | 0.784 |
| | MAPPO_CF_silent C10 | 20.07 | – | 7.89 | 0.394 |
| | IPPO_CF_strict C10 | 19.23 | – | 7.72 | 0.304 |
| | best privileged | 25.71 | – | 9.52 | 0.221 |
| CL, goal all | fixed low_network | 16.85 | 0.009 | 7.11 | 0.739 |
| | best privileged | 21.53 | 0.077 | 8.81 | 0.213 |

**Standing decoys (`+low`).** In this variant, every zone that a deployable rule leaves without a want answers
low_network. That lets the rule answer the first command of an attack in a new zone. The effect, over the six base
rules (+low − base):

| World | E1 | P1 | cost per engaged |
|---|---|---|---|
| CAM-LDS | +0.32 to +0.35 | ≈ 0 | +0.24 to +0.29 |
| CL privesc | +0.71 to +1.04 | +0.002 to +0.005 | +0.46 to +0.79 |
| CL arrival | +1.61 to +3.27 | +0.08 to +0.18 | +0.43 to +0.76 |
| CL no goal | +0.72 to +1.02 | – | +0.62 to +1.13 |

With it, the best information rule (joint:lookup_sum+low) comes within 0.31–0.47 E1 of fixed low_network on
CasinoLimit. In the no-goal world it beats the frozen learners on E1 (20.34 against 20.07–20.21). Still, **no deployable
rule beats fixed low_network** in any CasinoLimit world. On CAM-LDS the best deployable rule becomes
joint:lookup_burn+low (E1 9.51, P1 0.197, depth 5.61, cost 0.945), still below every learner.

**Gate: GO on all four endpoints, on both datasets, against every comparator.** The privileged joint rule beats every
comparator by at least twice the minimum. The frozen learners are compared in the frozen worlds only (CAM-LDS, and
CasinoLimit without a goal); in CasinoLimit's goal worlds they were never trained.

| Comparator | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| CAM-LDS, strict IPPO | +4.54 [4.32, 4.76] | +0.131 [0.109, 0.154] | +4.48 [3.98, 4.97] | −0.289 [−0.348, −0.231] |
| CAM-LDS, MAPPO_CF_silent | +4.03 [3.85, 4.21] | +0.069 [0.056, 0.083] | +2.58 [2.45, 2.72] | −0.291 [−0.330, −0.252] |
| CL privesc, fixed low_network | +6.34 [6.09, 6.59] | +0.204 [0.196, 0.212] | +1.94 [1.88, 2.00] | −0.515 [−0.522, −0.508] |
| CL arrival, fixed low_network | +6.32 [6.08, 6.56] | +0.199 [0.188, 0.209] | +2.03 [1.97, 2.08] | −0.497 [−0.504, −0.491] |
| CL no goal, fixed low_network | +4.91 [4.69, 5.12] | – | +1.57 [1.52, 1.62] | −0.786 [−0.796, −0.775] |
| CL no goal, IPPO_CF_strict (lowest cost) | +6.48 [6.10, 6.86] | – | +1.79 [1.71, 1.88] | −0.083 [−0.148, −0.018] |

**Where the headroom is.** Paired contrasts, independent / joint coordination. P1 is in brackets where it is defined.

| Lever | CAM-LDS | CL privesc | CL arrival | CL no goal |
|---|---|---|---|---|
| Count-lookup prediction (lookup − allowed), E1 [P1] | +1.37 / +1.46 [+0.165 / +0.161] | +3.59 / +1.89 [+0.001 / −0.025] | +2.79 / +0.79 [+0.006 / −0.091] | +4.17 / +2.34 |
| Perfect techniques (tech − lookup), E1 [P1] | +2.43 / +3.75 [+0.041 / +0.130] | −2.48 / +3.25 [+0.008 / +0.105] | −1.42 / +5.39 [−0.012 / +0.252] | −3.27 / +2.72 |
| Coordination (joint − independent) at lookup, E1 [P1] | +0.73 [−0.003] | +2.34 [+0.029] | +2.14 [+0.043] | +3.21 |
| Coordination at tech, E1 [P1] | +2.04 [+0.086] | +8.07 [+0.126] | +8.94 [+0.307] | +9.20 |
| Zone alone (zone − allowed), E1 [P1] | +0.05 / +0.29 [0.000 / +0.001] | +0.25 / +0.44 [+0.004 / −0.021] | +0.62 / +1.01 [+0.062 / +0.042] | +0.22 / +0.55 |
| Deployable burn (lookup_burn − lookup), cost [E1] | −0.108 / −0.071 [+0.05 / −0.07] | −0.189 / −0.265 [−0.30 / −0.65] | −0.178 / −0.272 [−0.32 / −0.60] | −0.332 / −0.479 [−0.30 / −0.77] |
| Summed two-stream rule (lookup_sum − lookup), E1 | −0.20 / −0.06 | +1.37 / +0.62 | +1.10 / +0.51 | +1.52 / +0.71 |

**Reading.**

1. **Knowing the next command's techniques is the main lever on both datasets.** On CAM-LDS a first-order count lookup
   of the next technique set, fitted on each fold's training runs, recovers about a third of the E1 gap between
   "answer the last command" and "know the current command" (28–36%), and 55–80% of the P1 gap. The rest needs a
   better predictor. The frozen learners already beat the count lookup on CAM-LDS by 1.5–2.0 E1 and 0.13–0.19 P1.
2. **Coordination is worth much more on CasinoLimit, and on both datasets it grows with information.** With perfect
   techniques, the joint rule adds +8 to +9 E1 on CasinoLimit against +2.0 on CAM-LDS. With the count lookup it adds
   +2.1 to +3.2 against +0.7.
3. **On CasinoLimit, the best answer to the current command is harmful without coordination.** independent:tech is
   1.4–3.3 E1 below independent:lookup: unpartnered lures dead-end and expose the attacker. Partner provision turns the
   same information into the largest gain measured.
4. **The deployable burn posterior is a cost lever.** It is calibrated under every deployable rule (ECE ≤ 0.007) and cuts
   cost per engaged by 0.07–0.48, at an E1 change of −0.8 to +0.05 under these simple threshold rules.
5. **CasinoLimit P1 is lost mostly to exposure before the goal.** Under fixed low_network, joint:lookup and the best
   privileged rule, 46–63% of the eligible attackers' goal commands meet an attacker who is already exposed (privesc;
   53–54% under arrival). On CAM-LDS the share is 12–28%. Answering the first command in a new zone matters under the
   arrival goal: zone knowledge alone adds +0.04 to +0.06 P1.
6. **No deployable rule beats fixed low_network on CasinoLimit, and fixed low_network beats every frozen learner on E1**
   (+0.59 to +1.57, no-goal world). On CAM-LDS no deployable rule reaches any learner.
7. **The goal rule "all" makes P1 nearly impossible** (best privileged 0.077), so it stays a reference only.

Notes on the levels:
- In the no-goal world, the frozen `current_goal` level differs from `current` only by its two-stream rule. So on
  CasinoLimit most of the measured "goal knowledge" E1 gain (+1.8 to +2.0) is the two-stream rule.
- Under privileged burn rules the probe posterior is miscalibrated (ECE 0.10–0.17). The actions there reveal the
  hidden exposure, so the probe's independence assumption fails. This is expected and does not affect deployable
  actors, whose actions depend on logged history only.
- Each re-run that added levels reproduced every earlier rule result exactly, over 100 jobs each: 2,700 of 2,700
  results after adding lookup and the summed rule, 3,500 of 3,500 after adding standing decoys.

### 5.2 Stage 2 gate (defined before the decision-rule results)

Encoder v3 (`v3_encoder.py`) is trained on each development fold's training runs only. Its predictions are used live
by the `predicted` levels of `v3_rules.py`, from the logged command records. The decision rules run in the Stage 1
harness (`v3_headroom.py --stage 2`) on the same score bundles, paired by seed. The gate has four parts:

| | Test | Data |
|---|---|---|
| G1 | joint:predicted − joint:lookup ≥ +1.0 E1 (mean of fold means), on CAM-LDS and on CasinoLimit (privesc) | development select runs |
| G2 | On CasinoLimit (privesc), the best `predicted` rule ≥ the best deployable rule without the encoder, on E1 (paired mean ≥ 0) | development select runs |
| G3 | Held-out-scenario best-response accuracy of the encoder above repeat_previous (pooled over the scenarios of each fold's training runs) | CAM-LDS development runs; not applicable to CasinoLimit (one CTF, the runs are players) |
| G4 | ECE ≤ 0.15 on candidate techniques (q ≥ 0.05) | select runs of every development fold |

- **G1 uses joint coordination.** Stage 1 showed that, without coordination, better knowledge of the techniques lowers
  E1 on CasinoLimit (independent:tech is 1.4–3.3 below independent:lookup). The independent pair is reported.
- **Reported with the gate:**
  - the second-order count lookup (`lookup2`), which a learned encoder must beat before an "encoder" claim;
  - the privileged `tech` rule, the ceiling for perfect techniques.

**Result, encoder 0.2 (development data; report `results/stage2/STAGE2.md`).** Encoder 0.1's reports are kept in
`results/stage2_iterations/v0.1/`. Changes from 0.1 to 0.2:
- the training cap was raised (the inner-validation best epoch had been at the cap);
- a novelty fallback was added;
- the state tree was bounded for memory.

| | Result | Verdict |
|---|---|---|
| G1 CAM-LDS | joint:predicted − joint:lookup +1.65 E1 [1.56, 1.74] (independent +1.47); 0.1: +1.36 | PASS |
| G1 CasinoLimit privesc | +0.56 [0.46, 0.67] (independent +1.01); 0.1: +0.41 | **FAIL** |
| G2 | joint:predicted_sum+low − fixed low_network +0.14 E1 [0.08, 0.20]; cost per engaged +0.099 (worse), P1 ≈ 0 | PASS |
| G3 | held-out scenarios: encoder 0.596 / 0.577 against repeat_previous 0.615 / 0.611 (MF1 / MF4); 0.1: 0.443 / 0.497 | **FAIL** |
| G4 | ECE 0.093, 0.104 (CAM-LDS), 0.026, 0.020 (CasinoLimit) | PASS |

Reading:

1. **CAM-LDS: the encoder carries decision value beyond count models.**
   - Best-response accuracy on the select runs is 0.905 / 0.860, against 0.753 / 0.651 for the lookup and 0.854 /
     0.703 for the second-order lookup.
   - As a decision rule it adds +1.02 E1 over `lookup2`.
   - joint:predicted against strict IPPO: E1 10.67 vs 10.54, depth 8.20 vs 6.95, cost per engaged 0.636 vs 0.713, but
     P1 0.257 vs 0.313. joint:predicted_burn+low reaches E1 11.10, above MAPPO_CF_silent (11.05).
   - The privileged `tech` rule is still 2.1 E1 above.
2. **CasinoLimit: next commands are hard to predict.**
   - Accuracy is 0.649 / 0.678, against 0.617 / 0.675 for the lookup.
   - The encoder still adds +1.7 to +2.0 E1 over `lookup2`, which overfits there.
   - With standing low decoys and the summed rule, it is the first deployable rule above fixed low_network:
     - privesc world: 18.82 against 18.68;
     - no-goal world: 20.91 against 20.80, and above every frozen learner (19.23–20.21).
   - Its cost is higher (0.833 against 0.734).
   - P1 stays at about 0.01 under every deployable rule (privileged joint:tech 0.139). The P1 loss is exposure before the
     goal, a matter for the learners (Stage 3–4), not for prediction.
3. **No predictor generalises to unseen attack families.**
   - The novelty fallback and the longer training raised held-out accuracy from 0.44 / 0.50 to 0.60 / 0.58, still below
     repeat_previous.
   - Neither count lookup transfers either (0.37–0.38).
   - The rule in section 7 stands: no claim of generalisation to unseen attack families.
4. **Regression.** In the Stage 2 runs, every Stage 1 rule gives identical summaries: 440 of 440 in each of the three
   worlds.

### 5.3 Audit (development data; the reviewer's missing checks)

A review of Stage 0/1 found five checks missing. All five are built (`v3_audit.py`, `v3_verify.py`, `test_v3.py`,
146 rules of `v3_rules.audit_rules()`) and run on the Stage 2 bundles of the three worlds (`Run-Audit.ps1`, PC 1).

| # | Check | How |
|---|---|---|
| 1 | Which part of "joint" carries its gain | Factorial of the three parts (slot priority, cheap fallback when denied, partner provision): all 8 combinations at levels allowed, lookup, predicted, predicted_sum, tech; each part added to independent, removed from joint, and its main effect, paired by seed |
| 2 | Is joint's gain only more spending | Spending curves: the rule's scores minus price × cost, prices −2 … 3 (negative = subsidy). Joint − independent at matched cost per bundle (per seed, interpolated, reported with the seeds inside the other curve). Pareto frontier of every deployable rule and the frozen learners on E1, P1, depth, cost per bundle. Partner provision is not priced |
| 3 | Does the burn posterior need a shared decoy log | Every burn rule with the shared log (a deception console) and with each honeypot's own log only; calibration of both logs on all logged pairs and on the decision-relevant pairs (attack in the honeypot's view) |
| 4 | Stronger leakage tests | Changing future commands, other zones' commands and the random draws leaves every deployable rule's actions unchanged up to the change (45 rules); four privileged controls do change. The independent rule equals each honeypot's own proposal plus the simulator's budget, tick by tick, and does not change when the other honeypots' views are emptied. The own-log posterior reads only its own zone |
| 5 | Result verifier | Every run folder: complete job files (a missing learner file now stops the analysis instead of being skipped), bundle fingerprints, analysis recomputed from the jobs, encoder weights, and every job run again; no tolerance, a difference is reported with its size and the machine |

**Information scope, for reading the Pareto frontier.** Deployable rules see their own zone's view (attacks seen there
and wired, with their last techniques); `lookup2` and `predicted` add each such attack's logged commands in every zone;
`_burn` adds the shared decoy log, `_burn_own` only the honeypot's own log. The frozen learners' actors see more: the
encoded history of every active attack and the occupancy of every zone. A rule that does not dominate a learner may
still have less information than it.

Checks run on the dev PC before the audit run: 62 of 62 tests pass; the verifier's fast checks pass on all 8 earlier
run folders, and a corrupted copy of a run fails as it should (missing job, recomputed analysis, one changed number
found by the replay).

**Result (PC 1, 2026-12-26; development data; report `results/audit/AUDIT.md`).** Selftest 62/62 on PC 1. Every one of
the 16,220 saved rule results of the 11 run folders replays identically on PC 1 (another CPU and numpy build than the
dev PC). Recomputing the analysis from the saved jobs gives the saved numbers; only t-interval bounds and p values
differ, in the last bit (relative ≤ 5e-15, scipy's t distribution in another build), which the verifier now reports as
'last bit' instead of failing. Verification on PC 1 after that fix: **PASS** (11 folders, 16,220 of 16,220 replayed
results identical; commit 0dec849ff). The audit runs reproduce Stage 2 exactly (520 of 520 shared results per world). Joint −
independent, mean of fold means [95% interval]:

| | CAM-LDS | CasinoLimit privesc | CasinoLimit, no goal |
|---|---|---|---|
| Joint − independent, E1 (lookup / predicted) | +0.73 / +0.90 | +2.34 / +1.89 | +3.21 / +2.88 |
| … of which partner provision (main effect, E1) | +0.38 / +0.58 | all of it | all of it |
| Slot priority, cheap fallback (main effects, E1) | +0.09 to +0.25 | exactly 0 | exactly 0 |
| At the joint rule's spending (independent subsidised), E1 | +0.63 [0.59, 0.67] / +0.82 [0.74, 0.89] | +2.05 [1.90, 2.21] / +2.27 [2.15, 2.39] | +2.85 [2.64, 3.05] / +3.04 [2.89, 3.18] |
| At the independent rule's spending (joint priced), E1 | +0.47 [0.43, 0.52] / **−1.10** [−1.20, −0.99] | not reachable (0/20 seeds) | not reachable (0/20 seeds) |
| Deployable rule dominating a frozen learner (E1, P1, depth, cost) | none | no learners | none |
| Deployable rule dominating best_fixed | 139 rules | none | none |
| Own − shared decoy log, cost per bundle | +0.19 to +1.25 | +0.12 to +6.42 | +0.31 to +19.30 |
| Burn posterior ECE in view, shared / own log | 0.004 / 0.069 | 0.001 / 0.203 | 0.001 / 0.379 |

Reading:

1. **Joint coordination is mostly partner provision.** Supplying a high partner for a lure elsewhere carries most of
   the joint rule's gain on CAM-LDS and all of it on CasinoLimit. On CasinoLimit the slot priority and the cheap
   fallback change nothing: more than K = 2 zones never want a high response at once there. A learned coordination
   claim must therefore be about partner provision, which needs to know that another honeypot is luring.
2. **The gain is not only more spending, but it depends on the budget.** Subsidising the independent rule up to the
   joint rule's spending leaves joint ahead on every dataset (+0.6 to +3.0 E1, lower cost per engaged). Pricing the
   joint rule down to the independent rule's spending keeps it ahead with the lookup (+0.47), but with the encoder's
   predictions it falls behind (−1.10 E1, CAM-LDS). On CasinoLimit the joint rule cannot be priced down that far,
   because partner provision is not priced.
3. **No deployable rule dominates a frozen learner**, on either dataset with learners. On CAM-LDS many rules dominate
   best_fixed; on CasinoLimit none does (fixed low_network stays on the frontier). The learners' actors see more than
   the rules (above), so this is not a like-for-like information comparison.
4. **The burn posterior needs a shared decoy log.** With only its own log a honeypot spends more (up to +19.3 per
   bundle on CasinoLimit) for at most +0.28 E1, and its posterior is badly calibrated: on CasinoLimit without a goal its
   Brier score is worse than the base rate (0.404 against 0.218). The shared log stays calibrated (ECE ≤ 0.005).
   Every `_burn` result therefore assumes a deception console that pools the decoys' logs; this is stated as a world
   assumption, not shown to be deployable without one.

### 5.4 Stage 3: behaviour cloning of the decision rule (CAM-LDS, development data)

Decided by the study owner on 2026-12-27: Stage 3 on CAM-LDS only; the teacher is `joint:predicted` (the joint rule on
encoder v3's predicted scores; the lowest cost per engaged command of the strong deployable rules, no subsidy, no
shared-log burn levels). Code: `v3_stage3.py` 0.3, checks `test_stage3.py`, PC 1 command `Run-Stage3.ps1`.

**Design** (fixed before the run; the full description is in the docstring of `v3_stage3.py`).
- Actor input per honeypot (deployable, past only), 191 values in 0.2 (211 in 0.3, see below):
  - global: K, partner capacity, tick, own zone, own place in the rotating priority;
  - the own zone block in a fixed place, then the four zone blocks in rotating-priority order. A block holds the
    zone's want under the teacher's information (has a want, high or not, which high class, which cheap class,
    margin), attacks seen and wired there, and their largest burn posterior, goal hazard and P(next command there);
  - up to three attack slots (DeepSets): predicted and last-command response scores, P(moved), goal hazard, burn
    posterior, novelty fallback, commands logged, and where the attack is relative to the honeypot;
  - deception memory: the honeypot's own last 4 executed responses and its own decoy-log outcomes.
- Two information scopes:
  - **team**: every honeypot's view, i.e. a deception console with a shared attack log and a shared decoy log. This
    is the joint teacher's information plus the burn posterior.
  - **local**: the honeypot's own view, the burn posterior of its own decoy log, its own memory.
- Sufficiency (checked): from one honeypot's team features, a hand decoder gives exactly the teacher's action for the
  joint rule and five other coordination combinations. From the local features, the own proposals execute exactly as
  the independent rule. So a team BC gap is a learning gap, not missing information.
- Arms, each × MF1/MF4 × seeds 10–19:
  - `bc_team_joint` (team, joint teacher): **the gate**;
  - `bc_local_joint` (local, joint teacher): a diagnostic of what a decentralised actor reaches;
  - `bc_local_independent` (local, independent teacher): a control.
- Training: DAgger with 4 rounds × 300 training bundles; teacher share 1, 0.5, 0.25, 0. Cross-entropy, Adam. Only the
  fold's training runs are used; encoder v3 was trained on the same runs, so its predictions there are in-sample. No
  checkpoint selection.
- Scoring: greedy, on the learners' own score bundles, with the teacher on the same bundles. The teacher's summary must
  equal its saved Stage 2 job.

**Development iteration (0.1 → 0.2, one cell: MF1 seed 10).**
- In 0.1 the honeypot had to find its own zone block among the four.
  - Agreement with the teacher on select bundles was 0.981 per honeypot-tick and 0.932 per joint tick, against 0.995
    on fresh training bundles.
  - The errors sat at decision boundaries: the median score gap was 0.07 at an error and 0.39 where the actor agreed.
- 0.2 puts the own block in a fixed place: agreement 0.992 and 0.974.
- 0.2 also gives the local scope its own decoy log and its own slot order (before, the shared ones).

**First cells (0.2, MF1 seed 10 only, development data; not the gate).**

| Arm | E1 BC / teacher | P1 BC / teacher | depth BC / teacher | cost per engaged BC / teacher | Agreement |
|---|---|---|---|---|---|
| `bc_team_joint` | 10.025 / 10.036 | 0.315 / 0.315 | 8.140 / 8.088 | 0.609 / 0.611 | 0.992 |
| `bc_local_joint` | 8.988 / 10.036 | 0.246 / 0.315 | 7.664 / 8.088 | 0.629 / 0.611 | 0.940 |
| `bc_local_independent` | 9.210 / 9.210 | 0.267 / 0.267 | 7.789 / 7.789 | 0.606 / 0.606 | 1.000 |

Reading of that cell: the team actor reproduced the joint rule within 0.7% on every endpoint; the local actor fell below
the independent rule; the control was exact. The full run below did not confirm the first point.

**Full run of 0.2 (PC 1, 2026-12-27, 60 cells, 12.3 min; archived in `results/stage3_iterations/v0.2/`): gate FAIL.**

| Arm | E1 BC − teacher | P1 BC − teacher | depth | cost per engaged | Agreement (honeypot-ticks) |
|---|---|---|---|---|---|
| `bc_team_joint` | −0.148 (−1.39%) | −0.009 (**−3.67%**) | −1.07% | −0.22% | 0.990 |
| `bc_local_joint` | −0.967 (−9.07%) | −0.038 (−14.7%) | −6.37% | −0.78% | 0.941 |
| `bc_local_independent` | +0.077 (+0.79%) | +0.008 (+4.03%) | −0.19% | −0.59% | 0.997 |

- The P1 loss of `bc_team_joint` is almost all MF4: there P1 is −0.0175 (−7.5% of 0.234), against −0.0014 on MF1, and
  all 10 MF4 seeds lose E1 (−0.18 to −0.37).
- The control is not exact on MF4. Its agreement there is 0.993 on select bundles, against 1.000 on training bundles.
  The independent rule's proposal is a function of four flags of the own block, with no decision boundary. The
  network therefore also used inputs the rule ignores (zone identity, tick, margins, attack scores), and their relation
  to the action differs between MF4's training runs and its select runs.
- BC training is deterministic on one computer but not across computers. MF4 seed 10 run again on the dev PC gives
  other weights than on PC 1 (agreement 0.986 against 0.988). The rule replays, by contrast, are exact on both.

**0.3 (development iteration; same data, same gate).**
- Actor: logits = rule branch (only the 56 inputs the joint rule decides on) + extra branch (every input). The extra
  branch's last layer starts at zero, and behaviour cloning trains the rule branch only, so the BC policy reads nothing
  the rule ignores. Stage 4 trains both branches.
- New decision feature: each zone's place in the teacher's slot order among the zones that want high. It is computed
  exactly from the margins and the rotating priority, so no margin comparison has to be learned.
- Checked: a second hand decoder that reads only the 56 rule inputs gives exactly the teacher's actions (6
  coordinations). The BC actor's logits do not change when every other input changes. 10 checks pass.

First cells of 0.3 (dev PC; the seeds where 0.2 lost most; development data; not the gate):

| Cell | 0.2 agreement (PC 1) | 0.3 agreement | 0.3 E1 BC / teacher | 0.3 P1 BC / teacher |
|---|---|---|---|---|
| `bc_team_joint` MF4 s10 | 0.988 | 0.9996 | 11.467 / 11.467 | 0.243 / 0.243 |
| `bc_team_joint` MF4 s19 | 0.983 | 0.9994 | 11.935 / 11.939 | 0.233 / 0.235 |
| `bc_team_joint` MF1 s15 | 0.993 | 0.9992 | 9.378 / 9.378 | 0.251 / 0.251 |
| `bc_local_independent` MF4 s10 | 0.991 | 1.0000 | 10.071 / 10.071 | 0.172 / 0.172 |

**Full run of 0.3 (PC 1, 2026-12-27, 60 cells, 12.9 min; `results/stage3/STAGE3.md`; 10 checks pass): gate PASS.**

| Arm | E1 BC / teacher | P1 BC / teacher | depth BC / teacher | cost per engaged BC / teacher | Agreement (honeypot-ticks / joint ticks) |
|---|---|---|---|---|---|
| `bc_team_joint` | 10.665 / 10.666 (−0.01%) | 0.257 / 0.257 (−0.14%) | 8.202 / 8.205 (−0.03%) | 0.636 / 0.636 | 0.9994 / 0.9978 |
| `bc_local_joint` | 9.763 / 10.666 (−8.5%) | 0.209 / 0.257 (−18.8%) | 7.690 / 8.205 (−6.3%) | 0.631 / 0.636 | 0.957 / 0.830 |
| `bc_local_independent` | 9.763 / 9.763 | 0.209 / 0.209 | 7.690 / 7.690 | 0.631 / 0.631 | 1.000 / 1.000 |

Mean of fold means over seeds 10–19 of MF1 and MF4. The teacher's summary equals its Stage 2 job in every cell.

Reading (development data):
1. **The v3 actor reproduces the joint rule.**
   - Every endpoint is within 0.14% of the teacher, on both folds; the worst seed loses 0.0028 P1.
   - The cause of the 0.2 failure is confirmed: once the network can read only the rule's inputs, the control is exact
     on every MF4 seed.
   - Stage 4 can start from this policy, which is the joint rule.
2. **With local information, imitating the joint rule gives exactly the independent rule.**
   - In all 20 cells, `bc_local_joint` has the same outcomes as the independent rule (E1, P1, depth, cost, exposure,
     lures, dead ends).
   - So the whole joint gain at this information level (+0.90 E1, +0.048 P1; section 5.3, Table 1) needs information
     from other zones: a shared console or messages. A local actor cannot learn it from its own observations.
   - For Stage 4 this decides the comparison. IPPO and MAPPO with local inputs can reach at most the independent rule
     by imitation, and any coordination must come from messages (announce-then-act). With team inputs, coordination
     comes from the shared information, and the critic and credit rule are what is left to compare.
3. **Where the start stands against the frozen learners** (reference, not a gate):
   - Against MAPPO_CF_silent the BC start is lower on E1 (10.67 vs 11.05), P1 (0.257 vs 0.376) and depth (8.20 vs
     8.84), and better on cost per engaged command (0.636 vs 0.714).
   - Stage 4 has to add about +0.12 P1 and +0.4 E1 without giving back the cost.
4. **Reproducibility.** BC training is deterministic on one computer, not across computers. The `actor.pt` files of
   this run (PC 1) are the Stage 4 start.

### 5.5 Stage 4 development pilot (CAM-LDS, team inputs)

`v3_stage4.py`, `test_stage4.py` (11 checks pass), `Run-Stage4.ps1`. Development data only. Values fixed before any
Stage 4 result and not tuned.

**Inputs.** Team scope (the study owner's decision, 2026-12-27): every honeypot sees the deception console of Stage 3.
Announce-then-act is not used here; it becomes an ablation.

**Arms.** All arms share the inputs, warm start, reward, cost Lagrangian, budget and values.

| Arm | Critic | Credit | Role |
|---|---|---|---|
| `mappo_cf` | central: simulator global state + own features (training only) | counterfactual for the team terms; own cost as a direct local term | EEMARL v3 |
| `ippo` | local: the honeypot's own actor features | GAE of the team reward | comparator (b), strict IPPO |
| `ippo_cf` | local | as `mappo_cf` | attribution: credit rule without the central critic |

**Training.**
- Reward with a cost Lagrangian on cost ≤ c*·engaged commands, with c* = 0.65 (the BC start: 0.636).
  - λ starts at 0 and moves by the rollout's cost per engaged command minus c*. There is no cost ramp.
  - With λ = 0 the reward is the multifront training reward.
- Counterfactual branch: the same tick replayed with this honeypot answering ordinary.
  - The value part needs the honeypot's features in the branch, so the feature state is forked.
  - An independent replay of both branches checks it.
- Warm start: Stage 3's `bc_team_joint` actor of the same fold and seed.
  - The BC logits are nearly deterministic (MF4 s10: median margin 29), so PPO would never sample another response.
  - The rule branch's last layer is therefore multiplied by a power of two. Greedy actions stay exactly the same.
  - The pilot runs two scales for every arm: 0.25 and 0.125.
- Other settings:
  - a KL anchor to the start, falling from 1 to 0 at half the budget;
  - 10 critic-only updates first;
  - learning rates falling linearly to 0;
  - a constant entropy coefficient of 0.01;
  - the frozen budget (696,320 joint ticks) and v.1's hyperparameters.

**Selection.**
- Candidates: the start and 10 checkpoints, on 120 selection bundles.
- Admissible: P1 ≥ the start's − 0.02, and cost per engaged ≤ max(c*, the start's).
- Chosen: the highest E1, then P1.
- Scoring: on the learners' own score bundles. The start's score must equal its Stage 3 result.

**Size.** 3 arms × 2 scales × MF1, MF4 × seeds 10–14 = 60 cells. A cell takes about 16–20 min on one core, so the run
takes about 1–1.5 h on PC 1.

**Local checks before the run** (dev PC, MF4 s10, a local Stage 3 0.3 actor; development data).
- Scale 0.25, 40 updates with a compressed schedule: 1.4% of rollout decisions differ from the rule.
  - The greedy policy hardly moves: selection E1 goes from 12.475 to 12.500 (`mappo_cf`) and 12.475 (`ippo`).
  - λ stays 0, since the rollout cost per engaged is 0.58–0.61.
- Scale 0.125, 10 updates: 12% of decisions differ from the rule at the start.
  - The policy sharpens again (entropy 0.48 → 0.21), and the greedy policy is nearly unchanged.
  - Most single deviations from the joint rule are worse, so the learner moves back.

**What the pilot answers.**
- Does PPO add anything beyond the joint rule? The "chosen = start" count and each arm − start show this.
- `mappo_cf` − `ippo`, and `mappo_cf` − `ippo_cf` (whether the critic or the credit rule makes a difference).
- `mappo_cf` − comparator (a).

**Comparator (a) under PLAN 8.2's draft rule** (highest E1 among 59 deployable rules; seeds 10–19, same bundles).

| Rule | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| `joint:predicted_burn+low` (comparator (a)) | 11.105 | 0.255 | 8.511 | 0.790 |
| `joint:predicted` (the start) | 10.666 | 0.257 | 8.205 | 0.636 |

- The start loses E1 by 0.44 and depth by 0.31, ties on P1, and is cheaper per engaged command.
- To win E1 against (a) with the 0.5 minimum, PPO must add about +0.95 E1.
- A meaningful way is selective standing decoys: a low response in an idle zone only where an attacker is likely to
  arrive. The features hold P(stay) and the goal hazard. A fixed `+low` rule pays for every idle zone.
- With c* = 0.65 the Lagrangian also limits this, so a win on cost against (b) requires the cost not to rise.

**Run (2026-12-27).**
- PC 1 ran the first 20 cells (`mappo_cf`, both scales) and stopped before the `ippo` arms; it is not available any
  more. These 20 cells stay in `results/stage4/` (23–24 min per cell). They are kept as a second-computer record of
  `mappo_cf`, not mixed into the comparison.
- Git does not keep the Stage 3 `actor.pt` files, so the starts must be retrained on PC 2.
  - Retraining on another computer gives the same scores but not the same weights.
  - Measured on 3 cells (dev PC vs PC 1, Stage 3 0.3): same code, same score bundles, same student summary and
    agreement, different `weights_sha256`.
  - Arms trained from two computers' starts would therefore not share a start. So all 60 cells are rerun on one
    computer.
- `v3_stage4_rebuild.py` / `Run-Stage4-Rebuild.ps1` (PC 2):
  - retrains the `bc_team_joint` starts of seeds 10–14 with the unchanged Stage 3 code into `results/stage3_pc2/`;
  - compares them with the committed Stage 3 cells (`results/stage4_pc2/START_CHECK.json`);
  - runs the 60 cells with the unchanged Stage 4 code into `results/stage4_pc2/`, seed first, so a run that stops
    early leaves every arm with the same seeds;
  - nothing in `results/stage3/` or `results/stage4/` is written.
- Rebuild smoke and the start check pass on the dev PC. On 3 dev-PC Stage 3 cells the check gives same code, bundles,
  student and agreement, with different weights.

**Pilot result (PC 2, 2026-12-27; development data, not an independent evaluation).**
Files: `results/stage4_pc2/STAGE4.md`, `START_CHECK.json` and `EXTRA.md` (`v3_stage4_extra.py`; read from the saved
cells only), from commit 7cde4972f. PC 2 environment: Python 3.13.15, torch 2.6.0+cu124, numpy 2.4.6; CPU, one thread
per worker; 18.6–23.3 min per cell.

- Start check (10 rebuilt starts):
  - all 10 have the same code and score bundles as the committed Stage 3 cells;
  - 8 of 10 have the same student score;
  - the other 2 differ by at most 0.004 E1 and 0.0003 cost per engaged;
  - every rebuilt start is within 0.64% of its teacher on every endpoint (largest: MF4 s12 P1; the gate allows 2%);
  - all arms of a cell start from the same PC 2 start.
- Second computer: `mappo_cf` on PC 2 − PC 1 is E1 −0.047 [−0.178, +0.085] (w0.25) and −0.017 [−0.171, +0.138]
  (w0.125). Every other endpoint's interval includes 0.
- Same computer, repeated (2026-12-27): the 0.1 pilot ran a second time on PC 2 with the same code. This was by
  mistake: it was meant to be 0.2, which had not been pushed yet.
  - The run rebuilt the starts again and ran all 60 cells (`results/stage4_pc2_repeat/`; it was committed as
    `stage4_v02_pc2` in 7099bfbfb and then renamed).
  - The 10 rebuilt starts have identical weights.
  - All 60 cells are bit-identical: final weights, scores, selection curves and diagnostics. Only the timings
    differ.
  - So Stage 3 and Stage 4 are deterministic on one computer, and two computers differ only through floating-point
    differences in training.

Levels (MF1, MF4 × seeds 10–14; 10 cells per row):

| Arm | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| start (Stage 3 BC = `joint:predicted`) | 10.583 | 0.258 | 8.191 | 0.641 |
| `mappo_cf` w0.25 / w0.125 | 10.782 / 10.840 | 0.287 / 0.307 | 8.463 / 8.685 | 0.650 / 0.614 |
| `ippo` w0.25 / w0.125 | 10.590 / 10.604 | 0.258 / 0.264 | 8.198 / 8.250 | 0.644 / 0.640 |
| `ippo_cf` w0.25 / w0.125 | 10.821 / 10.940 | 0.287 / 0.304 | 8.452 / 8.598 | 0.654 / 0.600 |
| comparator (a) on these seeds (`joint:predicted+low`) | 11.069 | 0.260 | 8.512 | 0.841 |

Paired differences at w0.125: mean of fold means [95% interval] (folds > 0); lower cost is better.

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| `ippo_cf` − `ippo` (credit rule) | +0.336 [+0.255, +0.416] (2/2) | +0.040 [+0.032, +0.048] (2/2) | +0.348 [+0.246, +0.449] (2/2) | −0.040 [−0.049, −0.031] (0/2) |
| `mappo_cf` − `ippo_cf` (central critic) | −0.100 [−0.210, +0.010] (0/2) | +0.002 [−0.014, +0.018] (1/2) | +0.087 [−0.093, +0.267] (2/2) | +0.014 [−0.006, +0.033] (2/2) |
| `mappo_cf` − `ippo` | +0.236 [+0.109, +0.363] (2/2) | +0.042 [+0.026, +0.059] (2/2) | +0.435 [+0.302, +0.567] (2/2) | −0.026 [−0.040, −0.013] (0/2) |
| `ippo_cf` − comparator (a) | −0.130 [−0.282, +0.023] (0/2) | +0.045 [+0.038, +0.051] (2/2) | +0.086 [−0.035, +0.208] (2/2) | −0.241 [−0.251, −0.230] (0/2) |
| `mappo_cf` − comparator (a) | −0.229 [−0.401, −0.058] (0/2) | +0.047 [+0.032, +0.062] (2/2) | +0.173 [+0.051, +0.296] (2/2) | −0.227 [−0.242, −0.212] (0/2) |

What the pilot answers (development data):
- PPO improves the joint rule only with the counterfactual credit.
  - Strict IPPO does not move from the start: E1 +0.007 / +0.021, and the chosen checkpoint is the start in 1 and 2
    cells.
  - At w0.125 its selection E1 even falls below the start's after update 102.
- The central critic adds nothing on top of the credit rule.
  - `mappo_cf` − `ippo` is positive on all four endpoints, but that gain is the credit rule, not MAPPO over IPPO.
  - This is the same finding as the tuning study.
- Comparator (a): P1 and cost are better, and depth is equal or better. E1 is still lower in both folds.
  - The best arm (`ippo_cf` w0.125) is −0.13 E1.
- The cost Lagrangian hardly binds: the largest λ is 1.3 in the credit arms, and cost per engaged stays ≤ 0.654.
  - The cost advantage over (a) comes from the start, which is a cheaper rule.
- Scale 0.125 is better than 0.25 for both credit arms.
- Learning happens only after the KL anchor reaches 0 (update 86 of 170).
  - `ippo_cf` w0.125 is still rising at the last two evaluations (+0.37 selection E1).
  - So half of the frozen budget is spent close to the start.
- Reference: the frozen MAPPO_CF_silent C10 has a higher P1 (0.381) than every Stage 4 arm (≤ 0.307). It uses other
  inputs and spends its budget differently.
- Next step: the study owner chose 0.2 on 2026-12-27, an earlier release of the KL anchor (section 5.6).

### 5.6 Stage 4 0.2 pilot: earlier release of the KL anchor (CAM-LDS, team inputs)

`v3_stage4.py` 0.2, `test_stage4.py` (12 checks pass), `v3_stage4_rebuild.py` 0.2, `Run-Stage4-Rebuild.ps1`.
Development data only. The study owner chose this step on 2026-12-27, after the 0.1 result.

**Why.**
- In 0.1 the policy moved only after the KL anchor reached 0 (update 86 of 170), so half of the budget was spent
  close to the start.
- The best arm (`ippo_cf` w0.125) was still rising at the last two evaluations.
- 0.2 asks whether more learning time at the same budget closes the E1 gap to comparator (a) (−0.13 for the best arm).

**One change from 0.1.**
- The KL anchor coefficient falls from 1 to 0 at a quarter of the budget instead of half (`KL_DECAY` 0.5 → 0.25).
  It is 0 from update 44.
- Only the warm-start scale 0.125 runs, because it was better than 0.25 for both credit arms in 0.1. This is a reduction
  of the design, not a new value.
- Everything else is 0.1's: inputs, arms, reward, cost Lagrangian, budget (696,320 joint ticks), learning rates,
  entropy, critic warm-up, selection rule and score bundles.

**Size and run.**
- 3 arms (`mappo_cf`, `ippo`, `ippo_cf`) × scale 0.125 × MF1, MF4 × seeds 10–14 = 30 cells.
- PC 2: `.\Run-Stage4-Rebuild.ps1 -Tag pc2_v02 -StartTag pc2`.
  - Unknown parameters now stop the script. With `-StartTag`, missing starts stop it too, instead of being
    retrained.
  - It uses 0.1's PC 2 starts (`results/stage3_pc2`, kept, not retrained), so each 0.2 cell has the same start as its
    0.1 cell.
  - Cells and report go to `results/stage4_pc2_v02/`.
  - `v3_stage4.py` itself now writes to `results/stage4_v02/`, so 0.1's folders are not written.
- About 20–25 min per cell, so roughly 1 h with 20 workers.

**What it answers (development data).**
- For each arm, 0.2 − 0.1: same start, same seeds, same score bundles. `v3_stage4_extra.py --root stage4_pc2_v02
  --previous stage4_pc2` checks this before taking the differences.
- The same contrasts as 0.1 inside 0.2:
  - `ippo_cf` − `ippo` (credit rule);
  - `mappo_cf` − `ippo_cf` (central critic);
  - each arm − comparator (a).
- Whether strict IPPO still does not move.
- Whether the earlier release costs P1 or cost per engaged. The selection guards keep the chosen policy within
  P1 − 0.02 of the start and the cost limit on the selection bundles.

**Local checks** (dev PC):
- `test_stage4.py` passes 12 of 12. The new check covers the KL schedule: 1 → 0 at 0.25 of the budget, 0 from update
  44, and a cell uses exactly this schedule.
- The Stage 4 smoke and the rebuild smoke pass.
- `v3_stage4_extra.py` reproduces 0.1's `EXTRA` numbers exactly. On a copy of the 0.1 cells, its previous-version
  comparison gives 0 differences and 10 of 10 matching starts and bundles.

**Result (PC 2, 2026-12-28; development data).** Files: `results/stage4_pc2_v02/STAGE4.md`, `START_CHECK.json` and
`EXTRA.md` (`v3_stage4_extra.py --root stage4_pc2_v02 --previous stage4_pc2`). All 30 cells use the same start, score
bundles and seeds as their 0.1 cells (10 of 10 per arm). The only value that changed is `kl_decay` (0.5 → 0.25).

| Arm (w0.125) | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| start | 10.583 | 0.258 | 8.191 | 0.641 |
| `mappo_cf` 0.2 (0.1) | 10.914 (10.840) | 0.308 (0.307) | 8.703 (8.685) | 0.614 (0.614) |
| `ippo` 0.2 (0.1) | 10.590 (10.604) | 0.262 (0.264) | 8.249 (8.250) | 0.644 (0.640) |
| `ippo_cf` 0.2 (0.1) | 11.025 (10.940) | 0.306 (0.304) | 8.670 (8.598) | 0.606 (0.600) |
| comparator (a) | 11.069 | 0.260 | 8.512 | 0.841 |

Paired differences: mean of fold means [95% interval] (folds > 0); lower cost is better.

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| `ippo_cf` 0.2 − 0.1 | +0.086 [−0.031, +0.203] (2/2) | +0.001 [−0.008, +0.010] (1/2) | +0.072 [−0.054, +0.198] (2/2) | +0.006 [−0.009, +0.021] (1/2) |
| `mappo_cf` 0.2 − 0.1 | +0.075 [−0.133, +0.282] (2/2) | +0.001 [−0.029, +0.032] (1/2) | +0.018 [−0.261, +0.296] (1/2) | +0.001 [−0.019, +0.020] (1/2) |
| `ippo` 0.2 − 0.1 | −0.014 [−0.062, +0.034] (1/2) | −0.002 [−0.017, +0.012] (0/2) | −0.002 [−0.109, +0.105] (1/2) | +0.005 [+0.000, +0.009] (2/2) |
| `ippo_cf` − `ippo` (0.2) | +0.436 [+0.313, +0.558] (2/2) | +0.044 [+0.032, +0.055] (2/2) | +0.422 [+0.251, +0.592] (2/2) | −0.038 [−0.047, −0.030] (0/2) |
| `mappo_cf` − `ippo_cf` (0.2) | −0.111 [−0.303, +0.081] (0/2) | +0.002 [−0.026, +0.031] (1/2) | +0.033 [−0.274, +0.340] (1/2) | +0.008 [−0.008, +0.025] (1/2) |
| `ippo_cf` − comparator (a) (0.2) | −0.044 [−0.230, +0.142] (0/2) | +0.046 [+0.038, +0.054] (2/2) | +0.158 [−0.015, +0.332] (2/2) | −0.235 [−0.249, −0.220] (0/2) |
| `mappo_cf` − comparator (a) (0.2) | −0.155 [−0.326, +0.016] (0/2) | +0.048 [+0.025, +0.071] (2/2) | +0.191 [−0.034, +0.417] (2/2) | −0.226 [−0.240, −0.213] (0/2) |

What 0.2 shows (development data):
- Releasing the anchor earlier helps a little at most. Both credit arms gain E1 +0.08 in both folds, but every interval
  includes 0. P1, depth and cost do not change.
- The 0.1 findings hold:
  - the gain is the credit rule's (`ippo_cf` − `ippo` +0.44 E1);
  - the central critic adds nothing (`mappo_cf` − `ippo_cf` −0.11 E1);
  - strict IPPO does not move.
- `ippo_cf` against comparator (a):
  - E1 is now a tie, −0.044 with an interval that includes 0, though both folds are still below.
  - P1 is better (+0.046) and cost is much better (−0.235).
  - Depth is +0.16, with an interval that just includes 0.
- The selection curves of both credit arms are still rising at the last evaluation (`ippo_cf` +0.42).
- These seeds and folds have now been used for two pilot choices. A further choice on them is selection on
  development data and must be labelled as such.

### 5.7 Stage 4 0.3: start from comparator (a), tuned configurations, longer training (CAM-LDS, development data)

**The study owner's decisions (2026-12-28), after the 0.2 pilot.**
1. A pass means PLAN 7 with the provisional minima unchanged (E1 +0.5, depth +0.5, P1 +0.03, cost per engaged −5%;
   the frozen tuning-study minima). They are not lowered after seeing a pilot.
2. Comparator (a) = `joint:predicted_burn+low[DMZ,LAN,User]` (below).
3. Stage 4 0.3 with the four changes below, for every arm.

**Why.** Checks on the 0.2 cells and the rules (development data, seeds 10–14 unless stated):
- Comparator (a)'s E1 advantage over the start is all standing decoys (+0.48 over `joint:predicted`). The learners
  never learn them: the start has none.
- Measured gains of the 0.2 learners over their start: `mappo_cf` E1 +0.33, P1 +0.050, depth +0.51, cost −4.2%;
  `ippo_cf` +0.44, +0.048, +0.48, −5.5%. With the start equal to (a), beating (a) means a gain of at least the
  minimum, so the gap is E1 (+0.17 short for `mappo_cf`) and a little cost.
- The selection curves were still rising at the end: per 17 updates over the last evaluations, `mappo_cf` +0.03 and
  `ippo_cf` +0.06 E1. The final update was chosen in 3 and 4 of 10 cells.
- The tuning study's tuned configurations were never used in Stage 4. On the same bundles, the frozen
  MAPPO_CF_silent C10 is above IPPO_CF_strict C10 on all four endpoints (E1 +0.51, P1 +0.052, depth +0.86, cost
  −0.07). On the opened held-out test of the tuning study, E1 and depth were equal and cost was lower.
- The central critic adds little with team inputs: explained variance 0.42 (central) against 0.36 (local) after the
  anchor. The value part of the counterfactual credit (mean |2.78|) is larger than the team part (|1.83|).
- Guards and λ do not bind: 6 and 3 of 100 checkpoints were inadmissible (cost guard only), and the chosen
  checkpoint was the best one in every cell.
- With c* = 0.65, a start with standing decoys (cost about 0.70) would at once raise λ and remove them.

**Stage 1 addendum: standing decoys by zone** (`v3_stage3b.py --addendum`, `results/standing_zones/`; seeds 10–19,
MF1 and MF4). Every subset of zones over `joint:predicted` and `joint:predicted_burn`. Both regression checks pass
in all 20 jobs: the empty subset equals the base rule and all four zones equal '+low', exactly as in Stage 2.

| Rule (seeds 10–19) | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| `joint:predicted` (Stage 3's start) | 10.666 | 0.257 | 8.205 | 0.636 |
| `joint:predicted_burn+low` (standing in all four zones; (a) under the 8.2 draft rule) | 11.105 | 0.255 | 8.511 | 0.790 |
| `joint:predicted_burn+low[DMZ,LAN,User]` (comparator (a)) | 11.105 | 0.255 | 8.511 | 0.699 |

- A standing decoy in Admin never adds E1, P1 or depth (all equal to three decimals on both seed halves) and costs
  about +0.09 per engaged command. The rule without it is therefore the stronger comparator: the same E1, P1 and
  depth, and the lowest cost among the tied rules.
- The subsets were searched on development data (16 per base rule). This makes comparator (a) stronger, not weaker.

**The four changes (0.3, every arm the same).**

| # | Change | Reason | Source |
|---|---|---|---|
| 1 | Warm start = Stage 3b's BC clone of comparator (a) (`v3_stage3b.py`; Stage 3's gate, within 2%) | the standing decoys are in the start | PLAN 6.7 |
| 2 | Each arm's tuned configuration: C10 for `mappo_cf` and `ippo_cf`, C00 for strict IPPO | larger learning gain | the frozen tuning study, PLAN 6.8 |
| 3 | c* = the start's cost per engaged on the cell's selection bundles; the same value caps selection | the decoys are not removed | PLAN 6.6 |
| 4 | Budget x2 (340 updates); the KL anchor is released after the same 174,080 ticks as in 0.2 (update 44) | the curves were still rising | PLAN 6.8 |

- Stage 3b: v3_stage3.py is unchanged. The features are Stage 3's on the base rule's wants (here with the burn
  level). The rule branch also reads the own zone (60 inputs instead of 56), because standing decoys in some zones
  only depend on it. A hand decoder that reads only these 60 inputs gives exactly the teacher's action (tested).
- Stage 3b gate checked on the dev PC (`results/stage3b_devpc/`, 10 cells, development data): **PASS**, E1 11.066 against
  the teacher's 11.067 (−0.01%), P1, depth and cost equal to three decimals, agreement 0.9995. PC 2 trains its own
  starts (weights differ between computers), and its run checks the gate again.
- Comparator (b) is strict IPPO from the same start, so beating (a) and beating (b) are close: strict IPPO hardly
  moves from its start.
- The report adds whether each mean difference reaches its provisional minimum against (a) and (b).
- Compute (PC 2, 15 workers): Stage 3b about 5–10 minutes; 30 cells about 3 hours (C10 cells about 85 minutes,
  C00 cells about 55 minutes).
- Risk: no arm has yet gained +0.5 E1 over its start (largest +0.44). If 0.3 does not reach the E1 minimum, the
  remaining lever is a critic with training-only privileged inputs (the next command). Otherwise the result is
  reported as it is. If `mappo_cf` does not beat `ippo_cf`, a pass is about the credit rule (section 7 wording).
- These seeds and folds have now been used for three pilot choices. The decision needs new seeds and the decisive
  folds (MF1, MF3, MF4) after a freeze.

### 5.8 Stage 4 0.3 result, and 0.4: three times the budget (CAM-LDS, development data)

**0.3 result** (PC 2, 2026-12-28; 30 cells from PC 2's Stage 3b starts; `results/stage4_v03_pc2/STAGE4.md` and
`EXTRA.md`). Development data, not an independent evaluation. The Stage 3b gate passed on PC 2 (agreement 0.9995).
Problems: none.

| Arm | E1 | P1 | depth | cost per engaged | chosen = start | chosen = last update |
|---|---|---|---|---|---|---|
| start (Stage 3b clone of (a); the rule itself: 11.067 / 0.258 / 8.504 / 0.701) | 11.066 | 0.258 | 8.504 | 0.701 | – | – |
| `mappo_cf` | 11.319 | 0.326 | 9.049 | 0.586 | 1 | 3 |
| `ippo` (comparator (b)) | 11.006 | 0.257 | 8.512 | 0.675 | 5 | 1 |
| `ippo_cf` | 11.335 | 0.315 | 9.022 | 0.611 | 1 | 0 |

Paired differences: mean of fold means [95% interval] (folds with the difference > 0; for cost, lower is better).
"Minimum" asks whether the mean reaches the provisional minimum with the better sign (development data; the decision
needs Holm, the decisive folds and the confirmation).

| Contrast | E1 | P1 | depth | cost per engaged | Minimum reached |
|---|---|---|---|---|---|
| `mappo_cf` − (a) | +0.253 [+0.143, +0.362] (2/2) | +0.069 [+0.057, +0.081] (2/2) | +0.544 [+0.385, +0.704] (2/2) | −0.115 [−0.155, −0.075] (0/2) | P1, depth, cost; not E1 |
| `mappo_cf` − `ippo` (b) | +0.313 [+0.165, +0.461] (2/2) | +0.069 [+0.058, +0.081] (2/2) | +0.537 [+0.378, +0.696] (2/2) | −0.090 [−0.132, −0.048] (0/2) | P1, depth, cost; not E1 |
| `ippo_cf` − (a) | +0.268 [+0.125, +0.412] (2/2) | +0.057 [+0.035, +0.079] (2/2) | +0.518 [+0.283, +0.752] (2/2) | −0.090 [−0.128, −0.051] (0/2) | P1, depth, cost; not E1 |
| `mappo_cf` − `ippo_cf` | −0.016 [−0.181, +0.150] (1/2) | +0.012 [−0.008, +0.032] (2/2) | +0.027 [−0.106, +0.160] (1/2) | −0.026 [−0.050, −0.001] (0/2) | – |

- For the first time a learner is above comparator (a) on all four endpoints, in both folds. P1, depth and cost
  reach the provisional minimum against (a) and (b); E1 reaches half of it.
- The gain comes from the counterfactual credit rule: `mappo_cf` and `ippo_cf` are equal on E1, P1 and depth (cost
  −0.026). Strict IPPO does not improve its start (E1 −0.060 [−0.128, +0.009]).
- Selection curves (`EXTRA.md`): the mean change of selection E1 from the start is, for `mappo_cf`, +0.15 at update
  102, +0.25 at 170 and +0.35 at 340; for `ippo_cf`, +0.33 at 340. The learning rate falls linearly to 0 (2.9e-6 at
  update 340), so the last updates hardly learn. The last update was chosen in 3 of 10 `mappo_cf` cells.
- Critic explained variance (mean over the last tenth of the updates): central 0.575 (`mappo_cf`), local 0.533
  (`ippo_cf`), 0.351 (`ippo`).
- Correction to the risk paragraph of 5.7. The central critic already sees most of the simulator's state during
  training (`concurrent_training/adapter.py`, `_global`):
  - for every attack, its true zone, the command executed last, the burned flag, the goal progress, the wired zone,
    and whether it is active or done;
  - every honeypot's last executed response, the compromised zones, the load and the time.

  It does not see the command about to execute, or how many commands remain. The command about to execute already
  enters the counterfactual credit's team term exactly, because the same tick is replayed. A critic that also sees
  the remaining commands could still sharpen the credit's value part. This is untested and stays a later ablation. A
  gain from it would have to be separated from centralisation by giving the same input to the local critic.

**The study owner's decision (2026-12-28): 0.4 = 0.3 with the budget x3.** One change, the same for every arm:

| | 0.3 | 0.4 |
|---|---|---|
| Budget | 1,392,640 joint ticks (340 updates) | 4,177,920 (1020 updates) |
| KL anchor | 0 from update 44 (KL_DECAY 0.125) | 0 from update 44 (KL_DECAY 1/24: the same 174,080 ticks and coefficients) |
| Critic warm-up | 10 updates | 10 updates |
| Checkpoints | 10, every 34 updates | 10, every 102 updates |
| Learning rate | linear to 0 over the budget | linear to 0 over the longer budget |

- Everything else is 0.3's:
  - the starts (`results/stage3b_pc2`, reused);
  - the configurations, c* = the start's cost, and the selection rule;
  - the folds, seeds, bundles, comparator (a) and the report.
- `v3_stage4_extra.py` 0.3 adds the critic's explained variance. With `--previous stage4_v03_pc2`, it also gives
  0.4 − 0.3 per arm, after checking that both used the same starts and bundles.
- Why x3 and not x2. A rough extrapolation of the 0.3 selection curve (log and linear fits from update 68, with a
  selection-to-score ratio of 0.70–0.79) gave `mappo_cf` − (a) on E1 of about +0.30 to +0.50 at x2 and +0.35 to
  +0.75 at x3. This is not a prediction of the result; it only decided x3 over x2.
- Checks: `test_stage4.py` passes 13/13, and the Stage 4 smoke passes on the dev PC. The anchor check now also
  covers:
  - the budget;
  - the first 340 coefficients against 0.3's;
  - the critic warm-up and the checkpoint spacing.
- Runner: `Run-Stage4-v04.ps1`. The older runners stop unless `v3_stage4.py` is their own version, because otherwise
  they would retrain their folders with other code.
- Compute (PC 2, 15 workers): C10 cells take about 4 hours and C00 cells about 2.6 hours; the 30 cells take about
  8 hours. Each result file grows to about 1.3 MB, about 40 MB in all.
- Risks:
  1. If E1 stays below +0.5, the result is reported as it is. The minima are not lowered (decision 1 of 5.7).
  2. MF3 is a decisive confirmation fold that development never sees. Its E1 was −0.091 in the tuning confirmation.
  3. If `mappo_cf` = `ippo_cf` again, a pass is about the credit rule, not about MAPPO over IPPO (section 7).
  4. These seeds and folds have now been used for four pilot choices. The decision needs new seeds and the decisive
     folds after a freeze.

### 5.9 Stage 4 0.4 result, the study owner's decisions, and 0.5: a privileged central critic (CAM-LDS, development data)

**0.4 result** (PC 2, 2026-12-29; 30 cells from the same Stage 3b starts as 0.3; `results/stage4_v04_pc2/STAGE4.md`
and `EXTRA.md`). Development data, not an independent evaluation. Problems: none. Same start weights, start scores and
score bundles as 0.3 in 10 of 10 cells per arm.

| Arm | E1 | P1 | depth | cost per engaged | chosen = start | chosen = last update |
|---|---|---|---|---|---|---|
| start (Stage 3b clone of (a)) | 11.066 | 0.258 | 8.504 | 0.701 | – | – |
| `mappo_cf` | 11.396 | 0.336 | 9.133 | 0.581 | 0 | 2 |
| `ippo` (comparator (b)) | 11.030 | 0.272 | 8.655 | 0.643 | 4 | 3 |
| `ippo_cf` | 11.440 | 0.336 | 9.335 | 0.629 | 0 | 1 |

| Contrast | E1 | P1 | depth | cost per engaged | Minimum reached |
|---|---|---|---|---|---|
| `mappo_cf` − (a) | +0.330 [+0.193, +0.466] (2/2) | +0.079 [+0.066, +0.091] (2/2) | +0.628 [+0.529, +0.728] (2/2) | −0.119 [−0.130, −0.109] (0/2) | P1, depth, cost; not E1 |
| `mappo_cf` − `ippo` (b) | +0.366 [+0.201, +0.531] (2/2) | +0.064 [+0.048, +0.080] (2/2) | +0.478 [+0.323, +0.632] (2/2) | −0.062 [−0.104, −0.020] (0/2) | P1, cost; not E1, not depth |
| `mappo_cf` − `ippo_cf` | −0.044 [−0.136, +0.048] (1/2) | +0.000 [−0.018, +0.018] (1/2) | −0.202 [−0.422, +0.017] (0/2) | −0.048 [−0.070, −0.026] (0/2) | – |
| `mappo_cf` 0.4 − 0.3 | +0.077 [−0.070, +0.224] (2/2) | +0.010 [−0.010, +0.029] (2/2) | +0.084 [−0.114, +0.282] (1/2) | −0.004 [−0.050, +0.041] (1/2) | – |

- Three times the budget gave `mappo_cf` +0.08 E1 over 0.3, not significant. The selection curve stops rising
  after about update 200: +0.25 at update 204, between +0.06 and +0.28 up to update 918, +0.36 at 1020. The budget
  lever is used up: E1 against (a) stays at two thirds of the minimum.
- Strict IPPO improved a little (depth +0.14 over 0.3), so `mappo_cf` − (b) on depth fell below the minimum (+0.478).
- The central critic still adds nothing over the credit rule on E1, P1 or depth. It is cheaper (cost −0.048, both
  folds).
- Critic explained variance (last tenth): central 0.607, local with credit 0.582, strict IPPO 0.399.

**The study owner's decisions (2026-12-29).**
1. **(খ): one last lever before the confirmation**, the privileged central critic (0.5 below), with a stop rule.
2. **Option 2: only comparator (a) decides.** Strict IPPO (b) becomes a reported ablation with the same minima and
   wording, not a decisive comparator. The confirmation has 4 tests per dataset, Holm-adjusted (section 7).
3. **The method is called EEMARL v3.** It is described as MAPPO with counterfactual credit, never as plain MAPPO.
4. **`ippo_cf` is not run in the confirmation.** The development attribution stays in the record: multifront held-out
   (`MAPPO_CF` − `IPPO_CF` E1 +0.04) and v3 0.1–0.4 (`mappo_cf` = `ippo_cf` on E1, P1 and depth). How it is reported
   is still open (section 8, decision 7).
5. **CasinoLimit stays in the confirmation.** v3 Stages 3, 3b and 4 have never run on CasinoLimit, and its Stage 2
   gate G1 failed (+0.56 E1 over the lookup). Before the freeze it needs at least its Stage 3b start (BC of its
   comparator (a), fixed low_network) and a smoke-size Stage 4 check there.

**0.5 = one new arm, `mappo_cf_priv`: `mappo_cf` whose central critic also reads a privileged block.** For each of the
three attack slots (the global state's slot order), `v3_stage4.privileged_block` holds 179 values:

| Part | Width | Content |
|---|---|---|
| now, wait | 1 + 1 | the attack executes a command this tick; ticks until its first command / 64 |
| cmd | 81 | techniques of the command about to execute |
| zone | 6 | the zone it executes in (the lure's zone when it follows one, else the recorded zone) |
| target | 6 | the attack's target zone |
| goal | 1 | the command is a goal command |
| left, goals_left | 1 + 1 | commands left and goal commands left / 64 |
| techs_left | 81 | each technique's count in the commands left / 64 |

- The block is 537 wide, so the central critic reads 329 + 537 + 211 = 1077 values (`mappo_cf`: 540). A finished
  attack is all 0.
- The pre-drawn uniforms (engagement, exposure, handoff, dead end) are not shown.
- The critic is used in training only, as every critic. The actor's inputs, the credit rule, the reward and the
  configuration (C10) are `mappo_cf`'s.
- Why this lever. The critic enters the credit through its value part, γ(V(s′) − V(s′_cf)). Today it sees neither
  the command about to execute nor what remains, and those decide how much a kept, unexposed attacker is still worth.
  It is the one untested lever left in 5.8.
- Everything else is 0.3's: budget 1,392,640 ticks (340 updates), KL anchor 0 from update 44, critic warm-up 10, 10
  checkpoints, c* = the start's cost, the selection rule, the starts (`results/stage3b_pc2`), seeds 10–14, folds MF1
  and MF4, bundles. So `mappo_cf_priv` (0.5) − `mappo_cf` (0.3) is paired by cell and changes only the critic's
  inputs.
- **Reproduction check.** Two `mappo_cf` cells (MF1 s10, MF4 s10) run with 0.5's code (`--repro`). They must equal
  0.3's cells exactly (weights, curve, chosen update, score, λ). `v3_stage4_extra.py` 0.4 checks this and reports any
  difference as a problem.
- **Stop rule.** If `mappo_cf_priv` − (a) on E1 stays below +0.5, Stage 4 stops and the confirmation (A) uses 0.3's
  settings with `mappo_cf`. If it reaches +0.5, the privileged critic enters the confirmation design. The minima are
  not lowered. `STAGE4.md` prints this line.
- If it passes, the gain has to be split before any wording about centralisation: the same block given to a local
  critic (`ippo_cf_priv`) would show whether the gain is about the central critic or about the extra inputs. That arm
  is not built.
- Checks:
  - `test_stage4.py` passes 15/15 on the dev PC. New: the block names exactly the command and zone the simulator then
    executes (433 commands, 18 after a lure); an independent recount of the commands left; finished attacks are 0;
    the privileged arm's rollout and team credit are `mappo_cf`'s, and its critic rows are `mappo_cf`'s with the
    block inserted; a local privileged critic is refused.
  - The Stage 4 smoke passes for `mappo_cf` and `mappo_cf_priv`.
  - `v3_stage4_extra.py` was tried on a copy of 0.3's cells: it finds an injected difference.
- Runner: `Run-Stage4-v05.ps1`, which runs 12 cells (10 + 2 reproduction cells). The older runners stop on 0.5's code.
- **PC 1 variant (2026-12-30).** PC 2's starts are not on PC 1 (git keeps no `actor.pt`), and a start retrained on
  another computer has the same score but other weights (5.5). `Run-Stage4-v05.ps1 -Tag pc2` on PC 1 would retrain
  them and overwrite PC 2's start records. `Run-Stage4-v05-PC1.ps1` instead trains PC 1's own starts
  (`results/stage3b_pc1`) and runs `mappo_cf_priv` and `mappo_cf` from them with 0.5's code: 20 cells, all at once on
  20 workers (`results/stage4_v05_pc1`).
  - `mappo_cf_priv` − `mappo_cf` is then paired by cell on one computer and one start, and changes only the critic's
    inputs.
  - The stop rule (`mappo_cf_priv` − (a), E1 +0.5) is unchanged; the rule scores the same on every computer.
  - The exact reproduction of 0.3's cells is not possible across computers. PC 1's `mappo_cf` − PC 2's 0.3
    `mappo_cf` is reported instead, from the saved cells (descriptive, as the 0.1 second-computer check).
- Compute (PC 2, 12 workers): about 1.5–2 hours. 0.3's C10 cells took 65–91 minutes, and the block adds about
  12 µs per call (under a minute per cell).

### 5.10 Why `mappo_cf` = `ippo_cf`: the study owner's decision, the replay check, and Stage 4C (CAM-LDS, development data)

**Question (2026-12-29).** Why does the central critic add nothing over the credit rule, and what would a fully
independent `ippo_cf` look like? Code audit: no bug was found in the counterfactual branch (`mf_adapter.clone_env`,
`shadow_from`, the order of the two steps, the critic's input after the branch). Two facts of the design:

- The credit's team part comes from a replay of the tick in a copy of the simulator (the other honeypots' real
  responses, the hidden state and the draws kept). The replay is centralised information, and `ippo_cf` gets it too. A
  fully independent learner cannot keep it, so a fully independent `ippo_cf` is strict IPPO.
- In Stage 4 every actor and every local critic reads the team console (`SCOPE = "team"`: every zone's want, the
  shared attack log, the shared decoy log). So strict `ippo` is not an isolated learner either.

**The study owner's decision (2026-12-29).**
1. **The wording of option A is used now** (no new run for it):
   - strict `ippo` = "parameter-shared IPPO with team observations and a local critic";
   - `ippo_cf` = "local-critic PPO with simulator-based counterfactual credit";
   - the development result: "On two development folds, with the counterfactual credit both learners reach similar
     engagement and protection; the central critic lowers the cost per engaged command; the E1 gain of EEMARL v3 does
     not reach the pre-set minimum of +0.5."
   - Not written: "the critic has almost no work" (in 0.4 the value part enters 13.0% of `mappo_cf`'s and 14.6% of
     `ippo_cf`'s decisions, and those may be the decisions that matter most), and "the console is the cause" (the
     tuning study and v3 also differ in start, KL anchor, budget and reward details).
2. **Option C is the next experiment: Stage 4C**, below.
3. **Option B is dropped** (an isolated IPPO with its own network, its own view and no replay): it would change the
   actor's information, the network sharing and the start at the same time.
4. **First, a small replay check** of the value part that the code leaves out.

**Replay check (dev PC, development data; a scratch script, not a study file).** The value part γ(V(s′) − V(s′_cf))
is added only where the two branches' attack state differs (`mf_adapter.attack_state`: tick, zone, pending, burned,
progress, done of every attack); it is 0 where the `same_attacks` shortcut applies and where the attack states are
equal. The critic's inputs can still differ there (the honeypot's executed-response memory, the decoy log and the burn
posterior, the global state). The check trains `mappo_cf` and `ippo_cf` exactly as a 0.3 cell (MF1 and MF4, seed 10,
Stage 4's own functions, the cell's 0.3 cost target), and at updates 44, 170 and 340 replays every non-ordinary
decision of 64 bundles × 128 ticks with both branches' critic inputs. On a random sample (about 80 decisions per
category) both branches are also played to the end four times with the same random draws (Monte Carlo), which gives
the true difference that the critic's value part estimates.

**Result** (dev PC, 2026-12-29, `v3_replay_check.py` 0.1 with `--tag devpc --v03-tag pc2`: this PC's Stage 3b starts,
equal in weights to the 0.3 cells' starts; `results/replay_check_devpc/REPLAY_CHECK.md`; selftest passes; problems:
none). Development data (training bundles only). Update 340 (end of training; updates 44 and 170 give the same
picture):

| Job | shortcut / equal / differs (share of all decisions) | Monte Carlo, shortcut: mean abs true diff; MSE critic vs 0 | equal: mean abs true diff; MSE critic vs 0 | differs: corr(critic, true); MSE critic vs 0 |
|---|---|---|---|---|
| `mappo_cf` MF1 | 0.201 / 0.247 / 0.116 | 0.021; 0.045 vs **0.004** | 0.416; 2.03 vs **1.75** | 0.68; **37.6** vs 79.1 |
| `mappo_cf` MF4 | 0.205 / 0.254 / 0.128 | 0.015; 0.032 vs **0.004** | 0.357; 1.11 vs **1.09** | 0.57; **28.6** vs 44.9 |
| `ippo_cf` MF1 | 0.160 / 0.251 / 0.122 | 0.013; 0.035 vs **0.003** | 0.443; 5.56 vs **2.66** | 0.33; **56.8** vs 71.4 |
| `ippo_cf` MF4 | 0.179 / 0.269 / 0.128 | 0.082; 0.44 vs **0.40** | 0.316; 3.89 vs **1.07** | 0.39; **66.5** vs 84.8 |

80 sampled decisions per category and job (differs: 78–80); MC noise (mean standard error) 0.01–0.24 for shortcut
and equal, 0.6–0.9 for differs.

- **Where the code drops the value part (shortcut and equal attack state, about 41–45% of all decisions), the true
  difference is small** (mean absolute 0.01–0.08 and 0.32–0.44, against 4.2–6.0 where the attack states differ),
  **and the critic does not predict it** (correlation −0.19 to +0.11). Dropping it (0) is closer to the truth than
  the critic in all 8 job × category cases (equal for `mappo_cf` MF4 equal-state). The code's rule is a sound
  variance reduction, not a bug. No training change is needed before Stage 4C.
- Where the code uses the value part (attack states differ, 12–13% of decisions), the true difference is large and
  the critic helps in every job. **The central critic predicts it much better than the local one** (correlation
  0.57–0.68 against 0.33–0.39; MSE about half of 0's against about four fifths). So the central critic is better at
  its job, but its job covers only an eighth of the decisions, which fits its small effect on the endpoints (cost).
- The used and the full credit correlate 0.997 (`mappo_cf`) and 0.96 (`ippo_cf`).

**Stage 4C: the central critic with own-zone actors** (`v3_stage4c.py` 0.1, built 2026-12-29; run on the dev PC, result below).

- Every actor sees its own zone only: `v3_stage3.Features(scope="local")`, i.e. the other zones' blocks hold only
  their identity, the attack slots hold only attacks in its own view, the burn posterior reads its own decoy log, the
  memory is its own. The local critic reads the same features. The central critic reads the simulator's global state
  (329) and the same features (211).
- Four arms, the same actor network in each:

  | Arm | Critic | Credit | Configuration |
  |---|---|---|---|
  | `mappo` | central | GAE | C00 |
  | `ippo` | local | GAE | C00 |
  | `mappo_cf` | central | counterfactual | C10 |
  | `ippo_cf` | local | counterfactual | C10 |

- The questions are `mappo` − `ippo` and `mappo_cf` − `ippo_cf`: what the central critic adds when the actors see
  their own zone only. Each pair has identical values. `ippo_cf` − `ippo` and `mappo_cf` − `mappo` (the credit rule)
  are reported too; they also change the configuration (C10 against C00, the frozen tuning study's tuned choices, as
  in Stage 4). Plain `mappo` is new: Stage 4 never ran it.
- **Start:** the same in every arm, the strongest rule an own-zone actor runs exactly. That is Stage 3's control arm
  `bc_local_independent` (teacher `independent:predicted`, local features). On PC 1 (`results/stage3`, seeds 10–14) its
  student equals the rule on every endpoint: E1 9.673, P1 0.212, depth 7.660, cost per engaged 0.637. Comparator (a)
  is a joint rule and cannot be cloned from own-zone features: Stage 3's `bc_local_joint` gives exactly the
  independent rule.
  - The starts are trained again on the run's computer, with Stage 3's own `run_cell`, into
    `results/stage3_local_<tag>/`. `results/stage3/` holds PC 1's tracked cells and is not written.
  - Gate: Stage 3's (within 2% of the rule on every endpoint), and the rule's score must equal PC 1's cell exactly.
    The rule's score was identical across computers before: Stage 3 PC 2 = PC 1 in 10 of 10 cells, Stage 3b PC 2 = dev
    PC in 10 of 10.
- Everything else is Stage 4 0.3's and is v3_stage4's own code: collect with the counterfactual branch, advantages,
  PPO update, warm start ×0.125, KL anchor 0 from update 44, critic warm-up 10, budget 1,392,640 ticks (340 updates),
  10 checkpoints, c* = the start's cost per engaged, the cost Lagrangian, the selection rule, seeds 10–14, folds MF1 and
  MF4, Stage 4's score bundles. `v3_stage4.py`, `v3_stage3.py` and `v3_stage3b.py` are not changed. Their code
  identities are part of 4C's.
- Report (`results/stage4c_<tag>/STAGE4C.md`): levels; the two central-critic contrasts with the provisional minima
  (E1 +0.5, depth +0.5, P1 +0.03, cost −5%) against the local-critic arm; the two credit contrasts; each arm against
  the start; training diagnostics (explained variance, share of decisions where the critic enters the credit, value
  part, λ). References, descriptive only because the starts differ: comparator (a), and own zone − team console
  against 0.3's cells.
- What a result would mean. If the central critic now adds E1 or depth, its effect in Stage 4 was hidden by the team
  console. If not, the central critic's role in this world is cost, with or without the console. Either way it is a
  development result on two folds, not a confirmation.
- Checks: `test_stage4c.py` passes 7/7 on the dev PC. They cover: the own-zone features hide every other zone on
  states where the team console shows them; fork plus shadow step equals the real step with own-zone features; arms,
  configurations and critic widths; the critic does not change the rollout (`mappo` = `ippo` and `mappo_cf` = `ippo_cf`
  in actor inputs, responses, rewards and counterfactual gains); counterfactual credit equals an independent replay;
  the start loader and the gate; a deterministic smoke cell of every arm. The Stage 3 and Stage 4C smokes pass.
- Runner: `Run-Stage4C.ps1` (PC 2, after the 0.5 run has finished): selftests (3, 4, 4C), both smokes, the 10 starts
  (about 5 minutes; stops if their gate fails), the 40 cells, the report.
- Compute (PC 2, 16 workers): about 3–3.5 hours. In 0.3 the C10 cells took about 80 minutes and the C00 cells about
  53 minutes each.

**Stage 4C result** (dev PC, 2026-12-29, `results/stage4c_devpc/STAGE4C.md`, 40 cells + 10 starts; start gate PASS,
the rule's score equal to PC 1's in 10 of 10 cells; problems: none). Development data, two folds.

| Contrast | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| `mappo` − `ippo` | +0.018 [−0.209, +0.246] (1/2) | +0.021 [−0.007, +0.048] (2/2) | +0.037 [−0.116, +0.190] (2/2) | −0.007 [−0.023, +0.008] (1/2) |
| `mappo_cf` − `ippo_cf` | +0.113 [−0.073, +0.299] (1/2) | +0.013 [−0.002, +0.027] (2/2) | +0.149 [+0.007, +0.290] (2/2) | +0.004 [−0.006, +0.014] (1/2) |
| `ippo_cf` − `ippo` | +0.187 [−0.068, +0.443] (1/2) | +0.044 [+0.016, +0.073] (2/2) | +0.169 [+0.010, +0.328] (2/2) | −0.026 [−0.044, −0.008] (0/2) |
| `mappo_cf` − `mappo` | +0.282 [+0.042, +0.523] (2/2) | +0.036 [−0.011, +0.084] (2/2) | +0.281 [+0.115, +0.447] (2/2) | −0.015 [−0.033, +0.003] (0/2) |

- With own-zone actors the central critic reaches none of the provisional minima (E1 +0.5, depth +0.5, P1 +0.03,
  cost −5%) in either pair. Its one interval above 0 (depth +0.149 with counterfactual credit) is far below +0.5. The
  console did not hide a central-critic effect: here the central critic does not even lower the cost.
- The credit contrasts again carry the gain (they also change C00 to C10). Every arm improves on its own-zone start by
  +0.9 to +1.2 E1. Against comparator (a), a joint rule, `mappo_cf` is at E1 −0.169 (descriptive: other start and
  other information).

### 5.11 The confirmation: decisions, CasinoLimit's comparator (a), code and checks (2026-12-30)

**The study owner's decisions (2026-12-30).**
1. Stage 4 0.5 runs first (on PC 1); its stop rule fixes the EEMARL v3 arm (`mappo_cf`, or `mappo_cf_priv`).
2. CasinoLimit's comparator (a): a zone-standing addendum first, then the strongest deployable rule by E1 (ties: P1,
   then cost), as on CAM-LDS.
3. The arms: EEMARL v3, comparator (a), strict IPPO (a reported ablation). No other arm.
4. No third dataset (future work). The confirmation is a re-confirmation on new draws, not an independent test.

**CasinoLimit zone-standing addendum** (`v3_cl_standing.py` 0.1, dev PC; CL1 and CL4, seeds 10–19, the Stage 2
jobs' bundles; 3 bases × 16 zone subsets; the empty and full subsets equal Stage 2 exactly in all 20 jobs; problems:
none; `results/standing_zones_cl/STANDING_ZONES_CL.md`). Development data.

| Rule | E1 | P1 | depth | cost per engaged |
|---|---|---|---|---|
| `joint:predicted_sum+low[start,bastion,meet]` (chosen) | 18.820 | 0.012 | 7.546 | 0.662 |
| `joint:predicted_sum+low` (all four zones; Stage 2's best deployable) | 18.820 | 0.012 | 7.546 | 0.833 |
| fixed low_network | 18.683 | 0.011 | 7.438 | 0.734 |

- A standing decoy in intranet adds E1 +0.00007 (one fold), nothing to P1 or depth, and +0.17 cost per engaged: the
  same pattern as Admin on CAM-LDS. The choice is the same by E1 and by the cost tie-break.
- Chosen − fixed low_network: E1 +0.137 [+0.078, +0.196], depth +0.108, cost −0.072 (both folds).

**Code** (not changed: v3_stage3, v3_stage3b, v3_stage4 and every NUMERICAL file).
- `v3_confirm.py` 0.1 runs the confirmation through Stage 3b's `run_cell` and Stage 4's `train_cell` / `evaluate`.
  For CasinoLimit it sets the Stage 3b / Stage 4 teacher to CasinoLimit's comparator (a) in its own processes (tested
  tick by tick).
- Before the opening, every process refuses evaluation bundles. Training and the opening refuse without frozen
  criteria, and a run must keep the code and criteria its `--starts` recorded (`MANIFEST.json`).
- Encoders of the non-development folds are trained once, without scoring.
- The decision rule is CRITERIA_v3 section 4. `Run-Confirm.ps1` is the training part per dataset; the opening is a
  separate command.

**Deviation (before the freeze).** The first encoder runs used `v3_encoder.run_fold`, which scores each fold's select
runs. These are the evaluation runs of the next fold in the five-fold cycle. So prediction metrics, not endpoints,
were computed on the evaluation runs of MF3, MF4, MF1, CL3 and CL4 (via MF2, MF3, MF5, CL2, CL3). The run was stopped
when this was seen, and CL5 was trained without scoring. Recorded in CRITERIA_v3 section 8.

**Stage 4 0.5 result** (PC 1, 2026-12-30, `results/stage4_v05_pc1`, 20 cells from PC 1's own starts; start gate PASS;
problems: none; development data): `mappo_cf_priv` − (a) E1 +0.228 [+0.084, +0.372], P1 +0.060, depth +0.562, cost
−0.118; `mappo_cf` − (a) E1 +0.255 [+0.185, +0.326], P1 +0.072, depth +0.629, cost −0.122 (PC 2's 0.3: E1 +0.253);
`mappo_cf_priv` − `mappo_cf` E1 −0.027 [−0.142, +0.087], every interval including 0. The stop rule is not reached:
the confirmation runs `mappo_cf` with 0.3's settings.

**The freeze (2026-12-30).** The study owner's answers: freeze now, with the CasinoLimit start check as the first
step of the CasinoLimit run; CasinoLimit's depth minimum +0.45 (half of its headroom), every other minimum unchanged.
`CRITERIA_v3.md` frozen, sha256 1750fc5607e1040524320e4f298fc291526279c838035a0930e29ecb05545874.

**Final review before the freeze: problems found and fixed.**
- `Run-Confirm.ps1` took a broken Python environment (the dev PC's `thesis_env` exists but cannot run); it now tries
  the active environment, `thesis_env`, `.venv` and `python`, and uses the first that imports numpy, scipy and torch.
- Workers: CasinoLimit starts need 3.3 GB each (three out-of-memory stops on the dev PC); a CasinoLimit cell 0.84 GB.
  Workers are now set per phase from the threads (minus 2) and the free memory; the caps of 16 (cells) and 10 (starts)
  are gone.
- The freeze was first checked after the self-tests; `--check` now runs first and stops at once.
- `--cells` ended with exit 0 even when cells had problems; it now exits 4 and the script stops.
- The opening needed a hand-typed command; it is now `-Open` in the same script.
- The encoders are pinned in the code (`ENCODERS_FROZEN`) and in the frozen criteria; the manifest also records the
  computer, so a run cannot continue or be opened on another computer.
- The CasinoLimit development start check is now the first step of the CasinoLimit run.
- Checks after the fixes: `test_confirm.py` 11/11, `test_stage3b.py` 5/5, `test_stage4.py` 15/15, both smokes pass;
  `Run-Confirm.ps1` run end to end on the dev PC up to the first confirmation start (tag `drytest`, then deleted).

**Revision 1 (2026-12-30, before any confirmation training): condition 1 = the probability of improvement.** The
study owner's decision: one rule with a published basis for all four endpoints. Condition 1 no longer asks the mean
difference to reach a minimum. Instead, EEMARL v3 must be better than comparator (a) in at least 75% of the 30 paired
(fold, seed) runs (P(better) ≥ 0.75, ties 1/2): the threshold of Bouthillier et al. (MLSys 2021), used for RL by
Agarwal et al. (NeurIPS 2021). Holm, all decisive folds and the guards are unchanged. The first freeze's minima
(E1 +0.5, P1 +0.03, depth +0.5 / +0.45, cost −5%) are reported next to the decision. Development (`v3_dev_prob_better.py`,
`results/dev_prob_better/`): `mappo_cf` − (a) P(better) 0.90–1.00 on every endpoint in 0.3, 0.4 and 0.5; strict IPPO
0.20–0.85. Reasons, risks and wording: `CRITERIA_v3.md` section 10 and `PAPER_DECISION_RULE.md`. Also fixed: section
4's label of E1 ("per bundle"; E1 is per attack stream). `ippo_cf` is in no table; the credit-rule sentence stays.
`v3_confirm.py` 0.2, `Run-Confirm.ps1` 0.2; nothing in training or selection changes. A draft that only lowered E1's
minimum to +0.2 was replaced before it was committed.

## 6. Components

Each component is judged by five questions: the problem the evidence shows, the mechanism, whether it is a meaningful
cybersecurity scenario, its risks or unintended effects, and how to measure whether it helped.

### 6.1 Burn posterior (Stage 0, done)

- **Problem.** The actors never see exposure. An exposed attack can no longer be engaged, but responses keep being paid
  for it.
- **Mechanism.** For each attack, Bayes' rule on the decoy logs: was it engaged or not, under which executed response,
  and with which techniques. The world model is declared (rho, β, dead-end rule). See `v3_knowledge.py`.
- **Scenario.** Deception consoles log every decoy interaction. An attacker who stops interacting with a strong decoy is
  evidence of detection.
- **Risk.** The model is wrong when K or capacity blocks bind (rare: denial rate about 1%).
- **Measure.** Calibration on development bundles: CAM-LDS Brier 0.049 against 0.153 for the base rate (ECE 0.023);
  CasinoLimit 0.034 against 0.247 (ECE 0.011). Headroom: `allowed_burn − allowed`.

### 6.2 CasinoLimit goal (Stage 0, done; rule to be confirmed)

- **Problem.** P1 does not exist on CasinoLimit.
- **Mechanism.** The target is Tushit Roy's mission rule: the last newly reached machine. The goal commands are, by
  default, the privilege-escalation commands on that machine. `arrival` and `all` are alternatives. See `v3_goal.py`.
- **Scenario.** In the CTF, an attacker escalates to root on the deepest machine it reaches. This is the same structure
  as CAM-LDS, where the goal commands are those of the goal tactic in the target zone.
- **Risk.** It is a synthetic definition. Under `privesc`, only 46 of the 101 usable attackers are eligible.
- **Measure.** Stage 1 runs all three rules. The study owner chooses one before the freeze.

### 6.3 Decision-aware encoder v3 (Stage 2)

- **Problem.** The encoder is trained for F1, and the actor must learn on its own how F1 maps to engagement value.
  On held-out scenarios the encoders' micro-F1 is 0.107–0.116, against 0.393 for repeat_previous (Kuwano protocol 1.3),
  and they are confidently wrong there: predictions with q ≥ 0.9 are right only 25% of the time (ENCODER_EXTRA).
- **Mechanism.**
  - Inputs: techniques, tactics and the zone of each past command.
  - Heads: next techniques, with a copy gate on the last command; next zone; best response (six classes); goal hazard.
  - Training: pretrained on both datasets (union label space), with augmentation and temperature calibration.
  - Selection: by decision value, not F1.
- **Scenario.** These are SIEM-side predictors, past-only.
- **Risk.** Overfitting 34 runs. Mitigations: only each fold's training runs, and a calibration check on its select
  runs.
- **Measure.**
  - Best-response accuracy and zone accuracy against repeat_previous and the count lookup.
  - ECE on positives.
  - Stage 3: the greedy rule on these predictions against the privileged `tech` and `current` rules.

### 6.4 Decision features and deception memory (Stage 3)

- **Problem.** Same as 6.3, and the actor has no memory of its own engagements.
- **Mechanism.** For each attack slot, the actor gets:
  - P(next command in my zone);
  - expected rho of each response, computed exactly under independent technique probabilities;
  - exposure risk of each response;
  - burn posterior;
  - goal hazard;
  - the last k own deployments and their outcomes.
- **Scenario.** The defender owns its decoy catalogue and its logs.
- **Risk.** If the predictions are wrong, the features are wrong too, so calibration is a gate.
- **Measure.** Ablation of each feature group in the development pilot.

### 6.5 Announce-then-act (Stage 4)

- **Problem.** Silent agents over-provide lure partners, which is the cost failure in section 2.
- **Mechanism.** Multifront's speaking order and 3-bit announcement, with the residual head starting at zero.
- **Scenario.** Deception platforms orchestrate their decoys.
- **Risk.** IPPO can also be given messages, so an `IPPO + comm` ablation is run.
- **Measure.** Useful-high share, dead ends, cost per engaged.

### 6.6 Decomposed credit and cost Lagrangian (Stage 4)

- **Problem.** A cost is fully attributable to the honeypot that pays it. Yet the cost ramp starts at 0, and E1-first
  checkpoint selection ignores cost.
- **Mechanism.**
  - Counterfactual credit for the team terms (engagement, depth, chain, exposure, goal loss); each honeypot's own cost
    as a direct local term.
  - A Lagrange multiplier on (cost − c*·engaged), adapted toward a target c* set from development.
  - No cost ramp.
- **Scenario.** A decoy budget per engagement.
- **Risk.** The constraint can cost E1. An E1 guard applies in checkpoint selection. This is a different lever from the
  failed P1 Lagrangian: cost is directly controlled, while P1 is bought only with a lot of E1.
- **Measure.** cost per engaged at equal E1, and the multiplier's path.

### 6.7 Warm start and constraint-aware selection (Stage 3–4)

- **Problem.** PPO does not find the strong rules (partner provision, lure-when-free) and degraded a cloned rule
  (CasinoLimit mission v1.1).
- **Mechanism.**
  - Behaviour cloning from the strongest deployable rule.
  - A KL anchor that decays to 0.
  - The BC checkpoint is a candidate in selection.
  - Selection: highest E1 among checkpoints whose P1 and cost satisfy the guards on the select runs.
- **Risk.** The learner may stay at the rule. Winning then needs coordination or anticipation that the rule lacks;
  Stage 1 measures whether that exists.
- **Measure.** Each endpoint against the BC start.

### 6.8 Budget and tuning (Stage 4)

- **Problem.** v1's hyperparameters were never tuned, and the best checkpoint was the final update in only 45 of 320
  cells.
- **Mechanism.** Longer training, learning-rate annealing, and equal HPO for every learned arm (the tuning study's
  design).
- **Measure.** Learning curves; whether the best update falls at the end.

### 6.9 Evaluation robustness (Stage 5)

- Threshold grid extended to 0.05–0.9 (125–186 of 320 encoder cells chose an edge).
- Labeller noise sensitivity of 0%, 10% and 20%.
- A centralised PPO comparator (one controller for all honeypots).

## 7. Comparators and decision rule (draft; frozen in Stage 5)

**Arms.**
- EEMARL v3 (MAPPO with counterfactual credit: `mappo_cf`, or `mappo_cf_priv` if 0.5 passes its stop rule).
- (a) The strongest deployable rule, chosen on development data. The only decisive comparator (decision of
  2026-12-29).
- (b) strict IPPO with the same inputs, budget, warm start and tuning: a reported ablation, with the same minima.
- (c) Centralised PPO, reported.
- (d) The four adapted papers in the v3 world (own Holm family).
- Ablations: IPPO + comm, no counterfactual credit, no Lagrangian, no BC, NoHistory.
- `ippo_cf` (the credit rule with a local critic) is not run in the confirmation (decision of 2026-12-29).

**Decision.** For each dataset, the four endpoints against (a): 4 tests, Holm-adjusted (before 2026-12-29: against (a)
and (b), 8 tests). An endpoint passes if all of the following hold:
- the mean of the decisive fold means reaches its minimum;
- Holm p < 0.05 with the better sign;
- all three decisive folds have the better sign;
- its guard holds (E1 → P1 loss ≤ 0.02; P1 and cost → E1 loss ≤ 5%).

**Minima.** Set from the Stage 1 headroom and the Stage 5 pilot, so that each is at most half of the measured headroom
and reachable with the planned seeds.

**Not a comparator for cost.** The null policy has cost 0 by construction. The E1 guard excludes it.

**Wording.** The method is "MAPPO with counterfactual credit", never plain MAPPO. A pass that comes only from the credit
rule is reported as a result about the credit rule, not about MAPPO over IPPO. No claim of generalisation to unseen
attack families.

## 8. Decisions for the study owner

1. **CasinoLimit goal rule. Decided 2026-12-26: `privesc`.** It is the same definition as CAM-LDS (commands of the
   goal tactic in the target zone).

   | Rule | Eligible attackers | fixed low_network P1 | Best privileged P1 |
   |---|---|---|---|
   | `privesc` | 46 of 101 | 0.011 | 0.215 |
   | `arrival` (the first command on the target) | 66 | 0.239 | 0.438 |
   | `all` (reference only) | 66 | 0.009 | 0.077 |

   `arrival` has more eligible attackers, but it mostly measures who answers the first command in a new zone.
2. **Comparator (a).** Recommendation: one rule per dataset, chosen on development data by E1 (ties: P1, then cost), as
   best_fixed was chosen.
   - Today that rule is joint:lookup_burn+low on CAM-LDS and fixed low_network on CasinoLimit. Stage 2's `predicted`
     rule joins the candidates.
   - In addition, a Pareto check is reported: no deployable rule may beat EEMARL v3 on cost per engaged at equal or
     better E1. A per-endpoint "strongest rule" would pick a different rule for each endpoint (for cost, present
     low_network), so it is reported, not used to decide.
3. **IPPO + comm.** Recommendation: a reported ablation that decides the wording. If it reaches EEMARL v3, the result
   is about the announcement channel, not the central critic. The alternative is to make it a third decisive
   comparator, which adds four tests per dataset.
4. **Scope of shared logs for the actors.** Option one is that all honeypots share the decoy logs and history (a
   deception console). Option two is own logs only (strict). The same scope applies to every arm, and the other scope is
   run as an ablation.
5. **Third dataset**, before the freeze.
6. **The freeze of CRITERIA_v3 and the opening of the confirmation.**
7. **How the credit-rule attribution is reported (open).** `ippo_cf` is not run in the confirmation (decided
   2026-12-29). The development evidence says the gain over strict IPPO comes from the counterfactual credit rule,
   not from the central critic (5.5–5.9; multifront held-out). The recommendation is one sentence in the
   interpretation plus one appendix table of the existing development numbers. Without it, a result of
   EEMARL v3 over IPPO would read as MAPPO over IPPO, which section 7's wording rule excludes.
8. **Decided 2026-12-29** (section 5.9): (খ) the privileged critic as the last lever, with a stop rule; only
   comparator (a) decides; the method is EEMARL v3; CasinoLimit stays in the confirmation.

## 9. Risks and levers

What each endpoint needs (Stage 1, development data), and the v3 lever for it.

| Endpoint | CAM-LDS: beat strict IPPO (E1 10.54, P1 0.313, depth 6.95, cost 0.713) | CasinoLimit: beat fixed low_network (privesc: E1 18.68, P1 0.011, depth 7.44, cost 0.734) |
|---|---|---|
| E1 | Next-command prediction better than the count lookup, used with coordination. With perfect techniques, the joint rule is +3.7 above the joint lookup and +2.0 above independent | Prediction plus coordination with lure partners. The joint rule with perfect techniques is +1.3 above fixed low_network, and +3.6 knowing the current zone too. The frozen learners almost never lure (0.001–0.17 lure engagements per bundle). Standing low decoys and the summed two-stream rule are kept available to the actors |
| P1 | Goal-hazard head and partner provision. Coordination adds +0.086 with perfect techniques and +0.138 knowing the current zone too. The world caps P1 at about 0.62 | Keep attackers unexposed until the goal: 46–63% of goal commands meet an exposed attacker. Levers: the burn posterior and exposure-aware responses; under `arrival`, the zone head and standing decoys |
| depth | Follows E1: perfect techniques add +3.6 to +4.5 over the lookup | Coordination with perfect techniques adds +2.0 |
| cost per engaged | Burn posterior (−0.07 to −0.135), local cost and the cost Lagrangian, announce-then-act (multifront: −1.14 per bundle on average, cheaper in 2 of 5 folds) | Burn posterior (−0.19 to −0.48), and answering only where attackers are. Against fixed low_network (0.734) this is easy; IPPO_CF_strict's 0.304 is the hardest reference |

Risks, most serious first:

1. **The encoder may not get close enough to perfect techniques.** On CasinoLimit the best information rule is still
   0.3–0.5 E1 below fixed low_network. With perfect techniques and coordination it is above. So the CasinoLimit E1 and
   depth wins depend on the Stage 2 gate. If `predicted` does not beat fixed low_network on development data, two
   paths remain:
   - a learner that optimises long-run dwell (the rules are myopic), warm-started at fixed low_network and selected
     with the BC checkpoint as a candidate;
   - reporting CasinoLimit E1 and depth as not passed.

   The world is not adjusted.
2. **Coordination needs shared intentions.** The joint rule is a centralised reference. Announce-then-act is the
   deployable way to reach it, and strict IPPO has no channel by design. If IPPO + comm reaches v3's level, the result
   is reported as one about communication, not the central critic.
3. **CAM-LDS P1 against strict IPPO.** The privileged headroom (+0.131) and coordination with perfect techniques
   (+0.086) leave room above the 0.03 minimum. But all three decisive folds must have the right sign, and MF3 was the
   weak fold before (E1 −0.091 in the tuning confirmation).
4. **The privileged references are neither upper bounds nor policies.** They show where value is, not that a learner
   reaches it.
5. **Development data are not new attacks.** Every CAM-LDS and CasinoLimit run was analysed before. Only the third
   dataset is an independent test.

## 10. Compute

- Stage 1: about 15 minutes on any CPU.
- Stages 2–4: about 1–2 days on PC 1.
- Stage 6: about 10–15 hours per dataset with 12 workers (≈ 300 s per cell at the frozen budget; about 3 times that at
  v3's longer budget).
- In total, about 5–7 days of PC 1 time.
- PC 1 holds the only copy of the earlier gitignored artifacts (.pt, .npz, sealed logits): back them up before Stage 2.
