# Every paper screened for TEMARL's comparisons, under strict and relaxed rules

**Status:** analysis for the student's decision, 2026-11-30. It changes no protocol; nothing here is
frozen. It covers every paper in the Master Research Prompt v10.1 (Sections 9, 9c, 10 and 10a), the
journal and conference batches screened on 2026-11-30, and the July 2026 evidence matrix (P-numbers).

## 1. The two rule sets

**Strict (now):** the prompt's gates H1-H9 (with H4a, H5a) and D1.0's rule D7: a comparator enters only
after its own replication.

**Relaxed ("a bit lower"):** four relaxations.

| Code | Relaxation | What it unlocks |
|---|---|---|
| L1 | Venue: any peer-reviewed journal, conference or workshop. Preprints, theses and GitHub-only projects stay out (not peer-reviewed) | H8 failures |
| L2 | No replication first: a method whose algorithm the paper fully specifies may enter as "adapted X, not replicated", exploratory only, never "TEMARL outperforms X" (as IDEA03-CADO was reported) | D7 / Section 23, and H4a/H5a/H6 failures caused by their data or numbers, not their method |
| L3 | Data "available on request" counts once the authors actually send it | H4 "on request" failures |
| L4 | A method that plans with an attacker model gets one fitted on the training folds only, never the test run, so it is not clairvoyant | H3 failures of POMDP, POMCP, MCTS and Bayesian planners |

**Never relaxed, and why:**

| Code | Rule | Why it stays |
|---|---|---|
| N1 | The paper must contain a step-by-step defender decision about decoys, honeypots or responses | detection, LLM-generated replies, architectures, human studies and address mutation have no policy to compare |
| N2 | No method that needs a learning attacker (game equilibria, minimax-Q, Nash-Q, self-play, FSP/PSRO, co-adaptive training, POSG solutions) | our attacker replays recorded commands and cannot learn, so the game's solution does not exist in our environment; what is left is plain one-sided RL, which we already run |
| N3 | Our machines: Windows, no Docker, no MATLAB, no admin; the thesis is simulation-only | live Internet honeypots, container honeynets and MATLAB/NS2 code cannot be run here |
| N4 | No invented data, numbers or settings presented as the paper's | scientific integrity |

**What we already run.** D1.0's reference policies:
- **fixed:** the best constant joint action, i.e. Wang's and Anwar's static baseline.
- **greedy:** the payoff-best decoy for the last command.
- **planner:** the same, but for the next command predicted from the training runs' transitions.
- **random** and **none**.

MARL baselines: NoHistory MAPPO, IPPO (D1.0, descriptive) and QMIX (D1.2). Many papers, once moved into
our environment, turn into one of these.

## 2. The three Ideas

- **Idea 1:** their method in our environment (CAM-LDS, CasinoLimit) or on our data.
- **Idea 2:** our model on their data. This needs their attack traces to be public, or sent.
- **Idea 3:** our method in their environment. This needs their simulator or gym, public or rebuildable on
  our machines.

**Legend**
- ✓: possible, and it adds something we do not already have.
- ≈: possible, but it turns into a baseline we already run (named in the cell).
- ✗: not possible.
- ?: needs the full text or an author reply.
- **done / ready / in progress**: already in the repository.

## 3. Result in one table

| Outcome under relaxed rules | Papers |
|---|---|
| Already used | CADO (Idea 3 done), Hawkeyes (Idea 1 ready in D1.2), Kuwano (Idea 1 in progress) |
| New, adds something: Idea 1 | Al Amin et al. 2021 HMM + POMCP (L4); Anwar & Kamhoua 2022 POMDP/MCTS (L4); Lopez-Yepez et al. 2022 semantic embeddings + DRL for engagement (L1, L2; needs full text); MD2VH (L3; if data arrives) |
| New, adds something: Idea 2 | Shell Attack Evolution (public, encoder part); Kuwano's public ATT&CK inputs; Q-Cowrie, Yu, DeepOP, MD2VH (only if the authors send data) |
| New, adds something: Idea 3 | Hawkeyes (our rebuilt network already exists); Foureye 2 (public simulator); NASim-MTD (public, workshop); Q-Cowrie (MDP built from its sessions, if data arrives); Self-Defending 6G (repo found, not audited) |
| Possible but redundant | about 35 papers become greedy, fixed, planner or plain DQN/PPO in our environment (marked ≈) |
| Technically possible, excluded by your decision of 30 Nov | CAGE 4, H-MARL, CAGE 2 papers (cyber defence, not deception) |
| Still impossible | learning-attacker games (N2), one-time placement (N1, already our "fixed"), no decoy policy (N1), invalid or worse-than-random results, live or MATLAB/Docker set-ups (N3), not peer-reviewed |
| Unknown | about 20 papers whose full text was never read or is paywalled (marked ?) |

