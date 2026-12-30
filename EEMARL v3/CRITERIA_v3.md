# CRITERIA_v3: the EEMARL v3 confirmation

**Status: FROZEN on 2026-12-30 by the study owner, before any confirmation training.** The file's sha256 (LF line
endings) is in `v3_confirm.FROZEN_CRITERIA_SHA`; both were committed and pushed **before the confirmation's training
started**. `v3_confirm.py --starts`, `--cells` and `--open` refuse while the hash is missing or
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

1. the mean difference reaches its minimum in the better direction;
2. its Holm-adjusted p value is below 0.05, with the better sign;
3. all three decisive folds have the better sign;
4. its guard holds.

| Endpoint | Better | Minimum | Guard |
|---|---|---|---|
| E1 (engagement per bundle) | higher | +0.5 | P1 loses at most 0.02 against (a) |
| P1 (protection of goal commands) | higher | +0.03 | E1 loses at most 5% of (a)'s E1 |
| depth | higher | +0.5 (CAM-LDS), +0.45 (CasinoLimit) | – |
| cost per engaged command | lower | −5% of (a)'s level | E1 loses at most 5% of (a)'s E1 |

The minima are PLAN.md section 7's, unchanged since 2026-12-28, with one exception decided by the study owner on
2026-12-30 before the freeze: CasinoLimit's depth minimum is +0.45, half of its measured headroom (0.91; section 7),
as PLAN.md section 7's guideline asks. The null policy has cost 0 by construction; the E1 guard keeps it from passing
on cost.

A failed endpoint is reported as failed. The decision is per dataset and per endpoint; there is no overall pass.

## 5. Reported, not decisive

- strict IPPO against comparator (a), with the same rule and minima (its own Holm family), labelled as an ablation.
- EEMARL v3 − strict IPPO on the decisive folds, descriptive only.
- The reported folds (MF2, MF5, CL2, CL5): EEMARL v3 − (a).
- The levels of (a), the start, EEMARL v3 and strict IPPO; the select-run scores written during training.

## 6. Wording

- The method is "MAPPO with counterfactual credit" (EEMARL v3), never plain MAPPO.
- strict `ippo` = "parameter-shared IPPO with team observations and a local critic".
- The development evidence (Stage 4 0.1–0.5 and 4C; the multifront held-out test) attributes the gain over strict IPPO
  to the counterfactual credit rule, not to the central critic. A pass that comes from the credit rule is a result about
  the credit rule, not about MAPPO over IPPO. One sentence in the interpretation and one appendix table of the
  existing development numbers report this.
- No claim of generalisation to unseen attack families. No claim of an independent test.
- Development numbers and confirmation numbers are labelled as such wherever they appear.

## 7. What the development data lead us to expect (development data, not a prediction of the result)

CAM-LDS, Stage 4 0.3 (PC 2, folds MF1 and MF4, seeds 10–14, select runs), `mappo_cf` − comparator (a):

| Endpoint | Difference [95% CI] | Minimum | Reached on development data |
|---|---|---|---|
| E1 | +0.253 [+0.143, +0.362] | +0.5 | no |
| P1 | +0.069 [+0.057, +0.081] | +0.03 | yes |
| depth | +0.544 [+0.385, +0.704] | +0.5 | yes (the interval includes values below it) |
| cost per engaged | −0.115 [−0.155, −0.075] (−16%) | −5% | yes |

- E1 is expected to fail; three times the budget (0.4) gave +0.33. Depth is close to its minimum.
- Stage 4 0.5 (PC 1, 2026-12-30; 20 cells from PC 1's own starts, `results/stage4_v05_pc1`): `mappo_cf` − (a) E1
  +0.255 [+0.185, +0.326], P1 +0.072, depth +0.629, cost −0.122, the same as on PC 2 (0.3: E1 +0.253). The
  privileged critic changes nothing: `mappo_cf_priv` − `mappo_cf` E1 −0.027 [−0.142, +0.087], P1 −0.012, depth
  −0.067, every interval including 0.
- Standard deviation over seeds of the paired difference within a fold (development, MF1 and MF4): E1 0.12–0.17,
  depth 0.17–0.25, P1 0.01–0.02, cost 0.01–0.07. With ten seeds per fold, the standard error of a fold mean is about
  0.04–0.05 (E1) and 0.05–0.08 (depth). So the minima, not the noise, decide whether an endpoint passes. The fold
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
was computed on them, and nothing in these criteria was chosen from them: the minima date from 2026-12-28 and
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
