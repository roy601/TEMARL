# EEMARL fixed-honeypot response revision
The folder name remains EEMARL v.1 by request; runtime version is **2.0-response**. Four honeypots are permanent. Agents select one of six abstract response classes per step (`ordinary`, `low_network`, `high_environment`, `lure_credential`, `lure_file`, `high_persona`; ENVIRONMENT_SPEC.md), not locations. Old results/ files are historical placement artifacts and are never read by this revision; new outputs use results_response/ and FREEZE_RESPONSE.json.

Eight arms: allpos, LSTM, GRU, NoHistory x MAPPO/IPPO, plus a capacity-matched concat diagnostic. Shared actor parameters in both learners; MAPPO critic sees global state, parameter-sharing IPPO critic sees local observations. History encoders remain frozen during RL. Outcomes are simulation results using recorded CAM-LDS attack sequences.

From repository root:
```powershell
python "EEMARL v.1/scripts/run_eemarl.py" audit
python "EEMARL v.1/scripts/run_eemarl.py" test
python "EEMARL v.1/scripts/run_eemarl.py" smoke
python "EEMARL v.1/scripts/run_eemarl.py" repeat-check
python "EEMARL v.1/scripts/run_eemarl.py" gate --workers 8
```
After reviewing gate and protocol, freeze with the actual approval date. Then use encoders (adopt existing checkpoints), rl, counterfactual, references, report, and finally open-test. The all command requires an existing freeze and does not open the test. --train-missing is an explicit new encoder training choice; old Stage 1 scores must not describe such new checkpoints.

Tests: 98 (2026-12-06). Every job runs with one torch thread and records its software; run all cells on one machine type, after `repeat-check` passes there. Response classes are abstract by protocol decision. Comparators: COMPARATORS.md (specified, not implemented). See DESIGN_DELTA.md for what changed from v1, COMPLETION_REPORT.md for evidence, and BLOCKERS.md before a full run. No full training is implied by unit or smoke tests. The new response rules are assumptions, not observed effects of shell changes.
