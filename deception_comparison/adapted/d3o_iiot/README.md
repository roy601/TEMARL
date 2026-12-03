# D3O-IIoT adapted baseline in TEMARL's environment (CAM-LDS and CasinoLimit)

**Paper:** *D3O-IIoT: deep reinforcement learning-driven dynamic deception orchestration for industrial
IoT security*, Scientific Reports 16, 2389 (2026), DOI
[`10.1038/s41598-025-33426-4`](https://doi.org/10.1038/s41598-025-33426-4).

This folder implements the paper's **decision method** in TEMARL's frozen environment, on CAM-LDS (D1.0) and
CasinoLimit (CL-D1.0). It is an **adapted baseline, not an exact reproduction** of the paper's published
results. TEMARL is **not retrained**: its existing main cells (allpos, MAPPO) are the comparator, and
NoHistory/MAPPO is shown as a reference.

## Every component of the paper: kept, borrowed or changed

Each part of the paper's method (Sec. "Methodology", Eqs. 1-23, Algorithm 1) is listed. Nothing is left out
silently.

| Paper component | Kept from D3O-IIoT | Borrowed from TEMARL | Adaptation / limitation (why) |
|---|---|---|---|
| Learner (Eq. 1, 9) | Single-agent Dueling DQN, greedy at deployment (Alg. 1 l. 30) | - | None |
| Network (Eqs. 10-13, Table 8) | 22-128-64 shared; value 64-32-1; advantage 64-32-5; 15,558 parameters (checked) | - | None |
| Loss and target (Eqs. 14-15, 18) | Squared TD error with the target network's max; soft update tau 0.001 | - | The target is masked at the end of an episode (standard; Alg. 1 l. 21 omits the mask, but l. 26 ends the episode there) |
| Optimisation | Adam 1e-4, replay 150,000, minibatch 64, update every step once 64 transitions exist (Alg. 1 l. 19-23), gradient clip 1.0 | Discount 0.99 | The paper never reports its discount factor value |
| Exploration (Eqs. 16-17, Alg. 1 l. 6, 28) | Epsilon 1.0, multiplied by 0.995 **after each episode** (Alg. 1 l. 28), minimum 0.08 | - | None |
| State (Eq. 2) | 22 inputs in [0, 1] | What TEMARL's agents can observe together | The paper's 22 flow/telemetry features (packet rate, bytes, TCP flags, CPU...) do not exist in our data. The 22 inputs (v1.1) are: where the last command ran (one of the 4 defended zones, or "undefended": Internet and Firewall look the same, as for TEMARL's agents) [5]; attack phase of the last command, from its ATT&CK tactics: idle / recon / access / lateral / impact [5]; active mechanisms per TEMARL action [6]; last command engaged [1]; a lure points at a zone [1]; compromised share of the 4 defended zones [1]; capacity load [1]; normalised step [1]; mean remaining TTL [1]. **Not used** (TEMARL's agents cannot see them): the exposure flag, goal progress, compromise of undefended positions, the next command or zone |
| Actions (Sec. "Problem formulation") | 5 decisions: honeypot, IP shuffle, fake telemetry, isolation, no-op | TEMARL's decoy types | Fixed mapping: network-resource, environment, file, credential, null. Isolation has no counterpart; credential is only an access-redirection proxy, so **true isolation is not available**. TEMARL's sixth type (decoy_persona) is never used by D3O |
| Placement | The paper does not choose a network zone | The zone where the attacker was last seen (D1.0's greedy rule) | No decoy before the first command, none at an undefended position; the next zone is never read |
| Mechanism persistence (Eq. 23, Alg. 1 l. 17) | TTLs kept: honeypot 25, IP shuffle 18, fake telemetry 22 steps, isolation permanent; no-op keeps what is active | - | One time step = one attacker command. Kept by D3O's own controller, so the environment is unchanged. A new mechanism in a zone replaces the one there (one decoy per zone agent). Several active mechanisms count against TEMARL's capacity K = 2 like any decoys |
| Risk gate (Eq. 3) | Deception only when an attack is indicated; otherwise only no-op | - | The four flow features of Eq. 3 do not exist, and every CAM-LDS / CasinoLimit command is an attack command, so the gate opens once a command has been seen. (The paper itself gives two thresholds, 0.470 in Eq. 3 and 0.40 in its training set-up; neither applies here) |
| Reward (Eqs. 4-8) | `0.70 A + 0.20 D - 0.06 F - 0.04 C`; action costs 0.05 / 0.03 / 0.02 / 0.08 / 0.001; t_max = 25 | The engagement event | A = the command was engaged by a decoy (the paper's "trapped / confused / contained"); D = engaged commands so far / 25, capped at 1 (Eq. 6); F = 0 because the data hold no benign traffic (Eq. 7 cannot fire); C = cost of the chosen action |
| Attacker response (Eqs. 19-22) | - | Recorded attacker, payoff table, exposure 0.2, capacity K = 2 (D1.0 / CL-D1.0, unchanged) | The paper's probabilistic phase transitions are not used: every method must face the same environment |
| Terminal states (Eq. 5, Alg. 1 l. 26) | An episode ends when the attack succeeds | - | "Trapped" does not end the episode: the recorded attacker continues, as for every method in this environment |
| Episode (Alg. 1 l. 8) | A contiguous attack sequence from the training data | One recorded run per episode, sampled with replacement (seed 900000 + s), at most 64 (CAM-LDS) or 512 (CasinoLimit) steps | The paper uses up to 200 steps |
| Budget | Paper: 200 episodes x up to 200 steps (<= 40,000 steps) | 2,000,000 environment steps per cell | Matched to TEMARL (requirement 5); declared |
| Selection | - | Best validation E1 at 10 evenly spaced checks (TEMARL's rule) | The paper has no selection rule |
| Splits / seeds / test | - | CAM-LDS 32 folds (29 tested + 3 unseen-scenario, described); CasinoLimit 5 folds; seeds 0-9; validation seed 100000+s; test seed 200000+s; 20 repeats | `compare` checks every D3O test episode equals TEMARL's (run, scenario, horizon, P1 flag, same order) |
| Outcomes | - | E1 (both worlds) and P1 (CAM-LDS; CasinoLimit has no P1) | Per-run means, bootstrap CI, Wilcoxon, Holm (D1.0's statistics) |

## Versions

- **v1.1 (current, `results_v1.1/`)**, 2026-12-03, after review: (1) the inputs no longer contain
  information TEMARL's agents cannot see (exposure flag, goal progress, compromise of undefended positions,
  Internet vs Firewall); (2) the paper's mechanism TTLs (Eq. 23) are kept; (3) CasinoLimit added; (4)
  `compare` checks the test episodes are TEMARL's and every cell is a full-budget v1.1 cell; (5) results
  are committed, model weights (`*.pt`) are not.
- **v1.0** (written 2026-12-03, `results/`, never run): superseded. Do not run or cite.

## Run

From the repository root, after `git pull --no-rebase --no-edit`:

```powershell
python -m unittest discover -s deception_comparison/adapted/d3o_iiot/tests
python deception_comparison/adapted/d3o_iiot/run_d3o.py run --world camlds      --device cuda --workers 4
python deception_comparison/adapted/d3o_iiot/run_d3o.py run --world casinolimit --device cuda --workers 4
python deception_comparison/adapted/d3o_iiot/run_d3o.py compare --world camlds
python deception_comparison/adapted/d3o_iiot/run_d3o.py compare --world casinolimit
```

Or run `Run-All.ps1`. Cells: CAM-LDS 32 folds x 10 seeds = 320; CasinoLimit 5 x 10 = 50. The run is
resumable: finished cells are skipped. If four CUDA workers exceed GPU memory, rerun with `--workers 2`; if
CUDA is unavailable, use `--device cpu --workers 8`.

Outputs: `results_v1.1/<world>/cells/...` and `results_v1.1/COMPARISON_<world>.{txt,json}`. Push
`results_v1.1/` afterwards (the `model.pt` files stay on the PC).

## Honest scope

- This tests D3O's **decision method** (Dueling DQN, reward, mechanism TTLs) under TEMARL's common data and
  environment. It does not test D3O's IIoT flow detector, its attacker transition model, false-positive
  control (no benign traffic) or its published AMR/DSR/FAR numbers.
- D3O is centralized and single-agent; TEMARL is decentralized multi-agent execution with centralized
  training. Both see the same information (D3O sees what TEMARL's four agents see together), so the
  comparison is between complete decision methods, not equal architectures.
- **Disclosure for any write-up:** TEMARL's test results were opened before this baseline was run (CAM-LDS
  2026-11-22, CasinoLimit 2026-12-01). D3O's settings come from the paper or TEMARL's defaults and are never
  chosen on test data.
