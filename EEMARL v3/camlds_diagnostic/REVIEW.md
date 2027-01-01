# Implementation review

## PC1 CUDA smoke correction

The first PC1 launch passed 20 selftests but stopped in smoke before protocol encoder fitting or scientific training. Initial actor verification compared a CUDA tensor with the CPU checkpoint loaded by `checked_load`. Exact comparison now moves both tensors to CPU, with no tolerance or skipped check. A smoke-only launch may archive its previous manifest/check metadata and rerun corrected code; existing cell, encoder or audit output prevents this migration. Regression checks cover exact comparison and metadata preservation/refusal. Local CPU checks cannot certify the CUDA stack; the PC1 device smoke remains required.

Scope: environment-development diagnostics, not thesis confirmation. Only this new folder was changed.

## Decisions after inspecting the existing code

- The old role-network IPPO shared learned parameters. This implementation uses four independent actors, critics, optimizers, value normalizers and shuffle generators; direct update-isolation tests pass.
- The old actor observation omitted explicit ACK feedback. Both learners now receive the same own-endpoint ACK/service feedback. Their policy trunk is the v1 GMU with a small, identical endpoint head. IPPO receives no global critic state or CF credit. Endpoint request/ACK messages remain declared local observations, so this is not a no-communication experiment.
- Keep the current ACK/reservation physics and K=2. Do not adopt the service-aware collector rule that regressed in the last audit. Parent and adapted world trajectories agree exactly under identical actions.
- All seven scenarios and 34 recorded runs are included. Single-run S4/S5/S7 cannot support disjoint within-scenario training and evaluation. Seven explicit scenario-holdout splits solve the coverage requirement without putting evaluation runs in training. Prediction shift and environment limitations must be distinguished.
- New split identities require matching encoder artifacts. The pipeline prepares 63 protocol encoders and exports their weights/records. It does not silently load an encoder trained on a focal evaluation run.
- Focal attack metrics are separate from companion outcomes. Shared bundle cost and joint protection are explicitly labeled. S4 has no P1-eligible target under the inherited goal mapping; it is reported as NA.
- Rule superiority does not gate this diagnostic training. Initial, final and selected policies are all retained; selected policies must have received training. Additional CF simulator work and model capacities are recorded.

## Validation completed on the development PC

- 20 focused tests passed: all-scenario coverage and split exclusion; own/global information boundaries; future-command/goal/draw isolation; independent updates and statistics; NoHistory; matched initialization; terminal GAE; CF isolation; unchanged physics/K; all-scenario rule execution and cost accounting; focal metric arithmetic.
- Four integration/smoke tests passed on CPU: all eight combinations train/save/full-replay and report with corruption rejection; both learners resume exactly; Transformer/GRU/LSTM registry fitting and verified frozen loading; Windows process-worker imports and matched replay.
- The all-eight smoke test uses temporary two-update policies, not scientific results. Encoder registry smoke uses temporary two-update encoder fixtures, never accepted as protocol encoders.
- PowerShell parser and Git whitespace checks passed.
- CUDA and the full 168-cell study have not run here. The PC1 script runs device smoke before the expensive encoders and full study, then verifies all rule/report trajectories before pushing.

## Limits on interpretation

MAPPO+CF versus independent IPPO changes credit assignment, critic information and parameter sharing together. It cannot identify a central-critic-only advantage. This run trains from scratch; a failure may indicate an initialization or learning-budget problem, not impossibility of coordination. All attacks have prior development exposure. Repeated draws and seeds do not create new independent attacks. Frozen labels, target mapping, synthetic routing, cost and exposure assumptions remain visible limitations. Sensitivity replays use the same selected weights; they are not retraining ablations.
