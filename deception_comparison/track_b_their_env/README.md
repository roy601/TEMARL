# Track B: TEMARL inside the reproduced papers' own environments (Idea 03)

**Status: planned, 2026-11-29. Nothing coded or run.** Here the published method runs exactly as
reproduced, and TEMARL is the side that is adapted.

## cado_sim/: TEMARL in CADO's simulator

- **Their side, unchanged:** the authors' Supplement S1 simulator and scorer
  (`reproductions/cado/`, reproduced 208/208): 3 scenarios x 4 attackers x 30 seeds x 120 alerts;
  policies Static, Adaptive, Consensus, CADO; scoring by their `score_event`.
- **Our side:** a TEMARL defender that chooses CADO's 4 actions (observe, honeypoint, honeyproxy,
  honeytrace) per alert, from the history of past alerts through our history encoder, trained with
  PPO on simulator episodes outside the evaluation seeds.
- **Metrics:** CADO's own Table 2 metrics, from their code.
- **Decisions needed before any run:**
  - CADO has one decision-maker, so TEMARL runs as a single agent and its multi-agent part is absent;
  - how alerts become encoder input (CADO's 3 tactics mapped to ATT&CK tactics, plus its confidence,
    severity and stage fields);
  - the training seeds and budget;
  - whether the latent malicious flag stays hidden (it must: CADO's policies never see it).

## cage4/: TEMARL in CAGE Challenge 4 (against H-MARL and team cybermonic)

- **Their side, unchanged:** CybORG CC4 at commit 8c3c50c with the released policies of H-MARL
  (Expert, Meta, Decentralized) and team cybermonic, evaluated as reproduced
  (100 episodes x 500 steps x 10 seeds).
- **Our side:** TEMARL's MAPPO with the history encoder as CC4's 5 blue agents, the history built
  from each agent's past observations (red activity it detected).
- **Metrics:** CAGE 4's mean episode reward, and H-MARL's host metrics (clean hosts, recovery
  precision, red impact).
- **Decisions needed before any run:**
  - the training budget against the published methods' budgets;
  - the observation and action interface (CC4's full blue action set, decoys included);
  - which red agents are used in training vs evaluation;
  - the Python 3.10 / Ray 2.10 environment, already working on both PCs.
