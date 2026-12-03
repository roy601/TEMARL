# ASD-TGXAI adapted baseline on CAM-LDS

**Paper:** Mohammed Alshehri, *Dynamic cyber deception using AI-driven adaptive honeypot networks and
context-aware behavioural analysis for proactive threat neutralization*, **Ain Shams Engineering Journal
17 (2026), 104061**, DOI [`10.1016/j.asej.2026.104061`](https://doi.org/10.1016/j.asej.2026.104061).

This folder implements the paper's decision method in TEMARL's frozen CAM-LDS environment. It is an
**adapted baseline, not an exact reproduction** of the paper's Dionaea experiment.

## Implemented flow

```text
past CAM-LDS commands + observed zone relations
                    |
                    v
 TGXAI-Net: causal Transformer + two-layer GCN
                    |
      next-technique probabilities / risk context
                    |
                    v
 Q-learning state-action values (online adaptation)
                    |
                    v
 ASREF: PSO exploration + Differential Evolution refinement
                    |
                    v
 four-zone joint TEMARL action (0, 1 or 2 active decoys)
                    |
                    v
 unchanged CAM-LDS environment -> E1 and P1
```

## What is preserved, borrowed and changed

| Part | Kept from ASD-TGXAI | Borrowed from TEMARL | Adaptation / limitation |
|---|---|---|---|
| Threat model | Transformer temporal modelling + GNN structural modelling + feature fusion | 64-wide, 2 layers, 4 heads; window 16 | Paper gives no layer sizes or training hyperparameters |
| Prediction target | Threat intent/progression | Next CAM-LDS ATT&CK technique set | CAM-LDS has no paper-specific threat classes |
| Graph | Network interaction graph | Four defended zones | Edges are learned only from consecutive zone movements in that fold's training runs; no test movement is read |
| XAI | Post-hoc explanation | Gradient-times-input attribution | Paper names SHAP/LRP but does not specify an operational configuration; XAI never changes actions |
| RL | Q-learning; alpha 0.30, gamma 0.92, epsilon decay 0.97 | Tabular discrete state | Table 10 explicitly labels the RL component as Q-learning |
| Swarm | Population 50, inertia 0.72, c1 1.4, c2 1.7 | Candidate TEMARL joint actions | One vectorized PSO generation per command; iteration count is missing in the paper |
| Differential Evolution | F=0.60, crossover=0.75 | Same candidate joint actions | Mutation/crossover/greedy selection are kept |
| Actions | Honeypot configuration, placement, service emulation and interaction-depth optimization | Four zones × five decoy types + null; K=2 | All 171 legal joint configurations; paper has no executable action list |
| Reward | deception gain - risk - resource cost | Frozen proposal reward | Resource cost = 0.01 × active-capacity fraction; paper gives no objective weights |
| Information | historical/live interactions and current configuration | Collective past-only local observations + command history | No future command or future zone is used; no privileged test label enters the policy |
| Dataset/splits | - | Frozen CAM-LDS 32 folds | Same train/validation/test runs as TEMARL |
| Budget | Paper gives no comparable RL step budget | 2,000,000 environment steps | Same seeds (0-9) and 20 evaluation repeats as TEMARL |
| Outcomes | Engagement/deception effectiveness concepts | E1 and P1 | Same definitions and units as TEMARL |

## Training stages inside each cell

1. Train TGXAI-Net on only that fold's training windows; choose its checkpoint by validation BCE.
2. Freeze TGXAI-Net and train Q-learning + ASREF for 2,000,000 environment interactions.
3. Choose the controller checkpoint by validation E1 at ten fixed checks.
4. Open the matching test split once, save it in `sealed_test.json`, and hash it.

There are **32 folds × 10 seeds = 320 cells**. Completed cells are skipped, so the run can be resumed.

## Run

From `G:\Desktop\TMARl_1350`:

```powershell
python -m unittest discover -s deception_comparison\adapted\asd_tgxai\tests
python deception_comparison\adapted\asd_tgxai\run_asd_tgxai.py smoke
python deception_comparison\adapted\asd_tgxai\run_asd_tgxai.py list
python deception_comparison\adapted\asd_tgxai\run_asd_tgxai.py run --device cuda --workers 2
python deception_comparison\adapted\asd_tgxai\run_asd_tgxai.py compare
```

Or run everything with:

```powershell
powershell -ExecutionPolicy Bypass -File deception_comparison\adapted\asd_tgxai\Run-All.ps1 -Device cuda -Workers 2
```

If two GPU workers run out of memory, rerun with `-Workers 1`. Do not delete `results`; the same command
continues from completed cells.

## Outputs

- Per cell: `results/cells/<fold>/s<seed>/model.pt`, `result.json`, `sealed_test.json`.
- Final table: `results/COMPARISON_CAM_LDS.txt` and `.json`.

## Honest scope

- This evaluates **ASD-TGXAI adapted to TEMARL**, not the original paper's reported 98% detection result.
- The original Dionaea traffic features, benign examples, threat detector targets and deployment system are not
  inserted into CAM-LDS.
- ASD-TGXAI is centralized; TEMARL is multi-agent. Both receive the same past evidence and act through the same
  legal zone/type action interface, but their architectures remain intentionally different.
- This baseline was added after TEMARL's test was opened, so the comparison is post-hoc external-baseline
  evidence, not a new confirmatory TEMARL claim.

