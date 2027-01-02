# EEMARL v3 on CasinoLimit: positive control with a privileged actor (0.1, 2027-01-02)

Status: exploratory, development data, written before any run. The CasinoLimit confirmation was opened on
2026-12-30 (DECISION FAIL on all four endpoints: EEMARL v3 = comparator (a)). Nothing here changes that result or
any CAM-LDS result. No evaluation run is read: the same guard as the confirmation refuses evaluation bundles.

## 1. Question

On CasinoLimit, no deployable rule beats comparator (a) (`joint:predicted_sum+low[start,bastion,meet]`). The rule
that knows the command each attack is about to run (`joint:current_goal_burn`) beats (a) on all four endpoints
(development jobs, CL1/CL4, seeds 10-19: E1 25.0 vs 18.8, P1 0.215 vs 0.012, depth 9.38 vs 7.55, cost per engaged
command 0.22 vs 0.66). So the gain exists, but only with information a deployed honeypot does not have.

Does the EEMARL v3 learner find that gain when its actor is given the same information?

- Yes: the learning rule works on CasinoLimit, and the limit is the information. This supports the explanation of the
  negative CasinoLimit result: EEMARL gains where its encoder adds information.
- No: even with the information, the learner does not reach it. Then the reward, the selection rule or the budget also
  limit CasinoLimit. The next step would be the reward pilot of PLAN_AFTER_CONFIRMATION.md (Step A, R1), not a claim.

## 2. Arms (same code, same start, same seeds, same budget, same selection, same device per computer)

| arm | actor input | everything else |
|---|---|---|
| `mappo_cf` (control) | EEMARL v3's team features (211 per honeypot) | EEMARL v3 exactly: `v3_stage4.train_cell`, C10, warm scale 0.125, 340 updates, KL anchor 0 from update 44, critic warm-up 10, c* = the start's cost, the selection rule |
| `mappo_cf_pact` | the same + per attack slot: `now`, `cmd` (techniques of the command about to run), `zone` (where it runs), `goal` (it is a goal command); 3 x (1 + 66 + 5 + 1) = 219 inputs, from `v3_stage4.privileged_block` | the same |

The pact inputs enter only the actor's extra branch (its first layer is widened; its last layer is zero in every BC
start). So the pact start is the BC start bit for bit. `train_cell` checks this in every cell: the start's score must
equal its Stage 3b result exactly. The central critic reads the actor's features after the global state, so it
sees the pact inputs too.

## 3. Data, folds, seeds

- The development folds CL1 and CL4 (their training runs for training and their select runs for selection and score),
  and seeds 10-19. This gives 20 paired (fold, seed) runs.
- Computer split: PC 1 runs seeds 10-14 and PC 2 runs seeds 15-19. Each computer trains its own BC starts. A pair
  never crosses computers.
- The BC starts are comparator (a)'s Stage 3b clones (`v3_confirm.run_starts`). Two checks must pass before any cell
  runs: their gate (within 2% of the teacher on every endpoint), and that the teacher's score equals the zone-standing
  addendum's (a) exactly.
- Comparator (a) and the privileged rule are scored on the same score bundles, read from
  `results/standing_zones_cl/jobs` and `results/headroom/casinolimit_privesc/jobs`. The report checks the bundle keys.

## 4. Decision rule (fixed now, before any run)

The primary test is the pact arm against comparator (a). It uses the rule of CRITERIA_v3 revision 1 (`v3_confirm.decide`),
applied per endpoint (E1, P1, depth, cost per engaged) over the 20 pairs. An endpoint passes only if all of these hold:

- P(better) ≥ 0.75 (ties count 1/2);
- Holm-adjusted p < 0.05 over the 4 endpoints, with the gain in the better direction;
- both folds are better;
- the guards hold (E1: P1 loses at most 0.02; P1 and cost: E1 loses at most 5% of (a)'s E1).

**PASS = all four endpoints pass.** PASS reads "the learner finds the headroom when it has the information".
FAIL reads "information alone is not enough here".

Reported, not deciding:

- control − (a): a replication of the confirmation's tie on development data;
- pact − control: the information effect at equal code;
- start − (a): should be about 0;
- the share of the privileged rule's gain that the pact arm reaches: (pact − (a)) / (rule − (a)), per endpoint;
- devices, chosen updates and minutes.

## 5. What this can and cannot show

- It is a diagnostic with information a real honeypot does not have. The pact arm is never a method or a result of
  EEMARL. Thesis wording: "a positive control".
- Seeds 10-19 on CL1/CL4 were used in v3 development and in the rule studies. The numbers are therefore development
  numbers, and they are labelled so in every table.
- GPU updates differ from CPU updates in the last bits. Each pair uses one device, and every cell records its device
  (DEVICE.json).

## 6. Files and commands

- `pc_actor.py`: the arms, starts, cells and report. `test_pc_actor.py` has 7 checks: switches off = frozen code; the
  view; the pact columns against the simulator at every tick; pact features = frozen features + columns; the widened
  actor = the BC actor exactly, with gradients on the new columns; a smoke of both arms with exact starts; the same
  smoke through the GPU update code.
- `Run-PositiveControl.ps1`: runs the checks, the GPU probe if CUDA is there, the starts, then the cells. It keeps the
  computer awake and prints the commit line. Use `-Report` after both computers have pushed.

```
PC 1:  .\Run-PositiveControl.ps1 -Tag pc1 -Seeds 10-14
PC 2:  .\Run-PositiveControl.ps1 -Tag pc2 -Seeds 15-19
then:  .\Run-PositiveControl.ps1 -Report            (either computer, after both pushed)
```

Results: `results/<tag>/` (starts, cells, SELFTEST_PC.json, GPU_PROBE.json), `results/REPORT.md` / `.json`.
`actor.pt` files stay on the computer (git ignores `*.pt`).
