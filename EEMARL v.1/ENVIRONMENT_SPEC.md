# Fixed-honeypot response environment (2.0-response)
CAM-LDS runs, labels, frozen order, fold membership and goal definitions come from the verified D1 pipeline. No raw recordings are changed. Four permanent interfaces: DMZ, LAN, User, Admin. Internet/firewall remain undefended. Every action lasts one command step. The legacy 97-dimensional observation layout is retained: old decoy one-hot slots now encode previous response; load encodes executed high-interaction responses/K. This compatibility layout is not a deployment state.

| ID | Response class (code name) | Inherited D1.0 payoff column | Simulated effect | Cost/step | Illustrative realisation (NOT simulated) |
|---|---|---|---|---|---|
| 0 | `ordinary` | none | baseline engagement probability 0.05; honeypot remains present | 0 | default service behaviour |
| 1 | `low_network` | `decoy_network_resource` | compatibility from that column; no lure role | 0.1 | e.g. altered service banner |
| 2 | `high_environment` | `decoy_environment` | compatibility from that column; high interaction (counts against K); can receive a handoff | 0.5 | e.g. sandbox / filesystem response |
| 3 | `lure_credential` | `decoy_credential` | compatibility from that column; a successful engagement may initiate a handoff | 0.1 | e.g. credential bait |
| 4 | `lure_file` | `decoy_file` | compatibility from that column; a successful engagement may initiate a handoff | 0.1 | e.g. bait file |
| 5 | `high_persona` | `decoy_persona` | compatibility from that column; high interaction (counts against K); can receive a handoff | 0.5 | e.g. paced process / output |

**Response classes are abstract.** Each class is the D1.0 decoy type of its column under a declared cost class and lure
role; its engagement probability is exactly that column's payoff (checked at import, `env.py`, and by
`test_env.py`). The last column only illustrates how a deployment might realise a class: no banner change,
filesystem, output pacing or data leak is simulated, and CAM-LDS records no attacker reaction to any of them. Code
names were chosen (2026-12-06) so that no name promises an unsimulated effect. Different classes differ in
compatibility, cost, budget use and handoff role; terminal realism is outside scope. Accepting abstract classes
is a recorded protocol decision (PROTOCOL.md, 2026-12-06, before the full gate).

K=2 limits simultaneous actions 2 and 5. Arbitration starts at agent index t mod 4 and cycles through requests; first two are granted, remaining high requests execute ordinary response. It reads no future command/zone. PPO learns probabilities of proposed requests; arbitration is a deterministic environment transition. All learners and references share it. Unlimited-budget sensitivity leaves all requests unchanged. Four low responses may run concurrently.

The recorded zone is used unless a previous credential/file lure redirects this step. Partners must have executed response 2 or 5 at initiation; a completed chain additionally requires response 2 or 5 at arrival. The next recorded command is replayed unchanged in the redirected zone; this compatibility assumption is a limitation. A failed partner lookup exposes with probability 0.4. Existing exposure rule and global burned state remain: after exposure no further command engages in that episode. Report this assumption and study it before real-world claims.

Efficacy multiplies the compatibility score. Ordinary response also engages probabilistically. An unengaged goal command in target advances inherited goal progress; all other eligibility/termination definitions stay D1. Team reward: +1 engagement, +1 if at least one newly engaged technique, -5 exposure, +1 completed chain, minus executed response costs. No direct P1 reward. Pre-drawn per-step uniforms are shared across arms. These defender effects are simulated.

**First-command timing (user approved 2026-12-06):** all eight learned arms and every adapted baseline choose a response at t=0, before command 0 is processed, from the common reset observation and empty history (h=0). There is no automatic ordinary-only warm-up or skipped first learning transition. The initial state contains declared scenario entry metadata, agent IDs and default response/budget state; it does not reveal command 0's technique or actual recorded zone. Agent identity makes local observations differ across zones, but reset information for corresponding agents is identical across methods. Later decision t uses commands [0,t) only. Baselines have no extra initial information; their declared observation subsets may remain smaller. Privileged future-information references are explicitly exempt and never headline comparators. Baseline integration is pending: each port must pass the same timing/leakage tests before it can run.
