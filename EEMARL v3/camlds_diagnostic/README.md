# All-scenario CAM-LDS diagnostic study

This study is for improving the 29-node environment. It is **not final thesis confirmation** and does not promise that coordination, MAPPO or CF will win. Rule-audit outcomes never block diagnostic training. Old studies, results and gate margins are unchanged.

## Coverage and scope

All seven recorded CAM-LDS scenarios, 34 runs, are evaluated as focal attacks. Seven new splits `DIAG_S1` through `DIAG_S7` each exclude the entire focal scenario from training. Three other-scenario runs are reserved for encoder validation and policy checkpoint selection; all remaining runs train the encoder and policies. The complete manifest lists every run and split.

S4, S5 and S7 each have only one run, so a disjoint within-scenario train/evaluation split is impossible. These are scenario-holdout diagnostics, not a replication of the old three-fold audit. Attacks have been examined before: “held out from this cell's training” does not mean previously unseen by the researchers. Recorded technique labels are assumed available perfectly. S4 retains the original unavailable-target-zone-to-entry mapping. Neither native Admin-zone coverage nor attack adaptation is fabricated.

Each focal run is paired with each of three reserved validation companions and two random draws; both streams start at tick zero. Every focal run is guaranteed coverage, including single-run scenarios. The companion is never a training run for that cell. Selection uses pairs of validation runs and a different draw namespace. Report episodes are never used for encoder fitting, training or checkpoint selection.

Main tables use **focal-stream E1/P1/depth/exposure**. Cost/bundle, cost/engaged and joint protection measure both streams; shared costs cannot be attributed uniquely to one attack. Bundle metrics are also saved. Overall tables macro-average equally across seven scenarios and three seeds. No eligible targets => P1 `NA`, never zero. Singleton scenarios and repeated draws are not independent attack populations.

## Eight combinations

Transformer / GRU / LSTM / NoHistory, each with:

- **MAPPO + one-step CF**: v1 GMU actor and shared central critic. Critic input includes privileged current simulator state and the complete corresponding local actor input. No future commands or future random draws are passed as features. CF branches replay the current tick, with one agent ordinary, from the identical state and command-indexed draws. The actor advantage uses reward plus bootstrapped-value differences. Same team-return targets train the critic.
- **Fully independent IPPO**: four separate v1 GMU actors, four local critics, four actor optimizers, four critic optimizers, four value normalizers and four shuffle RNGs. Each PPO minibatch and advantage normalization uses only that agent's rollout samples. No centralized value, shared learned parameters, shared optimizer statistics, CF credit, cross-agent attention, or peer technique-history payload.

Both actors see their own zone's last observed labels/history, own executed response/engagement, own trap/collector occupancy, clock, local incoming service-request type and endpoint ACK/reservation/preparation feedback. Endpoint messages are **explicit shared-environment observations**, not a claim that IPPO has no communication channel whatsoever. IPPO independence here means independent learners with local endpoint observations. Neither actor sees another zone's labels, global exposure/target state, or future commands. Team reward is identical and used only in training. NoHistory removes encoder/history embeddings, not the last observed local labels or operational feedback.

The v1 GMU remains intact; a zero-initialized linear endpoint head adds seven local service fields to all actors. Initial actor weights are matched across arms and copied into independent IPPO storage. Frozen encoder weights may be reused across agents, but each history is processed separately and no policy gradient reaches the encoder. MAPPO has shared weights; IPPO has four independent copies, so total learned capacity differs and is reported. These eight combinations compare complete systems: they cannot isolate central-critic benefit from CF or parameter sharing. A later factorial ablation would be needed for that.

## Environment and learning budget

Use the ACK/reservation world, physical topology/transport and original collection-service capability, with **K=2**, original costs, exposure model, goal-loss penalty and depth reward. Service-aware sender-profile selection is not enabled because its latest audit regressed. Reservations are enforced by the environment and can rewrite proposed actions; PPO scores sampled/proposed actions. No hidden protocol teacher controls learned policies.

