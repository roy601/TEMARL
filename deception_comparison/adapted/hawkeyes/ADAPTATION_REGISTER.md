# Hawkeyes adaptation register (v1.0)

Every component of the paper (Do Hoang et al., *Hawkeyes: an intelligent honeypot allocation strategy*,
Computer Networks 276 (2026) 111982) is listed: kept, borrowed from TEMARL, changed, or not used, with the
reason. Paper details were fixed during our replication (`reproductions/hawkeyes2025/DECISIONS.md`, decision
numbers below).

## Decision method

| Paper component | Where in the paper | Implementation (v1.0) | Status and reason |
|---|---|---|---|
| D = 2 honeypot agents, shared reward | Sec. 4.3, Alg. 1 (dec. 14) | 2 agents = TEMARL's capacity K = 2 | Kept |
| One A2C actor-critic per agent | Sec. 4.3, 5.1 (dec. 14) | The rebuild's `ActorCritic`, imported unchanged: trunk 2048-1024-512-64 ReLU, softmax actor, linear critic, PyTorch default init | Kept |
| Adam lr 1e-3, gamma 0.99, value weight 0.5 | Table 1 (dec. 15) | Same; checked against the rebuild's constants on import | Kept |
| No entropy term, no gradient clipping | Table 1 lists none (dec. 15) | None | Kept |
| Update at the end of every episode, Monte-Carlo returns | Alg. 1 l. 37 (dec. 15) | Same; returns from per-command rewards | Kept |
| Greedy evaluation | Sec. 5.4.1 (dec. 16) | Most probable allowed action | Kept |
| High-level gate (Eq. 5): entry groups with no alert, critical groups when the critical asset is reachable, else all | Sec. 4.3.1 (dec. 12) | **Ungated arm (primary): no gate** = the paper's own MARL variant, Scenario 2 (dec. 19). **Gated arm (side, CAM-LDS only):** the gate, with entry zones and directed zone links from the fold's training runs and the critical zone = the scenario's target zone | Ungated: kept as the paper's Scenario 2. Gated: changed and **given extra knowledge** (the target zone, never given to TEMARL), so it is descriptive only. In 23 of 32 CAM-LDS folds the gate allows one zone, so the second honeypot is idle (pilot: idle 100% on fold 0); `idle_share` is recorded |
| Training length | 30,000 attacker steps (dec. 15) | TEMARL's 2,000,000 steps | Changed: same budget as TEMARL (comparison rule) |
| Checkpoint | not described | Ten evenly spaced validation checks; CAM-LDS by validation **P1** (Hawkeyes' objective), ties by E1; CasinoLimit by E1 | Borrowed schedule from TEMARL; P1 key because protection is Hawkeyes' goal (gives it its best checkpoint) |

## State, action, reward

| Paper component | Where in the paper | Implementation (v1.0) | Status and reason |
|---|---|---|---|
| State M_com: the network monitor's compromise alerts | Eq. 6 (dec. 11) | Compromise flags of the four defended zones (exactly TEMARL's `O_MYCOMP`), no alert noise | Changed: only the defended zones, because TEMARL's agents see only those (Internet / Firewall flags would be extra information) |
| State M_con, M_vul (connectivity, CVSS/EPSS) | Eq. 6, 9-10 (dec. 11) | Not used | Constant in our fixed network and no CVE data: add nothing |
| Action: a subnet group for each honeypot | Sec. 4.3 | Zone x decoy type (4 x 5 = 20); the second honeypot may not take the first one's zone; if no allowed zone remains it is idle and not trained on that step | Changed: TEMARL's environment needs a decoy type; it is learned, not set by hand |
| Honeypot positions not in the state | Eq. 6 | Not in the state | Kept |
| Reward: +1 attacker trapped, -1 critical asset compromised, 0 otherwise; terminal | Eq. 11 (dec. 9) | Per command: +1 when a decoy engaged it (trap), -1 at the step the attacker reaches its objective | Kept in meaning. A trap does not end an episode here (the replayed attacker continues), so each trapped command earns +1. CasinoLimit has no objective, so only +1 occurs |
| Attacker: EPSS/CVSS-driven policies (HiE, HiC, Ran, ...) | Sec. 5.2 (dec. 5-8) | Not used: TEMARL's replayed CAM-LDS / CasinoLimit attackers | Changed: shared environment |
| NMS false negatives / positives | Sec. 4.2 (dec. 10) | Not used (FNR = FPR = 0) | Our environment has no alert noise; same for every method |

## Not used

| Paper part | Why |
|---|---|
| The 11-node network, CVEs, Scenario 3 (network change), the SO baseline | Replaced by the shared environment |
| Random and Critical baselines | Not part of the method |
| Defence success probability (DSR) | Outcomes are TEMARL's E1 and P1 for every method |

## Implementation note

Action probabilities are cached for an input until the network weights change (the state is four 0/1 alerts,
so inputs repeat). The forward pass is deterministic, so this changes speed only; a unit test checks that
training with and without the cache gives bit-identical weights and validation curves.