## 4. All papers

### A. Reproduced or attempted in our repository (prompt Sections 9b, 9a, 9c)

| # | Paper | Venue, year | Strict: why it failed or where it stands | Relaxed: possible? | What changes, or why not | Idea 1 | Idea 2 | Idea 3 |
|---|---|---|---|---|---|---|---|---|
| 1 | CADO | Future Internet 2026 | Reproduced 208/208; used | already used | In our environment it reduces to our greedy policy (README) | ≈ greedy | ✗ no attack traces | **done** (IDEA03-CADO 1.0, opened) |
| 2 | Hawkeyes | Computer Networks 2026 | Partially replicated (HiC only); kept by decision | already used | Our rebuild of their network exists (`hawkeyes2025/hawk_env.py`) | **ready** (D1.2, two arms) | ✗ synthetic network | ✓ TEMARL in our rebuild of their network, against our Hawkeyes numbers (exploratory) |
| 3 | CAGE 4 (cybermonic) | AI Magazine 2025 | Partially reproduced; ruled cyber defence on 30 Nov | technically yes | Only if you reverse the 30 Nov decision | ✗ a GNN over many hosts becomes a small MLP over 4 zones | ✗ gym, no traces | drafted (`track_b_their_env/cage4`), dropped by decision |
| 4 | H-MARL | RLJ 2025 | Partially reproduced; ruled cyber defence on 30 Nov | technically yes | Same | ✗ our environment has no investigate/recover actions | ✗ | drafted with CAGE 4, dropped by decision |
| 5 | Wang et al. 2020 | IEEE Access 8 | Not calibrated-replicated (D7) | yes (L2) | Arm already coded (`track_a_our_env/wang2020`), but needs one invented part: its decoys have no type | ≈ descriptive arm; needs your D7 relaxation | ✗ scan data not released | ≈ only against our rebuild (calibration failed) |
| 6 | Li et al. 2025, DRD-PPO | Sci Rep 15 | Not reproducible (unpublished mechanics) | partly | In our environment it is plain PPO | ≈ NoHistory MAPPO / IPPO | ✗ simulated network only | ✗ environment not recoverable |
| 7 | Lin et al. 2026 | IEEE TMLCN 4 | Not reproducible (nothing released; attacker reaction undescribed) | partly (L2) | Tabular Q-learning over deception actions | ≈ tabular Q (the Wang arm covers it) | ✗ logs not released | ✗ Conpot patch and scripts not released |
| 8 | Co-ADAM (Wushishi et al.) | Sci Rep 2026 | Our audit: tables built from one frozen policy; no-op ablation | no | Nothing valid to adapt; its harness needs MATLAB (N3) | ✗ | ✗ arrays are results, not traces | ✗ |
| 9 | Shell Attack Evolution | IEEE SRDS 2025 | Partially reproduced (a dataset paper) | yes (data) | Real SSH sessions, public | ✗ no method | ✓ encoder part (if per-command labels can be re-derived, Q3); no zones or goals for the full environment | ✗ no environment |
| 10 | Kuwano et al. 2023 | J. Inf. Process. | Replicated (prediction, not deception) | n/a | Prediction only | **in progress** (Idea 01 Stage 2) | ✓ inputs rebuilt from public ATT&CK sources | ✗ |
| 11 | Yu et al. 2022 (attention seq2seq) | Hindawi 2022 | Not reproducible: 3,600 of 4,400 sequences unreleased, settings unstated | partly (L2, L3) | Rebuild from text with declared settings | ≈ another encoder (we already compare Transformer, GRU, LSTM) | ? only if the authors send data | ✗ |
| 12 | DeepOP | Electronics 2025 | Not reproducible: data by e-mail; ontology and rules unreleased | partly (L3) | Core parts unreleased | ✗ ontology, SWRL rules, rcATT missing | ? only if the authors send data | ✗ |
| 13 | TADS-DQN | Modelling 2026 | Level 1 synthetic rebuild only (outside the repo) | partly (L2) | DQN with trigger-based strategy switching | ≈ DQN (trigger rule to check) | ✗ original traffic unavailable | ≈ Level 1 synthetic environment only |
| 14 | Mimic Honeypot Q-learning | IEEE IoT J 2025 | Code incomplete (simulator, baselines missing) | partly | Tabular Q over mimic configurations | ≈ tabular Q | ≈ CIC traffic is flows, no commands | ✗ simulator missing |
| 15 | Foureye 2 | IEEE TNSM 2023 | Source verified; checkpoints and raw results missing | yes, for Idea 3 | Public simulator code (dependency issues noted) | ? hypergame DRL needs the attacker's perceived game | ✗ | ✓ TEMARL in their simulator (audit first) |
| 16 | HARM (Dowling et al.) | ETRI J 2020 | Logs 404; no tables; live malware | partly (L2) | Learns responses that maximise command transitions: an engagement learner | ≈ greedy (best response per command); closest published E1 idea | ✗ logs lost | ✗ live honeypot (N3) |

