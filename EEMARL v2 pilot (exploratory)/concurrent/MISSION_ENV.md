# Zone coordination environment

Kiely et al.'s [CAGE Challenge 4 paper](https://onlinelibrary.wiley.com/doi/10.1002/aaai.70021)
motivates defender-controlled containment, shared service availability, and
limited communication. The
[coordination analysis in Hierarchical Multi-agent Reinforcement Learning for Cyber Network Defense](https://rlj.cs.umass.edu/2025/papers/RLJ_RLC_2025_77.pdf)
explains why work that stays inside each subnet can need little cooperation.

`MissionEnv` wraps the existing concurrent replay and keeps its original
zone names, agent order, defensive responses, and shared high-response limit.
Pass the original stream specs and offsets to `reset`, plus a predetermined
list of `LinkCase` objects. Use two distinct specs with offsets `(0, 0)` for
simultaneous replay. Cases are synthetic inputs and contain no executable
traffic. Their endpoints are experiment-defined service dependencies.

- On the alert tick, the source learns whether there is a defensive incident
  and the destination learns whether the link carries needed service traffic.
  Each may send a single bit that the partner receives on the next tick.
- On the following tick, each endpoint decides whether to close the link in
  the mission model. Closing requires two votes. A missed incident costs 2
  and blocked service costs 3 by default. Both values are configurable.
- Report base replay engagement and protection alongside synthetic mission
  incidents contained, misses, outages, and unresolved cases. Closing a
  synthetic link affects the mission score and leaves the recorded stream
  schedule and its P1 semantics intact. Cases skipped after early termination
  are counted as unresolved.

This tests coordination between agents with complementary information.
Simple complementary local votes can work without messages, so a protocol
comparison should measure the value of messaging separately. The included
tests establish the one-versus-two-vote difference and service penalty in
controlled cases. No learning or evaluation of MAPPO superiority occurs.

Run `python test_mission_env.py` with the project's Python environment.

Run `python run_mission_audit.py` for the rule-only S2/S3 validation audit.
The independent baseline has both endpoints vote using their own facts but
does not read messages. The coordinated baseline exchanges the facts first.
A source-only control demonstrates the effect of a unilateral response. The
three policies use identical honeypot responses and K=1. The audit writes
`mission_audit_results/SUMMARY.md` and a compressed per-case record.
