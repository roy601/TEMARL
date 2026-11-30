# TEMARL inside CADO's simulator (Idea 03; draft)

**Status: DRAFT, 2026-11-29; revised 2026-11-30 after an independent code review (CB2, CB5a). Not
frozen. CADO's evaluation seeds (0-29) are blocked in the code.**

CADO's side is the authors' Supplement S1 (`reproductions/cado/external/s1/code/run_experiments.py`,
reproduced 208/208), loaded unchanged: episodes (`generate_episode`), rewards and metrics
(`score_event`, `evaluate_episode`), and its four policies (Static, Adaptive, Consensus, CADO).
TEMARL is the adapted side. This compares TEMARL with CADO on **CADO's** task and metrics.

Environment: this folder's `venv` (Python 3.13.5; CADO's pins numpy 2.1.3, pandas 2.2.3, scipy 1.15.3,
matplotlib 3.10.0; plus torch 2.14.1 CPU). Not committed (`.gitignore`: `venv/`).

## Decisions (recommended choice; each needs the user's approval before the freeze)

| # | Gap | Recommended choice | Why |
|---|---|---|---|
| CB1 | One decision-maker | TEMARL runs as **one agent** (PPO = MAPPO with one agent); its multi-agent part is absent here | CADO's task has one orchestrator per alert stream. Stated as a limit of this comparison |
| CB2 | Observation | **Revised 2026-11-30 after the code review, before any freeze.** 10 alert fields: confidence, severity, criticality, capacity, completeness, and the 5 observed features. **Not** `stage` and **not** `risk`. **Never** the latent malicious flag, the ideal action or the random draws | In the simulator a benign alert always has stage 0 (0 of 28,506 benign vs 13,106 of 14,694 malicious alerts on seeds 100-129 have stage > 0), so stage reveals the label; and risk = 0.34 confidence + 0.27 severity + 0.22 criticality + 0.17 stage/3 (never clipped), so risk with the other fields gives stage back exactly (error 10^-15). CADO keeps `risk`, which its published rules use: **declared asymmetry in CADO's favour**. Earlier text claimed CADO's policies read `stage`; none does directly |
| CB3 | History encoder | TEMARL's Transformer recipe (64-D, 2 layers, 4 heads, feed-forward 128, dropout 0.1, sinusoidal positions, causal attention), with a linear embedding of the 10 alert fields instead of the label embedding; window 16 past alerts, left-padded; h = the most recent past alert's state. A padded position attends only to itself and is never attended by a real one | the same design as TEMARL's encoder; CADO alerts are continuous fields, not ATT&CK label sets |
| CB4 | Encoder training | Self-supervised, the allpos scheme: every position predicts the next alert's fields (MSE). Adam 1e-3, batch 256, up to 9,152 updates, checked every 143, patience 16 checks, best validation MSE kept (protocol 1.2's budget and rule). 1,200 training episodes from seeds 2,000,000 + 10,000 x seed + k; validation windows from seeds 100-129. Frozen afterwards | TEMARL's encoder is trained on next-step prediction, then frozen; here the target is observable, so no latent label is used |
| CB5 | Policy learning | PPO with D1.0's MAPPO settings: lr 5e-4, 10 epochs, clip 0.2, GAE 0.95, entropy 0.01, grad clip 10; 32 episodes (3,840 alerts) per update; actor and critic 2 x 64 tanh layers on [alert fields, h] | TEMARL's learner with one agent |
| CB5a | Discount | **gamma = 0** (revised 2026-11-30 after the code review; D1.0 uses 0.99) | CADO's episodes are generated in advance and no action changes a later alert or its reward, so each alert's return is its own reward. With 0.99 the critic's target depends on the steps left, which neither arm's critic sees equally (TEMARL partly through window padding), adding noise and an unequal baseline between arms |
| CB6 | Reward | CADO's `score_event` utility of each alert | CADO's own objective (its primary metric) |
| CB7 | Seeds and budget | Training episodes: seeds 1,000,000 + 100,000 x seed + k, scenario and attacker uniform; budget 2,000,000 alerts; the checkpoint with the best mean validation utility (seeds 100-129, all 12 scenario-attacker pairs) at 10 evenly spaced points; 10 training seeds 0-9; arms TEMARL (h) and NoHistory (h = 0) | disjoint from CADO's evaluation seeds 0-29; as D1.0's selection rule |
| CB8 | Evaluation | CADO's `evaluate_episode` on its Table 2 episodes (seeds 0-29 x 3 scenarios x 4 attackers), the policy name "TEMARL" routed to our agent; greedy action. Paired with CADO's four policies on the identical episodes. Out-of-distribution attacker (`slow_blend`) as a secondary block | CADO's metrics computed by CADO's code; blocked until the freeze |
| CB9 | Outcomes | Primary: defensive utility. Secondary: redirection precision, engagement rate, benign false redirect rate, unsafe action rate, normalised cost (Table 2's metrics) | CADO's own definitions |

## Known limits

- One agent: this comparison tests TEMARL's history encoder and learner, not its coordination.
- CADO's simulator is synthetic; its realism is not tested (CADO's own scope note).
- TEMARL learns from 2,000,000 simulated alerts; CADO's rules are hand-set. Reported as such.
- CADO's rules see `risk`; TEMARL does not (CB2). CADO's decision rule also contains a formula close to
  the simulator's own scoring (`internal_value` vs `score_event`), so CADO is near-optimal on its own
  benchmark by design: a TEMARL tie or loss here is a plausible, reportable outcome.