### B. Prompt Section 10 (exclusion list)

| # | Paper | Venue, year | Strict: why it failed | Relaxed: possible? | What changes, or why not | Idea 1 | Idea 2 | Idea 3 |
|---|---|---|---|---|---|---|---|---|
| 17 | HoneyGPT | Comput. Netw. 2026 | LLM shell replies (H1); tables recomputable from released CSVs | no (N1) | Not a decoy policy | ✗ | ✗ aggregates only | ✗ |
| 18 | HoneyFactory | Electronics 2024 | Container honeynet, no package | partly | HMM over traffic stages; the honeynet itself needs containers (N3) | ? HMM stage inference, rebuilt from text | ✗ | ≈ only as a rebuilt simulation |
| 19 | D3O-IIoT | Sci Rep 2026 | Cite only: per-attack DSR; mixes non-decoy actions | partly (L2) | Dueling DQN | ≈ plain DQN | ≈ public flow datasets, no command sequences | ✗ environment not released |
| 20 | ASD-TGXAI | Ain Shams Eng. J. 2026 | No runnable package; no ordered per-step ATT&CK labels | no | Nothing to run or adapt | ✗ | ✗ | ✗ |
| 21 | Q-Cowrie | Int. J. Inf. Secur. 2026 | 400,000 sessions by e-mail only | yes, if the authors reply (L3) | Largest SSH session set; their MDP is built from it | ≈ greedy (Q-learning responder) | ✓ if data arrives | ✓ if data arrives (rebuild their MDP) |
| 22 | MARLon-deception | IEEE, venue not verified | Cite only | ? | Multi-agent CyberBattleSim with decoys; code not verified | ✗ its attackers learn (N2) | ✗ | ? only if its deception code is public |
| 23 | Huang & Zhu | GameSec 2019 | Parameters unpublished | partly (L1, L2) | SMDP engagement + RL; our steps have no sojourn times | ≈ Q-learning | ✗ | ✗ parameters unpublished |
| 24 | Varadarajan et al. | ECTI-CIT 2026 | Single-agent web honeypot | partly | Seq2Seq + DQN response choice for HTTP | ≈ DQN; different domain | ✗ | ✗ live web (N3) |
| 25 | Dowling, Schukat & Barrett | ECML PKDD 2018 | Conference; live attackers | partly (L1, L2) | Same family as HARM | ≈ greedy | ✗ | ✗ live (N3) |
| 26 | QRASSH (Pauna et al.) | COMM 2018 | Conference; live attackers | partly (L1, L2) | DQN chooses SSH responses | ≈ greedy / DQN | ✗ | ✗ live (N3) |
| 27 | Anwar & Kamhoua | IEEE TNSM 2022 | POMDP/MCTS needs an attacker model (H3) | yes (L4) | Planner gets an attacker model fitted on training folds | ✓ multi-step planning (our planner looks one step ahead) | ✗ | ? environment specified in text (not checked) |
| 28 | Nash Q-learning asset deployment | Appl. Sci. 2024 | Learning attacker (H3); worse than random (75.1 vs 79.8) | no (N2) | Learning-attacker game, and no evidence it works | ✗ | ✗ | ✗ |
| 29 | GNN-guided TrapManager | Mathematics 2026 | Static placement; graphs on request | no (N1) | One-time placement = our "fixed" | ✗ | ✗ | ✗ |
| 30 | MD2VH | Secur. Commun. Netw. 2021 | No code; data on request | yes, if the authors reply (L2, L3) | Prediction + deployment: the closest idea to TEMARL | ✓ if the text specifies it | ✓ if data arrives | ? |
| 31 | Time-delay differential game PPO | IEEE TDSC 2026 | Cite only: PPO, which TEMARL uses | no (N2) | The game needs a strategic attacker; the PPO part is our own learner | ≈ PPO | ✗ | ✗ |
| 32 | Mirage | Ann. Telecom. 2024 | Proprietary platform | no (N3) | Cannot be run | ✗ | ✗ | ✗ |
| 33 | Tularosa study | HICSS 2019 | Human-subject study | no (N1) | No policy | ✗ | ✗ data not public | ✗ |
| 34 | Ferguson-Walter et al. | USENIX Security 2021 | Human-subject study | no (N1) | No policy | ✗ | ✗ | ✗ |
| 35 | GenPot | not recorded | Reproduction not established | ? | Full text not re-read | ? | ? | ? |
| 36 | RL Meets LLM Honeypots | not recorded | Assets unverified; LLM replies | no (N1) | LLM-generated replies | ✗ | ✗ | ✗ |
| 37 | GAN-DRL cyber deception | not recorded | Implementation and metric inconsistencies | no | The method description is unreliable | ✗ | ✗ | ✗ |
| 38 | HIVE-AI | not recorded | Detection and robustness | no (N1) | Not a decoy policy | ✗ | ✗ | ✗ |
| 39 | Cowrie LLM Sentinel | not recorded | Intrusion detection | no (N1) | Not a decoy policy | ✗ | ✗ | ✗ |
| 40 | DOLOS | not recorded | Original experimental data missing | ? | Portability not checked | ? | ✗ | ? |
| 41 | Decepto | not recorded | Evaluation and optimisation code missing | ? | Not checked | ? | ✗ | ✗ |
| 42 | DYNAMIT | Electronics 2026 | K-medoids clustering; reproduction unverified | no (N1) | Clustering, not a step-by-step policy | ✗ | ✗ | ✗ |
| 43 | Bayesian Stackelberg adaptive honeypot allocation | not recorded | Repository inaccessible | partly (L4) | Attacker types could be fitted on training folds | ≈ planner | ✗ | ✗ |
| 44 | Proactive decoy selection with MITRE ATT&CK | not recorded | Assets unverified | partly (L2) | An ATT&CK-to-decoy mapping is what our payoff table already is | ≈ greedy | ✗ | ✗ |
| 45 | HoneyIoT | ACM WiSec 2023 | Live deployment; traces not public | partly (L1, L2) | RL response choice | ≈ greedy | ✗ | ✗ live (N3) |
| 46 | BAAHS | not recorded | Independent implementation only | ? | Not checked | ? | ✗ | ? |
| 47 | Foureye 1 | IEEE TNSM | Numerical reproduction unverified | partly | Same family as Foureye 2 | ? | ✗ | ? if its simulator is public |
| 48 | Hypergame DRL for mission surveillance | not recorded | Evaluation unverified; drone missions | no | Different domain | ✗ | ✗ | ✗ |
| 49 | Honey drones | not recorded | Evaluation unverified; drone missions | no | Different domain | ✗ | ✗ | ✗ |
| 50 | Reactive Cyber Deception | not recorded | Newer evaluation unverified | ? | Not checked | ? | ? | ? |
| 51 | TangleNet; B5G ultra-dense honeypots; mimic honeynet game | not recorded | Leads never screened | ? | Not screened yet | ? | ? | ? |

