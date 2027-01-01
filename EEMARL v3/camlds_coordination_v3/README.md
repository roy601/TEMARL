# camlds_coordination_v3

Exploratory development on the CAM-LDS role-network world. It is **not** a held-out test and **not** a thesis
confirmation. It completes the work that was still missing after `c5afde87b` and `d68c84356`
([camlds_coordination_v2](../camlds_coordination_v2/README.md), which is kept unchanged as the baseline).

Parents (read-only imports, never edited): `camlds_coordination_v2` → `camlds_diagnostic` (`7de818e22`) →
`role_network_ack`.

## What this version adds

1. **Stale-at-birth ACK correction** (`ack_fresh`). A request its session can no longer use is cancelled with a logged
   reason before any acknowledgement. Only current and past information is used. The v2 lease cleanup is kept.
2. **Bounded multi-service collector** (`profiles`). A small catalogue of three service profiles. The deployment
   decision (the policy) is separate from request handling (the world). Same K=2, prices, reward and exposure, and the
   same actions for every policy. See [SERVICE_PROFILES.md](SERVICE_PROFILES.md).
3. **A new frozen audit** ([AUDIT_SPEC.json](AUDIT_SPEC.json), locked by [AUDIT_SPEC.lock.json](AUDIT_SPEC.lock.json)
   before any outcome of this version).
   - 7 scenarios, seeds 10–12, every report bundle: 296,820 episodes.
   - Local frontier with the same collector, coordinated rules, no-handoff and messages-off twins.
   - Coverage, timing and exposure sensitivities and a non-deployable bound.
   - The v2 gate margins are retained.
4. **Three learners** ([learners_v3.py](learners_v3.py)) with separate `central` and `cf` flags:
   - plain MAPPO (shared actor, central critic, team GAE, no CF branches);
   - MAPPO_CF (the same architecture, counterfactual advantage);
   - fully independent IPPO.
5. **A conditional pipeline** ([run_v3.py](run_v3.py), [Run-PC1.ps1](Run-PC1.ps1)):
   - order: tests → audit → full audit replay → gate → three-arm pilot only on PASS → full pilot replay → report;
   - the 12-combination experiment is not part of it.

## Files

| File | Purpose |
|---|---|
| [services.py](services.py) | request parser, profile catalogue, handler, taxonomy identity |
| [world_v3.py](world_v3.py) | world: v2 step with `[v3]` edits (`ack_fresh`, `profiles`, `profile_prep`) |
| [rules_v3.py](rules_v3.py) | local and coordinated rules; v2 rule names give v2 actions exactly |
| [instrument.py](instrument.py) | evaluation-only funnel, first-failure causes, reconciled reward components |
| [audit_v3.py](audit_v3.py) | frozen audit, full replay (`--verify`), gate, STOP.json |
| [learners_v3.py](learners_v3.py), [train_v3.py](train_v3.py) | learners; resumable pilot cells with full replay verification |
| [run_v3.py](run_v3.py) | pipeline stages, logs, cross-machine comparison |
| [report_v3.py](report_v3.py) | REPORT.md from verified files only |
| [test_v3.py](test_v3.py) | 32 mechanism, learner and pipeline tests |
| [Run-PC1.ps1](Run-PC1.ps1) | one PC 1 command, verification-controlled push |
| [FINDINGS.md](FINDINGS.md) | results and the four separate verdicts |
| [CHECKLIST.md](CHECKLIST.md), [DESIGN_AND_PAPER_MAPPING.md](DESIGN_AND_PAPER_MAPPING.md) | updated copies for v3 (the v2 files are unchanged) |
| `results/dev` | development-PC (CPU) tests, audit, replay, gate, report. The per-episode `hashes.json.gz` (11 MB) stays local; `digest.json` holds the per-condition digests that PC 1 is compared with |
| `results/pc1` | written by Run-PC1.ps1 on PC 1 (pending) |

## How to run

Development PC (CPU):

```text
python run_v3.py audit-all --root results/dev --workers 8
python -m unittest test_v3 -v            (about 50 s; V3_QUICK=1 for a shorter regression)
```

PC 1: one command, given in the hand-over message. It writes `results/pc1` and stops after a verified gate FAIL.
With `-PushResults` it pushes only verified files, and never resume checkpoints.

## Identity

| Item | Value |
|---|---|
| AUDIT_SPEC.json sha256 (LF-normalised) | `4ad17b0fed3bf9a7f2081abd67bddd4a427deb931a77cd829d227c35b33e06bd` |
| services.identity() | `4087e7d4f0907147257b8ce18ccdc8f79c82b2cd14b3a328529c21194124b230` |
| code identity (`python run_v3.py identity`) | recorded in `results/dev/audit/audit.json` (`code_identity`) |
| development audit global digest | recorded in `results/dev/audit/digest.json` |
