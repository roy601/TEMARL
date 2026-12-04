# DRD-PPO adaptation register (v1.0)

Every component of the paper (Li, Zhao & Wu, Sci. Rep. 15 (2025) 16830) is listed: kept, borrowed from
TEMARL, changed, or not used, with the reason. Section and equation numbers refer to the published article.
Paper details were read during our replication (`reproductions/li2025_drdppo/DECISIONS.md`).

## Decision method

| Paper component | Where in the paper | Implementation (v1.0) | Status and reason |
|---|---|---|---|
| Single centralised PPO agent deciding the whole deployment | Alg. 1, Sec. "DRD-PPO" | One PPO agent chooses all four zones' decoys at once | Kept (central contribution) |
| Actor network | Table 2: one hidden layer of 32, softmax output | Linear(state, 32), ReLU, Linear(32, 171), softmax | Kept; activation not given, ReLU from TEMARL |
| Critic network | not described | TEMARL's critic: LayerNorm, 2 x 128 ReLU, orthogonal init | Borrowed from TEMARL |
| Learning rate | Table 2: 0.005 (Adam) | 0.005 for actor and critic; Adam eps 1e-5 (TEMARL) | Kept |
| Discount | Table 2: 0.9 | 0.9 | Kept |
| Clip factor | text p. 10: 0.2; Table 2: 0.9 | 0.2 | Kept (text value; the paper contradicts itself, our replication's inconsistency 4) |
| Surrogate loss | Eq. 17 (printed without the advantage inside the min) | Standard clipped surrogate min(rA, clip(r)A) | Kept, with the printed typo corrected |
| Critic loss | Eq. 21 (printed without the square) | Squared error | Kept, typo corrected |
| Entropy bonus | Eq. 17: the actor loss has no entropy term | 0 | Kept (our replication's reading, A9). TEMARL uses 0.01; not borrowed because the paper's loss is given. Optimiser check before any cell: no collapse with 0 (README) |
| Advantage estimate, epochs, batch | not given | GAE lambda 0.95; 10 epochs, one minibatch; update every 64 parallel episodes x 64 steps = 4,096 steps; advantages normalised; gradient norm clipped at 10 | Borrowed from TEMARL. Our replication had guessed "one update after every episode, 4 epochs"; with those, a validation-only pilot collapsed (README "Development note") |
| Training length | 500 episodes (Table 3) | TEMARL's 1,998,848 steps | Changed: same budget as TEMARL (comparison rule) |
| Episode length | Table 2: 30 time steps | One replayed attack run (CAM-LDS mean about 28 commands, CasinoLimit about 74) | Changed: shared environment |
| Checkpoint | not described | Greedy policy's validation E1 at ten evenly spaced updates; best kept | Borrowed from TEMARL |
| Deployment at test | not described | Greedy (most probable configuration) | Borrowed from TEMARL (MAPPO is evaluated greedily) |

## State, action, reward

| Paper component | Where in the paper | Implementation (v1.0) | Status and reason |
|---|---|---|---|
| State: numbers of H- and F-honeypots, communication links, protection targets, node states | Eq. 3 | TEMARL's four local observations flattened (where the last command was seen and its techniques, each zone's decoy and engagement, pending lure, each defended zone's compromise, load, time) + counts of high- and low-interaction decoys / K | Changed: the paper's network does not exist here. Uses exactly the information TEMARL's agents see together, without h; no global state, exposure flag, goal progress or future command |
| Action: change counts, targets and links of honeypots | Eq. 4 | One of the 171 four-zone joint actions with at most K = 2 decoys | Changed: one softmax over every legal deployment (the paper's single softmax output). The deployment is re-chosen at every command, as for TEMARL |
| Resource limits: at most 2 H- and 10 F-honeypots | Table 2, Eqs. 10-14 | At most K = 2 decoys in total over the four zones | Changed: TEMARL's capacity K = 2 for every method (comparison rule) |
| Action masking of invalid changes | Eqs. 10-14 | None needed: all 171 actions are legal | Changed: illegal deployments (more than K decoys) are not in the action set |
| H-honeypot (high interaction, clones a server) | Sec. 3, Table 2 cost 0.5 | decoy_network_resource, decoy_environment, cost 0.5 | Changed: mapped by role (a whole decoy host or environment) |
| F-honeypot (low interaction, fake traffic pointing to an H-honeypot) | Sec. 3, Table 2 cost 0.1 | decoy_credential, decoy_file, decoy_persona, cost 0.1 | Changed: mapped by role (artefacts and lures; credential and file lures send the attacker to another decoy zone, like F to H) |
| Reward: +R1 if the attack hits a honeypot, -R1 if it hits a real asset, minus deployment cost | Eqs. 5-6 | Per attacker command: +1 if a decoy engaged it, else -1, minus the cost of the decoys deployed at that command | Kept. R1 = 1 and "cost charged for the deployment at the attack" were recovered from the paper's Figs. 5-6 (replication A13, D1). Every command is one attack here |
| R2 (no attack this step) | Eq. 6 | Not used | Every step of a replayed run is an attacker command |
| Attacker: picks the most important node by CVSS impact and links | Eq. 2 | Not used: TEMARL's replayed CAM-LDS / CasinoLimit attackers | Changed: shared environment; the paper's attacker is part of its simulation, which our replication could not reproduce |

## Not used

| Paper part | Why |
|---|---|
| The seven-node office network, CVE list, NetworkX simulation (Table 1, Fig. 3) | Replaced by the shared environment |
| Baselines Alg1-Alg3 and the RL comparison of Table 4 | Not part of the method |
| Defensive success probability (DSP) | Outcomes are TEMARL's E1 and P1 for every method |
