# Hawkeyes (Do Hoang et al., Computer Networks 2026): replication from the paper

**Paper verdict: partially replicated; primary targets not MATCH: T3.HiE, T3.Ran, T3.RanE, T3.RanC, T3.Mix.**

- Targets: 31; MATCH 2, CLOSE 0, NO MATCH 19, NOT ATTEMPTED 10. Primary: the six Table 3 averages (FNR 0.05). Secondary: the numbers printed in the text of Scenarios 1-3. Scenario 4 and the timings are NOT ATTEMPTED (DECISIONS 1).
- No code or data was released. The simulation is rebuilt from the text, Fig. 8 and Tables 1-2 under one primary reading fixed before any run (DECISIONS 3-25); verdicts come from it alone. The five declared alternative readings are reported below as sensitivity, never used to pick a better fit.
- Every number: 10 independent training seeds, each evaluated on 1,000 episodes; mean and 95% CI (t, 9 df) over the 10 seed values. Rules exactly as written in `TARGETS.csv`.

## Every target

| id | table | published | ours: mean [95% CI], 10 seeds | difference (ours - published) | verdict |
|---|---|---|---|---|---|
| T3.HiE | Table 3 | 48.43 | 66.69 [66.01, 67.37] | +18.26 | NO MATCH |
| T3.HiC | Table 3 | 100 | 100.00 [100.00, 100.00] | +0.00 | MATCH |
| T3.Ran | Table 3 | 85.28 | 61.21 [59.27, 63.15] | -24.07 | NO MATCH |
| T3.RanE | Table 3 | 80.18 | 64.40 [63.22, 65.58] | -15.78 | NO MATCH |
| T3.RanC | Table 3 | 85.96 | 63.44 [61.91, 64.97] | -22.52 | NO MATCH |
| T3.Mix | Table 3 | 79.23 | 74.76 [73.18, 76.34] | -4.47 | NO MATCH |
| S1.Ran.fnr010.ours | Sec. 5.5.2 | >85 | 58.77 [57.09, 60.45] | (bound, see rule) | NO MATCH |
| S1.Ran.fnr010.baselines | Sec. 5.5.2 | <75 | Random 55.28 [54.53, 56.03]; Critical 38.63 [37.09, 40.17] | (bound, see rule) | MATCH |
| S1.HiC.critical | Sec. 5.5.2 | ~100 | 66.80 [65.52, 68.08] | (bound, see rule) | NO MATCH |
| S2.MARL.HiE.fnr005 | Sec. 5.5.3 | 30.57 | 66.69 [66.01, 67.37] | +36.12 | NO MATCH |
| S2.HMARL.HiE.fnr020 | Sec. 5.5.3 | 41.12 | 66.69 [66.01, 67.37] | +25.57 | NO MATCH |
| S2.MARL.HiE.fnr020 | Sec. 5.5.3 | 15.51 | 66.69 [66.01, 67.37] | +51.18 | NO MATCH |
| S2.MARL.Ran.fnr005 | Sec. 5.5.3 | 77.76 | 65.75 [64.01, 67.49] | -12.01 | NO MATCH |
| S2.MARL.RanE.fnr005 | Sec. 5.5.3 | 69.48 | 67.25 [66.09, 68.41] | -2.23 | NO MATCH |
| S2.MARL.Mix.fnr005 | Sec. 5.5.3 | 70.04 | 74.18 [73.06, 75.30] | +4.14 | NO MATCH |
| S3.SO.Old.Ran | Sec. 5.5.4 | 83.20 | 66.52 [64.06, 68.98] | -16.68 | NO MATCH |
| S3.SO.New.Ran | Sec. 5.5.4 | 79.29 | 62.71 [58.61, 66.81] | -16.58 | NO MATCH |
| S3.SO.Old.RanE | Sec. 5.5.4 | 76.38 | 66.33 [63.70, 68.96] | -10.05 | NO MATCH |
| S3.SO.New.RanE | Sec. 5.5.4 | 71.88 | 61.00 [56.82, 65.18] | -10.88 | NO MATCH |
| S3.Ours.New.Ran | Sec. 5.5.4 | 83.34 | 56.82 [51.04, 62.60] | -26.52 | NO MATCH |
| S3.Ours.New.Mix | Sec. 5.5.4 | 77.54 | 73.58 [72.71, 74.45] | -3.96 | NO MATCH |
| S4.Ours.Mix.fnr020 | Sec. 5.5.5 | 93.46 | - | the 100-host, 8-subnet network of Scenario 4 is not specified (DECISIONS 1) | NOT ATTEMPTED |
| S4.G16.Mix.fnr020 | Sec. 5.5.5 | 91.88 | - | the 100-host, 8-subnet network of Scenario 4 is not specified (DECISIONS 1) | NOT ATTEMPTED |
| S4.Ours.RanE.fnr010 | Sec. 5.5.5 | 83.28 | - | the 100-host, 8-subnet network of Scenario 4 is not specified (DECISIONS 1) | NOT ATTEMPTED |
| S4.NoG.RanE.fnr010 | Sec. 5.5.5 | 76.38 | - | the 100-host, 8-subnet network of Scenario 4 is not specified (DECISIONS 1) | NOT ATTEMPTED |
| S4.Ours.RanC.fnr015 | Sec. 5.5.5 | 81.98 | - | the 100-host, 8-subnet network of Scenario 4 is not specified (DECISIONS 1) | NOT ATTEMPTED |
| S4.NoS.RanC.fnr015 | Sec. 5.5.5 | 79.93 | - | the 100-host, 8-subnet network of Scenario 4 is not specified (DECISIONS 1) | NOT ATTEMPTED |
| T4.detection | Table 4 | 1.6 | - | measures the authors' hardware and testbed (DECISIONS 1) | NOT ATTEMPTED |
| T4.decision | Table 4 | 1.99 | - | measures the authors' hardware and testbed (DECISIONS 1) | NOT ATTEMPTED |
| T4.deployment | Table 4 | 4.6 | - | measures the authors' hardware and testbed (DECISIONS 1) | NOT ATTEMPTED |
| S53.train30000 | Sec. 5.3; Fig. 9 | 259.87 | - | measures the authors' hardware and testbed (DECISIONS 1) | NOT ATTEMPTED |

