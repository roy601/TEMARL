# DRD-PPO adapted baseline in TEMARL's environment (CAM-LDS and CasinoLimit)

**Paper:** Changsong Li, Ning Zhao, Hao Wu, *Multiple deception resources deployment strategy based on
reinforcement learning for network threat mitigation*, **Scientific Reports 15 (2025) 16830**, DOI
[`10.1038/s41598-025-00348-0`](https://doi.org/10.1038/s41598-025-00348-0).

This folder implements the paper's decision method, a single centralised PPO agent that chooses the whole
deception deployment, inside TEMARL's frozen environment, on CAM-LDS (D1.0) and CasinoLimit (CL-D1.0). It is
an **adapted baseline, not a reproduction**. Our replication of the paper's own simulation
(`reproductions/li2025_drdppo/`) found it **not reproducible from the published text**. TEMARL is **not
retrained**: its existing main cells (allpos, MAPPO) are the comparator, and NoHistory/MAPPO is shown as a
reference.

**Every paper component, kept / borrowed / changed / not used, is listed in
[ADAPTATION_REGISTER.md](ADAPTATION_REGISTER.md).**

## Why this baseline

DRD-PPO is deep RL with PPO, the same learning family as TEMARL's MAPPO, but with **one central agent and no
history encoder**. Its result therefore tests whether TEMARL's gain comes from its design (four zone agents
plus the past-command embedding h) rather than from using PPO.

## Implemented flow

```text
TEMARL's four local observations, flattened (what the agents see together, without h)
 + counts of high- and low-interaction decoys deployed (paper Eq. 3)
                    |
                    v
 actor: one hidden layer of 32 -> softmax over the 171 legal deployments (at most K = 2 decoys in 4 zones)
                    |
                    v
 unchanged environment; reward per command = +1 if a decoy engaged it, -1 if not, minus deployment cost
 (high interaction 0.5, low interaction 0.1)          -> PPO update every 4,096 steps
```

## Training and evaluation inside each cell

1. Train PPO for TEMARL's budget: 488 updates of 64 episodes x 64 steps = 1,998,848 steps (TEMARL's count).
2. Evaluate the greedy policy on the fold's validation runs at ten evenly spaced updates; keep the best
   (first maximum wins).
3. Run the matching test split once, save it in `sealed_test.json`, and hash it.

Cells: CAM-LDS 32 folds x 10 seeds = 320; CasinoLimit 5 x 10 = 50. Finished cells are skipped, so the run
can be resumed.

## Development note (before any cell was run)

All checks below used **training and validation runs only** (`checks/pilot.py`, fold 0, seed 0, 409,600
steps); no test data were read.

1. The first draft filled the PPO details the paper does not give with our replication's guesses (one update
   after every episode, 4 epochs). On CasinoLimit it collapsed: policy entropy fell from 5.14 to 0.11 within
   77 episodes, and it then deployed one fixed configuration (validation E1 2.66, below a random K = 2
   policy's 5.40). Those guesses were replaced by **TEMARL's own MAPPO settings**, which the adapted-baseline
   rule requires for every unpublished detail (THESIS_DECISIONS.md, 2026-12-03).
2. A second draft also borrowed TEMARL's entropy bonus (0.01). That was wrong: the paper's actor loss (Eq. 17)
   has no entropy term, so the published value is 0. Rule fixed **before** rerunning the pilot: keep 0 unless
   the policy collapses (entropy below 0.1 within the first 10% of training and one configuration deployed);
   the choice never depends on E1. Result: no collapse (entropy 4.69 on CasinoLimit and 4.19 on CAM-LDS
   after 10 updates; several configurations used), so **entropy 0 is used**.

With the final settings the pilot learns: validation E1 11.8 on CasinoLimit (random 5.40) and 11.35 on
CAM-LDS fold 0 (random 1.4) after 409,600 steps. The paper's published values (lr 0.005, gamma 0.9, clip 0.2,
actor 32 units, no entropy term, costs, R1) never changed. No cell had been run, so this version is v1.0.

## Run (on GPU PC 2; CPU only)

The networks are tiny, so the GPU does not help. Measured on the development PC: about 1.5 minutes per
400,000 steps, so a full cell takes about 7 to 10 minutes alone, more when 20 run together. Expect about
**3 to 4 hours** for both worlds with 20 workers on PC 2. Use about (logical processors - 4) workers.

From the repository root, after `git pull --no-rebase --no-edit`:

