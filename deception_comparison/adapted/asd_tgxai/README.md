# ASD-TGXAI adapted baseline in TEMARL's environment (CAM-LDS and CasinoLimit)

**Paper:** Mohammed Alshehri, *Dynamic cyber deception using AI-driven adaptive honeypot networks and
context-aware behavioural analysis for proactive threat neutralization*, **Ain Shams Engineering Journal
17 (2026), 104061**, DOI [`10.1016/j.asej.2026.104061`](https://doi.org/10.1016/j.asej.2026.104061).

This folder implements the paper's decision method in TEMARL's frozen environment, on CAM-LDS (D1.0) and
CasinoLimit (CL-D1.0). It is an **adapted baseline, not an exact reproduction** of the paper's Dionaea
experiment. TEMARL is **not retrained**: its existing main cells (allpos, MAPPO) are the comparator, and
NoHistory/MAPPO is shown as a reference.

**Every paper component, kept / borrowed / changed / not used, is listed in
[ADAPTATION_REGISTER.md](ADAPTATION_REGISTER.md).**

## Implemented flow

```text
past commands (window 16) + defended zone of the last command
                    |
                    v
 TGXAI-Net: causal Transformer + two-layer GCN  ->  next-technique probabilities
                    |
                    v
 RL state: predicted phase and risk + zone, load, compromise, time  (only what TEMARL's agents see)
                    |
                    v
 ASREF: a swarm of 50 configurations that persists over the episode (duplicates redrawn each command,
        v1.2); per command one PSO move and one DE refinement; fitness = Q-value of the configuration
        - resource cost; deploy the global best
                    |
                    v
 four-zone TEMARL joint action (0, 1 or 2 decoys)  ->  unchanged environment  ->  E1 and P1
```

## Training stages inside each cell

1. Train TGXAI-Net on the fold's training runs only (windows built exactly as the policy sees them);
   choose its checkpoint by validation BCE.
2. Freeze TGXAI-Net; train Q-learning + ASREF for 2,000,000 environment steps.
3. Choose the Q-table by validation E1 at ten fixed checks.
4. Run the matching test split once, save it in `sealed_test.json`, and hash it.

Cells: CAM-LDS 32 folds x 10 seeds = 320; CasinoLimit 5 x 10 = 50. Finished cells are skipped, so the run can
be resumed.

## Versions

- **v1.2 (current, `results_v1.2/`)**, 2026-12-04. One change: **swarm diversity maintenance.** In v1.1 the
  swarm persisted over the episode with nothing to keep it diverse, so it collapsed to one configuration
  (median 1 distinct personal best of 50 on CasinoLimit). After that PSO and DE cannot move it, and ASREF
  stops following the attacker. v1.2 redraws, at each new interaction, every particle whose personal best
  duplicates another's, uniformly among configurations no particle holds. Everything else (population 50,
  PSO/DE/Q-learning values, one generation per interaction, fitness, predictor, budget) is unchanged.
  Evidence, from training and validation runs only, measuring the optimiser and not E1
  (`checks/SWARM_DIAGNOSTIC_<world>.txt`, reproduced by `checks/swarm_diagnostic.py`): the share of
  decisions where the swarm deploys the best configuration under its own fitness rose from 0.32 to 0.70
  (CAM-LDS) and from 0.25 to 0.77 (CasinoLimit); mean fitness loss fell from 0.91 to 0.23 and from 1.21 to
  0.19; median distinct personal bests rose from 18 and 1 to 32 of 50. Cost: about 12% more time per decision.
  **Disclosure:** v1.1's test results (below) were seen before this change. The change was chosen on the
  optimiser check, not on any test or validation E1, and v1.1's results stay in the repository.
  **v1.2 results (PC 2, 2026-12-04; main ASD-TGXAI comparison):** CAM-LDS primary (29 units) ASD-TGXAI
  E1 7.984, P1 0.239; TEMARL − ASD-TGXAI E1 +6.279 [+5.182, +7.361], Holm p = 7.5e-9; P1 +0.209
  [+0.149, +0.270], Holm p = 1.2e-5. CAM-LDS unseen (13 units, descriptive): ASD-TGXAI E1 0.690, TEMARL −
  ASD-TGXAI +5.246 [+3.546, +7.034]. CasinoLimit (114 units): ASD-TGXAI E1 12.114; TEMARL − ASD-TGXAI
  +6.210 [+5.402, +7.022], Holm p = 1.9e-20. All 22,800 CasinoLimit test episodes checked identical to
  TEMARL's; both frozen protocol checks PASS. The fix moved ASD-TGXAI well above the random K = 2 policy
  on CasinoLimit (12.11 vs 5.40 on validation), so the gap to TEMARL is no longer explained by a broken
  optimiser.
