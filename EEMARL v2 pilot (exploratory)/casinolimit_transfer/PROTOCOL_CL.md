# CasinoLimit transfer of the tuning-study design: protocol 0.1 (FROZEN, 2026-12-24)

**Status: FROZEN on 2026-12-24 by the study owner.** `FREEZE.json` pins this file, `CRITERIA_CL.json` and the code.
Encoders, training and the opening refuse to run if any of them differs. Nothing here changes after this.

## 1. Question

The CAM-LDS tuning study (frozen 46ed0611c; confirmation opened 2026-12-23) compared strict IPPO with MAPPO with
counterfactual credit (MAPPO_CF_silent) and with IPPO with counterfactual credit (IPPO_CF_strict). All three used
identical strict local inputs, and the hyperparameters were tuned with equal effort.

This study asks whether that result carries over to a second dataset. On CasinoLimit, using the configurations tuned
on CAM-LDS with no tuning on CasinoLimit:

- Does MAPPO_CF_silent beat strict IPPO on E1, depth or cost per engaged command?
- If it does, which part gives the difference: the central critic or the counterfactual credit?

## 2. Data

CasinoLimit (Kilian et al., RAID 2025; Zenodo 17256954, CC BY 4.0) holds 114 human attackers of one CTF challenge.

- **Commands and techniques.** 8,201 commands mapped to 66 ATT&CK techniques. The processed file is
  `casinolimit_real/out/steps.jsonl` (SHA-256 pinned in `casinolimit_encoder/cl_port.py`).
- **Honeypots.** Each of the four machines (start, bastion, meet, intranet) is one fixed honeypot. These are the
  four defended zones of CL-D1.0 (`casinolimit_d1/cl_world.py`, frozen 2026-11-22).
- **Response classes.** Only the responses of the honeypots adapt, using the same six classes as CAM-LDS.
- **No goal.** CasinoLimit records no attacker goal and no target zone. So no attack is P1-eligible, P1 is not
  defined, and the goal-loss training penalty (which applies only to P1-eligible attacks) never applies.
