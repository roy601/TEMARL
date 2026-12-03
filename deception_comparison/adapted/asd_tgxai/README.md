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
 ASREF: a swarm of 50 configurations that persists over the episode; per command one PSO move and one
        DE refinement; fitness = Q-value of the configuration - resource cost; deploy the global best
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

- **v1.1 (current, `results_v1.1/`)**, 2026-12-03, after review: (1) the configuration score no longer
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

CPU is faster here than CUDA: the predictor is small and the swarm runs in NumPy. Measured: predictor
about 1.3 min, controller about 0.4 ms per step, so about 12-15 min per cell on one core. Use one worker
per free CPU core (for example 8).

From the repository root, after `git pull --no-rebase --no-edit`:

```powershell
powershell -ExecutionPolicy Bypass -File deception_comparison\adapted\asd_tgxai\Run-All.ps1 -Device cpu -Workers 8
```

or step by step:

```powershell
python -m unittest discover -s deception_comparison\adapted\asd_tgxai\tests
python deception_comparison\adapted\asd_tgxai\run_asd_tgxai.py run --world camlds      --device cpu --workers 8
python deception_comparison\adapted\asd_tgxai\run_asd_tgxai.py run --world casinolimit --device cpu --workers 8
python deception_comparison\adapted\asd_tgxai\run_asd_tgxai.py compare --world camlds
python deception_comparison\adapted\asd_tgxai\run_asd_tgxai.py compare --world casinolimit
```

If Windows reports memory errors, rerun with fewer workers; finished cells are kept. Do not test the timing
with a smaller `--env-steps`: that cell would be saved as finished and later refused by `compare`.

Outputs: `results_v1.1/<world>/cells/<fold>/s<seed>/` (`result.json`, `sealed_test.json`; `model.pt` stays
on the PC) and `results_v1.1/COMPARISON_<world>.{txt,json}`. Push `results_v1.1/` afterwards.

## Honest scope

- This evaluates **ASD-TGXAI adapted to TEMARL's simulation**, not the paper's reported 98% detection.
- The paper's Dionaea traffic features, threat classes, fractional-order honeypot dynamics and deployment
  system are not part of the shared environment.
- ASD-TGXAI is centralized; TEMARL is multi-agent. Both receive the same past evidence and act through the same
  zone/type action interface with capacity K = 2, but their architectures remain different.
- **Disclosure for any write-up:** TEMARL's test results were opened before this baseline was run (CAM-LDS
  2026-11-22, CasinoLimit 2026-12-01), so the comparison is post-hoc external-baseline evidence. ASD-TGXAI's
  settings come from the paper or TEMARL's defaults and are never chosen on test data.
