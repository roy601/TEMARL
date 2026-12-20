# S3 prediction-informed heuristic probe

This is a no-training exploratory validation experiment. It tests whether a simple, explicitly specified rule using the existing encoder predictions can choose useful responses. It does not change the environment, reward, exploration pilot, encoders, or trained MAPPO/IPPO actors.

## Rule declared before running this probe

For each active stream, decode its frozen encoder head from the past-only history vector using the existing 0.3 technique threshold. An agent considers only streams last sighted in its own zone. Empty, non-finite, inactive, unsighted, or empty-prediction histories contribute nothing.

For each of the six responses, sum the predicted engagement scores of those streams, multiply by the existing efficacy, and subtract that agent's full response cost once. The existing simulator payoff table and max/mean label aggregation supply the scores. Choose the largest score, breaking ties by the smallest response ID. With no usable prediction, choose ordinary.

The rule proposes actions independently. Its score assumes its proposal is granted; it does not predict budget denial. The unchanged rotating K=1 arbitration decides what executes; a denied high request still falls back to ordinary and is counted. One zone has one action even if it contains both streams. No response is forced to win the slot. No extra partner-only requests are introduced.

This is a **myopic engagement-minus-cost score**, not the full training reward or a P1 objective. It deliberately ignores future exposure, depth bonuses, handoff value, and target protection. Known simulator payoffs give this rule explicit response-effect knowledge that learned actors must discover, so this is a diagnostic reference, not a fair claim of algorithmic superiority. A poor result rules out only this rule. A strong result would motivate a separate training-only warm-start experiment, not guarantee one will help.

## Inputs and comparison

- The completed exploration pilot on PC 2: `../exploration_pilot/results/`, including all 20 valid cell records and episode/diagnostic files.
- The same five fresh S3 encoders under `EEMARL v.1/results_standalone/exploration_pilot/`. The encoder checkpoint hashes must match every baseline/schedule MAPPO/IPPO control for that seed.
- The same device, library stack and one-thread configuration as that exploration pilot. CPU/CUDA results are not mixed.
- Five evaluations: S3 seeds 0–4, each on exactly the original 510 primary-setting validation bundles and per-command random draws. There is no new policy or encoder training. No sealed test is opened.

The policy receives only existing actor arrays: local state, past-only history, active mask and last-sighted routing. It never receives the current/next actual technique, target, goal flag, hidden exposure, future zone, or simulator uniforms. Goal flags appear only in the retrospective trace report.

Evaluation trajectories can diverge because actions change outcomes. Paired bundles/draws do not imply identical reached decision states. The five encoders/seeds reuse the same few recorded attacks; 2,550 bundles are not 2,550 independent attacks. This probe follows inspection of S3 validation results and remains exploratory.

## Commands

From this folder, in the environment used for the completed exploration pilot:

```powershell
python run_heuristic.py selftest
python run_heuristic.py preflight --device cuda
python -u run_heuristic.py run --device cuda
python run_heuristic.py verify
Get-Content results/SUMMARY.md
```

Preflight refuses missing/incomplete exploration controls, missing/wrong encoders, or another software/device stack. It does not attempt to fix them or retrain anything. On this laptop, production preflight cannot pass because PC 2's completed exploration results and real encoder files have not been copied here.

`run` evaluates seeds sequentially and prints one `done` line per seed. Repeating the same command verifies and skips complete seeds; incomplete/corrupt probe outputs are regenerated. A nonblocking OS writer lock prevents two probe writers in the same folder. Validation checks source identity, control identities and episode hashes, encoder checkpoint hash, stack, bundle keys, rows, full simulator traces, summaries and goal-response counts. Source/input changes during evaluation stop the command. `verify` recomputes the tables and refuses edited/stale summaries; it does not overwrite them. It checks artifacts rather than rerunning the entire policy.

## Outputs

`results/SUMMARY.md` and `results/summary.json` contain:

1. Heuristic, baseline MAPPO/IPPO and exploration-schedule MAPPO/IPPO: E1, P1, depth, exposure, cost/bundle, joint protection.
2. Heuristic minus each learned condition: mean and all five per-seed differences, without significance or automatic PASS claims.
3. Per-seed response proposals at goal-threatening decisions; these counts depend on reached trajectories and do not establish individual-action causality.

P1, exposure and joint protection are fractions in the table (0.30 means 30%). E1 and depth are per stream; cost is per bundle. Detailed rows and traces are retained under `results/s0/` through `results/s4/`.

## Verification scope

`selftest` uses a small separately identified SMOKE encoder and temporary outputs on CPU. It checks the scoring formula against direct environment calls, missing/invalid-history fallback, stream/batch invariance, future/hidden-data isolation, actual K=1 replay, trace reconstruction, input mutation, restart/repair, stack mismatch and stale report detection. SMOKE numerical results are not study results. Production CUDA and the five full-budget encoders must pass PC 2 preflight before real evaluation.