- **v1.1** (`results_v1.1/`, run on PC 2 2026-12-03/04, superseded by v1.2 but kept and reported):
  TEMARL − ASD-TGXAI E1 +8.30 [+7.19, +9.39], P1 +0.257 (CAM-LDS, 29 units); E1 +12.78 [+11.10, +14.45]
  (CasinoLimit, 114 units). Its CasinoLimit E1 (5.55) equals a random K=2 policy on validation (5.40),
  which led to the diagnosis above. Changes in v1.1 over v1.0, after review: (1) the configuration score no longer
  uses the environment's payoff table or an invented +0.10 bonus (information TEMARL must learn); (2) the
  swarm persists over the attacker's interactions, as in Algorithm 1, instead of being redrawn at every
  decision; (3) the predictor's training windows are built exactly as the policy sees them, for both
  worlds; (4) capacity repair drops random extra decoys instead of always the later zones; (5) CasinoLimit
  added; (6) `compare` checks the test episodes are TEMARL's and every cell is a full-budget v1.1 cell;
  (7) results are committed, model weights (`*.pt`) are not; (8) paper parts not used are declared in the
  register (fractional-order control, behavioural analysis module, SHAP, the policy-gradient/Q-learning
  conflict).
- **v1.0** (written 2026-12-03, `results/`, never run): superseded. Do not run or cite.

## Run (on GPU PC 2)

CPU is faster here than CUDA: the predictor is small and the swarm runs in NumPy. Measured on PC 2 (v1.1,
24 logical processors, 31 GB): about 22 min per cell with 8 workers, 7 hours for both worlds with 20
workers. v1.2 adds a little per decision. Use about (logical processors − 4) workers.

From the repository root, after `git pull --no-rebase --no-edit`:

```powershell
powershell -ExecutionPolicy Bypass -File deception_comparison\adapted\asd_tgxai\Run-All.ps1 -Device cpu -Workers 20
```

or step by step:

```powershell
python -m unittest discover -s deception_comparison\adapted\asd_tgxai\tests
python deception_comparison\adapted\asd_tgxai\run_asd_tgxai.py run --world camlds      --device cpu --workers 20
python deception_comparison\adapted\asd_tgxai\run_asd_tgxai.py run --world casinolimit --device cpu --workers 20
python deception_comparison\adapted\asd_tgxai\run_asd_tgxai.py compare --world camlds
python deception_comparison\adapted\asd_tgxai\run_asd_tgxai.py compare --world casinolimit
```

If Windows reports memory errors, rerun with fewer workers; finished cells are kept. Do not test the timing
with a smaller `--env-steps`: that cell would be saved as finished and later refused by `compare`.

Outputs: `results_v1.2/<world>/cells/<fold>/s<seed>/` (`result.json`, `sealed_test.json`; `model.pt` stays
on the PC) and `results_v1.2/COMPARISON_<world>.{txt,json}`. Push `results_v1.2/` afterwards.

## Honest scope

- This evaluates **ASD-TGXAI adapted to TEMARL's simulation**, not the paper's reported 98% detection.
- The paper's Dionaea traffic features, threat classes, fractional-order honeypot dynamics and deployment
  system are not part of the shared environment.
- ASD-TGXAI is centralized; TEMARL is multi-agent. Both receive the same past evidence and act through the same
  zone/type action interface with capacity K = 2, but their architectures remain different.
- **Disclosure for any write-up:** TEMARL's test results were opened before this baseline was run (CAM-LDS
  2026-11-22, CasinoLimit 2026-12-01), so the comparison is post-hoc external-baseline evidence. ASD-TGXAI's
  settings come from the paper or TEMARL's defaults and are never chosen on test data.
