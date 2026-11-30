# TEMARL inside CAGE Challenge 4 (Idea 03; draft)

**Status: DRAFT, 2026-11-29. Not frozen. The published evaluation seeds (CybORG 0-9) are blocked in the code.**

Their side, unchanged: CybORG CC4 at commit 8c3c50c (`reproductions/cage4/external/cage-challenge-4`),
the released policies of H-MARL (Expert, Meta, Decentralized; `reproductions/hmarl/`) and of team
cybermonic and team punch (`reproductions/cage4/`), with their reproduced scores on CybORG seeds 0-9 x
100 episodes x 500 steps. TEMARL is the adapted side.

Environment: the CAGE 4 reproduction's venv (Python 3.11.9, torch 2.2.0 CPU, numpy 1.26.4), unchanged.

## Decisions (recommended choice; each needs the user's approval before the freeze)

| # | Gap | Recommended choice | Why |
|---|---|---|---|
| CG1 | Wrapper | CC4's own `BlueFlatWrapper`: 5 blue agents; agents 0-3 see 92 values and have 82 actions, agent 4 sees 210 and has 242; invalid actions masked | the organisers' standard interface; the released teams use wrappers built on it |
| CG2 | Agents and actors | MAPPO: one actor shared by agents 0-3 (with an agent id), one actor for agent 4 (different sizes); a centralised critic over all 5 observations and h's | TEMARL's parameter-shared actor and centralised critic, split only where the sizes differ |
| CG3 | What history means here | Each agent's own **past observations** (its detections of red activity), window 16, left-padded; h = the encoder state of the most recent past observation; the current observation goes to the actor directly | TEMARL's h is past-only attacker history; in CC4 a blue agent sees red only through its observations |
| CG4 | Encoder | TEMARL's Transformer recipe (64-D, 2 layers, 4 heads, feed-forward 128, dropout 0.1, sinusoidal positions, causal attention, allpos), a linear embedding of the 0/1 observation, BCE on the next observation. One encoder for agents 0-3, one for agent 4. Trained on episodes of a uniform random valid blue policy (CybORG seeds 2,000,000 + 10,000 x seed + i), validation episodes from seeds 100-101; Adam 1e-3, batch 256, up to 9,152 updates, patience 16 checks; frozen | TEMARL's encoder is trained on recorded attacker behaviour independent of the learned defender; a random defender gives behaviour not shaped by the policy being trained. Declared: the observations depend on blue's actions, so this data differs from what the trained policy sees |
| CG5 | Learner | D1.0's MAPPO settings: lr 5e-4, 10 epochs, clip 0.2, gamma 0.99, GAE 0.95, entropy 0.01, grad clip 10; 4 parallel episodes of 500 steps per update; actor and critic 2 x 64 tanh layers | TEMARL's learner, unchanged settings |
| CG6 | Reward and episode end | The step reward = the mean of the 5 blue rewards (the official score's unit); the 500-step end is treated as terminal | as scored; CC4 episodes are fixed-length |
| CG7 | Training budget | 2,000,000 environment steps per cell (TEMARL's D1.0 budget). **Declared:** the released policies were trained with their authors' (larger, partly unreported) budgets; a larger budget can be added as a dated sensitivity | equal to TEMARL's own studies; compute: about 40 ms per step on one core, about 22 h per cell |
| CG8 | Seeds and selection | Training episodes on CybORG seeds 1,000,000 + 100,000 x seed + k; checkpoint with the best mean validation score (seeds 100-104, 2 episodes each) at 10 evenly spaced points; 10 training seeds 0-9; arms TEMARL (h) and NoHistory (h = 0) | disjoint from the evaluation seeds; D1.0's selection rule |
| CG9 | Evaluation | The official loop of `reproductions/cage4/run.episode` (sum over steps of the mean blue reward, stopping before the step where all agents are done), greedy actions, CybORG seeds 0-9 x 100 episodes x 500 steps: the same episodes on which the released policies were scored. Blocked until the freeze | identical scoring and seeds to the reproduced numbers |
| CG10 | Outcomes | Primary: mean episode score (CC4 Table 3's metric). Secondary (needs H-MARL's metric wrapper, to be decided): clean hosts, recovery precision, red impact | CC4's own metric first |

## Known limits

- TEMARL here learns a full CC4 blue policy (analyse, remove, restore, decoys, traffic control), not
  only decoys: the comparison tests the framework (history + MAPPO), not the decoy-type choice.
- Budget asymmetry (CG7) is stated with every result.
- Compute is the largest of all comparisons; it runs on a GPU PC's CPUs, one cell per core.
