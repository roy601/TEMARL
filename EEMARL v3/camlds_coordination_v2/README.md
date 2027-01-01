# camlds_coordination_v2

Exploratory development version after the all-scenario CAM-LDS diagnostic (`7de818e22`). It does three things:

1. It re-verifies the saved diagnostic and its two review documents.
2. It corrects the role-network world where a bug was confirmed.
3. It asks, without training, whether any deployable coordinated behaviour is worth learning.

**Status:** **Stopped at the Stage 3 gate** ([results/stage3/STOP.json](results/stage3/STOP.json)). No learning pilot and no
12-combination run were built ([MANIFEST_12.json](MANIFEST_12.json) is blocked).

All results here are development evidence from the development PC (CPU, rules only). The PC 1 replication is ready for validation.

Read [FINDINGS.md](FINDINGS.md) first.

## Files

| File | Role |
|---|---|
| [FINDINGS.md](FINDINGS.md) | Stage 1 findings table, Stage 2 corrections, Stage 3 gate result and exact blocker, decision |
| [CHECKLIST.md](CHECKLIST.md) | the reviewed checklist with the status of every item |
| [DESIGN_AND_PAPER_MAPPING.md](DESIGN_AND_PAPER_MAPPING.md) | updated design/paper mapping with verification labels |
| [config.json](config.json) | declared worlds, rule lists and the gate (plus revision 1, recorded) |
| [world_v2.py](world_v2.py) | the world: the parent `step()` regenerated with three flags; defaults are bit-identical to the parent |
| [rules_v2.py](rules_v2.py) | local controls, corrected coordinated rules, parent protocol; actor-visible information only |
| [verify_baseline.py](verify_baseline.py) | Stage 1 claim check against the saved artifacts |
| [ledger.py](ledger.py) | independent per-tick reward ledger |
| [audit_v2.py](audit_v2.py), [report_v2.py](report_v2.py) | Stage 3 audit and its Markdown report |
| [test_world_v2.py](test_world_v2.py) | 13 fixtures and regression tests |
| [pc1_check.py](pc1_check.py), [Run-PC1.ps1](Run-PC1.ps1) | PC 1 replication and verified push of its record |
| [CHANGELOG.json](CHANGELOG.json) | parent file hashes, declared changes, file hashes |
| [MANIFEST_12.json](MANIFEST_12.json) | design of the 12-combination run (4 inputs × plain MAPPO / MAPPO+CF / independent IPPO); blocked |
| [reviewed_documents/](reviewed_documents/) | verbatim copies of the two reviewed documents |

The parent folders (`camlds_diagnostic`, `role_network_ack`, `role_network_full`) are imported read-only and were not edited.

## Results on the development PC (2027-01-01)

| Check | Result | Report |
|---|---|---|
| Claim check | 89/89 claims agree | [VERIFY_CLAIMS.md](results/stage1/VERIFY_CLAIMS.md) |
| Reward ledger | 17,748 episodes reconciled tick by tick | [LEDGER.md](results/stage1/LEDGER.md) |
| Tests | 13/13 pass | [tests_dev.txt](results/tests_dev.txt) |
| Stage 3 audit | 124,848 episodes; gate **FAIL**; global digest `aeba6d47…128fea` | [AUDIT.md](results/stage3/AUDIT.md) |

## Run

Development PC:

```powershell
cd "EEMARL v3\camlds_coordination_v2"
python -m unittest test_world_v2 -v
python verify_baseline.py ; python ledger.py ; python audit_v2.py ; python report_v2.py
```

PC 1 replication (CPU; about 5 minutes). It writes `results\pc1`, requires identical digests, and pushes only that record after every check passes:

```powershell
cd C:\Users\user5\TEMARL; git pull --no-rebase --no-edit; powershell -ExecutionPolicy Bypass -File "EEMARL v3\camlds_coordination_v2\Run-PC1.ps1" -Workers 20 -PushResults
```

## Identity

- Parent commit: `7de818e22`.
- Code hash (`python pc1_check.py codehash`): `1d8c9869…163b4f`. It covers this version's code, config and PS1, plus the parent world and common files.
