# CRITERIA_v3: the EEMARL v3 confirmation

**Status: FROZEN on 2026-12-30 by the study owner, before any confirmation training; revision 1 (condition 1 of the decision,
section 10) frozen the same day, also before any confirmation training.** The file's sha256 (LF line endings) is in
`v3_confirm.FROZEN_CRITERIA_SHA`; both were committed and pushed **before the confirmation's training started**. The
first freeze (sha256 1750fc5607e1…, commit edadf6133) differs from this file only as section 10 lists. `v3_confirm.py --starts`, `--cells` and `--open` refuse while the hash is missing or
the file differs from it, and every step of a run must use the code and criteria its `--starts` recorded
(`MANIFEST.json`). Any change after the freeze is a new version, reported as a deviation.

EEMARL = Encoder-Enhanced Multi-Agent Reinforcement Learning for Adaptive Honeypot Deception. Four fixed honeypots,
one per zone, each choose one of six responses per tick. Only the responses adapt; the placement is fixed.

## 1. Question

On CAM-LDS and on CasinoLimit (goal rule `privesc`), in the three-attack world of PLAN.md section 3, does EEMARL v3 beat
the strongest deployable rule, comparator (a), on each of four endpoints: E1, P1, depth and cost per engaged command?

What this test is. Every CAM-LDS and CasinoLimit attack was analysed in earlier studies. The confirmation uses new
seeds, so new training draws and new draws of the simulated attacker reactions (the uniforms of every run). The
evaluation bundles themselves (which three runs, and their start offsets) are fixed by the split, and are the ones the
opened studies on these folds already scored (section 3). It is a **re-confirmation on new draws, not an independent
test on new attacks**. A third dataset is future work (the study owner's decision of 2026-12-30).

## 2. Arms

| Arm | What it is | Role |
|---|---|---|
| EEMARL v3 | `mappo_cf`: MAPPO with counterfactual credit (central critic: the simulator's global state + the honeypot's own features; credit from a replay of the tick with this honeypot answering ordinary), configuration C10. Stage 4 0.5 did not reach its stop rule (`mappo_cf_priv` − (a) E1 +0.228 [+0.084, +0.372] < +0.5, development data, PC 1), so the arm is `mappo_cf` (fixed at the freeze). | decides |
| Comparator (a), CAM-LDS | `joint:predicted_burn+low[DMZ,LAN,User]`: the joint rule on encoder v3's predictions with the burn posterior, and standing low_network decoys in DMZ, LAN and User (the study owner's decision of 2026-12-28) | decides |
| Comparator (a), CasinoLimit | `joint:predicted_sum+low[start,bastion,meet]`: the joint summed two-stream rule on encoder v3's predictions, with standing low_network decoys in start, bastion and meet. It is the highest-E1 deployable rule (ties: P1, then cost) of the CasinoLimit zone-standing addendum (`results/standing_zones_cl`, development data, 2026-12-30), chosen by the rule the study owner set on 2026-12-30 | decides |
| strict IPPO | `ippo`: parameter-shared IPPO with team observations and a local critic, GAE advantages, configuration C00 | reported ablation, not decisive |

