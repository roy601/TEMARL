# EEMARL v.1: pre-implementation audit

Written on 2026-12-04, **before any EEMARL code**. Every statement below was checked against the repository at
commit `a9112046` by reading the code that ran and its imports and call sites (prose and file names were not
trusted). The exact files, commits and SHA-256 hashes are in [SOURCE_MANIFEST.json](SOURCE_MANIFEST.json), which
`checks/build_manifest.py` generates.

## 1. What existed, and which runtime path actually ran

| Component | Last working implementation (runtime path) | How it was confirmed |
|---|---|---|
| CAM-LDS data, folds, command order | `camlds_encoder/data.py` (`folds`, `fold_data`, `windows`), `camlds_real_full_arch/pipeline.py` (`runs`, `ordered_folds("frozen")`), `d1_data.attach` (recorded positions, goal flags) | `run_d1.run_cell` calls `P.runs(fold, split)`; 32 folds (29 variant-held-out, 3 scenario-held-out); `pipeline.audit` asserts that train, validation and test runs are disjoint |
| Frozen environment D1.0 | `camlds_real_full_arch/env_cmd.py` (`CommandEngagementEnv`, `EnvConfig(reward="proposal")`) | `run_d1.setting(None)`; pinned by `spec_d1.py` (`spec_d1.require()` refuses changed files) |
| MAPPO and IPPO (D1.0) | `camlds_real_full_arch/mappo_cmd.py::train` | `run_d1.run_cell` calls `marl.train(..., learner == "MAPPO", ...)`: MAPPO critic = global state + h + agent id; IPPO critic = local observation + h; actor shared by the 4 agents |
| Transformer `allpos`, GRU, LSTM encoders | `camlds_encoder/variants.py::build_variant` / `train_variant` (protocol 1.2) | `run_d1.load_encoder` loads `camlds_encoder/out/variants/<arm>/<fold>/s<seed>/encoder.pt` and refuses it unless it reproduces its recorded validation BCE (tolerance 1e-4) |
| NoHistory | `mappo_cmd.HistoryBank(h_zero=True)`: h = 0 | `run_d1.load_encoder("NoHistory")` returns no model |
| Validation-best encoder checkpointing | `variants.train_variant`: AdamW, validation BCE every 64 updates, best state kept, patience 16 checks (reset only by improvements above `MIN_DELTA`) | `camlds_encoder/out/budget.json`: patience chosen on validation pilots from {16, 32, 64} (16 is within 0.001 of the best); 960 committed `result.json` records (3 encoders x 32 folds x 10 seeds) |
| Resumable multi-seed runner | `run_d1.main` (skips finished cells, `MANIFEST.json` identity check, `RUNNING.lock`) | Read in full |
| Reference policies and validity gate | `Temarl_Test_v1_L1/baselines_cmd.py`, `camlds_real_full_arch/gate_d1.py` (`TransitionPlanner`), `evaluate_d1.fit_static_fixed` | Read in full; `gate_d1` asserts that the baselines use the D1.0 environment class |
| Statistics | `camlds_real_full_arch/evaluate_d1.py` (`bootstrap_ci`, `wilcoxon_p`, `holm`, `contrast`, `per_run`) | Read in full; unit = attack run |
| Adapted-baseline interface | `deception_comparison/track_a_our_env/common.py` (`load_world`, `evaluate`, `summary`), `deception_comparison/d1_2/run_d12.py` (`config`, `specs`, `world_folds`) | Used by the Hawkeyes, DRD-PPO, ASD-TGXAI, Lin and D3O adapters |
| **Gated fusion** | `GatedFusionTrunk` in `Temarl_Test_v1_L1/thesis_system/temarl_v2/policy.py` (and seven identical copies) | The class source is byte-identical in all 8 copies. It last ran through the actor of `TRR_WORKS/thesis_version_2310_markov_useful/mappo.py` (2026-10-08) and `temarl_marl/mappo.py` (v7, `33782b15`) |

## 2. What was missing or broken