### C. Prompt Section 10a (five earlier batches)

| # | Paper | Venue, year | Strict: why it failed | Relaxed: possible? | What changes, or why not | Idea 1 | Idea 2 | Idea 3 |
|---|---|---|---|---|---|---|---|---|
| 52 | Explainability-driven deception control | Sci Rep 2026 | Simulator and session data unverified | partly (L2) | Tabular Q over sessions | ≈ greedy | ✗ | ✗ |
| 53 | Autonomous AI-driven deception framework | Computers 2026 | Data on request | if the authors reply (L3) | Not checked further | ≈ | ? | ✗ |
| 54 | RL algorithms on an SSH honeypot | Teknika 2024 | No controlled baseline | partly | Compares generic RL algorithms | ≈ DQN / Q-learning | ✗ | ✗ |
| 55 | SMASH | Comput. Netw. 2025 | Orchestration; not fully audited | ? | Full text needed | ? | ? | ? |
| 56 | ASREF | Ain Shams Eng. J. 2026 | Full text inaccessible | ? | Not checked | ? | ? | ? |
| 57 | AHML-Honeypot | Discover Computing 2026 | Detection (H7) | no (N1) | Not a decoy policy | ✗ | ✗ | ✗ |
| 58 | Asgard2.0 | ESORICS workshop 2026 | Workshop; inputs unverified | partly (L1) | Engagement honeypot | ≈ greedy | ✗ | ✗ live (N3) |
| 59 | Lopez-Yepez et al. | IEEE SSCI 2022 | Conference; inputs and source unverified | yes, if the text specifies it (L1, L2) | Embeds attack patterns, then DRL for engagement: the most TEMARL-like engagement learner | ✓ best E1 candidate (read the full text first) | ? | ✗ live (N3) |
| 60 | ADAPT | ACM 2024 | Not inspected enough | ? | Adaptive camouflage | ? | ? | ? |
| 61 | HoneyShadow | not verified | Evidence insufficient | ? | Not checked | ? | ? | ? |
| 62 | AARF | Mathematics 2024 | Figures only; simulator unclear | partly (L2) | Not checked further | ≈ | ✗ | ? |
| 63 | Container-cloud deception (DRL) | IET Inf. Secur. 2022 | Data on request | if the authors reply (L3) | DRL decoy placement on a risk graph | ≈ DQN | ? | ? if their graphs arrive |
| 64 | FlipIt DRL deception | Int. J. Intell. Syst. 2023 | Data on request; partial source | partly | FlipIt: the attacker is a strategic player | ✗ (N2) | ✗ | ≈ partial public source |
| 65 | Minimax-Q mimic honeypots | Computers & Security 2026 | Learning attacker (H3) | no (N2) | Learning-attacker game | ✗ | ✗ | ✗ |
| 66 | Self-defending 6G decoys | Sci Rep 2026 | Repository found, not audited | partly | Not checked further | ≈ | ✗ | ✓ if the repository is complete (audit first) |
| 67 | IoT MTD with cyberdeception | ACM TOIT 2022 | Experiment unverified | ? | Not checked | ? | ? | ? |
| 68 | Adaptive honeypot Q-learning with severity analyzer | JAIHC 2022 | Full paper restricted | partly | Tabular Q | ≈ greedy | ✗ | ✗ |
| 69 | HMM and cyber deception (Al Amin et al.) | IEEE Access 2021 | POMCP needs an attacker model (H3) | yes (L4) | HMM of attack stages + POMCP planning, with the model fitted on training folds | ✓ the closest to TEMARL's idea: infers the attacker's stage from history | ✗ | ✗ |
| 70 | AASGRL | Modelling 2026 | Reactive attacker; simulator unverified | ? | Not checked | ? | ✗ | ? |
| 71 | IoDM | Electronics 2022 | Parameters partly verified | partly | Not checked further | ≈ | ✗ | ? |
| 72 | SOD2G | Electronics 2021 | Attacker-response dependency | partly | Not checked further | ≈ | ✗ | ✗ |
| 73 | Deception + MTD in NASim | ACM workshop 2022 | Workshop (H8) | yes (L1) | Public code (github.com/dfki-in/NASIM-MTD); fixed deception configurations against an RL attacker | ✗ no defender policy | ✗ | ✓ TEMARL in their NASim environment |
| 74 | Evolutionary dynamic honeypot game | Comput. Electr. Eng. 2024 | MATLAB/NS2 assets | no (N2, N3) | Evolutionary game (both sides adapt) | ✗ | ✗ | ✗ |
| 75 | ADDF (FinTech) | ICAIR 2025 | Conference; generated outputs differ from the paper | partly (L1) | Public source (github.com/liliyke/ai-driven-cyber-deception-fintech) | ≈ | ✗ | ≈ public environment, not validated |
| 76 | HCDS | Internet Technol. Lett. 2026 | Simulator unverified | ? | Not checked | ? | ? | ? |
| 77 | Decision-theoretic planning and cognitive modelling | Artificial Intelligence 2026 | Interactive POMDP; full text inaccessible | partly (L4) | Planner with an attacker model fitted on training folds | ? needs the full text | ✗ | ? |
| 78 | Secure deception architecture and decoy injection | Symmetry 2018 | No performance table | no (N1) | Architecture | ✗ | ✗ | ✗ |
| 79 | Microservice-oriented deception platform | J. Cybersecur. Priv. 2026 | Data on request | ? | Platform | ? | ? | ✗ |
| 80 | Co-adaptive attacker-defender learning | Future Internet 2026 | Both sides learn (H3) | no (N2) | Learning attacker | ✗ | ✗ | ? only if code is public |
| 81 | Multi-domain automotive deception | Computers & Security 2025 | Full text inaccessible | ? | Not checked | ? | ? | ? |
| 82 | Catch Me if You Can | IEEE INFOCOM 2024 | Static placement | no (N1) | One-time placement = our "fixed" | ✗ | ✗ | ✗ |
| 83 | Game-theoretic dynamic decoy placement | IEEE MILCOM 2025 | Conference; environment unverified | partly | A game with a strategic attacker (N2) | ✗ | ✗ | ? synthetic 100-node environment |
| 84 | The Sweet Taste of IoT Deception | J. Edge Comput. 2024 | Hypothetical case study | no | No experiment | ✗ | ✗ | ✗ |
| 85 | RL-driven adaptive honeypot deployment | IEEE conference 2025 | Conference; inputs unverified | partly (L1) | Q-learning over honeypot ports | ≈ tabular Q | ? logs | ✗ |

