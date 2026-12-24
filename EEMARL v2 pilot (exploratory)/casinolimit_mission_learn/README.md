# Learned zone policies on CasinoLimit mission v1.1

**Status (2026-12-25):** development code. 12 unit tests and `check` pass. The full run (150 cells) and the held-out evaluation have not been run.

## Question

In the mission v1.1 environment ([../casinolimit_mission_v1_1/](../casinolimit_mission_v1_1/), pinned by hash), we ask how much each of three things changes protection (P1), engagement (E1), depth and cost/engaged:

- the critic: local (IPPO) or central (MAPPO);
- the credit rule: team GAE or counterfactual (CF);
- messages: comm or silent.

## Arms

All arms have four zone agents. Each agent has its own actor and its own critic, with no parameter sharing. An actor sees only its zone's local, past observation (63 + 4 features).

| Arm | Critic | Credit | Messages |
|---|---|---|---|
| IPPO_silent | local | GAE | no |
| IPPO_comm | local | GAE | yes |
| MAPPO_comm | central | GAE | yes |
| IPPO_CF_comm | local | CF | yes |
| MAPPO_CF_comm | central | CF | yes |
| MAPPO_CF_silent | central | CF | no |

**Central critic.** Its input is all four local feature vectors plus privileged stream state, used only during training. The stream state covers: active, in decoy, contained, burned, hardened, decoy time, progress, eligible, before target, next command on target.

**CF credit.** The agent's credit is

C = [Σ_{k<n} γ^k r_{t+k} + γ^n V_i(s_{t+n})] − [the same along the branch where agent i answered null and stayed silent at t].

- The branch is replayed for n = 8 ticks from an exact copy of the environment, or fewer if the attack or the batch ends first.
- Every other action, in both branches, is drawn from the same uniform by inverse CDF. So identical states give identical actions.
- C = 0 when the agent already chose null and sent nothing.

## Protocol (declared in `ml_core.HP`)

- **Initialisation.** Behaviour cloning of the coordinated_messages rule, the same teacher for every arm: 400 training episodes, 30 epochs.
  - Silent arms clone only its responses. Their requests are never delivered.
- **Value warm-up.** 10 batches.
- **PPO.** 200 updates × (128 ticks × 16 bundles), lr 1e-4, entropy 0, clip 0.2, 4 epochs × 4 minibatches.
- **Reward.**
  - +1 per engaged command;
  - +1 per new technique;
  - −5 per exposure;
  - −10 per breach;
  - minus actual cost.
- **Training data.** Bundles of 3 training attackers of the fold.
- **Checkpoints.** Validation (the rule audit's 36 bundles per fold) is evaluated every 10 updates.
  - The **final** policy is the primary.
  - The **validation-selected** checkpoint is reported too. It is optimistic, because selection uses the same data. The clone itself is never selected.
- **Cells.** 6 arms × 5 folds (CL1–CL5) × 5 seeds (10–14) = 150.
- **Held-out.** Each fold's test attackers, in 36 bundles built the same way. They are evaluated only by `open --confirm-open OPEN-CL-MISSION`, together with the rules on the same bundles.

## Development findings that set the protocol

All from CL1/CL3 validation attackers, 100-update tests, 2026-12-24/25.

| Test | Result |
|---|---|
| From scratch (no cloning) | No arm learns containment: P1 ≈ 0, E1 ≈ 14. Holds with breach −30 or hardening +10/+20 |
| Cloning | Reproduces the teacher: P1 0.317 (CL1), 0.40 (CL3); response accuracy 0.9996 |
| Silent arms after cloning | P1 0 |
| Entropy 0.01 or lr 3e-4 | Break the cloned protocol |
| PPO with GAE (lr 1e-4 or 3e-5, entropy 0) | Stays near the clone; never above it |
| One-tick CF | Collapses to P1 0. The train return first rises while P1 falls: a message or a receiver's preparation pays one tick later, so a one-tick branch sees only its cost. Giving messages GAE credit only slowed the collapse |
| 8-tick CF | MAPPO_CF stays near the clone (0.21–0.32 CL1, 0.29–0.36 CL3); IPPO_CF (local critic) still collapses |

Notes:

- **From-scratch result.** It is the main limitation: what the learners do is fine-tune a hand-written protocol, not discover it.
- **Teacher's training reward.** The coordinated rule earns 31.2 per episode against best_fixed's 15.7, so the declared reward ranks protection correctly at policy level.

## Commands

From this folder:

```
python ml_run.py check                    # unit tests + tiny cells
python ml_run.py train --workers 12       # 150 cells, resumable
python ml_run.py summary                  # results/DEV_SUMMARY.md (validation, development)
python ml_run.py open --confirm-open OPEN-CL-MISSION   # only on the study owner's word
```

On PC 1: `.\Run-Learn.ps1 -Workers 12` (check, train, summary), and later `.\Run-Learn.ps1 -Open`.

## Allowed claims

- Validation tables are development results.
- Held-out tables measure fresh attackers of previously analysed folds. They are not a generalisation claim.
- The mission's objective is synthetic, and full emulation and hardening are assumptions. These must be stated with every P1.
- A difference between MAPPO_CF_comm and IPPO_comm combines the critic and the credit rule. Use the two single-factor pairs to say which one matters.