1. **Gated fusion was not in the executed actor of D1.0, CL-D1.0 or D1.1.** `mappo_cmd.Actor` is
   `LayerNorm -> MLP` on `cat([local, h])` (plain concatenation). `git log -S GatedFusionTrunk` on both
   `mappo_cmd.py` files finds no commit: the gate was never in the command-level trainer.
2. **Two of the eight requested arms were never run.** D1.0 `PHASES` contains allpos and NoHistory under MAPPO
   and IPPO, but LSTM and GRU **under MAPPO only**. LSTM + IPPO and GRU + IPPO do not exist in any world.
3. **No step-level traces.** D1.0 keeps one `episode_stats` row per test episode. Placement metrics (coverage,
   change rate, reallocation, response time, anticipatory share) and counterfactual controls cannot be computed
   from these rows.
4. **No learning diagnostics.** `mappo_cmd.train` records validation E1/depth/protected at 10 points only:
   no entropy, value or policy loss, explained variance, gradient norms or action distributions.
5. **No resumable state inside a cell.** A cell restarts from zero if interrupted (only finished cells are
   skipped).
6. **Checkpoint rule differs from the requested one.** D1.0 keeps the highest validation E1 (first maximum
   wins); it does not break ties by validation P1.
7. **Encoder checkpoints are not on this PC.** All 960 `encoder.pt` files are gitignored and live on the GPU PC
   (0 found here). The committed records hold curves, best update, validation metrics and logit hashes, but
   **not the checkpoint hash**.
8. **The D1.0 validity gate used all runs, test runs included** (seed 300000; no learned agent). EEMARL's gate
   must be validation-only.

## 3. What was lost during earlier reconstruction

| Lost component | Where it last existed | When it was lost | Restored in EEMARL by |
|---|---|---|---|
| Gated fusion (GMU) in the actor | `thesis_version_2310_markov_useful/mappo.py` `Actor` (label-level environment) | Command-level rebuild `Temarl_Test_v1_L1`, 2026-10-09 (`096be4c5`): `mappo_cmd.Actor` was written as concatenation | Importing the unchanged `GatedFusionTrunk` and its last verified actor wiring (Section 4) |
| Gate statistics | Same actor returned `(logits, gate)` | Same rebuild | Gate statistics logged per evaluation step |

The rest of the label-level design (Markov attacker, 10-node world) was removed on purpose and is **not**
restored: the command-level replay environment is the frozen basis of every later result.

## 4. Implementations treated as authoritative

| Component | Authoritative source | Retained behaviour |
|---|---|---|
| Environment | `env_cmd.py` (D1.0, pinned) | Unchanged module; EEMARL subclasses it. With the new rules off, the subclass must reproduce D1.0 exactly (equivalence test) |
| Gated fusion | `GatedFusionTrunk` (Arevalo et al. 2017 GMU), imported by path, unchanged | `a = ReLU(LN(W_s s))`, `b = ReLU(LN(W_h h))`, `g = sigmoid(W_g [a, b, e, sighted])`, **`z = g * a + (1 - g) * b`**. So `g` weights the **current state** and `1 - g` weights **history** (the reverse of the example formula in the correction prompt; kept as the project's verified version, not re-invented). `e` = constant 0.5 (no confidence input, as in the last verified actor's default), `sighted` = the agent's own "attacker is in my zone" flag. Gate bias 2.0 (initial g ≈ 0.88, state-leaning) |
| Gated actor | `TRR_WORKS/thesis_version_2310_markov_useful/mappo.py::Actor` (= `temarl_marl/mappo.py::Actor`) | Trunk + head `Linear(64, 64) -> ReLU -> Linear(64, 6)`, orthogonal gains sqrt(2) and 0.01 |
| PPO update, critic, value normalisation, GAE, history bank | `mappo_cmd.py` (D1.0) | Imported unchanged: `Critic`, `ValueNorm`, `compute_gae`, `clipped_policy_loss`, `HistoryBank`, `Episodes`, `critic_dim`, `critic_input`, `HP` |
| Encoders | Protocol 1.2 checkpoints (`camlds_encoder/out/variants/...`) | Loaded unchanged and accepted only if they reproduce their recorded validation BCE. Missing ones are trained with the same `train_variant` rule |
| Patience rule | `budget.json`: 16 checks x 64 updates | Already chosen on validation from {16, 32, 64}; no new sensitivity needed (see 5.4) |
| Reference policies | `baselines_cmd.py`, `gate_d1.TransitionPlanner` | Imported unchanged |
| Statistics | `evaluate_d1.py` | Imported unchanged (bootstrap 10,000, seed 20261103; Wilcoxon; Holm) |

