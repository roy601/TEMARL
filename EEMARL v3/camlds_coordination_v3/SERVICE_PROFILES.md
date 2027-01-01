# Bounded multi-service collector: service-profile specification (camlds_coordination_v3)

Code: [services.py](services.py) (parser, catalogue, handler) and [world_v3.py](world_v3.py) (`profiles` flag).
Frozen with the audit: `services.identity()` is stored in [AUDIT_SPEC.lock.json](AUDIT_SPEC.lock.json).

## 1. Two separate decisions

| Decision | Who makes it | When | What it may read |
|---|---|---|---|
| **Deployment**: which profile to host, prepare it, spend a high slot on it | the policy (rule or learner), per agent | before the next command arrives | only the agent's own local row, its endpoint packets and its own past log |
| **Request handling**: how the hosted service answers the arriving command | the world (the deployed service itself) | when the command arrives | only the request fields of that command (the recorded command text) and the profile's capabilities |

The policy never sees the arriving command before it is handled. The handler never chooses between profiles, never reads
technique labels, payoffs, targets, goals or random draws, and never takes a maximum over responses. The ground-truth
technique labels are used only by the unchanged payoff table to score how compatible the chosen answer was.

## 2. Catalogue (primary configuration)

Each profile is a small bundle of existing single-service modules. The first module is the profile's primary module.

| Profile (action) | Modules (primary first) | Share of the 904 recorded commands it supports |
|---|---|---|
| `user` (6) | desktop, file, credential | 0.244 |
| `server` (7) | system, file, network | 0.837 |
| `admin` (8) | system, credential, network | 0.777 |

| Module | Answer used (existing response) |
|---|---|
| network | low_network (1) |
| system | high_environment (2) |
| credential | lure_credential (3) |
| file | lure_file (4) |
| desktop | high_persona (5) |

- No profile supports all five modules (no universal coverage).
- **Supported request:** the profile answers with the module of the request's class.
- **Unsupported or unknown request:** the profile answers with its primary module. This is the same degraded behaviour
  as a single-service decoy.
- Predeclared coverage sensitivities (never the primary configuration):
  - `narrow`: 2 modules per profile (coverage 0.196 / 0.660 / 0.600);
  - `wide`: 4 modules per profile (0.421 / 0.886 / 0.886).
- The default collector profile is `user`: its primary module is high_persona, the parent collector service.

## 3. Request classes (parser)

The class is computed from the recorded raw command (the `cmd` field of the CAM-LDS inventory, aligned one to one
with the episode specifications; alignment is checked when the table is built).

- The program is the first token. `sudo`, `cd` and `command` are wrappers: the parser looks up to four tokens further
  for a known program.
- Credential material takes precedence: shadow, passwd, rsa, pem, password(s), pass, combo, hashdump, secretsdump,
  mimikatz, credentials, keytab, or the pair process + dump.
- A bare address literal is network.
- A single alphanumeric token of 12 or more characters containing letters and digits is typed free text (desktop).
- Everything else is unknown.

| Class | Commands |
|---|---|
| system | 498 |
| network | 160 |
| file | 99 |
| desktop | 78 |
| credential | 44 |
| unknown | 25 |

The program table was written from program semantics after listing the program names of the recorded commands, and
before any payoff statistic per request class was computed. It is a hand-written taxonomy, not a calibrated one; the
coverage sensitivities bound its effect.

## 4. Preparation, switching, continuity, failure

- **Preparation.** A profile serves only after `profile_prep` earlier consecutive ticks of the same profile (1 by
  default; 2 in the `prep2` sensitivity). This is the parent rule for high responses.
- **Switching.** Changing to another profile restarts preparation. While unready, the profile answers as low_network
  (the parent rule for an unready high response) and still pays the full high-host price.
- **Continuity.** An admitted collection session stays with its collector when the collector switches profile or
  service (the parent's persistent collection). The switch only changes how later commands are answered.
- **Reservation.** An acknowledged (ACK) reservation records the profile that was acknowledged. While the lease is
  valid the receiver is forced to keep that profile and cannot switch it.
- **Failure.**
  - An unsupported request is answered by the primary module.
  - A non-engaged command inside a decoy carries the usual failed-decoy exposure, as for any decoy.
  - A transfer that arrives at a collector that is not serving (no profile and not high_persona), not ready or busy is a
    dead end (exposure 0.4), as in the parent.

## 5. Price, K and roles (identical under every policy)

- A profile is a high deployment. It takes one of the K=2 high-host slots and costs `costs[5]` = 0.5 per tick.
- Residents and reservations keep their slot first, with rotating order for the rest; a denied profile becomes
  ordinary (0).
- A hosting collector pays at least the high-host price per tick (the parent's hosting floor). A profile already costs
  0.5, so there is no additional floor.
- Switching or preparing costs the same price every tick. Neither can avoid K or the price.
- Profiles serve production hosting at any agent and collection (role 2) at the collection nodes. The trap role still
  needs high_environment.
- Every policy has the same actions (9), including the three profiles. The local controls
  `local_profile:*` use the same collector without any handoff. This is the matched-capability comparison.

## 6. What the agents see

- Actors and rules see the profile they executed last tick and the request classes of the commands they handled last
  tick. These are past and own information, and they are appended to the local row.
- The central critic of the two MAPPO learners also reads the declared privileged global state of the parent
  (all agents' rows and the sessions' hidden state). The IPPO critics read only their own local row. No actor reads it.
- The information boundary is tested by perturbation of current and future commands, request classes, labels,
  positions, targets, eligibility and draws ([test_v3.py](test_v3.py), `InformationBoundary`).