### D. Journal batch, 2026-11-30

| # | Paper | Venue, year | Strict: why it failed | Relaxed: possible? | What changes, or why not | Idea 1 | Idea 2 | Idea 3 |
|---|---|---|---|---|---|---|---|---|
| 86 | He et al., deception assets in differential games | IEEE TIFS 2024 | Learning attacker (MADRL vs FSP/PSRO) | no (N2) | Learning-attacker game | ✗ | ✗ | ✗ |
| 87 | Li et al., GH-MTD | Inf. Sci. 2025 | Zero-sum game; live and human attackers | no (N2, N3) | Not portable | ✗ | ✗ | ✗ |
| 88 | Zambianco et al. | IEEE TSC 2024 | One-time integer optimisation | no (N1) | = our "fixed" | ✗ | ✗ | ✗ |
| 89 | Shahin et al. | Sensors 2026 | Static Stackelberg; figures only | no (N1, N2) | Not portable | ✗ | ✗ | ✗ |
| 90 | CogniTrap (Khudhair et al.) | Alkadhim J. Comput. Sci. 2025 | Live 30-day deployment; no data | partly (L2) | PPO decoy selection | ≈ our PPO arms | ✗ | ✗ live (N3) |
| 91 | Pakina et al., XRL deception | JISEM 2025 | MCTS; data unreleased; one run | partly (L4) | Thin specification | ≈ planner | ✗ | ✗ |
| 92 | Dowling, Schukat & Barrett | J. Cyber Secur. Technol. 2018 | Live malware; data not released | partly (L2) | Same family as HARM | ≈ greedy | ✗ | ✗ live (N3) |
| 93 | Pauna et al. | Ann. Telecom. 2019 | Paywalled | ? | Not read | ? | ? | ? |
| 94 | Horák et al. | Computers & Security 2019 | POSG with a rational attacker | no (N2) | Against a fixed attacker it becomes a different method | ✗ | ✗ | ✗ |
| 95 | Nguemkam et al. | IEEE Access 2024 | POSG solver | no (N2) | Same | ✗ | ✗ | ✗ |
| 96 | Zhang et al., ID-HAM | IEEE TIFS 2023 | Address mutation, no decoys | no (N1) | Not a decoy policy | ✗ | ✗ | ✗ |
| 97 | Zhong, Gao & Kunz | IEEE GLOBECOM 2025 | Conference; CAGE 2 | technically (L1) | Cyber defence (your 30 Nov rule) | ✗ | ✗ | ≈ CybORG is public; excluded by decision |
| 98 | Graph detection for honeypot telemetry | J. Robotics Control 2026 | Detection | no (N1) | Not a decoy policy | ✗ | ✗ | ✗ |
| 99 | Preprints and theses: arXiv 2603.17272, 2611.14880, 2512.07827, 2606.21513, 2607.26998; Research Square rs-9065129; HoneyMee; SwarmPot; Ouwehand | not peer-reviewed | Not peer-reviewed | no | L1 still needs peer review; SwarmPot also needs Docker | ✗ | ✗ | ✗ (re-screen if published) |