## 5. Unavoidable assumptions (each is declared again in PROTOCOL.md or ENVIRONMENT_SPEC.md)

1. **Environment rules.** The "complex environment" adds defender rules only; the recorded attacks, labels,
   positions, folds and command order are unchanged. Added rules (all declared before any run, no tuning):
   - typed lure destinations: a credential or file lure leads only to another zone holding a network-resource or
     environment decoy (the high-interaction types; DRD-PPO's "fake honeypots point to real-looking honeypots");
   - dead-end exposure probability 0.4 (2 x beta) instead of beta = 0.2;
   - chain bonus +1 when a lured command is engaged in the partner zone;
   - shared deployment cost per active decoy per step: 0.5 high interaction, 0.1 low interaction (DRD-PPO
     Table 2, the same type split as the adapted DRD-PPO).
2. **K = 2 semantics preserved.** D1.0's soft capacity rule is kept: decoys are never masked; if more than K are
   active, every decoy's engagement probability is multiplied by K / n. The hard rule ("all fail") proposed
   earlier is a declared switch only, never the primary setting, because the correction prompt requires the
   exact K = 2 semantics.
3. **Several attackers at once (option M1) is excluded:** interleaving recorded runs would create attack
   episodes that were never recorded. A hard team budget of decoy-steps (part of M3) is not used: no source
   gives its size, and agents would need a new observation. The per-step cost carries the shared-budget pressure.
4. **Patience.** The authoritative rule exists (16), so the {16, 32, 64} sensitivity is not repeated; it was
   already run on validation pilots (`budget.json`). The update caps differ (9,152 Transformer; 18,304 GRU/LSTM),
   but **none of the 960 trainings reached its cap and none passed 9,152 updates** (maximum 8,576 / 5,760 /
   5,504): every encoder stopped under the same patience rule, so all had the same opportunity in practice.
5. **RL budget.** D1.0's convention `n_updates = floor(2,000,000 / (64 x 64)) = 488` gives **1,998,848**
   environment steps per cell; EEMARL keeps it (documented, identical for every arm).
6. **IPPO parameter sharing.** As in D1.0 (and de Witt et al. 2020), the 4 agents share one actor and one critic
   network; IPPO's critic input is the agent's own local observation + h (no global state). Agent identity enters
   through the local one-hot.
7. **The CAM-LDS test runs were opened before** (D1.0 on 2026-11-22; encoder Stage 1 on 2026-11-10). EEMARL v.1
   is designed after those results, so every EEMARL test result is post-hoc with respect to the dataset. EEMARL's
   own test outputs are still sealed until `open-test`, after METRIC_SPEC.md is frozen.
8. **Encoder prediction test numbers** (Table 1) come from the already opened Stage 1 file
   (`camlds_encoder/out_test/STAGE1_RESULTS.json`); the prediction test is not scored again.
9. **Scope.** The user asked for CAM-LDS. The code takes the world's environment module as a parameter, but
   v1 runs CAM-LDS only; CasinoLimit (Table 3) is listed in BLOCKERS.md.

## 6. Requirement IDs

Every requirement of the correction prompt has an ID (R1-R14 by section, e.g. R2.T3 = fusion test 3) in
[REQUIREMENTS_TRACEABILITY.md](REQUIREMENTS_TRACEABILITY.md), with its file/function, test and output artefact.
