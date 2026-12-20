# S3 MAPPO critic input pilot

This pilot repairs a central-critic information omission while keeping the frozen actor, world, training reward, cost curriculum and exploration schedule unchanged. It is a new exploratory experiment, not a rewrite of previous results. No communication, goal-loss penalty, encoder training or sealed test opening is included.

## What changes

The original MAPPO critic input has 362 columns: global state, both history vectors, and an agent one-hot. The actor's own last grant/denial feedback is absent there, although IPPO's critic includes it through the local observation.

`LocalGlobalAdapter` appends the local observation excluding its already present agent one-hot (102 columns), the active mask (2), and that agent's stream-sighted flags (2). The new critic width is **468**. The complete original IPPO critic input can be reconstructed from this input. Existing global fields and history are preserved verbatim. Recent-error factors remain outside both original critics; this experiment does not claim to expose every possible actor statistic to the critic.

Two conditions are trained with the **same 468-column critic architecture, parameter count, initial weights and post-initialisation RNG state**:

| Condition | Extra 106 input columns |
|---|---|
| `local_global` | actual local information, masks and sighted flags |
| `padded_control` | zeros |

The primary comparison is `local_global - padded_control`, which tests the added information bundle. It does not identify the denial columns alone as causal. Comparisons to the original 362-column critic also change input-layer size and initialisation and are descriptive.

There are **10 new cells**: two conditions x S3 x seeds 0–4, Transformer+MAPPO. Previous exploration-schedule MAPPO/IPPO results supply the two reference rows. No IPPO retraining is needed because the actor, reward, world and IPPO critic are unchanged.

## Training and evaluation

- Reuse PC 2's five fresh full-budget S3 encoders; hashes must match the completed exploration controls.
- Same 1,024,000 processed-command budget, entropy schedule (0.05 to 0.01 in the first half), cost ramp, PPO settings and E1-first checkpoint rule.
- Two synthetic concurrent recorded streams, K=1, one-tick hold, dead-end extra exposure 0. The simulator handles all grants/denials unchanged.
- Same train/validation split, training bundle sequence definition, selection bundles and final evaluation draws. Different learned policies can process different numbers of updates and follow different trajectories.
- Same 510 final primary bundles per seed and unchanged three sensitivity settings.
- The actor never sees the critic's added input or privileged global fields. Only the critic's training value estimates change; the resulting actor learns anew.

The code subclasses the original adapter and binds the new critic input/dimension/identity into the existing exploration trainer inside each sequential worker. Source files in v.1, concurrent_training, communication and exploration_pilot are not edited. Binding is restored even after an exception. Spawned workers are persistent, not recycled.

## PC 2

Run the supplied `Run-PC2.ps1`, or paste its complete contents. It pulls with a merge so PC 2's local result commits are preserved, activates `.venv`, and runs:

```powershell
python run_critic.py selftest
python run_critic.py preflight --device cuda
python run_critic.py smoke --device cuda
python -u run_critic.py run --device cuda --workers 4
python run_critic.py verify --require-actor
Get-Content results/SUMMARY.md
```

Preflight validates the completed 20 exploration cells, the five real encoder hashes, and exactly the PC 2 exploration device/software/thread stack. It does not retrain missing inputs. CUDA smoke uses the real S3 seed-0 encoder and checks uninterrupted versus interrupted/resumed training for both conditions. Missing files, stack mismatch or smoke failure stops before production training.

Every 30 seconds the persistent pool reports progress and per-cell heartbeat/update/command counts. There is a permanent `results/run.log`. Rerun the same command after interruption: complete validated cells are skipped and compatible checkpoints resume. Actor loss/corruption is detected with `--require-actor`; the affected cell is regenerated. The root lock pins protocol, numerical source, controls and stack. Source changes require a new root or the original code; no mixed results are silently accepted.

## Output and interpretation

`results/SUMMARY.md` / `summary.json` give:

- Full-input MAPPO, padded-control MAPPO, existing schedule MAPPO and existing schedule IPPO.
- E1, P1, depth, exposure, cost/bundle and joint protection.
- All five paired differences for each contrast.
- Critic parameter counts and final-update explained variance, value loss and gradient norm. A better value fit alone does not establish better policy performance.

P1/exposure/joint protection are fractions (0.30 = 30%). E1/depth are per stream, cost is per bundle. No automatic pass or significance claim is produced. Incomplete runs, missing actors when required, modified diagnostics/rows/traces, mode/identity mismatches, changed controls and edited summaries fail validation. `verify` validates stored data rather than rerunning full training.

S3 is a reused validation fold containing few recorded attacks. Selection and reporting share these attacks; repeats are simulation draws, not independent attacks. Any promising gain needs checks on the other folds before broader claims. There is no promise that this change raises E1/P1 or makes MAPPO outperform IPPO.

## Local tests

`selftest` uses a separately identified SMOKE encoder on CPU and temporary result folders. It tests reconstruction of the old local critic input, grant/denial sensitivity, unchanged actor inputs and simulator outcomes, critic-only information isolation, matched initialisation, binding restoration, end-to-end resume, cross-mode refusal, damaged artifacts, stale reports, root locks and the actual spawned worker entry point. SMOKE metrics are never production study results. Production CUDA validation is performed on PC 2, not claimed from this CPU-only laptop.