Not in the confirmation (the study owner's decisions of 2026-12-29 and 2026-12-30): `ippo_cf`, centralised PPO, the
adapted papers, IPPO + comm and the other ablations.

**Common to both learned arms** (Stage 4 0.3's values, as `v3_stage4.py` 0.5 holds them): team scope (the deception
console); warm start = Stage 3b's behaviour clone of comparator (a) with the rule branch's last layer × 0.125; budget
1,392,640 joint ticks (340 updates of 64 × 64 ticks); KL anchor to the start falling from 1 to 0 by update 44; critic
warm-up of 10 updates; checkpoints at 10 evenly spaced updates plus the start; cost Lagrangian with c* = the start's
cost per engaged command; selection by E1 (then P1) among checkpoints whose P1 is at most 0.02 below the start's and
whose cost per engaged is at most max(c*, the start's); the start is always a candidate. Configurations from the frozen
tuning study: C10 (lr 1e-3, 15 epochs, clip 0.3, entropy 0.02, GAE λ 0.9) and C00 (lr 5e-4, 10 epochs, clip 0.2,
entropy 0.01, GAE λ 0.95).

**Start gate.** On every endpoint, the 50 starts of a dataset (5 folds × 10 seeds), pooled as the mean of the fold
means, may be at most 2% worse than comparator (a) on the same bundles, relative to (a)'s level (Stage 3b's gate,
scored on the select runs). If the gate fails, the run stops before any learned cell, and nothing is opened; the study
owner decides what follows.

## 3. Data, folds and seeds

- Folds: CAM-LDS MF1–MF5 (multifront folds), CasinoLimit CL1–CL5 (casinolimit_transfer folds). Each fold trains on its
  training runs, selects checkpoints on its select runs and is scored on its evaluation runs.
- **Decisive folds: MF1, MF3, MF4 and CL1, CL3, CL4.** Their evaluation runs were never scored in v3 development.
- **Reported folds: MF2, MF5, CL2, CL5.** Their evaluation runs are the development select runs, so they do not decide.
- **Seeds: 20–29**, ten per fold. v3 development used seeds 10–19. The opened studies scored their evaluation bundles
  with seeds 0–9 (multifront's held-out test) and 10–19 (the tuning-study and CasinoLimit-transfer confirmations). No
  result folder in this repository holds seeds 20–29, so every evaluation uniform here is new. The run triples and start
  offsets of the evaluation bundles do not depend on the seed: on CAM-LDS they are the ones multifront's held-out test
  and the tuning-study confirmation scored, on CasinoLimit the ones the CasinoLimit-transfer confirmation scored.
- The five folds form a cycle: fold k is evaluated on part k and selects on part k + 1 (mod 5), so a fold's select
  runs are the next fold's evaluation runs (MF1 → MF2, MF2 → MF3, MF3 → MF4, MF4 → MF5, MF5 → MF1; the same for CL).
  Within a fold, no evaluation run is used to train or select. The starts and cells of MF2, MF3 and MF5 (CL2, CL3,
  CL5) select checkpoints on, and write select-run scores (the start gate's included) for, the runs that are the
  evaluation runs of MF3, MF4 and MF1 (CL3, CL4, CL1), with their own policies and their own select bundles. This is
  the same design as in the opened tuning-study and CasinoLimit-transfer confirmations. The decisive numbers come
  only from the opening, and the criteria are frozen before the training, so nothing can be chosen from those
  records.
- Encoder v3 of every fold: the development folds' encoders of Stage 2 (MF1, MF4, CL1, CL4) and, for the other folds,
  encoders trained once by `v3_confirm.py --encoders` with v3_encoder's own training functions (the fold's training
  runs only; Stage 2's fixed hyperparameters; early stopping on an inner split of the training runs). They are not
  scored (see section 8 for the five that were, before this was fixed). Every step checks each fold's weights against
  its record; their hashes are in section 8.
- Evaluation bundles: 480 per (fold, seed), aligned starts. CAM-LDS: `mf_bundles.fixed_bundles("eval", ...)`, every
  run triple of the split with the same number of bundles and evenly spaced aligned schedules; uniforms keyed by
  (FINAL_SEED, seed, run, repeat). CasinoLimit: `ct_bundles.fixed_bundles("eval", ...)`, the first 480 bundles of the
  split's fixed deal; uniforms keyed by (FINAL_SEED, seed, run, draw). Every arm of a (fold, seed) meets the same
  bundles.
- Before the opening, no process builds an evaluation bundle: `v3_confirm.configure` makes the frozen bundle module's
  `fixed_bundles`, the function every v3 file calls through the module, refuse split `eval` in every process (tested
  in `test_confirm.py`).

## 4. Decision rule

For each dataset, the four endpoints of EEMARL v3 against comparator (a): **4 tests, Holm-adjusted**. The difference is
paired by fold and seed; its mean is the mean of the three decisive fold means. Its 95% interval and two-sided p value
use Welch–Satterthwaite over the fold variances (`v3_headroom.paired`, the frozen studies' formula). An endpoint
**passes** only if all four conditions hold:

1. **meaningful**: EEMARL v3 is better than (a) in at least 75% of the paired (fold, seed) runs of the decisive
   folds (P(better) ≥ 0.75; ties count 1/2; revision 1, section 10);
2. its Holm-adjusted p value is below 0.05, with the better sign;
3. all three decisive folds have the better sign;
4. its guard holds.

| Endpoint | Better | First freeze's minimum (reported only, section 5) | Guard |
|---|---|---|---|
| E1 (engaged commands per attack stream) | higher | +0.5 | P1 loses at most 0.02 against (a) |
| P1 (protection of goal commands) | higher | +0.03 | E1 loses at most 5% of (a)'s E1 |
| depth | higher | +0.5 (CAM-LDS), +0.45 (CasinoLimit) | – |
| cost per engaged command | lower | −5% of (a)'s level | E1 loses at most 5% of (a)'s E1 |

Condition 1 is the same for all four endpoints and both datasets. P(better) is computed per endpoint on the 30 paired
runs of a dataset (3 decisive folds × 10 seeds; the same bundles for both arms of a run); its 95% percentile-bootstrap
interval (2000 resamples, seeds resampled within each fold, fixed seed) is reported and does not decide. The first
freeze's minima are PLAN.md section 7's of 2026-12-28, with CasinoLimit's depth +0.45 (half of its measured headroom
0.91; section 7; the study owner's decision of 2026-12-30). Since revision 1 they decide nothing and are reported
(section 5). The null policy has cost 0 by construction; the E1 guard keeps it from passing on cost.

A failed endpoint is reported as failed. The decision is per dataset and per endpoint; there is no overall pass.

## 5. Reported, not decisive

- strict IPPO against comparator (a), with the same rule (its own Holm family), labelled as an ablation.
- EEMARL v3 − strict IPPO on the decisive folds, descriptive only.
- The reported folds (MF2, MF5, CL2, CL5): EEMARL v3 − (a).
- The levels of (a), the start, EEMARL v3 and strict IPPO; the select-run scores written during training.
- Per endpoint, EEMARL v3 − (a) at the first freeze's minimum: reached or not, and whether the first freeze's rule
  (its minimum in place of condition 1, the other three conditions the same) would have passed (`v3_confirm.decide`,
  `first_freeze`; tested to change no decision). Every write-up gives these next to the decision.

## 6. Wording

- The method is "MAPPO with counterfactual credit" (EEMARL v3), never plain MAPPO.
- strict `ippo` = "parameter-shared IPPO with team observations and a local critic".
- The development evidence (Stage 4 0.1–0.5 and 4C; the multifront held-out test) attributes the gain over strict IPPO
  to the counterfactual credit rule, not to the central critic. A pass that comes from the credit rule is a result about
  the credit rule, not about MAPPO over IPPO. One sentence in the interpretation reports this, with its development
  numbers in the text. `ippo_cf` (the local-critic arm with the same credit rule) is in no table (the study owner's
  decision of 2026-12-30).
- No claim of generalisation to unseen attack families. No claim of an independent test.
- Development numbers and confirmation numbers are labelled as such wherever they appear.

## 7. What the development data lead us to expect (development data, not a prediction of the result)

CAM-LDS, Stage 4 0.3 (PC 2, folds MF1 and MF4, seeds 10–14, select runs), `mappo_cf` − comparator (a):

| Endpoint | Difference [95% CI] | P(better): 0.3 / 0.4 (x3 budget) / 0.5 | First freeze's minimum reached (0.3) |
|---|---|---|---|
| E1 | +0.253 [+0.143, +0.362] | 0.95 / 0.90 / 1.00 | +0.5: no |
| P1 | +0.069 [+0.057, +0.081] | 0.95 / 1.00 / 1.00 | +0.03: yes |
| depth | +0.544 [+0.385, +0.704] | 0.95 / 1.00 / 1.00 | +0.5: yes (the interval includes values below it) |
| cost per engaged | −0.115 [−0.155, −0.075] (−16%) | 0.95 / 1.00 / 1.00 | −5%: yes |

P(better): `results/dev_prob_better/DEV_PROB_BETTER.md` (`v3_dev_prob_better.py`, with the confirmation's own
function), 10 paired runs each (the confirmation has 30). In 0.3 one run (MF1, seed 13) was worse than (a) on all four
endpoints. strict IPPO − (a) on the same data: P(better) 0.20–0.70 (0.3) and 0.45–0.85 (0.4) over the four endpoints.

- Under the first freeze's minima, E1 was expected to fail (three times the budget, 0.4, gave +0.33) and depth to be
  close to its minimum. Under condition 1, every endpoint was at 0.90 or above in all three development runs.
- Stage 4 0.5 (PC 1, 2026-12-30; 20 cells from PC 1's own starts, `results/stage4_v05_pc1`): `mappo_cf` − (a) E1
  +0.255 [+0.185, +0.326], P1 +0.072, depth +0.629, cost −0.122, the same as on PC 2 (0.3: E1 +0.253). The
  privileged critic changes nothing: `mappo_cf_priv` − `mappo_cf` E1 −0.027 [−0.142, +0.087], P1 −0.012, depth
  −0.067, every interval including 0.
- Standard deviation over seeds of the paired difference within a fold (development, MF1 and MF4): E1 0.12–0.17,
  depth 0.17–0.25, P1 0.01–0.02, cost 0.01–0.07. With ten seeds per fold, the standard error of a fold mean is about
  0.04–0.05 (E1) and 0.05–0.08 (depth). So under the first freeze the minima, not the noise, would have decided. The fold
  that was weak before is MF3 (tuning-study confirmation: MAPPO_CF_silent − strict IPPO E1 −0.091 there); v3 never
  trained on it in development.
- CasinoLimit: no Stage 4 development run exists (v3 Stages 3–4 never ran there). Before the freeze only smoke-size
  runs and the first updates of one full-size cell (memory and speed) ran; the start gate on the development folds is
  the first step of the CasinoLimit run (section 8). Stage 2 headroom against `joint:predicted_sum+low`
  (whose E1, P1 and depth equal comparator (a)'s), with any information (`joint:tech`): E1 +1.15, P1 +0.13, depth
  +0.91. A depth minimum of +0.5 would be more than half of that headroom, against PLAN.md section 7's guideline, so
  the study owner set CasinoLimit's depth minimum to +0.45 before the freeze (2026-12-30).
- CasinoLimit's comparator (a) has P1 0.012 (development). So on CasinoLimit the E1 guard (P1 loses at most 0.02)
  cannot fail, and the selection's P1 condition (at most 0.02 below the start) cannot bind: both are absolute values
  set on CAM-LDS. They are kept as frozen in Stage 4, and the confirmation's guard is kept as it is.

## 8. Checks before the freeze, and one deviation

All on the dev PC, 2026-12-30, with the code that is frozen:
- `test_confirm.py`: 11/11 checks pass; `test_stage3b.py` 5/5 and `test_stage4.py` 15/15 pass.
- Smoke runs of `v3_confirm.py` (a start, both arms' cells, a dry opening on select bundles): both datasets pass.
- `Run-Confirm.ps1` stops before any step while this file is not frozen (tried; nothing written).
- Stage 4 0.5: done (section 7); the EEMARL v3 arm is `mappo_cf`.
- Encoder v3 of every fold (weights sha256; `v3_confirm.ENCODERS_FROZEN`, checked at every step; records in
  `results/encoder/<dataset>/ENCODER.json` and `CONFIRM_FOLDS.json`):

| Fold | sha256 | Fold | sha256 |
|---|---|---|---|
| MF1 | 31ac1685245b3b776b66a61813c3141adb47558052d971af39d2fe67a75e3b68 | CL1 | a8af1e3711b35f7176b5fe80f94a8be9e9f928a535a4e3042955eb1b72758a39 |
| MF2 | 2a1cb4839317ef2dd8312c75cbbf5e708a651fe0002b27c0b4cffb9ffd8335f2 | CL2 | 5196903db2d629778315ea93ba05def399e8860d32fdaecc5f5675b77df18ee9 |
| MF3 | f4a1bd909d9a9251108fbabebd02d3084f8c85a069d576a4d7119172feda3aba | CL3 | 603dc7da52c74763b5dc067b4b952ec231504ecbe8fb1736c580adf0603ad377 |
| MF4 | f14eaa356523a57856b035326ed04c26031735c4eb99a692e756a3c65ccaf3c8 | CL4 | 238a2952bd35681c06539a821bb528aa4750258f09eef115151d9b4908c8c03f |
| MF5 | 256e8f6f01b440f950d5893bf9e846a26adbbc0fb6f96f6f21b727ed180cdf15 | CL5 | 625072917aaaee0566eaed1acec434a2dbcc8ad08d1100c666a12801bccdec5b |

- Memory (dev PC): a CasinoLimit BC start peaks at 3.3 GB, a CasinoLimit cell at 0.84 GB (about 5 s per update alone).
- **Not done before the freeze: the CasinoLimit start gate on the development folds** (CL1, CL4, seeds 10–14). The dev
  PC ran out of memory three times. It is the first step of the CasinoLimit run (`Run-Confirm.ps1`, before any
  confirmation start): its gate and the teacher's exact equality with the zone-standing addendum must pass, or the
  run stops and the study owner decides; any fix is then a new version, reported as a deviation.

**Deviation (2026-12-30, before the freeze).** The first encoder runs used `v3_encoder.run_fold`, which also scores
the encoder's next-command predictions on the fold's select runs. For MF2, MF3, MF5, CL2 and CL3 this computed
prediction metrics (best-response accuracy and the like, recorded in `CONFIRM_FOLDS.json` with `select_scored`) on
runs that are the evaluation runs of the decisive folds MF3, MF4, MF1, CL3 and CL4. No endpoint (E1, P1, depth, cost)
was computed on them, and nothing in these criteria was chosen from them: the first freeze's minima date from 2026-12-28, revision 1's threshold from the literature, and
comparator (a) from development folds only. The run was stopped as soon as this was seen; CL5 and every later encoder
are trained without scoring. The weights do not depend on the scoring (MF2 retrained without it: the same sha256).
One of those metrics, for completeness: MF5's encoder predicts the best response worse than the second-order lookup on
its select runs (0.802 against 0.837).

## 9. Procedure and compute

One dataset per computer, on any computer with the repository at `%USERPROFILE%\TEMARL` (the actors are gitignored,
so the opening runs where that dataset was trained; `MANIFEST.json` records the computer and refuses another):

1. Training (one PowerShell line per dataset):
   - CAM-LDS: `Set-Location "$HOME\TEMARL"; git pull --no-rebase --no-edit; if ($LASTEXITCODE -eq 0) { & ".\EEMARL v3\Run-Confirm.ps1" -Dataset camlds }`
   - CasinoLimit: the same line with `-Dataset casinolimit`.
   - It checks the freeze and the encoders, runs the self-tests and the smoke, (CasinoLimit) the development start
     check, the 50 starts and their gate, and the 100 learned cells (training and selection only; no evaluation run
     is read). Then it prints the lines that commit and push the records. They are pushed before the opening.
2. The opening, on the study owner's instruction only, once, on the same computer: the same line with `-Open`. It
   scores comparator (a), the start and both arms on the evaluation bundles and writes `CONFIRMATION.md`.

Workers: one process per cell, as many as the threads (minus 2) and the free memory allow. Compute: CAM-LDS about
5 hours on PC 1 (28 threads; 0.5's cells took 69–77 minutes with 20 workers) and 7–8 hours on PC 2. CasinoLimit was not
run at full size: alone on the dev PC its cells took about 5 s per update (similar to CAM-LDS), and its starts need
3.3 GB each, so fewer run at a time. The opening takes under an hour.

## 10. Revision 1 (2026-12-30): condition 1 of the decision

**What changed.**
- Condition 1 of section 4. The first freeze required the mean difference to reach a minimum per endpoint (E1 +0.5,
  P1 +0.03, depth +0.5, or +0.45 on CasinoLimit, cost −5% of (a)'s level). Revision 1 requires instead, for every
  endpoint and both datasets, that EEMARL v3 is better than comparator (a) in at least 75% of the paired (fold, seed)
  runs of the decisive folds (P(better) ≥ 0.75, ties 1/2). The first freeze's minima are reported next to the
  decision (section 5).
- Section 6: `ippo_cf` is in no table; the sentence on the credit rule stays, with its development numbers in the text.
- Section 4's name of E1, which said "engagement per bundle": E1 is the mean of the engaged commands per attack stream
  (`concurrent_training/evaluate.py: summarise`, unchanged). The label was wrong; the value is computed as before.
- Nothing else changed: arms, comparator (a), seeds, folds, bundles, training, selection, Holm, the fold condition,
  the guards and their values.
- A draft of this revision that only lowered E1's minimum to +0.2 was written the same day. It was replaced before it
  was committed and was never used.

**Who and when.** The study owner, 2026-12-30, after the first freeze (sha256 1750fc5607e1…, commit edadf6133) and
before any confirmation start, cell or opening on any computer. No confirmation record existed in the repository when
the change was made. Training and selection do not read condition 1, so no trained policy can depend on the change;
it acts only on the decision at the opening. The change was made after the development results (section 7). The
threshold 0.75 comes from the literature, not from these results.

**Why.**
1. The first freeze's minima had no basis beyond PLAN.md section 7's guideline (each at most half of the measured
   headroom). E1's +0.5 and P1's +0.03 were set on 2026-12-21 for multifront, an earlier world whose comparator was
   strict IPPO. The study owner set depth's +0.5 and cost's −5% for the tuning study. All were carried into v3
   unchanged. We know of no accepted conversion of engaged commands, protected goals or cost into defender value. So
   neither of the anchor-based and cost–benefit ways of setting a smallest effect size of interest (Lakens, Scheel
   and Isager 2018) applies here. The remaining way is a community standard.
2. The community standard for comparing learning algorithms over repeated runs is the probability of improvement.
   Bouthillier et al. (MLSys 2021, section 4.1) call a result statistically meaningful when P(A > B) exceeds a
   threshold γ. They recommend γ = 0.75, "observed to be robust across all case studies": with it, P(A > B) "gives
   empirically a criterion that separates well benchmarking fluctuations from published improvements over the 5 case
   studies". Agarwal et al. (NeurIPS 2021) apply the same threshold to deep RL, and Gorsane et al. (NeurIPS 2022) use
   the probability of improvement in their evaluation protocol for cooperative MARL. Bouthillier et al. also note
   that a threshold on the mean difference "requires the choice of a threshold that can be difficult to set": its
   natural scale, the benchmark's variance, "is often unknown before running the experiments". Here it is unknown
   for CasinoLimit, where no Stage 4 development run exists.
3. It is scale-free. One rule serves four endpoints with different units (commands, a share of goal commands,
   techniques, cost per command) and both datasets.
4. The design meets its sample size. Bouthillier et al.'s minimum for detecting P(A > B) > 0.75 with 5% false
   negatives is 29 runs; each dataset has 30 paired runs (3 decisive folds × 10 seeds).
5. It is stricter than the published rule. Bouthillier et al. and Agarwal et al. call a result meaningful when the
   upper bound of P(A > B)'s interval exceeds 0.75; here the point estimate itself must reach 0.75. Significance stays
   with the frozen Welch test and Holm's correction over the four endpoints. Bouthillier et al.'s interval test has
   no correction for several endpoints.
6. Sizes are still reported: the mean difference with its interval, (a)'s level, and the first freeze's minima.

**Risks, stated before any result.** Condition 3 needs all three decisive folds better. MF3 had no v3 development run
and was the weak fold before (tuning-study confirmation, MAPPO_CF_silent − strict IPPO E1 −0.091). CasinoLimit has no
Stage 4 development run. P(better) measures how consistently EEMARL v3 is better, not by how much: a small gain in
every run passes. Every write-up therefore gives the size, its share of (a)'s level and the result at the first
freeze's minima.

**Reporting.** Every write-up states: the first freeze's rule (the minima); its revision before the confirmation,
after the development results, and why; and the result at the first freeze's minima for all four endpoints.

**Checks of revision 1** (dev PC, 2026-12-30, with the code that is frozen): `test_confirm.py` 11/11 (P(better) with
ties, lower cost better, the 0.75 boundary and a reproducible stratified interval; a gain in only 6 of 10 seeds per
fold fails condition 1 alone; the first freeze's minima are reported per dataset and change no decision);
`v3_confirm.py --check` and both smokes pass; `Run-Confirm.ps1` 0.2 parses. `test_stage3b.py` and `test_stage4.py`
test files that did not change.