### E. Conference batch, 2026-11-30

| # | Paper | Venue, year | Strict: why it failed | Relaxed: possible? | What changes, or why not | Idea 1 | Idea 2 | Idea 3 |
|---|---|---|---|---|---|---|---|---|
| 100 | Ngo, Guo & Nguyen | GECCO 2024 (CORE A) | One-time placement; the attacker sees everything | no (N1, N2) | = our "fixed"; its "response time" metric is worth citing for E1 | ✗ | ✗ | ✗ |
| 101 | Ma et al. | AAMAS 2023 (A*) | One-time allocation; rational attacker | no (N1, N2) | Not portable | ✗ | ✗ | ✗ |
| 102 | Shinde, Doshi & Setayeshfar | AAMAS 2021 (A*) | I-POMDP planner (H3) | partly (L4) | Code public (github.com/dityas/Protos); one honeypot host | ≈ planner, with attacker types fitted on training folds | ✗ | ≈ their domain is public, but one host leaves our 4 agents nothing to coordinate |
| 103 | Schlenker et al. | AAMAS 2018 (A*) | Static Stackelberg | no (N1, N2) | Not portable | ✗ | ✗ | ✗ |
| 104 | Sayed et al. | GameSec 2022, 2023 | Game models (Q-minimax) | no (N2) | Strategic attacker | ✗ | ✗ | ✗ |
| 105 | Foley et al. | CAMLIS 2022; arXiv 2024 | CAGE 2 | technically (L1) | Cyber defence (your 30 Nov rule) | ✗ | ✗ | ≈ CybORG is public; excluded by decision |
| 106 | Walter et al. (+ an IRL companion paper) | IJCAI-21 ACD workshop | Workshop | partly (L1) | CyberBattleSim with decoys; their code not found | ✗ only an RL attacker side | ✗ | ? only if their deception code is public |
| 107 | Adaptive RL for denial and deception strategies | AINA 2025 | Not found | ? | Not read | ? | ? | ? |
| 108 | Asguard | WEBIST 2021 | Live attackers | partly (L1) | Q-learning SSH honeypot | ≈ greedy | ✗ | ✗ live (N3) |

