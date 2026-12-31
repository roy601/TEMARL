# v1.1 implementation and validation

- Service changes preserve admitted collection sessions; selected service and preparation determine efficacy.
  Hosting retains a K reservation and a high-service cost floor, including during ordinary/low service.
- Failed decoy responses use quality-dependent risk; worst-case and coupling remain sensitivity worlds.
- Directed host/decoy routes, link capacity, per-hop delay, queue expiry and disconnection affect handoffs.
- Recorded production commands continue while transfers are pending; no credit for traversal itself.
- Existing protocol gate unchanged; adaptive service rules are diagnostics only.
- Audit evaluation streams one rule/pair at a time to avoid retaining all episode traces in memory.
- Encoder-free audit runs before encoder training; -AuditOnly never starts PPO, even if the gate passes.
- New results_v11 output prevents mixing old results; legacy simulator equivalence retained.
- New regression coverage tests collection switching/cost, good stochastic misses, incompatibility, route delays,
  cuts before/during transport, shared-link contention, CF clone isolation and encoder-free full audit replay.

Runtime validation is documented in the final implementation response. The full 30-pair coordination audit,
training, and GPU checks are for PC1; no v1.1 performance gain is claimed from unit tests.
