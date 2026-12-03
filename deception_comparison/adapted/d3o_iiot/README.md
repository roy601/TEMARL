# D3O-IIoT adapted baseline on CAM-LDS

**Paper:** *D3O-IIoT: deep reinforcement learning-driven dynamic deception orchestration for industrial
IoT security*, Scientific Reports 16, 2389 (2026), DOI
[`10.1038/s41598-025-33426-4`](https://doi.org/10.1038/s41598-025-33426-4).

This folder implements the paper's **decision method** in TEMARL's frozen CAM-LDS environment. It is an
**adapted baseline, not an exact reproduction** of the paper's published results.

## What is kept, borrowed and changed

| Part | Kept from D3O-IIoT | Borrowed from TEMARL | Adaptation / limitation |
|---|---|---|---|
| Learner | Single-agent Dueling DQN | - | None |
| Network | 22-128-64 shared; value 64-32-1; advantage 64-32-5; 15,558 parameters | - | None |
| Optimisation | Adam 1e-4, replay 150,000, batch 64, soft target update 0.001, gradient clip 1.0 | Discount 0.99 | The paper does not report its discount factor |
| Exploration | Epsilon 1.0, multiply by 0.995 after each episode, minimum 0.08 | - | None |
| Reward | `0.70 A + 0.20 D - 0.06 F - 0.04 C`; paper action costs; engagement normalised by 25 | CAM-LDS engagement event | `A=engaged command`; `D=cumulative E1/25`; `F=0` because CAM-LDS has no benign traffic |
| Input | 22 normalized current-state values and five attack phases | Past-only CAM-LDS state | Flow/CPU/port features do not exist. The declared 22 features are 6 positions + 5 attack phases + 6 deployed-action proportions + exposed/progress/compromise/load/step. No future command is used |
| D3O actions | Honeypot, IP shuffle, fake telemetry, isolation, no-op | TEMARL decoy actions | Fixed mapping: network-resource, environment, file, credential, null. Credential is only an access-redirection proxy for isolation; **true isolation is not available** |
| Placement | Paper does not select a network zone | Last observed defended zone | No decoy before the first observed command; no future zone is inspected |
| Action persistence | Paper TTLs 25/18/22/infinite | TEMARL actions are selected each command | TTL is not added because the shared environment must remain unchanged |
| Risk gate | Paper uses four IIoT flow features and threshold 0.470 | CAM-LDS contains confirmed attacks only | Gate opens after an attack command has been observed; before that only no-op is allowed |
| Attacker response | Paper-specific probabilistic transitions | Frozen CAM-LDS command replay and payoff matrix | Original transitions are not inserted because all methods must share the same environment |
| Budget | Paper: 200 episodes x up to 200 steps (<=40,000) | TEMARL: 2,000,000 steps | Main comparison uses 2M matched steps and discloses the difference |
| Splits/seeds/test | - | D1.0's 32 folds, seeds 0-9 and 20 repeats | Same evaluation episodes as TEMARL |
| Outcomes | - | E1 and P1 | Same units and definitions as TEMARL |

## Run

From `G:\Desktop\TMARl_1350`:

```powershell
python -m unittest discover -s deception_comparison/adapted/d3o_iiot/tests
python deception_comparison/adapted/d3o_iiot/run_d3o.py smoke
python deception_comparison/adapted/d3o_iiot/run_d3o.py list
python deception_comparison/adapted/d3o_iiot/run_d3o.py run --device cuda --workers 4
python deception_comparison/adapted/d3o_iiot/run_d3o.py compare
```

The run is resumable: completed cells are skipped. If four CUDA workers exceed GPU memory, rerun with
`--workers 2`; if CUDA is unavailable, use `--device cpu --workers 8`.

Outputs are written to `results/`. The final files are `COMPARISON_CAM_LDS.txt` and
`COMPARISON_CAM_LDS.json`.

## Honest scope

- This tests the usefulness of D3O's **Dueling-DQN decision architecture** under TEMARL's common data and
  environment.
- It does not test D3O's IIoT flow detector, original five mechanism transitions, false-positive control,
  TTL mechanics or published AMR/DSR/FAR results.
- D3O is centralized and single-agent; TEMARL is decentralized multi-agent execution with centralized
  training. The comparison is therefore between complete decision methods, not equal architectures.