### F. July 2026 evidence matrix (P-numbers not listed above)

| # | Paper | Venue, year | Strict: why it failed | Relaxed: possible? | What changes, or why not | Idea 1 | Idea 2 | Idea 3 |
|---|---|---|---|---|---|---|---|---|
| 109 | P1 Hussain et al., dynamic AI-powered honeypot | IEEE CSNet 2025 | 193 Cowrie sessions not public; live | partly (L1, L2) | Q-learning honeypot; same dwell numbers as preprint rs-9065129 (1.2 to 5.3 min), probably the same work | ≈ greedy | ? on request | ✗ live (N3) |
| 110 | P3 Kumar et al. | Results Eng. 2025 | Detection (DoS) | no (N1) | Not a decoy policy | ✗ | ✗ flows only | ✗ |
| 111 | P4 Abbas-Escribano & Debar | ARES 2023 | Live deployment; data not released; no policy | no (N1) | Not portable | ✗ | ✗ | ✗ |
| 112 | P6 Pashaei et al. (ICS) | Results Eng. 2022 | Detection | no (N1) | Public PLC/HMI data, but no ATT&CK sessions | ✗ | ≈ weak: no command or technique sequences | ✗ |
| 113 | P7 Dumisani & Ould-Slimane | Procedia CS 2025 | Numerical game only | no (N1, N2) | Static game | ✗ | ✗ | ✗ |
| 114 | P10 Sun et al. | IEEE TII 2021 | Honeypot identification (attacker side) | no (N1) | Not a defender policy | ✗ | ✗ | ✗ |
| 115 | P11 Ahmed et al. | IET Smart Cities 2024 | Detection | no (N1) | Not a decoy policy | ✗ | ≈ MedBIoT flows (weak) | ✗ |
| 116 | P13 Ragsdale & Boppana | IEEE Access 2023 | GPT replies | no (N1) | LLM replies | ✗ | ✗ | ✗ |
| 117 | P14 SAGE | ACM 2025 | LLM/graph responses for ICS | no (N1) | LLM replies | ✗ | ✗ | ✗ |

### G. Datasets tried (not methods)

| # | Dataset | Source | Result | Use |
|---|---|---|---|---|
| 118 | COMISET | Zenodo | Cannot ground a deception environment (headroom +0.04, CAM-LDS +0.27) | intent modelling only |
| 119 | CasinoLimit | 2025, CC BY | Chosen second dataset | our second world (CL-D1.0, sealed) |