- **Usable runs.** A run is usable if it has at least 5 commands (multifront's rule): 101 runs are usable. The 13
  unusable runs only add training sequences to every fold's encoder, as S4 and S5 did on CAM-LDS. They are never
  replayed in a bundle.

**Disclosure.** These attackers and folds were analysed before:

- CL 1.0: prediction; test opened 2026-11-13.
- CL-D1.0: single-attack deception; test opened 2026-12-01. Its results were seen, including that NoHistory was
  better on E1.

EEMARL v2 has never been run or tuned on CasinoLimit. Every report of this study must call it
**"a follow-up on previously analysed folds"**.

## 3. Unchanged from the CAM-LDS study

Every frozen module runs from its committed bytes, and `ct_setup.py` checks the wiring at import. The following are
the CAM-LDS study's, unchanged:

- the arms and their code (`ts_train.ARMS`);
- the configurations from `tuning_study/results/tuning/TUNED.json`, checked at every command: strict_IPPO C00,
  MAPPO_CF_silent C10, IPPO_CF_strict C10;
- the hyperparameters (`configs.json`);
- the budget: 696,320 joint ticks per cell;
- the cost ramp and the entropy schedule;
- the actor, the critics and the counterfactual credit;
- the strict input allow-list;
- the checkpoint rule: multifront's rule on 120 select bundles, highest E1 (P1 is undefined), earliest on a tie;
- the score: 240 fresh select bundles;
- the world: three attacks at once, K = 2 (at most two zones run a high response in one tick), dead-end exposure
  0.4;
- the four evaluation settings and their bundle counts: primary 480, one_high_slot 240, no_dead_end_risk 240,
  staggered_starts 240;
- the references and the re-score check (`cf_core.py`);
- the paired analysis and Holm (`multifront/analysis.py`);
- the encoder recipe: v.1 registry, Transformer allpos, protocol 1.2 update cap 9,152, select-run checkpoint.

## 4. New for CasinoLimit

These choices were made before any CasinoLimit run of EEMARL v2. They follow from the data and copy the nearest
existing rule.

| Item | Rule | Why |
|---|---|---|
| Folds CL1–CL5 (`ct_folds.py`) | CL 1.0's split (`cl_split.py`, approved 2026-11-12). CLk evaluates Fk, selects on F(k+1), trains on the other three. Every attacker is evaluated exactly once. | Multifront's roles (eval k, select k + 1, train the rest), on the split that already exists for this dataset |
| Fold sizes (train / select / eval usable runs) | CL1 60/20/21, CL2 61/20/20, CL3 61/20/20, CL4 61/20/20, CL5 60/21/20 | |
| Bundles (`ct_bundles.py`) | Three **distinct** runs per bundle. Fixed bundles are a balanced deal: rounds of a permutation of the split's runs, where bundle p is (π[p], π[p+1], π[p+2]). In a complete round, every run appears in three bundles, once in each slot. The deal is the same for every arm and every cell seed. Start offsets are the frozen aligned schedules (recorded zone visits only). Training draws three distinct training runs uniformly. | Multifront draws one run per target zone (DMZ, LAN, User); CasinoLimit has no target zones |
| Uniforms | Keyed by (purpose, cell seed, run, draw index), as in multifront. The draw index of a run is the number of earlier bundles of the deal that hold it. | Every arm of a (fold, seed) meets identical bundles |
| Tick normaliser (`cells.MAX_STEPS`) | 512 instead of 64 | The v.1 rule is at least the longest run. CasinoLimit's longest run is 482 commands, plus at most 20 offset ticks. CL-D1.0 froze 512. With strict inputs, only the central critic reads step features. |
| Input widths | local 90, local critic 288, central critic 565 (CAM-LDS: 106 / 304 / 633) | The same layout formulas with 66 techniques and 5 positions |
| Width checks in ts_strict.py / ts_rollout.py | Run from the frozen bytes (SHA-256 pinned). The only substitutions are the three width constants in `ct_setup.PORTS`; a test shows that no other line differs. | The frozen files stop on CAM-LDS widths |
| Encoders | 50 encoders (CL1–CL5 × seeds 10–19), trained on the fold's training runs plus the 13 unusable runs, with the checkpoint chosen on the fold's select runs. They are stored in the tuning study's encoder folder under the names CL1–CL5, so the full update cap is enforced. | Multifront's recipe; the tuning cells resolve only that folder |
| Endpoints | E1, depth and cost per engaged command. P1 is dropped, together with the P1 guards of E1 and depth. | P1 needs a recorded goal |
| Decisive folds | All five folds, with at least 4 of 5 fold means having the better sign | No CasinoLimit fold was used to develop EEMARL v2 (CAM-LDS used 3 of 5 because MF2 and MF5 had been read). 4 of 5 is multifront's rule for five folds. |

A CasinoLimit bundle lasts about 175 ticks on average (CAM-LDS: about 29), because the runs are longer (median about
41 commands). The tick budget is the same, so a cell sees fewer bundles but the same number of joint ticks.

## 5. Plan

| Step | Units | Reads |
|---|---|---|
| encoders | 50 (CL1–CL5 × seeds 10–19) | training and select runs (encoder windows), the 13 unusable runs |
| train | 150 cells: 3 arms × 5 folds × 10 seeds (seed-major; the slow counterfactual arms come first in each seed) | training runs (bundles) and select runs (checkpoint, score) |
| open | once, after every cell is complete: 150 evaluations + 50 reference cells | **held-out (eval) runs** |

Each cell is the tuning study's `ts_cell.run_cell` with the design `{tuning production} + {"casinolimit": code
identity}`. A cell produced by other CasinoLimit code is reported as "invalid: another design".

## 6. Decision

The decision is `CRITERIA_CL.json`, applied by `ct_core.decide`. The primary contrast is MAPPO_CF_silent (C10) minus
strict_IPPO (C00) in the primary setting, on folds CL1–CL5, with seeds 10–19 paired by seed.

| Endpoint | Better | Minimum | Guard |
|---|---|---|---|
| E1 | higher | +0.5 (absolute) | none |
| depth | higher | +0.5 (absolute) | none |
| cost per engaged command | lower | 5% of strict IPPO's level | E1 must not lose more than 5% (relative) |

An endpoint passes only if all four conditions hold:

1. The mean difference reaches the minimum in the better direction.
2. The Holm-adjusted two-sided p (over the three endpoints) is below 0.05, with the better sign.
3. At least 4 of the 5 fold means have the better sign.
4. The guard holds.

**Attribution** is computed only for an endpoint that passed. It covers two contrasts, with Holm over the two:

- central critic: MAPPO_CF_silent − IPPO_CF_strict;
- counterfactual credit: IPPO_CF_strict − strict_IPPO.

The conclusions are the fixed sentences in `CRITERIA_CL.json`. A pass that does not need the central critic is
reported as "about the credit rule, not MAPPO over IPPO". The method is always named "MAPPO with counterfactual
credit", never plain MAPPO.

Everything else is descriptive: the other settings, the per-fold tables, the references, and the attribution
contrasts of endpoints that failed.

## 7. Scope (what this cannot show)

- **One network.** New attackers of one CTF challenge on one network, replayed against four fixed honeypots.
- **Simulated outcomes.** Engagement, exposure and costs are simulated with the CAM-LDS values.
- **Synthetic overlap.** The attackers played in separate instances, so the overlap of three attackers is synthetic.
- **No other claims.** Nothing here supports claims about unseen attack types, other networks, live attackers, or
  protection (P1).
- **Training randomness only.** New seeds give new draws, not new attackers. The intervals cover training
  randomness only.

## 8. Order and locks

1. Checks on any computer: `python cltransfer.py selftest`, then `python cltransfer.py smoke`.
2. The study owner freezes: `python cltransfer.py freeze --approved-on YYYY-MM-DD`, then commits and pushes
   `FREEZE.json`.
3. On ONE computer with a CUDA GPU (`results/CL_HOST.json` refuses a second one), run `Run-CL.ps1`. It runs the
   checks, the sandboxed smoke, the encoders, the training and the verify step. No held-out run is read, except by
   the hash-only perturbation check (section 10).
4. Only on the study owner's separate decision: `Run-CL.ps1 -Open` (`--confirm-open OPEN-CASINOLIMIT`). This writes
   `results/HELDOUT_OPENED.json`, evaluates once, then writes `results/CASINOLIMIT.json` and `results/CASINOLIMIT.md`.
5. Stop rule: there is one opening. After it, nothing is re-run with other settings, folds, seeds or configurations.

## 9. Checks (`test_cltransfer.py`, 23 checks)

- **Wiring and widths.** The checks cover the module wiring, the input widths, and the port substitutions (only the
  declared lines differ).
- **Constants.** The runtime constants must equal D1.0's `run_d1.py`, and the code identity must cover every file.
- **Folds.** The folds must equal CL 1.0's split: disjoint, complete, each attacker evaluated once. No encoder sees
  an evaluation run.
- **Deal.** The deal is balanced (once per slot in every complete round), deterministic, prefix-stable (240 ⊂ 480)
  and the same for every cell seed. The uniforms are paired across arms.
- **Training bundles.** Each uses three distinct training runs.
- **Held-out runs.** Training and selection never read a held-out run (guarded run table). Held-out bundles hold
  evaluation runs only (checked on keys; no bundle is played).
- **Cells.** A tiny cell can be interrupted and resumed with the same result. A smoke encoder never counts as
  production. A design change makes a cell invalid.
- **Opening.** Evaluation refuses before the opening. A tiny opening, evaluation and decision run in a temporary
  folder, in the smoke sandbox (below).
- **Worker pool.** `smoke` runs the same tiny cells, evaluations and references again through the worker pool that
  `train` and `open` use. Every actor, score and row must equal the in-process ones. A transient Windows file lock
  (antivirus) while a file is replaced makes the worker run the unit again (up to 4 attempts). Every unit is
  idempotent: a restarted training cell gives the same actor and curve.
- **Decision rule.** The rule is checked on hand-made cells.

## 10. Data leakage: what is checked, and what must be disclosed

**Checked (each is a test in `test_cltransfer.py`):**

| Path | Check |
|---|---|
| Encoder | It is trained on the fold's training runs plus the 13 unusable runs, with the checkpoint chosen on the select runs. No window of an evaluation run is built (`test_runs` is empty, and `_steps` holds training and select runs only). |
| Training and selection | Training bundles, checkpoint bundles, score bundles and the best-fixed reference read training or select runs only. This is checked with a run table that fails on any read of a held-out run. |
| Perturbation (decisive) | Every held-out run of CL1 is changed at the corpus level (each technique moves 17 places, each machine moves to the next). The encoder, two training cells (MAPPO_CF_silent and strict_IPPO) and their curves, selected checkpoints and scores must stay **identical**. Positive control: the held-out evaluation must change. Negative control: changing ONE training run, or ONE select run, must change the encoder and the cells. |
| Inside an episode | When one attacker's commands from position m on are changed or cut off, every actor input before that attacker reaches command m stays identical. Each honeypot's own history is the frozen encoder on exactly the commands it saw. |
| Before the opening | Every held-out evaluation refuses without `results/HELDOUT_OPENED.json`. The smoke's tiny opening and the end-to-end test run in a **sandbox**: their "held-out" bundles are the fold's select bundles, so no held-out run is played before the real opening. Production commands refuse to run in a sandboxed process. The only test that plays held-out runs is the perturbation check. It uses tiny, barely trained actors in a temporary folder and compares hashes only. |

**Disclosed (dataset-wide facts used in the design; not outcomes of held-out runs):**

- **Label set.** The label set is all 66 parent techniques of the corpus (as in CL 1.0). Some techniques occur only
  in a fold's evaluation runs: 1, 3, 2, 7 and 0 techniques for CL1–CL5. The encoder has an output for them, but it
  never sees them as positives in training.
- **Unusable runs.** The 13 unusable runs (fewer than 5 commands) train every fold's encoder. Each fold's own CL 1.0
  test fold holds 2–3 of them (4–9 commands). They are never replayed or evaluated, so they are not held-out
  attackers of this study.
- **Tick normaliser.** MAX_STEPS = 512 covers the longest run of the corpus (482 commands, an evaluation run of CL1).
  The actor never reads the step feature (it is zeroed in the strict inputs). Only the central critic reads it, and
  the critic is used in training only, so the value cannot affect a held-out decision.
- **Earlier openings.** The attackers and folds were analysed before (section 2): CL 1.0 opened 2026-11-13 and
  CL-D1.0 opened 2026-12-01.
- **Smoke runs on 2026-12-24 (development PC).** Three runs on 2026-12-24 came before the sandbox existed: the first
  CPU smoke, one worker-pool check and the first end-to-end test. Their tiny openings played barely trained actors
  (2–3 PPO updates, budget 192 ticks) on held-out bundles of CL1 and CL2, in a temporary folder. These numbers carry
  no information about the trained arms, and no design choice uses them. Every later smoke and test runs in the
  sandbox.
