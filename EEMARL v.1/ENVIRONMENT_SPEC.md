# Fixed-honeypot response environment (2.0-response)
CAM-LDS runs, labels, frozen order, fold membership and goal definitions come from the verified D1 pipeline. No raw recordings are changed. Four permanent interfaces: DMZ, LAN, User, Admin. Internet/firewall remain undefended. Every action lasts one command step. The legacy 97-dimensional observation layout is retained: old decoy one-hot slots now encode previous response; load encodes executed high-interaction responses/K. This compatibility layout is not a deployment state.

| ID | Response | Simulated effect | Cost/step |
|---|---|---|---|
| 0 | ordinary response | baseline engagement probability 0.05; honeypot remains present | 0 |
| 1 | altered service banner | tactic compatibility inherited from network-resource column; no lure | 0.1 |
| 2 | sandbox/filesystem response | environment-compatibility engagement; can receive a lure; high interaction | 0.5 |
| 3 | credential-bearing response | credential compatibility; successful engagement may initiate handoff | 0.1 |
| 4 | bait-file response | file compatibility; successful engagement may initiate handoff | 0.1 |
| 5 | paced process/output response | persona/process compatibility; can receive a lure; high interaction | 0.5 |

The column mappings and numerical payoff values are inherited assumptions, not validation that banner or filesystem changes cause these probabilities. There is no shell emulator or generated filesystem. This is an abstract response-decision simulator. Different actions have different compatibility, costs, and handoff eligibility; actual terminal realism is outside scope.

K=2 limits simultaneous actions 2 and 5. Arbitration starts at agent index t mod 4 and cycles through requests; first two are granted, remaining high requests execute ordinary response. It reads no future command/zone. PPO learns probabilities of proposed requests; arbitration is a deterministic environment transition. All learners and references share it. Unlimited-budget sensitivity leaves all requests unchanged. Four low responses may run concurrently.

The recorded zone is used unless a previous credential/file lure redirects this step. Partners must have executed response 2 or 5 at initiation; a completed chain additionally requires response 2 or 5 at arrival. The next recorded command is replayed unchanged in the redirected zone; this compatibility assumption is a limitation. A failed partner lookup exposes with probability 0.4. Existing exposure rule and global burned state remain: after exposure no further command engages in that episode. Report this assumption and study it before real-world claims.

Efficacy multiplies the compatibility score. Ordinary response also engages probabilistically. An unengaged goal command in target advances inherited goal progress; all other eligibility/termination definitions stay D1. Team reward: +1 engagement, +1 if at least one newly engaged technique, -5 exposure, +1 completed chain, minus executed response costs. No direct P1 reward. Pre-drawn per-step uniforms are shared across arms. These defender effects are simulated.