## 5. Why lowering the rules buys little

1. **Most "possible" papers become our own baselines.** About 35 papers, once moved into our environment,
   are tabular Q-learning, DQN or PPO over the current command. That is D1.0's greedy policy or our
   NoHistory/IPPO/QMIX arms. Running them again under a paper's name adds no evidence.
2. **The engagement learners need live attackers.** HARM, Dowling, Q-Cowrie, QRASSH, HoneyIoT, CogniTrap
   and Asguard all learned against live Internet attackers. Their methods can be adapted (≈ greedy), but
   their numbers can never be compared.
3. **The top venues publish planners and games.** Games with a strategic attacker (N2) cannot exist against
   our replayed attacker. One-time placements are our "fixed" baseline.
4. **Four relaxed cases are genuinely new:**
   - Al Amin et al. 2021 (stage HMM + POMCP) and Anwar & Kamhoua 2022 (POMDP/MCTS), as multi-step
     planners with a training-fitted attacker model (L4). They extend our one-step planner.
   - Lopez-Yepez et al. 2022, if its full text specifies the method.
   - MD2VH, if its authors send data.
5. **Idea 3 has real new options:** Hawkeyes (our rebuilt network), Foureye 2 (public simulator) and
   NASim-MTD (public, workshop). Q-Cowrie joins if its data arrives.
6. **Every relaxed result is exploratory:** "adapted X, not replicated", never "TEMARL outperforms X".

## 6. Stricter variant (2026-11-30): reproduce first, then compare both ways

**Rules applied:**
- L1, L3 and L4 from Section 1.
- **Rule 5:** before any comparison is shown, the paper's own published table must be reproduced with its
  original data or generator, with similar results (MATCH/CLOSE).
- Rule 5 replaces L2 ("no replication first").

**"Fully possible" means all three parts:**
- **F1, exact reproduction:** a published table, from the original data.
- **F2, their model on our data:** CAM-LDS and CasinoLimit, with identical splits and metrics.
- **F3, our model on their data or environment:** Transformer, GRU and LSTM, scored with their metrics.

| Paper | F1 exact reproduction | F2 their model on CAM-LDS and CasinoLimit | F3 our models on their data | Verdict |
|---|---|---|---|---|
| Kuwano et al. 2023 (prediction) | **done**: Tables 5-7 from the original ATT&CK + CISA data; TP/FP/FN 48/48 rows, TN 44/48 | CAM-LDS **in progress** (Idea 01 Stage 2); CasinoLimit possible, not started, needs its own frozen protocol (CasinoLimit's test stays sealed) | possible, not started (public inputs) | **fully possible** |
| CADO (Future Internet 2026) | **done**: 208/208 primary MATCH, Supplement S1 | possible, but it becomes D1.0's greedy policy (already compared) | **done** with the Transformer (IDEA03-CADO 1.0); GRU/LSTM need a new version 1.1 | fully possible; F2 adds nothing |
| CAGE 4, cybermonic (AI Magazine 2025) | **done** for the rows that have code: cybermonic MATCH (punch CLOSE) | possible, but its GNN over many hosts becomes a small MLP over 4 zones | drafted (`track_b_their_env/cage4`) | technically possible; excluded by the 30 Nov decision (cyber defence) |

**One part missing:**

| Paper | Missing part |
|---|---|
| Hawkeyes | F1: only HiC matched (1 of 6 Table 3 rows). Under rule 5 its D1.2 comparison cannot be shown as a comparison with Hawkeyes |
| H-MARL | F1: its main rows did not match (NO MATCH); F2: our environment has no investigate/recover actions |
| Shell Attack Evolution | F2: a dataset paper, with no model to move |
| Foureye 2 | F1 not yet run: the public simulator could regenerate its tables (classifier checkpoints missing); F2 unclear |
| QMIX | F1 possible from the EPyMARL benchmark tables (public code, small public environments); F3 meaningless (no attacker in those tasks) |
| Yu 2022, DeepOP 2025, Q-Cowrie, MD2VH | F1 needs data the authors have not released (DeepOP also needs its ontology and rules; Q-Cowrie's results were live) |
| Wang 2020, Li 2025, Lin 2026, Co-ADAM | F1 failed or impossible (see Section 4) |

Every other paper in Section 4 fails F1: no original data or code, or results produced against live attackers.