Three seeds (10–12), seven splits, eight combinations = **168 cells**. Each trains from matched random initialization for 128 updates × 16 environments × 64 ticks = **131,072 on-policy ticks**. Main ticks, streams, seeds, cost, reward and v1 PPO hyperparameters match. MAPPO+CF additionally executes 524,288 one-tick simulator branches per cell; this extra simulator work is reported, not called equal total compute. Actual processed commands and training-run sampling counts are saved.

This is deliberately a from-scratch learning diagnostic, not an extension of the previous BC starts. A poor run can reveal a learning/initialization bottleneck and cannot establish that the environment is unsolvable. Learning curves and final policies are essential, not just selected checkpoints.

Select every 16 updates: highest validation E1 among trained checkpoints, P1 as tie-break, earliest exact tie. Update zero is an explicit untrained control. Save and report initial, final and selected weights/results separately. Do not change selection after viewing results within the same output folder.

## Encoders and recoverability

New splits require **63 matching frozen encoders** (7 × 3 architectures × 3 seeds). Existing matching records resume/reuse; arbitrary old-fold checkpoints are not substituted. Missing encoders train under the unchanged v1 protocol 1.2 validation-BCE early-stop rules, with train/validation data only. Models are hash checked and BCE checked by the registry. Encoder fitting is shared between the two learners, not repeated for each arm.

Registry artifacts live under `EEMARL v.1/results_standalone/camlds_diagnostic_encoders/`. Exact encoder weights, training records and registry records are exported into this study's `results/encoders/` for the automatic push. The encoder stage can restore these exports to the expected registry paths without overwriting different local files.

Cells retain local `resume.pt` snapshots every eight updates including optimizer/environment/RNG state. Interrupted cells resume on the same device/software stack; finished cells are verified before skipping. Resume files are not pushed. Initial/final/selected policy and critic weights, value-normalization state, all report traces, manifest, encoder artifacts, summaries and replay proof are pushed after verification. The push stages only verified study artifacts, not unrelated work or virtual environments.

## Tests and diagnosis

One PC1 command runs selftests, split preflight, all-eight-arm CPU/CUDA smoke, encoder preparation, matched rule controls, 168 training cells, full step-by-step replay and reports. The device smoke runs before expensive encoder fitting. Unit tests check local/global isolation, independent updates/statistics, future/draw independence, NoHistory, GAE terminal handling, CF branch isolation, budgets, coverage, resume equivalence, corruption rejection and exact parent-world physics. Smoke outputs are temporary, never mixed with study results.

Rule controls: fixed low_network, fixed lure_file, local greedy, ACK protocol and no-handoffs protocol on exactly the report bundles. The same selected policies are additionally evaluated with handoffs off, endpoint packets off, halved failed-response exposure and slower transport. These are paired **evaluation sensitivities**, not training ablations.

`SUMMARY.md` gives all combinations/scenarios, initial/final/selected rows and rule controls. `DIAGNOSIS.md` and `summary.json` include proposed/executed responses, training rewards, critic diagnostics, per-seed curves, disjoint cost accounting, first goal losses, exposure phase, collector response-limited failures and transport records. Current-command labels/draws used for retrospective scoring never enter an action. All-ready collector scores are not executable interventions or protection upper bounds. Preparation cost overlaps the five disjoint groups; do not add it twice.

Also record micro-F1 at threshold 0.3 on visited, observed, nonempty per-session local histories and count empty-history windows separately. This is an on-policy trajectory diagnostic including companion streams, not the encoder's fixed-dataset benchmark and not a fair standalone encoder ranking. Different policies visit different histories. Scenario-holdout encoding failure must not be confused with a coordination or environment failure.

Full replay regenerates every rule and policy report trajectory and initial/final/selected validation scores. It checks artifact hashes, source/config/data/encoder/stack identity, coverage, tick and CF counts. No summary is accepted without this verification. This does not claim every optimizer update has been independently retrained.

## PC1

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ".\EEMARL v3\camlds_diagnostic\Run-PC1.ps1" -Workers 4 -Device cuda -PushResults
```

Use a separate checkout if another experiment is still training from this repository; do not pull changing code under a live process. No wall-clock estimate is asserted before measuring PC1's encoder/smoke/cell throughput.