## Reading of the result

1. **One of the six Table 3 averages is replicated: HiC, 100% in every seed.** Both baselines are far below it (Random 76.2%, Critical 66.8%), so the agents learned it; it is not a property of the network alone.
2. **HiE is 18.3 points above the paper.** All 60 HiE models (HMARL at the four alarm settings, MARL at two; 10 seeds each) put both honeypots in Subnet 3 at every evaluation step. Decision 24, written from Table 2 before any run, gives that placement a trap rate of 2/3 (an EPSS tie between the DB Server and both honeypots); ours is 66.69%. The published 48.43% is what one honeypot in Subnet 3 gives. So under our reading the paper's HiE agents fall short of the best placement, or its attacker breaks the tie another way; the paper does not say (AUTHOR_CONTACT question 1).
3. **Against the three random attackers our agents are far below the paper:** Ran 61.2 vs 85.28, RanE 64.4 vs 80.18, RanC 63.4 vs 85.96; Mix 74.8 vs 79.23. They beat the Random baseline by only 5.9, 8.8, 5.9 points.
4. **No declared reading fits all six.** R4 (a honeypot also inherits its group's inbound rules, including Internet exposure) brings the three random attackers near the paper (Ran 84.1, RanE 84.9, RanC 85.3), but moves Mix to 85.9 (paper 79.23) and leaves HiE at 66.7. The other readings move the averages away from the paper or barely at all. Following DECISIONS 22 and the Li 2025 lesson, no reading is chosen after seeing results; the verdicts stay on the primary reading. The question R4 stands for is AUTHOR_CONTACT question 2.
5. **The paper's comparative claims are not seen in the rebuild.** The gate does not help: MARL without the gate gets Ran 65.8 vs HMARL 61.2, RanE 67.2 vs HMARL 64.4, Mix 74.2 vs HMARL 74.8 (Scenario 2). On the changed network the topology-aware state does not beat the alerts-only state: SO Ran 62.7 vs HMARL 56.8, RanE 61.0 vs HMARL 55.5 (Scenario 3). The Critical baseline against HiC gets 66.8%, not "nearly 100%".
6. **Identical numbers across alarm settings are expected, not copied.** The baselines and the HiE/HiC models place honeypots without reading the alerts, their episodes are short, and every method meets the same evaluation random numbers (DECISIONS 25). The files differ (training times differ); their evaluations agree.
7. **What would settle it:** the authors' code, or their answers to the drafted questions (ties, honeypot reachability, the gate, greedy or sampled evaluation, the Critical baseline). Until then the paper is partially replicated, with HiC alone. Any use as a comparator is decided in a comparison protocol (STANDARD.md requirement 10), with these limits stated.

## Decision 24 (an analytic prediction written before any run)

Decision 24 predicted from Table 2 alone: HiC is trapped at once whenever Honeypot 1 sits in Subnet 3 (so 100% is reachable), and HiE meets an EPSS tie between the DB Server and the honeypots in Subnet 3 (about 50% with one honeypot there, 67% with both).

| policy | ours: DSR | steps with 0 / 1 / 2 honeypots in Subnet 3 (evaluation, all seeds) | published |
|---|---|---|---|
| HiE | 66.69 [66.01, 67.37] | 0.0% / 0.0% / 100.0% | 48.43 |
| HiC | 100.00 [100.00, 100.00] | 0.0% / 61.7% / 38.4% | 100 |

Placement shares count every deployment step, not only the step that decides the episode.

## Scenario 1, all four alarm settings (context, no verdicts)

DSR (%), mean [95% CI] over 10 seeds x 1,000 episodes. The paper's Figs. 10-13 show these as bars without printed values, so nothing here is compared (DECISIONS 1).

| policy | FNR / FPR | HMARL (ours) | Random baseline | Critical baseline | published (Table 3, FNR 0.05 only) |
|---|---|---|---|---|---|
| HiE | 0.05 / 0.02 | 66.69 [66.01, 67.37] | 23.15 [22.01, 24.29] | 0.00 [0.00, 0.00] | 48.43 |
| HiE | 0.10 / 0.06 | 66.69 [66.01, 67.37] | 23.15 [22.01, 24.29] | 0.00 [0.00, 0.00] | - |
| HiE | 0.15 / 0.10 | 66.69 [66.01, 67.37] | 23.15 [22.01, 24.29] | 0.00 [0.00, 0.00] | - |
| HiE | 0.20 / 0.14 | 66.69 [66.01, 67.37] | 23.15 [22.01, 24.29] | 0.00 [0.00, 0.00] | - |
| HiC | 0.05 / 0.02 | 100.00 [100.00, 100.00] | 76.24 [75.50, 76.98] | 66.80 [65.52, 68.08] | 100 |
| HiC | 0.10 / 0.06 | 100.00 [100.00, 100.00] | 76.24 [75.50, 76.98] | 66.80 [65.52, 68.08] | - |
| HiC | 0.15 / 0.10 | 100.00 [100.00, 100.00] | 76.24 [75.50, 76.98] | 66.80 [65.52, 68.08] | - |
| HiC | 0.20 / 0.14 | 100.00 [100.00, 100.00] | 76.24 [75.50, 76.98] | 66.80 [65.52, 68.08] | - |
| Ran | 0.05 / 0.02 | 61.21 [59.27, 63.15] | 55.28 [54.53, 56.03] | 38.63 [37.09, 40.17] | 85.28 |
| Ran | 0.10 / 0.06 | 58.77 [57.09, 60.45] | 55.28 [54.53, 56.03] | 38.63 [37.09, 40.17] | - |
| Ran | 0.15 / 0.10 | 58.28 [55.19, 61.37] | 55.28 [54.53, 56.03] | 38.63 [37.09, 40.17] | - |
| Ran | 0.20 / 0.14 | 57.69 [55.85, 59.53] | 55.28 [54.53, 56.03] | 38.63 [37.09, 40.17] | - |
| RanE | 0.05 / 0.02 | 64.40 [63.22, 65.58] | 55.58 [54.44, 56.72] | 34.06 [32.72, 35.40] | 80.18 |
| RanE | 0.10 / 0.06 | 58.30 [55.71, 60.89] | 55.58 [54.44, 56.72] | 34.06 [32.72, 35.40] | - |
| RanE | 0.15 / 0.10 | 58.35 [56.72, 59.98] | 55.58 [54.44, 56.72] | 34.06 [32.72, 35.40] | - |
| RanE | 0.20 / 0.14 | 57.06 [54.69, 59.43] | 55.58 [54.44, 56.72] | 34.06 [32.72, 35.40] | - |
| RanC | 0.05 / 0.02 | 63.44 [61.91, 64.97] | 57.57 [56.71, 58.43] | 40.11 [38.78, 41.44] | 85.96 |
| RanC | 0.10 / 0.06 | 62.33 [60.76, 63.90] | 57.57 [56.71, 58.43] | 40.11 [38.78, 41.44] | - |
| RanC | 0.15 / 0.10 | 58.37 [55.89, 60.85] | 57.57 [56.71, 58.43] | 40.11 [38.78, 41.44] | - |
| RanC | 0.20 / 0.14 | 57.39 [54.32, 60.46] | 57.57 [56.71, 58.43] | 40.11 [38.78, 41.44] | - |
| Mix | 0.05 / 0.02 | 74.76 [73.18, 76.34] | 55.02 [53.52, 56.52] | 20.76 [20.10, 21.42] | 79.23 |
| Mix | 0.10 / 0.06 | 74.30 [73.12, 75.48] | 55.02 [53.52, 56.52] | 20.76 [20.10, 21.42] | - |
| Mix | 0.15 / 0.10 | 74.28 [73.19, 75.37] | 55.02 [53.52, 56.52] | 20.76 [20.10, 21.42] | - |
| Mix | 0.20 / 0.14 | 74.18 [73.06, 75.30] | 55.02 [53.52, 56.52] | 20.76 [20.10, 21.42] | - |

## Scenarios 2 and 3 (context for the secondary targets)

| setting | ours: HMARL (gate) | ours: other method | other method |
|---|---|---|---|
| S2 HiE, FNR 0.05 | 66.69 [66.01, 67.37] | 66.69 [66.01, 67.37] | MARL (no gate) |
| S2 HiE, FNR 0.20 | 66.69 [66.01, 67.37] | 66.69 [66.01, 67.37] | MARL (no gate) |
| S2 Ran, FNR 0.05 | 61.21 [59.27, 63.15] | 65.75 [64.01, 67.49] | MARL (no gate) |
| S2 RanE, FNR 0.05 | 64.40 [63.22, 65.58] | 67.25 [66.09, 68.41] | MARL (no gate) |
| S2 Mix, FNR 0.05 | 74.76 [73.18, 76.34] | 74.18 [73.06, 75.30] | MARL (no gate) |
| S3 Ran, old network | 61.21 [59.27, 63.15] | 66.52 [64.06, 68.98] | SO (alerts-only state) |
| S3 Ran, new network | 56.82 [51.04, 62.60] | 62.71 [58.61, 66.81] | SO (alerts-only state) |
| S3 RanE, old network | 64.40 [63.22, 65.58] | 66.33 [63.70, 68.96] | SO (alerts-only state) |
| S3 RanE, new network | 55.45 [50.05, 60.85] | 61.00 [56.82, 65.18] | SO (alerts-only state) |
| S3 Mix, old network | 74.76 [73.18, 76.34] | 76.01 [74.84, 77.18] | SO (alerts-only state) |
| S3 Mix, new network | 73.58 [72.71, 74.45] | 74.85 [73.75, 75.95] | SO (alerts-only state) |

## Sensitivity: the declared alternative readings R1-R5 (reported, not judged; DECISIONS 21-22)

Scenario 1, FNR 0.05, HMARL DSR (%), mean [95% CI]; in brackets the Random / Critical baselines under the same reading. R1 changes only Mix; R5 re-evaluates the primary models with sampled actions.

| policy | published | primary | R1 Mix per episode | R2 exploit succeeds w.p. EPSS | R3 crit = containing group only | R4 honeypot inherits inbound rules | R5 sampled evaluation |
|---|---|---|---|---|---|---|---|
| HiE | 48.43 | 66.69 [66.01, 67.37] | - | 66.08 [64.86, 67.30] (24.3 / 0.0) | 2.49 [2.03, 2.95] (23.1 / 0.0) | 66.69 [66.01, 67.37] (56.5 / 66.7) | 66.36 [65.60, 67.12] |
| HiC | 100 | 100.00 [100.00, 100.00] | - | 100.00 [100.00, 100.00] (77.3 / 64.7) | 68.09 [66.64, 69.54] (76.2 / 66.8) | 100.00 [100.00, 100.00] (95.1 / 100.0) | 100.00 [100.00, 100.00] |
| Ran | 85.28 | 61.21 [59.27, 63.15] | - | 62.02 [60.22, 63.82] (55.9 / 36.0) | 49.25 [47.39, 51.11] (55.3 / 38.6) | 84.11 [83.08, 85.14] (77.8 / 67.3) | 58.44 [57.08, 59.80] |
| RanE | 80.18 | 64.40 [63.22, 65.58] | - | 65.17 [63.60, 66.74] (55.6 / 32.5) | 47.44 [46.49, 48.39] (55.6 / 34.1) | 84.89 [84.13, 85.65] (78.3 / 66.2) | 62.99 [61.35, 64.63] |
| RanC | 85.96 | 63.44 [61.91, 64.97] | - | 64.60 [62.75, 66.45] (58.1 / 38.0) | 52.13 [50.75, 53.51] (57.6 / 40.1) | 85.30 [84.40, 86.20] (78.9 / 68.2) | 61.10 [59.35, 62.85] |
| Mix | 79.23 | 74.76 [73.18, 76.34] | 69.07 [67.64, 70.50] (54.6 / 36.0) | 76.17 [75.03, 77.31] (55.4 / 17.9) | 28.43 [27.45, 29.41] (55.0 / 20.8) | 85.90 [85.25, 86.55] (79.7 / 76.3) | 74.07 [72.35, 75.79] |

## Run facts

- Jobs: 940 (GPU PC 2 931, development PC 9; DECISIONS 23, 26).
- Evaluation episodes: 1,490,000: trapped 842,776, critical node lost 647,157, no reachable target 0, 30-step cap 67.
- **The 30-step cap was reached 67 times**, although decision 9 says it "cannot bind" (true when every exploit succeeds, 11 nodes): S1 R2 baselines `Critical`: 67. A capped episode counts as not trapped, so it lowers only the reading where it occurs.
- Training time per job (s), median: HMARL 2155 (n 421); HMARL (dev PC) 3166 (n 9); MARL 2434 (n 50); SO 1629 (n 30).

## Checklist (STANDARD.md, Section 2)

| # | requirement | met? | where |
|---|---|---|---|
| 1 | targets committed before any result | yes | `audit.py` ORDER |
| 2 | gaps decided before the run | yes: decisions 1-25 before any run; 26 (machine) after 9 results, operational only | `DECISIONS.md` |
| 3 | authors asked about every gap | **not yet**: the e-mail is drafted, to be sent by the user | `AUTHOR_CONTACT.md` |
| 4 | exact sources and licence | yes (no code or data released; the paper's PDF SHA-256 recorded) | `SOURCES.md` |
| 5 | variance: two machines identical, or 10+ seeds with CI | yes: 10 independent training seeds per configuration, 95% CI (t, 9 df), verdicts from the CI. Jobs ran on two machines (9 on the development PC, the rest on PC 2) with different Python and torch versions (item 7); no job was run on both, so cross-machine identity is not shown. The only target mixing the two is T3.HiC (seeds 0-7 and 9 on the development PC, seed 8 on PC 2): all 10 values are 100 | `out/runs/` |
| 6 | every target reported | yes | table above, `audit.py` |
| 7 | environment recorded | partly: `run.py` writes no environment; recorded after the run by `report_hawk.py env` on each machine (so these are the versions at recording time): DESKTOP-JV86IM7: Python 3.13.15, torch 2.11.0+cu128, NumPy 2.5.4, Windows-11-10.0.26200-SP0, 24 logical CPUs; DESKTOP-Q1DMJ51: Python 3.12.4, torch 2.4.1+cpu, NumPy 2.3.2, Windows-11-10.0.26100-SP0, 12 logical CPUs | `out/ENVIRONMENT_*.json` |
| 8 | one command from public inputs, outputs hashed | yes: `run.py run` rebuilds all 940 jobs from the paper's text (no external inputs); every output's SHA-256 in `out/HASHES.txt` | `run.py`, `report_hawk.py` |
| 9 | unit tests for each rule | yes: network (old and new), attacker strategies, the gate, decision 24's prediction; report rules | `tests/` |
| 10 | comparison only after this report; adaptations declared | not started | - |

## Environment

- ENVIRONMENT_DESKTOP-JV86IM7.json; ENVIRONMENT_DESKTOP-Q1DMJ51.json (in `out/`).
- Every output's SHA-256 (LF line endings): `out/HASHES.txt`.
