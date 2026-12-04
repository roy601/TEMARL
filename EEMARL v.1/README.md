# EEMARL v.1

Eight-arm CAM-LDS study of history-aware multi-agent decoy placement in a coordination environment:
Transformer `allpos`, LSTM, GRU and NoHistory, each with MAPPO and IPPO, all with gated fusion; seeds 0-9;
encoders selected by validation loss with patience; 2,000,000 environment steps per RL cell; step traces for every
evaluation; counterfactual placement controls; reference policies; every requested metric.

**Status (2026-12-05):** code, tests, smoke run and validation gate are done and pass. The full run has **not**
started; see [COMPLETION_REPORT.md](COMPLETION_REPORT.md) and [BLOCKERS.md](BLOCKERS.md).

## Documents

| File | Content |
|---|---|
| [PRE_IMPLEMENTATION_AUDIT.md](PRE_IMPLEMENTATION_AUDIT.md) | what existed, what was broken or lost, what is authoritative, assumptions |
| [SOURCE_MANIFEST.json](SOURCE_MANIFEST.json) | every borrowed file: path, commit, SHA-256, retained behaviour (`checks/build_manifest.py --check`) |
| [PROTOCOL.md](PROTOCOL.md) | arms, gate criteria, encoders, RL, counterfactuals, statistics, families F1-F6 |
| [ENVIRONMENT_SPEC.md](ENVIRONMENT_SPEC.md) | recorded vs derived vs simulated vs assumed parts of the environment |
| [METRIC_SPEC.md](METRIC_SPEC.md) | every formula and denominator |
| [REQUIREMENTS_TRACEABILITY.md](REQUIREMENTS_TRACEABILITY.md) | every requirement of the correction prompt -> code, test, artefact, status |
| [ADAPTATION_REGISTERS/](ADAPTATION_REGISTERS/) | paper baselines (status) and Table 9 (original-paper numbers, never ranked) |
| [BLOCKERS.md](BLOCKERS.md), [LIMITATIONS.md](LIMITATIONS.md), [COMPLETION_REPORT.md](COMPLETION_REPORT.md) | what remains, threats, evidence |

## Commands (from the repository root; every stage is resumable)

```text
python "EEMARL v.1/scripts/run_eemarl.py" audit                 # manifest, frozen D1.0 files, fold disjointness
python "EEMARL v.1/scripts/run_eemarl.py" test                  # all unit tests (81)
python "EEMARL v.1/scripts/run_eemarl.py" smoke                 # tiny end-to-end run, validation data only (~15 s)
python "EEMARL v.1/scripts/run_eemarl.py" gate --workers 10     # validation-only environment gate (done: PASS)
python "EEMARL v.1/scripts/run_eemarl.py" freeze --approved-on YYYY-MM-DD   # the user's decision (B1)
python "EEMARL v.1/scripts/run_eemarl.py" encoders --workers 8  # adopt the 960 protocol 1.2 encoders (PC 2)
python "EEMARL v.1/scripts/run_eemarl.py" rl --workers 8 [--device cuda] [--arms ...] [--folds ...] [--seeds ...]
python "EEMARL v.1/scripts/run_eemarl.py" counterfactual --workers 8
python "EEMARL v.1/scripts/run_eemarl.py" references --workers 8
python "EEMARL v.1/scripts/run_eemarl.py" report                # validation-level tables and counts (no test number)
python "EEMARL v.1/scripts/run_eemarl.py" open-test             # ONCE, after everything above is complete
python "EEMARL v.1/scripts/run_eemarl.py" all --workers 8       # audit, test, gate, encoders, rl, counterfactual,
                                                                # references, report (after freeze)
```

Repository folders EEMARL reads (enough for a sparse checkout; verified by a clean clone on 2026-12-05):
`EEMARL v.1`, `camlds_real`, `camlds_real_full_arch`, `camlds_encoder`, `Temarl_Test_v1_L1`, `idea01_kuwano`,
`TRR_WORKS`, `temarl_marl`, `deception_comparison` (the last three only for manifest hashes). Python packages:
numpy, scipy, torch.

The RL, counterfactual, reference and test-opening stages refuse to run unless FREEZE.json matches the frozen
files; RL also refuses unless the gate passed. A finished cell is skipped on restart; an interrupted cell resumes
from its last validation point, bit-identically (tested).

## Outputs

| Path | Content | In git |
|---|---|---|
| `results/gate/GATE.json`, `fixed_joints.json` | gate criteria, per-fold references, best fixed joints (training runs) | yes |
| `results/encoders/<arch>/<fold>/s<seed>/encoder_record.json` | encoder curve, best update and epoch, stopping reason, validation metrics, checkpoint SHA-256 | yes |
| `results/cells/<arm>/<fold>/s<seed>/result.json`, `architecture.json` | budget, curve, checkpoint, diagnostics, runtime identity, hashes | yes |
| `.../traces/*.npz`, `actor.pt`, `resume/` | step traces, weights, resume state | no (hashes in result.json) |
| `.../sealed_test.json`, `sealed_counterfactual_test.json` | sealed test summaries (read only by `open-test`, which runs where the traces are) | no (SHA-256 in result.json) |
| `results/references/<fold>/s<seed>/` | reference policies on the same episodes | records yes, traces no |
| `results/VALIDATION_REPORT.md` | Table 1, gate, learning diagnostics, completion counts | yes |
| `results/OPENED/TEST_REPORT.md` | Tables 2-8 after the single opening | yes |