```powershell
powershell -ExecutionPolicy Bypass -File deception_comparison\adapted\drd_ppo\Run-All.ps1 -Workers 20
```

or step by step:

```powershell
python -m unittest discover -s deception_comparison\adapted\drd_ppo\tests
python deception_comparison\adapted\drd_ppo\run_drdppo.py run --world camlds      --workers 20
python deception_comparison\adapted\drd_ppo\run_drdppo.py run --world casinolimit --workers 20
python deception_comparison\adapted\drd_ppo\run_drdppo.py compare --world camlds
python deception_comparison\adapted\drd_ppo\run_drdppo.py compare --world casinolimit
```

Do not test the timing with a smaller `--env-steps`: that cell would be saved as finished and later refused
by `compare`.

Outputs: `results_v1.0/<world>/cells/<fold>/s<seed>/` (`result.json`, `sealed_test.json`; `model.pt` stays on
the PC) and `results_v1.0/COMPARISON_<world>.{txt,json}`. Push `results_v1.0/` afterwards. Actual run on PC 2
with 20 workers: about 10 minutes per CAM-LDS cell, about 3.5 hours in total.

## Results (v1.0, run on PC 2, 2026-12-04)

All 370 cells finished (CAM-LDS 320, CasinoLimit 50); `compare` checked every cell (full budget, sealed hash)
and that all 31,200 test episodes equal TEMARL's. Means per attack run; paired bootstrap 95% CI; Holm.

| World, folds | TEMARL | NoHistory | DRD-PPO | TEMARL - DRD-PPO |
|---|---|---|---|---|
| CAM-LDS primary (29 runs), E1 | 14.26 | 11.99 | 12.05 | **+2.21 [+1.70, +2.79]**, Holm p = 7.8e-6, 28 of 29 runs TEMARL higher |
| CAM-LDS primary (29 runs), P1 | 0.448 | 0.406 | 0.385 | **+0.063 [+0.025, +0.107]**, Holm p = 8.3e-4, 25 of 29 |
| CAM-LDS unseen scenarios (13 runs), E1, descriptive | 5.94 | 5.72 | 2.17 | +3.76 [+1.56, +6.02] |
| CAM-LDS unseen scenarios (13 runs), P1, descriptive | 0.003 | 0.013 | 0.017 | -0.013 [-0.038, +0.005] |
| CasinoLimit (114 runs), E1 | 18.33 | 18.55 | 14.06 | **+4.26 [+3.35, +5.25]**, Holm p = 1.7e-15, 90 of 114 (8 lower) |

Reading (NoHistory vs DRD-PPO was not a pre-declared test; the points below are descriptive):

- **CAM-LDS:** TEMARL is higher on both outcomes. DRD-PPO (one central agent, no h) lands at the same E1 as
  NoHistory MAPPO (four agents, no h), 12.05 vs 11.99. On CAM-LDS the gap to TEMARL therefore matches the gap
  that h makes, not a difference between centralised PPO and MAPPO.
- **CasinoLimit:** TEMARL is higher by 4.26, but NoHistory MAPPO is about as far above DRD-PPO. Here the gap
  comes from the MAPPO design (zone agents, larger actor), not from h (in CL-D1.0 NoHistory was not below
  TEMARL).
- **Unseen scenarios:** DRD-PPO engages far less (2.17 vs 5.94); P1 is near zero for every method.

Note on the printed disclosure: the COMPARISON files say DRD-PPO's settings come "from the paper, its
figures or our earlier replication's declared choices". More exactly: published values from the paper, R1
and cost timing from the paper's figures as read in our replication, and every unpublished PPO detail from
TEMARL's MAPPO (register). The output files are left as produced.

## Honest scope

- This evaluates **DRD-PPO adapted to TEMARL's simulation**, not the paper's 97.09% defence success
  probability (which our replication could not obtain from the published text).
- The paper's network, CVSS-based attacker and the H-/F-honeypot relations do not exist in the shared
  environment; the two resource classes are mapped onto TEMARL's decoy types by cost (register).
- DRD-PPO is centralised and sees all four zones' observations at once; TEMARL's agents each see only their
  own zone plus h. Both act through the same zone/type action interface with capacity K = 2.
- **Disclosure for any write-up:** TEMARL's test results were opened before this baseline was run (CAM-LDS
  2026-11-22, CasinoLimit 2026-12-01), so the comparison is post-hoc external-baseline evidence. DRD-PPO's
  settings come from the paper, its figures (R1, cost timing) or TEMARL's defaults, and are never chosen on
  test data.
