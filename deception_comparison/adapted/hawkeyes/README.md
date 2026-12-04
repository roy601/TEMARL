# Hawkeyes adapted baseline in TEMARL's environment (CAM-LDS and CasinoLimit)

**Paper:** Hien Do Hoang et al., *Hawkeyes: an intelligent honeypot allocation strategy*, **Computer Networks
276 (2026) 111982**, DOI [`10.1016/j.comnet.2025.111982`](https://doi.org/10.1016/j.comnet.2025.111982).

This folder implements the paper's decision method, two honeypot agents trained with A2C, inside TEMARL's frozen
environment, on CAM-LDS (D1.0) and CasinoLimit (CL-D1.0). It is an **adapted baseline, not a reproduction**: our
replication (`reproductions/hawkeyes2025/`) matched 1 of the paper's 6 Table 3 results. TEMARL is **not
retrained**: its existing main cells (allpos, MAPPO) are the comparator; NoHistory/MAPPO is shown as a reference.

It replaces the draft `deception_comparison/track_a_our_env/hawkeyes/` (never run). Changes from that draft:
the target-zone shortcut is removed from the main arm, the state is limited to what TEMARL's agents see, the
paper's own reward (Eq. 11) replaces TEMARL's, and the same cell checks as the other adapted baselines are added.

**Every paper component, kept / borrowed / changed / not used, is in [ADAPTATION_REGISTER.md](ADAPTATION_REGISTER.md).**

## Why this baseline

Hawkeyes is the only published **multi-agent** deception method in our comparison. Like TEMARL it uses several
learning agents with a shared reward, but it has **no history encoder** and its goal is protection (P1). It
therefore tests whether TEMARL's gain comes from history rather than from being multi-agent.

## Two arms

| Arm | What it is | Information | Worlds | Role |
|---|---|---|---|---|
| **ungated** | The paper's MARL variant (Scenario 2) | Same as TEMARL's agents | CAM-LDS, CasinoLimit | **Main result** (tested) |
| gated | The paper's full HMARL with the gate of Eq. 5 | Also told the scenario's target zone (TEMARL is not) | CAM-LDS only | Side result, descriptive only |

The gated arm has a known weakness in our network: in 23 of 32 CAM-LDS folds the gate allows only one zone, so
the second honeypot stays idle (the pilot: idle on 100% of validation steps on fold 0). `idle_share` is recorded
in every cell.

## Implemented flow

```text
compromise flags of the four defended zones (what TEMARL's agents see of compromise)
                    |
                    v
 two A2C agents (2048-1024-512-64): each picks a zone and a decoy type (20 actions); different zones
 [gated arm only: the allowed zones come from Eq. 5's gate]
                    |
                    v
 unchanged environment; reward per command = +1 if trapped (engaged), -1 when the attacker reaches its
 objective                                           -> update after every episode (Monte-Carlo returns)
```

## Training and evaluation inside each cell

1. Train for TEMARL's budget: 2,000,000 environment steps (episodes = replayed training runs).
2. Evaluate the greedy policy on the fold's validation runs at ten evenly spaced points; keep the best by
   validation P1, then E1 (CAM-LDS) or by E1 (CasinoLimit); first maximum wins.
3. Run the matching test split once, save it in `sealed_test.json`, and hash it.

Cells per arm: CAM-LDS 32 folds x 10 seeds = 320; CasinoLimit 5 x 10 = 50 (ungated only). Finished cells are
skipped, so a run can be resumed.

## Development note (before any cell was run)

`checks/pilot.py`, fold 0, seed 0, **training and validation runs only** (no test data):

| Pilot | Validation E1 | Random K = 2 policy | Time for a full 2M-step cell, alone |
|---|---|---|---|
| CAM-LDS ungated, 100,000 steps | 6.15 (P1 0.0) | 1.4 | about 58 min |
| CasinoLimit ungated, 60,000 steps | 15.4 | 5.40 | about 36 min |
| CAM-LDS gated, 60,000 steps | 5.8 (P1 0.0), second honeypot idle 100% | 1.4 | about 37 min |

Both arms learn. To save time, action probabilities are cached until the weights change; a unit test shows the
training is bit-identical with and without the cache. No method setting was changed after the pilot.

## Run (CPU only, one thread per worker)

The networks are wide (2048 units) and the paper updates after every episode, so this is the slowest adapted
baseline. Estimate with 20 workers on PC 2 (refine with the first cells' printed minutes): **ungated about
1 to 1.5 days** (CAM-LDS about 16 rounds x 1.5-2 h; CasinoLimit about 3 rounds x 1 h); **gated about 1 more day**.
The two arms write to separate folders, so they can run on different PCs.

From the repository root, after `git pull --no-rebase --no-edit`:

```powershell
powershell -ExecutionPolicy Bypass -File deception_comparison\adapted\hawkeyes\Run-All.ps1 -Workers 20
powershell -ExecutionPolicy Bypass -File deception_comparison\adapted\hawkeyes\Run-All.ps1 -Workers 20 -Arm gated
```

or step by step:

```powershell
python -m unittest discover -s deception_comparison\adapted\hawkeyes\tests
python deception_comparison\adapted\hawkeyes\run_hawkeyes.py run --world camlds      --arm ungated --workers 20
python deception_comparison\adapted\hawkeyes\run_hawkeyes.py run --world casinolimit --arm ungated --workers 20
python deception_comparison\adapted\hawkeyes\run_hawkeyes.py compare --world camlds      --arm ungated
python deception_comparison\adapted\hawkeyes\run_hawkeyes.py compare --world casinolimit --arm ungated
python deception_comparison\adapted\hawkeyes\run_hawkeyes.py run --world camlds --arm gated --workers 20
python deception_comparison\adapted\hawkeyes\run_hawkeyes.py compare --world camlds --arm gated
```

**GPU option:** add `-Device cuda` (or `--device cuda`). The per-episode update of the wide networks may be much
faster on a GPU. Measure first, validation data only (about 2 minutes each):

```powershell
python deception_comparison\adapted\hawkeyes\checks\pilot.py . camlds ungated 20000 1 cpu
python deception_comparison\adapted\hawkeyes\checks\pilot.py . camlds ungated 20000 1 cuda
```

Use one device for all cells of an arm (each `result.json` records it). Fewer workers fit on one GPU (each
process holds its own CUDA memory); if workers die while loading PyTorch, lower `-Workers`.

Do not test the timing with a smaller `--env-steps`: that cell would be saved as finished and later refused by
`compare`.

Outputs: `results_v1.0/<world>/<arm>/cells/<fold>/s<seed>/` (`result.json`, `sealed_test.json`; `model.pt` stays
on the PC) and `results_v1.0/COMPARISON_<world>_<arm>.{txt,json}`. Push `results_v1.0/` afterwards.

## Honest scope

- This evaluates **Hawkeyes adapted to TEMARL's simulation**, not the paper's defence success rates.
- The paper's network, CVE-driven attackers and alert noise do not exist in the shared environment (register).
- Hawkeyes' agents see only compromise alerts; TEMARL's agents also see where the last command ran and its
  techniques in their own zone. That is the paper's design (its monitor reports compromise, not commands), kept
  as published.
- **Disclosure for any write-up:** TEMARL's test results were opened before this baseline was run (CAM-LDS
  2026-11-22, CasinoLimit 2026-12-01), so the comparison is post-hoc. Hawkeyes' settings come from the paper or
  TEMARL's protocol and are never chosen on test data.
