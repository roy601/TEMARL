# CAM-LDS as used by EEMARL

- attack runs: 34; scenarios: 7 (S1: 18, S2: 2, S3: 6, S4: 1, S5: 1, S6: 5, S7: 1)
- recorded commands: 904; ATT&CK parent techniques (label space present in data): 81
- P1-eligible runs (scenario defendable and at least one goal command; D1.0 rule, env_cmd.make_spec): 33 of 34; excluded: run 4 (S4: goal on the undefended Firewall)
- goal reached = one goal command executes unengaged in the scenario's target zone (goal_steps = 1); P1 = the eligible episode never reaches it
- honeypots: four fixed interfaces (DMZ, LAN, User, Admin); Internet and firewall undefended; honeypots never move
- six response classes: ordinary (null), low network resource, high environment, high persona, credential lure, file lure
- K = 2 simultaneous high-interaction responses (arbitration from agent t mod 4); see ENVIRONMENT_SPEC.md
- attacker behaviour is replayed from the recordings; engagement, exposure and cost are simulated with fixed probabilities (D1.0 payoff/efficacy); this is not a deployed-honeypot measurement
